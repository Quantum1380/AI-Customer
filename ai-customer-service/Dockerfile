# ── 智能客服 RAG 系统 Dockerfile ──────────────────────────────────
# 关键: CPU-only PyTorch（避免 532MB CUDA 下载 + OOM）
#       model/ 目录不入镜像，通过 volume 挂载（2.4GB）

FROM python:3.12-slim-bookworm

# ── 系统依赖 ──────────────────────────────────────────────────────
# build-essential: 编译 torch/sentence-transformers 的 C++ 扩展
# libgomp1:         PyTorch CPU 运行时
# libssl3:          asyncpg 连接 PostgreSQL
# curl:             healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    libssl3 \
    curl \
    && rm -rf /var/lib/apt/lists/*

# pip 全局配置: 超时/重试/不使用缓存 + 清华镜像源
ENV PIP_DEFAULT_TIMEOUT=600 \
    PIP_RETRIES=5 \
    PIP_NO_CACHE_DIR=1 \
    PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
    PIP_TRUSTED_HOST=pypi.tuna.tsinghua.edu.cn

WORKDIR /app

# ── 第 1 批: PyTorch CPU ──────────────────────────────────────────
# 必须在 sentence-transformers 之前安装，否则 pip 解析依赖时会
# 自动拉取 CUDA 版 PyTorch（532MB），导致 OOM
RUN pip install --no-cache-dir \
    torch --index-url https://download.pytorch.org/whl/cpu

# ── 第 2 批: 重型 ML 依赖 ─────────────────────────────────────────
# torch 已安装 CPU 版，pip 会跳过 torch 的重复安装
COPY requirements.txt .
RUN pip install --no-cache-dir \
    sentence-transformers \
    FlagEmbedding \
    modelscope

# ── 第 3 批: 其余所有依赖 ────────────────────────────────────────
RUN pip install --no-cache-dir -r requirements.txt

# ── 清理编译工具（缩小生产镜像）──────────────────────────────────
RUN apt-get remove -y build-essential \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

# ── 应用代码 ──────────────────────────────────────────────────────
COPY app/ ./app/

# 模型目录仅作挂载点，实际文件通过 docker-compose volume 注入
RUN mkdir -p /app/model

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]