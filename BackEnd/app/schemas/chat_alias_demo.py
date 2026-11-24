from pydantic import BaseModel, ConfigDict, Field


class ChatAliasRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    session_id: str | None = Field(default=None, alias="sessionId")
    user_id: str | None = Field(default=None, alias="userId")
    message: str


request1 = ChatAliasRequest(sessionId="c_10001", userId="u_10001", message="你好")

request2 = ChatAliasRequest(session_id="c_10002", user_id="u_10002", message="你好")

print(request1.model_dump())
print(request1.model_dump(by_alias=True))
print(request2.model_dump())

# 这里：
# Field(alias="sessionId")
# 表示前端可以传：
# {
#   "sessionId": "c_10001"
# }
# Python 里面仍然用：
# request.session_id

# 而：
# model_config = ConfigDict(populate_by_name=True)
# 表示：
# sessionId 可以传
# session_id 也可以传

# 最后：
# model_dump(by_alias=True)
# 可以把响应重新序列化成 camelCase。
