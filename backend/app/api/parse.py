"""技术栈解析接口。"""
import os
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas.common import ApiResponse
from ..schemas.parse import ParseRequest, ParseResult, TechStack
from ..core.deps import get_current_user
from ..models.user import User
from ..models.project import Project
from ..services import parser_service

router = APIRouter()


def _gather_file_names(project: Project) -> list:
    """收集项目上传目录的文件名（递归，仅文件名用于识别）。"""
    names = []
    if project.source_path and os.path.isdir(project.source_path):
        for root, _, files in os.walk(project.source_path):
            for f in files:
                names.append(f)
    if project.tech_stack and isinstance(project.tech_stack, dict):
        names = list(project.tech_stack.get("_uploaded_files", [])) + names
    return names


@router.post("", response_model=ApiResponse[ParseResult], summary="技术栈解析")
def parse(payload: ParseRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = None
    if payload.project_id:
        project = db.query(Project).filter(
            Project.id == payload.project_id, Project.user_id == user.id
        ).first()
        if not project:
            raise HTTPException(status_code=404, detail="项目不存在")

    project_description = payload.project_description
    if not project_description and project:
        project_description = project.project_description or project.description

    file_names = payload.file_names
    if not file_names and project:
        file_names = _gather_file_names(project)

    tech_stack = parser_service.parse_tech_stack(
        project_description=project_description,
        file_names=file_names,
    )

    # 持久化到项目
    if project:
        project.tech_stack = tech_stack
        project.status = "parsed"
        db.commit()
        db.refresh(project)

    return ApiResponse.ok({
        "project_id": project.id if project else None,
        "tech_stack": tech_stack,
        "raw_input": project_description,
    }, "解析成功")
