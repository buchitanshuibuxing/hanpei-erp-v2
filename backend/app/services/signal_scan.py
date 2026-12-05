"""询盘信号监听：RSS/文本 → 提取联系人 → 意向评分（lead-signal-listener 思路的轻量实现）。"""
import re
import xml.etree.ElementTree as ET

from app.services.smart_parse import parse_leads_auto

INTENT_KW = [
    ("looking for", 5), ("need", 4), ("needs", 4), ("want", 3), ("quote", 5), ("price", 3),
    ("wholesale", 4), ("bulk", 4), ("supplier", 4), ("distributor", 4), ("inquiry", 5),
    ("求购", 5), ("需要", 4), ("询价", 5), ("批发", 4), ("报价", 5), ("寻找", 4), ("استعلام", 5), ("مطلوب", 5),
]


def score_row(row: dict, source_text: str) -> int:
    """意向评分：意向词 + 联系方式完整度 + 类型加权。0-100。"""
    t = source_text.lower()
    score = 0
    for kw, w in INTENT_KW:
        if kw in t:
            score += w * 4
    if row.get("whatsapp"):
        score += 15
    if row.get("facebook"):
        score += 8
    if row.get("customer_type") == "WHOLESALE":
        score += 15
    elif row.get("customer_type") in ("RETAIL", "REPAIR", "TRADE"):
        score += 8
    if row.get("interest_products"):
        score += 12
    return min(score, 100)


def fetch_rss_items(feed_url: str, limit: int = 30) -> list[str]:
    """拉取 RSS/Atom 条目文本（标题+摘要）。"""
    import urllib.request

    req = urllib.request.Request(feed_url, headers={"User-Agent": "HanpeiERP/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    root = ET.fromstring(data)
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    items = []
    for item in root.iter():
        tag = item.tag.split("}")[-1]
        if tag in ("item", "entry"):
            title = desc = ""
            for child in item:
                ctag = child.tag.split("}")[-1]
                if ctag == "title":
                    title = child.text or ""
                elif ctag in ("description", "summary", "content"):
                    desc = child.text or ""
            text = re.sub(r"<[^>]+>", " ", f"{title} {desc}").strip()
            if text:
                items.append(text[:500])
    return items[:limit]


def scan_texts(texts: list[str], llm_cfg: dict | None = None) -> list[dict]:
    """批量文本 → 客户画像行 + 意向评分（按分数降序）。"""
    rows = []
    for text in texts:
        parsed, engine = parse_leads_auto(text, llm_cfg)
        for r in parsed:
            r["score"] = score_row(r, text)
            r["note"] = (r.get("note") or text)[:200]
            rows.append(r)
    rows.sort(key=lambda x: -x.get("score", 0))
    return rows
