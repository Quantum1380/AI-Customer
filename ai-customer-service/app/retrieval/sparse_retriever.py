"""BM25 稀疏检索：PostgreSQL full-text search + jieba 中文分词。

擅长精确词汇匹配、短查询、实体识别，与 Dense 向量检索互补。
"""
from __future__ import annotations

from typing import Any

import asyncpg
import jieba
import structlog

logger = structlog.get_logger()

jieba.lcut("预热")

FAQ_SELECT = """
    SELECT id, question, content, category,
           ts_rank(search_vector, query, 1) AS score,
           'faq' AS source_type
    FROM faq_documents, plainto_tsquery('simple', $1) AS query
    WHERE search_vector @@ query
"""

PRODUCT_SELECT = """
    SELECT id, name, description, price, category, stock,
           ts_rank(search_vector, query, 1) AS score,
           'product' AS source_type
    FROM products, plainto_tsquery('simple', $1) AS query
    WHERE search_vector @@ query
"""


class SparseRetriever:
    """BM25 稀疏检索器，基于 PostgreSQL GIN 索引的全文搜索。"""

    def __init__(self, pool: asyncpg.Pool) -> None:
        self._pool = pool

    async def search(
        self,
        query: str,
        top_k: int = 20,
        source_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        """对 FAQ 和商品表执行 BM25 检索。

        Args:
            query: 用户查询
            top_k: 每张表返回的最大条数
            source_filter: "faq" / "product" / None（全部）

        Returns:
            文档列表，按 ts_rank 分数降序
        """
        tokenized = " ".join(jieba.lcut(query))
        if not tokenized.strip():
            return []

        results: list[dict[str, Any]] = []

        async with self._pool.acquire() as conn:
            tables = []
            if source_filter is None or source_filter == "faq":
                tables.append((FAQ_SELECT, "faq"))
            if source_filter is None or source_filter == "product":
                tables.append((PRODUCT_SELECT, "product"))

            for sql, source_label in tables:
                try:
                    rows = await conn.fetch(
                        f"{sql} ORDER BY score DESC LIMIT {top_k}",
                        tokenized,
                    )
                    for row in rows:
                        d = dict(row)
                        d["source_type"] = source_label
                        results.append(d)
                except Exception as exc:
                    logger.error(
                        "sparse_search_error",
                        source=source_label,
                        error=str(exc),
                    )

        results.sort(key=lambda r: r.get("score", 0), reverse=True)
        logger.info(
            "sparse_retrieval",
            query=query[:60],
            tokenized=tokenized[:120],
            count=len(results),
        )
        return results[:top_k]
