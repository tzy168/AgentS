from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class AgentRunRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="用户问题")
    agent_id: str = Field(..., description="Agent ID")
    stream: bool = Field(default=True, description="是否流式输出")
    metadata: dict[str, Any] = Field(default_factory=dict, description="扩展元数据")


class AgentStepType(str, Enum):
    THINK = "think"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    FINAL = "final"


class AgentStep(BaseModel):
    step_type: AgentStepType = Field(..., description="步骤类型")
    content: str = Field(..., description="步骤内容")
    metadata: dict[str, Any] = Field(default_factory=dict, description="扩展信息")


class AgentRunResponse(BaseModel):
    answer: str = Field(..., description="最终回答")
    steps: list[AgentStep] = Field(default_factory=list, description="执行步骤")
    trace_id: str | None = Field(default=None, description="链路追踪 ID")
