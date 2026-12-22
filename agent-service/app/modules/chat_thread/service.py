import json
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from .repository import ChatThreadRepository
from .models import ChatThread
from uuid import UUID
from app.modules.chat_thread.exceptions import ChatThreadNotFoundError
from langgraph.graph.state import CompiledStateGraph

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from app.modules.chat_thread.schemas import (
    ChatHistoryResponse,
    ChatMessageResponse,
)

class ChatThreadService:

    def __init__(self, session: AsyncSession,agent: CompiledStateGraph,):
        self.session = session
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    async def add(self, user_id: int , title: str):
        # 用上下文管理，开启事务，运行完成，自动commit，出现异常，自动rollback
        async with self.session.begin():
            # 创建对象，对象 映射 到数据库 一条数据
            chat_thread = ChatThread(user_id = user_id, title = title)
            # 新增对象，就是插入一条数据
            await self.repository.add(chat_thread)

            return chat_thread

    async def list_by_user(self, user_id: int) -> list[ChatThread]:
        return await self.repository.list_by_user(user_id)


    async def rename(
        self,
        thread_id: UUID,
        user_id: int,
        title:str
    ) -> ChatThread:
        async with self.session.begin():
            # 1.根据thread_id和user_id查询，判断是否匹配
            thread = await self.repository.find_owned(thread_id, user_id)
            if thread is None:
                # 为None，说明不存在，或者不属于当前用户，抛出异常
                # raise: 就是指扔出去一个异常，代码会立刻终止，结束运行，把异常扔给调用者
                raise ChatThreadNotFoundError

            # 2.查询后直接修改字段，触发数据库更新
            thread.title = title

            # 3.刷新数据，重新从数据库中查出最新值
            await self.session.flush()
            await self.session.refresh(thread)

        return thread

    async def delete(self, thread_id: UUID, user_id: int) -> None:
        # 1.删除业务表里的会话元数据（chat_threads），退出 begin 时自动提交
        async with self.session.begin():
            thread = await self.repository.find_owned(thread_id, user_id)
            if thread is None:
                raise ChatThreadNotFoundError
            await self.repository.delete(thread)

        # 2.删除 Checkpointer 中的会话状态（checkpoints/checkpoint_blobs/checkpoint_writes）
        # checkpointer 走独立连接池，无法和上面的事务一起回滚，
        # 所以放在业务数据提交之后再删：即使这一步失败，也只会残留孤儿检查点，
        # 不会出现“会话还在但历史已被清空”的情况
        await self.agent.checkpointer.adelete_thread(str(thread_id))

    async def get_history(
            self,
            thread_id: UUID,
            user_id: int,
    ) -> ChatHistoryResponse:
        # 1.校验会话归属
        thread = await self.repository.find_owned(thread_id, user_id)
        if thread is None:
            raise ChatThreadNotFoundError

        # 2.读取Agent最新状态
        config = {"configurable": {"thread_id": str(thread_id)}}
        snapshot = await self.agent.aget_state(config)

        # 3.只保留用户消息和AI消息，并为AI消息还原本轮附加信息
        messages: list[ChatMessageResponse] = []
        # 本轮对话中工具检索到的条款来源/候选产品，格式与 SSE additional_info 一致
        clause_sources: dict[str, Any] = {}
        candidate_products: list[Any] = []
        for message in snapshot.values.get("messages", []):
            # 3.1.用户消息：开启新一轮对话，清空上一轮残留的附加信息
            if isinstance(message, HumanMessage):
                clause_sources = {}
                candidate_products = []
                if message.text:
                    messages.append(ChatMessageResponse(role="user", content=message.text))
                continue

            # 3.2.工具消息：收集条款来源和候选产品，供后续助手回答带上附加信息
            if isinstance(message, ToolMessage):
                if message.name == "query_product_clause":
                    clause_sources.update(_parse_clause_sources(message.content))
                elif message.name == "query_candidate_products":
                    candidate_products.extend(_parse_candidate_products(message.content))
                continue

            # 3.3.助手消息：附带本轮已检索到的附加信息
            if isinstance(message, AIMessage):
                if not message.text:
                    continue
                messages.append(
                    ChatMessageResponse(
                        role="assistant",
                        content=message.text,
                        additional_info=_build_additional_info(clause_sources, candidate_products),
                    )
                )
                # 最终回答（无 tool_calls）后清空，避免带入下一轮
                if not message.tool_calls:
                    clause_sources = {}
                    candidate_products = []

        return ChatHistoryResponse(
            thread_id=thread_id,
            messages=messages,
        )


def _parse_clause_sources(content: Any) -> dict[str, Any]:
    """解析 query_product_clause 返回的 JSON 条款来源。"""
    if not isinstance(content, str):
        return {}
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _parse_candidate_products(content: Any) -> list[Any]:
    """解析 query_candidate_products 返回的 JSON 候选产品列表。"""
    if not isinstance(content, str):
        return []
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _build_additional_info(
    clause_sources: dict[str, Any],
    candidate_products: list[Any],
) -> dict[str, Any] | None:
    """按前端 normalizeAdditionalInfo 可识别的格式组装附加信息。"""
    if clause_sources and candidate_products:
        return {"clause_sources": clause_sources, "candidate_products": candidate_products}
    if clause_sources:
        return dict(clause_sources)
    if candidate_products:
        return {"candidate_products": candidate_products}
    return None