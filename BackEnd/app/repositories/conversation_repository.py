"""
第 08 章｜ConversationRepository —— 会话数据访问

【知识点：Repository 和 Service 的边界】
- Repository：只返回"原始数据"（这里用 dict 模拟数据库一行记录）
- Service：拿到原始数据后组装成 Pydantic Schema 返回

这样 Repository 不需要知道接口长什么样，Service 也不需要知道数据怎么存。
"""

import uuid
from datetime import datetime
from typing import Any


class ConversationRepository:
    """会话与消息的存取。现在是内存实现，后面可替换成 PostgreSQL。"""

    def __init__(self) -> None:
        # 会话表：conversation_id -> 会话记录
        self._conversations: dict[str, dict[str, Any]] = {}
        # 消息表：conversation_id -> 该会话的消息列表
        self._messages: dict[str, list[dict[str, Any]]] = {}
        # 预置一条演示数据，模拟"数据库里已经有历史会话"
        self._seed_demo_conversation()

    def _seed_demo_conversation(self) -> None:
        """预置演示会话 c_demo，方便直接测试 GET /conversations/c_demo/messages。"""
        now = datetime.now()
        self._conversations["c_demo"] = {
            "conversation_id": "c_demo",
            "title": "演示会话",
            "status": "active",
            "created_at": now,
            "updated_at": now,
        }
        self._messages["c_demo"] = [
            {"role": "user", "content": "什么是 AI Agent？"},
            {
                "role": "assistant",
                "content": "AI Agent 是能够调用工具完成任务的智能体。",
            },
        ]

    def create(self, title: str) -> dict[str, Any]:
        """新建会话，返回这条会话记录。"""
        conversation_id = f"c_{uuid.uuid4().hex[:8]}"
        now = datetime.now()
        record: dict[str, Any] = {
            "conversation_id": conversation_id,
            "title": title,
            "status": "active",
            "created_at": now,
            "updated_at": now,
        }
        # 真实数据库里对应 INSERT INTO conversations ...
        self._conversations[conversation_id] = record
        # 新会话默认没有任何消息
        self._messages[conversation_id] = []
        return record

    def get(self, conversation_id: str) -> dict[str, Any] | None:
        """按 ID 查会话，不存在返回 None。"""
        return self._conversations.get(conversation_id)

    def get_messages(self, conversation_id: str) -> list[dict[str, Any]]:
        """
        查某个会话的消息列表。

        【知识点】这里不抛异常，会话不存在时返回空列表，
        "有没有数据"交给 Service 层判断，Repository 只负责取数据。
        """
        # 真实数据库里对应 SELECT * FROM messages WHERE conversation_id = ?
        return list(self._messages.get(conversation_id, []))

    def add_message(self, conversation_id: str, message: dict[str, Any]) -> None:
        """往会话里追加一条消息。"""
        self._messages.setdefault(conversation_id, []).append(message)
        conversation = self._conversations.get(conversation_id)
        if conversation is not None:
            conversation["updated_at"] = datetime.now()


# 【知识点：为什么用模块级单例】
# Router -> Service -> Repository 是同一个请求链路，
# 如果每次都 new 一个 Repository，内存里的数据就不共享了。
# 模块级实例在进程内唯一，正好模拟"一个数据库连接"。
# 接真实数据库后，这里会换成 Depends(get_db) 提供的 Session。
conversation_repository = ConversationRepository()
