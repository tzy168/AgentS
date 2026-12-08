"""
第 09 章｜RAG Router —— 注入 DB Session

【知识点】RAG 检索最终也要查存储（向量库 / 关系库），
所以这里同样注入 db。真实项目里 db 可能是关系库 Session，
向量库则再单独注入一个 VectorStore 依赖。
"""

from fastapi import APIRouter, Depends

from app.dependencies.database import MockDBSession, get_db
from app.schemas.rag import RAGQueryRequest, RAGQueryResponse
from app.schemas.response import ApiResponse
from app.services.rag_service import query_rag

router = APIRouter()


@router.post("/rag/query", response_model=ApiResponse[RAGQueryResponse])
async def rag_query(
    request: RAGQueryRequest,
    db: MockDBSession = Depends(get_db),
) -> ApiResponse[RAGQueryResponse]:
    result = await query_rag(request, db)

    return ApiResponse[RAGQueryResponse](data=result)
