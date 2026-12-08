"""
第 08 章｜课后任务三｜AgentService —— Agent 业务层

【知识点：新增一个业务模块的标准动作】
1. app/schemas/agent.py        定义请求/响应模型
2. app/services/agent_service.py  业务逻辑（本文件）
3. app/api/v1/agents.py        接口层 Router
4. app/core/constants.py       加 ApiTag.AGENTS
5. app/api/v1/api.py           include_router 注册

注意：main.py 全程不用改——这就是聚合路由 + 分层的价值。
"""

import uuid

from app.schemas.agent import (
    AgentRunRequest,
    AgentRunResponse,
    AgentStep,
    AgentStepType,
)


# Agent 执行服务
async def run_agent(request: AgentRunRequest) -> AgentRunResponse:
    """
    执行 Agent。

    现在是假数据：直接返回一条"思考 -> 工具调用 -> 工具结果 -> 最终回答"的步骤链，
    用来先把接口和分层跑通。

    后面真正实现时，这里会换成：
    1. 读取 Agent 配置（system prompt、可用工具）
    2. 调用 LLM 做规划
    3. 执行 Tool Calling（可能循环多轮）
    4. 把每一步记录成 AgentStep，用于前端展示执行过程
    """
    steps = [
        AgentStep(
            step_type=AgentStepType.THINK,
            content=f"需要先理解问题：{request.question}",
        ),
        AgentStep(
            step_type=AgentStepType.TOOL_CALL,
            content="调用工具 search_knowledge",
        ),
        AgentStep(
            step_type=AgentStepType.TOOL_RESULT,
            content="工具返回：AI Agent 是能够调用工具完成任务的智能体。",
        ),
        AgentStep(
            step_type=AgentStepType.FINAL,
            content="AI Agent 是能够理解目标、规划步骤并调用工具完成任务的智能体。",
        ),
    ]

    return AgentRunResponse(
        answer=steps[-1].content,
        steps=steps,
        trace_id=f"trace_{uuid.uuid4().hex[:8]}",
    )
