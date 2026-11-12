from fastapi import APIRouter

from app.schemas.chat import ChatRequest
from app.schemas.response import ApiResponse

from app.services.chat_service import chat_with_ai

router = APIRouter()


@router.post("/chat", response_model=ApiResponse)
async def chat(request: ChatRequest) -> ApiResponse:
    result = await chat_with_ai(request)

    return ApiResponse(
        # model_dump() 方法将模型实例转换为字典格式
        data=result.model_dump()
    )