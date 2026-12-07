"""Docker Compose 生成服务。"""
from __future__ import annotations
from typing import Optional
from sqlalchemy.orm import Session
from . import llm_service, prompt_service
from ..models.project import Project
from ..models.generation import Generation
from ..utils.logger import logger
from .prompt_service import PROMPT_VERSION
from ..config import settings


def generate_compose(
    db: Session,
    project: Project,
    tech_stack: Optional[dict] = None,
    services: Optional[list] = None,
    ports: Optional[dict] = None,
    extra_instructions: Optional[str] = None,
    base_image: Optional[str] = None,
    expose_port: Optional[int] = None,
    run_command: Optional[str] = None,
    env_vars: Optional[dict] = None,
) -> Generation:
    """调用 LLM 生成 docker-compose.yml。"""
    ts = tech_stack or project.tech_stack or {}
    system, user = prompt_service.build_compose_prompt(
        project_name=project.name,
        project_description=project.project_description or project.description,
        tech_stack=ts,
        base_image=base_image or "由 Dockerfile 决定",
        expose_port=expose_port,
        run_command=run_command or "",
        env_vars=env_vars or {},
        services=services or [],
        ports=ports,
        extra_instructions=extra_instructions,
    )
    gen = Generation(
        project_id=project.id,
        gen_type="compose",
        prompt_version=PROMPT_VERSION,
        model_name=settings.LLM_MODEL,
    )
    try:
        result = llm_service.chat_json(system, user)
        data = result["data"]
        gen.compose_content = data.get("compose", "")
        gen.dockerfile_content = None
        gen.tokens_used = result["usage"].get("total_tokens")
        gen.latency_ms = result["latency_ms"]
        gen.success = "success"
        gen.extra = {
            "services": data.get("services", []),
            "networks": data.get("networks", []),
            "volumes": data.get("volumes", []),
            "ports_mapping": data.get("ports_mapping", {}),
            "notes": data.get("notes", []),
        }
        db.add(gen)
        db.commit()
        db.refresh(gen)
        logger.info(f"Compose 生成成功 project_id={project.id} gen_id={gen.id}")
        return gen
    except Exception as e:
        logger.error(f"Compose 生成失败 project_id={project.id}: {e}")
        gen.success = "failed"
        gen.error_message = str(e)
        db.add(gen)
        db.commit()
        db.refresh(gen)
        raise
