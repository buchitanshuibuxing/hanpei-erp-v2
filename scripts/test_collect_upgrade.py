import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""获客升级测试（P0/P1/P2）：WhatsApp 导出解析、Maps CSV 导入、信号监听评分、LLM 回退。用法：python test_collect_upgrade.py"""
import json
import time
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
OUT = os.path.join(ROOT, 'output')


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def upload(path, file_path, token, filename, content_type="text/plain"):
    boundary = "----upB"
    with open(file_path, "rb") as f:
        fb = f.read()
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{filename}\"\r\nContent-Type: {content_type}\r\n\r\n".encode(),
        fb,
        f"\r\n--{boundary}--\r\n".encode(),
    ]
    req = urllib.request.Request(BASE + path, data=b"".join(parts), method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main():
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
    tag = int(time.time()) % 100000

    # 1. WhatsApp 导出解析（按发送人聚合）
    chat = """[23/11/2026, 10:15:22] Mohammed: Hi, looking for water pump wholesale
[23/11/2026, 10:16:01] Mohammed: my number +966 50 123 4567
[23/11/2026, 10:20:44] Ali: we need brake pads and filters, +971501112223
[23/11/2026, 10:21:00] Ali: facebook.com/ali.parts
"""
    p1 = rf"{OUT}\wa_test.txt"
    with open(p1, "w", encoding="utf-8") as f:
        f.write(chat)
    r = upload("/api/growth/whatsapp-import", p1, token, "chat.txt")
    rows = r["rows"]
    print(f"whatsapp import: {len(rows)} senders -> {[(x['contact_name'], x['whatsapp'], x['customer_type']) for x in rows]}")
    assert len(rows) == 2
    mo = next(x for x in rows if x["contact_name"] == "Mohammed")
    assert "966" in mo["whatsapp"] and mo["customer_type"] == "WHOLESALE"
    assert "pump" in mo["interest_products"].lower() or "泵" in mo["interest_products"]
    ali = next(x for x in rows if x["contact_name"] == "Ali")
    assert ali["facebook"] and "971" in ali["whatsapp"]

    # 2. Maps CSV 导入（gosom/google-maps-scraper 输出格式）
    p2 = rf"{OUT}\maps_test.csv"
    with open(p2, "w", encoding="utf-8") as f:
        f.write("name,phone,website,address,category\n")
        f.write(f"Al-Faisal Auto Parts Wholesale,+966 55 000 1111,https://alfaisal.example,Riyadh,wholesale auto parts\n")
        f.write(f"Quick Fix Garage,+965 9999 2222,,Kuwait City,car repair\n")
    r = upload("/api/growth/maps-import", p2, token, "maps.csv")
    assert len(r["rows"]) == 2
    assert r["rows"][0]["customer_type"] == "WHOLESALE" and "966" in r["rows"][0]["whatsapp"]
    print(f"maps csv import: {len(r['rows'])} rows ok")

    # 3. 信号监听评分（意向强的分高）
    text = f"""Looking for a reliable water pump supplier, need wholesale prices please +966 50 555 6666
Just visited the auto fair today
Who can quote brake discs bulk? whatsapp +971500001111
"""
    r = call("/api/growth/signals/scan", "POST", {"text": text}, token)
    rows = r["rows"]
    print(f"signals: scanned={r['scanned']} hits={len(rows)} scores={[x['score'] for x in rows]}")
    assert len(rows) == 2
    assert rows[0]["score"] >= rows[1]["score"], "按意向分降序"
    assert rows[0]["score"] >= 40, "含询价词+号码应高分"

    # 4. 未配 LLM 时回退规则引擎
    r = call("/api/growth/smart-parse", "POST", {"text": f"Ahmed +964 770 111 2233 need filters"}, token)
    assert r["engine"] == "regex" and len(r["rows"]) == 1
    print("llm fallback to regex: ok")

    print("ALL OK - collect upgrade flow passed")


if __name__ == "__main__":
    main()
