"""项目相关 Schema。"""
from typing import Optional, Any
from datetime import datetime
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    description: Optional[str] = None
    input_type: str = Field("manual", description="manual/files/repo")
    project_description: Optional[str] = None
    repo_url: Optional[str] = None


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    project_description: Optional[str] = None


class ProjectOut(BaseModel):
    id: int
    user_id: int
    name: str
    description: Optional[str] = None
    input_type: str
    project_description: Optional[str] = None
    source_path: Optional[str] = None
    repo_url: Optional[str] = None
    tech_stack: Optional[Any] = None
    status: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    class Config:
        from_attributes = True
