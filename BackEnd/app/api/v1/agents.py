"""
第 08 章｜课后任务一｜Agents Router —— Agent 接口层

【知识点：Router 层的职责边界】
只负责：接收请求 -> 调用 Service -> 返回统一响应。
不要在 Router 里写业务逻辑，也不要在 Router 里直接查数据。

【知识点：统一响应】
用 ApiResponse[AgentRunResponse] 包一层，
让所有接口返回结构一致：{code, message, data}，
前端只需要写一套解析逻辑。
"""

from fastapi import APIRouter

from app.schemas.agent import AgentRunRequest, AgentRunResponse
from app.schemas.response import ApiResponse
from app.services.agent_service import run_agent

router = APIRouter()


@router.post("/agents/run", response_model=ApiResponse[AgentRunResponse])
async def run(request: AgentRunRequest) -> ApiResponse[AgentRunResponse]:
    # Router 不关心 Agent 怎么执行，交给 Service
    result = await run_agent(request)

    return ApiResponse[AgentRunResponse](data=result)
