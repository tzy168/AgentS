"""
第 09 章｜20 / 22｜数据库 Session 依赖（资源型依赖）

【知识点：为什么数据库依赖要用 yield 而不是 return】
用 return 的写法：

    async def get_db():
        return create_session()

只创建不关闭，连接会一直被占用，最后连接池耗尽。
（等 GC 回收太晚了，而且异常时也不可控。）

用 yield 的写法：

    async def get_db():
        db = create_session()
        try:
            yield db          # 请求处理期间使用
        finally:
            db.close()        # 请求结束（含异常）一定关闭

FastAPI 会在接口执行完后回到 yield 后面继续执行 finally，
这就是"资源清理"的标准姿势。Redis、HTTP Client、MCP Client 同理。

【知识点：为什么本章用 MockDBSession】
还没接 PostgreSQL，先用一个假 Session：
- 有 session_id，方便观察"每个请求一个连接"
- 有 execute()，记录执行过哪些 SQL，方便演示
- 有 close()，用来验证 finally 真的执行了

真实项目里换成 SQLAlchemy 的 SessionLocal，依赖签名不用改。
"""

import uuid
from collections.abc import AsyncIterator


class MockDBSession:
    """模拟数据库会话。只用于演示依赖生命周期，不要当真实存储。"""

    def __init__(self) -> None:
        self.session_id = f"db_{uuid.uuid4().hex[:8]}"
        # 记录本请求执行过的 SQL，方便观察
        self.queries: list[str] = []
        self.closed = False

    def execute(self, sql: str) -> None:
        """模拟执行 SQL。真实项目里是 session.execute(text(sql))。"""
        if self.closed:
            raise RuntimeError("Session 已关闭，不能再执行 SQL")
        self.queries.append(sql)

    def close(self) -> None:
        self.closed = True


async def get_db() -> AsyncIterator[MockDBSession]:
    """
    数据库会话依赖。

    【知识点】yield 之前的代码在"请求开始前"执行，
    yield 之后 finally 里的代码在"响应返回后"执行。
    """
    db = MockDBSession()
    try:
        yield db
    finally:
        db.close()
