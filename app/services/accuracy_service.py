import numpy as np
from typing import List, Dict, Union
from app.utils.embedder import TextEmbedder


class AnswerQualityChecker:
    def __init__(self, semantic_weight: float = 0.7, coverage_weight: float = 0.3, threshold: float = 0.55):
        """
        回答质量检测器
        :param semantic_weight: 语义相似度权重
        :param coverage_weight: 关键词覆盖率权重
        :param threshold: 最终判定为“足够回答”的阈值
        """
        self.semantic_weight = semantic_weight
        self.coverage_weight = coverage_weight
        self.threshold = threshold
        self.embedder = TextEmbedder()  # 使用 TextEmbedder 类

    def cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """计算余弦相似度"""
        return float(np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2) + 1e-10))

    def coverage_score(self, query_terms: List[str], docs: List[str]) -> float:
        """计算关键词覆盖率"""
        scores = []
        for term in query_terms:
            covered = any(term.lower() in doc.lower() for doc in docs)
            scores.append(1 if covered else 0)
        return sum(scores) / len(scores) if scores else 0.0

    def evaluate(self, query: str, docs: List[str]) -> Dict[str, Union[float, bool]]:
        """
        评估文档能否充分回答问题
        返回: {'score': float, 'enough': bool}
        """
        if not docs:
            return {"score": 0.0, "enough": False}

        # Step1: 语义相似度评分
        query_vec = self.embedder.embed(query)
        doc_vecs = [self.embedder.embed(doc) for doc in docs]
        semantic_score = max(
            [self.cosine_similarity(query_vec, vec) for vec in doc_vecs]
        )

        # Step2: 简单关键词覆盖率
        query_terms = [t for t in query.split() if len(t) > 1]
        coverage = self.coverage_score(query_terms, docs)

        # Step3: 融合得分
        final_score = self.semantic_weight * semantic_score + self.coverage_weight * coverage
        enough = final_score >= self.threshold

        # 调试日志
        print(f"[DEBUG] semantic={semantic_score:.4f}, coverage={coverage:.4f}, final={final_score:.4f}, enough={enough}")

        return {"score": final_score, "enough": enough}