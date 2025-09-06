# from app.utils.retriever import retrieve
# from app.utils.prompt_builder import build_prompt
#
# class RAGPipeline:
#     def __init__(self, embedder, vector_store, ollama_client):
#         self.embedder = embedder
#         self.vector_store = vector_store
#         self.vector_store.load()
#         self.ollama_client = ollama_client
#
#     def retrieve_chunks(self, question, db,top_k=5):
#         chunks = retrieve(question, self.embedder, self.vector_store, db=db, top_k=top_k)
#         return chunks
#
#     def filter_chunks(self, chunks, allowed=("private", "public")):
#         return [c for c in chunks if c.get("privacy_level") in allowed]
#
#     def build_prompt(self, chunks, question, for_cloud=False):
#         return build_prompt(chunks, question, for_cloud=for_cloud)
#
#     async def stream_answer(self, question, db):
#         """
#         异步生成器，用于流式输出 (WS)
#         """
#         chunks = self.retrieve_chunks(question, db)
#         if not chunks:
#             yield "未检索到相关内容"
#             return
#
#         filtered = self.filter_chunks(chunks)
#         prompt = self.build_prompt(filtered, question, for_cloud=False)
#
#         async for chunk in self.ollama_client.stream_generate(prompt):
#             yield chunk
#
from app.utils.retriever import retrieve
from app.utils.prompt_builder import build_prompt
from app.services.accuracy_service import AnswerQualityChecker  # ★ 新增导入

class RAGPipeline:
    def __init__(self, embedder, vector_store, ollama_client):
        self.embedder = embedder
        self.vector_store = vector_store
        self.vector_store.load()
        self.ollama_client = ollama_client
        self.checker = AnswerQualityChecker()  # ★ 新增：初始化正确率检测器

    def retrieve_chunks(self, question, db, top_k=5):
        chunks = retrieve(question, self.embedder, self.vector_store, db=db, top_k=top_k)
        return chunks

    def filter_chunks(self, chunks, allowed=("private", "public")):
        return [c for c in chunks if c.get("privacy_level") in allowed]

    def build_prompt(self, chunks, question, for_cloud=False):
        return build_prompt(chunks, question, for_cloud=for_cloud)

    async def stream_answer(self, question, db):
        """
        异步生成器，用于流式输出 (WS)
        """
        chunks = self.retrieve_chunks(question, db)
        if not chunks:
            yield {"type": "answer", "content": "未检索到相关内容"}  # ★ 修改为结构化输出
            return

        filtered = self.filter_chunks(chunks)
        prompt = self.build_prompt(filtered, question, for_cloud=False)

        # ★ Step1: 在流式输出之前先做质量检测
        # 提取 chunk 文本内容用于检测
        chunk_texts = [c.get("content", "") for c in filtered]
        quality = self.checker.evaluate(question, chunk_texts)

        # ★ Step2: 把检测结果先输出给前端（可选）
        yield {"type": "quality", "content": quality}

        # ★ Step3: 继续流式生成答案
        async for chunk in self.ollama_client.stream_generate(prompt):
            yield {"type": "answer", "content": chunk}