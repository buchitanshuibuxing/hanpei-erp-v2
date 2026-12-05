import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""阿语 PDF 实测：混排字段（阿语/中文/英文/数字）→ 生成 → 落盘供目检。用法：python test_arabic_pdf.py"""
import json
import os
import time
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
OUT = os.path.join(ROOT, 'output')


def call(path, method="GET", body=None, token=None, raw=False):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        payload = resp.read()
        return payload if raw else json.loads(payload)


token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
custs = call("/api/customers", token=token)
cust = next((c for c in custs if c["name"] == "WalkThrough Customer"), custs[0])

uid = int(time.time()) % 100000
body = {
    "customer_id": cust["id"],
    "buyer_name": "阿尔努尔汽配有限公司",
    "buyer_name_ar": "شركة النور للقطع غيار",
    "currency": "USD",
    "valid_days": 30,
    "payment_terms": [{"pct": 30, "label": "T/T 30% deposit"}, {"pct": 70, "label": "70% before shipment"}],
    "delivery_days": 35,
    "loading_port": "Tianjin Port",
    "items": [
        {"oe_no": "25100-03011", "name_snapshot": "冷却水泵总成 Water pump", "qty": 120, "unit_price": 18.5, "unit": "pcs"},
        {"oe_no": "22441-03050", "name_snapshot": "مقص هواء أمامي / AC compressor", "qty": 60, "unit_price": 42.0, "unit": "pcs"},
    ],
}
try:
    q = call("/api/quotations", "POST", body, token)
except Exception:
    body.pop("buyer_name_ar")
    q = call("/api/quotations", "POST", body, token)
print("quote:", q["quote_no"], "buyer:", q["buyer_name"])

pdf = call(f"/api/quotations/{q['id']}/pdf?lang=ar", token=token, raw=True)
assert pdf[:5] == b"%PDF-", pdf[:20]
p = os.path.join(OUT, "arabic_test.pdf")
open(p, "wb").write(pdf)
print(f"AR PDF generated: {len(pdf)} bytes ->", p)
print("ALL OK - arabic pdf generated")
