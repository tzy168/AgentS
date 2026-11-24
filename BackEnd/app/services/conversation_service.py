import uuid

from app.schemas.chat import ChatMessage, MessageRole
from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationMessagesResponse,
    ConversationResponse,
)

# 这里我们先用模拟数据。
# 真实项目里，这里应该查询数据库。
# 但是现在我们先把接口结构、请求模型、响应模型跑通。
#
# 课程开发时建议大家养成这种习惯：
# 先设计 Schema
#  ↓
# 再写 Service 假数据
#  ↓
# 接口跑通
#  ↓
# 最后替换真实数据库
#
# 这样开发速度很快，也方便调试。


# 创建会话
async def create_conversation(
    request: ConversationCreateRequest,
) -> ConversationResponse:
    return ConversationResponse(
        conversation_id=f"c_{uuid.uuid4().hex[:8]}",
        title=request.title,
    )


# 获取会话消息
async def get_conversation_messages(
    conversation_id: str,
) -> ConversationMessagesResponse:
    return ConversationMessagesResponse(
        conversation_id=conversation_id,
        messages=[
            ChatMessage(role=MessageRole.USER, content="什么是 AI Agent？"),
            ChatMessage(
                role=MessageRole.ASSISTANT,
                content="AI Agent 是能够调用工具完成任务的智能体。",
            ),
        ],
    )
