"""
第 09 章｜33｜Agents Router —— 注入 Agent 上下文

【知识点：接口只依赖一个上下文对象】
请求里只传了 question / agent_id，
接口却拿到了当前用户、DB Session、LLM Provider、Trace ID —— 全靠依赖注入。

这样接口签名不会随着 Agent 能力变多而不断膨胀。
"""

from fastapi import APIRouter, Depends

from app.dependencies.agent import AgentContext, get_agent_context
from app.schemas.agent import AgentRunRequest, AgentRunResponse
from app.schemas.response import ApiResponse
from app.services.agent_service import run_agent

router = APIRouter()


@router.post("/agents/run", response_model=ApiResponse[AgentRunResponse])
async def run(
    request: AgentRunRequest,
    context: AgentContext = Depends(get_agent_context),
) -> ApiResponse[AgentRunResponse]:
    result = await run_agent(request, context)

    return ApiResponse[AgentRunResponse](data=result)
