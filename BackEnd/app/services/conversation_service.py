"""
第 09 章｜ConversationService —— 接收注入进来的 db 与当前用户

【知识点：Service 不创建依赖，只接收依赖】
Service 里不写 create_db_session()、也不解析 Header。
这些东西由 Router 通过 Depends 注入后作为参数传进来。

好处：
1. Service 与 HTTP 无关，可在 CLI / 定时任务里复用
2. 测试时可以直接传一个假的 Session / 用户
3. 资源何时创建、何时关闭，全部由 FastAPI 的依赖生命周期管理
"""

from app.dependencies.database import MockDBSession
from app.dependencies.pagination import Pagination
from app.repositories.conversation_repository import conversation_repository
from app.schemas.chat import ChatMessage
from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationMessagesResponse,
    ConversationResponse,
)
from app.schemas.user import CurrentUser


# 创建会话
async def create_conversation(
    request: ConversationCreateRequest,
    current_user: CurrentUser,
    db: MockDBSession,
) -> ConversationResponse:
    """
    【知识点】真实项目里这里会用 db 执行：

        db.execute("INSERT INTO conversations (title, owner_id) VALUES (?, ?)")

    现在 Repository 还是内存实现，所以这里只记录一条 SQL 用于演示 db 确实被注入进来了，
    并把 owner_id 一并写入，方便后续接数据库时直接对上。
    """
    db.execute(
        f"INSERT INTO conversations (title, owner_id) VALUES ('{request.title}', "
        f"'{current_user.user_id}')"
    )

    record = conversation_repository.create(title=request.title)

    return ConversationResponse(**record)


# 获取会话消息
async def get_conversation_messages(
    conversation_id: str,
    pagination: Pagination,
    db: MockDBSession,
) -> ConversationMessagesResponse:
    """
    【知识点：分页依赖在这里真正发挥作用】
    接口层只声明 pagination: Pagination = Depends()，
    Service 拿到它以后直接 apply 切片，不用再关心 page/page_size 的解析和校验。

    真实项目里这一步是 SQL：LIMIT page_size OFFSET offset。
    """
    db.execute(
        f"SELECT * FROM messages WHERE conversation_id = '{conversation_id}' "
        f"LIMIT {pagination.page_size} OFFSET {pagination.offset}"
    )

    messages = conversation_repository.get_messages(conversation_id)
    page_messages = pagination.apply(messages)

    return ConversationMessagesResponse(
        conversation_id=conversation_id,
        messages=[ChatMessage(**message) for message in page_messages],
    )
