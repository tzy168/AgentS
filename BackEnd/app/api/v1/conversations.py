"""
第 09 章｜21 / 31｜Conversations Router —— 注入 DB Session 与分页依赖

【知识点：同一接口混用多种依赖】
- current_user：鉴权上下文
- db：资源型依赖（yield），请求结束后自动关闭
- pagination：依赖类（Class as Dependency），自动解析 ?page=&page_size=

接口函数只关心业务，不关心这些东西怎么创建、什么时候释放。
"""

from fastapi import APIRouter, Depends, Path

from app.dependencies.auth import get_current_user
from app.dependencies.database import MockDBSession, get_db
from app.dependencies.pagination import Pagination
from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationMessagesResponse,
    ConversationResponse,
)
from app.schemas.response import ApiResponse
from app.schemas.user import CurrentUser
from app.services.conversation_service import (
    create_conversation,
    get_conversation_messages,
)

router = APIRouter()


@router.post("/conversations", response_model=ApiResponse[ConversationResponse])
async def create_new_conversation(
    request: ConversationCreateRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: MockDBSession = Depends(get_db),
) -> ApiResponse[ConversationResponse]:
    result = await create_conversation(request, current_user, db)

    return ApiResponse[ConversationResponse](data=result)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ApiResponse[ConversationMessagesResponse],
)
async def get_messages(
    conversation_id: str = Path(..., description="会话 ID"),
    # 【知识点】Depends() 不传参数：FastAPI 直接以 Pagination 类作为依赖
    pagination: Pagination = Depends(),
    db: MockDBSession = Depends(get_db),
) -> ApiResponse[ConversationMessagesResponse]:
    result = await get_conversation_messages(conversation_id, pagination, db)

    return ApiResponse[ConversationMessagesResponse](data=result)
