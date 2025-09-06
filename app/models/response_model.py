from pydantic import BaseModel
from typing import Dict, Union, List

# ---------- 原有基础响应 ----------
class StandardResponse(BaseModel):
    status: str
    detail: str | None = None

class UploadResponse(StandardResponse):
    uploaded_vector_id: int | None = None

class SyncResponse(StandardResponse):
    uploaded_count: int | None = None

# ---------- 新增 RAG / 质量检测 ----------
class QualityResult(BaseModel):
    score: float
    enough: bool

class RAGResponse(BaseModel):
    type: str  # 'quality' 或 'answer'
    content: Union[str, QualityResult]  # 答案是字符串，质量检测是字典