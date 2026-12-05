"""当前用户依赖（JWT）。"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core import permissions
from app.core.security import decode_token
from app.database import get_db
from app.models.user import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def cost_masked(user: "User") -> bool:
    """字段权限：业务员不可见成本/底价（脱敏）。可在系统管理-角色权限按角色配置 see_cost。"""
    perms = _ROLE_PERMS.get(user.role or "")
    if isinstance(perms, dict) and "see_cost" in perms:
        return not perms["see_cost"]
    return not permissions.cost_visible(user.role or "")


def data_scoped(user: "User") -> bool:
    """数据权限：业务员仅见本人归属数据。可在角色权限配置 see_all（True=看全部）。"""
    perms = _ROLE_PERMS.get(user.role or "")
    if isinstance(perms, dict) and "see_all" in perms:
        return not perms["see_all"]
    return not permissions.see_all(user.role or "")


# 角色权限缓存（settings.role_permissions JSON；设置保存时刷新，避免每次请求查库）
_ROLE_PERMS: dict = {}


def refresh_role_perms(db) -> None:
    import json as _json

    from app.models.finance import Setting

    global _ROLE_PERMS
    row = db.query(Setting).filter(Setting.key == "role_permissions").first()
    try:
        _ROLE_PERMS = _json.loads(row.value) if row and row.value else {}
    except ValueError:
        _ROLE_PERMS = {}


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    try:
        payload = decode_token(token)
        user_id = int(payload["sub"])
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="登录已失效，请重新登录"
        )
    user = db.get(User, user_id)
    if not user or user.status != "ACTIVE":
        raise HTTPException(status_code=401, detail="用户不存在或已停用")
    return user


def require(module: str, action: str = "view"):
    """P2：模块 × 动作权限依赖，供新增接口使用（不改动既有路由鉴权）。"""
    def _check(user: "User" = Depends(get_current_user)):
        if not permissions.can(user.role or "", module, action):
            raise HTTPException(
                status_code=403,
                detail=f"无权限执行 {module}.{action}（角色：{user.role or '未设置'}）",
            )
        return user
    return _check
