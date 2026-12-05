"""官网深挖：客户网站 → contact/about 页 → 自动补邮箱/WhatsApp/社媒/主营。"""
import re
import urllib.request

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
WA_RE = re.compile(r"(?:wa\.me/|whatsapp\.com/|api\.whatsapp\.com/send\?phone=)(\+?\d{6,15})")
TEL_RE = re.compile(r"tel:([+\d][\d\-\s()]{6,15}\d)", re.I)
SOCIAL_RE = re.compile(r"(?:https?://)?(?:www\.)?(facebook\.com|instagram\.com|linkedin\.com|tiktok\.com)/[A-Za-z0-9_.\-/]+", re.I)
CATEGORY_KW = [
    ("water pump", "水泵"), ("oil pump", "油泵"), ("brake", "刹车"), ("filter", "滤清器"), ("gasket", "垫片"),
    ("bearing", "轴承"), ("clutch", "离合器"), ("radiator", "散热器"), ("alternator", "发电机"), ("starter", "起动机"),
    ("spark plug", "火花塞"), ("suspension", "悬挂"), ("steering", "转向"), ("turbo", "涡轮"), ("injector", "喷油嘴"),
    ("auto parts", "汽配"), ("spare parts", "配件"), ("truck parts", "卡车件"),
]


def _fetch(url: str, timeout: int = 12) -> str:
    if not url.startswith("http"):
        url = "http://" + url
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; HanpeiERP/1.0)"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(500_000).decode("utf-8", errors="replace")


def enrich_from_website(website: str) -> dict:
    """抓官网首页 + contact/about 页 → 抽取联系方式与主营。失败返回空字段（不抛）。"""
    out = {"emails": [], "whatsapp": [], "phones": [], "socials": [], "categories": []}
    if not website:
        return out
    base = website if website.startswith("http") else "http://" + website
    base = base.rstrip("/")
    pages = [base, f"{base}/contact", f"{base}/contact-us", f"{base}/about", f"{base}/about-us"]
    seen_html = ""
    for u in pages:
        try:
            html = _fetch(u)
        except Exception:
            continue
        seen_html += "\n" + html
        if len(seen_html) > 400_000:
            break
    text = re.sub(r"<[^>]+>", " ", seen_html)
    out["emails"] = list(dict.fromkeys(EMAIL_RE.findall(text)))[:5]
    out["whatsapp"] = list(dict.fromkeys(WA_RE.findall(seen_html)))[:3]
    out["phones"] = list(dict.fromkeys(TEL_RE.findall(seen_html)))[:5]
    out["socials"] = list(dict.fromkeys(m.group(0) for m in SOCIAL_RE.finditer(seen_html)))[:5]
    low = text.lower()
    for kw, cn in CATEGORY_KW:
        if kw in low and cn not in out["categories"]:
            out["categories"].append(cn)
    return out
