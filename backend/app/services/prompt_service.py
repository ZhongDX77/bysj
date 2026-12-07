"""提示词模板服务（提示工程核心）。

针对 Dockerfile 生成、Docker Compose 生成、配置优化建议三类任务，
分别设计结构化的提示词模板，引导 LLM 输出规范、可用、可解析的结果。

提示词设计要点：
1. 角色 + 任务 + 输入上下文 + 约束 + 输出格式（JSON）
2. 融入 Dockerfile / Compose 最佳实践与多语言适配知识
3. 强制 JSON 输出，便于后端解析与异常处理
4. 通过 few-shot 风格的约束降低不确定性
"""
from __future__ import annotations
import json
from typing import Any, Optional

PROMPT_VERSION = "v1.2"


# ============ Dockerfile 生成提示词 ============
DOCKERFILE_SYSTEM = """你是一名资深 DevOps 与容器化专家，精通 Dockerfile 规范与多语言技术栈容器化最佳实践。
你的任务是根据用户提供的技术栈信息，生成一个高质量、可直接使用的 Dockerfile。

必须遵循的 Dockerfile 最佳实践：
1. 优先选择官方精简基础镜像（如 python:3.11-slim、node:20-alpine、eclipse-temurin:17-jre-alpine）。
2. 合并 RUN 指令以减少镜像层数；使用 && 串联命令并及时清理 apt/apk 缓存。
3. 利用构建缓存：先 COPY 依赖清单文件并安装依赖，再 COPY 源码。
4. 以非 root 用户运行应用（创建 app 用户）。
5. 使用 .dockerignore 的理念，避免拷入无关文件（可在注释中提示）。
6. 明确声明 EXPOSE 端口与 ENTRYPOINT/CMD。
7. 针对多阶段构建：编译型语言（Java/Go）应使用 builder 阶段，仅将产物拷入运行镜像。
8. 设置合理的工作目录 WORKDIR /app。
9. 不要使用 latest 标签的基础镜像，需指定具体版本。

输出要求：严格输出 JSON，不要包含任何额外解释或 markdown 代码块标记。"""

DOCKERFILE_USER_TMPL = """请为以下项目生成 Dockerfile。

【项目信息】
- 名称：{project_name}
- 描述：{project_description}

【解析得到的技术栈】
{tech_stack_json}

【生成选项】
- 基础镜像偏好：{base_image_preference}
- 暴露端口：{expose_port}
- 额外要求：{extra_instructions}

请输出如下 JSON（仅输出 JSON 本身）：
{{
  "dockerfile": "<完整 Dockerfile 内容字符串>",
  "base_image": "<使用的基础镜像>",
  "expose_port": <端口号或 null>,
  "build_steps": ["<构建阶段说明1>", "..."],
  "run_command": "<默认启动命令>",
  "env_vars": {{"KEY": "VALUE"}},
  "notes": ["<给用户的提示，如需创建 .dockerignore 等>"]
}}"""


# ============ Docker Compose 生成提示词 ============
COMPOSE_SYSTEM = """你是一名 Docker Compose 编排专家。任务是根据项目信息生成 docker-compose.yml，定义服务、网络、卷等配置。

必须遵循的最佳实践：
1. 使用 version 字段省略（compose spec 已不再需要 version）或写 "3.9"。
2. 主服务使用 build 指向当前目录的 Dockerfile，并设置合理的 container_name。
3. 依赖的外部服务（如 mysql/redis/mongodb/postgres）作为独立 service 定义，使用官方镜像并指定版本。
4. 服务间用 depends_on 表达依赖，并配置 healthcheck 确保就绪。
5. 通过 volumes 做数据持久化，ports 做端口映射。
6. 使用 environment 或 env_file 管理环境变量，敏感信息用 ${VAR} 引用。
7. 设置 restart: unless-stopped。
8. 网络使用自定义 network。

输出要求：严格输出 JSON，不要包含任何额外解释或 markdown 代码块标记。"""

COMPOSE_USER_TMPL = """请为以下项目生成 docker-compose.yml。

【项目信息】
- 名称：{project_name}
- 描述：{project_description}

【技术栈】
{tech_stack_json}

【主服务信息】
- 基础镜像：{base_image}
- 暴露端口：{expose_port}
- 启动命令：{run_command}
- 环境变量：{env_vars_json}

【附加服务需求】
{services}

【端口映射覆盖】
{ports}

【额外要求】
{extra_instructions}

请输出如下 JSON（仅输出 JSON 本身）：
{{
  "compose": "<完整 docker-compose.yml 内容字符串>",
  "services": ["<服务名1>", "..."],
  "networks": ["<网络名>"],
  "volumes": ["<卷名>"],
  "ports_mapping": {{"service": "host:container"}},
  "notes": ["<提示信息>"]
}}"""


# ============ 优化建议提示词 ============
OPTIMIZE_SYSTEM = """你是一名 Dockerfile 与 Compose 优化专家。任务是对用户提供的 Dockerfile / docker-compose.yml 进行分析，
从镜像大小、构建缓存、安全性、最佳实践、运行时配置等维度给出可执行的优化建议，并可输出优化后的完整内容。

评估维度：
- layer_cache（构建缓存与层合并）
- size（镜像体积优化）
- security（非 root 用户、最小权限、不使用 latest）
- best_practice（多阶段构建、.dockerignore、固定版本）
- runtime（健康检查、重启策略、资源限制）

评分标准：满分 100 分，按各维度完成度综合打分。

输出要求：严格输出 JSON，不要包含任何额外解释或 markdown 代码块标记。"""

OPTIMIZE_USER_TMPL = """请分析以下配置文件并给出优化建议。

【技术栈】
{tech_stack_json}

【待优化 Dockerfile】
```dockerfile
{dockerfile}
```

【待优化 docker-compose.yml】
```yaml
{compose}
```

请输出如下 JSON（仅输出 JSON 本身）：
{{
  "score": <0-100 整数>,
  "suggestions": [
    {{
      "category": "layer_cache|size|security|best_practice|runtime",
      "severity": "info|warning|critical",
      "title": "<建议标题>",
      "description": "<详细说明>",
      "before_snippet": "<修改前片段，可为空>",
      "after_snippet": "<修改后片段，可为空>"
    }}
  ],
  "optimized_dockerfile": "<优化后的完整 Dockerfile，若无 Dockerfile 则为空字符串>",
  "optimized_compose": "<优化后的完整 compose，若无 compose 则为空字符串>",
  "summary": "<总体评价>"
}}"""


# ============ 技术栈解析提示词 ============
PARSE_SYSTEM = """你是一名技术栈识别专家。任务是根据用户提供的项目描述或文件清单，识别项目的技术栈信息，
为后续 Dockerfile 生成提供结构化输入。

你需要识别：主语言及版本、框架、包管理器、构建工具、启动入口、监听端口、关键依赖、依赖的外部服务、环境变量等。
若信息不足，请基于常见经验给出最可能的推断，并在 notes 中说明假设。

输出要求：严格输出 JSON，不要包含任何额外解释或 markdown 代码块标记。"""

PARSE_USER_TMPL = """请识别以下项目的技术栈信息。

【项目描述】
{project_description}

【识别到的配置文件】
{file_names}

请输出如下 JSON（仅输出 JSON 本身）：
{{
  "language": "<主语言：Python/Node.js/Java/Go/Ruby/PHP/其它>",
  "language_version": "<版本，未知为 null>",
  "framework": "<框架名，未知为 null>",
  "package_manager": "<pip/npm/yarn/maven/gradle/bundler/composer 等>",
  "runtime": "<运行时，如 node/jvm/python>",
  "build_tool": "<构建工具，可为 null>",
  "entrypoint": "<启动入口，如 app.py / dist/main.js / target/app.jar>",
  "port": <监听端口整数，未知为 null>,
  "dependencies": ["<关键依赖1>", "..."],
  "env_vars": {{"KEY": "默认值或占位"}},
  "services": ["<依赖的外部服务，如 mysql/redis>"],
  "notes": "<说明与假设>"
}}"""


def build_dockerfile_prompt(
    project_name: str,
    project_description: str,
    tech_stack: dict,
    base_image_preference: Optional[str] = None,
    expose_port: Optional[int] = None,
    extra_instructions: Optional[str] = None,
) -> tuple[str, str]:
    """构建 Dockerfile 生成的 system/user 提示词。"""
    user = DOCKERFILE_USER_TMPL.format(
        project_name=project_name or "未命名项目",
        project_description=project_description or "无",
        tech_stack_json=json.dumps(tech_stack or {}, ensure_ascii=False, indent=2),
        base_image_preference=base_image_preference or "自动选择（优先 slim/alpine）",
        expose_port=expose_port if expose_port else "根据技术栈自动推断",
        extra_instructions=extra_instructions or "无",
    )
    return DOCKERFILE_SYSTEM, user


def build_compose_prompt(
    project_name: str,
    project_description: str,
    tech_stack: dict,
    base_image: str,
    expose_port: Optional[int],
    run_command: str,
    env_vars: dict,
    services: list,
    ports: Optional[dict] = None,
    extra_instructions: Optional[str] = None,
) -> tuple[str, str]:
    """构建 Compose 生成的提示词。"""
    services_str = "、".join(services) if services else "无（仅主服务）"
    ports_str = json.dumps(ports, ensure_ascii=False) if ports else "无"
    user = COMPOSE_USER_TMPL.format(
        project_name=project_name or "未命名项目",
        project_description=project_description or "无",
        tech_stack_json=json.dumps(tech_stack or {}, ensure_ascii=False, indent=2),
        base_image=base_image or "由 Dockerfile 决定",
        expose_port=expose_port or "由 Dockerfile 决定",
        run_command=run_command or "由 Dockerfile CMD 决定",
        env_vars_json=json.dumps(env_vars or {}, ensure_ascii=False),
        services=services_str,
        ports=ports_str,
        extra_instructions=extra_instructions or "无",
    )
    return COMPOSE_SYSTEM, user


def build_optimize_prompt(
    tech_stack: dict,
    dockerfile: str,
    compose: str,
) -> tuple[str, str]:
    """构建优化建议提示词。"""
    user = OPTIMIZE_USER_TMPL.format(
        tech_stack_json=json.dumps(tech_stack or {}, ensure_ascii=False, indent=2),
        dockerfile=dockerfile or "(无 Dockerfile)",
        compose=compose or "(无 compose)",
    )
    return OPTIMIZE_SYSTEM, user


def build_parse_prompt(
    project_description: str,
    file_names: Optional[list] = None,
) -> tuple[str, str]:
    """构建技术栈解析提示词。"""
    user = PARSE_USER_TMPL.format(
        project_description=project_description or "无",
        file_names="、".join(file_names) if file_names else "无",
    )
    return PARSE_SYSTEM, user
