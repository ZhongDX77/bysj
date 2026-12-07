"""生成与执行相关 Schema。"""
from typing import Optional, List, Any
from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """Dockerfile 生成请求。"""
    project_id: Optional[int] = None
    tech_stack: Optional[dict] = Field(None, description="技术栈信息，若不传则按 project_id 取")
    project_description: Optional[str] = None
    # 生成选项
    base_image_preference: Optional[str] = Field(None, description="基础镜像偏好，如 alpine/slim/distroless")
    expose_port: Optional[int] = None
    extra_instructions: Optional[str] = Field(None, description="额外要求")


class ComposeRequest(BaseModel):
    """Docker Compose 生成请求。"""
    project_id: Optional[int] = None
    project_name: Optional[str] = None
    tech_stack: Optional[dict] = None
    services: List[str] = Field(default_factory=list, description="需要编排的附加服务，如 mysql/redis/mongodb")
    ports: Optional[dict] = Field(None, description="端口映射覆盖")
    extra_instructions: Optional[str] = None


class OptimizeRequest(BaseModel):
    """优化请求。"""
    generation_id: Optional[int] = None
    dockerfile: Optional[str] = Field(None, description="待优化的 Dockerfile 内容")
    compose: Optional[str] = Field(None, description="待优化的 compose 内容")
    tech_stack: Optional[dict] = None


class ExecuteRequest(BaseModel):
    """执行 Docker 测试请求。"""
    generation_id: int
    test_type: str = Field("build", description="build/run/lint")
    image_tag: Optional[str] = None
    run_command: Optional[str] = Field(None, description="run 测试时的启动命令")


class GenerationOut(BaseModel):
    model_config = {"protected_namespaces": (), "from_attributes": True}
    id: int
    project_id: int
    gen_type: str
    prompt_version: Optional[str] = None
    model_name: Optional[str] = None
    dockerfile_content: Optional[str] = None
    compose_content: Optional[str] = None
    tokens_used: Optional[int] = None
    latency_ms: Optional[int] = None
    success: str
    error_message: Optional[str] = None
    extra: Optional[Any] = None
    created_at: Optional[str] = None


class OptimizeOut(BaseModel):
    id: int
    generation_id: int
    category: str
    severity: str
    title: str
    description: str
    before_snippet: Optional[str] = None
    after_snippet: Optional[str] = None
    optimized_content: Optional[str] = None
    score: Optional[float] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True


class TestLogOut(BaseModel):
    id: int
    generation_id: int
    test_type: str
    image_tag: Optional[str] = None
    container_id: Optional[str] = None
    status: str
    exit_code: Optional[int] = None
    duration_ms: Optional[int] = None
    log_output: Optional[str] = None
    error_message: Optional[str] = None
    created_at: Optional[str] = None

    class Config:
        from_attributes = True
