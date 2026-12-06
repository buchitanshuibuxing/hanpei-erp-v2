"""单证模板配置化回归：默认版式不变、自定义配置生效、用完恢复出厂值。"""
import io
import json
import os
import time
import urllib.error
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8018")
PASSWORD = os.environ.get("BOOTSTRAP_PASSWORD", "admin123")

# 与 backend/app/services/company.py 的 DOC_TEMPLATE_DEFAULTS 保持一致
DEFAULTS = {
    "company_address": "",
    "company_website": "",
    "doc_quote_title": "QUOTATION",
    "doc_quote_subtitle": "PROFORMA INVOICE",
    "doc_payment_default": "100% Before shipment",
    "doc_footer_note_en": "This quotation is valid until {valid_until}. Prices are subject to change after the expiry date.",
    "doc_footer_note_ar": "الأسعار بالريال السعودي ما لم يُذكر خلاف ذلك · الأسعار قابلة للتغيير بعد انتهاء الصلاحية",
    "doc_terms_default": "T/T 30% deposit, 70% before shipment",
    "doc_pl_footer_note": "This packing list is generated from shipment data. Please report any discrepancy within 7 days after receipt.",
}


def call(path, method="GET", body=None, token=None, raw=False):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            payload = resp.read()
            return resp.status, payload if raw else json.loads(payload or b"{}")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read()[:300].decode("utf-8", "ignore")


def pdf_text(payload):
    from pypdf import PdfReader

    return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(payload)).pages)


def main():
    status, login = call("/api/auth/login", "POST", {"username": "admin", "password": PASSWORD})
    assert status == 200, (status, login)
    token = login["access_token"]
    stamp = str(int(time.time() * 1000))[-8:]

    st, cust = call("/api/customers", "POST",
                    {"code": f"DOC-{stamp}", "name": f"模板客户{stamp}"}, token)
    assert st == 200, (st, cust)
    st, quote = call("/api/quotations", "POST", {
        "customer_id": cust["id"], "buyer_name": cust["name"], "currency": "USD",
        "valid_days": 30,
        "items": [{"oe_no": f"DOC-{stamp}", "name_snapshot": "模板测试件",
                   "qty": 2, "unit_price": 12.5, "unit": "pcs"}],
    }, token)
    assert st == 200, (st, quote)
    qid = quote["id"]

    try:
        st, payload = call(f"/api/quotations/{qid}/pdf", token=token, raw=True)
        assert st == 200 and payload[:4] == b"%PDF", (st, payload[:40])
        before = pdf_text(payload)
        assert "QUOTATION" in before, "默认标题应保持 QUOTATION"
        assert "Prices are subject to change after the expiry date" in before, "默认页脚应保持不变"

        custom = dict(DEFAULTS)
        custom.update({
            "company_address": "CUSTOM ADDRESS MARKER 42",
            "company_website": "custom.example.com",
            "doc_quote_title": "CUSTOM QUOTATION 42",
            "doc_quote_subtitle": "CUSTOM SUBTITLE 42",
            "doc_footer_note_en": "CUSTOM FOOTER MARKER 42 valid until {valid_until}",
        })
        st, _ = call("/api/system/settings", "POST", custom, token)
        assert st == 200, st

        st, payload = call(f"/api/quotations/{qid}/pdf", token=token, raw=True)
        assert st == 200, st
        after = pdf_text(payload)
        for marker in ("CUSTOM QUOTATION 42", "CUSTOM SUBTITLE 42",
                       "CUSTOM ADDRESS MARKER 42", "custom.example.com",
                       "CUSTOM FOOTER MARKER 42"):
            assert marker in after, f"模板配置未生效：{marker}\n{after[:600]}"
        assert "Prices are subject to change after the expiry date" not in after, "自定义页脚应替换默认页脚"
    finally:
        st, _ = call("/api/system/settings", "POST", DEFAULTS, token)
        assert st == 200, f"恢复默认模板失败 {st}"

    st, payload = call(f"/api/quotations/{qid}/pdf", token=token, raw=True)
    assert st == 200 and "QUOTATION" in pdf_text(payload), "恢复后应回到出厂版式"
    print("PASS 单证模板配置：默认版式等价 / 抬头·标题·页脚可配置 / 用完恢复")


if __name__ == "__main__":
    main()
