# Day 1：FastAPI 基础与 Chat 接口雏形

整体路线：

```
安装 FastAPI / Uvicorn
↓
创建 app = FastAPI()
↓
编写 GET /
↓
启动 uvicorn
↓
访问 /docs
↓
编写 /health
↓
学习 Path 参数
↓
学习 Query 参数
↓
学习 POST 请求体
↓
Pydantic 请求校验
↓
Response Model
↓
抽离 ChatService
↓
拆分 APIRouter
↓
统一 /api/v1 前缀
↓
统一响应结构
↓
基础异常处理
↓
完成 /api/v1/chat 接口雏形
```

最终目录结构：

```
BackEnd/
├── app/
│   ├── main.py                  # 应用入口：创建 app、注册路由、CORS
│   ├── api/
│   │   └── v1/
│   │       ├── health.py        # 健康检查路由
│   │       └── chat.py          # Chat 路由（Controller 层）
│   ├── core/
│   │   └── config.py            # 配置与 Settings
│   ├── schemas/
│   │   ├── chat.py              # ChatRequest / ChatResponse
│   │   └── response.py          # 统一响应结构 ApiResponse
│   └── services/
│       └── chat_service.py      # 业务逻辑（目前是模拟实现）
├── docs/day1.md
├── requirements.txt
└── .env
```

---

## 1. 安装 FastAPI / Uvicorn

**核心内容**：安装框架本体、ASGI 服务器、配置管理、代码检查工具。

**关键点**：
- `fastapi[standard]` 自带 `uvicorn`、接口调试所需依赖，省去单独安装
- `uvicorn` 是 ASGI 服务器，FastAPI 只是应用框架，需要服务器来跑
- `pydantic-settings` 用于从 `.env` 读取配置，避免硬编码
- 建议在虚拟环境 `.venv` 中安装，避免污染全局 Python

**落地**：`requirements.txt`

```
fastapi[standard]==0.162.0
pydantic-settings==2.16.1
openai==3.39.0
ruff==0.17.3
```

安装与启动：

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

---

## 2. 创建 app = FastAPI()

**核心内容**：实例化 FastAPI 应用对象，它是一切路由、中间件、文档的载体。

**关键点**：
- `app` 就是 ASGI 应用实例，`uvicorn app.main:app` 中的 `:app` 指的就是它
- 构造参数 `title / description / version` 会直接展示在 `/docs` 页面上
- 这些元信息从配置读取，方便多环境区分
- 一个项目通常只有一个 `app` 实例

**落地**：`app/main.py`

```python
app = FastAPI(
    title=settings.app_name,
    description=settings.description,
    version=settings.app_version,
)
```

---

## 3. 编写 GET /

**核心内容**：用最简单的根路由验证服务是否跑通。

**关键点**：
- `@app.get("/")` 是装饰器注册路由，等价于 `router.add_api_route`
- 路由函数用 `async def`，FastAPI 内部是异步模型，后续调用 LLM 不会阻塞
- 直接返回 `dict`，FastAPI 会自动序列化为 JSON
- 根路由适合做服务自描述（名称 / 版本 / 描述）

**落地**：`app/main.py`

```python
@app.get("/")
async def root():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "description": settings.description,
    }
```

---

## 4. 启动 uvicorn

**核心内容**：用命令行把应用跑起来。

**关键点**：
- `app.main` 是 Python 模块路径，`:app` 是模块里的变量名
- `--reload` 是开发模式，改代码自动重启；生产环境不要加
- 默认端口 `8000`，可用 `--port` 指定
- 常见启动报错优先检查：工作目录是否为 `BackEnd/`、虚拟环境是否激活

**落地**：

```bash
uvicorn app.main:app --reload
# http://127.0.0.1:8000
```

---

## 5. 访问 /docs

**核心内容**：FastAPI 自动生成的交互式 API 文档。

**关键点**：
- `/docs` 是 Swagger UI，可直接在页面上发请求调试
- `/redoc` 是另一种文档风格，适合阅读
- 文档内容由路由声明、类型注解、Pydantic 模型自动推导
- `response_model`、`Field(description=...)` 都会体现在文档里，这是写清楚模型的直接收益

---

## 6. 编写 /health

**核心内容**：健康检查接口，供监控、负载均衡、容器探针使用。

**关键点**：
- 返回固定结构，不要有副作用，也不要依赖业务逻辑
- 生产环境可扩展检查：数据库、Redis、向量库、LLM 服务是否可用
- 该接口后续会被抽到独立路由文件 `app/api/v1/health.py`

**落地**：`app/main.py`（早期）→ `app/api/v1/health.py`（当前）

```python
@router.get("/health")
async def health():
    return {"status": "ok", "service": "ai-agent-course", "version": "0.1.0"}
```

---

## 7. 学习 Path 参数

**核心内容**：把 URL 路径中的一段作为参数传入路由函数。

**关键点**：
- 函数参数名必须与路径中的占位符名一致：`{user_id}` ↔ `user_id`
- 类型注解 `int` 会自动做类型转换和校验，传非数字直接 422
- 路径参数默认必填，无法给默认值
- 业务上“查不到”不应混在 200 响应里，正式版本应抛 `HTTPException(404)`

**落地**：`app/main.py`

```python
@app.get("/getuser/{user_id}")
async def get_user(user_id: int):
    # /getuser/1 → user_id = 1（int 类型）
    ...
```

---

## 8. 学习 Query 参数

**核心内容**：URL 中 `?key=value` 形式的查询参数。

**关键点**：
- 函数参数若不在路径里，FastAPI 自动识别为 Query 参数
- 有默认值 = 非必填；无默认值 = 必填
- 用 `Query(...)` 可做精细控制：`min_length / max_length / ge / le / description`
- `Query(...)` 的 `...` 表示必填，`Query(default=1)` 表示默认值
- 注意：同一个路径 `@app.get("/search")` 只能注册一次，重复定义会互相覆盖，实际生效的是后注册的那个

**落地**：`app/main.py`

```python
@app.get("/search")
async def search_2(
    q: str = Query(..., min_length=1, max_length=50, description="搜索关键词"),
    page: int = Query(default=1, ge=1, description="页码"),
    page_size: int = Query(default=10, ge=1, le=100, description="每页数量"),
):
    ...
```

---

## 9. 学习 POST 请求体

**核心内容**：用 POST + JSON body 传递结构化数据，聊天接口的典型形态。

**关键点**：
- 请求体用 Pydantic 模型声明，FastAPI 自动解析 JSON
- 参数类型是 `BaseModel` 子类时，自动识别为 body，而不是 query
- 校验失败自动返回 422，并给出字段级错误信息
- 聊天场景适合 POST：参数多、内容长、不适合放 URL

**落地**：`app/main.py`

```python
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    return ChatResponse(answer=f"你问的是：{request.message}", model=request.model)
```

---

## 10. Pydantic 请求校验

**核心内容**：用声明式模型完成字段类型、范围、自定义规则校验。

**关键点**：
- `Field(...)` 中 `...` 表示必填；`default=` 表示可选
- `min_length / max_length / ge / le` 是常用约束，报错自动映射到 422
- `@field_validator` 做自定义校验（如白名单模型名）
- 分层原则：**格式/数据校验放 Pydantic，业务校验放 Service**
- 校验失败时不要自己 try/except，交给框架统一处理

**落地**：`app/schemas/chat.py`

```python
class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="用户问题")
    model: str = Field(default="deepseek-chat", description="模型名称")
    temperature: float = Field(default=0.7, ge=0, le=2, description="温度")
    stream: bool = Field(default=False, description="是否流式输出")

    @field_validator("model")
    @classmethod
    def validate_model(cls, value: str) -> str:
        supported_models = ["deepseek-chat", "qwen-plus", "gpt-4o-mini"]
        if value not in supported_models:
            raise ValueError(f"不支持的模型：{value}")
        return value
```

---

## 11. Response Model

**核心内容**：用 `response_model` 约束接口的返回结构。

**关键点**：
- 作用有四：生成文档、序列化、过滤多余字段、类型安全
- 会按模型裁剪字段，内部字段不会意外泄露给前端
- 企业项目推荐显式声明，不要裸返回 dict
- 返回类型注解 `-> ChatResponse` 只是提示，`response_model` 才真正生效

**落地**：`app/schemas/chat.py`、`app/main.py`

```python
class ChatResponse(BaseModel):
    answer: str = Field(..., description="AI 回答")
    model: str = Field(..., description="模型名称")

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    ...
```

---

## 12. 抽离 ChatService

**核心内容**：把业务逻辑从路由函数中移到 Service 层。

**关键点**：
- 路由函数只做三件事：接请求、调 Service、返回响应
- Service 不感知 HTTP，只处理业务，方便复用和单测
- 后续替换成真实 LLM 调用时，只改 Service，不动路由
- 当前用 `asyncio.sleep(0.5)` 模拟耗时，保持异步接口形态
- 分层链路：Router(Controller) → Service → LLM / DB / Redis / RAG / Agent

**落地**：`app/services/chat_service.py`

```python
async def chat_with_ai(request: ChatRequest) -> ChatResponse:
    await asyncio.sleep(0.5)          # 模拟 LLM 耗时
    if "AI Agent" in request.message:
        answer = "..."
    elif "RAG" in request.message:
        answer = "..."
    else:
        answer = f"这是一个模拟回答：你刚才问的是「{request.message}」。"
    return ChatResponse(answer=answer, model=request.model)
```

改造节奏：接口跑通 → 请求体校验 → Service 跑通 → 假数据返回 → 替换真实 LLM。

---

## 13. 拆分 APIRouter

**核心内容**：按业务域把路由拆到不同文件，用 `APIRouter` 组装。

**关键点**：
- 每个模块创建自己的 `router = APIRouter()`
- 在 `main.py` 用 `app.include_router(...)` 汇总
- 拆分后 `main.py` 只保留应用级配置：创建 app、CORS、注册路由
- 好处：多人协作不冲突、职责清晰、便于按模块加中间件和依赖

**落地**：`app/api/v1/health.py`、`app/api/v1/chat.py`、`app/main.py`

```python
# app/api/v1/chat.py
router = APIRouter()

@router.post("/chat", response_model=ApiResponse)
async def chat(request: ChatRequest) -> ApiResponse:
    result = await chat_with_ai(request)
    return ApiResponse(data=result.model_dump())

# app/main.py
app.include_router(health_router, prefix="/api/v1", tags=["Health"])
app.include_router(chat_router, prefix="/api/v1", tags=["Chat"])
```

注意：`include_router` 只应调用一次，重复注册会出现重复路由；`tags` 用于在 `/docs` 中分组。

---

## 14. 统一 /api/v1 前缀

**核心内容**：所有业务接口挂在版本化前缀下，便于后续升级。

**关键点**：
- 前缀在 `include_router(prefix="/api/v1")` 上统一加，不在每个路由里手写
- 版本化后未来可平滑新增 `/api/v2`，不影响老客户端
- 前缀也可从配置读取（`settings.api_prefix`），避免硬编码
- 根路径 `/` 和 `/health` 通常保留在应用级，供探针使用

**最终路径**：
- `GET /`：服务自描述
- `GET /api/v1/health`：健康检查
- `POST /api/v1/chat`：聊天接口

---

## 15. 统一响应结构

**核心内容**：所有接口返回统一的 `{code, message, data}` 结构。

**关键点**：
- 前端只需处理一种响应格式，减少分支判断
- `code` 是业务状态码（0 表示成功），与 HTTP 状态码分离
- `data: Any` 承载具体业务数据，保持模型通用
- 用 `model_dump()` 把 Pydantic 对象转成 dict 再塞进 `data`
- 后续可给 `ApiResponse` 加泛型，让 `data` 带类型

**落地**：`app/schemas/response.py`

```python
class ApiResponse(BaseModel):
    code: int = Field(default=0, description="业务状态码")
    message: str = Field(default="success", description="提示信息")
    data: Any = Field(default=None, description="响应数据")
```

返回示例：

```json
{ "code": 0, "message": "success", "data": { "answer": "...", "model": "deepseek-chat" } }
```

---

## 16. 基础异常处理

**核心内容**：统一处理参数错误、业务错误和未捕获异常，保证响应结构一致。

**关键点**：
- 抛错用 `HTTPException(status_code=..., detail=...)`，不要在路由里 `return {"error": ...}`
- 422 由 FastAPI 自动产生，可用 `RequestValidationError` handler 包装成统一结构
- 业务异常建议自定义异常类，再由全局 handler 转成 `ApiResponse`
- 兜底 `Exception` handler 必须记录日志，且不能把堆栈返回给前端
- 当前项目只在 Service 中引入了 `HTTPException`，全局异常处理器尚未实现，是下一步要补的点

**建议形态**：`app/main.py`

```python
from fastapi import Request
from fastapi.responses import JSONResponse

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"code": 500, "message": "服务器内部错误", "data": None},
    )
```

---

## 17. 完成 /api/v1/chat 接口雏形

**核心内容**：把前面所有能力串成一条完整链路。

**关键点**：
- 请求：`POST /api/v1/chat`，body 为 `ChatRequest`
- 校验：Pydantic 负责字段与模型白名单校验
- 业务：`chat_with_ai` 处理逻辑（当前为模拟回答）
- 响应：`ApiResponse` 统一包裹，`data` 内为 `ChatResponse`
- 这是“最小可运行骨架”，后续只需替换 Service 内部实现即可接入真实 LLM

**验证方式**：

```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d "{\"message\":\"什么是 RAG\"}"
```

预期返回：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "answer": "RAG 是检索增强生成，通常用于让大模型结合企业私有知识库回答问题。",
    "model": "deepseek-chat"
  }
}
```

---

## 今日验收清单

- [ ] 服务能通过 `uvicorn app.main:app --reload` 启动
- [ ] `/docs` 能看到 Health / Chat 两组接口
- [ ] Path、Query 参数校验生效，非法参数返回 422
- [ ] `ChatRequest` 的模型白名单校验生效
- [ ] `POST /api/v1/chat` 返回统一响应结构
- [ ] 路由函数中不含业务逻辑，业务都在 Service 层
- [ ] `main.py` 只承担应用装配职责

## 遗留问题（下一步处理）

- `app/main.py` 中 `health_router` 被重复注册，`/search` 被重复定义，需清理
- 全局异常处理器与自定义业务异常尚未落地
- Service 仍是模拟回答，待接入真实 LLM 客户端
- 接口未加日志、请求 ID 与超时控制
