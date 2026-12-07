"""Dockerfile / Compose 生成与优化接口。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas.common import ApiResponse
from ..schemas.generation import (
    GenerateRequest, ComposeRequest, OptimizeRequest,
    GenerationOut, OptimizeOut,
)
from ..core.deps import get_current_user
from ..models.user import User
from ..models.project import Project
from ..models.generation import Generation
from ..services import dockerfile_service, compose_service, optimize_service

router = APIRouter()


def _get_project(db: Session, project_id: int, user: User) -> Project:
    proj = db.query(Project).filter(Project.id == project_id, Project.user_id == user.id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    return proj


@router.post("/dockerfile", response_model=ApiResponse[GenerationOut], summary="生成 Dockerfile")
def gen_dockerfile(payload: GenerateRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not payload.project_id:
        raise HTTPException(status_code=400, detail="缺少 project_id")
    project = _get_project(db, payload.project_id, user)
    if not project.tech_stack:
        raise HTTPException(status_code=400, detail="项目尚未完成技术栈解析，请先调用 /parse")
    try:
        gen = dockerfile_service.generate_dockerfile(
            db, project,
            tech_stack=payload.tech_stack,
            base_image_preference=payload.base_image_preference,
            expose_port=payload.expose_port,
            extra_instructions=payload.extra_instructions,
        )
        return ApiResponse.ok(gen.to_dict(), "Dockerfile 生成成功")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {e}")


@router.post("/compose", response_model=ApiResponse[GenerationOut], summary="生成 Docker Compose")
def gen_compose(payload: ComposeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not payload.project_id:
        raise HTTPException(status_code=400, detail="缺少 project_id")
    project = _get_project(db, payload.project_id, user)
    if not project.tech_stack:
        raise HTTPException(status_code=400, detail="项目尚未完成技术栈解析，请先调用 /parse")
    # 尝试从最近一次 dockerfile 生成记录提取基础信息
    last = (
        db.query(Generation)
        .filter(Generation.project_id == project.id, Generation.gen_type == "dockerfile", Generation.success == "success")
        .order_by(Generation.id.desc())
        .first()
    )
    base_image = (last.extra or {}).get("base_image") if last and last.extra else None
    expose_port = (last.extra or {}).get("expose_port") if last and last.extra else None
    run_command = (last.extra or {}).get("run_command") if last and last.extra else None
    env_vars = (last.extra or {}).get("env_vars") if last and last.extra else {}
    try:
        gen = compose_service.generate_compose(
            db, project,
            tech_stack=payload.tech_stack,
            services=payload.services,
            ports=payload.ports,
            extra_instructions=payload.extra_instructions,
            base_image=base_image,
            expose_port=expose_port,
            run_command=run_command,
            env_vars=env_vars,
        )
        return ApiResponse.ok(gen.to_dict(), "Docker Compose 生成成功")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成失败: {e}")


@router.post("/optimize", response_model=ApiResponse, summary="配置优化建议")
def optimize(payload: OptimizeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        result = optimize_service.optimize(
            db,
            generation_id=payload.generation_id,
            dockerfile=payload.dockerfile,
            compose=payload.compose,
            tech_stack=payload.tech_stack,
        )
        return ApiResponse.ok(result, "优化分析完成")
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"优化失败: {e}")


@router.get("/generations/{generation_id}", response_model=ApiResponse[GenerationOut], summary="获取生成记录详情")
def get_generation(generation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    gen = db.query(Generation).join(Project).filter(
        Generation.id == generation_id, Project.user_id == user.id
    ).first()
    if not gen:
        raise HTTPException(status_code=404, detail="生成记录不存在")
    data = gen.to_dict()
    data["optimizations"] = [o.to_dict() for o in gen.optimizations]
    return ApiResponse.ok(data)
