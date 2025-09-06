from app.core.config import Config
import faiss
import numpy as np
import os

class VectorStore:
    def __init__(self, dim=384):
        self.dim = dim
        self.index = faiss.IndexIDMap(faiss.IndexFlatIP(dim))

    def normalize_vector(self, vec):
        vec = np.array(vec, dtype="float32")
        norm = np.linalg.norm(vec)
        if norm > 0:
            return vec / norm
        return vec

    def add_vector(self, vec, vec_id):
        vec = np.array([vec]).astype("float32")
        ids = np.array([vec_id]).astype("int64")
        self.index.add_with_ids(vec, ids)

    def remove_vector(self, vec_id):
        self.index.remove_ids(np.array([vec_id]).astype("int64"))

    def save(self):
        faiss.write_index(self.index, Config.FAISS_INDEX_PATH)

    def load(self):
        index_path = Config.FAISS_INDEX_PATH
        if os.path.exists(index_path):
            self.index = faiss.read_index(index_path)
            if not isinstance(self.index, faiss.IndexIDMap):
                self.index = faiss.IndexIDMap(self.index)

        else:
            self.index = faiss.IndexIDMap(faiss.IndexFlatIP(self.dim))
            self.save()

    def search(self, query_vec, top_k=5):
        query_vec = np.array([query_vec]).astype("float32")
        D, I = self.index.search(query_vec, k=top_k)
        return D[0].tolist(), I[0].tolist()
