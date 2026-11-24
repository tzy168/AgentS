from typing import Any

from pydantic import BaseModel, Field

from app.schemas.chat import SourceDocument, TokenUsage


# RAG 查询请求
class RAGQueryRequest(BaseModel):
    # 用户问题
    question: str = Field(..., min_length=1, max_length=2000, description="用户问题")
    # 知识库 ID
    knowledge_base_id: str = Field(..., description="知识库 ID")
    # 召回文档数量
    top_k: int = Field(default=5, ge=1, le=20, description="召回文档数量")
    # 是否开启重排
    rerank: bool = Field(default=True, description="是否开启重排")
    # 元数据过滤条件
    metadata_filter: dict[str, Any] = Field(
        default_factory=dict, description="元数据过滤条件"
    )


# RAG 查询响应
class RAGQueryResponse(BaseModel):
    # AI 回答
    answer: str = Field(..., description="AI 回答")
    # 知识库 ID
    knowledge_base_id: str = Field(..., description="知识库 ID")
    # 引用来源
    sources: list[SourceDocument] = Field(default_factory=list, description="引用来源")
    # Token 用量
    usage: TokenUsage = Field(default_factory=TokenUsage, description="Token 用量")
    # 链路追踪 ID
    trace_id: str | None = Field(default=None, description="链路追踪 ID")
