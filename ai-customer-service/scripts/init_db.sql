-- ─────────────────────────────────────────────────────────────────────
-- 初始化数据库 schema
-- 启用 pgvector 扩展，创建业务表和FAQ向量表
-- ─────────────────────────────────────────────────────────────────────

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ── 用户表 ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS users (
    id          VARCHAR(64) PRIMARY KEY,        -- e.g. U-10001
    name        VARCHAR(128) NOT NULL,
    email       VARCHAR(256) UNIQUE NOT NULL,
    phone       VARCHAR(32),
    password_hash TEXT,                         -- PBKDF2-SHA256 hashed password
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ── 商品表 ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS products (
    id          VARCHAR(64) PRIMARY KEY,        -- e.g. P-10001
    name        VARCHAR(256) NOT NULL,
    description TEXT,
    price       NUMERIC(12, 2) NOT NULL,
    category    VARCHAR(128),
    stock       INTEGER NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- Dense 向量检索（bge-small-zh-v1.5, 512维）
    embedding   vector(512),
    -- BM25 全文检索（jieba 分词后写入 search_text，search_vector 为 PG 全文索引列）
    search_text   TEXT,
    search_vector tsvector
);
CREATE INDEX IF NOT EXISTS idx_products_search ON products USING GIN (search_vector);
-- 商品向量检索 HNSW 索引（与 FAQ 使用相同参数）
CREATE INDEX IF NOT EXISTS idx_products_hnsw
    ON products
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- ── 订单表 ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS orders (
    id           VARCHAR(64) PRIMARY KEY,       -- e.g. ORD-20240101-001
    user_id      VARCHAR(64) NOT NULL REFERENCES users(id),
    status       VARCHAR(32) NOT NULL DEFAULT 'pending',
    -- status: pending | paid | processing | shipped | delivered | cancelled | refunded
    total_amount NUMERIC(12, 2) NOT NULL,
    address      TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_orders_user_id    ON orders(user_id);
CREATE INDEX IF NOT EXISTS idx_orders_status     ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_created_at ON orders(created_at DESC);

-- ── 订单明细表 ────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS order_items (
    id          SERIAL PRIMARY KEY,
    order_id    VARCHAR(64) NOT NULL REFERENCES orders(id),
    product_id  VARCHAR(64) NOT NULL REFERENCES products(id),
    quantity    INTEGER NOT NULL,
    unit_price  NUMERIC(12, 2) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_order_items_order_id ON order_items(order_id);

-- ── 物流表 ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS logistics (
    id                  SERIAL PRIMARY KEY,
    order_id            VARCHAR(64) NOT NULL REFERENCES orders(id),
    tracking_number     VARCHAR(128),
    carrier             VARCHAR(64),           -- 顺丰/圆通/京东物流 等
    status              VARCHAR(64),           -- in_transit | delivered | exception
    current_location    VARCHAR(256),
    estimated_delivery  DATE,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_logistics_order_id ON logistics(order_id);

-- ── 收货地址表 ────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS addresses (
    id          SERIAL PRIMARY KEY,
    user_id     VARCHAR(64) NOT NULL REFERENCES users(id),
    name        VARCHAR(64) NOT NULL,
    phone       VARCHAR(32) NOT NULL,
    province    VARCHAR(64) NOT NULL,
    city        VARCHAR(64) NOT NULL,
    district    VARCHAR(64) NOT NULL,
    detail      TEXT NOT NULL,
    is_default  BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_addresses_user_id ON addresses(user_id);

-- ── 退款表 ────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS refunds (
    id           SERIAL PRIMARY KEY,
    order_id     VARCHAR(64) NOT NULL REFERENCES orders(id),
    status       VARCHAR(32) NOT NULL DEFAULT 'pending',
    -- status: pending | approved | rejected | completed
    amount       NUMERIC(12, 2) NOT NULL,
    reason       TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_refunds_order_id ON refunds(order_id);

-- ── FAQ 文档表（含 pgvector 向量列）────────────────────────────────────
-- bge-small-zh-v1.5 输出维度 512
CREATE TABLE IF NOT EXISTS faq_documents (
    id          SERIAL PRIMARY KEY,
    question    TEXT NOT NULL,
    content     TEXT NOT NULL,               -- 完整答案文本
    category    VARCHAR(64),                 -- 订单/物流/退款/商品/其他
    embedding   vector(512),                 -- bge-small-zh-v1.5 (512维)
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    -- BM25 全文检索（jieba 分词后写入 search_text，search_vector 为 PG 全文索引列）
    search_text   TEXT,
    search_vector tsvector
);

-- HNSW 索引：适合高并发向量检索，构建慢但查询快
-- m=16 ef_construction=64 是推荐的平衡参数
CREATE INDEX IF NOT EXISTS idx_faq_hnsw
    ON faq_documents
    USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- 分类过滤索引
CREATE INDEX IF NOT EXISTS idx_faq_category ON faq_documents(category);

-- BM25 全文检索索引
CREATE INDEX IF NOT EXISTS idx_faq_search ON faq_documents USING GIN (search_vector);

-- ── 对话消息表（会话记忆）────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS conversation_messages (
    id          SERIAL PRIMARY KEY,
    session_id  VARCHAR(64) NOT NULL,
    role        VARCHAR(16) NOT NULL,   -- 'user' | 'assistant'
    content     TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_conv_session ON conversation_messages(session_id, created_at);
