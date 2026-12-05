"""公司抬头与签章：settings 表优先，回退环境变量配置；供所有 PDF 生成共用。"""
import os

from sqlalchemy.orm import Session

from app.models.finance import Setting


def _get(db: Session, key: str, default: str = "") -> str:
    row = db.query(Setting).filter(Setting.key == key).first()
    return (row.value or default) if row else default


def company_info(db: Session) -> dict:
    from app.config import settings as env

    seal_path = _get(db, "seal_path")
    if _get(db, "seal_enabled", "0") != "1" or not seal_path or not os.path.exists(seal_path):
        seal_path = ""
    return {
        "name": _get(db, "company_name", env.company_name),
        "name_ar": _get(db, "company_name_ar", ""),
        "country": _get(db, "company_country", env.company_country),
        "tel": _get(db, "company_tel", env.company_tel),
        "email": _get(db, "company_email", env.company_email),
        "contact": _get(db, "company_contact", env.company_contact),
        "seal_path": seal_path,
    }


def draw_seal(c, company: dict, x: float, y: float, size: float = 92):
    """在 PDF 指定位置盖签章（非破坏性地合成在输出副本上）。"""
    path = company.get("seal_path")
    if not path:
        return
    try:
        from reportlab.lib.utils import ImageReader

        c.drawImage(ImageReader(path), x, y, size, size, mask="auto")
    except Exception:
        pass  # 签章失败不影响出单
