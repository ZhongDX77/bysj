"""认证相关接口。"""
from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas.common import ApiResponse, TokenInfo
from ..schemas.user import UserCreate, UserLogin, UserOut
from ..services import auth_service
from ..core.deps import get_current_user
from ..models.user import User

router = APIRouter()


@router.post("/register", response_model=ApiResponse[UserOut], summary="用户注册")
def register(payload: UserCreate, db: Session = Depends(get_db)):
    data = auth_service.register(db, payload)
    return ApiResponse.ok(data, "注册成功")


@router.post("/login", response_model=ApiResponse[TokenInfo], summary="用户登录")
def login(payload: UserLogin, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else None
    data = auth_service.login(db, payload, ip=ip)
    return ApiResponse.ok(data, "登录成功")


@router.get("/me", response_model=ApiResponse[UserOut], summary="获取当前用户")
def me(user: User = Depends(get_current_user)):
    return ApiResponse.ok(user.to_dict())


@router.put("/password", response_model=ApiResponse, summary="修改密码")
def change_password(old_password: str, new_password: str,
                    user: User = Depends(get_current_user),
                    db: Session = Depends(get_db)):
    from ..core.security import verify_password, hash_password
    if not verify_password(old_password, user.password_hash):
        return ApiResponse.fail("原密码错误")
    user.password_hash = hash_password(new_password)
    db.commit()
    return ApiResponse.ok(message="密码修改成功")
