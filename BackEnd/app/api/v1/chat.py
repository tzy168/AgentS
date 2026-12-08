"""
第 09 章｜11｜Chat Router —— 注入当前用户

【知识点：Router 里只声明"我需要什么"】
接口不写"怎么解析 Header、怎么查用户"，只写：

    current_user: CurrentUser = Depends(get_current_user)

依赖缺失或校验失败时，FastAPI 直接返回 401/403，接口函数根本不会执行。

【知识点：Router 级 API Key】
本 Router 的 API Key 校验不写在这里，而是在 app/api/v1/api.py 注册时统一加
dependencies=[Depends(verify_api_key)]，该 Router 下所有接口自动生效。
"""

from fastapi import APIRouter, Depends, Path, Query

from app.dependencies.auth import get_current_user
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.response import ApiResponse
from app.schemas.user import CurrentUser
from app.services.chat_service import chat_with_ai

router = APIRouter()


@router.post("/chat", response_model=ApiResponse[ChatResponse])
async def chat(
    request: ChatRequest,
    # 【知识点】函数参数里的 Depends：既校验，又把返回值注入进来
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[ChatResponse]:
    result = await chat_with_ai(request, current_user)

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
    # 依赖注入参数（和 Path / Query / Body 一起出现，职责互不干扰）
    current_user: CurrentUser = Depends(get_current_user),
) -> ApiResponse[ChatResponse]:
    result = await chat_with_ai(request, current_user)

    if debug:
        result.trace_id = result.trace_id or "debug_trace"

    result.session_id = conversation_id

    return ApiResponse[ChatResponse](data=result)
