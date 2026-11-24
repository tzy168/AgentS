from fastapi import APIRouter, Path, Query

from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.response import ApiResponse
from app.services.chat_service import chat_with_ai

router = APIRouter()


@router.post("/chat", response_model=ApiResponse[ChatResponse])
async def chat(request: ChatRequest) -> ApiResponse[ChatResponse]:
    result = await chat_with_ai(request)

    return ApiResponse[ChatResponse](data=result)


# Path + Query + Body 混合使用
@router.post(
    "/conversations/{conversation_id}/chat", response_model=ApiResponse[ChatResponse]
)
async def chat_in_conversation(
    # Body 参数
    request: ChatRequest,
    # Path 参数
    conversation_id: str = Path(..., description="会话 ID"),
    # Query 参数
    debug: bool = Query(default=False, description="是否开启调试模式"),
) -> ApiResponse[ChatResponse]:
    result = await chat_with_ai(request)

    if debug:
        result.trace_id = result.trace_id or "debug_trace"

    result.session_id = conversation_id

    return ApiResponse[ChatResponse](data=result)
