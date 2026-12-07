"""Docker 执行接口：lint / build / run。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas.common import ApiResponse
from ..schemas.generation import ExecuteRequest, TestLogOut
from ..core.deps import get_current_user
from ..models.user import User
from ..models.project import Project
from ..models.generation import Generation
from ..services import docker_service

router = APIRouter()


def _get_generation(db: Session, generation_id: int, user: User) -> Generation:
    gen = db.query(Generation).join(Project).filter(
        Generation.id == generation_id, Project.user_id == user.id
    ).first()
    if not gen:
        raise HTTPException(status_code=404, detail="生成记录不存在")
    return gen


@router.get("/status", response_model=ApiResponse, summary="Docker 可用性检查")
def docker_status(user: User = Depends(get_current_user)):
    return ApiResponse.ok(docker_service.check_docker_available())


@router.post("/lint", response_model=ApiResponse, summary="Dockerfile 静态检查")
def lint(generation_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    gen = _get_generation(db, generation_id, user)
    if not gen.dockerfile_content:
        raise HTTPException(status_code=400, detail="该生成记录无 Dockerfile 内容")
    return ApiResponse.ok(docker_service.lint_dockerfile(gen.dockerfile_content))


@router.post("/build", response_model=ApiResponse[TestLogOut], summary="构建镜像")
def build(payload: ExecuteRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    gen = _get_generation(db, payload.generation_id, user)
    if not gen.dockerfile_content:
        raise HTTPException(status_code=400, detail="该生成记录无 Dockerfile 内容，无法构建")
    log = docker_service.build_image(db, gen, payload.image_tag)
    return ApiResponse.ok(log.to_dict(), "构建完成")


@router.post("/run", response_model=ApiResponse[TestLogOut], summary="运行容器测试")
def run(payload: ExecuteRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    gen = _get_generation(db, payload.generation_id, user)
    log = docker_service.run_container(db, gen, payload.image_tag, payload.run_command)
    return ApiResponse.ok(log.to_dict(), "运行完成")
