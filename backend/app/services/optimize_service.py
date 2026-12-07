"""配置优化建议服务。"""
from __future__ import annotations
from typing import Optional, List
from sqlalchemy.orm import Session
from . import llm_service, prompt_service
from ..models.generation import Generation, Optimization
from ..utils.logger import logger


def optimize(
    db: Session,
    generation_id: Optional[int] = None,
    dockerfile: Optional[str] = None,
    compose: Optional[str] = None,
    tech_stack: Optional[dict] = None,
) -> dict:
    """对 Dockerfile/Compose 进行优化分析。

    若提供 generation_id，则从数据库读取内容并保存优化建议；
    否则仅做即时分析返回结果。
    """
    gen: Optional[Generation] = None
    if generation_id:
        gen = db.query(Generation).filter(Generation.id == generation_id).first()
        if not gen:
            raise ValueError(f"生成记录 {generation_id} 不存在")
        dockerfile = dockerfile or gen.dockerfile_content or ""
        compose = compose or gen.compose_content or ""
        tech_stack = tech_stack or (gen.extra or {})

    system, user = prompt_service.build_optimize_prompt(
        tech_stack=tech_stack or {},
        dockerfile=dockerfile or "",
        compose=compose or "",
    )
    result = llm_service.chat_json(system, user)
    data = result["data"]
    suggestions = data.get("suggestions", [])

    saved: List[dict] = []
    if gen:
        # 清空旧建议
        db.query(Optimization).filter(Optimization.generation_id == gen.id).delete()
        for s in suggestions:
            opt = Optimization(
                generation_id=gen.id,
                category=s.get("category", "best_practice"),
                severity=s.get("severity", "info"),
                title=s.get("title", ""),
                description=s.get("description", ""),
                before_snippet=s.get("before_snippet"),
                after_snippet=s.get("after_snippet"),
                optimized_content=data.get("optimized_dockerfile") if gen.gen_type == "dockerfile" else data.get("optimized_compose"),
                score=data.get("score"),
            )
            db.add(opt)
            db.commit()
            db.refresh(opt)
            saved.append(opt.to_dict())

    return {
        "generation_id": gen.id if gen else None,
        "score": data.get("score"),
        "summary": data.get("summary"),
        "suggestions": saved if gen else suggestions,
        "optimized_dockerfile": data.get("optimized_dockerfile", ""),
        "optimized_compose": data.get("optimized_compose", ""),
        "tokens_used": result["usage"].get("total_tokens"),
        "latency_ms": result["latency_ms"],
    }
