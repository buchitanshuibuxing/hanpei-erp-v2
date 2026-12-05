"""邮件接口：配置/测试/发送/同步/归档查询。"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.database import get_db
from app.models.mail import MailMessage
from app.models.user import User
from app.services import mail as mail_service
from app.services.notify import audit

router = APIRouter(prefix="/api/mail", tags=["mail"])


@router.get("/config")
def get_config(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return mail_service.mail_config(db)


@router.post("/config")
def set_config(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    mail_service.save_mail_config(db, body)
    audit(db, user.username, "修改邮箱配置", "MAIL", "")
    db.commit()
    return mail_service.mail_config(db)


@router.post("/test")
def test_conn(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return mail_service.test_connection(db)


@router.post("/send")
def send(body: dict, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    to = (body.get("to") or "").strip()
    if not to:
        raise HTTPException(status_code=400, detail="请填写收件人")
    rec = None
    try:
        rec = mail_service.send_mail(
            db,
            to_addr=to,
            subject=body.get("subject", "(no subject)"),
            body_text=body.get("body", ""),
            cc_addr=body.get("cc", ""),
            customer_id=body.get("customer_id"),
            ref_no=body.get("ref_no", ""),
        )
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    audit(db, user.username, "发送邮件", "MAIL", rec.subject[:40], to)
    db.commit()
    return {"id": rec.id, "status": rec.status}


@router.post("/sync")
def sync(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    try:
        count = mail_service.sync_inbox(db)
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    audit(db, user.username, "同步收件箱", "MAIL", "", f"新收 {count} 封")
    db.commit()
    return {"synced": count}


@router.get("/messages")
def messages(customer_id: int | None = None, keyword: str = "", db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    q = db.query(MailMessage).order_by(MailMessage.id.desc())
    if customer_id:
        q = q.filter(MailMessage.customer_id == customer_id)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter((MailMessage.subject.ilike(like)) | (MailMessage.from_addr.ilike(like)) | (MailMessage.to_addr.ilike(like)))
    return [
        {
            "id": m.id,
            "direction": m.direction,
            "subject": m.subject,
            "from_addr": m.from_addr,
            "to_addr": m.to_addr,
            "body_text": m.body_text[:500],
            "customer_id": m.customer_id,
            "ref_no": m.ref_no,
            "status": m.status,
            "created_at": m.created_at.isoformat() if m.created_at else "",
        }
        for m in q.limit(100).all()
    ]
