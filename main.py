from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from contextlib import asynccontextmanager

from app.apis.rest_routes import router as rest_router
from app.apis.ws_routes import router as ws_router
from app.crud.database import Database
from app.utils.network_checker import network_check
from app.core.logger import logger
from app.utils.vector_store import VectorStore
from app.utils.embedder import TextEmbedder
from app.llm.ollama_client import OllamaClient
from app.services.sync_service import IncrementalSyncService
from app.utils.auto_sync_worker import AutoSyncWorker
from app.llm.cloud_client import CloudClientGRPC
from app.services.rag_service import RAGPipeline

@asynccontextmanager
async def lifespan(app: FastAPI):

    db = Database()
    db.init_db()
    logger.info("[Startup] 数据库 初始化成功.")

    vector_store = VectorStore()
    try:
        vector_store.load()
        logger.info("[Startup] Faiss 索引加载成功.")
    except Exception as e:
        logger.info(f"[Startup] Faiss 索引未找到，将创建新索引.")

    embedder = TextEmbedder()
    logger.info("[Startup] Embedder 加载成功.")

    cloud_client = CloudClientGRPC()
    logger.info("[Startup] 云端客户端 初始化成功.")

    sync_service = IncrementalSyncService(db=db, cloud_client=cloud_client)
    sync_worker = AutoSyncWorker(sync_service)
    logger.info("[Start] 自动同步器 && 端云同步服务 初始化成功.")

    ollama_client = OllamaClient()
    if(ollama_client.check_ollama_available()):
        logger.info("[Startup] Ollama 可用.")
    else:
        logger.warning("[Startup] Ollama 不可用，请检查服务状态.")

    rag_pipeline = RAGPipeline(embedder=embedder, vector_store=vector_store, ollama_client=ollama_client)
    logger.info("[Startup] RAG 管道 初始化成功.")

    if (network_check()):
        logger.info("[Startup] 网络检查通过，将使用联网模式.")
    else:
        logger.warning("[Startup] 网络检查失败，仅使用本地服务.")

    app.state.db = db
    app.state.vector_store = vector_store
    app.state.embedder = embedder
    app.state.cc = cloud_client
    app.state.sync_service = sync_service
    app.state.sync_worker = sync_worker
    app.state.ollama_client = ollama_client
    app.state.rag_pipeline = rag_pipeline

    yield
    

app = FastAPI(lifespan=lifespan)
app.include_router(rest_router)
app.include_router(ws_router)

@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    logger.warning(f"[HTTPException] {request.url} -> {exc.status_code} {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"status": "error", "detail": exc.detail}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"[ValidationError] {request.url} -> {exc.errors()}")
    return JSONResponse(
        status_code=400,
        content={"status": "error", "detail": str(exc)}
    )

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception(f"[Unhandled Exception] {request.url} -> {exc}")
    return JSONResponse(
        status_code=500,
        content={"status": "error", "detail": "Internal Server Error"}
    )
