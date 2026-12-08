"""
第 09 章｜32｜AI Agent 上下文依赖

【知识点：依赖可以注入的不只是"值"，还可以是"上下文对象"】
Agent 执行需要很多东西：当前用户、DB Session、LLM Provider、Trace ID、
租户/工作空间、成本预算、可用工具……

如果都写成接口参数，接口签名会变得很长。做法是：
用一个 get_agent_context 把它们聚合成一个上下文对象，接口只依赖这一个。

【知识点：依赖链】
verify_api_key -> get_current_user ┐
                                  ├-> get_agent_context -> 接口
get_db ───────────────────────────┤
get_llm_provider ─────────────────┘

这就是企业级 AI 项目里常见的依赖结构。
"""

import uuid
from dataclasses import dataclass, field

from fastapi import Depends

from app.dependencies.auth import get_current_user
from app.dependencies.database import MockDBSession, get_db
from app.dependencies.llm import get_llm_provider
from app.schemas.user import CurrentUser
from app.services.llm_provider import LLMProvider


@dataclass
class AgentContext:
    """
    Agent 运行上下文。

    【知识点】为什么不用 Pydantic 模型：
    它不是接口契约，不需要序列化给前端；
    里面还持有 Provider、DB Session 这类对象，用 dataclass 更轻。
    """
    user: CurrentUser
    db: MockDBSession
    llm: LLMProvider
    trace_id: str
    metadata: dict[str, str] = field(default_factory=dict)


async def get_agent_context(
    current_user: CurrentUser = Depends(get_current_user),
    db: MockDBSession = Depends(get_db),
    llm: LLMProvider = Depends(get_llm_provider),
) -> AgentContext:
    """把多个依赖聚合成一个上下文对象。"""
    return AgentContext(
        user=current_user,
        db=db,
        llm=llm,
        trace_id=f"trace_{uuid.uuid4().hex[:8]}",
        # 这里演示上下文可以带额外信息，比如租户、成本预算
        metadata={"workspace_id": "ws_default", "cost_budget": "unlimited"},
    )
