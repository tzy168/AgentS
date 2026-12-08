"""
第 08 章｜KnowledgeRepository —— 知识库检索

【知识点：为什么 RAG 也要有 Repository】
RAG 的核心动作是"从向量库召回文档"。
如果把召回逻辑写死在 Service 里，将来换向量数据库（pgvector / Milvus / ES）
就要改 Service 的主流程，风险很大。

抽成 Repository 之后：
- Service 只管"拿到文档 -> 拼答案 -> 返回"
- 换向量库只改本文件，Service 一行都不用动
"""

from typing import Any


class KnowledgeRepository:
    """知识库检索。现在用假数据，后面替换成 Embedding + 向量数据库。"""

    def __init__(self) -> None:
        # 模拟知识库里的文档片段。
        # 真实项目里这些数据在向量数据库中，并且带有 embedding 向量。
        self._documents: list[dict[str, Any]] = [
            {
                "document_id": "doc_001",
                "title": "AI Agent 课程资料",
                "content": "RAG 是检索增强生成，用于让大模型结合外部知识回答问题。",
                "score": 0.92,
                "metadata": {"knowledge_base_id": "kb_default", "page": 1},
            },
            {
                "document_id": "doc_002",
                "title": "Agent 架构说明",
                "content": "Agent 通常由规划、记忆、工具调用三部分组成。",
                "score": 0.87,
                "metadata": {"knowledge_base_id": "kb_default", "page": 2},
            },
            {
                "document_id": "doc_003",
                "title": "其他知识库文档",
                "content": "这条文档属于别的知识库，用来演示过滤。",
                "score": 0.99,
                "metadata": {"knowledge_base_id": "kb_other", "page": 1},
            },
        ]

    def search(
        self,
        knowledge_base_id: str,
        top_k: int = 5,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        按知识库 ID + 元数据条件检索，返回按相关性从高到低排序的前 top_k 条。

        【知识点】方法签名故意保持"业务语义"（knowledge_base_id / top_k），
        而不是暴露向量库的概念（collection / nprobe），
        这样上层调用方式不会因为换向量库而变化。
        """
        metadata_filter = metadata_filter or {}

        # 1. 过滤：真实向量库对应 where 条件 / pre-filter
        candidates = [
            doc
            for doc in self._documents
            if doc["metadata"].get("knowledge_base_id") == knowledge_base_id
            and all(
                doc["metadata"].get(key) == value
                for key, value in metadata_filter.items()
            )
        ]

        # 2. 排序：真实向量库按向量相似度排序
        candidates.sort(key=lambda doc: doc["score"], reverse=True)

        # 3. 截断：只取前 top_k 条
        return candidates[:top_k]


# 模块级单例，理由同 ConversationRepository
knowledge_repository = KnowledgeRepository()
