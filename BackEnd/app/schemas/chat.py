from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator

# 第 08 章：Schema 允许依赖 core（core 是最底层，不依赖任何业务模块）
from app.core.config import settings


# `str` 是`MessageRole` 的 基类 ，表示这个枚举继承自`str`
# 还额外让`str(member)` 直接返回`"system"` 而不是`"MessageRole.SYSTEM"`
# 消息角色枚举
class MessageRole(str, Enum):
    # 系统消息
    SYSTEM = "system"
    # 用户消息
    USER = "user"
    # 助手消息
    ASSISTANT = "assistant"
    # 工具消息
    TOOL = "tool"


# 聊天消息模型
class ChatMessage(BaseModel):
    role: MessageRole = Field(..., description="消息角色")
    content: str = Field(..., min_length=1, description="消息内容")


class TokenUsage(BaseModel):
    prompt_tokens: int = Field(default=0, ge=0, description="输入 token 数")
    completion_tokens: int = Field(default=0, ge=0, description="输出 token 数")
    total_tokens: int = Field(default=0, ge=0, description="总 token 数")


# 引用来源
class SourceDocument(BaseModel):
    document_id: str = Field(..., description="文档 ID")
    title: str = Field(..., description="文档标题")
    content: str = Field(..., description="命中的文档片段")
    score: float = Field(default=0.0, ge=0, le=1, description="相关性分数")
    metadata: dict[str, Any] = Field(default_factory=dict, description="文档元数据")


# class ChatRequest(BaseModel):
#     # ... 表示必填字段
#     message: str = Field(..., min_length=1, max_length=2000, description="用户问题")
#     model: str = Field(default="deepseek-chat", description="模型名称")
#     temperature: float = Field(default=0.7, ge=0, le=2, description="温度")
#     stream: bool = Field(default=False, description="是否流式输出")

#     # 数据校验 放在 pydantic
#     # 和
#     # 业务校验 放在 services
#     @field_validator("model")
#     @classmethod
#     def validate_model(cls, value: str) -> str:
#         supported_models = ["deepseek-chat", "qwen-plus", "gpt-4o-mini"]

#         if value not in supported_models:
#             raise ValueError(f"不支持的模型：{value}")


#         return value
class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: list[ChatMessage] = Field(..., min_length=1, description="对话消息列表")
    # 第 08 章｜22｜模型默认值不再写死，而是从配置读取。
    # 【知识点】default_factory：每次创建对象时调用一次，
    # 用来拿到 settings 里的默认值（写 default="deepseek-chat" 就又变回硬编码了）。
    # 想换默认模型只需要改 .env，不用改代码。
    model: str = Field(
        default_factory=lambda: settings.default_model, description="模型名称"
    )
    temperature: float = Field(default=0.7, ge=0, le=2, description="模型温度")
    stream: bool = Field(default=False, description="是否流式输出")
    session_id: str | None = Field(default=None, description="会话 ID")
    user_id: str | None = Field(default=None, description="用户 ID")
    metadata: dict[str, Any] = Field(default_factory=dict, description="扩展元数据")

    @field_validator("model")
    @classmethod
    def validate_model(cls, value: str) -> str:
        # 第 08 章｜22｜白名单从配置读取，不再硬编码。
        # 【知识点】数据校验放 Schema，业务校验放 Service。
        # 这里属于"格式/取值范围"校验，所以留在 Schema 层。
        # 后面模型列表可以进一步升级成从数据库或配置中心读取，业务代码不用动。
        if value not in settings.supported_models:
            raise ValueError(f"不支持的模型：{value}")

        return value


# class ChatResponse(BaseModel):
#     answer: str = Field(..., description="AI 回答")
#     model: str = Field(..., description="模型名称")
class ChatResponse(BaseModel):
    """
    聊天响应模型：会话、成本、来源、追踪、可维护性
    """

    answer: str = Field(..., description="AI 回答")
    model: str = Field(..., description="模型名称")
    session_id: str | None = Field(
        default=None, description="会话 ID，前端继续追问时要带上"
    )
    message_id: str | None = Field(
        default=None, description="消息 ID，用于消息反馈、点赞、点踩"
    )
    usage: TokenUsage = Field(default_factory=TokenUsage, description="Token 用量")
    sources: list[SourceDocument] = Field(
        default_factory=list, description="引用来源， RAG 引用来源"
    )
    trace_id: str | None = Field(
        default=None, description="链路追踪 ID，排查问题、日志追踪"
    )
    latency_ms: int | None = Field(default=0, description="接口耗时，单位毫秒")
    # 第 09 章：当前用户由 Depends 注入，落到响应里便于前端做会话归属和排查。
    user_id: str | None = Field(default=None, description="发起请求的用户 ID")
