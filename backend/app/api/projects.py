"""项目管理接口。"""
import os
import shutil
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from sqlalchemy import desc
from ..database import get_db
from ..config import settings
from ..schemas.common import ApiResponse, PageResponse
from ..schemas.project import ProjectCreate, ProjectOut, ProjectUpdate
from ..core.deps import get_current_user
from ..models.user import User
from ..models.project import Project

router = APIRouter()


@router.post("", response_model=ApiResponse[ProjectOut], summary="创建项目")
def create_project(payload: ProjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    proj = Project(
        user_id=user.id,
        name=payload.name,
        description=payload.description,
        input_type=payload.input_type,
        project_description=payload.project_description,
        repo_url=payload.repo_url,
        status="pending",
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    return ApiResponse.ok(proj.to_dict(), "项目创建成功")


@router.get("", response_model=ApiResponse[PageResponse], summary="项目列表")
def list_projects(page: int = 1, page_size: int = 10,
                  keyword: Optional[str] = None,
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Project).filter(Project.user_id == user.id)
    if keyword:
        q = q.filter(Project.name.like(f"%{keyword}%"))
    total = q.count()
    items = q.order_by(desc(Project.id)).offset((page - 1) * page_size).limit(page_size).all()
    return ApiResponse.ok(PageResponse(total=total, page=page, page_size=page_size, items=[p.to_dict() for p in items]))


@router.get("/{project_id}", response_model=ApiResponse[ProjectOut], summary="项目详情")
def get_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    proj = db.query(Project).filter(Project.id == project_id, Project.user_id == user.id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    return ApiResponse.ok(proj.to_dict())


@router.put("/{project_id}", response_model=ApiResponse[ProjectOut], summary="更新项目")
def update_project(project_id: int, payload: ProjectUpdate,
                   user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    proj = db.query(Project).filter(Project.id == project_id, Project.user_id == user.id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(proj, k, v)
    db.commit()
    db.refresh(proj)
    return ApiResponse.ok(proj.to_dict(), "更新成功")


@router.delete("/{project_id}", response_model=ApiResponse, summary="删除项目")
def delete_project(project_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    proj = db.query(Project).filter(Project.id == project_id, Project.user_id == user.id).first()
    if not proj:
        raise HTTPException(status_code=404, detail="项目不存在")
    # 清理上传目录
    if proj.source_path and os.path.isdir(proj.source_path):
        shutil.rmtree(proj.source_path, ignore_errors=True)
    db.delete(proj)
    db.commit()
    return ApiResponse.ok(message="删除成功")


@router.post("/upload", response_model=ApiResponse[ProjectOut], summary="上传项目文件创建项目")
async def upload_project(
    name: str = Form(...),
    description: str = Form(None),
    project_description: str = Form(None),
    files: list[UploadFile] = File(...),
    user: User = Depends(get_current_user), db: Session = Depends(get_db),
):
    save_dir = os.path.join(settings.WORKSPACE_DIR, f"user{user.id}", f"proj_{int(__import__('time').time())}")
    os.makedirs(save_dir, exist_ok=True)
    saved_names = []
    for f in files:
        # 安全：仅使用 basename
        safe_name = os.path.basename(f.filename or "file")
        dst = os.path.join(save_dir, safe_name)
        with open(dst, "wb") as out:
            out.write(await f.read())
        saved_names.append(safe_name)
    proj = Project(
        user_id=user.id, name=name, description=description,
        input_type="files", project_description=project_description,
        source_path=save_dir, status="pending",
        extra=None,
    )
    db.add(proj)
    db.commit()
    db.refresh(proj)
    # 在 tech_stack 临时存文件名供解析使用
    proj.tech_stack = {"_uploaded_files": saved_names}
    db.commit()
    db.refresh(proj)
    return ApiResponse.ok(proj.to_dict(), f"上传成功，共 {len(saved_names)} 个文件")
