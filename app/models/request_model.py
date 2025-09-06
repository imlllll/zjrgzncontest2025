from pydantic import BaseModel
from typing import List

class Chunk(BaseModel):
    doc_id: int = None
    chunk_index: int = None
    text: str = None
    source: str = None
    privacy_level: str = None
    version: int = None
    last_modified: str = None
    is_latest: bool = None
    local_chunk_id: int

class SyncRequest(BaseModel):
    chunks: List[Chunk]
    request_id: str 

class AutoSyncRequest(BaseModel):
    action: str = "start" or "stop"
    