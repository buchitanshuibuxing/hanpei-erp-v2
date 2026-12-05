"""自动催办：PI 未收定金 / 报价超期未回访 / 代收回款超期 → 站内 + 飞书。"""
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.models.finance import Setting
from app.models.order import SalesOrder
from app.models.quotation import Quotation
from app.models.system import Notification
from app.services.notify import notify


def _setting(db: Session, key: str, default: str) -> int:
    row = db.query(Setting).filter(Setting.key == key).first()
    try:
        return int(row.value) if row and row.value else int(default)
    except ValueError:
        return int(default)


def _already(db: Session, title: str) -> bool:
    """同一提醒当天只发一次。"""
    today = datetime.utcnow().date()
    for n in db.query(Notification).filter(Notification.title == title).order_by(Notification.id.desc()).limit(20):
        if n.created_at and n.created_at.date() == today:
            return True
    return False


def run_reminders(db: Session) -> list[str]:
    """执行一轮催办检查，返回本次发出的提醒标题。"""
    sent = []
    days_deposit = _setting(db, "remind_days_deposit", "3")
    days_collection = _setting(db, "remind_days_collection", "7")
    days_quote = _setting(db, "remind_days_quote", "3")

    # 1. 报价已发送超期未确认 → 回访提醒
    for q in db.query(Quotation).filter(Quotation.status == "SENT").all():
        if not q.sent_at:
            continue
        age = (datetime.utcnow() - q.sent_at).days
        if age >= days_quote:
            title = f"催办：报价 {q.quote_no} 已发 {age} 天未回音"
            if _already(db, title):
                continue
            notify(db, title, f"客户 {q.buyer_name} · {q.currency} {q.total:,.2f} · 建议今天回访确认")
            sent.append(title)

    # 2. 订单待收定金超期 → 催定金
    for o in db.query(SalesOrder).filter(SalesOrder.status == "PENDING_DEPOSIT").all():
        age = (datetime.utcnow() - o.created_at).days if o.created_at else 0
        if age >= days_deposit:
            title = f"催办：订单 {o.order_no} 已下 {age} 天未收定金"
            if _already(db, title):
                continue
            notify(db, title, f"客户 {o.buyer_name} · 应收定金 {o.currency} {o.total * 0.3:,.2f}（按 30% 估算）")
            sent.append(title)

    # 3. 代收回款超期 → 催货代
    for o in db.query(SalesOrder).filter(SalesOrder.status.in_(["SHIPPED", "COLLECTING"])).all():
        ref = o.shipments
        collecting = any(s.collection_flag for s in ref) or o.status == "COLLECTING"
        if not collecting:
            continue
        basis = max((s.etd for s in ref if s.etd), default=None) or o.created_at
        age = (datetime.utcnow() - basis).days if basis else 0
        if age >= days_collection and (o.total - (o.received_amount or 0)) > 0:
            title = f"催办：订单 {o.order_no} 代收回款超期 {age} 天"
            if _already(db, title):
                continue
            notify(db, title, f"客户 {o.buyer_name} · 未收 {o.currency} {o.total - (o.received_amount or 0):,.2f} · 请催货代回款")
            sent.append(title)

    db.commit()
    return sent
