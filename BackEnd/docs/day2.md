# Day 2：Chat 模型重构、会话 / 模型 / RAG 接口

本次改动整体路线：

```
ChatRequest 单条 message
↓
升级为 messages 消息列表 + MessageRole 枚举
↓
ChatResponse 补充会话、用量、引用、追踪字段
↓
ApiResponse 泛型化，新增 ErrorResponse
↓
ChatService 适配新模型，填充 mock 字段
↓
Chat 路由新增 Path + Query + Body 混合用法
↓
新增会话模块（创建会话 / 查历史）
↓
Models 接口返回结构化模型
↓
新增 RAG 查询接口雏形
↓
预留 Agent Schema
↓
新增异常演示接口 /error-demo
↓
补充 Pydantic alias 演示与 Schema 测试
```

当前目录结构（新增部分标 `+`）：

```
BackEnd/
├── app/
│   ├── main.py
│   ├── api/
│   │   └── v1/
│   │       ├── health.py            # 新增 /error-demo
│   │       ├── chat.py              # 新增会话内聊天路由
│   │       ├── conversations.py     # 重写：创建会话 / 查消息
│   │       ├── models.py            # 改为返回结构化模型
│   │       └── rag.py               # + RAG 查询路由
│   ├── core/
│   │   └── config.py
│   ├── schemas/
│   │   ├── chat.py                  # 重构：ChatMessage / TokenUsage / SourceDocument
│   │   ├── chat_alias_demo.py       # + alias 与 camelCase 演示
│   │   ├── response.py              # 泛型 ApiResponse + ErrorResponse
│   │   ├── conversation.py          # + 会话相关模型
│   │   ├── model.py                 # + 模型信息模型
│   │   ├── rag.py                   # + RAG 请求 / 响应
│   │   └── agent.py                 # + Agent 运行模型（预留）
│   └── services/
│       ├── chat_service.py          # 适配 messages 列表
│       ├── conversation_service.py  # + 会话 mock 服务
│       └── rag_service.py           # + RAG mock 服务
├── tests/
│   └── test_schema.py               # + Schema 构造测试
└── docs/
    ├── day1.md
    └── day2.md
```

---

## 1. ChatRequest 从单条消息升级为消息列表

**核心内容**：聊天请求由 `message: str` 改为 `messages: list[ChatMessage]`，支持多轮上下文。

**关键点**：
- 单条 message 无法表达 system / user / assistant 多轮对话，也无法承载工具消息
- `messages` 用 `min_length=1` 保证至少一条消息
- `model_config = ConfigDict(extra="forbid")`：多余字段直接 422，避免前端拼错字段却静默生效
- 新增 `session_id / user_id / metadata`，为会话归属和扩展信息留位

**落地**：`app/schemas/chat.py`

```python
class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    messages: list[ChatMessage] = Field(..., min_length=1, description="对话消息列表")
    model: str = Field(default="deepseek-chat", description="模型名称")
    temperature: float = Field(default=0.7, ge=0, le=2, description="模型温度")
    stream: bool = Field(default=False, description="是否流式输出")
    session_id: str | None = Field(default=None, description="会话 ID")
    user_id: str | None = Field(default=None, description="用户 ID")
    metadata: dict[str, Any] = Field(default_factory=dict, description="扩展元数据")
```

---

## 2. 用 Enum 约束消息角色

**核心内容**：`MessageRole` 继承 `str, Enum`，把角色限定为 system / user / assistant / tool。

**关键点**：
- 继承 `str` 后 `str(member)` 直接得到 `"user"`，序列化进 JSON 不会变成 `MessageRole.USER`
- 非法角色（如 `"admin"`）直接 422，不用在业务里写 if 判断
- `ChatMessage` 复用 `MessageRole`，`content` 加 `min_length=1` 防空消息

**落地**：`app/schemas/chat.py`

```python
class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ChatMessage(BaseModel):
    role: MessageRole = Field(..., description="消息角色")
    content: str = Field(..., min_length=1, description="消息内容")
```

---

## 3. ChatResponse 补充会话、用量、引用、追踪字段

**核心内容**：响应从 `answer + model` 扩展为可直接支撑前端会话、成本统计、RAG 引用与问题排查的结构。

**关键点**：
- `session_id`：前端连续追问时要回传
- `message_id`：消息级操作（点赞、点踩、重试）的锚点
- `usage: TokenUsage`：输入 / 输出 / 总 token，后续做计费和限流
- `sources: list[SourceDocument]`：RAG 命中的文档片段与分数
- `trace_id / latency_ms`：链路追踪与耗时观测
- 新增字段全部有默认值，旧调用方不会被破坏

**落地**：`app/schemas/chat.py`

```python
class TokenUsage(BaseModel):
    prompt_tokens: int = Field(default=0, ge=0, description="输入 token 数")
    completion_tokens: int = Field(default=0, ge=0, description="输出 token 数")
    total_tokens: int = Field(default=0, ge=0, description="总 token 数")


class SourceDocument(BaseModel):
    document_id: str = Field(..., description="文档 ID")
    title: str = Field(..., description="文档标题")
    content: str = Field(..., description="命中的文档片段")
    score: float = Field(default=0.0, ge=0, le=1, description="相关性分数")
    metadata: dict[str, Any] = Field(default_factory=dict, description="文档元数据")


class ChatResponse(BaseModel):
    answer: str = Field(..., description="AI 回答")
    model: str = Field(..., description="模型名称")
    session_id: str | None = Field(default=None, description="会话 ID")
    message_id: str | None = Field(default=None, description="消息 ID")
    usage: TokenUsage = Field(default_factory=TokenUsage, description="Token 用量")
    sources: list[SourceDocument] = Field(default_factory=list, description="引用来源")
    trace_id: str | None = Field(default=None, description="链路追踪 ID")
    latency_ms: int | None = Field(default=0, description="接口耗时，单位毫秒")
```

---

## 4. ApiResponse 泛型化，新增 ErrorResponse

**核心内容**：统一响应结构由 `data: Any` 改为 `data: T | None`，让 `/docs` 和编辑器都能感知真实数据类型。

**关键点**：
- `Generic[T]` + `TypeVar` 后，接口可声明 `ApiResponse[ChatResponse]`，Swagger 里 `data` 会展开成具体结构
- 路由直接返回 `ApiResponse[ChatResponse](data=result)`，不再手写 `model_dump()`
- `ErrorResponse` 定义错误响应形态，为后续全局异常处理器铺路

**落地**：`app/schemas/response.py`

```python
T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: int = Field(default=0, description="业务状态码")
    message: str = Field(default="success", description="提示信息")
    data: T | None = Field(default=None, description="响应数据")


class ErrorResponse(BaseModel):
    code: int = Field(default=500, description="错误码")
    message: str = Field(..., description="错误信息")
    detail: str | None = Field(default=None, description="错误详情")
```

---

## 5. ChatService 适配新模型并填充 mock 字段

**核心内容**：Service 从读 `request.message` 改为从 `messages` 中提取最后一条用户消息，并补齐响应的可观测字段。

**关键点**：
- `get_latest_user_message` 倒序遍历取最后一条 `USER` 消息，取不到则退化为最后一条
- 增加 `LangGraph` 分支，模拟不同问题的回答
- `count_mock_tokens_from_messages` 用字符数模拟 token，接口形态先跑通
- `build_mock_sources` 只在问题涉及 RAG / 知识库时返回引用，模拟检索命中
- `session_id / message_id / trace_id` 用 `uuid4().hex[:8]` 生成，`session_id` 优先沿用请求传入值
- 业务逻辑全在 Service，路由不感知

**落地**：`app/services/chat_service.py`

```python
async def chat_with_ai(request: ChatRequest) -> ChatResponse:
    await asyncio.sleep(0.5)

    latest_user_message = get_latest_user_message(request)
    ...
    return ChatResponse(
        answer=answer,
        model=request.model,
        session_id=request.session_id or f"s_{uuid.uuid4().hex[:8]}",
        message_id=f"m_{uuid.uuid4().hex[:8]}",
        usage=usage,
        sources=sources,
        trace_id=f"trace_{uuid.uuid4().hex[:8]}",
        latency_ms=500,
    )
```

---

## 6. Chat 路由：Path + Query + Body 混合用法

**核心内容**：新增 `POST /api/v1/conversations/{conversation_id}/chat`，同一个接口同时使用三种参数来源。

**关键点**：
- `request: ChatRequest` 自动识别为 Body
- `conversation_id: str = Path(...)` 取自 URL 段，必填
- `debug: bool = Query(default=False)` 取自 `?debug=true`，可选
- `debug=True` 时兜底补 `trace_id`，`session_id` 强制绑定路径里的会话
- 原 `/chat/simple` 字符串长度接口已删除

**落地**：`app/api/v1/chat.py`

```python
@router.post(
    "/conversations/{conversation_id}/chat", response_model=ApiResponse[ChatResponse]
)
async def chat_in_conversation(
    request: ChatRequest,
    conversation_id: str = Path(..., description="会话 ID"),
    debug: bool = Query(default=False, description="是否开启调试模式"),
) -> ApiResponse[ChatResponse]:
    result = await chat_with_ai(request)
    if debug:
        result.trace_id = result.trace_id or "debug_trace"
    result.session_id = conversation_id
    return ApiResponse[ChatResponse](data=result)
```

---

## 7. 会话模块：创建会话 / 查询历史消息

**核心内容**：会话从“直接返回写死的两条消息”升级为有请求 / 响应模型、有 Service 的完整模块。

**关键点**：
- `ConversationStatus` 枚举限定 active / archived / deleted
- `ConversationResponse` 带 `created_at / updated_at`，用 `default_factory=datetime.now` 而不是固定时间
- `ConversationMessagesResponse` 复用 `ChatMessage`，消息结构与聊天接口一致
- Service 仍为 mock，但先定 Schema → 再写 Service → 接口跑通 → 最后换数据库
- 路径统一为 `/conversations`、`/conversations/{id}/messages`

**落地**：`app/schemas/conversation.py`、`app/services/conversation_service.py`、`app/api/v1/conversations.py`

```python
@router.post("/conversations", response_model=ApiResponse[ConversationResponse])
async def create_new_conversation(
    request: ConversationCreateRequest,
) -> ApiResponse[ConversationResponse]:
    result = await create_conversation(request)
    return ApiResponse[ConversationResponse](data=result)


@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=ApiResponse[ConversationMessagesResponse],
)
async def get_messages(
    conversation_id: str = Path(..., description="会话 ID"),
) -> ApiResponse[ConversationMessagesResponse]:
    result = await get_conversation_messages(conversation_id)
    return ApiResponse[ConversationMessagesResponse](data=result)
```

---

## 8. Models 接口返回结构化模型

**核心内容**：`GET /api/v1/models` 由返回字符串列表改为返回带厂商、流式能力的结构化列表。

**关键点**：
- 前端可以直接按 `provider` 分组、按 `support_stream` 决定是否走 SSE
- 用 `ModelListResponse` 包一层，后续加分页、默认模型、计费单价都不用改结构
- 返回类型注解让 `/docs` 自动展示字段说明

**落地**：`app/schemas/model.py`、`app/api/v1/models.py`

```python
class ModelInfo(BaseModel):
    name: str = Field(..., description="模型名称")
    provider: str = Field(..., description="模型厂商")
    support_stream: bool = Field(default=True, description="是否支持流式输出")


class ModelListResponse(BaseModel):
    models: list[ModelInfo] = Field(default_factory=list, description="模型列表")
```

---

## 9. RAG 查询接口雏形

**核心内容**：新增 `POST /api/v1/rag/query`，打通“请求模型 → Service → 响应模型 → 统一响应”的完整链路。

**关键点**：
- 请求包含 `question / knowledge_base_id / top_k / rerank / metadata_filter`，覆盖真实 RAG 的主要入参
- 复用了聊天模块的 `SourceDocument`、`TokenUsage`，引用结构全局一致
- `top_k` 用 `ge=1, le=20` 限制，防止一次召回过多
- Service 返回 mock 命中结果；后续替换成向量库 + Embedding + Rerank 时只改这个函数

**落地**：`app/schemas/rag.py`、`app/services/rag_service.py`、`app/api/v1/rag.py`

```python
@router.post("/rag/query", response_model=ApiResponse[RAGQueryResponse])
async def rag_query(
    request: RAGQueryRequest,
) -> ApiResponse[RAGQueryResponse]:
    result = await query_rag(request)
    return ApiResponse[RAGQueryResponse](data=result)
```

---

## 10. 预留 Agent Schema

**核心内容**：`app/schemas/agent.py` 定义了 Agent 运行的请求、步骤与响应模型，路由尚未注册。

**关键点**：
- `AgentStepType` 用枚举表达 think / tool_call / tool_result / final，前端可据此渲染执行过程
- `AgentStep` 带 `metadata`，工具名、入参、耗时都塞进去，不用频繁改模型
- `AgentRunResponse` 返回 `answer + steps + trace_id`，与 Chat 的追踪字段保持一致
- 当前只建了模型，下一步才是路由与 Service

**落地**：`app/schemas/agent.py`

```python
class AgentStepType(str, Enum):
    THINK = "think"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    FINAL = "final"


class AgentRunResponse(BaseModel):
    answer: str = Field(..., description="最终回答")
    steps: list[AgentStep] = Field(default_factory=list, description="执行步骤")
    trace_id: str | None = Field(default=None, description="链路追踪 ID")
```

---

## 11. 异常演示接口 /error-demo

**核心内容**：在健康检查路由中新增一个主动抛错的接口，用于验证 HTTPException 的响应形态。

**关键点**：
- 抛 `HTTPException(status_code=400, detail=...)`，由 FastAPI 自动转成 `{"detail": "..."}`
- 注意这与统一响应结构 `{code, message, data}` 不一致，属于待统一处理的点
- 正式项目里业务错误应走自定义异常 + 全局 handler

**落地**：`app/api/v1/health.py`

```python
@router.get("/error-demo")
async def error_demo():
    raise HTTPException(status_code=400, detail="这是一个错误示例")
```

---

## 12. Pydantic alias 与 camelCase 兼容

**核心内容**：`chat_alias_demo.py` 演示前后端命名风格不一致时怎么用 alias 对齐。

**关键点**：
- `Field(alias="sessionId")`：前端传 camelCase，Python 里仍用 `request.session_id`
- `ConfigDict(populate_by_name=True)`：camelCase 和 snake_case 都能传，迁移期不打断调用方
- `model_dump(by_alias=True)`：响应重新序列化成 camelCase
- 该文件在模块加载时直接执行并打印，属于演示脚本，不能作为正式模块导入

**落地**：`app/schemas/chat_alias_demo.py`

```python
class ChatAliasRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    session_id: str | None = Field(default=None, alias="sessionId")
    user_id: str | None = Field(default=None, alias="userId")
    message: str
```

---

## 13. main.py 装配调整

**核心内容**：注册 RAG 路由，并按 ruff 规则统一了格式与空行。

**关键点**：
- 新增 `app.include_router(rag_router, prefix="/api/v1", tags=["RAG"])`
- `app = FastAPI(...)` 改为多行参数，便于后续追加配置
- `root()`、`/search` 等返回值改成 ruff 风格的紧凑写法
- 旧的 `/chat_1` 演示路由已注释

**最终路由清单**（应用级）：

- `GET /`：服务自描述
- `GET /health`：应用级健康检查
- `GET /getuser/{user_id}`：Path 参数演示
- `GET /search`：Query 参数演示
- `POST /chat`：旧版 Body 演示接口

（`/api/v1` 下）：

- `GET /health`：健康检查
- `GET /error-demo`：异常演示
- `POST /chat`：聊天
- `POST /conversations/{conversation_id}/chat`：会话内聊天
- `POST /conversations`：创建会话
- `GET /conversations/{conversation_id}/messages`：查询历史消息
- `GET /models`：模型列表
- `POST /rag/query`：RAG 查询

---

## 14. 补充 Schema 测试

**核心内容**：新增 `tests/test_schema.py`，用构造 + 打印的方式验证 `ChatRequest` 的模型行为。

**关键点**：
- 直接实例化 `ChatMessage` 与 `ChatRequest`，比发 HTTP 请求更快定位模型问题
- `model_dump()` 输出可直接对照字段
- 目前是脚本式验证，不是 pytest 用例，后续应改为断言断言式测试

**落地**：`tests/test_schema.py`

```python
request = ChatRequest(
    messages=[
        ChatMessage(role=MessageRole.SYSTEM, content="你是一个专业 AI 助手"),
        ChatMessage(role=MessageRole.USER, content="什么是 AI Agent？"),
    ],
    model="deepseek-chat",
)
print(request.model_dump())
```

---

## 本次验收清单

- [ ] `/docs` 中 Chat / Conversations / Models / RAG 四组接口齐全
- [ ] `ChatRequest` 传多余字段返回 422（`extra="forbid"` 生效）
- [ ] `messages` 中非法 `role` 返回 422
- [ ] `POST /api/v1/chat` 返回的 `data` 在 Swagger 中展开为 `ChatResponse` 结构
- [ ] `POST /api/v1/conversations/{id}/chat?debug=true` 的 `session_id` 等于路径参数
- [ ] 问 RAG 相关问题时 `data.sources` 非空
- [ ] `GET /api/v1/models` 返回带 `provider` / `support_stream` 的对象列表
- [ ] `POST /api/v1/rag/query` 返回统一响应结构
- [ ] `GET /api/v1/error-demo` 返回 400

## 遗留问题（下一步处理）

- `app/main.py` 中 `conversations_router` 注册两次（第 20、22 行），`health_router` 也注册两次（第 18、40 行），需去重
- `app/main.py` 的应用级 `POST /chat` 仍读取 `request.message`，但 `ChatRequest` 已改为 `messages`，该接口会 500，需删除或改写
- `tests/test_chat_api.py` 仍发送旧字段 `message`，现在会 422，需同步新结构
- `tests/` 下仍是打印脚本，未接入 pytest 断言
- 全局异常处理器与自定义业务异常未落地，`/error-demo` 的返回结构与 `ApiResponse` 不一致
- `app/schemas/chat_alias_demo.py` 在模块导入时执行打印，不应被正式代码导入
- `Agent` 只有 Schema，没有路由与 Service
- RAG / 会话 Service 仍是假数据，未接向量库与数据库
- `BackEnd/config.py` 硬编码了真实 API Key 且已被 Git 跟踪，应改为读环境变量并轮换密钥
