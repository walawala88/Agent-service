from dataclasses import dataclass
from typing import Annotated, Any, Literal

from langgraph.graph import MessagesState
from pydantic import BaseModel, Field

# 附加信息类型：如条款引用、候选产品等，随AI消息一起返回给前端
AdditionalInfo = dict[str, Any]


def merge_additional_info(
    left: dict[str, AdditionalInfo] | None,
    right: dict[str, AdditionalInfo] | None,
) -> dict[str, AdditionalInfo]:
    """合并附加信息字典，按 message_id 累积存储"""
    return {**(left or {}), **(right or {})}

@dataclass
class InsuranceAgentContext:
    """保险顾问Agent运行时上下文，调用Agent时通过context传入"""

    user_id: int
    """当前登录用户ID，用于保存推荐方案等需要归属用户的操作"""

    thread_id: str | None = None
    """当前会话ID，与LangGraph checkpointer的thread_id一致"""

# 路由意图常量
Intent = Literal[
    "chitchat",
    "recommendation_plan",
    "claim",
    "human_handoff",
    "fallback",
]


class RouteResult(BaseModel):
    """意图识别结果"""

    intent: Intent = Field(description="本轮消息应该进入的工作流")
    reason: str = Field(description="判断该意图的理由")


class InsuranceAgentState(MessagesState):
    """保险顾问主Graph状态"""

    previous_workflow: Intent
    active_workflow: Intent
    additional_info: Annotated[dict[str, AdditionalInfo], merge_additional_info]