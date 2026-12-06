"""客户历史价边界回归：>100 张报价不漏、跨币种不自动套用、批量补齐、归一化、5 条上限。

用法：由 scripts/run_all.py 自动调用（单套也可 python test_price_memory_guards.py）。
"""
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
        return exc.code, exc.read()[:400].decode("utf-8", "ignore")


def main():
    status, login = call("/api/auth/login", "POST", {"username": "admin", "password": PASSWORD})
    assert status == 200, f"登录失败 {status}: {login}"
    token = login["access_token"]
    stamp = str(int(time.time() * 1000))[-8:]

    status, cust = call("/api/customers", "POST",
                        {"code": f"PM-{stamp}", "name": f"价格记忆客户{stamp}"}, token)
    assert status == 200, f"建客户失败 {status}: {cust}"
    cid = cust["id"]
    oe = f"PM-{stamp}-OE"

    def new_quote(currency, oe_no, price, qty=2):
        st, q = call("/api/quotations", "POST", {
            "customer_id": cid, "buyer_name": cust["name"], "currency": currency,
            "exchange_rate": 1, "valid_days": 30,
            "items": [{"oe_no": oe_no, "name_snapshot": "价格记忆件", "qty": qty,
                       "unit_price": price, "unit": "pcs"}],
        }, token)
        assert st == 200, f"建报价失败 {st}: {q}"
        return q

    # 最老一张命中目标 OE，且是 EUR；之后 100 张都是其它 OE（旧实现会把它截掉）
    old = new_quote("EUR", oe, 100.0)
    for i in range(100):
        new_quote("USD", f"OTHER-{stamp}-{i:03d}", 1.0)

    st, m = call(f"/api/quotations/price-memory?customer_id={cid}&oe={quote_plus(oe)}&currency=SAR", token=token)
    assert st == 200, f"price-memory {st}: {m}"
    last = m["last"]
    assert last and abs(last["price"] - 100.0) < 1e-6, f"101 张报价后漏查历史价: {m}"
    assert last["quote_no"] == old["quote_no"], last
    assert last["currency"] == "EUR", last
    assert last["same_currency"] is False and last["convertible"] is False, "跨币种必须标记为不可自动套用"
    for key in ("unit", "exchange_rate", "base_price", "qty", "date", "oe_no"):
        assert key in last, f"缺少可比性字段 {key}"

    st, m_same = call(f"/api/quotations/price-memory?customer_id={cid}&oe={quote_plus(oe)}&currency=EUR", token=token)
    assert st == 200 and m_same["last"]["same_currency"] is True, "同币种应可自动套用"

    # OE 归一化互认（去横杠/空格/大小写）
    alt = oe.replace("-", " ")
    st, m_norm = call(f"/api/quotations/price-memory?customer_id={cid}&oe={quote_plus(alt)}", token=token)
    assert st == 200 and m_norm["last"] and m_norm["last"]["price"] == 100.0, m_norm

    # 批量接口：行数一一对应、相同 OE 去重命中、无历史返回 None
    st, batch = call("/api/quotations/price-memory/batch", "POST", {
        "customer_id": cid, "currency": "SAR",
        "lines": [{"oe": oe}, {"oe": f"NOPE-{stamp}"}, {"oe": oe}],
    }, token)
    assert st == 200, f"batch {st}: {batch}"
    assert len(batch["items"]) == 3, batch
    assert batch["items"][0]["last"]["price"] == 100.0, batch
    assert batch["items"][2]["last"]["price"] == 100.0, "相同 OE 去重后仍应命中"
    assert batch["items"][1]["last"] is None, batch

    # history 上限 5 条，且最新价排最前
    for i in range(6):
        new_quote("USD", oe, 10 + i)
    st, m_many = call(f"/api/quotations/price-memory?customer_id={cid}&oe={quote_plus(oe)}", token=token)
    assert st == 200 and len(m_many["history"]) == 5, m_many
    assert m_many["last"]["price"] == 15.0, m_many["last"]

    # 新客户无历史
    st, cust2 = call("/api/customers", "POST",
                     {"code": f"PMN-{stamp}", "name": f"无历史客户{stamp}"}, token)
    assert st == 200, cust2
    st, m_none = call(f"/api/quotations/price-memory?customer_id={cust2['id']}&oe={quote_plus(oe)}", token=token)
    assert st == 200 and m_none["last"] is None, m_none

    print("PASS 客户历史价边界：>100 张不漏 / 跨币种不套用 / 批量 / 归一化 / 5 条上限 / 无历史")


if __name__ == "__main__":
    main()
