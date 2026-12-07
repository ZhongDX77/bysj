"""通用响应模型。"""
from typing import Any, Optional, Generic, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: int = Field(0, description="0 表示成功，非 0 表示错误")
    message: str = Field("success", description="提示信息")
    data: Optional[T] = None

    @classmethod
    def ok(cls, data: Any = None, message: str = "success") -> "ApiResponse":
        return cls(code=0, message=message, data=data)

    @classmethod
    def fail(cls, message: str = "failed", code: int = 1, data: Any = None) -> "ApiResponse":
        return cls(code=code, message=message, data=data)


class TokenInfo(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Optional[dict] = None


class PageResponse(BaseModel):
    """分页响应。"""
    total: int = 0
    page: int = 1
    page_size: int = 10
    items: list = []
