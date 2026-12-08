"""
第 09 章｜13｜API Key 校验依赖

【知识点：Header 参数的下划线转换】
FastAPI 的 Header 默认 convert_underscores=True，
参数写成 x_api_key，实际读取的请求头是 x-api-key。
如果想读带下划线的头，需要显式 convert_underscores=False。

【知识点：401 和 403 的区别】
- 401 Unauthorized：没提供服务凭证（没传 key），"你是谁我不知道"
- 403 Forbidden：凭证无效或被拒绝（key 错了 / 没权限），"我知道你是谁，但不让你进"
"""

from fastapi import Header, HTTPException, status

from app.core.config import settings


async def verify_api_key(
    x_api_key: str | None = Header(default=None, description="调用方 API Key"),
) -> str:
    """
    校验 API Key，成功返回 key 本身（一般不需要用返回值）。

    【知识点】这个依赖通常写在 Router 级别：
        api_router.include_router(chat.router, dependencies=[Depends(verify_api_key)])
    这样该 Router 下所有接口都会先校验，而不用每个接口写一遍。
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未认证：缺少 x-api-key 请求头",
        )

    if x_api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="API Key 无效",
        )

    return x_api_key
