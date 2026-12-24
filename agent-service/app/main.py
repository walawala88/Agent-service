from contextlib import asynccontextmanager
from app.modules.chat.router import router as chat_router
import uvicorn
from fastapi import FastAPI, Request
from starlette.responses import JSONResponse

from app.core.logging import configure_logging, get_logger
from app.core.config import settings
from app.modules.chat_thread.exceptions import ChatThreadNotFoundError
import sys
from app.infra.checkpointer import (
    close_checkpointer,
    init_checkpointer,
)
from app.agents.orchestrator import init_insurance_orchestrator
#日志配置
configure_logging(settings.logging.level)
#获取日志记录
logger = get_logger(__name__)

#初始化生命周期钩子
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("项目启动中，正在初始化...")
    from app.infra.database import check_database,close_database
    from app.rag import close_rag  # 导入模块就会初始化
    try:
        # 1.检查业务数据库连接
        await check_database()
        # 2.初始化Checkpointer
        checkpointer = await init_checkpointer()
        # 3.初始化保险顾问Agent
        app.state.agent = init_insurance_orchestrator(checkpointer)
        yield
    finally:
        # 4.关闭RAG资源
        close_rag()
        # 3.关闭Checkpointer连接池
        await close_checkpointer()
        # 4.关闭SQLAlchemy连接池
        await close_database()


#初始化FastAPI
app = FastAPI(
    title=settings.app.name ,
    debug=settings.app.debug ,
    lifespan=lifespan
)

#注册路由
from app.modules.product.router import router as product_router
from app.modules.chat_thread.router import router as chat_thread_router

app.include_router(product_router)
app.include_router(chat_thread_router)

app.include_router(chat_router)

@app.get("/health",summary="健康监测接口")
async def health_check() ->dict[str,str]:
    logger.info(f"health check")
    return {"status": "ok"}


# 统一处理异常信息，发现是ChatThreadNotFoundError，返回对应的错误状态码和错误信息
@app.exception_handler(ChatThreadNotFoundError)
def handle_exception(request: Request, exc: Exception):
    logger.error(f"处理异常, 请求路径: {request.url}, 异常信息: {exc}")
    return JSONResponse(
        status_code=400,
        content={
            "code": "CHAT_THREAD_NOT_FOUND",
            "message": "会话不存在或者不属于当前用户"
        }
    )

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
        loop= "asyncio:SelectorEventLoop" if sys.platform == "win32" else "auto",
    )