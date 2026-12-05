"""Hanpei ERP MCP 服务器（stdio，零依赖）：AI 客户端（Claude/DeepSeek 等）操作 ERP。

权限模型（严格）：
  - 获客相关可写：save_leads（写客户名录）
  - 其余全部只读：查名录/查产品/查订单/查报价/查客户/查库存/信号扫描/文本解析
  - 不提供任何修改订单/报价/财务/库存的写入工具（AI 只能查，不能改）

Claude Desktop / Cherry Studio 配置示例：
{
  "mcpServers": {
    "hanpei-erp": {
      "command": "<项目目录>/backend/.venv/Scripts/python.exe",
      "args": ["<项目目录>/backend/mcp_server.py"]
    }
  }
}
"""
import json
import sys

# MCP 协议要求 UTF-8 stdio（Windows 默认 GBK 会乱码）
sys.stdin.reconfigure(encoding="utf-8")
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# 未设置 DATABASE_URL 时默认使用开发库（生产环境通过环境变量指向 PostgreSQL）
os.environ.setdefault("DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "data", "erp_fresh.db").replace("\\", "/"))

sys.path.insert(0, BASE_DIR)

# 唯一允许写入的工具（获客）；其余工具必须只读
WRITABLE_TOOLS = {"save_leads"}

from app.database import SessionLocal  # noqa: E402
from app.models.crm import Lead  # noqa: E402
from app.models.product import Product, ProductOENumber  # noqa: E402
from app.models.finance import Setting  # noqa: E402
from app.models.customer import Customer  # noqa: E402
from app.models.order import SalesOrder  # noqa: E402
from app.models.quotation import Quotation  # noqa: E402
from app.models.purchase import StockBalance  # noqa: E402
from app.services.signal_scan import scan_texts  # noqa: E402
from app.services.smart_parse import parse_leads_auto  # noqa: E402

PROTOCOL = "2024-11-05"

TOOLS = [
    {
        "name": "capture_text",
        "description": "把任意文本（FB 评论/WhatsApp 群/名片/询盘）解析为客户画像行（不落库，返回预览）",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "原始文本"}},
            "required": ["text"],
        },
    },
    {
        "name": "save_leads",
        "description": "把客户画像行批量存入客户名录（CRM 线索）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "rows": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "contact_name": {"type": "string"},
                            "company": {"type": "string"},
                            "whatsapp": {"type": "string"},
                            "facebook": {"type": "string"},
                            "customer_type": {"type": "string", "enum": ["WHOLESALE", "RETAIL", "REPAIR", "TRADE", "SHOP", "UNKNOWN"]},
                            "country": {"type": "string"},
                            "interest_products": {"type": "string"},
                            "note": {"type": "string"},
                        },
                    },
                }
            },
            "required": ["rows"],
        },
    },
    {
        "name": "list_leads",
        "description": "查询客户名录（可按类型/关键词过滤，如只看批发商）",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_type": {"type": "string"},
                "keyword": {"type": "string"},
            },
        },
    },
    {
        "name": "search_products",
        "description": "按 OE 号/品名查产品（含价格），用于回答客户询价",
        "inputSchema": {
            "type": "object",
            "properties": {"keyword": {"type": "string"}},
            "required": ["keyword"],
        },
    },
    {
        "name": "scan_signals",
        "description": "从公开文本信号中提取潜在客户并按意向评分排序",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "多条信号文本，每行一条"}},
            "required": ["text"],
        },
    },
    {
        "name": "list_orders",
        "description": "【只读】查询销售订单（状态/金额/客户）",
        "inputSchema": {
            "type": "object",
            "properties": {"keyword": {"type": "string", "description": "订单号或客户名"}, "status": {"type": "string"}},
        },
    },
    {
        "name": "list_quotations",
        "description": "【只读】查询报价单",
        "inputSchema": {
            "type": "object",
            "properties": {"keyword": {"type": "string"}},
        },
    },
    {
        "name": "list_customers",
        "description": "【只读】查询客户档案",
        "inputSchema": {
            "type": "object",
            "properties": {"keyword": {"type": "string"}},
        },
    },
    {
        "name": "get_stock",
        "description": "【只读】查询库存（按产品关键词/OE 号）",
        "inputSchema": {
            "type": "object",
            "properties": {"keyword": {"type": "string"}},
            "required": ["keyword"],
        },
    },
    {
        "name": "finance_overview",
        "description": "【只读】财务概览（订单总额/回款/未收）",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _llm_cfg(db):
    def get(k):
        row = db.query(Setting).filter(Setting.key == k).first()
        return (row.value or "").strip() if row else ""

    return {"api_url": get("llm_api_url"), "api_key": get("llm_api_key"), "model": get("llm_model") or "deepseek-chat"}


def call_tool(name: str, args: dict) -> dict:
    db = SessionLocal()
    try:
        if name == "capture_text":
            rows, engine = parse_leads_auto(args.get("text", ""), _llm_cfg(db))
            return {"engine": engine, "rows": rows}
        if name == "save_leads":
            created = 0
            for it in args.get("rows") or []:
                if not (it.get("whatsapp") or it.get("facebook") or it.get("contact_name")):
                    continue
                db.add(
                    Lead(
                        channel="MANUAL",
                        contact_name=it.get("contact_name", ""),
                        company=it.get("company", ""),
                        whatsapp=it.get("whatsapp", ""),
                        facebook=it.get("facebook", ""),
                        country=it.get("country", ""),
                        customer_type=it.get("customer_type", "UNKNOWN"),
                        interest_products=it.get("interest_products", ""),
                        note=it.get("note", ""),
                        owner_name="MCP",
                    )
                )
                created += 1
            db.commit()
            return {"created": created}
        if name == "list_leads":
            q = db.query(Lead)
            if args.get("customer_type"):
                q = q.filter(Lead.customer_type == args["customer_type"])
            if args.get("keyword"):
                like = f"%{args['keyword']}%"
                q = q.filter((Lead.contact_name.ilike(like)) | (Lead.interest_products.ilike(like)) | (Lead.company.ilike(like)))
            rows = q.order_by(Lead.id.desc()).limit(50).all()
            return {
                "rows": [
                    {
                        "contact_name": l.contact_name,
                        "company": l.company,
                        "whatsapp": l.whatsapp,
                        "facebook": l.facebook,
                        "customer_type": l.customer_type,
                        "country": l.country,
                        "interest_products": l.interest_products,
                        "status": l.status,
                    }
                    for l in rows
                ]
            }
        if name == "search_products":
            kw = args.get("keyword", "")
            from app.core.normalize import normalize_oe

            norm = normalize_oe(kw)
            q = db.query(Product).filter(Product.deleted_at.is_(None))
            rows = []
            if norm:
                ids = [x.product_id for x in db.query(ProductOENumber).filter(ProductOENumber.oe_norm.contains(norm)).limit(20)]
                rows = db.query(Product).filter(Product.id.in_(ids)).all() if ids else []
            if not rows:
                like = f"%{kw}%"
                rows = q.filter((Product.name_cn.ilike(like)) | (Product.name_en.ilike(like)) | (Product.code.ilike(like))).limit(10).all()
            return {
                "rows": [
                    {
                        "code": p.code,
                        "name_cn": p.name_cn,
                        "name_en": p.name_en,
                        "price": p.standard_price,
                        "currency": p.currency,
                        "package": p.package_type,
                        "inner_qty": p.inner_qty,
                        "status": p.status,
                    }
                    for p in rows
                ]
            }
        if name == "scan_signals":
            texts = [t for t in args.get("text", "").splitlines() if t.strip()]
            return {"rows": scan_texts(texts, _llm_cfg(db))}
        if name == "list_orders":
            q = db.query(SalesOrder)
            if args.get("status"):
                q = q.filter(SalesOrder.status == args["status"])
            if args.get("keyword"):
                like = f"%{args['keyword']}%"
                q = q.filter((SalesOrder.order_no.ilike(like)) | (SalesOrder.buyer_name.ilike(like)))
            rows = q.order_by(SalesOrder.id.desc()).limit(30).all()
            return {
                "rows": [
                    {"order_no": o.order_no, "buyer_name": o.buyer_name, "currency": o.currency,
                     "total": o.total, "received": o.received_amount, "status": o.status,
                     "owner_name": o.owner_name}
                    for o in rows
                ]
            }
        if name == "list_quotations":
            q = db.query(Quotation)
            if args.get("keyword"):
                like = f"%{args['keyword']}%"
                q = q.filter((Quotation.quote_no.ilike(like)) | (Quotation.buyer_name.ilike(like)))
            rows = q.order_by(Quotation.id.desc()).limit(30).all()
            return {
                "rows": [
                    {"quote_no": s.quote_no, "buyer_name": s.buyer_name, "currency": s.currency,
                     "total": s.total, "status": s.status}
                    for s in rows
                ]
            }
        if name == "list_customers":
            q = db.query(Customer).filter(Customer.deleted_at.is_(None))
            if args.get("keyword"):
                like = f"%{args['keyword']}%"
                q = q.filter((Customer.name.ilike(like)) | (Customer.country.ilike(like)))
            rows = q.order_by(Customer.id.desc()).limit(30).all()
            return {
                "rows": [
                    {"code": c.code, "name": c.name, "country": c.country, "whatsapp": c.whatsapp,
                     "email": c.email, "owner_name": c.owner_name, "credit_limit": c.credit_limit}
                    for c in rows
                ]
            }
        if name == "get_stock":
            kw = args.get("keyword", "")
            like = f"%{kw}%"
            q = (
                db.query(StockBalance)
                .join(Product, StockBalance.product_id == Product.id)
                .filter((Product.name_cn.ilike(like)) | (Product.name_en.ilike(like)) | (Product.code.ilike(like)))
            )
            rows = q.limit(20).all()
            return {
                "rows": [
                    {"code": b.product.code if b.product else "", "name": b.product.name_cn if b.product else "",
                     "warehouse": b.warehouse.name if b.warehouse else "", "qty": b.qty}
                    for b in rows
                ]
            }
        if name == "finance_overview":
            orders = db.query(SalesOrder).all()
            total = sum(o.total or 0 for o in orders)
            received = sum(o.received_amount or 0 for o in orders)
            return {"orders": len(orders), "total": round(total, 2), "received": round(received, 2),
                    "outstanding": round(total - received, 2)}
        return {"error": f"unknown tool {name}"}
    finally:
        db.close()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        method = req.get("method")
        rid = req.get("id")
        if method == "initialize":
            result = {
                "protocolVersion": PROTOCOL,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "hanpei-erp", "version": "1.0.0"},
            }
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            result = {"tools": TOOLS}
        elif method == "tools/call":
            params = req.get("params", {})
            try:
                out = call_tool(params.get("name", ""), params.get("arguments") or {})
                result = {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False)}]}
                if isinstance(out, dict) and "error" in out:
                    result["isError"] = True
            except Exception as e:
                result = {"content": [{"type": "text", "text": f"error: {e}"}], "isError": True}
        elif method == "ping":
            result = {}
        else:
            if rid is None:
                continue
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"method not found: {method}"}}) + "\n")
            sys.stdout.flush()
            continue
        if rid is not None:
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": rid, "result": result}, ensure_ascii=False) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
