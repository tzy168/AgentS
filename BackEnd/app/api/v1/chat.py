from fastapi import APIRouter, Query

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

@router.get("/chat/simple")
def get_str_length(
  message: str = Query(..., min_length=1, max_length=2000, description="用户问题")
):
    return {
        "answer": f"你问的是：{message}"
    }
