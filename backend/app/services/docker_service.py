"""Docker 执行服务：build / run / lint，基于 Docker SDK。

通过 docker SDK 真实构建与运行镜像，采集日志与状态，
为实验评估提供量化数据（构建耗时、退出码、日志等）。
"""
from __future__ import annotations
import os
import re
import io
import time
import uuid
import tempfile
from typing import Optional
import docker
from docker.errors import DockerException, BuildError, ContainerError, APIError
from sqlalchemy.orm import Session
from ..config import settings
from ..models.generation import Generation
from ..models.test_log import TestLog
from ..utils.logger import logger


def _create_stub_files(ctx: str, dockerfile_content: str) -> list[str]:
    """解析 Dockerfile 中的 COPY 指令，在构建上下文中创建占位文件/目录。

    这使得即使没有真实项目源码，也能完成 Docker 构建测试。
    返回创建的占位文件路径列表。
    """
    created: list[str] = []
    pattern = re.compile(r'^COPY\s+(?:--from=\S+\s+)?(?:--chown=\S+\s+)?(.+?)\s+(?:\S+\s*)+$', re.IGNORECASE)

    lines = dockerfile_content.strip().splitlines()
    i = 0
    while i < len(lines):
        line = lines[i].strip()
        # Handle multi-line COPY with backslash continuation
        while line.endswith('\\') and i + 1 < len(lines):
            i += 1
            line = line[:-1].strip() + ' ' + lines[i].strip()
        i += 1

        if not line.upper().startswith('COPY'):
            continue

        # Skip multi-stage COPY (--from=builder) as it copies from another build stage
        if '--from=' in line.lower():
            continue

        # Extract source paths from COPY instruction
        # Match: COPY [--flags] src... dest
        copy_body = line[4:].strip()
        # Remove flags like --chown=...
        tokens = copy_body.split()
        src_tokens = []
        for tok in tokens:
            if tok.startswith('--'):
                continue
            src_tokens.append(tok)

        # Last token is the destination; everything before is source
        if len(src_tokens) < 2:
            continue

        srcs = src_tokens[:-1]
        for src in srcs:
            # Skip wildcard patterns
            if '*' in src:
                continue
            # Determine if it's a directory or file
            src_base = os.path.basename(src.rstrip('/'))
            src_dir = os.path.dirname(src)
            full_src = os.path.join(ctx, src)

            if src.endswith('/') or ('.' not in src_base and not src_base.endswith(('.txt', '.py', '.js', '.json', '.yml', '.yaml', '.xml', '.java', '.go', '.rs', '.tsx', '.vue', '.html', '.css', '.sh', '.md', '.cfg', '.ini', '.conf', '.toml'))):
                # Treat as directory
                dir_path = full_src
                os.makedirs(dir_path, exist_ok=True)
                # Create a placeholder file inside
                placeholder = os.path.join(dir_path, '.gitkeep')
                if not os.path.exists(placeholder):
                    with open(placeholder, 'w', encoding='utf-8') as f:
                        f.write('# placeholder directory\n')
                    created.append(placeholder)
            else:
                # Treat as file
                file_dir = os.path.dirname(full_src)
                if file_dir:
                    os.makedirs(file_dir, exist_ok=True)
                if not os.path.exists(full_src):
                    # Generate appropriate stub content based on file extension
                    stub = _generate_stub_content(src_base)
                    with open(full_src, 'w', encoding='utf-8') as f:
                        f.write(stub)
                    created.append(full_src)

    return created


def _generate_stub_content(filename: str) -> str:
    """根据文件名生成合理的占位内容。"""
    ext = os.path.splitext(filename)[1].lower()
    name = os.path.splitext(filename)[0].lower()

    stubs: dict[str, str] = {
        # Python
        '.py': 'print("Hello from stub")\n',
        '.txt': '# Stub file\n',
        '.cfg': '# Stub config\n',
        '.ini': '[DEFAULT]\n# Stub\n',
        '.conf': '# Stub config\n',
        '.toml': '# Stub toml\n',
        '.yml': '# Stub yaml\n',
        '.yaml': '# Stub yaml\n',
        '.json': '{}',
        '.xml': '<?xml version="1.0"?><stub/>',
        # Node.js
        '.js': 'console.log("Hello from stub");\n',
        '.ts': 'console.log("Hello from stub");\n',
        '.jsx': '// Stub JSX\n',
        '.tsx': '// Stub TSX\n',
        '.vue': '<template><div>Stub</div></template>\n',
        # Java
        '.java': 'public class Stub { public static void main(String[] args) { System.out.println("Stub"); } }\n',
        '.properties': '# Stub properties\n',
        # Go
        '.go': 'package main\n\nimport "fmt"\n\nfunc main() { fmt.Println("Hello from stub") }\n',
        # Rust
        '.rs': 'fn main() { println!("Hello from stub"); }\n',
        # Web
        '.html': '<html><body><h1>Stub</h1></body></html>',
        '.css': '/* Stub */\n',
        # Shell
        '.sh': '#!/bin/sh\necho "Hello from stub"\n',
        # Other
        '.md': '# Stub\n',
    }

    if name == 'requirements':
        return 'flask==3.0.0\n'
    if name == 'package':
        return '{"name": "stub", "version": "1.0.0"}\n'
    if name == 'pom':
        return '<?xml version="1.0"?><project/>'
    if name == 'application':
        return 'spring.application.name=stub\n'
    if name == 'Dockerfile':
        return 'FROM scratch\n'
    if name == '.dockerignore':
        return '*.log\n.git\n'

    return stubs.get(ext, f'# Stub file: {filename}\n')


def _get_client() -> docker.DockerClient:
    try:
        return docker.from_env(timeout=settings.DOCKER_BUILD_TIMEOUT)
    except DockerException as e:
        raise RuntimeError(f"无法连接 Docker 守护进程，请确认 Docker 已安装并运行: {e}")


def check_docker_available() -> dict:
    """检查 Docker 是否可用。"""
    if not settings.DOCKER_ENABLED:
        return {"available": False, "reason": "系统配置未启用 Docker 执行"}
    try:
        client = _get_client()
        info = client.ping()
        return {"available": True, "ping": info, "version": client.version().get("Version")}
    except Exception as e:
        return {"available": False, "reason": str(e)}


def lint_dockerfile(dockerfile_content: str) -> dict:
    """静态检查 Dockerfile 语法（基础规则检查，不依赖 Docker）。"""
    issues = []
    if not dockerfile_content or not dockerfile_content.strip():
        return {"valid": False, "issues": ["Dockerfile 内容为空"]}
    lines = dockerfile_content.strip().splitlines()
    has_from = any(l.strip().upper().startswith("FROM") for l in lines)
    if not has_from:
        issues.append("缺少 FROM 指令")
    # 检查 latest 标签
    for i, l in enumerate(lines, 1):
        s = l.strip()
        if s.upper().startswith("FROM") and s.endswith(":latest"):
            issues.append(f"第{i}行: 不建议使用 :latest 标签，请指定具体版本")
        if s.upper().startswith("RUN") and "apt-get install" in s and "rm -rf /var/lib/apt/lists" not in dockerfile_content:
            issues.append(f"第{i}行: apt-get install 后建议清理缓存以减小镜像体积")
    # 检查是否以 root 运行
    has_user = any(l.strip().upper().startswith("USER") for l in lines)
    if not has_user:
        issues.append("未设置 USER 指令，建议以非 root 用户运行以提升安全性")
    return {"valid": has_from, "issues": issues}


def build_image(
    db: Session,
    generation: Generation,
    image_tag: Optional[str] = None,
) -> TestLog:
    """构建镜像。"""
    tag = image_tag or f"dockerfile-gen/proj{generation.project_id}-gen{generation.id}:{uuid.uuid4().hex[:8]}"
    log = TestLog(
        generation_id=generation.id,
        test_type="build",
        image_tag=tag,
        status="running",
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    if not settings.DOCKER_ENABLED:
        log.status = "failed"
        log.error_message = "系统未启用 Docker 执行"
        db.commit()
        return log

    start = time.time()
    try:
        client = _get_client()
        # 写入临时构建上下文
        with tempfile.TemporaryDirectory() as ctx:
            dockerfile_path = os.path.join(ctx, "Dockerfile")
            with open(dockerfile_path, "w", encoding="utf-8") as f:
                f.write(generation.dockerfile_content or "")
            # 为 COPY 指令创建占位文件，使无源码时也能构建
            stub_files = _create_stub_files(ctx, generation.dockerfile_content or "")
            if stub_files:
                logger.info(f"Created {len(stub_files)} stub files for build context")
            # 若有 compose 同时存在，不影响 build
            image, build_logs = client.images.build(
                path=ctx, dockerfile="Dockerfile", tag=tag, rm=True, forcerm=True,
                timeout=settings.DOCKER_BUILD_TIMEOUT,
            )
            output_chunks = []
            for chunk in build_logs:
                if "stream" in chunk:
                    output_chunks.append(chunk["stream"])
                elif "error" in chunk:
                    output_chunks.append(chunk["error"])
            output = "".join(output_chunks)
            log.log_output = output[-20000:]  # 截断保留最后 20k 字符
            log.exit_code = 0
            log.status = "success"
            log.duration_ms = int((time.time() - start) * 1000)
            db.commit()
            logger.info(f"Docker 构建成功 tag={tag} 耗时={log.duration_ms}ms")
    except BuildError as e:
        log.status = "failed"
        log.exit_code = 1
        log.duration_ms = int((time.time() - start) * 1000)
        log.error_message = str(e)[:5000]
        log.log_output = "".join([str(c.get("stream", "")) for c in (e.build_log or [])])[-20000:] if e.build_log else None
        db.commit()
        logger.error(f"Docker 构建失败: {e}")
    except (ContainerError, APIError, DockerException) as e:
        log.status = "failed"
        log.exit_code = 1
        log.duration_ms = int((time.time() - start) * 1000)
        log.error_message = str(e)[:5000]
        db.commit()
        logger.error(f"Docker 构建异常: {e}")
    except Exception as e:
        log.status = "failed"
        log.exit_code = 1
        log.duration_ms = int((time.time() - start) * 1000)
        log.error_message = f"未预期错误: {e}"[:5000]
        db.commit()
        logger.error(f"Docker 构建未预期错误: {e}")
    db.refresh(log)
    return log


def run_container(
    db: Session,
    generation: Generation,
    image_tag: Optional[str] = None,
    command: Optional[str] = None,
) -> TestLog:
    """运行容器测试。"""
    tag = image_tag
    if not tag:
        # 取该生成记录最近一次成功的 build 日志的镜像
        last_build = (
            db.query(TestLog)
            .filter(TestLog.generation_id == generation.id, TestLog.test_type == "build", TestLog.status == "success")
            .order_by(TestLog.id.desc())
            .first()
        )
        tag = last_build.image_tag if last_build else None
    if not tag:
        log = TestLog(
            generation_id=generation.id, test_type="run", status="failed",
            error_message="没有可用的构建镜像，请先构建",
        )
        db.add(log)
        db.commit()
        return log

    log = TestLog(
        generation_id=generation.id,
        test_type="run",
        image_tag=tag,
        status="running",
    )
    db.add(log)
    db.commit()
    db.refresh(log)

    if not settings.DOCKER_ENABLED:
        log.status = "failed"
        log.error_message = "系统未启用 Docker 执行"
        db.commit()
        return log

    start = time.time()
    container_id = None
    try:
        client = _get_client()
        container = client.containers.run(
            image=tag,
            command=command.split() if command else None,
            detach=True,
        )
        container_id = container.id[:12]
        log.container_id = container_id
        db.commit()

        # Poll for container exit with timeout
        exit_code = -1
        deadline = time.time() + settings.DOCKER_RUN_TIMEOUT
        while time.time() < deadline:
            try:
                container.reload()
                attrs = container.attrs
                state = attrs.get("State", {})
                if not state.get("Running", True):
                    exit_code = state.get("ExitCode", -1)
                    break
            except Exception:
                break
            time.sleep(0.5)
        else:
            # Timeout reached
            try:
                container.stop(timeout=5)
                container.reload()
                exit_code = container.attrs.get("State", {}).get("ExitCode", -1)
            except Exception:
                exit_code = -1
            log.status = "timeout"
        logs = container.logs(stdout=True, stderr=True, timestamps=True).decode("utf-8", errors="replace")
        log.log_output = logs[-20000:]
        log.exit_code = exit_code
        if log.status != "timeout":
            log.status = "success" if exit_code == 0 else "failed"
        log.duration_ms = int((time.time() - start) * 1000)
        try:
            container.remove(force=True)
        except Exception:
            pass
        db.commit()
        logger.info(f"Docker 运行完成 tag={tag} exit={exit_code} 耗时={log.duration_ms}ms")
    except Exception as e:
        log.status = "failed"
        log.exit_code = 1
        log.duration_ms = int((time.time() - start) * 1000)
        log.error_message = str(e)[:5000]
        db.commit()
        logger.error(f"Docker 运行异常: {e}")
    db.refresh(log)
    return log
