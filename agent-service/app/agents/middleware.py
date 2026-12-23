from langchain.agents.middleware import AgentMiddleware, ToolCallRequest
from langchain_core.messages import AIMessage, AnyMessage, RemoveMessage, ToolMessage
from langgraph.graph.message import REMOVE_ALL_MESSAGES

from app.core.logging import get_logger

logger = get_logger(__name__)


def repair_dangling_tool_calls(
    messages: list[AnyMessage],
) -> tuple[list[AnyMessage], bool]:
    """为没有对应 ToolMessage 的 tool_calls 补齐错误响应，修复消息序列不匹配导致的 400。"""
    # 1.建立 tool_call_id 到已有 ToolMessage 的映射
    tool_messages_by_id = {
        message.tool_call_id: message
        for message in messages
        if isinstance(message, ToolMessage)
    }
    tool_call_ids = {
        tool_call["id"]
        for message in messages
        if isinstance(message, AIMessage)
        for tool_call in message.tool_calls
        if tool_call.get("id")
    }

    repaired: list[AnyMessage] = []
    for message in messages:
        # 2.属于某个 tool_calls 的 ToolMessage 会统一放到对应 AIMessage 之后
        if isinstance(message, ToolMessage) and message.tool_call_id in tool_call_ids:
            continue

        repaired.append(message)

        # 3.紧跟在 AIMessage 后补齐每个 tool_call 的 ToolMessage，缺失的用错误消息占位
        if isinstance(message, AIMessage) and message.tool_calls:
            for tool_call in message.tool_calls:
                tool_call_id = tool_call.get("id")
                if not tool_call_id:
                    continue
                tool_name = tool_call.get("name", "unknown")
                tool_message = tool_messages_by_id.get(tool_call_id)
                if tool_message is None:
                    tool_message = ToolMessage(
                        content=(
                            f"工具 {tool_name} 调用未返回结果（会话曾被中断），"
                            "请如实告知用户或重新调用该工具。"
                        ),
                        tool_call_id=tool_call_id,
                        name=tool_name,
                        status="error",
                    )
                    logger.warning(
                        "补齐缺失的 ToolMessage",
                        tool_name=tool_name,
                        tool_call_id=tool_call_id,
                    )
                repaired.append(tool_message)

    changed = len(repaired) != len(messages) or any(
        new is not old for new, old in zip(repaired, messages)
    )
    return repaired, changed


class DanglingToolCallMiddleware(AgentMiddleware):
    """调用模型前修复历史消息中未闭合的 tool_calls，兼容已被旧状态污染的会话。"""

    def before_model(self, state, runtime):
        messages = state.get("messages", [])
        repaired, changed = repair_dangling_tool_calls(messages)
        if not changed:
            return None
        # 用全量替换写回修复后的消息序列
        return {"messages": [RemoveMessage(id=REMOVE_ALL_MESSAGES), *repaired]}


def handle_tool_error(exc: Exception, request: ToolCallRequest) -> str:
    """把工具执行异常转换为错误 ToolMessage，避免图执行中断、状态里遗留悬空 tool_calls。"""
    tool_name = request.tool_call["name"]
    logger.exception(
        "工具执行失败",
        tool_name=tool_name,
        error_type=type(exc).__name__,
        error=str(exc),
    )
    return (
        f"工具 {tool_name} 执行失败（{type(exc).__name__}）。"
        "请如实告知用户暂时无法获取该信息，不要编造结果。"
    )
