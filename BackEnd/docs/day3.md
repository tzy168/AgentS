# Day 3：Router 聚合与项目工程化（第 08 章）

本次改动整体路线：

```
main.py 逐个 include_router
↓
新增 core/constants.py（ApiTag 分组常量）
↓
升级 core/config.py（新增配置项 + get_settings 缓存）
↓
新增 app/api/v1/api.py 聚合 v1 路由
↓
main.py 改为 create_app() 应用工厂，只注册一次
↓
删除 main.py 里的练习接口
↓
新增 app/repositories 数据访问层
↓
ConversationService / RAGService 改为调用 Repository
↓
ChatRequest 默认模型与白名单改读 settings
↓
Models 接口与校验同源
↓
新增 Agents 模块（课后任务）
↓
TestClient 全接口验证 + ruff 检查
```

当前目录结构（`+` 新增，`~` 改写）：

```
BackEnd/
├── app/
│   ├── main.py                      # ~ 应用工厂 create_app，只注册 api_router
│   ├── api/
│   │   └── v1/
│   │       ├── api.py               # + v1 路由聚合层
│   │       ├── agents.py            # + Agent 路由（课后任务一）
│   │       ├── chat.py
│   │       ├── conversations.py
│   │       ├── health.py
│   │       ├── models.py            # ~ 模型列表改读 settings
│   │       └── rag.py
│   ├── core/
│   │   ├── config.py                # ~ 新增配置项 + get_settings 缓存
│   │   └── constants.py             # + ApiTag / 模型厂商映射
│   ├── repositories/                # + 数据访问层
│   │   ├── __init__.py
│   │   ├── conversation_repository.py
│   │   └── knowledge_repository.py
│   ├── schemas/
│   │   ├── chat.py                  # ~ 默认模型与白名单改读 settings
│   │   └── agent.py
│   └── services/
│       ├── agent_service.py         # + Agent 业务（课后任务三）
│       ├── chat_service.py
│       ├── conversation_service.py  # ~ 改为调用 Repository
│       └── rag_service.py           # ~ 改为调用 Repository
├── docs/
│   ├── day1.md
│   ├── day2.md
│   └── day3.md
├── .env                             # ~ 新增 API_V1_PREFIX / DEFAULT_MODEL / SUPPORTED_MODELS
└── .env.example                     # ~ 同上
```

---

## 1. 为什么不能把所有代码写在 main.py

**核心内容**：本章不加新功能，只解决一件事——把"能跑的 Demo"拆成"分层的工程"。

**关键点**：
- 后面还要加 LLM Provider、Prompt 管理、Streaming、RAG、Knowledge Base、Agent、Tool Calling、MCP、用户与权限、日志、异常、数据库、Redis，全部堆在 `main.py` 必然失控
- `main.py` 只做三件事：创建应用、注册路由、暴露 `app` 给 uvicorn
- 工程化的本质不是某个框架独有的，而是所有企业项目都要解决的问题：代码按职责拆分，模块边界清晰
- 判断分层是否合理的标准：换数据源 / 换模型 / 加模块时，需要改动的文件越少越好

---

## 2. 分层认知与主流框架对照

**核心内容**：FastAPI 项目按职责分五层，Router 只做转发，不写业务逻辑。

**关键点**：
- 接口层（Router）：接收请求、返回响应
- 契约层（Schema）：Pydantic 校验与序列化
- 业务层（Service）：业务编排
- 数据访问层（Repository）：只管存取
- 基础设施（core）：配置、常量、日志、异常、安全

| 分层职责 | Spring Boot | NestJS | FastAPI |
|---|---|---|---|
| 接口层 | Controller | Controller | API Router |
| 请求响应对象 | DTO / VO | DTO | Pydantic Schema |
| 业务层 | Service | Service | Service |
| 数据访问层 | Repository / Mapper | Repository | Repository |
| 数据库模型 | Entity | Entity | Model |
| 配置 | application.yml | ConfigModule | core/config.py |
| 依赖注入 | Spring IoC | Nest DI | Depends |
| 全局异常 | ControllerAdvice | Exception Filter | Exception Handler |
| 中间件 | Filter / Interceptor | Middleware / Guard | Middleware / Dependency |

**关键点（补充）**：
- `schemas` ≠ `models`：`schemas/` 是接口契约（`ChatRequest`），`models/` 是数据库表（ORM Entity），不要都叫 model
- Service 不直接写 SQL：ChatService 以后要做历史消息、Prompt、LLM 调用、流式、计费，再混 SQL 会迅速失控

---

## 3. core/constants.py：把字符串抽成常量

**核心内容**：Swagger 分组名和模型厂商映射集中到一处，避免到处写字符串。

**关键点**：
- 到处写 `tags=["Health"]`，改名要全局搜索替换，容易漏
- 抽成枚举后统一、可维护、拼错直接报错
- 继承 `str` 的枚举，成员本身就是字符串，注册 `tags` 和序列化 JSON 都不需要额外转换
- 课后任务二就是在这里加一行 `AGENTS`

**落地**：`app/core/constants.py`

```python
class ApiTag(str, Enum):
    HEALTH = "Health"
    CHAT = "Chat"
    CONVERSATIONS = "Conversations"
    MODELS = "Models"
    RAG = "RAG"
    AGENTS = "Agents"


MODEL_PROVIDER_PREFIXES: dict[str, str] = {
    "deepseek": "deepseek",
    "qwen": "qwen",
    "gpt": "openai",
    "kimi": "kimi",
}
```

---

## 4. core/config.py：配置项扩展 + get_settings 缓存

**核心内容**：配置写进 `.env`，用 `pydantic-settings` 读成 `Settings`，业务代码只 import `settings`。

**关键点**：
- 读取优先级：环境变量 > `.env` > 代码里的默认值
- `lru_cache` 让配置只解析一次，避免每次都读文件
- 新增 `api_v1_prefix`：把版本写进前缀，是 API 版本管理的基础
- 新增 `default_model` / `supported_models`：换模型只改 `.env`，不改代码
- `list[str]` 在 `.env` 里必须写成 JSON 数组
- `.env` 不提交 Git，提交 `.env.example`；改完 `.env` 要重启服务

**落地**：`app/core/config.py`

```python
class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_name: str = "AgentS API"
    app_version: str = "0.1.0"
    api_prefix: str = "/api"
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    default_model: str = "deepseek-chat"
    supported_models: list[str] = ["deepseek-chat", "qwen-plus", "gpt-4o-mini"]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
```

**落地**：`.env` / `.env.example`

```
API_V1_PREFIX=/api/v1
DEFAULT_MODEL=deepseek-chat
SUPPORTED_MODELS=["deepseek-chat","qwen-plus","gpt-4o-mini"]
```

---

## 5. app/api/v1/api.py：v1 路由聚合层

**核心内容**：v1 的所有 Router 集中注册，`main.py` 只注册一次 `api_router`。

**关键点**：
- 改造前每新增模块都要改 `main.py`，`main.py` 会越来越乱
- 改造后新增模块只改 `api.py`，`main.py` 保持稳定
- `prefix` 统一写在聚合层，子 Router 内部只写自己的路径（如 `/chat`），Router 文件可复用
- 以后加 v2 只需再写一个 `api_v2_router`，`main.py` 多注册一行
- 本文件绝不 import `main`，否则与 `main.py` 的 import 形成循环导入

**落地**：`app/api/v1/api.py`

```python
from fastapi import APIRouter

from app.api.v1 import agents, chat, conversations, health, models, rag
from app.core.config import settings
from app.core.constants import ApiTag

api_router = APIRouter(prefix=settings.api_v1_prefix)

api_router.include_router(health.router, tags=[ApiTag.HEALTH])
api_router.include_router(chat.router, tags=[ApiTag.CHAT])
api_router.include_router(conversations.router, tags=[ApiTag.CONVERSATIONS])
api_router.include_router(models.router, tags=[ApiTag.MODELS])
api_router.include_router(rag.router, tags=[ApiTag.RAG])
api_router.include_router(agents.router, tags=[ApiTag.AGENTS])
```

---

## 6. main.py：应用工厂 create_app

**核心内容**：`main.py` 改成用函数创建 app，并删除第 06 章的练习接口。

**关键点**：
- 应用工厂的好处：测试时可创建不同配置的 app 配合 `TestClient`；多进程启动各自创建；中间件和生命周期事件集中管理
- 文件底部必须保留 `app = create_app()`，否则 `uvicorn app.main:app --reload` 找不到对象
- 启动命令不变
- 删除的练习接口：`GET /getuser/{user_id}`、两个同名 `GET /search`、`POST /chat`、应用级 `GET /health`
- 应用级接口（如 `GET /` 服务自描述）可以直接写在 `main.py`，业务接口一律进 `app/api/v1/`

**落地**：`app/main.py`

```python
def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        description=settings.description,
        version=settings.app_version,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(api_router)

    @app.get("/")
    async def root() -> dict[str, str]:
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "description": settings.description,
        }

    return app


app = create_app()
```

**最终路由清单**（应用级）：

- `GET /`：服务自描述

（`/api/v1` 下）：

- `GET /health`：健康检查
- `GET /error-demo`：异常演示
- `POST /chat`：聊天
- `POST /conversations/{conversation_id}/chat`：会话内聊天
- `POST /conversations`：创建会话
- `GET /conversations/{conversation_id}/messages`：查询历史消息
- `GET /models`：模型列表
- `POST /rag/query`：RAG 查询
- `POST /agents/run`：Agent 运行

---

## 7. repositories：数据访问层

**核心内容**：新增 `app/repositories/`，把"数据怎么存"从 Service 里抽出来。

**关键点**：
- Repository 只返回原始数据（dict，模拟数据库一行），组装 Schema 的活交给 Service
- Service 不再关心底层是内存、PostgreSQL 还是 Redis
- 换数据源只改 Repository 内部实现，Router 与 Service 基本不动——这是分层的全部回报
- 模块级单例：保证同一条请求链路里拿到的是同一份数据，模拟"一个数据库连接"
- 内存字典是进程内的，重启即丢、多进程不共享，只适合演示，不能当持久化
- 预置 `c_demo` 会话，方便直接测 `GET /api/v1/conversations/c_demo/messages`
- `KnowledgeRepository.search` 的参数保持业务语义（`knowledge_base_id` / `top_k`），不暴露向量库概念，换向量库时上层调用方式不变

**落地**：`app/repositories/conversation_repository.py`

```python
class ConversationRepository:
    def __init__(self) -> None:
        self._conversations: dict[str, dict[str, Any]] = {}
        self._messages: dict[str, list[dict[str, Any]]] = {}
        self._seed_demo_conversation()

    def create(self, title: str) -> dict[str, Any]: ...
    def get(self, conversation_id: str) -> dict[str, Any] | None: ...
    def get_messages(self, conversation_id: str) -> list[dict[str, Any]]: ...
    def add_message(self, conversation_id: str, message: dict[str, Any]) -> None: ...


conversation_repository = ConversationRepository()
```

**落地**：`app/repositories/knowledge_repository.py`

```python
class KnowledgeRepository:
    def search(
        self,
        knowledge_base_id: str,
        top_k: int = 5,
        metadata_filter: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        # 1. 过滤（对应向量库 where / pre-filter）
        # 2. 按 score 排序（对应向量相似度）
        # 3. 截断前 top_k 条
        ...


knowledge_repository = KnowledgeRepository()
```

---

## 8. Service 改造：只编排，不造数据

**核心内容**：`ConversationService` 与 `RAGService` 不再自己造假数据，改为调用 Repository 后组装 Schema。

**关键点**：
- 调用链路：Router（收请求）→ Service（业务编排）→ Repository（数据存取）→ 数据源
- Repository 返回 dict，Pydantic 负责把 `"active"` 解析成 `ConversationStatus`、`"user"` 解析成 `MessageRole`
- RAG 三步固定为：检索 → 生成 → 组装响应；接 Embedding / 向量库 / Rerank 时只改 Repository
- Repository 不抛"有没有数据"的业务异常，判断交给 Service 层

**落地**：`app/services/conversation_service.py`

```python
async def create_conversation(
    request: ConversationCreateRequest,
) -> ConversationResponse:
    record = conversation_repository.create(title=request.title)
    return ConversationResponse(**record)


async def get_conversation_messages(
    conversation_id: str,
) -> ConversationMessagesResponse:
    messages = conversation_repository.get_messages(conversation_id)
    return ConversationMessagesResponse(
        conversation_id=conversation_id,
        messages=[ChatMessage(**message) for message in messages],
    )
```

**落地**：`app/services/rag_service.py`

```python
async def query_rag(request: RAGQueryRequest) -> RAGQueryResponse:
    documents = knowledge_repository.search(
        knowledge_base_id=request.knowledge_base_id,
        top_k=request.top_k,
        metadata_filter=request.metadata_filter,
    )
    answer = f"根据知识库 {request.knowledge_base_id} 的内容，RAG 是检索增强生成。"
    return RAGQueryResponse(
        answer=answer,
        knowledge_base_id=request.knowledge_base_id,
        sources=[SourceDocument(**document) for document in documents],
        usage=TokenUsage(...),
        trace_id=f"trace_{uuid.uuid4().hex[:8]}",
    )
```

---

## 9. Schema：默认模型与白名单改读配置

**核心内容**：`ChatRequest` 不再硬编码模型列表，默认模型也从配置来。

**关键点**：
- `default_factory=lambda: settings.default_model`：每次构造对象时读一次配置；写 `default="deepseek-chat"` 又变回硬编码
- 白名单从 `settings.supported_models` 读，和 `/models` 接口同源
- 数据校验（格式、取值范围）留在 Schema，业务校验放 Service
- 后面模型列表可升级为数据库或配置中心，业务代码不用动

**落地**：`app/schemas/chat.py`

```python
class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: list[ChatMessage] = Field(..., min_length=1, description="对话消息列表")
    model: str = Field(
        default_factory=lambda: settings.default_model, description="模型名称"
    )
    ...

    @field_validator("model")
    @classmethod
    def validate_model(cls, value: str) -> str:
        if value not in settings.supported_models:
            raise ValueError(f"不支持的模型：{value}")

        return value
```

---

## 10. Models 接口与校验同源

**核心内容**：`GET /api/v1/models` 由硬编码列表改为读 `settings.supported_models`。

**关键点**：
- 改造前 `/models` 返回 `deepseek-v4-pro / kimi-k3.1-pro`，而校验白名单是 `deepseek-chat / qwen-plus / gpt-4o-mini`，前端能选到后端不认的模型
- 现在"能选的"和"能通过的"是同一份配置
- 后端提供配置能力，前端动态渲染下拉框，前端不再写死模型列表
- 厂商目前按名字前缀推断，只是临时实现；真实项目应来自模型配置表

**落地**：`app/api/v1/models.py`

```python
def resolve_provider(model_name: str) -> str:
    for prefix, provider in MODEL_PROVIDER_PREFIXES.items():
        if model_name.startswith(prefix):
            return provider

    return "unknown"


@router.get("/models", response_model=ModelListResponse)
def get_models() -> ModelListResponse:
    return ModelListResponse(
        models=[
            ModelInfo(name=name, provider=resolve_provider(name), support_stream=True)
            for name in settings.supported_models
        ]
    )
```

---

## 11. 课后任务：新增 Agents 模块

**核心内容**：完整走一遍"新增业务模块"的标准动作，`main.py` 全程不用改。

**关键点**：
1. `app/schemas/agent.py`：请求 / 响应模型（Day 2 已预留）
2. `app/services/agent_service.py`：业务逻辑
3. `app/api/v1/agents.py`：接口层 Router
4. `app/core/constants.py`：加 `ApiTag.AGENTS`
5. `app/api/v1/api.py`：`include_router` 注册

**落地**：`app/api/v1/agents.py`

```python
router = APIRouter()


@router.post("/agents/run", response_model=ApiResponse[AgentRunResponse])
async def run(request: AgentRunRequest) -> ApiResponse[AgentRunResponse]:
    result = await run_agent(request)
    return ApiResponse[AgentRunResponse](data=result)
```

**落地**：`app/services/agent_service.py`

```python
async def run_agent(request: AgentRunRequest) -> AgentRunResponse:
    # 现在返回假步骤链：think -> tool_call -> tool_result -> final
    # 后面换成：读 Agent 配置 -> LLM 规划 -> Tool Calling 循环 -> 记录每一步
    steps = [AgentStep(step_type=AgentStepType.THINK, content=...), ...]
    return AgentRunResponse(answer=steps[-1].content, steps=steps, trace_id=...)
```

---

## 12. 依赖方向与避免循环导入

**核心内容**：项目一拆分就容易循环导入，必须遵守"上层依赖下层"的单向规则。

**关键点**：
- 允许：`router → service → repository`，`schemas → core`，`core` 不依赖任何业务模块
- 禁止：下层导入上层（例如 `repository` 里 import `service`，`api.py` 里 import `main`）
- 典型事故：`main.py` 写 `from app.api.v1 import api`，而 `api.py` 又 `from app.main import app` → 循环导入报错
- 判断信号：如果某个底层模块需要导入上层模块，通常说明设计有问题

---

## 13. 常见错误清单

1. 忘记创建 `__init__.py`：目录不被识别为 Python 包，模块找不到（课程项目建议每个目录都显式创建）
2. 从错误目录启动：不在项目根目录执行 `uvicorn app.main:app --reload`，会报模块不存在
3. `api.py` 与 `main.py` 互相 import：循环导入
4. 改完 `.env` 没重启：配置不生效（`lru_cache` 也会缓存旧值）
5. 把 Repository 的内存单例当持久化：重启数据丢失，多进程不共享

---

## 14. 验证：TestClient + ruff

**核心内容**：用 `TestClient` 直接跑全部接口，再用 `ruff` 检查代码规范。

**关键点**：
- `TestClient` 不需要先启动 uvicorn，适合快速回归
- `PYTHONPATH` 指向项目根目录，保证 `app` 包能被导入
- `ruff check app` 全部通过（本次修了 `agent_service.py` 的 import 排序）

```powershell
$env:PYTHONPATH="E:\AgentS\BackEnd"
& ".venv\Scripts\python.exe" verify.py     # TestClient 跑全部接口
& ".venv\Scripts\ruff.exe" check app
```

**验证结果**：

- `GET /`、`GET /api/v1/health`、`GET /api/v1/models` 正常
- `POST /api/v1/chat` 正常；传 `model="not-a-model"` 返回 422
- `POST /api/v1/conversations` 正常；`GET /api/v1/conversations/c_demo/messages` 返回预置的两条消息
- `POST /api/v1/rag/query` 只召回 `kb_default` 的文档，并按 `score` 降序、`top_k` 截断
- `POST /api/v1/agents/run` 返回 think / tool_call / tool_result / final 四步
- `ruff check app`：All checks passed

---

## 本次验收清单

- [ ] `main.py` 中只有 `create_app()`、`app = create_app()` 和应用级 `GET /`
- [ ] `/docs` 中 Health / Chat / Conversations / Models / RAG / Agents 六组齐全
- [ ] 新增业务模块时只改 `app/api/v1/api.py`，不动 `main.py`
- [ ] `.env` 改 `DEFAULT_MODEL` / `SUPPORTED_MODELS` 后，接口行为跟着变（需重启）
- [ ] `GET /api/v1/models` 返回的模型名都在校验白名单里
- [ ] `POST /api/v1/chat` 传白名单外的模型返回 422
- [ ] `GET /api/v1/conversations/c_demo/messages` 能取到预置消息
- [ ] `POST /api/v1/rag/query` 的 `sources` 数量不超过 `top_k`
- [ ] `uvicorn app.main:app --reload` 启动命令与之前一致
- [ ] `ruff check app` 通过

## 已解决的 Day 2 遗留问题

- `main.py` 中 `conversations_router` / `health_router` 重复注册 → 已改为聚合层统一注册
- 应用级 `POST /chat` 仍读 `request.message`（会 500）→ 已删除
- `Agent` 只有 Schema → 已补 Router、Service 并注册
- RAG / 会话 Service 直接造假数据 → 已下沉到 Repository

## 遗留问题（下一步处理）

- `tests/test_chat_api.py` 仍发送旧字段 `message`，现在会 422，需同步为 `messages`
- `tests/` 仍是打印脚本，未接入 pytest 断言；建议补 `TestClient` 用例
- 全局异常处理器未落地，`/error-demo` 返回 `{"detail": ...}`，与 `ApiResponse` 结构不一致
- `app/schemas/chat_alias_demo.py` 在模块导入时执行打印，不应被正式代码导入
- Repository 仍是内存实现，未接 PostgreSQL / Redis / pgvector
- `BackEnd/config.py` 与 `BackEnd/test.py` 是第 06 章练手脚本，且硬编码了真实 API Key；`.env.example` 里也放着真实 Key，应换成占位符并轮换密钥
- `app/models/`、`app/dependencies/` 尚未创建（接数据库与鉴权时再补）
