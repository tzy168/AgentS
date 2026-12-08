"""
第 09 章｜24｜依赖注入演示接口

【知识点：一个接口同时注入多个依赖】
本接口只接收一个 message，却拿到了：
- current_user：当前用户（内部还校验了 API Key）
- db：本次请求专属的 DB Session
- llm：按配置选出的 LLM Provider

这就是后面真实 AI Chat 接口的雏形：
接口层只写业务，公共能力全靠 Depends 自动装配。
"""

from fastapi import APIRouter, Depends

from app.dependencies.auth import get_current_user
from app.dependencies.database import MockDBSession, get_db
from app.dependencies.llm import get_llm_provider
from app.schemas.demo import DemoChatRequest, DemoChatResponse
from app.schemas.response import ApiResponse
from app.schemas.user import CurrentUser
from app.services.llm_provider import LLMProvider

router = APIRouter()


@router.post("/demo/chat", response_model=ApiResponse[DemoChatResponse])
async def demo_chat(
    request: DemoChatRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: MockDBSession = Depends(get_db),
    llm: LLMProvider = Depends(get_llm_provider),
) -> ApiResponse[DemoChatResponse]:
    # 模拟落库：真实项目里这里就是一次 INSERT
    db.execute(
        f"INSERT INTO chat_logs (user_id, question) VALUES "
        f"('{current_user.user_id}', '{request.message}')"
    )

    answer = await llm.chat([{"role": "user", "content": request.message}])

    return ApiResponse[DemoChatResponse](
        data=DemoChatResponse(
            answer=answer,
            model=llm.name,
            user_id=current_user.user_id,
            db_session_id=db.session_id,
        )
    )
