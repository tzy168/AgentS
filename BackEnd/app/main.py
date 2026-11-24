from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.chat import router as chat_router
from app.api.v1.conversations import router as conversations_router
from app.api.v1.health import router as health_router
from app.api.v1.models import router as models_router
from app.api.v1.rag import router as rag_router
from app.core.config import settings
from app.schemas.chat import ChatRequest, ChatResponse

app = FastAPI(
    title=settings.app_name,
    description=settings.description,
    version=settings.app_version,
)

app.include_router(health_router, prefix="/api/v1", tags=["Health"])
app.include_router(chat_router, prefix="/api/v1", tags=["Chat"])
app.include_router(conversations_router, prefix="/api/v1", tags=["Conversations"])
app.include_router(models_router, prefix="/api/v1", tags=["Models"])
app.include_router(conversations_router, prefix="/api/v1", tags=["Conversations"])
app.include_router(rag_router, prefix="/api/v1", tags=["RAG"])


# 配置 CORS 中间件
# 作用： 允许指定的域名访问 API
app.add_middleware(
    CORSMiddleware,  # 中间件类
    # 允许的域名
    # * 表示允许所有域名
    allow_origins=settings.cors_origins,  # 允许的域名
    allow_credentials=True,  # 允许携带凭证
    # 允许的请求方法
    # * 表示允许所有方法
    allow_methods=["*"],  # 允许的请求方法
    allow_headers=["*"],  # 允许的请求头
)

app.include_router(health_router, prefix="/api/v1", tags=["Health"])


@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": settings.description,
    }


# 后面项目复杂之后，health 接口还可以检查：
# 数据库是否连接正常
# Redis 是否连接正常
# 向量数据库是否连接正常
# LLM 服务是否可用
@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/getuser/{user_id}")
async def get_user(user_id: int):
    """
    http://127.0.0.1:8000/getuser/1
    Path 参数
    """
    users = [{"id": 1, "name": "张三"}, {"id": 2, "name": "李四"}]
    user = next((u for u in users if u["id"] == user_id), None)
    if user:
        return {
            "user": user,
        }
    else:
        return {"status": "No user found"}


@app.get("/search")
async def search_1(q: str, page: int = 1, page_size: int = 10):
    """
    http://127.0.0.1:8000/search?q=agent&page=2&page_size=20
    如果有默认值代表参数不是必填的
    """
    return {"q": q, "page": page, "page_size": page_size}


@app.get("/search")
async def search_2(
    q: str = Query(..., min_length=1, max_length=50, description="搜索关键词"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=10, ge=1, le=100, description="每页数量"),
):
    """
    Query 参数增加校验规则
    """
    return {"q": q, "page": page, "page_size": page_size}


# response_model 表示响应模型
# 1. 告诉 Swagger 这个接口返回什么结构
# 2. 对返回数据进行序列化
# 3. 过滤不应该返回的字段
# 4. 企业项目里面推荐明确写 response_model
# async def chat(request: ChatRequest) -> ChatResponse
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    return ChatResponse(answer=f"你问的是：{request.message}", model=request.model)


# 路由函数只应该负责：
# 接收请求
# 调用业务服务
# 返回响应
# chat_with_ai 抽出去放在service里
# @app.post("/chat_1", response_model=ChatResponse)
# async def chat(request: ChatRequest) -> ChatResponse:
#     return await chat_with_ai(request)


# 前端请求
#    ↓
# FastAPI Router 路由函数 = Controller，Controller / Router 负责接收请求
#    ↓
# Service 业务服务 Service 负责业务逻辑
#    ↓
# LLM / Database / Redis / RAG / Agent 实现


# 第一步：接口跑通
# 第二步：请求体校验跑通
# 第三步：Service 跑通
# 第四步：用假数据模拟返回
# 第五步：再替换成真实 LLM 调用


# uvicorn app.main:app --reload
# uvicorn
# = 启动服务器

# app.main
# = Python 模块路径

# :app
# = main.py 里面的 app 对象

# --reload
# = 开发模式，代码变更后自动重启


# 企业项目里面，复杂接口尽量使用 Request Model 和 Response Model。
