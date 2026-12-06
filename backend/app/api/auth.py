"""认证接口：登录 / 当前用户。

P0 登录保护：
- 连续失败 5 次锁定账号 15 分钟（users.failed_count / locked_until，落库）；
- 同一 IP 1 分钟内失败 10 次返回 429（进程内滑动窗口，只统计失败，
  成功登录不计数，因此不会误伤正常回归与批量操作）。
"""
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.security import create_access_token, verify_password
from app.database import get_db
from app.models.user import User
from app.schemas.auth import LoginRequest, TokenOut, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

_LOCK_WINDOW = 60
_MAX_FAILS_PER_IP = 10
_MAX_FAILS_PER_USER = 5
_LOCK_MINUTES = 15
_FAILED_BY_IP = defaultdict(deque)


def _rate_guard(ip: str):
    dq = _FAILED_BY_IP[ip]
    now = time.time()
    while dq and dq[0] < now - _LOCK_WINDOW:
        dq.popleft()
    if len(dq) >= _MAX_FAILS_PER_IP:
        raise HTTPException(429, "登录尝试过于频繁，请 1 分钟后再试")
    dq.append(now)


@router.post("/login", response_model=TokenOut)
def login(body: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ip = request.client.host if request.client else "unknown"
    user = db.query(User).filter(User.username == body.username).first()
    now = datetime.utcnow()
    if user and user.locked_until and user.locked_until > now:
        raise HTTPException(423, f"账号已被锁定，请在 {user.locked_until.strftime('%H:%M')} 后重试")
    if not user or not verify_password(body.password, user.password_hash):
        _rate_guard(ip)
        if user and user.status == "ACTIVE":
            user.failed_count = (user.failed_count or 0) + 1
            if user.failed_count >= _MAX_FAILS_PER_USER:
                user.locked_until = now + timedelta(minutes=_LOCK_MINUTES)
                user.failed_count = 0
            db.commit()
        raise HTTPException(400, detail="用户名或密码错误")
    if user.status != "ACTIVE":
        raise HTTPException(400, detail="账号已停用")
    if user.failed_count or user.locked_until:
        user.failed_count = 0
        user.locked_until = None
        db.commit()
    token = create_access_token(user.id, user.username)
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
