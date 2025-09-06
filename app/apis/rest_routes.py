# from fastapi import APIRouter, status, Depends, Request, Body
# from app.services.chunks_service import ChunkService
# from app.crud.database import Database
# from app.services.sync_service import  IncrementalSyncService
# from app.models.request_model import Chunk, AutoSyncRequest
# from app.models.response_model import UploadResponse, StandardResponse
# from app.utils.auto_sync_worker import AutoSyncWorker
# from app.utils.network_checker import network_check
#
# router = APIRouter(tags=["RAG-INTERFACES"])
#
# def get_db(request: Request):
#     return request.app.state.db
#
# def get_cc(request: Request):
#     return request.app.state.cc
#
# def get_vector_store(request: Request):
#     return request.app.state.vector_store
#
# def get_embedder(request: Request):
#     return request.app.state.embedder
#
# def get_Chunk_service(
#         db: Database = Depends(get_db),
#         vector_store = Depends(get_vector_store),
#         embedder = Depends(get_embedder)
#     ):
#     return ChunkService(db, vector_store, embedder)
#
# def get_incremental_sync_service(request: Request):
#     return request.app.state.sync_service
#
# def get_auto_sync_worker(request: Request):
#     return request.app.state.sync_worker
#
# # 上传chunk
# @router.post("/api/chunk", status_code=status.HTTP_201_CREATED)
# def upload_chunk(chunk: Chunk, service: ChunkService = Depends(get_Chunk_service)):
#     local_chunk_id = service.upload_chunk(chunk)
#     return UploadResponse(status="success", uploaded_vector_id=local_chunk_id)
#
# # 获取所有chunk
# @router.get("/api/chunks", response_model=list[Chunk])
# def retrieve_all_chunks(service: ChunkService = Depends(get_Chunk_service)):
#     chunks = service.get_all_chunks()
#     return chunks
#
# # 获取doc下所有chunk
# @router.get("/api/docs/{doc_id}/chunks", response_model=list[Chunk])
# def retrieve_chunks_by_doc_id(doc_id: str, service: ChunkService = Depends(get_Chunk_service)):
#     chunks = service.get_chunks_by_doc_id(doc_id)
#     return chunks
#
# # 获取单个chunk
# @router.get("/api/chunks/{local_chunk_id}", response_model=Chunk)
# def retrieve_chunk(local_chunk_id: int, service: ChunkService = Depends(get_Chunk_service)):
#     chunk = service.get_chunk(local_chunk_id)
#     if not chunk:
#         return StandardResponse(status="error", detail="Chunk 未找到")
#     return chunk
#
# # 更新chunk
# @router.put("/api/chunks/{local_chunk_id}", status_code=status.HTTP_200_OK)
# def update_chunk(local_chunk_id: int, new_text: str =  Body(...), service: ChunkService = Depends(get_Chunk_service)):
#     local_chunk_id = service.update_chunk(local_chunk_id, new_text)
#     return UploadResponse(status="success", uploaded_faiss_id=local_chunk_id)
#
# # 删除chunk
# @router.delete("/api/chunks/{local_chunk_id}", status_code=status.HTTP_204_NO_CONTENT)
# def delete_chunk(local_chunk_id: int, service: ChunkService = Depends(get_Chunk_service)):
#     service.delete_chunk(local_chunk_id)
#     return StandardResponse(status="success", detail="删除 Chunk 成功")
#
# # 同步端云资源
# @router.post("/api/sync", status_code=status.HTTP_202_ACCEPTED)
# async def push_changes_to_cloud(service: IncrementalSyncService = Depends(get_incremental_sync_service)):
#     try:
#         await service.push_changes_to_cloud()
#         return StandardResponse(status="success", detail="端云同步成功")
#     except Exception as e:
#         return StandardResponse(status="error", detail=str(e))
#
# # 启动自动同步后台任务
# @router.post("/api/auto-sync", status_code=status.HTTP_202_ACCEPTED)
# async def set_auto_sync_worker(req: AutoSyncRequest, service: AutoSyncWorker = Depends(get_auto_sync_worker)):
#     if not network_check():
#         return StandardResponse(status="error", detail="网络不可用，无法启动自动同步任务")
#     try:
#         if req.action == "start":
#             await service.start()
#             return StandardResponse(status="success", detail="自动同步任务已启动")
#         elif req.action == "stop":
#             await service.stop()
#             return StandardResponse(status="success", detail="自动同步任务已停止")
#         else:
#             return StandardResponse(status="error", detail="无效的操作类型")
#     except Exception as e:
#         return StandardResponse(status="error", detail=str(e))
#
# @router.get("/api/health")
# def health_check():
#     return StandardResponse(status="success", detail="Service is healthy")
#
# app/apis/rest_routes.py
from fastapi import APIRouter, status, Depends, Request, Body, Query
from app.services.chunks_service import ChunkService
from app.crud.database import Database
from app.services.sync_service import IncrementalSyncService
from app.models.request_model import Chunk, AutoSyncRequest
from app.models.response_model import UploadResponse, StandardResponse, RAGResponse
from app.utils.auto_sync_worker import AutoSyncWorker
from app.utils.network_checker import network_check

# RAG 相关导入
from app.services.rag_service import RAGPipeline
from app.utils.embedder import TextEmbedder
from app.utils.vector_store import YourVectorStore  # 替换为你的 vector_store 类
from app.llm.ollama_client import OllamaClient

import asyncio

router = APIRouter(tags=["RAG-INTERFACES"])

# -------------------------
# 依赖注入
# -------------------------
def get_db(request: Request):
    return request.app.state.db

def get_cc(request: Request):
    return request.app.state.cc

def get_vector_store(request: Request):
    return request.app.state.vector_store

def get_embedder(request: Request):
    return request.app.state.embedder

def get_Chunk_service(
        db: Database = Depends(get_db),
        vector_store = Depends(get_vector_store),
        embedder = Depends(get_embedder)
    ):
    return ChunkService(db, vector_store, embedder)

def get_incremental_sync_service(request: Request):
    return request.app.state.sync_service

def get_auto_sync_worker(request: Request):
    return request.app.state.sync_worker

# -------------------------
# Chunk 管理接口
# -------------------------
@router.post("/api/chunk", status_code=status.HTTP_201_CREATED)
def upload_chunk(chunk: Chunk, service: ChunkService = Depends(get_Chunk_service)):
    local_chunk_id = service.upload_chunk(chunk)
    return UploadResponse(status="success", uploaded_vector_id=local_chunk_id)

@router.get("/api/chunks", response_model=list[Chunk])
def retrieve_all_chunks(service: ChunkService = Depends(get_Chunk_service)):
    chunks = service.get_all_chunks()
    return chunks

@router.get("/api/docs/{doc_id}/chunks", response_model=list[Chunk])
def retrieve_chunks_by_doc_id(doc_id: str, service: ChunkService = Depends(get_Chunk_service)):
    chunks = service.get_chunks_by_doc_id(doc_id)
    return chunks

@router.get("/api/chunks/{local_chunk_id}", response_model=Chunk)
def retrieve_chunk(local_chunk_id: int, service: ChunkService = Depends(get_Chunk_service)):
    chunk = service.get_chunk(local_chunk_id)
    if not chunk:
        return StandardResponse(status="error", detail="Chunk 未找到")
    return chunk

@router.put("/api/chunks/{local_chunk_id}", status_code=status.HTTP_200_OK)
def update_chunk(local_chunk_id: int, new_text: str = Body(...), service: ChunkService = Depends(get_Chunk_service)):
    local_chunk_id = service.update_chunk(local_chunk_id, new_text)
    return UploadResponse(status="success", uploaded_vector_id=local_chunk_id)

@router.delete("/api/chunks/{local_chunk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chunk(local_chunk_id: int, service: ChunkService = Depends(get_Chunk_service)):
    service.delete_chunk(local_chunk_id)
    return StandardResponse(status="success", detail="删除 Chunk 成功")

# -------------------------
# 端云同步接口
# -------------------------
@router.post("/api/sync", status_code=status.HTTP_202_ACCEPTED)
async def push_changes_to_cloud(service: IncrementalSyncService = Depends(get_incremental_sync_service)):
    try:
        await service.push_changes_to_cloud()
        return StandardResponse(status="success", detail="端云同步成功")
    except Exception as e:
        return StandardResponse(status="error", detail=str(e))

@router.post("/api/auto-sync", status_code=status.HTTP_202_ACCEPTED)
async def set_auto_sync_worker(req: AutoSyncRequest, service: AutoSyncWorker = Depends(get_auto_sync_worker)):
    if not network_check():
        return StandardResponse(status="error", detail="网络不可用，无法启动自动同步任务")
    try:
        if req.action == "start":
            await service.start()
            return StandardResponse(status="success", detail="自动同步任务已启动")
        elif req.action == "stop":
            await service.stop()
            return StandardResponse(status="success", detail="自动同步任务已停止")
        else:
            return StandardResponse(status="error", detail="无效的操作类型")
    except Exception as e:
        return StandardResponse(status="error", detail=str(e))

# -------------------------
# 健康检查
# -------------------------
@router.get("/api/health")
def health_check():
    return StandardResponse(status="success", detail="Service is healthy")

# -------------------------
# 新增 RAG 查询接口
# -------------------------
# 初始化 RAGPipeline
embedder = TextEmbedder()
vector_store = YourVectorStore()  # 替换为你实际的向量库类
ollama_client = OllamaClient()
rag_pipeline = RAGPipeline(embedder, vector_store, ollama_client)

@router.post("/api/query", response_model=list[RAGResponse])
async def query_rag(
    question: str = Query(..., description="用户提问"),
    top_k: int = Query(5, description="检索文档数量"),
    db: str = Query("knowledge_base", description="指定知识库")
):
    """
    RAG 查询接口
    返回列表，包含质量检测和模型答案
    """
    results = []
    try:
        async for chunk in rag_pipeline.stream_answer(question, db=db):
            results.append(chunk)
    except Exception as e:
        results.append({"type": "error", "content": str(e)})
    return results