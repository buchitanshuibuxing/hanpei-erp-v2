"""智能解析采集：任意文本（FB 评论/群消息/签名/名片）→ 自动拆解客户画像。"""
import re

PHONE_RE = re.compile(r"(?<!\d)(\+?\d[\d\-\s()]{7,15}\d)(?!\d)")
FB_RE = re.compile(r"(?:https?://)?(?:www\.)?(?:facebook\.com|fb\.com|m\.me|instagram\.com)/([A-Za-z0-9_.\-]+)", re.I)
# 智能解析专用：OE 必须带分隔符且左段 ≥5 位（25100-03011 型），避免把电话片段误当 OE
OE_RE = re.compile(r"(?<![0-9A-Z])(\d{5,6}[-_ ][0-9A-Z]{3,7})(?![0-9A-Z])")

WHOLESALE_KW = ["wholesale", "wholesaler", "distributor", "dealer", "supplier", "trading", "importer", "exporter", "est", "llc", "ltd", "tr.co", "批发", "经销商", "总代理", "贸易"]
RETAIL_KW = ["retail", "retailer", "shop", "store", "garage", "repair", "workshop", "mechanic", "维修", "门店", "零售", "修理"]
CATEGORY_KW = [
    ("water pump", "水泵"), ("oil pump", "油泵"), ("fuel pump", "汽油泵"), ("brake", "刹车"), ("filter", "滤清器"),
    ("gasket", "垫片"), ("bearing", "轴承"), ("clutch", "离合器"), ("radiator", "散热器"), ("alternator", "发电机"),
    ("starter", "起动机"), ("spark plug", "火花塞"), ("ignition", "点火"), ("suspension", "悬挂"), ("shock", "减震"),
    ("steering", "转向"), ("belt", "皮带"), ("hose", "水管"), ("turbo", "涡轮"), ("injector", "喷油嘴"),
    ("pump", "泵"), ("pad", "刹车片"), ("disc", "刹车盘"), ("rotor", "刹车盘"), ("lamp", "车灯"), ("mirror", "后视镜"),
    ("水泵", "水泵"), ("刹车", "刹车"), ("滤清", "滤清器"), ("垫片", "垫片"), ("轴承", "轴承"), ("离合", "离合器"),
]
DIAL_CODES = [
    ("+966", "Saudi Arabia"), ("+971", "UAE"), ("+974", "Qatar"), ("+973", "Bahrain"), ("+965", "Kuwait"),
    ("+968", "Oman"), ("+962", "Jordan"), ("+961", "Lebanon"), ("+964", "Iraq"), ("+970", "Palestine"),
    ("+20", "Egypt"), ("+90", "Turkey"), ("+92", "Pakistan"), ("+91", "India"), ("+86", "China"),
    ("+967", "Yemen"), ("+212", "Morocco"), ("+213", "Algeria"), ("+216", "Tunisia"), ("+249", "Sudan"),
]
NAME_PREFIX_RE = re.compile(r"^(?:name|联系人|名字|客户)?\s*[:：]?\s*([A-Za-z\u4e00-\u9fa5][A-Za-z\u4e00-\u9fa5 .'\-]{1,30})\s*[,，:：|]?\s*(?=\+?\d|facebook|fb|whatsapp|$)", re.I)
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]")


def _clean(s: str) -> str:
    return EMOJI_RE.sub("", s).strip(" ,，:：|·-")


def _guess_country(phone: str) -> str:
    p = phone.strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    for code, country in DIAL_CODES:
        if p.startswith(code):
            return country
    return ""


def _pick_categories(text: str) -> list[str]:
    t = text.lower()
    seen = []
    for kw, cn in CATEGORY_KW:
        if kw in t and cn not in seen:
            seen.append(cn)
    return seen


def parse_leads_from_text(text: str) -> list[dict]:
    """把任意文本拆成客户画像行（姓名/WhatsApp/Facebook/类型/国家/意向产品）。"""
    rows = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        # OE 号优先提取（业务以 OE 为准，避免 OE 被当电话号码）
        oes = OE_RE.findall(line)
        rest = line
        for oe in oes:
            rest = rest.replace(oe, " ")
        phones = [p.strip() for p in PHONE_RE.findall(rest)]
        fb = FB_RE.search(line)
        if not phones and not fb:
            continue  # 没有联系方式的行不建档
        low = line.lower()
        if any(k in low for k in WHOLESALE_KW):
            ctype = "WHOLESALE"
        elif any(k in low for k in RETAIL_KW):
            ctype = "RETAIL"
        else:
            ctype = "UNKNOWN"
        # 姓名/公司：联系方式之前的文字
        head = line
        for p in phones:
            head = head.replace(p, " ")
        if fb:
            head = head.replace(fb.group(0), " ")
        head = _clean(re.sub(r"[0-9+\-()]{4,}", " ", head))
        name_m = NAME_PREFIX_RE.match(head)
        name = _clean(name_m.group(1) if name_m else head.split(",")[0])
        name = _clean(re.sub(r"^(?:name|联系人|名字|客户)\s*[:：]\s*", "", name, flags=re.I))
        name = _clean(re.sub(r"\s+(?:interested in|need|needs|want|wants|require|requires|looking for)\b.*$", "", name, flags=re.I))[:48]
        company = name if any(s in name.lower() for s in (" co", "llc", "ltd", "est", "trading", "company", "store", "parts")) else ""
        # 意向产品：OE（已提取）+ 品类词
        cats = _pick_categories(line)
        interest = ", ".join(dict.fromkeys(oes + cats))[:200]
        rows.append(
            {
                "contact_name": name,
                "company": company,
                "whatsapp": phones[0] if phones else "",
                "phone": phones[1] if len(phones) > 1 else "",
                "facebook": (fb.group(0) if fb else ""),
                "customer_type": ctype,
                "country": _guess_country(phones[0]) if phones else "",
                "interest_products": interest,
                "note": line[:200],
                "channel": "MANUAL",
            }
        )
    # 按联系方式去重
    seen = set()
    out = []
    for r in rows:
        key = r["whatsapp"].replace(" ", "") or r["facebook"] or r["contact_name"]
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


# ---------------- LLM 语义抽取（可选增强：识别阿拉伯语/名片/杂乱文本） ----------------
def llm_extract(text: str, api_url: str, api_key: str, model: str = "deepseek-chat") -> list[dict]:
    """调用任意 OpenAI 兼容 API 做语义抽取；失败抛 RuntimeError。"""
    import json as _json
    import urllib.request

    prompt = (
        "你是外贸获客助手。从下面杂乱文本（可能是阿拉伯语/英语/中文的评论、聊天、名片）中提取潜在客户。"
        "输出 JSON 数组，每项字段：contact_name, company, whatsapp, facebook, customer_type"
        "（WHOLESALE/RETAIL/REPAIR/TRADE/SHOP/UNKNOWN）, country, interest_products, note。"
        "只输出 JSON，不要解释。文本：\n\n" + text[:6000]
    )
    payload = _json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
    }).encode()
    req = urllib.request.Request(
        api_url.rstrip("/") + "/chat/completions",
        data=payload,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        content = _json.loads(resp.read())["choices"][0]["message"]["content"]
    m = re.search(r"\[.*\]", content, re.S)
    if not m:
        raise RuntimeError("LLM 返回格式异常")
    items = _json.loads(m.group(0))
    rows = []
    for it in items:
        if not isinstance(it, dict):
            continue
        if not (it.get("whatsapp") or it.get("facebook") or it.get("contact_name")):
            continue
        rows.append({
            "contact_name": str(it.get("contact_name", ""))[:48],
            "company": str(it.get("company", ""))[:100],
            "whatsapp": str(it.get("whatsapp", "")),
            "phone": "",
            "facebook": str(it.get("facebook", "")),
            "customer_type": it.get("customer_type", "UNKNOWN") if it.get("customer_type") in ("WHOLESALE", "RETAIL", "REPAIR", "TRADE", "SHOP", "UNKNOWN") else "UNKNOWN",
            "country": str(it.get("country", "")),
            "interest_products": str(it.get("interest_products", ""))[:200],
            "note": str(it.get("note", ""))[:200],
            "channel": "MANUAL",
        })
    return rows


def parse_leads_auto(text: str, llm_cfg: dict | None = None) -> tuple[list[dict], str]:
    """智能解析总入口：配置了 LLM 走语义抽取（失败回退正则），否则纯正则。返回 (rows, engine)。"""
    if llm_cfg and llm_cfg.get("api_url") and llm_cfg.get("api_key"):
        try:
            rows = llm_extract(text, llm_cfg["api_url"], llm_cfg["api_key"], llm_cfg.get("model", "deepseek-chat"))
            return rows, "llm"
        except Exception:
            pass  # LLM 失败不阻断，回退正则
    return parse_leads_from_text(text), "regex"
