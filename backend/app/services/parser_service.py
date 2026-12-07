"""技术栈解析与输入处理服务。

采用「规则识别 + LLM 推断」双重机制：
1. 基于文件名/扩展名的规则识别：快速、确定性地识别语言与包管理器。
2. 当规则信息不足或用户仅提供文字描述时，调用 LLM 进行推断。
3. 合并两者结果，保证结构化输出。
"""
from __future__ import annotations
import os
import json
from typing import Optional
from . import llm_service, prompt_service
from ..utils.logger import logger


# ===== 规则表：配置文件 -> 技术栈识别 =====
# 每条规则: 文件名 -> (language, package_manager, framework_hint_fn)
RULES = {
    # Python
    "requirements.txt": ("Python", "pip", None),
    "Pipfile": ("Python", "pipenv", None),
    "pyproject.toml": ("Python", "pip", None),
    "setup.py": ("Python", "pip", None),
    "poetry.lock": ("Python", "poetry", None),
    "app.py": ("Python", "pip", "Flask"),
    "manage.py": ("Python", "pip", "Django"),
    # Node.js
    "package.json": ("Node.js", "npm", None),
    "package-lock.json": ("Node.js", "npm", None),
    "yarn.lock": ("Node.js", "yarn", None),
    "pnpm-lock.yaml": ("Node.js", "pnpm", None),
    # Java
    "pom.xml": ("Java", "maven", None),
    "build.gradle": ("Java", "gradle", None),
    "build.gradle.kts": ("Java", "gradle", None),
    # Go
    "go.mod": ("Go", "go-modules", None),
    "go.sum": ("Go", "go-modules", None),
    # Ruby
    "Gemfile": ("Ruby", "bundler", None),
    "Gemfile.lock": ("Ruby", "bundler", None),
    # PHP
    "composer.json": ("PHP", "composer", None),
    # Rust
    "Cargo.toml": ("Rust", "cargo", None),
    "Cargo.lock": ("Rust", "cargo", None),
    # .NET
    "*.csproj": (".NET", "nuget", None),
    # Docker
    "Dockerfile": ("Dockerfile", None, None),
    "docker-compose.yml": ("Docker-Compose", None, None),
}

# 文件名包含的框架线索
FRAMEWORK_HINTS = {
    "flask": "Flask",
    "django": "Django",
    "fastapi": "FastAPI",
    "tornado": "Tornado",
    "express": "Express",
    "koa": "Koa",
    "nest": "NestJS",
    "next": "Next.js",
    "nuxt": "Nuxt.js",
    "vue": "Vue",
    "react": "React",
    "spring": "Spring Boot",
}


def detect_by_file_names(file_names: list) -> dict:
    """基于文件名列表进行规则识别。"""
    detected = {
        "language": None,
        "language_version": None,
        "framework": None,
        "package_manager": None,
        "runtime": None,
        "build_tool": None,
        "entrypoint": None,
        "port": None,
        "dependencies": [],
        "env_vars": {},
        "detected_files": [],
        "services": [],
        "notes": None,
    }
    framework_candidates = set()
    for fname in file_names or []:
        base = os.path.basename(fname)
        low = base.lower()
        detected["detected_files"].append(base)
        if base in RULES:
            lang, pm, fw = RULES[base]
            if lang and not detected["language"]:
                detected["language"] = lang
            if pm and not detected["package_manager"]:
                detected["package_manager"] = pm
            if fw:
                framework_candidates.add(fw)
        # 通配 .csproj
        elif low.endswith(".csproj"):
            detected["language"] = ".NET"
            detected["package_manager"] = "nuget"
        # 扩展名兜底
        elif low.endswith(".py") and not detected["language"]:
            detected["language"] = "Python"
            detected["package_manager"] = detected["package_manager"] or "pip"
        elif low.endswith(".js") and not detected["language"]:
            detected["language"] = "Node.js"
            detected["package_manager"] = detected["package_manager"] or "npm"
        elif low.endswith(".java") and not detected["language"]:
            detected["language"] = "Java"
        elif low.endswith(".go") and not detected["language"]:
            detected["language"] = "Go"
        # 框架线索
        for key, fw in FRAMEWORK_HINTS.items():
            if key in low:
                framework_candidates.add(fw)
    if framework_candidates and not detected["framework"]:
        detected["framework"] = "、".join(sorted(framework_candidates))
    # 默认端口推断
    port_map = {"Flask": 5000, "Django": 8000, "FastAPI": 8000,
                "Express": 3000, "Koa": 3000, "NestJS": 3000,
                "Spring Boot": 8080, "Next.js": 3000, "Vue": 8080, "React": 3000}
    if detected["framework"]:
        for k, v in port_map.items():
            if k in detected["framework"]:
                detected["port"] = v
                break
    return detected


def parse_tech_stack(
    project_description: Optional[str] = None,
    file_names: Optional[list] = None,
    use_llm: bool = True,
) -> dict:
    """解析技术栈。

    优先用规则识别；当缺少文件信息或需要更丰富推断时，调用 LLM。
    返回完整 tech_stack dict。
    """
    rule_result = detect_by_file_names(file_names or [])
    has_file_info = bool(file_names)

    # 若规则已识别出语言且有文件信息，且无文字描述补充，直接返回规则结果
    if rule_result["language"] and not project_description and not use_llm:
        return rule_result

    # 调用 LLM 做推断
    if not use_llm:
        return rule_result
    try:
        system, user = prompt_service.build_parse_prompt(
            project_description=project_description, file_names=file_names
        )
        result = llm_service.chat_json(system, user)
        llm_data = result["data"]
        # 合并：LLM 优先，但规则识别的确定信息覆盖 LLM
        merged = {**rule_result, **{k: v for k, v in llm_data.items() if v not in (None, "", [], {})}}
        # 规则识别的确定信息以规则为准
        if rule_result["language"]:
            merged["language"] = rule_result["language"]
        if rule_result["package_manager"]:
            merged["package_manager"] = rule_result["package_manager"]
        merged["_llm_usage"] = result["usage"]
        merged["_latency_ms"] = result["latency_ms"]
        return merged
    except Exception as e:
        logger.error(f"LLM 技术栈解析失败，回退到规则结果: {e}")
        rule_result["notes"] = f"LLM 解析失败，使用规则识别结果。错误: {e}"
        return rule_result
