"""
第 08 章｜12｜v1 路由聚合层
第 09 章｜15｜Router 级别依赖

【知识点：为什么需要聚合层】
改造前，main.py 里一个一个注册，每新增一个模块都要改 main.py。
改造后，v1 的所有路由集中在这里注册，main.py 只注册一次 api_router。

【知识点：第 09 章新增 —— Router 级别依赖】
    include_router(chat.router, dependencies=[Depends(verify_api_key)])

表示该 Router 下所有接口都必须先通过 verify_api_key。
依赖失败直接返回 401/403，接口函数不会执行；
依赖成功则继续执行，但接口函数拿不到它的返回值（想用返回值就写在函数参数里）。

这样鉴权规则集中一处，不用每个接口写一遍。

【知识点：避免循环导入】
本文件只 import 各 Router 模块和 dependencies，绝不 import main。
"""

from fastapi import APIRouter, Depends

from app.api.v1 import agents, chat, conversations, demo, health, models, rag
from app.core.config import settings
from app.core.constants import ApiTag
from app.dependencies.api_key import verify_api_key

# 【知识点】prefix 统一写在聚合层，子 Router 内部只写自己的路径（例如 "/chat"）。
api_router = APIRouter(prefix=settings.api_v1_prefix)

# 健康检查开放：健康检查通常要能被监控系统直接访问，不带 API Key
api_router.include_router(health.router, tags=[ApiTag.HEALTH])

# 以下业务模块统一要求 API Key（Router 级依赖，只校验不注入返回值）
api_router.include_router(
    chat.router, tags=[ApiTag.CHAT], dependencies=[Depends(verify_api_key)]
)
api_router.include_router(
    conversations.router,
    tags=[ApiTag.CONVERSATIONS],
    dependencies=[Depends(verify_api_key)],
)
api_router.include_router(
    rag.router, tags=[ApiTag.RAG], dependencies=[Depends(verify_api_key)]
)
api_router.include_router(
    agents.router, tags=[ApiTag.AGENTS], dependencies=[Depends(verify_api_key)]
)
api_router.include_router(
    demo.router, tags=[ApiTag.DEMO], dependencies=[Depends(verify_api_key)]
)

# Models 的权限不在这里加，而是写在接口参数里（Depends(require_admin)），
# 因为需要用返回值判断角色 —— 对比上面两种用法的区别。
api_router.include_router(models.router, tags=[ApiTag.MODELS])
