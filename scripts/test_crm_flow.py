import os
import sys
"""CRM 闭环测试：线索→转客户→联系人→跟进→交接→商机漏斗。用法：python test_crm_flow.py"""
import json
import time
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def main():
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]
    tag = int(time.time()) % 100000

    # 1. 建线索（Facebook 帖子渠道）
    lead = call(
        "/api/crm/leads",
        "POST",
        {
            "channel": "FB_POST",
            "channel_ref": "Hyundai 发动机件促销",
            "contact_name": f"Ahmed_{tag}",
            "whatsapp": "+966500000001",
            "country": "Saudi Arabia",
            "interest_products": "25100-03011, 22441-03050",
            "owner_name": "李明",
        },
        token,
    )
    leads = call("/api/crm/leads?status=NEW", token=token)
    assert any(x["id"] == lead["id"] for x in leads)
    print(f"lead created: id={lead['id']} channel=FB_POST")

    # 2. 转客户
    conv = call(f"/api/crm/leads/{lead['id']}/convert", "POST", token=token)
    print(f"converted: customer_id={conv['customer_id']} name={conv['name']}")
    leads2 = call("/api/crm/leads", token=token)
    l = next(x for x in leads2 if x["id"] == lead["id"])
    assert l["status"] == "CONVERTED"

    # 3. 联系人 + 跟进
    cid = conv["customer_id"]
    call(f"/api/crm/customers/{cid}/contacts", "POST", {"name": "Ali", "title": "Buyer", "whatsapp": "+966500000002"}, token)
    call(
        f"/api/crm/customers/{cid}/followups",
        "POST",
        {"ftype": "WHATSAPP", "content": "发送报价，等回复", "next_follow_at": "2026-11-20"},
        token,
    )
    d = call(f"/api/crm/customers/{cid}", token=token)
    assert len(d["contacts"]) == 1 and len(d["followups"]) >= 1
    print(f"detail: contacts={len(d['contacts'])} followups={len(d['followups'])}")

    # 4. 客户交接（历史保留）
    r = call(f"/api/crm/customers/{cid}/transfer", "POST", {"owner_name": "王芳"}, token)
    assert r["owner_name"] == "王芳"
    d = call(f"/api/crm/customers/{cid}", token=token)
    assert any("客户交接" in f["content"] for f in d["followups"])
    print("transfer: ok, history kept")

    # 5. 商机漏斗
    ov = call("/api/crm/overview", token=token)
    print(f"overview: funnel={ov['funnel']} leads={ov['lead_stats']}")
    assert ov["funnel"]["inquiry"] > 0

    print("ALL OK - CRM flow passed")


if __name__ == "__main__":
    main()
