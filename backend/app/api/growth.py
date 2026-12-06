"""获客工具：海关数据导入/转线索、地图采集转线索、渠道归因统计、WhatsApp 链接生成。"""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from app.core.uploads import validate_upload
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database import get_db
from app.models.crm import Lead
from app.models.customer import Customer
from app.models.finance import Setting
from app.models.growth import CustomsRecord
from app.models.user import User

router = APIRouter(prefix="/api/growth", tags=["growth"])


# ---------------- 海关数据 ----------------
@router.get("/customs")
def list_customs(
    keyword: str = "",
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(CustomsRecord).order_by(CustomsRecord.id.desc())
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(
            (CustomsRecord.buyer_name.ilike(like))
            | (CustomsRecord.product_desc.ilike(like))
            | (CustomsRecord.supplier_name.ilike(like))
        )
    return [
        {
            "id": r.id,
            "trade_date": str(r.trade_date) if r.trade_date else "",
            "buyer_name": r.buyer_name,
            "buyer_country": r.buyer_country,
            "supplier_name": r.supplier_name,
            "product_desc": r.product_desc,
            "hs_code": r.hs_code,
            "amount": r.amount,
            "source": r.source,
            "lead_id": r.lead_id,
        }
        for r in q.limit(200).all()
    ]


@router.post("/customs/import")
def import_customs(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """海关数据导入：列支持 日期/采购商/国家/供应商/品名/HS编码/金额/来源。"""
    validate_upload(file)
    from datetime import date as _date

    from openpyxl import load_workbook

    if not (file.filename or "").lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="仅支持 .xlsx 文件")
    wb = load_workbook(file.file, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows_iter = ws.iter_rows(values_only=True)
    header = next(rows_iter, None)
    if not header:
        raise HTTPException(status_code=400, detail="表格为空")
    aliases = {
        "trade_date": {"日期", "交易日期", "date"},
        "buyer_name": {"采购商", "买方", "buyer", "importer"},
        "buyer_country": {"国家", "目的国", "country"},
        "supplier_name": {"供应商", "卖方", "supplier", "exporter"},
        "product_desc": {"品名", "货物描述", "产品", "product", "commodity"},
        "hs_code": {"hs", "hs编码", "hs code"},
        "amount": {"金额", "美元金额", "amount", "value"},
        "source": {"来源", "source"},
    }
    colmap = {}
    for idx, h in enumerate(header):
        key = str(h or "").strip().lower().replace("\n", " ")
        for target, names in aliases.items():
            if key in names and target not in colmap:
                colmap[target] = idx
    if "buyer_name" not in colmap:
        raise HTTPException(status_code=400, detail="未识别到『采购商』列")
    created = 0
    for row in rows_iter:
        def cell(k):
            i = colmap.get(k)
            if i is None or i >= len(row):
                return None
            v = row[i]
            return v.strip() if isinstance(v, str) else v

        buyer = cell("buyer_name")
        if not buyer:
            continue
        d = cell("trade_date")
        if isinstance(d, str):
            try:
                d = _date.fromisoformat(d[:10])
            except ValueError:
                d = None
        db.add(
            CustomsRecord(
                trade_date=d if isinstance(d, _date) else None,
                buyer_name=str(buyer),
                buyer_country=str(cell("buyer_country") or ""),
                supplier_name=str(cell("supplier_name") or ""),
                product_desc=str(cell("product_desc") or ""),
                hs_code=str(cell("hs_code") or ""),
                amount=float(cell("amount") or 0),
                source=str(cell("source") or file.filename),
            )
        )
        created += 1
    from app.services.notify import audit

    audit(db, user.username, "海关数据导入", "CUSTOMS", file.filename, f"导入 {created} 条")
    db.commit()
    return {"created": created}


@router.post("/customs/{record_id}/to-lead")
def customs_to_lead(
    record_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """海关记录转线索（按采购商挖掘）。"""
    r = db.get(CustomsRecord, record_id)
    if not r:
        raise HTTPException(status_code=404, detail="记录不存在")
    if r.lead_id:
        raise HTTPException(status_code=400, detail="该记录已转过线索")
    l = Lead(
        channel="MANUAL",
        channel_ref=f"海关:{r.source}" if r.source else "海关数据",
        contact_name=r.buyer_name,
        country=r.buyer_country,
        interest_products=r.product_desc,
        status="NEW",
        owner_name=user.name or user.username,
        note=f"海关数据挖掘：采购 {r.product_desc} · 供应商 {r.supplier_name}",
    )
    db.add(l)
    db.flush()
    r.lead_id = l.id
    from app.services.notify import audit

    audit(db, user.username, "海关数据转线索", "LEAD", r.buyer_name, r.product_desc[:60])
    db.commit()
    return {"lead_id": l.id}


# ---------------- 地图采集（Google Maps URL / 名称 → 线索） ----------------
@router.post("/map-to-lead")
def map_to_lead(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """Google Maps URL 或商户名 + 备注 → 直接建线索（线下展会/地图扫街获客）。"""
    import re

    url = (body.get("url") or "").strip()
    name = (body.get("name") or "").strip()
    if url and not name:
        # 从 maps URL 里尽力提取商户名：place/NAME 或 query=NAME
        m = re.search(r"/place/([^/]+)/", url) or re.search(r"[?&]q=([^&]+)", url)
        if m:
            from urllib.parse import unquote

            name = unquote(m.group(1)).replace("+", " ")
    if not name:
        raise HTTPException(status_code=400, detail="无法识别商户名，请填写名称")
    l = Lead(
        channel="MANUAL",
        channel_ref=f"地图:{url}" if url else "地图采集",
        contact_name=name,
        country=body.get("country", ""),
        phone=body.get("phone", ""),
        whatsapp=body.get("whatsapp", ""),
        interest_products=body.get("product_interest", ""),
        status="NEW",
        owner_name=user.name or user.username,
        note=body.get("note", ""),
    )
    db.add(l)
    from app.services.notify import audit

    audit(db, user.username, "地图采集转线索", "LEAD", name, url[:80])
    db.commit()
    return {"id": l.id, "name": name}


# ---------------- 阿里国际站询盘导入 ----------------
@router.post("/ali-import")
def import_ali(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """阿里询盘导出 xlsx 导入 → 线索（渠道=ALIBABA，内容归因）。列支持 买家/国家/邮箱/产品/OE/数量/内容/时间。"""
    validate_upload(file)
    from datetime import datetime

    from openpyxl import load_workbook

    if not (file.filename or "").lower().endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="仅支持 .xlsx 文件")
    wb = load_workbook(file.file, read_only=True, data_only=True)
    ws = wb.worksheets[0]
    rows_iter = ws.iter_rows(values_only=True)
    header = next(rows_iter, None)
    if not header:
        raise HTTPException(status_code=400, detail="表格为空")
    aliases = {
        "buyer": {"买家", "买家名称", "buyer", "company"},
        "country": {"国家", "country"},
        "email": {"邮箱", "email"},
        "phone": {"电话", "手机", "phone"},
        "product": {"产品", "产品名称", "product"},
        "oe": {"oe", "oe号", "型号"},
        "qty": {"数量", "quantity", "qty"},
        "content": {"内容", "询盘内容", "detail", "content"},
        "time": {"时间", "询盘时间", "date", "time"},
    }
    colmap = {}
    for idx, h in enumerate(header):
        key = str(h or "").strip().lower().replace("\n", " ")
        for target, names in aliases.items():
            if key in names and target not in colmap:
                colmap[target] = idx
    if "buyer" not in colmap and "email" not in colmap:
        raise HTTPException(status_code=400, detail="未识别到 买家/邮箱 列")
    created = 0
    for row in rows_iter:
        def cell(k):
            i = colmap.get(k)
            if i is None or i >= len(row):
                return None
            v = row[i]
            return v.strip() if isinstance(v, str) else v

        buyer = cell("buyer") or cell("email")
        if not buyer:
            continue
        interest = " / ".join(x for x in (str(cell("product") or ""), str(cell("oe") or ""), f"数量{cell('qty')}" if cell("qty") else "") if x)
        db.add(
            Lead(
                channel="ALIBABA",
                channel_ref=str(cell("time") or ""),
                contact_name=str(buyer),
                country=str(cell("country") or ""),
                email=str(cell("email") or ""),
                phone=str(cell("phone") or ""),
                interest_products=interest,
                status="NEW",
                owner_name=user.name or user.username,
                note=str(cell("content") or "")[:500],
            )
        )
        created += 1
    from app.services.notify import audit

    audit(db, user.username, "阿里询盘导入", "LEAD", file.filename, f"导入 {created} 条")
    db.commit()
    return {"created": created}


# ---------------- 智能解析采集（任意文本 → 画像行） ----------------
def _llm_cfg(db: Session) -> dict:
    def get(k):
        row = db.query(Setting).filter(Setting.key == k).first()
        return (row.value or "").strip() if row else ""

    return {"api_url": get("llm_api_url"), "api_key": get("llm_api_key"), "model": get("llm_model") or "deepseek-chat"}


@router.post("/smart-parse")
def smart_parse(body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """解析任意文本（FB 评论/群消息/签名）→ 客户画像行（预览，不落库）。配置 LLM 后走语义抽取。"""
    from app.services.smart_parse import parse_leads_auto

    rows, engine = parse_leads_auto(body.get("text", ""), _llm_cfg(db))
    return {"rows": rows, "engine": engine}


@router.post("/whatsapp-import")
def whatsapp_import(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """WhatsApp 聊天导出文件（.txt）→ 按发送人聚合画像（预览）。"""
    validate_upload(file)
    from app.services.whatsapp_parse import parse_whatsapp_export

    text = file.file.read().decode("utf-8", errors="replace")
    rows = parse_whatsapp_export(text)
    return {"rows": rows}


@router.post("/maps-import")
def maps_import(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """google-maps-scraper 结果（CSV/XLSX：name,phone,website,address…）→ 画像行预览。"""
    validate_upload(file)
    name = (file.filename or "").lower()
    rows = []
    if name.endswith(".csv"):
        import csv
        import io

        reader = csv.reader(io.StringIO(file.file.read().decode("utf-8-sig", errors="replace")))
        header = [h.strip().lower() for h in next(reader, [])]
        idx = {h: i for i, h in enumerate(header)}
        for row in reader:
            def cell(*names):
                for n in names:
                    if n in idx and idx[n] < len(row):
                        return row[idx[n]].strip()
                return ""

            if not cell("name", "title", "business name"):
                continue
            rows.append({
                "contact_name": cell("name", "title", "business name"),
                "company": cell("name", "title", "business name"),
                "whatsapp": cell("phone", "telephone", "phone_number"),
                "phone": cell("phone", "telephone", "phone_number"),
                "facebook": cell("facebook", "fb"),
                "customer_type": "WHOLESALE" if any(k in (cell("name", "title") + cell("category", "type")).lower() for k in ("wholesale", "distributor", "dealer", "supplier")) else "UNKNOWN",
                "country": cell("address", "city", "country"),
                "interest_products": cell("category", "type", "service"),
                "note": cell("website", "url"),
                "channel": "MAP",
            })
    else:
        from openpyxl import load_workbook

        wb = load_workbook(file.file, read_only=True, data_only=True)
        ws = wb.worksheets[0]
        it = ws.iter_rows(values_only=True)
        header = [str(h or "").strip().lower() for h in next(it, [])]
        idx = {h: i for i, h in enumerate(header)}
        for row in it:
            def cell(*names):
                for n in names:
                    if n in idx and idx[n] < len(row):
                        return str(row[idx[n]] or "").strip()
                return ""

            if not cell("name", "title", "business name", "商家名称", "名称"):
                continue
            rows.append({
                "contact_name": cell("name", "title", "business name", "商家名称", "名称"),
                "company": cell("name", "title", "business name", "商家名称", "名称"),
                "whatsapp": cell("phone", "telephone", "phone_number", "电话"),
                "phone": cell("phone", "telephone", "phone_number", "电话"),
                "facebook": cell("facebook", "fb"),
                "customer_type": "WHOLESALE" if any(k in cell("name", "title", "category").lower() for k in ("wholesale", "distributor", "dealer", "supplier")) else "UNKNOWN",
                "country": cell("address", "city", "country", "地址"),
                "interest_products": cell("category", "type", "service", "类别"),
                "note": cell("website", "url", "网站"),
                "channel": "MAP",
            })
    return {"rows": rows}


@router.post("/signals/scan")
def signals_scan(body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """询盘信号监听：RSS 源/粘贴文本 → 客户画像 + 意向评分（降序预览）。"""
    from app.services.signal_scan import fetch_rss_items, scan_texts

    texts = []
    for url in (body.get("feeds") or []):
        try:
            texts.extend(fetch_rss_items(url.strip()))
        except Exception:
            continue
    if body.get("text"):
        texts.extend(t for t in body["text"].splitlines() if t.strip())
    rows = scan_texts(texts, _llm_cfg(db))
    return {"rows": rows, "scanned": len(texts)}


@router.post("/capture")
def capture(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """确认入库（智能解析/Maps/FB 的画像行统一落库为线索）。"""
    items = body.get("rows") or []
    created = 0
    for it in items:
        if not (it.get("whatsapp") or it.get("facebook") or it.get("contact_name")):
            continue
        db.add(
            Lead(
                channel=it.get("channel", "MANUAL"),
                channel_ref=it.get("channel_ref", it.get("note", ""))[:200],
                contact_name=it.get("contact_name", ""),
                company=it.get("company", ""),
                phone=it.get("phone", ""),
                whatsapp=it.get("whatsapp", ""),
                facebook=it.get("facebook", ""),
                country=it.get("country", ""),
                customer_type=it.get("customer_type", "UNKNOWN"),
                interest_products=it.get("interest_products", ""),
                owner_name=user.name or user.username,
                note=it.get("note", ""),
            )
        )
        created += 1
    from app.services.notify import audit

    audit(db, user.username, "自动采集入库", "LEAD", "", f"{created} 条")
    db.commit()
    return {"created": created}


# ---------------- 自动采集（Google Maps / Facebook） ----------------
@router.get("/collect-config")
def collect_config(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    def get(k):
        row = db.query(Setting).filter(Setting.key == k).first()
        return (row.value or "") if row else ""

    return {
        "google_maps_api_key": get("google_maps_api_key"),
        "fb_page_id": get("fb_page_id"),
        "fb_page_token": get("fb_page_token"),
        "llm_api_url": get("llm_api_url"),
        "llm_api_key": get("llm_api_key"),
        "llm_model": get("llm_model") or "deepseek-chat",
    }


@router.post("/collect-config")
def save_collect_config(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    from app.models.finance import Setting as S

    for k in ("google_maps_api_key", "fb_page_id", "fb_page_token", "llm_api_url", "llm_api_key", "llm_model"):
        if k in body:
            row = db.query(S).filter(S.key == k).first()
            if row:
                row.value = str(body[k])
            else:
                db.add(S(key=k, value=str(body[k])))
    from app.services.notify import audit

    audit(db, user.username, "修改自动采集配置", "GROWTH", "")
    db.commit()
    return collect_config(db=db, _=None)


@router.post("/maps-search")
def maps_search(body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """Google Maps 商家批量采集（公开商业信息），返回画像行预览。"""
    from app.services.auto_collect import maps_search as _search

    try:
        rows = _search(db, body.get("query", "auto parts wholesale"), body.get("location", ""))
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"rows": rows}


@router.post("/fb-sync")
def fb_sync(body: dict, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    """Facebook 主页评论/私信自动归集 → 智能解析为画像行（预览）。"""
    from app.services.auto_collect import fb_sync as _sync
    from app.services.smart_parse import parse_leads_from_text

    try:
        raws = _sync(db)
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    text = "\n".join(r["raw"] for r in raws)
    rows = parse_leads_from_text(text)
    for r in rows:
        r["channel"] = "FB_POST"
    return {"rows": rows, "raw_count": len(raws)}


# ---------------- 官网深挖补全 ----------------
@router.post("/enrich")
def enrich(body: dict, _: User = Depends(get_current_user)):
    """官网深挖：网站 → contact 页 → 自动补邮箱/WhatsApp/社媒/主营（返回补全后的行）。"""
    from app.services.enrich import enrich_from_website

    rows = []
    for it in body.get("rows") or []:
        website = (it.get("website") or it.get("note") or "").strip()
        m = None
        import re as _re

        m = _re.search(r"https?://[^\s,，]+", website)
        site = m.group(0) if m else website if "." in website and " " not in website else ""
        found = enrich_from_website(site) if site else {}
        row = dict(it)
        if found.get("emails") and not row.get("email"):
            row["email"] = found["emails"][0]
        if found.get("whatsapp") and not row.get("whatsapp"):
            row["whatsapp"] = found["whatsapp"][0]
        if found.get("phones") and not row.get("phone"):
            row["phone"] = found["phones"][0]
        for s in found.get("socials", []):
            if "facebook" in s and not row.get("facebook"):
                row["facebook"] = s
        if found.get("categories"):
            row["interest_products"] = ", ".join(
                dict.fromkeys(filter(None, (row.get("interest_products", "").split(", ") + found["categories"])))
            )[:200]
        row["note"] = (row.get("note", "") + f" | 官网深挖: {','.join(found.get('emails', []))} {' '.join(found.get('socials', []))}").strip()[:300]
        row["enriched"] = bool(found.get("emails") or found.get("whatsapp") or found.get("phones") or found.get("socials"))
        rows.append(row)
    return {"rows": rows}


# ---------------- browser-use 采集 Agent（自然语言任务） ----------------
import uuid as _uuid

_AGENT_JOBS: dict[str, dict] = {}


@router.post("/agent-run")
def agent_run(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """提交浏览器采集任务（自然语言），后台执行，轮询 /agent-jobs/{id} 取结果。"""
    from app.services.agent_collect import run_agent_task

    task = (body.get("task") or "").strip()
    if not task:
        raise HTTPException(status_code=400, detail="请填写采集任务")
    llm = _llm_cfg(db)
    if not llm.get("api_key"):
        raise HTTPException(status_code=400, detail="Agent 采集需要 LLM：请先在采集配置中填写 LLM API（如 DeepSeek）")
    job_id = _uuid.uuid4().hex[:12]
    _AGENT_JOBS[job_id] = {"status": "running", "rows": [], "raw": ""}

    def _work():
        try:
            out = run_agent_task(task, llm)
            from app.services.signal_scan import scan_texts

            rows = scan_texts(out.get("contact_lines") or [], llm)
            _AGENT_JOBS[job_id] = {"status": "done", "rows": rows, "raw": out.get("raw", "")}
        except Exception as e:
            _AGENT_JOBS[job_id] = {"status": "error", "rows": [], "raw": str(e)}

    import threading

    threading.Thread(target=_work, daemon=True).start()
    return {"job_id": job_id, "status": "running"}


@router.get("/agent-jobs/{job_id}")
def agent_job(job_id: str, _: User = Depends(get_current_user)):
    job = _AGENT_JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"job_id": job_id, **job}


# ---------------- Maps 批量采集一键化（gosom 驱动） ----------------
@router.post("/maps-collect")
def maps_collect(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """一键批量采集：关键词+城市 → 后台跑 gosom/google-maps-scraper → 结果自动解析。"""
    import uuid as _u2

    from app.models.finance import Setting as S
    from app.services.maps_collector import start_job

    query = (body.get("query") or "").strip()
    if not query:
        raise HTTPException(status_code=400, detail="请填写关键词（如 auto parts wholesale）")
    row = db.query(S).filter(S.key == "maps_collector_cmd").first()
    job_id = _u2.uuid4().hex[:12]
    start_job(job_id, query, (body.get("location") or "").strip(), int(body.get("max_results") or 50), row.value if row else "")
    from app.services.notify import audit

    audit(db, user.username, "Maps 批量采集", "GROWTH", f"{query} {body.get('location', '')}")
    db.commit()
    return {"job_id": job_id, "status": "running"}


@router.get("/maps-collect/{job_id}")
def maps_collect_status(job_id: str, _: User = Depends(get_current_user)):
    from app.services.maps_collector import JOBS

    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"job_id": job_id, **job}


# ---------------- 渠道归因统计 ----------------
@router.get("/summary")
def summary(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    leads = db.query(Lead).all()
    by_channel: dict[str, int] = {}
    by_ref: dict[str, int] = {}
    for l in leads:
        by_channel[l.channel] = by_channel.get(l.channel, 0) + 1
        if l.channel_ref:
            by_ref[l.channel_ref] = by_ref.get(l.channel_ref, 0) + 1
    customs = db.query(CustomsRecord).count()
    customs_converted = db.query(CustomsRecord).filter(CustomsRecord.lead_id.isnot(None)).count()
    return {
        "leads_total": len(leads),
        "by_channel": by_channel,
        "by_ref": dict(sorted(by_ref.items(), key=lambda x: -x[1])[:10]),
        "customs_total": customs,
        "customs_converted": customs_converted,
    }
