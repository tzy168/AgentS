"""
第 09 章｜10 / 26｜当前用户与管理员权限依赖

【知识点：子依赖 Sub-dependency】
get_current_user 自己又依赖 verify_api_key：

    async def get_current_user(_: str = Depends(verify_api_key)) -> CurrentUser

这叫子依赖。FastAPI 会先执行 verify_api_key，成功后才执行 get_current_user，
形成一条依赖链：verify_api_key -> get_current_user -> 接口。

【知识点：Depends 缓存】
同一个请求里，如果多个依赖（包括 Router 级依赖）都用到 verify_api_key，
FastAPI 默认只执行一次并复用结果（use_cache=True）。
所以 Router 级校验 + 接口里的子依赖不会重复校验。
"""

from fastapi import Depends, Header, HTTPException, status

from app.dependencies.api_key import verify_api_key
from app.schemas.user import CurrentUser, UserRole


async def get_current_user(
    x_user_id: str | None = Header(default=None, description="用户 ID（模拟登录态）"),
    x_user_name: str | None = Header(default=None, description="用户名"),
    x_user_role: UserRole = Header(
        default=UserRole.USER, description="用户角色：user / admin"
    ),
    _api_key: str = Depends(verify_api_key),
) -> CurrentUser:
    """
    从请求头解析当前用户。

    【知识点】真实项目里这里会换成：
    - 解析 JWT，取 sub / role
    - 查数据库确认用户是否有效
    - 写入 request.state 供日志使用
    但接口层的写法完全不用变，这就是 Depends 的价值。
    """
    if not x_user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="未认证：缺少 x-user-id 请求头",
        )

    return CurrentUser(
        user_id=x_user_id,
        username=x_user_name or x_user_id,
        role=x_user_role,
    )


async def require_admin(
    current_user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    """
    管理员权限依赖。它不是"只校验"型依赖，而是要把用户返回给接口使用。

    【知识点：依赖组合】
    权限判断本身又依赖 get_current_user，所以一条链变成：
    verify_api_key -> get_current_user -> require_admin -> 接口

    权限规则集中在依赖里，接口只声明"我需要管理员"，不写判断逻辑。
    """
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限：该接口仅管理员可访问",
        )

    return current_user
