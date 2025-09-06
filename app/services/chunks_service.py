from app.utils.embedder import TextEmbedder
from app.utils.vector_store import VectorStore
from app.crud.database import Database


class ChunkService:
    def __init__(self, db: Database, vector_store: VectorStore, text_embedder: TextEmbedder):
        self.db = db
        self.vector_store = vector_store
        self.text_embedder = text_embedder

    def get_chunk(self, local_chunk_id):
        return self.db.retrieve_chunk(local_chunk_id=local_chunk_id)
    
    def get_all_chunks(self):
        """
        获取所有 chunks
        """
        return self.db.get_all_chunks()

    def upload_chunk(self, chunk):
        """
        上传单个文本块到本地向量存储和数据库
        """
        local_chunk_id = self.db.insert_chunk(
            doc_id=chunk.doc_id,
            chunk_index=chunk.chunk_index,
            text=chunk.text,
            source=chunk.source,
            privacy_level=chunk.privacy_level
        )

        vec = self.text_embedder.embed(chunk.text)
        vec = self.vector_store.normalize_vector(vec)
        self.vector_store.add_vector(vec, vec_id=local_chunk_id)
        self.vector_store.save()

        return local_chunk_id

    def update_chunk(self, local_chunk_id, new_text):
        """
        更新 chunk 内容并更新其向量
        """
        chunk = self.db.retrieve_chunk(local_chunk_id=local_chunk_id)
        if not chunk:
            raise ValueError("Chunk 未找到")

        local_chunk_id = chunk["local_chunk_id"]
        if local_chunk_id is not None:
            self.vector_store.remove_vector(local_chunk_id)

        vec = self.text_embedder.embed(new_text)
        vec = self.vector_store.normalize_vector(vec)
        self.vector_store.add_vector(vec, vec_id=local_chunk_id)
        self.vector_store.save()

        doc_id = chunk["doc_id"]
        chunk_index = chunk["chunk_index"]
        self.db.update_chunk(doc_id=doc_id, chunk_index=chunk_index, new_text=new_text)

        return local_chunk_id

    def delete_chunk(self, local_chunk_id):
        """
        删除 chunk 和对应向量
        """
        chunk = self.db.get_chunk(vector_id=local_chunk_id)
        if not chunk:
            raise ValueError("Chunk not found")

        local_chunk_id = chunk["chunk_id"]
        if local_chunk_id is not None:
            self.vector_store.remove_vector(local_chunk_id)
            self.vector_store.save()

        doc_id = chunk["doc_id"]
        chunk_index = chunk["chunk_index"]
        self.db.delete_chunk(doc_id=doc_id, chunk_index=chunk_index)

        return True
    
    def get_chunks_by_doc_id(self, doc_id):
        """
        获取文档的所有 chunk
        """
        return self.db.get_document(doc_id=doc_id)
