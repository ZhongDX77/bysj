"""FastAPI 应用主入口。"""
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from .config import settings
from .database import Base, engine
from .api import api_router
from .utils.logger import logger


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动
    logger.info(f"启动 {settings.APP_NAME} v{settings.APP_VERSION}")
    os.makedirs(settings.WORKSPACE_DIR, exist_ok=True)
    os.makedirs(settings.LOG_DIR, exist_ok=True)
    # 自动建表（开发期使用；生产建议用 alembic 迁移）
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("数据库表已就绪")
    except Exception as e:
        logger.error(f"数据库初始化失败: {e}")
    yield
    logger.info("应用关闭")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="基于大语言模型（LLM）调用与提示工程的 Dockerfile 自动生成与优化系统",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 全局异常处理
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"code": 422, "message": "参数校验失败", "data": exc.errors()},
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"未处理异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": f"服务器内部错误: {exc}", "data": None},
    )


# 路由
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/", summary="根路径")
def root():
    return {"code": 0, "message": "success", "data": {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "api_prefix": settings.API_V1_PREFIX,
    }}
