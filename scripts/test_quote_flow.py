import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""询报价闭环端到端测试：匹配 -> 报价 -> 发送打点 -> QT PDF。用法：python test_quote_flow.py"""
import json
import os
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
OUT_DIR = os.path.join(ROOT, 'output')


def call(path, method="GET", body=None, token=None, raw=False):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        payload = resp.read()
        return payload if raw else json.loads(payload)


def main():
    login = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})
    token = login["access_token"]
    print("login: ok")

    m = call(
        "/api/quotations/match",
        "POST",
        {
            "lines": [
                {"oe": "25100-03011", "qty": 50},
                {"oe": "2244103050", "qty": 100},
                {"oe": "25212-03980", "qty": 40},
                {"oe": "99999-99999", "qty": 20},
            ]
        },
        token,
    )
    print(f"match: total={m['total']} matched={m['matched']} unmatched={m['unmatched']}")
    assert m["matched"] >= 3

    items = [
        {
            "product_id": r["product_id"],
            "oe_no": r["oe_no"],
            "name_snapshot": r["name_en"] or r["name_cn"],
            "package_snapshot": r["package_type"],
            "unit": r["unit"],
            "qty": r["qty"],
            "unit_price": r["standard_price"],
        }
        for r in m["rows"]
        if r["match_status"] == "MATCHED"
    ]
    q = call(
        "/api/quotations",
        "POST",
        {
            "customer_id": 1,
            "currency": "SAR",
            "trade_terms": "FOB",
            "loading_port": "China, Guangzhou",
            "destination": "Dubai",
            "delivery_days": 45,
            "discount_pct": 2,
            "payment_terms": [
                {"pct": 30, "label": "Deposit"},
                {"pct": 70, "label": "Before shipment"},
            ],
            "bank_account_id": 1,
            "items": items,
        },
        token,
    )
    print(f"quote: {q['quote_no']} buyer={q['buyer_name']} total={q['total']} items={len(q['items'])}")
    assert q["quote_no"].startswith("QT") and q["buyer_name"] == "Alhamdulillah"

    s = call(f"/api/quotations/{q['id']}/send?channel=WHATSAPP", "POST", token=token)
    assert s["status"] == "SENT" and s["sent_at"]
    print(f"sent: {s['status']} {s['sent_channel']}")

    pdf = call(f"/api/quotations/{q['id']}/pdf", token=token, raw=True)
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, f"{q['quote_no']}-flow-test.pdf")
    with open(path, "wb") as f:
        f.write(pdf)
    assert pdf[:5] == b"%PDF-"
    print(f"pdf: {len(pdf)} bytes saved -> {path}")
    print("ALL OK - quotation flow passed")


if __name__ == "__main__":
    main()
