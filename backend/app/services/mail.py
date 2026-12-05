"""邮件收发服务：SMTP 发送 / IMAP 同步（stdlib 实现，配置失败友好报错）。"""
import email
import imaplib
import smtplib
from email.header import decode_header
from email.mime.text import MIMEText

from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.finance import Setting
from app.models.mail import MailMessage


def _cfg(db: Session, key: str, default: str = "") -> str:
    row = db.query(Setting).filter(Setting.key == key).first()
    return (row.value or default) if row else default


def mail_config(db: Session) -> dict:
    keys = [
        "mail_from", "smtp_host", "smtp_port", "smtp_user", "smtp_password", "smtp_ssl",
        "imap_host", "imap_port", "imap_user", "imap_password", "mail_signature",
    ]
    cfg = {k: _cfg(db, k) for k in keys}
    cfg["smtp_password"] = "******" if cfg["smtp_password"] else ""
    cfg["imap_password"] = "******" if cfg["imap_password"] else ""
    return cfg


def save_mail_config(db: Session, body: dict):
    for k in ("mail_from", "smtp_host", "smtp_port", "smtp_user", "smtp_password", "smtp_ssl",
              "imap_host", "imap_port", "imap_user", "imap_password", "mail_signature"):
        if k in body and body[k] not in (None, "******"):
            row = db.query(Setting).filter(Setting.key == k).first()
            if row:
                row.value = str(body[k])
            else:
                db.add(Setting(key=k, value=str(body[k])))


def send_mail(
    db: Session,
    to_addr: str,
    subject: str,
    body_text: str,
    cc_addr: str = "",
    customer_id: int | None = None,
    ref_no: str = "",
) -> MailMessage:
    """SMTP 发送并归档；失败也归档（status=FAILED）并抛出可读错误。"""
    from_addr = _cfg(db, "mail_from") or _cfg(db, "smtp_user")
    signature = _cfg(db, "mail_signature")
    full_body = body_text + (f"\n\n--\n{signature}" if signature else "")

    msg = MIMEText(full_body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to_addr
    if cc_addr:
        msg["Cc"] = cc_addr

    rec = MailMessage(
        direction="OUT",
        subject=subject,
        from_addr=from_addr,
        to_addr=to_addr,
        cc_addr=cc_addr,
        body_text=full_body,
        customer_id=customer_id,
        ref_no=ref_no,
        status="SENT",
    )
    try:
        host = _cfg(db, "smtp_host")
        if not host:
            raise RuntimeError("未配置 SMTP 服务器（系统管理 → 邮箱配置）")
        port = int(_cfg(db, "smtp_port", "465") or 465)
        mode = _cfg(db, "smtp_ssl", "1")  # 1=SSL 0=STARTTLS 2=明文（内网中继）
        user = _cfg(db, "smtp_user")
        password = _cfg(db, "smtp_password")
        if mode == "1":
            server = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
            if mode == "0":
                server.starttls()
        with server:
            if user:
                server.login(user, password)
            server.sendmail(from_addr, [to_addr] + ([cc_addr] if cc_addr else []), msg.as_string())
    except Exception as e:
        rec.status = "FAILED"
        db.add(rec)
        db.commit()
        raise RuntimeError(f"邮件发送失败：{e}") from e
    db.add(rec)
    db.commit()
    return rec


def _decode(s) -> str:
    parts = decode_header(s or "")
    out = []
    for text, enc in parts:
        if isinstance(text, bytes):
            out.append(text.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(text)
    return "".join(out)


def sync_inbox(db: Session, limit: int = 30) -> int:
    """IMAP 同步收件箱：按发件人邮箱自动关联客户归档。陌生发件人保留待转线索。"""
    host = _cfg(db, "imap_host")
    if not host:
        raise RuntimeError("未配置 IMAP 服务器（系统管理 → 邮箱配置）")
    port = int(_cfg(db, "imap_port", "993") or 993)
    user = _cfg(db, "imap_user") or _cfg(db, "smtp_user")
    password = _cfg(db, "imap_password") or _cfg(db, "smtp_password")

    imap = imaplib.IMAP4_SSL(host, port, timeout=15)
    try:
        imap.login(user, password)
        imap.select("INBOX")
        typ, data = imap.search(None, "ALL")
        ids = data[0].split()[-limit:]
        count = 0
        for mid in ids:
            typ, msg_data = imap.fetch(mid, "(RFC822)")
            if typ != "OK" or not msg_data or not msg_data[0]:
                continue
            raw = msg_data[0][1]
            m = email.message_from_bytes(raw)
            message_id = m.get("Message-ID", "")
            exists = db.query(MailMessage).filter(MailMessage.message_id == message_id).first() if message_id else None
            if exists:
                continue
            from_addr = _decode(m.get("From", ""))
            body = ""
            if m.is_multipart():
                for part in m.walk():
                    if part.get_content_type() == "text/plain":
                        body = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", errors="replace")
                        break
            else:
                payload = m.get_payload(decode=True)
                body = payload.decode(m.get_content_charset() or "utf-8", errors="replace") if payload else ""
            # 按发件人邮箱匹配客户
            customer_id = None
            addr = email.utils.parseaddr(from_addr)[1]
            if addr:
                for c in db.query(Customer).filter(Customer.deleted_at.is_(None)):
                    if (c.email or "").lower() == addr.lower():
                        customer_id = c.id
                        break
            db.add(
                MailMessage(
                    direction="IN",
                    subject=_decode(m.get("Subject", "")),
                    from_addr=from_addr,
                    to_addr=_decode(m.get("To", "")),
                    body_text=body[:8000],
                    customer_id=customer_id,
                    message_id=message_id,
                    status="RECEIVED",
                )
            )
            count += 1
        db.commit()
        return count
    finally:
        try:
            imap.logout()
        except Exception:
            pass


def test_connection(db: Session) -> dict:
    """测试 SMTP/IMAP 连通性（分别返回结果）。"""
    result = {"smtp": "未配置", "imap": "未配置"}
    if _cfg(db, "smtp_host"):
        try:
            host = _cfg(db, "smtp_host")
            port = int(_cfg(db, "smtp_port", "465") or 465)
            mode = _cfg(db, "smtp_ssl", "1")
            if mode == "1":
                server = smtplib.SMTP_SSL(host, port, timeout=10)
            else:
                server = smtplib.SMTP(host, port, timeout=10)
                if mode == "0":
                    server.starttls()
            with server:
                user = _cfg(db, "smtp_user")
                if user:
                    server.login(user, _cfg(db, "smtp_password"))
            result["smtp"] = "OK 连接成功"
        except Exception as e:
            result["smtp"] = f"FAIL {e}"
    if _cfg(db, "imap_host"):
        try:
            sync_inbox(db, limit=1)
            result["imap"] = "OK 连接成功"
        except Exception as e:
            result["imap"] = f"FAIL {e}"
    return result
