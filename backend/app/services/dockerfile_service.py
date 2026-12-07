"""Dockerfile 生成服务。"""
from __future__ import annotations
import time
from typing import Optional
from sqlalchemy.orm import Session
from . import llm_service, prompt_service
from ..models.project import Project
from ..models.generation import Generation
from ..utils.logger import logger
from .prompt_service import PROMPT_VERSION


def generate_dockerfile(
    db: Session,
    project: Project,
    tech_stack: Optional[dict] = None,
    base_image_preference: Optional[str] = None,
    expose_port: Optional[int] = None,
    extra_instructions: Optional[str] = None,
) -> Generation:
    """调用 LLM 生成 Dockerfile，并持久化生成记录。"""
    ts = tech_stack or project.tech_stack or {}
    system, user = prompt_service.build_dockerfile_prompt(
        project_name=project.name,
        project_description=project.project_description or project.description,
        tech_stack=ts,
        base_image_preference=base_image_preference,
        expose_port=expose_port,
        extra_instructions=extra_instructions,
    )
    gen = Generation(
        project_id=project.id,
        gen_type="dockerfile",
        prompt_version=PROMPT_VERSION,
        model_name=llm_service.get_client().base_url.host if False else None,  # 占位
    )
    try:
        result = llm_service.chat_json(system, user)
        data = result["data"]
        gen.dockerfile_content = data.get("dockerfile", "")
        gen.compose_content = None
        gen.tokens_used = result["usage"].get("total_tokens")
        gen.latency_ms = result["latency_ms"]
        gen.success = "success"
        gen.model_name = _model_name()
        gen.extra = {
            "base_image": data.get("base_image"),
            "expose_port": data.get("expose_port"),
            "build_steps": data.get("build_steps", []),
            "run_command": data.get("run_command"),
            "env_vars": data.get("env_vars", {}),
            "notes": data.get("notes", []),
        }
        # 更新项目状态
        project.status = "generated"
        db.add(gen)
        db.commit()
        db.refresh(gen)
        logger.info(f"Dockerfile 生成成功 project_id={project.id} gen_id={gen.id}")
        return gen
    except Exception as e:
        logger.error(f"Dockerfile 生成失败 project_id={project.id}: {e}")
        gen.success = "failed"
        gen.error_message = str(e)
        gen.model_name = _model_name()
        db.add(gen)
        db.commit()
        db.refresh(gen)
        raise


def _model_name() -> str:
    from ..config import settings
    return settings.LLM_MODEL
