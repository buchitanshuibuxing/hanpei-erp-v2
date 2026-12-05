"""P2 护栏对外接口：权限矩阵 / 门户确认记录（内部只读）。"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core import permissions
from app.core.deps import require
from app.database import get_db
from app.models.guards import PortalConfirmation
from app.models.order import SalesOrder

router = APIRouter(prefix="/api", tags=["guards"])


@router.get("/system/permissions")
def permission_matrix(_=Depends(require("system", "view"))):
    """角色 × 模块 × 动作矩阵，供系统管理界面与验收读取。"""
    return permissions.matrix()


@router.get("/portal-confirmations")
def list_confirmations(
    db: Session = Depends(get_db),
    _=Depends(require("order", "view")),
):
    """内部查看客户门户确认记录；门户令牌 scope=portal 不可访问。"""
    rows = (
        db.query(PortalConfirmation)
        .order_by(PortalConfirmation.id.desc())
        .limit(200)
        .all()
    )
    out = []
    for r in rows:
        order = db.get(SalesOrder, r.order_id)
        out.append({
            "id": r.id,
            "order_id": r.order_id,
            "order_no": order.order_no if order else "",
            "customer_id": r.customer_id,
            "portal_user": r.portal_user,
            "confirmed_at": r.confirmed_at.isoformat() if r.confirmed_at else "",
            "confirm_count": r.confirm_count,
            "status": r.status,
        })
    return out
