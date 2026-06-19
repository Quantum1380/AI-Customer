"""Dense 向量检索：pgvector cosine 相似度搜索。

擅长语义相似、同义词、跨表达泛化，与 BM25 互补。
检索范围：faq_documents + products（通过 source_filter 控制）。
"""
from __future__ import annotations

import asyncpg
import structlog

logger = structlog.get_logger()

FAQ_QUERY = """
    SELECT id, question, content, category,
           1 - (embedding <=> $1::vector) AS score,
           'faq' AS source_type
    FROM faq_documents
    WHERE 1 - (embedding <=> $1::vector) >= $2
    ORDER BY embedding <=> $1::vector
    LIMIT $3
"""

PRODUCT_QUERY = """
    SELECT id, name, description, price, category, stock,
           1 - (embedding <=> $1::vector) AS score,
           'product' AS source_type
    FROM products
    WHERE 1 - (embedding <=> $1::vector) >= $2
    ORDER BY embedding <=> $1::vector
    LIMIT $3
"""


class VectorRetriever:
    """Dense 向量检索器，依赖 pgvector + LocalEmbedder。"""

    def __init__(self, pool: asyncpg.Pool, embedder) -> None:
        self._pool = pool
        self._embedder = embedder

    async def similarity_search(
        self,
        query: str,
        top_k: int = 20,
        threshold: float = 0.70,
        source_filter: str | None = None,
    ) -> list[dict]:
        """对 FAQ 和/或商品表做 cosine 相似度检索。

        Args:
            query: 用户查询
            top_k: 每张表返回的最大条数
            threshold: 最低相似度阈值
            source_filter: "faq" / "product" / None（全部）

        Returns:
            文档列表，按 cosine 相似度降序
        """
        embedding: list[float] = await self._embedder.aembed_query(query)
        vec_str = "[" + ",".join(str(x) for x in embedding) + "]"

        results: list[dict] = []

        async with self._pool.acquire() as conn:
            tables = []
            if source_filter is None or source_filter == "faq":
                tables.append((FAQ_QUERY, "faq"))
            if source_filter is None or source_filter == "product":
                tables.append((PRODUCT_QUERY, "product"))

            for sql, source_label in tables:
                try:
                    rows = await conn.fetch(sql, vec_str, threshold, top_k)
                    for row in rows:
                        d = dict(row)
                        d["source_type"] = source_label
                        results.append(d)
                except Exception as exc:
                    logger.error(
                        "dense_search_error",
                        source=source_label,
                        error=str(exc),
                    )

        results.sort(key=lambda r: r.get("score", 0), reverse=True)

        logger.info(
            "dense_retrieval",
            query=query[:60],
            count=len(results),
            top_score=results[0].get("score", 0) if results else 0,
        )
        return results[:top_k]
