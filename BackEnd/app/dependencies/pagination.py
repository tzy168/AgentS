"""
第 09 章｜30｜依赖类：Class as Dependency

【知识点：依赖不一定是函数】
只要是 callable 就能当依赖，类也可以。
FastAPI 会调用类的构造函数，把 Query 参数解析后作为构造参数，
返回的实例就是注入进接口的对象。

好处：分页这种"一组参数"封装成类，所有列表接口都能复用，
不用每个接口都写一遍 page / page_size 和它们的校验规则。
"""

from typing import Any

from fastapi import Query


class Pagination:
    """
    分页依赖。

    接口里这样用：

        pagination: Pagination = Depends()

    FastAPI 会自动从 Query 里读取 ?page=1&page_size=10。
    """

    def __init__(
        self,
        page: int = Query(default=1, ge=1, description="页码，从 1 开始"),
        page_size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    ) -> None:
        self.page = page
        self.page_size = page_size

    @property
    def offset(self) -> int:
        """偏移量 = (页码 - 1) * 每页数量，对应 SQL 的 OFFSET。"""
        return (self.page - 1) * self.page_size

    def apply(self, items: list[Any]) -> list[Any]:
        """对内存列表做分页切片。真实项目里由 SQL 的 LIMIT / OFFSET 完成。"""
        return items[self.offset : self.offset + self.page_size]
