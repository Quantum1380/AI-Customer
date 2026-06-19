"""本地 Embedding 模型封装。

启动时自动检查 model/ 目录，不存在则通过 ModelScope SDK 下载。
推理在后台线程执行（asyncio.to_thread），兼容现有异步调用接口。
"""
from __future__ import annotations

import asyncio
import os
import threading
from pathlib import Path
from typing import Any

import structlog

logger = structlog.get_logger()

# ── 模型配置 ──────────────────────────────────────────────────────────
MODEL_NAME = "BAAI/bge-small-zh-v1.5"
# 模型本地存放路径：<项目根>/model/bge-small-zh-v1.5/
_LOCAL_DIR = Path(__file__).resolve().parent.parent.parent / "model" / "bge-small-zh-v1.5"


class LocalEmbedder:
    """本地 Embedding 模型，兼容 OpenAIEmbeddings 的异步接口。

    用法:
        embedder = LocalEmbedder()
        vec = await embedder.aembed_query("我的订单到哪了")
        vecs = await embedder.aembed_documents(["文本1", "文本2"])
    """

    _model: Any = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        # 构造函数不做任何耗时操作，模型在首次调用时懒加载
        pass

    # ── 公开属性（兼容 langchain 的检查）─────────────────────────────
    @property
    def model(self) -> str:
        return MODEL_NAME

    # ── 模型加载 ─────────────────────────────────────────────────────
    @classmethod
    def _ensure_model(cls) -> None:
        """双重检查锁定：确保模型已下载并加载。"""
        if cls._model is not None:
            return

        with cls._lock:
            if cls._model is not None:
                return

            cls._download_if_missing()
            cls._load_model()

    @classmethod
    def _download_if_missing(cls) -> None:
        """检查本地是否已有模型，不存在则从 ModelScope 下载。"""
        # SentenceTransformer 加载时需要的标志文件
        config_file = _LOCAL_DIR / "config_sentence_transformers.json"
        if config_file.exists():
            logger.info("local_embedding_model_found", path=str(_LOCAL_DIR))
            return

        logger.info("local_embedding_downloading", model=MODEL_NAME, target=str(_LOCAL_DIR))

        try:
            from modelscope import snapshot_download
        except ImportError:
            raise ImportError(
                "modelscope 未安装，请执行: pip install modelscope"
            )

        _LOCAL_DIR.mkdir(parents=True, exist_ok=True)
        snapshot_download(
            "BAAI/bge-small-zh-v1.5",
            cache_dir=str(_LOCAL_DIR.parent),
            local_dir=str(_LOCAL_DIR),
        )
        logger.info("local_embedding_downloaded", path=str(_LOCAL_DIR))

    @classmethod
    def _load_model(cls) -> None:
        """加载 SentenceTransformer 模型到内存。"""
        logger.info("local_embedding_loading", path=str(_LOCAL_DIR))

        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            raise ImportError(
                "sentence-transformers 未安装，请执行: pip install sentence-transformers"
            )

        # 本地路径加载（若不存在会自动从 HuggingFace 下载，不会发生因为前面已确保下载）
        cls._model = SentenceTransformer(
            str(_LOCAL_DIR),
            # 如果本地文件完整，不会联网
            local_files_only=True,
        )
        logger.info("local_embedding_loaded", model=MODEL_NAME)

    # ── 异步接口 ─────────────────────────────────────────────────────
    async def aembed_query(self, text: str) -> list[float]:
        """对单条查询文本生成 embedding。"""
        self._ensure_model()
        return await asyncio.to_thread(
            lambda: self._model.encode(  # type: ignore[union-attr]
                text,
                normalize_embeddings=True,
                show_progress_bar=False,
            ).tolist()
        )

    async def aembed_documents(self, texts: list[str]) -> list[list[float]]:
        """批量生成 embedding。"""
        self._ensure_model()
        result = await asyncio.to_thread(
            lambda: self._model.encode(  # type: ignore[union-attr]
                texts,
                normalize_embeddings=True,
                show_progress_bar=False,
                batch_size=32,
            ).tolist()
        )
        return list(result)
