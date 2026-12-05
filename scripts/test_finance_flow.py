import os
import sys
"""财务与系统闭环测试：付款审批流 / 对账 / 利润 / 提成 / 用户 / 参数。用法：python test_finance_flow.py"""
import json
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

    # 1. 小额付款单：免审批直接已批准
    b1 = call(
        "/api/finance/bills",
        "POST",
        {"bill_type": "EXPENSE", "payee": "顺丰", "amount": 300, "purpose": "快递费"},
        token,
    )
    print(f"bill small: {b1['bill_no']} status={b1['status']} need_approve={b1['need_approve']}")
    assert b1["status"] == "APPROVED" and not b1["need_approve"]

    # 2. 大额付款单：需审批 -> 批准 -> 付款
    b2 = call(
        "/api/finance/bills",
        "POST",
        {"bill_type": "PURCHASE", "payee": "广州华配制造厂", "amount": 12000, "ref_no": "PO-TEST", "purpose": "货款"},
        token,
    )
    print(f"bill big: {b2['bill_no']} status={b2['status']} need_approve={b2['need_approve']}")
    assert b2["status"] == "PENDING" and b2["need_approve"]
    r = call(f"/api/finance/bills/{b2['id']}/approve", "POST", {"action": "approve"}, token)
    assert r["status"] == "APPROVED"
    r = call(f"/api/finance/bills/{b2['id']}/pay", "POST", token=token)
    assert r["status"] == "PAID"
    print("approve+pay: ok")

    # 3. 对账三种
    cust = call("/api/finance/reconcile?type=customer", token=token)
    sup = call("/api/finance/reconcile?type=supplier", token=token)
    fwd = call("/api/finance/reconcile?type=forwarder", token=token)
    print(f"reconcile: customer={len(cust)} supplier={len(sup)} forwarder={len(fwd)}")
    assert cust and sup

    # 4. 利润 + 提成
    profits = call("/api/finance/profits", token=token)
    comm = call("/api/finance/commissions", token=token)
    print(f"profits: {len(profits)} rows | commission rate={comm['rate']} total={comm['total']}")
    assert comm["rate"] == 0.015

    # 5. 参数可改（提成比例）-> 提成跟着变
    call("/api/system/settings", "POST", {"commission_rate": "0.02"}, token)
    comm2 = call("/api/finance/commissions", token=token)
    print(f"commission after rate change: rate={comm2['rate']}")
    assert comm2["rate"] == 0.02
    call("/api/system/settings", "POST", {"commission_rate": "0.015"}, token)

    # 6. 用户管理（用户名带时间戳，测试可重复运行）
    import time

    uname = f"test_sales_{int(time.time()) % 100000}"
    u = call("/api/system/users", "POST", {"username": uname, "name": "测试业务", "role": "业务员"}, token)
    print(f"user created: {u['username']}")
    users = call("/api/system/users", token=token)
    assert any(x["username"] == uname for x in users)
    call(f"/api/system/users/{u['id']}/toggle", "POST", token=token)
    users = call("/api/system/users", token=token)
    tu = next(x for x in users if x["username"] == uname)
    assert tu["status"] == "DISABLED"
    print("user toggle: ok")

    # 7. 操作日志与通知
    audit_rows = call("/api/system/audit", token=token)
    assert len(audit_rows) > 0
    r = call("/api/system/test-notify", "POST", token=token)
    notes = call("/api/system/notifications", token=token)
    assert len(notes) > 0
    print(f"audit: {len(audit_rows)} rows | notify ok feishu_configured={r['feishu_configured']}")

    # 8. 成本脱敏：业务员看不到成本/利润
    import time as _t

    uname2 = f"sales_mask_{int(_t.time()) % 100000}"
    call("/api/system/users", "POST", {"username": uname2, "password": "pw123", "name": "脱敏测试", "role": "业务员"}, token)
    t2 = call("/api/auth/login", "POST", {"username": uname2, "password": "pw123"})["access_token"]
    profits2 = call("/api/finance/profits", token=t2)
    assert all(row["cost"] is None for row in profits2), "业务员应看不到成本"
    bals2 = call("/api/stock/balances", token=t2)
    assert all(b["avg_cost"] is None for b in bals2), "业务员应看不到库存成本"
    print("cost masking: ok (业务员 cost=None)")

    print("ALL OK - finance & system flow passed")


if __name__ == "__main__":
    main()
