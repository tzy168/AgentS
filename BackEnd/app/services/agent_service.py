"""
第 09 章｜AgentService —— 使用注入进来的 AgentContext

【知识点：上下文对象让 Service 签名保持稳定】
以后 Agent 需要的公共能力（用户、DB、Provider、Trace、租户、成本预算）
都会加到 AgentContext 里，而 run_agent 的参数个数不会跟着变。
"""

import uuid

from app.dependencies.agent import AgentContext
from app.schemas.agent import (
    AgentRunRequest,
    AgentRunResponse,
    AgentStep,
    AgentStepType,
)


# Agent 执行服务
async def run_agent(
    request: AgentRunRequest,
    context: AgentContext,
) -> AgentRunResponse:
    """
    执行 Agent。

    现在是假数据：返回一条"思考 -> 工具调用 -> 工具结果 -> 最终回答"的步骤链。
    但上下文里的用户、Provider、Trace 都是真实注入进来的，可以看到效果。

    后面真正实现时，这里会换成：
    1. 读取 Agent 配置（system prompt、可用工具）
    2. 用 context.llm 做规划、执行 Tool Calling（可能循环多轮）
    3. 把每一步记录成 AgentStep
    4. 用 context.db 落库执行记录，用 context.trace_id 串起日志
    """
    steps = [
        AgentStep(
            step_type=AgentStepType.THINK,
            content=f"需要先理解问题：{request.question}",
            # 【知识点】上下文里的信息可以直接写进步骤元数据，前端能看到"是谁、用哪个模型跑的"
            metadata={
                "user_id": context.user.user_id,
                "model": context.llm.name,
                "trace_id": context.trace_id,
            },
        ),
        AgentStep(
            step_type=AgentStepType.TOOL_CALL,
            content="调用工具 search_knowledge",
            metadata={"workspace_id": context.metadata.get("workspace_id", "")},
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

    # 真实项目里这里会把 "执行记录" 写入数据库
    context.db.execute(
        f"INSERT INTO agent_runs (agent_id, user_id) VALUES "
        f"('{request.agent_id}', '{context.user.user_id}')"
    )

    return AgentRunResponse(
        answer=steps[-1].content,
        steps=steps,
        # 用上下文里的 trace_id，保证一次请求的日志能串起来
        trace_id=context.trace_id or f"trace_{uuid.uuid4().hex[:8]}",
    )
