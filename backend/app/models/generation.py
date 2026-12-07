"""生成记录与优化建议模型。"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, JSON, Float
from sqlalchemy.orm import relationship
from ..database import Base


class Generation(Base):
    """一次 Dockerfile/Compose 生成记录。"""
    __tablename__ = "generations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    # 生成类型: dockerfile / compose / both
    gen_type = Column(String(16), default="dockerfile", nullable=False)
    # LLM 调用使用的提示词模板版本/名称
    prompt_version = Column(String(32), nullable=True)
    # LLM 模型名称
    model_name = Column(String(64), nullable=True)
    # 生成结果
    dockerfile_content = Column(Text, nullable=True, comment="生成的 Dockerfile 内容")
    compose_content = Column(Text, nullable=True, comment="生成的 docker-compose.yml 内容")
    # 元信息
    tokens_used = Column(Integer, nullable=True, comment="消耗的 token 数")
    latency_ms = Column(Integer, nullable=True, comment="生成耗时(毫秒)")
    success = Column(String(16), default="success", nullable=False, comment="success/failed")
    error_message = Column(Text, nullable=True)
    extra = Column(JSON, nullable=True, comment="附加信息")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    project = relationship("Project", back_populates="generations")
    optimizations = relationship("Optimization", back_populates="generation", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "project_id": self.project_id,
            "gen_type": self.gen_type,
            "prompt_version": self.prompt_version,
            "model_name": self.model_name,
            "dockerfile_content": self.dockerfile_content,
            "compose_content": self.compose_content,
            "tokens_used": self.tokens_used,
            "latency_ms": self.latency_ms,
            "success": self.success,
            "error_message": self.error_message,
            "extra": self.extra,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }


class Optimization(Base):
    """针对某次生成结果的优化建议条目。"""
    __tablename__ = "optimizations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    generation_id = Column(Integer, ForeignKey("generations.id"), nullable=False, index=True)
    # 建议类别: layer_cache / security / size / best_practice / runtime
    category = Column(String(32), nullable=False)
    severity = Column(String(16), default="info", nullable=False, comment="info/warning/critical")
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    # 建议修改前
    before_snippet = Column(Text, nullable=True)
    # 建议修改后
    after_snippet = Column(Text, nullable=True)
    # 优化后完整 Dockerfile（若执行了优化重写）
    optimized_content = Column(Text, nullable=True)
    score = Column(Float, nullable=True, comment="评分 0-100")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    generation = relationship("Generation", back_populates="optimizations")

    def to_dict(self):
        return {
            "id": self.id,
            "generation_id": self.generation_id,
            "category": self.category,
            "severity": self.severity,
            "title": self.title,
            "description": self.description,
            "before_snippet": self.before_snippet,
            "after_snippet": self.after_snippet,
            "optimized_content": self.optimized_content,
            "score": self.score,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
        }
