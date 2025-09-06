from app.utils.vector_store import VectorStore
from app.utils.embedder import TextEmbedder

def retrieve(query, embedder: TextEmbedder, vector_store: VectorStore, db, top_k):
    # 向量化查询
    query_vec = embedder.embed(query)
    norm_query_vec = vector_store.normalize_vector(query_vec)

    # 向量检索，返回的是 local_chunk_id 列表和每个chunk的相似度
    similarities, faiss_ids = vector_store.search(norm_query_vec, top_k=top_k)

    results = []
    for idx, local_chunk_id in enumerate(faiss_ids):
        # 直接使用数据库已有方法获取 chunk
        chunk = db.retrieve_chunk(local_chunk_id=local_chunk_id)
        if chunk:
            chunk["similarity"] = similarities[idx]
            results.append(chunk)

    return results
