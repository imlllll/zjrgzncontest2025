import os
import numpy as np
from sentence_transformers import SentenceTransformer
from typing import Union, List
from app.core.logger import logger
from app.core.config import Config

class TextEmbedder:
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        """
        初始化文本嵌入模型
        """
        self.model_name = model_name
        cache_folder = Config.EMBEDDING_MODEL_PATH

        # 如果有缓存路径，确保路径存在
        if cache_folder:
            cache_folder = os.path.abspath(cache_folder)
            os.makedirs(cache_folder, exist_ok=True)
            logger.info(f"[Embedder] 使用缓存目录: {cache_folder}")
        else:
            logger.info("[Embedder] 未配置缓存目录，将使用默认 HuggingFace 缓存目录 (~/.cache)")

        # 优先尝试离线加载
        try:
            self.model = SentenceTransformer(
                model_name,
                cache_folder=cache_folder if cache_folder else None,
                local_files_only=True
            )
            logger.info(f"[Embedder] 离线加载模型成功: {model_name}")
            return
        except Exception as e:
            logger.warning(f"[Embedder] 离线加载失败: {e}")

        # 如果离线失败 → 尝试联网下载
        try:
            self.model = SentenceTransformer(
                model_name,
                cache_folder=cache_folder if cache_folder else None,
                local_files_only=False
            )
            logger.info(f"[Embedder] 在线下载并缓存模型成功: {model_name}")
        except Exception as e:
            logger.error(f"[Embedder] 模型加载失败（离线/在线均失败）: {e}")
            raise RuntimeError("无法初始化模型，请检查网络或提前下载模型到本地")

    def embed(self, texts: Union[str, List[str]]):
        """
        嵌入文本（支持单条或多条）
        :param texts: 文本或文本列表
        :return: 嵌入后的向量或向量列表
        """
        if not texts:
            return None

        embeddings = self.model.encode(
            texts,
            normalize_embeddings=True
        )
        return np.array(embeddings, dtype="float32")