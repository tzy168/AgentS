"""
第 08 章｜RAGService —— RAG 业务编排

【知识点：RAG 的分层链路】
Router -> RAGService（本文件）-> KnowledgeRepository -> 向量数据库

本文件只负责"编排"：
1. 调用 Repository 召回文档
2. 拼答案（现在还是假逻辑，后面换成调用 LLM）
3. 组装响应

真正接 Embedding / 向量库 / Rerank 时，只需要改 KnowledgeRepository，
这里的流程可以保持不变。
"""

import uuid

from app.repositories.knowledge_repository import knowledge_repository
from app.schemas.chat import SourceDocument, TokenUsage
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse


# RAG 查询服务
async def query_rag(request: RAGQueryRequest) -> RAGQueryResponse:
    # 第一步：检索。参数来自请求，检索细节在 Repository 里
    documents = knowledge_repository.search(
        knowledge_base_id=request.knowledge_base_id,
        top_k=request.top_k,
        metadata_filter=request.metadata_filter,
    )

    # 第二步：生成。真实项目里这里会把 documents 塞进 Prompt 调用 LLM，
    # 现在先用一段固定文案模拟"根据检索结果生成的回答"。
    answer = f"根据知识库 {request.knowledge_base_id} 的内容，RAG 是检索增强生成。"

    # 第三步：组装统一响应
    return RAGQueryResponse(
        answer=answer,
        knowledge_base_id=request.knowledge_base_id,
        # 召回的 dict -> SourceDocument，交给 Pydantic 校验
        sources=[SourceDocument(**document) for document in documents],
        usage=TokenUsage(
            prompt_tokens=len(request.question),
            completion_tokens=len(answer),
            total_tokens=len(request.question) + len(answer),
        ),
        trace_id=f"trace_{uuid.uuid4().hex[:8]}",
    )
