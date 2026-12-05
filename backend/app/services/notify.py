"""通知与审计：站内消息 + 飞书 webhook 推送（尽力而为）+ 操作日志。"""
import json
import urllib.request

from sqlalchemy.orm import Session

from app.models.finance import Setting
from app.models.system import AuditLog, Notification


def audit(db: Session, user_name: str, action: str, ref_type: str = "", ref_id: str = "", detail: str = "", **kw):
    """兼容历史签名的薄封装：结构化审计统一走 app.core.audit.log。"""
    from app.core.audit import log
    return log(db, actor=user_name, action=action, ref_type=ref_type,
               ref_id=ref_id, detail=detail, **kw)


def notify(db: Session, title: str, content: str, user_name: str = ""):
    """站内消息 + 飞书推送（配置了 webhook 才推，失败不影响主流程）。"""
    db.add(Notification(user_name=user_name, title=title, content=content, channel="SITE"))
    row = db.query(Setting).filter(Setting.key == "feishu_webhook_url").first()
    if row and row.value.strip():
        try:
            payload = {"msg_type": "text", "content": {"text": f"【Hanpei ERP】{title}\n{content}"}}
            req = urllib.request.Request(
                row.value.strip(),
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=5)
            db.add(Notification(user_name=user_name, title=title, content=content, channel="FEISHU"))
        except Exception:
            db.add(Notification(user_name=user_name, title=title, content=content + "（飞书推送失败，已留站内）", channel="SITE"))
