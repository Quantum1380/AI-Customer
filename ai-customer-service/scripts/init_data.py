"""
数据初始化脚本：
  1. 插入示例商品、用户、订单、物流、退款数据
  2. 生成 FAQ embedding 并写入 faq_documents 表

运行方式：
  docker compose exec app python scripts/init_data.py
  或本地：
  POSTGRES_DSN=postgresql://rag:rag123@localhost:5432/customer_service python scripts/init_data.py
"""
import asyncio
import os
import sys
from datetime import date, datetime, timezone

import jieba

# 将项目根目录加入 sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncpg

POSTGRES_DSN = os.getenv("POSTGRES_DSN", "postgresql://rag:rag123@postgres:5432/customer_service")

# ── 示例 FAQ 数据 ──────────────────────────────────────────────────────
FAQ_DATA = [
    {
        "question": "如何查询我的订单状态？",
        "content": "您可以通过以下方式查询订单状态：1. 登录账户后进入「我的订单」页面；2. 在搜索框输入订单号直接查询；3. 联系客服提供订单号查询。订单状态包括：待付款、已付款、处理中、已发货、已送达、已取消。",
        "category": "订单",
    },
    {
        "question": "怎么申请退款？",
        "content": "申请退款步骤：1. 进入「我的订单」找到对应订单；2. 点击「申请退款」按钮；3. 选择退款原因并填写说明；4. 提交申请后1-3个工作日内审核；5. 审核通过后3-5个工作日退回原支付账户。注意：已发货商品需先申请退货。",
        "category": "退款",
    },
    {
        "question": "物流多久能到？配送时效是多少？",
        "content": "配送时效参考：标准快递一般3-5个工作日；次日达服务覆盖主要城市，次日前12点前下单当日发货次日送达；偏远地区可能需要7-10个工作日。节假日期间可能有所延迟。您可以在订单详情页查看预计送达时间。",
        "category": "物流",
    },
    {
        "question": "如何修改收货地址？",
        "content": "订单未发货时，可以修改收货地址：登录账户 → 我的订单 → 选择订单 → 修改地址。已发货订单无法直接修改，请联系客服协助处理，可能产生额外运费。",
        "category": "订单",
    },
    {
        "question": "支持哪些支付方式？",
        "content": "目前支持以下支付方式：支付宝、微信支付、银行卡（借记卡/信用卡）、花呗分期、京东白条。所有支付均通过加密通道处理，保障资金安全。",
        "category": "支付",
    },
    {
        "question": "如何使用优惠券？",
        "content": "使用优惠券步骤：1. 在结算页面找到「优惠券/折扣码」输入框；2. 输入优惠码并点击使用；3. 系统自动计算折扣金额。注意：部分优惠券有使用条件（满减门槛、指定商品、有效期），请查看优惠券说明。",
        "category": "其他",
    },
    {
        "question": "商品质量有问题怎么办？",
        "content": "收到质量有问题的商品，请在签收后48小时内：1. 拍摄商品问题照片/视频；2. 进入订单详情点击「申请售后」；3. 选择「质量问题」并上传凭证；4. 客服审核通过后安排退换货，运费由我们承担。",
        "category": "售后",
    },
    {
        "question": "可以开发票吗？",
        "content": "支持开具电子发票：1. 下单时在「发票信息」处填写抬头（个人/企业）；2. 企业发票需提供税号；3. 发票在订单完成后1-3个工作日内发送至您的注册邮箱；4. 如需纸质发票请联系客服特别申请。",
        "category": "其他",
    },
    {
        "question": "退货需要承担运费吗？",
        "content": "退货运费规则：1. 商品质量问题：运费全额退还；2. 七天无理由退货（非质量问题）：买家承担退货运费；3. 商家发错货：运费全额退还。建议使用顺丰等有保障的快递，避免运输损坏纠纷。",
        "category": "退款",
    },
    {
        "question": "订单已付款但没有收到确认短信怎么办？",
        "content": "付款后通常5-10分钟内收到确认短信。若未收到，请检查：1. 手机是否屏蔽了短信；2. 登录账户查看订单状态是否为「已付款」；3. 若账户显示已付款，说明订单正常，短信可能延迟；4. 若15分钟后仍未收到且账户无记录，请联系客服并提供支付截图。",
        "category": "订单",
    },
]

# ── 示例业务数据 ──────────────────────────────────────────────────────
USERS = [
    ("U-10001", "张伟", "zhangwei@example.com", "13800138001"),
    ("U-10002", "李娜", "lina@example.com", "13900139002"),
    ("U-10003", "王芳", "wangfang@example.com", "13700137003"),
]

PRODUCTS = [
    ("P-20001", "Apple AirPods Pro 2", "主动降噪无线耳机，H2芯片", 1799.00, "数码", 150),
    ("P-20002", "Nike Air Max 270", "运动休闲鞋，透气网面", 899.00, "鞋类", 300),
    ("P-20003", "戴森 V15 吸尘器", "激光探测，高效除尘", 4990.00, "家电", 80),
    ("P-20004", "iPhone 16 手机壳", "MagSafe兼容保护壳", 129.00, "配件", 1000),
    ("P-20005", "咖啡豆 500g", "埃塞俄比亚耶加雪菲，浅烘焙", 128.00, "食品", 500),
]


def tokenize_for_tsvector(text: str) -> str:
    """用 jieba 对中文文本分词，空格拼接，供 PG to_tsvector('simple', ...) 使用。"""
    return " ".join(jieba.cut(text))


def embed_texts(texts: list[str]) -> list[list[float]]:
    """用本地 bge-small-zh-v1.5 模型生成 embedding。"""
    from sentence_transformers import SentenceTransformer
    from pathlib import Path

    model_dir = Path(__file__).resolve().parent.parent / "model" / "bge-small-zh-v1.5"

    # 检查本地是否有模型，没有则自动下载
    config_file = model_dir / "config_sentence_transformers.json"
    if not config_file.exists():
        print(f"本地模型不存在，正在从 ModelScope 下载到 {model_dir}...")
        try:
            from modelscope import snapshot_download
        except ImportError:
            raise ImportError("modelscope 未安装，请执行: pip install modelscope")
        model_dir.mkdir(parents=True, exist_ok=True)
        snapshot_download(
            "BAAI/bge-small-zh-v1.5",
            cache_dir=str(model_dir.parent),
            local_dir=str(model_dir),
        )
        print("模型下载完成")

    model = SentenceTransformer(str(model_dir))
    embeddings = model.encode(
        texts,
        normalize_embeddings=True,
        show_progress_bar=True,
        batch_size=8,
    )
    return [e.tolist() for e in embeddings]


async def main():
    print("连接数据库...")
    conn = await asyncpg.connect(POSTGRES_DSN)

    try:
        # ── 插入用户 ──────────────────────────────────────────────
        print("插入用户数据...")
        for uid, name, email, phone in USERS:
            await conn.execute(
                """
                INSERT INTO users (id, name, email, phone)
                VALUES ($1, $2, $3, $4)
                ON CONFLICT (id) DO NOTHING
                """,
                uid, name, email, phone,
            )

        # ── 插入商品（含 embedding + BM25 索引）───────────────────
        print("插入商品数据...")
        product_names = [f"{name} {desc}" for _, name, desc, _, _, _ in PRODUCTS]
        print(f"  生成 {len(product_names)} 个商品 embedding...")
        product_embeddings = embed_texts(product_names)
        for (pid, name, desc, price, cat, stock), embedding in zip(PRODUCTS, product_embeddings):
            search_text = tokenize_for_tsvector(f"{name} {desc}")
            vec_str = "[" + ",".join(str(x) for x in embedding) + "]"
            await conn.execute(
                """
                INSERT INTO products (id, name, description, price, category, stock, embedding, search_text, search_vector)
                VALUES ($1, $2, $3, $4, $5, $6, $7::vector, $8, to_tsvector('simple', $8))
                ON CONFLICT (id) DO NOTHING
                """,
                pid, name, desc, price, cat, stock, vec_str, search_text,
            )

        # ── 插入订单 ──────────────────────────────────────────────
        print("插入订单数据...")
        orders = [
            ("ORD-20240601-001", "U-10001", "shipped", 1799.00, "北京市朝阳区XX街道1号"),
            ("ORD-20240602-002", "U-10001", "delivered", 899.00, "北京市朝阳区XX街道1号"),
            ("ORD-20240603-003", "U-10002", "processing", 4990.00, "上海市浦东新区XX路88号"),
            ("ORD-20240604-004", "U-10003", "pending", 128.00, "广州市天河区XX大道22号"),
            ("ORD-20240604-005", "U-10002", "refunded", 129.00, "上海市浦东新区XX路88号"),
        ]
        for oid, uid, status, amount, addr in orders:
            await conn.execute(
                """
                INSERT INTO orders (id, user_id, status, total_amount, address)
                VALUES ($1, $2, $3, $4, $5)
                ON CONFLICT (id) DO NOTHING
                """,
                oid, uid, status, amount, addr,
            )

        # ── 插入订单明细 ──────────────────────────────────────────
        items = [
            ("ORD-20240601-001", "P-20001", 1, 1799.00),
            ("ORD-20240602-002", "P-20002", 1, 899.00),
            ("ORD-20240603-003", "P-20003", 1, 4990.00),
            ("ORD-20240604-004", "P-20005", 1, 128.00),
            ("ORD-20240604-005", "P-20004", 1, 129.00),
        ]
        for oid, pid, qty, price in items:
            await conn.execute(
                """
                INSERT INTO order_items (order_id, product_id, quantity, unit_price)
                SELECT $1::varchar, $2::varchar, $3::int, $4::numeric
                WHERE NOT EXISTS (
                    SELECT 1 FROM order_items WHERE order_id=$1 AND product_id=$2
                )
                """,
                oid, pid, qty, price,
            )

        # ── 插入物流 ──────────────────────────────────────────────
        print("插入物流数据...")
        await conn.execute(
            """
            INSERT INTO logistics
                (order_id, tracking_number, carrier, status, current_location, estimated_delivery)
            VALUES ($1, $2, $3, $4, $5, $6)
            ON CONFLICT DO NOTHING
            """,
            "ORD-20240601-001", "SF1234567890", "顺丰速运",
            "in_transit", "北京分拨中心", date(2024, 6, 5),
        )

        # ── 插入收货地址 ──────────────────────────────────────────
        print("插入收货地址数据...")
        addresses = [
            ("U-10001", "张伟", "13800138001", "北京市", "北京市", "朝阳区", "XX街道1号101室", True),
            ("U-10001", "张伟", "13800138001", "北京市", "北京市", "海淀区", "YY路2号公司", False),
            ("U-10002", "李娜", "13900139002", "上海市", "上海市", "浦东新区", "XX路88号1201室", True),
            ("U-10003", "王芳", "13700137003", "广东省", "广州市", "天河区", "XX大道22号", True),
        ]
        for uid, name, phone, prov, city, dist, detail, is_def in addresses:
            await conn.execute(
                """
                INSERT INTO addresses (user_id, name, phone, province, city, district, detail, is_default)
                VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                ON CONFLICT DO NOTHING
                """,
                uid, name, phone, prov, city, dist, detail, is_def,
            )

        # ── 插入退款 ──────────────────────────────────────────────
        print("插入退款数据...")
        await conn.execute(
            """
            INSERT INTO refunds (order_id, status, amount, reason, processed_at)
            VALUES ($1, $2, $3, $4, $5)
            ON CONFLICT DO NOTHING
            """,
            "ORD-20240604-005", "completed", 129.00, "商品与描述不符",
            datetime(2024, 6, 5, 10, 0, 0, tzinfo=timezone.utc),
        )

        # ── 生成 FAQ embedding（本地模型）────────────────────────
        print(f"生成 {len(FAQ_DATA)} 条 FAQ embedding（本地 bge-small-zh-v1.5）...")
        questions = [f["question"] for f in FAQ_DATA]
        embeddings = embed_texts(questions)

        for faq, embedding in zip(FAQ_DATA, embeddings):
            vec_str = "[" + ",".join(str(x) for x in embedding) + "]"
            search_text = tokenize_for_tsvector(f"{faq['question']} {faq['content']}")
            await conn.execute(
                """
                INSERT INTO faq_documents (question, content, category, embedding, search_text, search_vector)
                VALUES ($1, $2, $3, $4::vector, $5, to_tsvector('simple', $5))
                ON CONFLICT DO NOTHING
                """,
                faq["question"], faq["content"], faq["category"], vec_str, search_text,
            )
        print("FAQ embedding 写入完成")

        print("\n数据初始化完成！")
        print(f"  用户: {len(USERS)} 条")
        print(f"  商品: {len(PRODUCTS)} 条")
        print(f"  订单: {len(orders)} 条")
        print(f"  FAQ:  {len(FAQ_DATA)} 条")

    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(main())
