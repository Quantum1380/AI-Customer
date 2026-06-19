# AI 智能客服系统

面向电商场景的企业级智能客服，支持订单查询、物流追踪、退款处理、商品咨询、FAQ 自动应答。前端含完整电商页面（登录注册、商品浏览、购物车、下单、用户中心）。

---

## 🏗️ 检索架构

```
用户 Query
    │
    ▼
┌─────────────────┐
│   实体提取        │  ← 正则匹配，< 0.1ms，零 API 调用
│   只提取订单号     │    提取 ORD-xxx 格式的订单号，不判断意图
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────────┐
│              混合检索 (Hybrid Retrieval)      │
│                                             │
│  ┌──────────────┐    ┌──────────────┐       │
│  │  BM25 稀疏检索 │    │ Dense 向量检索 │       │
│  │              │    │              │       │
│  │ PostgreSQL   │    │ pgvector     │       │
│  │ GIN 索引     │    │ cosine 相似度 │       │
│  │ jieba 分词   │    │ BGE 模型     │       │
│  │ ts_rank 排序 │    │              │       │
│  └──────┬───────┘    └──────┬───────┘       │
│         │                    │               │
│         └────────┬───────────┘               │
│                  ▼                           │
│         ┌───────────────┐                    │
│         │  RRF 融合      │  ← 排名融合，不看分数│
│         │  top-20 候选   │    只看得分          │
│         └───────┬───────┘                    │
│                 ▼                            │
│         ┌───────────────┐                    │
│         │ Cross-encoder │  ← bge-reranker-v2-m3│
│         │ 精排 → top-5   │    深度语义交互      │
│         └───────────────┘                    │
└──────────────────────┬──────────────────────┘
                       │
                       ▼
              ┌────────────────┐
              │   上下文路由器    │
              │                │
              │  top-1 是 FAQ  │
              │  且分数 ≥ 0.85？│
              │                │
              └───┬───┬───┬────┘
                  │   │   │
        ┌─────────┘   │   └─────────┐
        ▼             ▼             ▼
   ┌─────────┐  ┌──────────┐  ┌──────────┐
   │FAQ 直达  │  │数据查询   │  │LLM Agent │
   │(免 LLM) │  │(查订单/   │  │(Tool     │
   │         │  │ 物流/退款)│  │ Calling) │
   └────┬────┘  └────┬─────┘  └────┬─────┘
        │            │             │
        └────────────┼─────────────┘
                     ▼
              ┌────────────┐
              │ 响应构建    │  ← 格式化 + 来源引用
              └────────────┘
```

## 🧠 为什么是 BM25 + Dense 双路检索？

| 场景 | 纯 Dense | 纯 BM25 | 双路融合 |
|------|----------|---------|---------|
| "我想退货" → 匹配"如何退货" | ✅ 语义理解 | ✅ 词"退"匹配 | ✅ 双路确认 |
| "这东西不好用" → 匹配"质量问题" | ✅ 语义兜底 | ❌ 词不重叠 | ✅ Dense 兜底 |
| "M4芯片和M3芯片区别" | ⚠️ M4/M3语义太近 | ✅ "M4""M3"是不同的词 | ✅ BM25 锚定 |
| "氨基葡萄糖硫酸软骨素" | ⚠️ 生僻词 embedding 漂移 | ✅ 精确字面匹配 | ✅ BM25 兜底 |
| 短查询 "16GB 内存" | ⚠️ 信号太弱什么都像 | ✅ 直接打倒排索引 | ✅ BM25 兜底 |

**BM25 靠"是不是"，擅长精确词匹配、专有名词、生僻术语。Dense 靠"像不像"，擅长同义改写、口语化表达。两者互补。**

---

## 📂 项目结构

```
AI-Customer/
├── ai-customer-service/          # 后端服务 (Python)
│   ├── app/
│   │   ├── config.py            # Pydantic Settings 配置管理
│   │   ├── dependencies.py      # 资源初始化 + 依赖注入
│   │   ├── main.py              # FastAPI 入口 + lifespan
│   │   ├── db/                  # asyncpg 连接池
│   │   ├── embeddings/          # 本地 BGE 模型加载 (bge-small-zh-v1.5)
│   │   ├── graph/               # LangGraph 工作流
│   │   │   ├── state.py         # 状态定义 (CustomerServiceState)
│   │   │   ├── graph.py         # 图组装 + 条件边路由
│   │   │   ├── nodes.py         # 7 个节点实现
│   │   │   ├── entity_extractor.py  # 正则实体提取 (零 API 调用)
│   │   │   └── tools.py         # LLM Tool Calling 工具函数
│   │   ├── retrieval/           # 混合检索引擎
│   │   │   ├── sparse_retriever.py   # BM25 (PostgreSQL GIN + jieba)
│   │   │   ├── vector_retriever.py   # Dense (pgvector cosine)
│   │   │   ├── hybrid_retriever.py   # 双路并行调度
│   │   │   ├── fusion.py             # RRF 排名融合
│   │   │   ├── reranker.py           # Cross-encoder 精排
│   │   │   └── sql_retriever.py      # 结构体 SQL 查询
│   │   ├── routes/              # API 路由
│   │   │   ├── chat.py          # POST /v1/chat 智能对话
│   │   │   ├── auth.py          # 注册 / 登录 / JWT
│   │   │   ├── product.py       # 商品列表 / 详情
│   │   │   ├── order.py         # 订单 CRUD
│   │   │   ├── user.py          # 用户中心
│   │   │   └── health.py        # GET /health 健康检查
│   │   ├── schemas/             # Pydantic 数据模型
│   │   ├── utils/               # JWT 编解码安全工具
│   │   └── monitoring/          # Prometheus metrics
│   │       └── metrics.py       # 请求量/延迟/检索命中/路由分布/LLM调用
│   ├── scripts/
│   │   └── init_data.py         # 初始化：建表 + 生成 embedding + 构建 GIN 索引
│   ├── tests/
│   │   ├── test_api.py          # API 端到端测试
│   │   └── test_graph.py        # LangGraph 工作流测试
│   ├── infra/                   # 基础设施配置
│   │   ├── nginx/               # 反向代理 + 负载均衡
│   │   ├── prometheus/          # 指标采集
│   │   └── grafana/             # 监控面板
│   ├── docker-compose.yml       # PostgreSQL + 3×FastAPI + Nginx + Prometheus + Grafana
│   └── Dockerfile
│
└── ai-customer-frontend/         # 前端 (React + TypeScript)
    ├── src/
    │   ├── api/client.ts        # Axios API 客户端
    │   ├── components/          # React 组件
    │   │   ├── Layout.tsx       # 整体布局
    │   │   ├── MallLayout.tsx   # 商城布局
    │   │   ├── Sidebar.tsx      # 侧边栏
    │   │   ├── ChatContainer.tsx    # 聊天容器
    │   │   ├── ChatInput.tsx    # 输入框
    │   │   └── MessageBubble.tsx    # 消息气泡
    │   ├── contexts/AuthContext.tsx  # JWT 认证上下文
    │   ├── pages/
    │   │   ├── Login.tsx        # 登录页
    │   │   ├── Register.tsx     # 注册页
    │   │   ├── Mall.tsx         # 商品列表
    │   │   ├── ProductDetail.tsx    # 商品详情
    │   │   ├── Checkout.tsx     # 下单页
    │   │   ├── Chat.tsx         # 智能客服对话
    │   │   └── UserCenter.tsx   # 用户中心
    │   ├── types/               # TypeScript 类型
    │   └── App.tsx
    ├── package.json
    └── vite.config.ts
```

---

## 🔧 技术栈

### 后端
| 层 | 技术 | 说明 |
|----|------|------|
| 框架 | FastAPI 0.115+ | 异步 Web 框架 |
| AI 编排 | LangGraph 0.2+ | 状态图工作流，条件路由 |
| LLM | 阿里云 DashScope | OpenAI 兼容协议，qwen-plus 模型 |
| LLM SDK | LangChain | Tool Calling (4 个工具函数) |
| 向量检索 | pgvector | PostgreSQL 扩展，cosine 相似度 |
| 全文检索 | PostgreSQL GIN + jieba | BM25 稀疏检索 |
| Embedding | BGE (bge-small-zh-v1.5) | 本地加载，无需 API 调用 |
| Reranker | bge-reranker-v2-m3 | Cross-encoder 精排，本地加载 |
| 分词 | jieba | 中文分词 (BM25 检索) |
| 数据库 | PostgreSQL | 订单/商品/用户/FAQ/物流/退款 |
| 监控 | Prometheus + Grafana | 全链路可观测 |
| 负载均衡 | Nginx | 轮询，3 实例水平扩展 |
| 容器化 | Docker Compose | 一键启动全部服务 |
| 日志 | structlog | 结构化日志 |

### 前端
| 层 | 技术 |
|----|------|
| 框架 | React 18 + TypeScript |
| 构建 | Vite 6 |
| 样式 | Tailwind CSS 3 |
| 图标 | Lucide React |
| HTTP | Axios |
| 认证 | JWT Token |

---

## 🚀 快速启动

### 环境要求

- Docker Desktop
- Node.js 18+
- 阿里云 DashScope API Key ([免费申请](https://dashscope.console.aliyun.com/))

### 1. 启动后端

```bash
cd ai-customer-service

# 配置环境变量
cp .env.example .env
# 编辑 .env，填入 DASHSCOPE_API_KEY

# 启动全套服务
docker compose up -d

# 初始化数据（建表、生成 embedding、构建 GIN 索引）
docker compose exec app1 python scripts/init_data.py
```

服务端口：

| 服务 | 地址 | 说明 |
|------|------|------|
| API (Nginx) | http://localhost:8080 | 统一入口，负载均衡 |
| Swagger | http://localhost:8080/docs | API 文档 |
| Prometheus | http://localhost:9090 | 指标采集 |
| Grafana | http://localhost:3000 | 监控面板 (admin/admin123) |

### 2. 启动前端

```bash
cd ai-customer-frontend

npm install

cp .env.example .env
# VITE_API_URL=http://localhost:8080

npm run dev
# → http://localhost:5173
```

---

## 📊 可观测性

### Prometheus 指标

| 指标 | 类型 | 说明 |
|------|------|------|
| `acs_requests_total` | Counter | 请求量 (method / endpoint / status) |
| `acs_request_duration_seconds` | Histogram | 请求延迟 |
| `acs_retrieval_hits_total` | Counter | 检索命中/未命中 (sparse / dense / sql / miss) |
| `acs_llm_calls_total` | Counter | LLM 调用次数 (按节点) |
| `acs_llm_tokens_total` | Counter | LLM Token 消耗 (input / output) |
| `acs_route_decisions_total` | Counter | 路由决策分布 (faq_direct / data_fetcher / llm_agent) |
| `acs_active_requests` | Gauge | 当前活跃请求数 |

### Grafana 面板

Grafana 内置仪表板可视化展示：QPS、P50/P95/P99 延迟、检索命中率、路由分布、LLM Token 消耗趋势、错误率。

---

## 🔐 API 接口

### 核心对话

```
POST /v1/chat
Authorization: Bearer <JWT>

{
  "query": "M4芯片和M3芯片的MacBook Pro有什么区别？"
}

→ {
  "answer": "...",
  "sources": ["[FAQ] M4芯片MacBook Pro有哪些新特性", ...],
  "session_id": "xxx"
}
```

### 认证

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/v1/auth/register` | 用户注册 |
| POST | `/v1/auth/login` | 登录获取 JWT |

### 业务接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/v1/products` | 商品列表 |
| GET | `/v1/products/{id}` | 商品详情 |
| POST | `/v1/orders` | 创建订单 |
| GET | `/v1/orders` | 我的订单 |
| GET | `/v1/orders/{id}` | 订单详情 |
| GET | `/v1/user/profile` | 个人信息 |
| PUT | `/v1/user/profile` | 更新信息 |

---

## 📐 LangGraph 工作流详解

```
entity_extractor → hybrid_retriever → context_router
                                         │
                  ┌──────────────────────┼──────────────────────┐
                  ▼                      ▼                      ▼
           faq_direct             data_fetcher             llm_agent
           (top-1 FAQ               (查订单/物流/             (LLM自主决策
           分数≥0.85                退款→数据库)            +Tool Calling
           直接返回                                        3轮循环)
           标准答案)
                  │                      │                      │
                  └──────────────────────┼──────────────────────┘
                                         ▼
                                   response_builder
                                   (格式化+来源引用)
```

**三条路由：**

1. **faq_direct** — Cross-encoder 重排后 top-1 是 FAQ 且分数 ≥ 0.85，直接返回标准答案，**跳过 LLM 调用**，零推理成本
2. **data_fetcher** — 用户提供了订单号（实体提取命中），先查数据库，再用 LLM 基于真实数据生成回答
3. **llm_agent** — 其余情况，LLM 自主决策，可通过 Tool Calling 调用 `search_orders` / `track_logistics` / `check_refund` / `search_products`，最多 3 轮循环

---

## 🛠️ 开发

### 后端

```bash
# 本地调试（不依赖 Docker）
cd ai-customer-service
uvicorn app.main:app --reload --port 8000

# 运行测试
pytest tests/ -v

# 查看日志
docker compose logs -f app1
```

### 前端

```bash
cd ai-customer-frontend

# 开发（热更新）
npm run dev

# 类型检查
npx tsc --noEmit

# 生产构建
npm run build
```

---

## 📝 环境变量

```env
# AI 服务 (DashScope，兼容 OpenAI API)
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
OPENAI_MODEL=qwen-plus

# Embedding 模型 (本地加载，首次自动下载)
LOCAL_EMBEDDING_MODEL=BAAI/bge-small-zh-v1.5
LOCAL_EMBEDDING_DIR=model

# PostgreSQL
POSTGRES_DSN=postgresql://rag:rag123@postgres:5432/customer_service
DB_POOL_MIN_SIZE=5
DB_POOL_MAX_SIZE=20

# JWT
JWT_SECRET=your-random-secret-here
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=1440

# LangSmith (可选，留空不启用)
LANGCHAIN_API_KEY=
LANGCHAIN_TRACING_V2=false
```

---

## 🚧 后续扩展

- [ ] 会话历史持久化 (Redis)
- [ ] 多模态支持 (图片/语音)
- [ ] 人工客服无缝转接
- [ ] 情感分析 + 用户情绪感知
- [ ] A/B 测试框架
- [ ] 知识库自动更新 (定时重建索引)
- [ ] 多租户隔离

---

## 📄 License

MIT
