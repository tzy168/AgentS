"""
第 08 章｜33｜应用入口 —— 只做三件事

【知识点：main.py 的职责】
1. 创建 FastAPI 应用
2. 注册中间件和路由
3. 暴露 app 对象给 uvicorn 启动

业务代码一律不放这里。
以前写在 main.py 里的练习接口（/getuser、/search、/chat）已经删除，
对应的业务接口都在 app/api/v1/ 下面。

【知识点：应用工厂 create_app】
用函数创建 app，而不是在模块顶层直接写一长串。

好处：
1. 测试时可以创建不同配置的 app（例如关掉中间件、换测试配置）配合 TestClient
2. 多进程/多实例启动时，每个进程各自创建，互不影响
3. 结构清晰，扩展中间件、生命周期事件时都在函数里加

【知识点：启动命令不变】
    uvicorn app.main:app --reload

因为文件底部仍然有 app = create_app()，
uvicorn 通过 "app.main:app" 找得到这个对象。
如果去掉这一行，启动就会报找不到 app。
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.api import api_router
from app.core.config import settings


def create_app() -> FastAPI:
    """应用工厂：创建并配置 FastAPI 应用。"""
    app = FastAPI(
        title=settings.app_name,
        description=settings.description,
        version=settings.app_version,
    )

    # 【知识点】中间件在这里统一注册。
    # CORS：允许前端（Vite 开发服务器）跨域访问 API。
    # allow_origins 从配置读取，不同环境可以配不同域名。
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 【知识点】只注册一次：v1 的所有路由已经在 app/api/v1/api.py 里聚合好了。
    # 新增业务模块时改 api.py，不需要动这里。
    app.include_router(api_router)

    # 应用级接口：不属于任何业务模块的接口可以直接写在这里，例如根路径信息。
    # 业务接口（chat / rag / conversations / agents）一律放 app/api/v1/。
    @app.get("/")
    async def root() -> dict[str, str]:
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "description": settings.description,
        }

    return app


# uvicorn 需要通过 "app.main:app" 找到这个对象，所以必须保留
app = create_app()
