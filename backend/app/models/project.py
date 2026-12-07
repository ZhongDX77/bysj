"""项目模型：用户提交的待容器化项目。"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from ..database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True, comment="所属用户")
    name = Column(String(128), nullable=False, comment="项目名称")
    description = Column(Text, nullable=True, comment="项目描述")
    # 输入方式: manual(手动描述) / files(上传文件) / repo(Git 仓库)
    input_type = Column(String(16), default="manual", nullable=False)
    # 手动输入时的项目描述文本
    project_description = Column(Text, nullable=True)
    # 上传文件的本地存储路径
    source_path = Column(String(512), nullable=True)
    # 仓库地址
    repo_url = Column(String(512), nullable=True)
    # 解析得到的技术栈 JSON: {language, framework, package_manager, dependencies, ...}
    tech_stack = Column(JSON, nullable=True, comment="解析后的技术栈信息")
    # 状态: pending/parsed/generating/generated/failed
    status = Column(String(16), default="pending", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    generations = relationship("Generation", back_populates="project", cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "input_type": self.input_type,
            "project_description": self.project_description,
            "source_path": self.source_path,
            "repo_url": self.repo_url,
            "tech_stack": self.tech_stack,
            "status": self.status,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "updated_at": self.updated_at.strftime("%Y-%m-%d %H:%M:%S") if self.updated_at else None,
        }
