"""
第 09 章｜RAGService —— 接收注入进来的 db

【知识点】RAG 的三步不变：检索 -> 生成 -> 组装。
变化的是：db 不再是 Service 自己创建，而是 Router 注入进来。
后面换成 LLM Provider 依赖时，同样只是在参数里加一个 provider。
"""

import uuid

from app.dependencies.database import MockDBSession
from app.repositories.knowledge_repository import knowledge_repository
from app.schemas.chat import SourceDocument, TokenUsage
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse


# RAG 查询服务
async def query_rag(
    request: RAGQueryRequest,
    db: MockDBSession,
) -> RAGQueryResponse:
    # 第一步：检索。真实项目里这里由 db / 向量库执行召回
    db.execute(
        f"SELECT id, content FROM knowledge_chunks "
        f"WHERE knowledge_base_id = '{request.knowledge_base_id}' "
        f"LIMIT {request.top_k}"
    )
    documents = knowledge_repository.search(
        knowledge_base_id=request.knowledge_base_id,
        top_k=request.top_k,
        metadata_filter=request.metadata_filter,
    )

    # 第二步：生成。真实项目里这里会把 documents 塞进 Prompt 调用 LLM
    answer = f"根据知识库 {request.knowledge_base_id} 的内容，RAG 是检索增强生成。"

    # 第三步：组装统一响应
    return RAGQueryResponse(
        answer=answer,
        knowledge_base_id=request.knowledge_base_id,
        sources=[SourceDocument(**document) for document in documents],
        usage=TokenUsage(
            prompt_tokens=len(request.question),
            completion_tokens=len(answer),
            total_tokens=len(request.question) + len(answer),
        ),
        trace_id=f"trace_{uuid.uuid4().hex[:8]}",
    )
