"""认证服务：注册、登录、操作日志。"""
from datetime import datetime
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from ..models.user import User
from ..models.test_log import OperationLog
from ..schemas.user import UserCreate, UserLogin
from ..core.security import hash_password, verify_password, create_access_token


def register(db: Session, payload: UserCreate) -> dict:
    if db.query(User).filter(User.username == payload.username).first():
        raise HTTPException(status_code=400, detail="用户名已被注册")
    user = User(
        username=payload.username,
        password_hash=hash_password(payload.password),
        email=payload.email,
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user.to_dict()


def login(db: Session, payload: UserLogin, ip: str = None) -> dict:
    user = db.query(User).filter(User.username == payload.username).first()
    success = bool(user) and verify_password(payload.password, user.password_hash)
    log = OperationLog(
        user_id=user.id if user else None,
        username=payload.username,
        action="login",
        resource="auth",
        detail=f"用户 {payload.username} 登录",
        ip=ip,
        success=success,
    )
    db.add(log)
    db.commit()
    if not success:
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="账号已被禁用")
    user.last_login_at = datetime.utcnow()
    db.commit()
    token = create_access_token(
        str(user.id), extra={"username": user.username, "role": user.role}
    )
    return {"access_token": token, "token_type": "bearer", "user": user.to_dict()}


def log_operation(db: Session, user: User, action: str, resource: str, detail: str = "", ip: str = None, success: bool = True):
    """记录敏感操作日志。"""
    log = OperationLog(
        user_id=user.id,
        username=user.username,
        action=action,
        resource=resource,
        detail=detail,
        ip=ip,
        success=success,
    )
    db.add(log)
    db.commit()
