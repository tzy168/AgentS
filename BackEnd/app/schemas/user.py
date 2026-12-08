"""
第 09 章｜12｜当前用户 Schema

【知识点：CurrentUser 不是数据库模型】
它表示"这次请求的调用者身份"，是接口层的上下文对象。
真实项目里它由 JWT / Session / API Key 解析而来，
不是数据库用户表本身（数据库模型后面放 app/models/）。
"""

from enum import Enum

from pydantic import BaseModel, Field


class UserRole(str, Enum):
    """用户角色。继承 str，序列化成 JSON 时就是普通字符串。"""

    USER = "user"
    ADMIN = "admin"


class CurrentUser(BaseModel):
    """当前请求用户。"""

    user_id: str = Field(..., description="用户 ID")
    username: str = Field(..., description="用户名")
    role: UserRole = Field(default=UserRole.USER, description="用户角色")
    is_active: bool = Field(default=True, description="账号是否可用")
