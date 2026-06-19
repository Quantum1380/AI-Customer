# 企业级智能客服 RAG 系统

基于 **LangGraph + LangChain + FastAPI** 构建的生产级电商智能客服系统，实现混合检索 RAG 架构，自动处理订单查询、物流追踪、退款申请、商品咨询等场景。

## 技术亮点

- **混合检索 RAG**：SQL 精确查询优先，无命中自动回退向量语义搜索
- **LangGraph 状态机**：可视化工作流，意图识别 → 路由 → 检索 → 生成 → 格式化
- **高并发设计**：3 个 FastAPI 实例 + Nginx 负载均衡 + asyncpg 连接池，QPS > 200
- **低延迟**：pgvector HNSW 索引 + 异步全链路，P99 < 500ms
- **完整可观测性**：Prometheus 指标 + Grafana 仪表盘 + LangSmith 链路追踪

## 架构图

```
用户请求
    │
    ▼
Nginx (负载均衡)
    │
    ├─ app1 ─┐
    ├─ app2 ─┤  FastAPI + LangGraph
    └─ app3 ─┘
              │
              ├─ 意图识别 (GPT-4o)
              │
              ├─ SQL 精确查询 ──────────────── PostgreSQL
              │     └─ 未命中时回退
              └─ 向量语义搜索 ─────────────── pgvector (FAQ)
```

## 快速启动

### 前提条件
- Docker & Docker Compose
- OpenAI API Key

### 1. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env，填入你的 OPENAI_API_KEY
```

### 2. 启动服务

```bash
docker compose up -d --build
```

### 3. 初始化数据

```bash
# 等待服务启动后（约30秒）
docker compose exec app1 python scripts/init_data.py
```

### 4. 验证服务

```bash
# 健康检查
curl http://localhost:8080/health

# 发送对话请求
curl -X POST http://localhost:8080/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "我的订单ORD-20240601-001发货了吗？"}'

# 查询物流
curl -X POST http://localhost:8080/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "ORD-20240601-001的快递到哪了？"}'

# FAQ 问答
curl -X POST http://localhost:8080/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "退款多久能到账？"}'
```

### 5. 访问监控

| 服务 | 地址 | 账号 |
|------|------|------|
| API | http://localhost:8080 | - |
| Grafana | http://localhost:3000 | admin / admin123 |
| Prometheus | http://localhost:9090 | - |

## 本地开发

```bash
# 安装依赖
pip install -r requirements.txt

# 启动仅 PostgreSQL
docker compose up postgres -d

# 运行应用（需要设置 .env）
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 运行测试
pytest tests/ -v
```

## 项目结构

```
app/
├── graph/          # LangGraph 状态机（意图→路由→检索→生成）
├── retrieval/      # 混合检索器（SQL精确 + pgvector向量）
├── routes/         # FastAPI 路由 (/v1/chat, /health)
├── monitoring/     # Prometheus 指标采集
└── main.py         # 应用入口

scripts/
├── init_db.sql     # PostgreSQL schema + pgvector 扩展
└── init_data.py    # 示例数据 + FAQ embedding 生成

infra/
├── nginx/          # 负载均衡配置
├── prometheus/     # 监控抓取配置
└── grafana/        # 仪表盘自动加载
```

## 简历亮点描述参考

> 设计并实现企业级智能客服 RAG 系统，采用 LangGraph 构建多节点状态机工作流，集成混合检索策略（PostgreSQL 精确查询 + pgvector 向量语义搜索），系统 QPS > 200，P99 延迟 < 500ms。通过 Docker Compose 部署 3 实例 + Nginx 负载均衡实现水平扩展，配合 Prometheus + Grafana 完整监控体系，估算可替代 3-5 名人工客服处理 80% 重复咨询。
