"""
第 09 章｜06｜最简依赖示例

【知识点：Depends 的本质不是魔法】
FastAPI 只是帮你做了三件事：
1. 在调用接口函数前，先调用依赖函数
2. 把依赖函数的返回值塞进对应的接口参数
3. 依赖抛出 HTTPException 时，直接中断请求并返回错误

所以"公共逻辑"都可以抽成依赖函数。
"""


async def get_request_source() -> str:
    """返回请求来源标记。真实项目里这里可能是 Trace ID、客户端版本等。"""
    return "fastapi-depends"
