"""系统管理接口：用户管理、系统参数、操作日志、通知（含飞书）、电子签章。"""
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from app.core.uploads import validate_upload
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import hash_password
from app.database import get_db
from app.models.finance import Setting
from app.models.system import AuditLog, Notification
from app.models.user import User
from app.services.notify import audit, notify

router = APIRouter(prefix="/api/system", tags=["system"])

DEFAULT_SETTINGS = {
    "commission_rate": "0.015",
    "approve_limit": "5000",
    "sales_target": "120000",
    "discount_approve_pct": "5",
    "remind_days_deposit": "3",
    "remind_days_collection": "7",
    "remind_days_quote": "3",
    "company_name": "Beijing Hanpei International Trade Co., Ltd",
    "company_name_ar": "بكين هانبي للتجارة الدولية",
    "company_tel": "+86 13522862025",
    "company_email": "1183315960@qq.com",
    "feishu_webhook_url": "",
    "seal_enabled": "0",
    "ocr_api_url": "",
    "ocr_api_key": "",
    "brand_name": "Hanpei ERP",
    "brand_sub": "汽配外贸管理系统",
    "user_targets": "{}",
    "role_permissions": "{}",
}

# 单证模板配置项纳入系统参数白名单（默认值定义在 services/company.py，避免两处漂移）
from app.services.company import DOC_TEMPLATE_DEFAULTS  # noqa: E402

DEFAULT_SETTINGS.update(DOC_TEMPLATE_DEFAULTS)


@router.get("/users")
def list_users(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [
        {
            "id": u.id,
            "username": u.username,
            "name": u.name,
            "role": u.role,
            "status": u.status,
            "created_at": u.created_at.isoformat() if u.created_at else "",
        }
        for u in db.query(User).order_by(User.id).all()
    ]


@router.post("/users")
def create_user(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    username = (body.get("username") or "").strip()
    if not username:
        raise HTTPException(status_code=400, detail="用户名不能为空")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    u = User(
        username=username,
        password_hash=hash_password(body.get("password") or "123456"),
        name=body.get("name", ""),
        role=body.get("role", "业务员"),
    )
    db.add(u)
    audit(db, user.username, "创建用户", "USER", username, f"角色：{u.role}")
    db.commit()
    return {"id": u.id, "username": u.username}


@router.post("/users/{user_id}/reset-password")
def reset_password(
    user_id: int,
    body: dict,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail="用户不存在")
    u.password_hash = hash_password(body.get("password") or "123456")
    db.commit()
    return {"ok": True}


@router.post("/users/{user_id}/toggle")
def toggle_user(user_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    u = db.get(User, user_id)
    if not u:
        raise HTTPException(status_code=404, detail="用户不存在")
    u.status = "DISABLED" if u.status == "ACTIVE" else "ACTIVE"
    db.commit()
    return {"id": u.id, "status": u.status}


@router.get("/settings")
def get_settings(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    out = dict(DEFAULT_SETTINGS)
    for row in db.query(Setting).all():
        out[row.key] = row.value
    return out


@router.post("/settings")
def set_settings(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    for k, v in body.items():
        if k not in DEFAULT_SETTINGS:
            continue
        row = db.query(Setting).filter(Setting.key == k).first()
        if row:
            row.value = str(v)
        else:
            db.add(Setting(key=k, value=str(v)))
    from app.core.deps import refresh_role_perms

    refresh_role_perms(db)
    audit(db, user.username, "修改系统参数", "SETTINGS", "", ",".join(body.keys()))
    db.commit()
    return get_settings(db=db, _=None)


@router.get("/audit")
def list_audit(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [
        {
            "id": a.id,
            "user_name": a.user_name,
            "action": a.action,
            "ref_type": a.ref_type,
            "ref_id": a.ref_id,
            "detail": a.detail,
            "created_at": a.created_at.isoformat() if a.created_at else "",
        }
        for a in db.query(AuditLog).order_by(AuditLog.id.desc()).limit(100).all()
    ]


@router.get("/notifications")
def list_notifications(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return [
        {
            "id": n.id,
            "user_name": n.user_name,
            "title": n.title,
            "content": n.content,
            "channel": n.channel,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat() if n.created_at else "",
        }
        for n in db.query(Notification).order_by(Notification.id.desc()).limit(50).all()
    ]


@router.post("/test-notify")
def test_notify(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """测试通知链路：写站内消息 + 若配置飞书 webhook 则推送。"""
    notify(db, "测试通知", "这是一条来自 Hanpei ERP 的测试消息（飞书通道验证）", user.username)
    db.commit()
    row = db.query(Setting).filter(Setting.key == "feishu_webhook_url").first()
    return {"ok": True, "feishu_configured": bool(row and row.value.strip())}


@router.post("/seal")
def upload_seal(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """上传电子签章图片（PNG/JPG，透明底效果最佳），用于报价单/PI/PL 盖章。"""
    validate_upload(file)
    import os
    import uuid

    ext = os.path.splitext(file.filename or "")[1].lower() or ".png"
    if ext not in (".png", ".jpg", ".jpeg", ".webp"):
        raise HTTPException(status_code=400, detail="仅支持 PNG/JPG 图片")
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "seal")
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"seal{ext}")
    for old in os.listdir(d):
        try:
            os.remove(os.path.join(d, old))
        except OSError:
            pass
    with open(path, "wb") as f:
        f.write(file.file.read())
    for k, v in (("seal_path", path), ("seal_enabled", "1")):
        row = db.query(Setting).filter(Setting.key == k).first()
        if row:
            row.value = v
        else:
            db.add(Setting(key=k, value=v))
    audit(db, user.username, "上传电子签章", "SEAL", "")
    db.commit()
    return {"ok": True}


@router.get("/seal-file")
def get_seal_file(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    import os

    from fastapi.responses import FileResponse

    row = db.query(Setting).filter(Setting.key == "seal_path").first()
    if not row or not row.value or not os.path.exists(row.value):
        raise HTTPException(status_code=404, detail="尚未上传签章")
    return FileResponse(row.value)


@router.get("/brand")
def get_brand(db: Session = Depends(get_db)):
    """公开：品牌信息（登录页/侧边栏左上角用）。"""

    def get(k, default=""):
        row = db.query(Setting).filter(Setting.key == k).first()
        return (row.value or default) if row else default

    return {
        "brand_name": get("brand_name", "Hanpei ERP"),
        "brand_sub": get("brand_sub", "汽配外贸管理系统"),
        "has_logo": bool(get("logo_path")),
    }


@router.get("/brand-logo")
def brand_logo(db: Session = Depends(get_db)):
    import os

    from fastapi.responses import FileResponse

    row = db.query(Setting).filter(Setting.key == "logo_path").first()
    if not row or not row.value or not os.path.exists(row.value):
        raise HTTPException(status_code=404, detail="未设置 Logo")
    return FileResponse(row.value)


@router.post("/brand")
def set_brand(
    file: UploadFile | None = File(None),
    brand_name: str = Form(""),
    brand_sub: str = Form(""),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """设置系统名称与 Logo（左上角品牌区）。"""
    validate_upload(file)
    import os

    if brand_name:
        for k, v in (("brand_name", brand_name), ("brand_sub", brand_sub)):
            row = db.query(Setting).filter(Setting.key == k).first()
            if row:
                row.value = v
            else:
                db.add(Setting(key=k, value=v))
    if file and file.filename:
        ext = os.path.splitext(file.filename)[1].lower() or ".png"
        if ext not in (".png", ".jpg", ".jpeg", ".webp", ".svg"):
            raise HTTPException(status_code=400, detail="仅支持 PNG/JPG/WebP/SVG")
        d = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "brand")
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, f"logo{ext}")
        with open(path, "wb") as f:
            f.write(file.file.read())
        row = db.query(Setting).filter(Setting.key == "logo_path").first()
        if row:
            row.value = path
        else:
            db.add(Setting(key="logo_path", value=path))
    audit(db, user.username, "修改品牌设置", "BRAND", brand_name)
    db.commit()
    return get_brand(db=db)


@router.post("/backup")
def create_backup(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """手动备份：SQLite 直接复制库文件（PostgreSQL 走 deploy/backup.sh），按时间戳存档。"""
    import os
    import shutil
    from datetime import datetime

    from app.config import settings as env

    d = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "backups")
    os.makedirs(d, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    url = env.database_url or ""
    if url.startswith("sqlite"):
        src = url.split("///", 1)[-1]
        if not os.path.isabs(src):
            src = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), src)
        if not os.path.exists(src):
            raise HTTPException(status_code=400, detail="数据库文件不存在")
        dest = os.path.join(d, f"erp_backup_{ts}.db")
        shutil.copy2(src, dest)
        size = os.path.getsize(dest)
    else:
        raise HTTPException(status_code=400, detail="PostgreSQL 备份请使用 deploy/backup.sh（计划任务）")
    audit(db, user.username, "手动备份", "BACKUP", f"erp_backup_{ts}.db", f"{size} bytes")
    db.commit()
    return {"file": f"erp_backup_{ts}.db", "size": size}


@router.get("/backups")
def list_backups(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    import os
    from datetime import datetime

    d = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "backups")
    if not os.path.isdir(d):
        return []
    out = []
    for name in sorted(os.listdir(d), reverse=True)[:20]:
        p = os.path.join(d, name)
        out.append({
            "file": name,
            "size": os.path.getsize(p),
            "time": datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d %H:%M:%S"),
        })
    return out


@router.get("/backups/{name}/download")
def download_backup(name: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    import os

    from fastapi.responses import FileResponse

    if "/" in name or "\\" in name or ".." in name:
        raise HTTPException(status_code=400, detail="非法文件名")
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "data", "backups")
    p = os.path.join(d, name)
    if not os.path.isfile(p):
        raise HTTPException(status_code=404, detail="备份不存在")
    return FileResponse(p, filename=name)


@router.get("/import-template/{kind}")
def import_template(kind: str, _: User = Depends(get_current_user)):
    """导入模板下载：products/customers/opening-orders/opening-stock/customs/ali。"""
    import io

    from openpyxl import Workbook

    headers = {
        "products": ["编码", "OE号", "中文名", "英文名", "分类", "单位", "标准价", "包装方式"],
        "customers": ["名称", "国家", "城市", "地址", "联系人", "电话", "WhatsApp", "邮箱", "币种", "业务员", "信用额度"],
        "opening-orders": ["订单号", "客户", "金额", "币种", "已收", "状态", "业务员"],
        "opening-stock": ["编码", "OE", "数量", "成本", "仓库"],
        "customs": ["日期", "采购商", "国家", "供应商", "品名", "HS编码", "金额", "来源"],
        "ali": ["买家", "国家", "邮箱", "产品", "OE", "数量", "内容", "时间"],
    }
    samples = {
        "products": ["HP-0100", "25100-03011", "冷却水泵总成", "Water pump", "发动机件", "pcs", 30.25, "彩盒"],
        "customers": ["Al-Noor Trading", "Saudi Arabia", "Jeddah", "xxx St.", "Mohammed", "+966500000", "+966500000", "mo@example.com", "USD", "李明", 5000],
        "opening-orders": ["HP-OPEN-001", "Al-Noor Trading", 9000, "USD", 3000, "备货中", "李明"],
        "opening-stock": ["HP-0001", "25100-03011", 500, 25.5, "成品仓"],
        "customs": ["2026-09-12", "Al-Noor Trading", "Saudi Arabia", "Ningbo Parts", "Water pump", "841391", 88000, "提单"],
        "ali": ["Gulf Parts", "Kuwait", "buyer@example.com", "Water pump", "25100-03011", 20, "Please quote CIF", "2026-11-01"],
    }
    if kind not in headers:
        raise HTTPException(status_code=404, detail="未知模板类型")
    wb = Workbook()
    ws = wb.active
    ws.append(headers[kind])
    ws.append(samples[kind])
    buf = io.BytesIO()
    wb.save(buf)
    from urllib.parse import quote as _q

    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{_q('导入模板_' + kind)}.xlsx"},
    )


@router.post("/run-reminders")
def run_reminders_now(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """手动执行一轮催办检查（定时任务每小时自动跑，这里供即时触发/验证）。"""
    from app.services.reminders import run_reminders

    sent = run_reminders(db)
    audit(db, user.username, "手动执行催办", "REMINDER", "", f"发出 {len(sent)} 条")
    db.commit()
    return {"sent": sent}
