"""客户规则价边界回归：优先级 / 数量阶梯 / 币种 / 有效期 / 停用 / 与历史价共存。"""
import json
import os
import time
import urllib.error
import urllib.request
from urllib.parse import quote_plus

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8018")
PASSWORD = os.environ.get("BOOTSTRAP_PASSWORD", "admin123")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()[:300].decode("utf-8", "ignore")


def main():
    status, login = call("/api/auth/login", "POST", {"username": "admin", "password": PASSWORD})
    assert status == 200, (status, login)
    token = login["access_token"]
    stamp = str(int(time.time() * 1000))[-8:]
    oe = f"RULE-{stamp}-OE"

    def customer(code):
        st, c = call("/api/customers", "POST", {"code": code, "name": f"规则价客户{code}"}, token)
        assert st == 200, (st, c)
        return c["id"]

    cid, other = customer(f"R-{stamp}"), customer(f"O-{stamp}")

    def rule(**kw):
        st, r = call("/api/price-rules", "POST", kw, token)
        assert st == 200, (st, r)
        return r

    def resolve(cid_, qty, currency="USD", oe_no=None):
        st, r = call("/api/price-rules/resolve", "POST", {
            "customer_id": cid_, "oe": oe_no or oe, "qty": qty, "currency": currency,
        }, token)
        assert st == 200, (st, r)
        return r["rule"]

    # 1) 客户专属 + 数量阶梯 + 币种
    r1 = rule(name="专属阶梯价", customer_id=cid, oe=oe, min_qty=10, max_qty=50,
              currency="USD", price=88.8, priority=10)
    assert r1["oe_norm"] == oe.replace("-", ""), r1
    hit = resolve(cid, 20)
    assert hit and hit["price"] == 88.8 and hit["scope"] == "客户专属", hit
    assert resolve(other, 20) is None, "客户专属规则不得套用到其它客户"
    assert resolve(cid, 5) is None, "低于数量下限不应命中"
    assert resolve(cid, 60) is None, "高于数量上限不应命中"
    assert resolve(cid, 20, currency="SAR") is None, "跨币种规则不应命中"

    # 2) 全局规则优先级低于客户专属
    rule(name="全局价", oe=oe, min_qty=10, currency="USD", price=99.9, priority=99)
    assert resolve(cid, 20)["price"] == 88.8, "客户专属必须优先于全局"
    assert resolve(other, 20)["price"] == 99.9, "其它客户应命中全局规则"

    # 3) 停用 / 有效期
    st, off = call(f"/api/price-rules/{r1['id']}/toggle", "POST", {}, token)
    assert st == 200 and off["status"] == "INACTIVE", off
    assert resolve(cid, 20)["price"] == 99.9, "停用后应回落到全局规则"
    rule(name="已过期", customer_id=cid, oe=oe, currency="USD", price=77.7,
         priority=100, valid_to="2020-01-01")
    assert resolve(cid, 20)["price"] == 99.9, "过期规则不得命中"

    # 4) 与历史价共存：price-memory 同时返回 rule，且规则价优先级更高
    call("/api/quotations", "POST", {
        "customer_id": cid, "buyer_name": "规则价客户", "currency": "USD", "valid_days": 30,
        "items": [{"oe_no": oe, "name_snapshot": "规则价件", "qty": 20,
                   "unit_price": 66.6, "unit": "pcs"}],
    }, token)
    st, m = call(f"/api/quotations/price-memory?customer_id={cid}&oe={quote_plus(oe)}&currency=USD&qty=20", token=token)
    assert st == 200, (st, m)
    assert m["last"] and m["last"]["price"] == 66.6, "历史报价仍应返回"
    assert m["rule"] and m["rule"]["price"] == 99.9, m  # 专属已停用，命中全局
    assert m["rule"]["same_currency"] is True, m["rule"]

    # 5) 批量接口按数量阶梯分别返回
    st, batch = call("/api/quotations/price-memory/batch", "POST", {
        "customer_id": cid, "currency": "USD",
        "lines": [{"oe": oe, "qty": 20}, {"oe": oe, "qty": 5}],
    }, token)
    assert st == 200 and len(batch["items"]) == 2, batch
    assert batch["items"][0]["rule"] and batch["items"][0]["rule"]["price"] == 99.9, batch
    assert batch["items"][1]["rule"] is None, "数量下限之外不应命中规则"

    # 6) 删除
    st, rows = call("/api/price-rules", token=token)
    assert st == 200 and len(rows) >= 3, rows
    for r in rows:
        if r["name"] in ("专属阶梯价", "全局价", "已过期"):
            st, _ = call(f"/api/price-rules/{r['id']}", "DELETE", None, token)
            assert st == 200, (st, r)

    print("PASS 客户规则价：专属优先 / 数量阶梯 / 币种 / 停用 / 有效期 / 与历史价共存 / 批量")


if __name__ == "__main__":
    main()
