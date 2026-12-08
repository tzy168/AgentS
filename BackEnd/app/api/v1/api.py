"""
第 08 章｜12｜v1 路由聚合层

【知识点：为什么需要这一层】
改造前，main.py 里一个一个注册：

    app.include_router(health_router, prefix="/api/v1", tags=["Health"])
    app.include_router(chat_router, prefix="/api/v1", tags=["Chat"])
    ...

问题：每新增一个模块都要改 main.py，main.py 会越来越乱。

改造后，v1 的所有路由集中在这里注册，main.py 只注册一次 api_router。

好处：
1. main.py 保持稳定，新增模块只改本文件
2. 以后加 v2 只需要再写一个 api_v2_router，main.py 多注册一行
3. 统一管理前缀、分组名、依赖（比如鉴权），不用到处复制粘贴

【知识点：避免循环导入】
本文件只 import 各 Router 模块，绝不 import main。
如果这里写 from app.main import app，而 main 又 import 本文件，就会循环导入报错。
"""

from fastapi import APIRouter

from app.api.v1 import agents, chat, conversations, health, models, rag
from app.core.config import settings
from app.core.constants import ApiTag

# 【知识点】prefix 统一写在聚合层，子 Router 内部只写自己的路径（例如 "/chat"），
# 这样 Router 文件被单独拿去复用时不会带着前缀。
api_router = APIRouter(prefix=settings.api_v1_prefix)

# 每个业务模块一个 Router，tags 用常量统一管理（见 core/constants.py）
api_router.include_router(health.router, tags=[ApiTag.HEALTH])
api_router.include_router(chat.router, tags=[ApiTag.CHAT])
api_router.include_router(conversations.router, tags=[ApiTag.CONVERSATIONS])
api_router.include_router(models.router, tags=[ApiTag.MODELS])
api_router.include_router(rag.router, tags=[ApiTag.RAG])
# 课后任务一：新增 Agent 模块，只改这一行，main.py 不用动
api_router.include_router(agents.router, tags=[ApiTag.AGENTS])
