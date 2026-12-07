"""后端启动入口。

使用方式：
    cd backend
    copy .env.example .env   # 编辑 .env 配置数据库与 LLM Key
    pip install -r requirements.txt
    python run.py
"""
import uvicorn
from app.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )
