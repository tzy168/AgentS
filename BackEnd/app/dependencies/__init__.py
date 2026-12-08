"""
第 09 章｜dependencies 包 —— FastAPI 依赖注入

【知识点：依赖（Dependency）是什么】
依赖就是一个"能被 FastAPI 自动调用、并把返回值交给接口参数"的 callable。
在接口参数里写：

    current_user: CurrentUser = Depends(get_current_user)

FastAPI 在执行接口前会先执行 get_current_user，把结果赋给 current_user。

【知识点：为什么依赖要单独放一个目录】
如果依赖函数散落在各个 Router 文件里：
- 公共逻辑（鉴权、DB、Provider）会被复制很多份
- Router 越来越臃肿，看不出业务重点
- 想统一改鉴权规则时，要改十几个文件

按职责拆开以后：
- api_key.py    API Key 校验
- auth.py       当前用户 / 管理员权限
- database.py   数据库 Session（资源型依赖，yield）
- llm.py        LLM Provider
- pagination.py 分页参数（依赖类）
- agent.py      Agent 运行上下文（组合依赖）
- request.py    演示用的最简依赖

【知识点：依赖方向】
dependencies 可以依赖 core 和 schemas，但不要反向被 core 依赖，
也不要在依赖里 import Router，否则容易循环导入。
"""
