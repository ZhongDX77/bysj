"""系统接口：健康检查、仪表盘、用户管理。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from ..database import get_db
from ..config import settings
from ..schemas.common import ApiResponse
from ..core.deps import get_current_user, require_admin
from ..models.user import User
from ..models.project import Project
from ..models.generation import Generation
from ..models.test_log import TestLog
from ..services import llm_service, docker_service

router = APIRouter()


@router.get("/health", response_model=ApiResponse, summary="健康检查")
def health():
    return ApiResponse.ok({
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "debug": settings.DEBUG,
    })


@router.get("/status", response_model=ApiResponse, summary="系统状态")
def system_status(user: User = Depends(get_current_user)):
    return ApiResponse.ok({
        "llm": llm_service.health_check(),
        "docker": docker_service.check_docker_available(),
    })


@router.get("/dashboard", response_model=ApiResponse, summary="管理员仪表盘")
def dashboard(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    return ApiResponse.ok({
        "users": db.query(func.count(User.id)).scalar(),
        "projects": db.query(func.count(Project.id)).scalar(),
        "generations": db.query(func.count(Generation.id)).scalar(),
        "tests": db.query(func.count(TestLog.id)).scalar(),
    })


@router.get("/users", response_model=ApiResponse, summary="用户列表(管理员)")
def list_users(user: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.id.desc()).all()
    return ApiResponse.ok([u.to_dict() for u in users])


@router.put("/users/{user_id}/role", response_model=ApiResponse, summary="修改用户角色(管理员)")
def update_user_role(user_id: int, role: str,
                     admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if role not in ("admin", "user"):
        raise HTTPException(status_code=400, detail="角色只能是 admin 或 user")
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="用户不存在")
    u.role = role
    db.commit()
    return ApiResponse.ok(u.to_dict(), "角色更新成功")


@router.put("/users/{user_id}/active", response_model=ApiResponse, summary="启用/禁用用户(管理员)")
def toggle_user_active(user_id: int, is_active: bool,
                       admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="用户不存在")
    u.is_active = is_active
    db.commit()
    return ApiResponse.ok(u.to_dict(), "状态更新成功")
