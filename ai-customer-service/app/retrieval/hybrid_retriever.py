"""混合检索器：BM25 + Dense 双路检索 → RRF 融合 → Cross-encoder 重排序。"""
from __future__ import annotations

import asyncio
from typing import Any

import asyncpg
import structlog

from app.retrieval.sparse_retriever import SparseRetriever
from app.retrieval.vector_retriever import VectorRetriever
from app.retrieval.fusion import reciprocal_rank_fusion
from app.monitoring.metrics import retrieval_hit_counter

logger = structlog.get_logger()


class HybridRetriever:
    """混合检索器。

    流程：
    1. 并行执行 BM25 全文检索和 Dense 向量检索
    2. RRF 融合两路结果
    3. Cross-encoder 对 top-20 精排，返回 top-5
    """

    def __init__(self, pool: asyncpg.Pool, embedder, reranker) -> None:
        self._sparse = SparseRetriever(pool)
        self._dense = VectorRetriever(pool, embedder)
        self._reranker = reranker

    async def retrieve(
        self,
        query: str,
        top_k: int = 5,
        source_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        """检索并返回重排序后的文档列表。

        Args:
            query: 用户查询
            top_k: 最终返回的文档数
            source_filter: "faq" / "product" / None（全部）

        Returns:
            文档列表，每个 dict 包含 rrf_score 和 rerank_score
        """
        sparse_results, dense_results = await asyncio.gather(
            self._sparse.search(query, top_k=20, source_filter=source_filter),
            self._dense.similarity_search(query, top_k=20, source_filter=source_filter),
        )

        retrieval_hit_counter.labels(type="sparse").inc(len(sparse_results))
        retrieval_hit_counter.labels(type="dense").inc(len(dense_results))

        fused = reciprocal_rank_fusion(sparse_results, dense_results, k=60, top_k=20)

        if not fused:
            retrieval_hit_counter.labels(type="miss").inc()
            logger.info("hybrid_retrieval_miss", query=query[:60])
            return []

        ranked = await self._reranker.rerank(query, fused, top_k=top_k)

        retrieval_hit_counter.labels(type="hybrid").inc()
        logger.info(
            "hybrid_retrieval_done",
            query=query[:60],
            sparse=len(sparse_results),
            dense=len(dense_results),
            fused=len(fused),
            final=len(ranked),
            top_score=ranked[0].get("rerank_score", 0) if ranked else 0,
        )
        return ranked
