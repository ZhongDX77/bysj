"""测试日志与操作日志模型。"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, Boolean
from ..database import Base


class TestLog(Base):
    """Docker 构建/运行测试记录。"""
    __tablename__ = "test_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    generation_id = Column(Integer, ForeignKey("generations.id"), nullable=False, index=True)
    # 测试类型: build / run / lint
    test_type = Column(String(16), default="build", nullable=False)
    # 镜像名/标签
    image_tag = Column(String(255), nullable=True)
    # 容器 ID
    container_id = Column(String(128), nullable=True)
    # 状态: pending/running/success/failed/timeout
    status = Column(String(16), default="pending", nullable=False)
    exit_code = Column(Integer, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    log_output = Column(Text, nullable=True, comment="构建/运行日志输出")
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "generation_id": self.generation_id,
            "test_type": self.test_type,
            "image_tag": self.image_tag,
            "container_id": self.container_id,
            "status": self.status,
            "exit_code": self.exit_code,
            "duration_ms": self.duration_ms,
            "log_output": self.log_output,
            "error_message": self.error_message,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }


class OperationLog(Base):
    """敏感操作审计日志（登录、生成、执行 Docker 等）。"""
    __tablename__ = "operation_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=True, index=True)
    username = Column(String(64), nullable=True)
    action = Column(String(64), nullable=False, comment="操作类型")
    resource = Column(String(128), nullable=True, comment="操作对象")
    detail = Column(Text, nullable=True)
    ip = Column(String(64), nullable=True)
    success = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "username": self.username,
            "action": self.action,
            "resource": self.resource,
            "detail": self.detail,
            "ip": self.ip,
            "success": self.success,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }
