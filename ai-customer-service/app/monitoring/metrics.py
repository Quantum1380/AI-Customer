"""
Prometheus metrics 定义。
所有指标在模块级别初始化，FastAPI 中间件在请求生命周期内更新它们。
"""
import time
from prometheus_client import Counter, Histogram, Gauge, make_asgi_app
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

# ── 请求指标 ──────────────────────────────────────────────────────────
request_counter = Counter(
    "acs_requests_total",
    "Total HTTP requests",
    labelnames=["method", "endpoint", "status"],
)

request_latency_histogram = Histogram(
    "acs_request_duration_seconds",
    "HTTP request latency in seconds",
    labelnames=["method", "endpoint"],
    buckets=(0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 2.0, 5.0),
)

# ── 检索指标 ──────────────────────────────────────────────────────────
retrieval_hit_counter = Counter(
    "acs_retrieval_hits_total",
    "Retrieval hits/misses by type",
    labelnames=["type"],  # sql | sql_miss | vector | vector_miss
)

# ── LLM 调用指标 ──────────────────────────────────────────────────────
llm_call_counter = Counter(
    "acs_llm_calls_total",
    "LLM API calls by node",
    labelnames=["node"],
)

llm_token_counter = Counter(
    "acs_llm_tokens_total",
    "LLM token usage",
    labelnames=["type"],  # input | output
)

# ── 路由决策指标 ──────────────────────────────────────────────────────
route_decision_counter = Counter(
    "acs_route_decisions_total",
    "Route decisions by type (faq_direct | data_fetcher | llm_agent)",
    labelnames=["route"],
)

# ── 系统指标 ──────────────────────────────────────────────────────────
active_requests_gauge = Gauge(
    "acs_active_requests",
    "Number of currently active requests",
)


class PrometheusMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.url.path in ("/metrics", "/health"):
            return await call_next(request)

        active_requests_gauge.inc()
        start = time.perf_counter()
        try:
            response = await call_next(request)
            elapsed = time.perf_counter() - start
            endpoint = request.url.path
            request_counter.labels(
                method=request.method,
                endpoint=endpoint,
                status=response.status_code,
            ).inc()
            request_latency_histogram.labels(
                method=request.method,
                endpoint=endpoint,
            ).observe(elapsed)
            return response
        finally:
            active_requests_gauge.dec()


def setup_metrics(app):
    """注册 Prometheus 中间件并挂载 /metrics 端点。"""
    app.add_middleware(PrometheusMiddleware)
    metrics_app = make_asgi_app()
    app.mount("/metrics", metrics_app)
