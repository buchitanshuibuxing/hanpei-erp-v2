import os
import sys
import json
import urllib.error
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
req = urllib.request.Request(
    BASE + "/api/auth/login", data=json.dumps({"username": "admin", "password": "admin123"}).encode(), method="POST"
)
req.add_header("Content-Type", "application/json")
token = json.loads(urllib.request.urlopen(req).read())["access_token"]

body = {
    "customer_id": 1,
    "buyer_name": "x",
    "currency": "USD",
    "valid_days": 30,
    "items": [{"oe_no": "11111-11111", "name_snapshot": "t", "qty": 1, "unit_price": 1, "unit": "pcs"}],
}
req = urllib.request.Request(BASE + "/api/quotations", data=json.dumps(body).encode(), method="POST")
req.add_header("Content-Type", "application/json")
req.add_header("Authorization", f"Bearer {token}")
try:
    print(urllib.request.urlopen(req).status)
except urllib.error.HTTPError as e:
    print("STATUS", e.code)
    print(e.read().decode("utf-8")[:600])
