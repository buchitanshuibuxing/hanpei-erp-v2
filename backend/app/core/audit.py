"""审计规范化：统一入口 + 结构化字段（module / actor_type / ip）。

历史代码有 49 处 `from app.services.notify import audit`，该函数保留并转发到这里，
因此不需要改动任何既有调用点；新代码直接用 `log()` 传完整上下文。
"""
from app.models.system import AuditLog


def log(
    db,
    *,
    actor: str = "",
    action: str = "",
    module: str = "",
    ref_type: str = "",
    ref_id: str = "",
    detail: str = "",
    actor_type: str = "INTERNAL",
    ip: str = "",
):
    """写一条结构化审计日志。actor_type: INTERNAL / PORTAL / SYSTEM。"""
    row = AuditLog(
        user_name=str(actor or ""),
        action=str(action or ""),
        module=str(module or ""),
        actor_type=actor_type,
        ip=str(ip or ""),
        ref_type=str(ref_type or ""),
        ref_id=str(ref_id or ""),
        detail=str(detail or ""),
    )
    db.add(row)
    return row


def audit(
    db,
    user_name: str,
    action: str,
    ref_type: str = "",
    ref_id: str = "",
    detail: str = "",
    *,
    module: str = "",
    actor_type: str = "INTERNAL",
    ip: str = "",
):
    """兼容历史签名的薄封装。"""
    return log(
        db, actor=user_name, action=action, ref_type=ref_type,
        ref_id=ref_id, detail=detail, module=module,
        actor_type=actor_type, ip=ip,
    )
