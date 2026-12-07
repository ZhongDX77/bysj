"""API 路由聚合。"""
from fastapi import APIRouter
from . import auth, projects, parse, generate, execute, history, system

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(projects.router, prefix="/projects", tags=["项目管理"])
api_router.include_router(parse.router, prefix="/parse", tags=["技术栈解析"])
api_router.include_router(generate.router, prefix="/generate", tags=["生成与优化"])
api_router.include_router(execute.router, prefix="/execute", tags=["Docker执行"])
api_router.include_router(history.router, prefix="/history", tags=["历史记录"])
api_router.include_router(system.router, prefix="/system", tags=["系统"])

__all__ = ["api_router"]
