"""
第 08 章｜ConversationService —— 会话业务层

【知识点：Service 层改造前后】
改造前：Service 自己造假数据，数据和业务逻辑混在一起
        -> 接数据库时要改 Service 主流程
改造后：Service 只调用 Repository 拿数据，再组装成 Schema
        -> 接数据库只改 Repository，本文件几乎不用动

【知识点：调用链路】
Router（收请求） -> Service（业务编排） -> Repository（数据存取） -> 数据源
"""

from app.repositories.conversation_repository import conversation_repository
from app.schemas.chat import ChatMessage
from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationMessagesResponse,
    ConversationResponse,
)


# 创建会话
async def create_conversation(
    request: ConversationCreateRequest,
) -> ConversationResponse:
    # 只把"要做什么"交给 Repository，不关心它怎么存
    record = conversation_repository.create(title=request.title)

    # Repository 返回的是 dict（模拟数据库一行），这里组装成响应 Schema。
    # Pydantic 会自动把 "active" 字符串解析成 ConversationStatus 枚举。
    return ConversationResponse(**record)


# 获取会话消息
async def get_conversation_messages(
    conversation_id: str,
) -> ConversationMessagesResponse:
    messages = conversation_repository.get_messages(conversation_id)

    # dict -> ChatMessage，同样交给 Pydantic 解析和校验
    return ConversationMessagesResponse(
        conversation_id=conversation_id,
        messages=[ChatMessage(**message) for message in messages],
    )
