# Day 4：FastAPI 依赖注入（第 09 章）

本次改动整体路线：

```
接口里手写 Header / 建连接 / 建 Provider
↓
新增 app/dependencies 目录
↓
最简依赖 get_request_source（health 接口注入 source）
↓
verify_api_key：API Key 校验依赖（401 / 403）
↓
get_current_user：从 Header 解析当前用户（子依赖 verify_api_key）
↓
Router 级别依赖：Chat / Conversations / RAG / Agents / Demo 统一鉴权
↓
require_admin：管理员权限依赖（Models 接口）
↓
get_db：yield 资源型依赖，请求结束自动关闭
↓
get_llm_provider + LLMProvider 抽象
↓
Pagination 依赖类：分页参数复用
↓
get_agent_context：组合依赖，聚合成上下文对象
↓
新增 /demo/chat 演示多依赖同时注入
↓
TestClient 验证 401 / 403 / 200 三条路径
```

当前目录结构（`+` 新增，`~` 改写）：

```
BackEnd/
├── app/
│   ├── main.py
│   ├── api/
│   │   └── v1/
│   │       ├── api.py               # ~ Router 级别依赖 + 注册 demo
│   │       ├── agents.py            # ~ 注入 AgentContext
│   │       ├── chat.py              # ~ 注入 current_user
│   │       ├── conversations.py     # ~ 注入 current_user / db / pagination
│   │       ├── demo.py              # + 多依赖注入演示接口
│   │       ├── health.py            # ~ 注入 source（最简依赖）
│   │       ├── models.py            # ~ Depends(require_admin)
│   │       └── rag.py               # ~ 注入 db
│   ├── core/
│   │   ├── config.py                # ~ 新增 api_key
│   │   └── constants.py             # ~ 新增 ApiTag.DEMO
│   ├── dependencies/                # + 依赖注入层
│   │   ├── __init__.py
│   │   ├── api_key.py               # verify_api_key
│   │   ├── auth.py                  # get_current_user / require_admin
│   │   ├── database.py              # MockDBSession / get_db（yield）
│   │   ├── llm.py                   # get_llm_provider
│   │   ├── pagination.py            # Pagination（依赖类）
│   │   ├── agent.py                 # AgentContext / get_agent_context
│   │   └── request.py               # get_request_source（最简依赖）
│   ├── repositories/
│   ├── schemas/
│   │   ├── chat.py                  # ~ ChatResponse 新增 user_id
│   │   ├── demo.py                  # + 演示接口请求 / 响应
│   │   └── user.py                  # + CurrentUser / UserRole
│   └── services/
│       ├── agent_service.py         # ~ 接收 AgentContext
│       ├── chat_service.py          # ~ 接收 current_user
│       ├── conversation_service.py  # ~ 接收 db / pagination
│       ├── llm_provider.py          # + LLMProvider 抽象 + Mock 实现
│       └── rag_service.py           # ~ 接收 db
├── docs/day4.md
├── ruff.toml                        # + B008 豁免 FastAPI 依赖写法
├── .env                             # ~ 新增 API_KEY
└── .env.example                     # ~ 新增 API_KEY
```

---

## 1. 为什么需要依赖注入

**核心内容**：把"当前用户、API Key、DB Session、LLM Provider、权限"这些公共能力从接口里抽出来，交给 `Depends` 自动装配。

**关键点**：
- 没有依赖注入时，接口会变成这样：

```python
@router.post("/chat")
async def chat(request: ChatRequest):
    api_key = request.headers.get("x-api-key")
    user = get_user_by_api_key(api_key)
    db = create_db_session()
    llm = create_llm_provider()
    result = await chat_service.chat(request, user, db, llm)
    return result
```

- 问题：重复代码多、接口臃肿、不好测试、不好替换实现、资源释放难统一
- 依赖注入的核心不是"高级"，而是**解耦**：接口不关心某个东西怎么来的，只声明"我需要它"
- 对 AI 项目尤其重要：接口不该关心"这次用的是 DeepSeek 还是 Qwen"，那是依赖函数的事

---

## 2. 和 Spring Boot / NestJS 对比

| 场景 | Spring Boot | NestJS | FastAPI |
|---|---|---|---|
| 依赖注入核心 | Spring IoC | Nest DI Container | `Depends` |
| 注入 Service | `@Autowired` / 构造器注入 | constructor 注入 | 函数参数 `Depends` |
| 当前用户 | ArgumentResolver / SecurityContext | Guard / Decorator | `Depends(get_current_user)` |
| 权限校验 | Filter / Interceptor / Security | Guard | Router / 接口级 Dependency |
| 数据库 Session | Repository / Transaction | Provider / Repository | `Depends(get_db)` |
| 配置 | `@Value` / ConfigurationProperties | ConfigService | `Depends(get_settings)` |
| 资源释放 | 生命周期管理 | Provider 生命周期 | `yield` 依赖 |
| 接口鉴权 | Spring Security | Guard | `Depends(verify_api_key)` |

**关键点**：FastAPI 没有庞大的 IoC 容器，写法更函数式——一个 callable 就是依赖。

---

## 3. dependencies 目录与最简 Depends

**核心内容**：所有依赖函数统一放 `app/dependencies/`，按职责拆文件，Router 保持干净。

**关键点**：
- 依赖函数不要散落在 Router 里，否则公共逻辑被复制、Router 看不出业务重点
- `Depends` 的本质：执行依赖 → 把返回值塞给参数 → 抛异常就中断请求
- 最简示例（health 接口）：

```python
async def get_request_source() -> str:
    return "fastapi-depends"


@router.get("/health")
async def health(source: str = Depends(get_request_source)) -> dict[str, str]:
    return {"status": "ok", "source": source}
```

---

## 4. API Key 校验依赖

**核心内容**：`verify_api_key` 从 Header 读 `x-api-key`，没传 401，传错 403。

**关键点**：
- Header 参数写 `x_api_key`，FastAPI 默认把下划线转中划线，实际读 `x-api-key`
- 401 表示"没给凭证"，403 表示"凭证无效或无权限"，语义要分清
- API Key 目前放 `.env`（`API_KEY`），真实项目存数据库，支持多租户、过期、限流、吊销

**落地**：`app/dependencies/api_key.py`

```python
async def verify_api_key(
    x_api_key: str | None = Header(default=None, description="调用方 API Key"),
) -> str:
    if not x_api_key:
        raise HTTPException(status_code=401, detail="未认证：缺少 x-api-key 请求头")
    if x_api_key != settings.api_key:
        raise HTTPException(status_code=403, detail="API Key 无效")
    return x_api_key
```

---

## 5. Router 级别依赖

**核心内容**：`include_router(..., dependencies=[Depends(verify_api_key)])`，整个 Router 下所有接口自动鉴权。

**关键点**：
- 不想每个接口写一遍 `Depends`，就加在 Router 上
- 只校验不注入：接口函数拿不到 `verify_api_key` 的返回值
- 需要返回值时，写在函数参数里（对应本章第 6 节）
- 是否保护某个 Router 是业务决策：`health` 保持开放，方便监控系统探活

**落地**：`app/api/v1/api.py`

```python
api_router.include_router(health.router, tags=[ApiTag.HEALTH])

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

# Models 的权限写在接口参数里，见第 8 节
api_router.include_router(models.router, tags=[ApiTag.MODELS])
```

---

## 6. 两种 Depends 用法：只校验 vs 拿返回值

**核心内容**：搞清楚"写在 Router 上"和"写在参数里"的区别。

**关键点**：
- 只校验：`dependencies=[Depends(verify_api_key)]`，失败就返回错误，成功继续，接口拿不到结果
- 要使用返回结果：`current_user: CurrentUser = Depends(get_current_user)`
- 同一请求里两者可以共存，靠 Depends 缓存只执行一次

---

## 7. 子依赖与 Depends 缓存

**核心内容**：`get_current_user` 依赖 `verify_api_key`，形成依赖链；同一请求内依赖结果默认缓存。

**关键点**：
- 子依赖：依赖函数自己也可以有 `Depends` 参数
- 依赖链：`verify_api_key -> get_current_user -> 接口`
- 缓存：同一请求内相同依赖只执行一次（`use_cache=True` 默认），数据库连接、用户查询不会被重复执行
- 想每次重跑可设 `Depends(fn, use_cache=False)`，课程里一般不需要

**落地**：`app/dependencies/auth.py`

```python
async def get_current_user(
    x_user_id: str | None = Header(default=None, description="用户 ID（模拟登录态）"),
    x_user_name: str | None = Header(default=None, description="用户名"),
    x_user_role: UserRole = Header(default=UserRole.USER, description="用户角色"),
    _api_key: str = Depends(verify_api_key),
) -> CurrentUser:
    if not x_user_id:
        raise HTTPException(status_code=401, detail="未认证：缺少 x-user-id 请求头")

    return CurrentUser(
        user_id=x_user_id, username=x_user_name or x_user_id, role=x_user_role
    )
```

---

## 8. 权限依赖：只允许管理员

**核心内容**：`require_admin` 依赖 `get_current_user`，非 admin 返回 403。

**关键点**：
- 权限逻辑集中在一个依赖里，接口只声明"我需要管理员"
- 依赖组合：`verify_api_key -> get_current_user -> require_admin -> 接口`
- 真实项目里角色来自 JWT 或数据库，不能像本章这样用 Header 模拟
- 后续可扩展成 RBAC / 权限点校验，思想不变

**落地**：`app/dependencies/auth.py` + `app/api/v1/models.py`

```python
async def require_admin(
    current_user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="无权限：该接口仅管理员可访问")
    return current_user


@router.get("/models", response_model=ModelListResponse)
def get_models(
    current_user: CurrentUser = Depends(require_admin),
) -> ModelListResponse:
    ...
```

---

## 9. 资源型依赖：DB Session 为什么必须用 yield

**核心内容**：`get_db` 用 `yield` 提供 Session，请求结束后在 `finally` 里关闭。

**关键点**：
- `return` 版本只创建不关闭，连接会被长期占用，异常时也无法保证释放
- `yield` 版本：`yield` 前是"请求前准备"，`yield` 后 `finally` 是"响应后清理"
- 同样的模式适用于 Redis Client、HTTP Client、MCP Client
- 本章用 `MockDBSession` 模拟：有 `session_id`、记录执行过的 SQL、有 `close()`

**落地**：`app/dependencies/database.py`

```python
class MockDBSession:
    def __init__(self) -> None:
        self.session_id = f"db_{uuid.uuid4().hex[:8]}"
        self.queries: list[str] = []
        self.closed = False

    def execute(self, sql: str) -> None:
        if self.closed:
            raise RuntimeError("Session 已关闭，不能再执行 SQL")
        self.queries.append(sql)

    def close(self) -> None:
        self.closed = True


async def get_db() -> AsyncIterator[MockDBSession]:
    db = MockDBSession()
    try:
        yield db
    finally:
        db.close()
```

---

## 10. LLM Provider 依赖

**核心内容**：接口只依赖 `LLMProvider` 抽象，具体实现（Mock / DeepSeek / Qwen）由依赖函数决定。

**关键点**：
- 上层依赖"能力约定"（有 `name`、有 `chat`），不依赖厂商 SDK
- 换模型只改 `build_provider` 和依赖层，接口与 Service 不动
- 测试时可替换成假 Provider，不联网、不花钱
- 依赖不一定是全局单例，按请求创建也合理（不同请求可能选不同模型）

**落地**：`app/services/llm_provider.py` + `app/dependencies/llm.py`

```python
class LLMProvider(ABC):
    name: str

    @abstractmethod
    async def chat(self, messages: list[dict[str, str]]) -> str: ...


class MockLLMProvider(LLMProvider):
    def __init__(self, model: str) -> None:
        self.name = model

    async def chat(self, messages: list[dict[str, str]]) -> str:
        question = messages[-1]["content"] if messages else ""
        return f"（{self.name}）这是模拟回答：你问的是「{question}」。"


def build_provider(model: str) -> LLMProvider:
    return MockLLMProvider(model=model)


# dependencies/llm.py
async def get_llm_provider() -> LLMProvider:
    return build_provider(settings.default_model)
```

---

## 11. 依赖类：Class as Dependency

**核心内容**：`Pagination` 类本身就是依赖，接口写 `pagination: Pagination = Depends()` 即可。

**关键点**：
- 只要是 callable 就能当依赖，类也行：FastAPI 调用构造函数，把 Query 参数解析后作为构造参数
- 分页这种"一组参数"封装成类，所有列表接口复用，校验规则只写一份
- 接口里不再出现 `page: int = Query(...)`、`page_size: int = Query(...)` 这样的重复代码

**落地**：`app/dependencies/pagination.py` + `conversations.py`

```python
class Pagination:
    def __init__(
        self,
        page: int = Query(default=1, ge=1, description="页码，从 1 开始"),
        page_size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    ) -> None:
        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    def apply(self, items: list[Any]) -> list[Any]:
        return items[self.offset : self.offset + self.page_size]


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(
    conversation_id: str = Path(..., description="会话 ID"),
    pagination: Pagination = Depends(),
    db: MockDBSession = Depends(get_db),
):
    ...
```

---

## 12. 上下文依赖：get_agent_context

**核心内容**：把当前用户、DB、Provider、Trace 聚合成一个 `AgentContext`，接口只依赖一个参数。

**关键点**：
- 依赖注入不仅能注入"值"，也能注入"上下文对象"
- 好处：Agent 能力越加越多，接口签名不会膨胀
- `AgentContext` 用 `dataclass` 而非 Pydantic：它不是接口契约，不需要序列化，还持有 Session / Provider 对象

**落地**：`app/dependencies/agent.py`

```python
@dataclass
class AgentContext:
    user: CurrentUser
    db: MockDBSession
    llm: LLMProvider
    trace_id: str
    metadata: dict[str, str] = field(default_factory=dict)


async def get_agent_context(
    current_user: CurrentUser = Depends(get_current_user),
    db: MockDBSession = Depends(get_db),
    llm: LLMProvider = Depends(get_llm_provider),
) -> AgentContext:
    return AgentContext(
        user=current_user,
        db=db,
        llm=llm,
        trace_id=f"trace_{uuid.uuid4().hex[:8]}",
        metadata={"workspace_id": "ws_default", "cost_budget": "unlimited"},
    )
```

---

## 13. 多依赖同时注入：/demo/chat

**核心内容**：一个接口同时注入用户、DB、Provider，接口只写业务。

**关键点**：
- 请求体只有一个 `message`，却能拿到三样公共能力
- 接口里不出现 Header 解析、Session 创建、Provider 初始化
- 这就是真实 AI Chat 接口的雏形

**落地**：`app/api/v1/demo.py`

```python
@router.post("/demo/chat", response_model=ApiResponse[DemoChatResponse])
async def demo_chat(
    request: DemoChatRequest,
    current_user: CurrentUser = Depends(get_current_user),
    db: MockDBSession = Depends(get_db),
    llm: LLMProvider = Depends(get_llm_provider),
) -> ApiResponse[DemoChatResponse]:
    db.execute(f"INSERT INTO chat_logs (user_id, question) VALUES (...)")
    answer = await llm.chat([{"role": "user", "content": request.message}])

    return ApiResponse[DemoChatResponse](
        data=DemoChatResponse(
            answer=answer,
            model=llm.name,
            user_id=current_user.user_id,
            db_session_id=db.session_id,
        )
    )
```

---

## 14. Service 层如何配合依赖注入

**核心内容**：Service 不创建依赖，只接收注入进来的对象。

**关键点**：
- Service 里不出现 `create_db_session()`、不解析 Header
- Service 与 HTTP 无关，可在 CLI / 定时任务 / 消息队列中复用
- 测试时直接传假对象即可
- `chat_with_ai(request, current_user)`、`create_conversation(request, current_user, db)`、`query_rag(request, db)`、`run_agent(request, context)` 都是这个思路

---

## 15. 常见错误清单

1. **忘记导入 `Depends`**：`NameError: name 'Depends' is not defined`，或误用成 `from fastapi import depends`
2. **把 `Depends` 写成函数调用**：`current_user: CurrentUser = Depends(get_current_user())` 会直接执行函数并把结果当依赖，少了括号才是对的
3. **依赖函数里返回 coroutine**：`def get_db(): return some_async()` 而不是 `yield`，导致资源不释放；异步依赖要用 `async def` + `yield`
4. **Router 级依赖拿不到返回值**：写在 `dependencies=[...]` 里就不可能在函数参数中使用，需要用返回值就写在参数上
5. **把权限逻辑写死在接口里**：`if current_user.role != "admin": raise ...` 散落在各接口，改规则要全项目搜索；应抽成 `require_admin`
6. **依赖之间循环引用**：A 依赖 B、B 又依赖 A，启动即报错；依赖链必须是单向的
7. **ruff B008 误报**：`Depends(...)` 写在参数默认值会被 B008 判为错误，本项目在 `ruff.toml` 里把 FastAPI 的相关函数加入 `extend-immutable-calls` 豁免

---

## 16. 依赖函数应该放哪里

**核心内容**：按职责拆分，不要都塞进 Router。

```
app/dependencies/
├── api_key.py       # 调用方凭证
├── auth.py          # 当前用户、角色权限
├── database.py      # DB Session / 事务
├── llm.py           # LLM Provider
├── pagination.py    # 分页参数
├── agent.py         # Agent 上下文
└── request.py       # 请求级信息（Trace ID、客户端版本等）
```

**关键点**：Router 只声明依赖，不实现依赖；依赖可以依赖 `core` / `schemas`，但不反向依赖 Router。

---

## 17. 验证：TestClient 三条路径

**核心内容**：验证 401（无 key）、403（角色不足）、200（正常）三条路径。

```powershell
$env:PYTHONPATH="E:\AgentS\BackEnd"
& ".venv\Scripts\python.exe" verify.py
& ".venv\Scripts\ruff.exe" check app
```

请求头约定：

| Header | 含义 | 示例 |
|---|---|---|
| `x-api-key` | 调用方凭证 | `dev-api-key` |
| `x-user-id` | 当前用户 ID（模拟登录态） | `u_001` |
| `x-user-name` | 用户名 | `zhangsan` |
| `x-user-role` | 角色 | `user` / `admin` |

**验证结果**：

- `GET /api/v1/health` → 200，返回 `source: fastapi-depends`（最简依赖生效）
- `GET /api/v1/models` 无 key → 401；普通用户 → 403；管理员 → 200
- `POST /api/v1/chat` 无 key → 401；带 key → 200 且 `data.user_id = u_001`
- `POST /api/v1/demo/chat` → 200，返回 `model`、`user_id`、`db_session_id`（三个依赖都注入成功，且每个请求 session_id 不同）
- `POST /api/v1/conversations` → 200（db 依赖被注入并记录了 SQL）
- `GET /api/v1/conversations/c_demo/messages?page=1&page_size=1` → 只返回 1 条消息（分页依赖生效）
- `POST /api/v1/rag/query` → 200
- `POST /api/v1/agents/run` → 200，`steps[0].metadata` 里带 `user_id` / `model` / `trace_id`（上下文依赖生效），且顶层 `trace_id` 与上下文一致
- `ruff check app`：All checks passed

---

## 本次验收清单

- [ ] `app/dependencies/` 下按职责拆分，无依赖函数写在 Router 里
- [ ] `GET /api/v1/health` 返回 `source` 字段，验证最简 `Depends`
- [ ] 不带 `x-api-key` 访问 Chat / RAG / Conversations / Agents / Demo 返回 401
- [ ] 带错误 `x-api-key` 返回 403
- [ ] `GET /api/v1/models` 普通用户 403、管理员 200
- [ ] `POST /api/v1/chat` 响应里有 `user_id`，与会话归属一致
- [ ] `POST /api/v1/demo/chat` 每次请求的 `db_session_id` 不同（每请求一个 Session）
- [ ] `GET /api/v1/conversations/c_demo/messages?page=1&page_size=1` 只返回 1 条
- [ ] `POST /api/v1/agents/run` 返回的 `trace_id` 与步骤里的 `trace_id` 一致
- [ ] `/docs` 中各接口能看到对应的 Header 参数说明
- [ ] `ruff check app` 通过

## 遗留问题（下一步处理）

- 当前用户、角色完全靠 Header 模拟，未接 JWT / Session / 用户表，生产环境必须替换
- API Key 存在 `.env`，未落库，缺少多租户、过期时间、限流、吊销能力
- `MockDBSession` 只是生命周期演示，`execute` 不真正执行 SQL；接 SQLAlchemy 时应换 `SessionLocal`
- `LLMProvider` 只有 Mock 实现，`build_provider` 只有一条分支，未接真实厂商 SDK
- 依赖异常仍由 `HTTPException` 直接返回 `{"detail": ...}`，与统一响应 `ApiResponse` 不一致，需在第 10 章用全局异常处理器统一
- 没有统一日志与 Trace ID 落盘，`trace_id` 目前只在响应里出现
- `Pagination` 未返回 `total` / `has_next`，前端无法做分页器，接数据库时补
- 第 09 章课后任务（Workspace 依赖、RAG 注入 `workspace_id`、`require_active_user`、`CostContext`）尚未实现
