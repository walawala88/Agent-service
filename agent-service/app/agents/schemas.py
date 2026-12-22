from dataclasses import dataclass


@dataclass
class InsuranceAgentContext:
    """保险顾问Agent运行时上下文，调用Agent时通过context传入"""

    user_id: int
    """当前登录用户ID，用于保存推荐方案等需要归属用户的操作"""

    thread_id: str | None = None
    """当前会话ID，与LangGraph checkpointer的thread_id一致"""
