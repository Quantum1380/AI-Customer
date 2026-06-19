"""Cross-encoder 重排序：在粗排候选集上做精排。

bge-reranker-v2-m3 以 (query, document) 对输入做深度语义交互，
精度高于 bi-encoder（bge-small-zh-v1.5），但速度慢约 10x，
所以只在前序检索的 top-20 上运行。
"""
from __future__ import annotations

import asyncio
from importlib.util import find_spec
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()

RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"
_LOCAL_DIR = Path(__file__).resolve().parent.parent.parent / "model" / "bge-reranker-v2-m3"


def _get_doc_text(doc: dict[str, Any]) -> str:
    source_type = doc.get("source_type", "")
    if source_type == "product":
        name = doc.get("name", "")
        desc = doc.get("description", "")
        return f"{name}: {desc}" if desc else name
    question = doc.get("question", "")
    content = doc.get("content", "")
    return f"{question} {content}" if question else content


class Reranker:
    """Cross-encoder 重排序器。"""

    _model: Any = None

    def __init__(self) -> None:
        self._model_loaded = False

    async def _ensure_model(self) -> None:
        if self._model_loaded:
            return

        if find_spec("FlagEmbedding") is None:
            logger.warning(
                "flagembedding_not_installed",
                hint="重排序将被跳过，执行 pip install FlagEmbedding 以启用",
            )
            self._model_loaded = True
            return

        from FlagEmbedding import FlagReranker

        # 本地没有则自动下载到 model/ 目录，和 embedder 行为一致
        if not _LOCAL_DIR.exists():
            logger.info("reranker_downloading", model=RERANKER_MODEL, target=str(_LOCAL_DIR))
            _LOCAL_DIR.mkdir(parents=True, exist_ok=True)
            try:
                from modelscope import snapshot_download
            except ImportError:
                raise ImportError("modelscope 未安装，请执行: pip install modelscope")
            snapshot_download(
                "BAAI/bge-reranker-v2-m3",
                cache_dir=str(_LOCAL_DIR.parent),
                local_dir=str(_LOCAL_DIR),
            )
            logger.info("reranker_downloaded", path=str(_LOCAL_DIR))

        logger.info("reranker_loading", model=RERANKER_MODEL)
        self._model = await asyncio.to_thread(
            lambda: FlagReranker(str(_LOCAL_DIR), use_fp16=True)
        )
        self._model_loaded = True
        logger.info("reranker_loaded", model=RERANKER_MODEL)

    async def rerank(
        self,
        query: str,
        documents: list[dict[str, Any]],
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """对候选文档精排，返回 top_k。

        FlagEmbedding 未安装时退化为按原分数排序。
        """
        if not documents:
            return []

        await self._ensure_model()

        if self._model is None:
            for doc in documents:
                doc["rerank_score"] = doc.get("score", doc.get("rrf_score", 0))
            return sorted(
                documents,
                key=lambda d: d.get("rerank_score", 0),
                reverse=True,
            )[:top_k]

        pairs = [[query, _get_doc_text(doc)] for doc in documents]
        scores: list[float] = await asyncio.to_thread(
            lambda: self._model.compute_score(pairs, normalize=True)  # type: ignore[union-attr]
        )
        if isinstance(scores, float):
            scores = [scores]

        for doc, score in zip(documents, scores):
            doc["rerank_score"] = round(float(score), 6)

        ranked = sorted(documents, key=lambda d: d.get("rerank_score", 0), reverse=True)
        result = ranked[:top_k]

        logger.info(
            "reranker_done",
            query=query[:60],
            candidates=len(documents),
            returned=len(result),
            top_score=result[0].get("rerank_score", 0) if result else 0,
        )
        return result
