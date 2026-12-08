"""
第 09 章｜24｜依赖注入演示接口的请求 / 响应模型

【知识点】这个模块只服务于"依赖注入演示接口"，
用来直观看到：当前用户、DB Session、LLM Provider 三样东西都是自动注入进来的。
"""

from pydantic import BaseModel, Field


class DemoChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="用户问题")


class DemoChatResponse(BaseModel):
    answer: str = Field(..., description="模拟回答")
    model: str = Field(..., description="实际使用的模型（来自 Provider）")
    user_id: str = Field(..., description="当前用户 ID（来自依赖注入）")
    db_session_id: str = Field(..., description="本次请求的 DB Session ID")
