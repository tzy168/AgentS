from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from app.schemas.chat import ChatMessage

"""
创建会话
连续追问
查看历史
删除会话
切换会话
"""


# 会话状态
class ConversationStatus(str, Enum):
    """会话状态"""

    # 活动
    ACTIVE = "active"
    # 已归档
    ARCHIVED = "archived"
    # 已删除
    DELETED = "deleted"


# 创建会话请求
class ConversationCreateRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=100, description="会话标题")


# 会话响应
class ConversationResponse(BaseModel):
    conversation_id: str = Field(..., description="会话 ID")
    title: str = Field(..., description="会话标题")
    status: ConversationStatus = Field(
        default=ConversationStatus.ACTIVE, description="会话状态"
    )
    created_at: datetime = Field(default_factory=datetime.now, description="创建时间")
    # 表示默认使用当前时间。
    # 这个写法比直接写一个固定时间更合适。
    # 后面真正接数据库时，这些字段会对应数据库表。
    updated_at: datetime = Field(default_factory=datetime.now, description="更新时间")


# 会话消息响应
class ConversationMessagesResponse(BaseModel):
    conversation_id: str = Field(..., description="会话 ID")
    messages: list[ChatMessage] = Field(default_factory=list, description="消息列表")
