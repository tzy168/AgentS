from typing import Any
from pydantic import BaseModel, Field
# Field 表示字段的描述信息，以及默认值

class ApiResponse(BaseModel):
    code: int = Field(default=0, description="业务状态码")
    message: str = Field(default="success", description="提示信息")
    data: Any = Field(default=None, description="响应数据")