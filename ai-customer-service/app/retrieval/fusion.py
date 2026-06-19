"""RRF (Reciprocal Rank Fusion)：不看原始分数只看排名，融合 BM25 和 Dense 两路结果。

BM25 分数量级和 cosine 相似度不同，无法直接加权求和。
RRF score = Σ 1/(k + rank)，k 取 60。
"""
from __future__ import annotations

from typing import Any


def reciprocal_rank_fusion(
    sparse_results: list[dict[str, Any]],
    dense_results: list[dict[str, Any]],
    k: int = 60,
    top_k: int = 20,
) -> list[dict[str, Any]]:
    """合并去重并返回 RRF 排序后的文档列表。

    每个 doc 需含 id 和 source_type 用于去重。
    """
    rrf_scores: dict[tuple[str, str], float] = {}
    doc_map: dict[tuple[str, str], dict[str, Any]] = {}

    for rank, doc in enumerate(sparse_results, start=1):
        key = _make_key(doc)
        rrf_scores[key] = rrf_scores.get(key, 0) + 1.0 / (k + rank)
        doc_map[key] = doc

    for rank, doc in enumerate(dense_results, start=1):
        key = _make_key(doc)
        rrf_scores[key] = rrf_scores.get(key, 0) + 1.0 / (k + rank)
        doc_map[key] = doc

    sorted_keys = sorted(rrf_scores.keys(), key=lambda k: rrf_scores[k], reverse=True)

    fused: list[dict[str, Any]] = []
    for key in sorted_keys[:top_k]:
        doc = dict(doc_map[key])
        doc["rrf_score"] = round(rrf_scores[key], 6)
        fused.append(doc)

    return fused


def _make_key(doc: dict[str, Any]) -> tuple[str, str]:
    source_type = doc.get("source_type", "")
    doc_id = str(doc.get("id", ""))
    return (source_type, doc_id)
