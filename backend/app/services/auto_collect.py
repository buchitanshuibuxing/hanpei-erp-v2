"""Google Maps 商家批量采集 + Facebook 评论/私信自动归集（均需配置密钥，未配置友好提示）。"""
import json
import urllib.parse
import urllib.request

from sqlalchemy.orm import Session

from app.models.finance import Setting


def _cfg(db: Session, key: str) -> str:
    row = db.query(Setting).filter(Setting.key == key).first()
    return (row.value or "").strip() if row else ""


def _http_json(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=20) as resp:
        return json.loads(resp.read())


# ---------------- Google Maps 商家采集 ----------------
def maps_search(db: Session, query: str, location: str = "") -> list[dict]:
    """Places Text Search：按关键词+城市拉商家（名称/地址/电话/网站），只采公开商业信息。"""
    key = _cfg(db, "google_maps_api_key")
    if not key:
        raise RuntimeError("未配置 Google Maps API Key（自动采集页 → 采集配置中填写）")
    q = f"{query} {location}".strip()
    url = (
        "https://maps.googleapis.com/maps/api/place/textsearch/json?"
        + urllib.parse.urlencode({"query": q, "key": key, "language": "en"})
    )
    data = _http_json(url)
    if data.get("status") not in ("OK", "ZERO_RESULTS"):
        raise RuntimeError(f"Google Maps 返回：{data.get('status')} {data.get('error_message', '')}")
    out = []
    for r in data.get("results", [])[:20]:
        detail_url = (
            "https://maps.googleapis.com/maps/api/place/details/json?"
            + urllib.parse.urlencode(
                {"place_id": r.get("place_id", ""), "fields": "formatted_phone_number,website,international_phone_number", "key": key}
            )
        )
        phone = website = ""
        try:
            d = _http_json(detail_url).get("result", {})
            phone = d.get("international_phone_number") or d.get("formatted_phone_number") or ""
            website = d.get("website") or ""
        except Exception:
            pass
        name = r.get("name", "")
        types = " ".join(r.get("types", []))
        low = f"{name} {types}".lower()
        ctype = "WHOLESALE" if any(k in low for k in ("wholesale", "distributor", "dealer", "supplier", "store")) else "RETAIL" if "store" in low or "car_repair" in low else "UNKNOWN"
        out.append(
            {
                "contact_name": name,
                "company": name,
                "phone": phone,
                "whatsapp": phone,
                "facebook": "",
                "customer_type": ctype,
                "country": r.get("formatted_address", ""),
                "interest_products": "",
                "note": r.get("formatted_address", ""),
                "channel": "MAP",
                "website": website,
            }
        )
    return out


# ---------------- Facebook 评论/私信归集 ----------------
def fb_sync(db: Session) -> list[dict]:
    """拉取主页最近帖子评论与私信 → 文本行（后续走智能解析建档）。"""
    token = _cfg(db, "fb_page_token")
    page_id = _cfg(db, "fb_page_id")
    if not token or not page_id:
        raise RuntimeError("未配置 Facebook 主页（自动采集页 → 采集配置中填写 fb_page_id 与 Page Access Token）")
    lines = []
    # 1. 帖子评论
    feed = _http_json(
        f"https://graph.facebook.com/v19.0/{page_id}/feed?fields=id,message,permalink&access_token={urllib.parse.quote(token)}"
    )
    for post in feed.get("data", [])[:10]:
        try:
            comments = _http_json(
                f"https://graph.facebook.com/v19.0/{post['id']}/comments?fields=message,from&access_token={urllib.parse.quote(token)}"
            )
        except Exception:
            continue
        for c in comments.get("data", []):
            msg = c.get("message", "")
            if msg:
                lines.append(f"{c.get('from', {}).get('name', '')}: {msg} [{post.get('permalink', '')}]")
    # 2. 私信
    try:
        convs = _http_json(
            f"https://graph.facebook.com/v19.0/{page_id}/conversations?fields=messages{{message,from}}&access_token={urllib.parse.quote(token)}"
        )
        for conv in convs.get("data", [])[:10]:
            for m in (conv.get("messages") or {}).get("data", []):
                msg = m.get("message", "")
                if msg:
                    lines.append(f"{m.get('from', {}).get('name', '')}: {msg}")
    except Exception:
        pass
    return [{"raw": line} for line in lines]
