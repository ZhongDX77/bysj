"""技术栈解析 Schema。"""
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class TechStack(BaseModel):
    """解析得到的技术栈信息。"""
    language: str = Field(..., description="主语言，如 Python/Node.js/Java/Go")
    language_version: Optional[str] = Field(None, description="语言版本")
    framework: Optional[str] = Field(None, description="框架，如 Flask/Spring Boot/Express")
    package_manager: Optional[str] = Field(None, description="包管理器，如 pip/npm/maven/gradle")
    runtime: Optional[str] = Field(None, description="运行时，如 node/jvm/python")
    build_tool: Optional[str] = None
    entrypoint: Optional[str] = Field(None, description="启动入口")
    port: Optional[int] = Field(None, description="应用监听端口")
    dependencies: List[str] = Field(default_factory=list, description="关键依赖")
    env_vars: Dict[str, str] = Field(default_factory=dict, description="环境变量")
    detected_files: List[str] = Field(default_factory=list, description="识别到的配置文件")
    services: List[str] = Field(default_factory=list, description="依赖的外部服务，如 mysql/redis")
    notes: Optional[str] = None


class ParseRequest(BaseModel):
    """技术栈解析请求。"""
    project_id: Optional[int] = None
    project_description: Optional[str] = Field(None, description="手动输入的项目描述")
    file_names: Optional[List[str]] = Field(None, description="上传文件的文件名列表")


class ParseResult(BaseModel):
    project_id: Optional[int] = None
    tech_stack: TechStack
    raw_input: Optional[str] = None
