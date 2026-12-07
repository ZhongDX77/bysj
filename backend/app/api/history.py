"""历史记录与统计接口。"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import desc, func
from ..database import get_db
from ..schemas.common import ApiResponse, PageResponse
from ..schemas.generation import GenerationOut, TestLogOut
from ..core.deps import get_current_user
from ..models.user import User
from ..models.project import Project
from ..models.generation import Generation, Optimization
from ..models.test_log import TestLog, OperationLog

router = APIRouter()


@router.get("/generations", response_model=ApiResponse[PageResponse], summary="生成记录列表")
def list_generations(page: int = 1, page_size: int = 10, project_id: Optional[int] = None,
                     user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Generation).join(Project).filter(Project.user_id == user.id)
    if project_id:
        q = q.filter(Generation.project_id == project_id)
    total = q.count()
    items = q.order_by(desc(Generation.id)).offset((page - 1) * page_size).limit(page_size).all()
    return ApiResponse.ok(PageResponse(total=total, page=page, page_size=page_size, items=[g.to_dict() for g in items]))


@router.get("/tests", response_model=ApiResponse[PageResponse], summary="测试日志列表")
def list_tests(page: int = 1, page_size: int = 10, generation_id: Optional[int] = None,
               user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(TestLog).join(Generation).join(Project).filter(Project.user_id == user.id)
    if generation_id:
        q = q.filter(TestLog.generation_id == generation_id)
    total = q.count()
    items = q.order_by(desc(TestLog.id)).offset((page - 1) * page_size).limit(page_size).all()
    return ApiResponse.ok(PageResponse(total=total, page=page, page_size=page_size, items=[t.to_dict() for t in items]))


@router.get("/tests/{test_id}", response_model=ApiResponse[TestLogOut], summary="测试日志详情")
def get_test(test_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(TestLog).join(Generation).join(Project).filter(
        TestLog.id == test_id, Project.user_id == user.id
    ).first()
    if not t:
        raise HTTPException(status_code=404, detail="测试日志不存在")
    return ApiResponse.ok(t.to_dict())


@router.get("/operations", response_model=ApiResponse[PageResponse], summary="操作日志列表(管理员)")
def list_operations(page: int = 1, page_size: int = 20,
                    user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role != "admin":
        q = db.query(OperationLog).filter(OperationLog.user_id == user.id)
    else:
        q = db.query(OperationLog)
    total = q.count()
    items = q.order_by(desc(OperationLog.id)).offset((page - 1) * page_size).limit(page_size).all()
    return ApiResponse.ok(PageResponse(total=total, page=page, page_size=page_size, items=[o.to_dict() for o in items]))


@router.get("/stats", response_model=ApiResponse, summary="用户统计数据")
def stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project_count = db.query(func.count(Project.id)).filter(Project.user_id == user.id).scalar()
    gen_count = db.query(func.count(Generation.id)).join(Project).filter(Project.user_id == user.id).scalar()
    success_gen = db.query(func.count(Generation.id)).join(Project).filter(
        Project.user_id == user.id, Generation.success == "success"
    ).scalar()
    test_count = db.query(func.count(TestLog.id)).join(Generation).join(Project).filter(
        Project.user_id == user.id
    ).scalar()
    success_test = db.query(func.count(TestLog.id)).join(Generation).join(Project).filter(
        Project.user_id == user.id, TestLog.status == "success"
    ).scalar()
    return ApiResponse.ok({
        "project_count": project_count,
        "generation_count": gen_count,
        "generation_success": success_gen,
        "test_count": test_count,
        "test_success": success_test,
        "generation_success_rate": round(success_gen / gen_count * 100, 2) if gen_count else 0,
        "test_success_rate": round(success_test / test_count * 100, 2) if test_count else 0,
    })
