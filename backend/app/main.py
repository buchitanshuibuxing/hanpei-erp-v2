"""Hanpei ERP 后端入口：FastAPI 应用。

工程护栏（从 hanpei-erp v1.0.4 移植，2026-12-05）：
- 结构化访问日志（不读 request/response body，避免破坏响应）
- 中文 422、未捕获异常通用 500 且不回传内部细节
- 健康检查注册在 SPA 通配符之前（否则会被 catch-all 抢先返回 404）
- 初始管理员账号由 BOOTSTRAP_ADMIN / BOOTSTRAP_PASSWORD 决定
"""
import json
import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response

from app.api import asset, auth, categories, crm, customers, documents, export, finance, growth, guards, inquiry, mail, orders, portal, price_rules, products, purchase, quotations, reports, search, stocktake, system
from app.config import settings
from app.database import Base, SessionLocal, engine
from app.core.uploads import MAX_UPLOAD_BYTES
from app.models.guards import IdempotencyKey

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)
logger = logging.getLogger("hanpei")

VERSION = "2.1.0"


def _ensure_admin():
    from app.core.security import hash_password
    from app.models.user import User

    username = os.getenv("BOOTSTRAP_ADMIN", "admin")
    password = os.getenv("BOOTSTRAP_PASSWORD", "admin123")
    db = SessionLocal()
    try:
        if not db.query(User).first():
            db.add(
                User(
                    username=username,
                    password_hash=hash_password(password),
                    name="管理员",
                    role="管理员",
                )
            )
            db.commit()
            logger.info("初始化管理员账号 %s（密码来自 BOOTSTRAP_PASSWORD 或开发默认值）", username)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    from app.database import ensure_columns

    ensure_columns()
    _ensure_admin()
    from app.core.numbering import reconcile_sequences

    # P2：启动时把 sequences 与已有单据对齐，避免从 count()+1 切换后撞号
    with SessionLocal() as _seq_db:
        reconcile_sequences(_seq_db)
        _seq_db.commit()
    from app.core.deps import refresh_role_perms
    from app.core.lease import release as release_lease, try_acquire

    with SessionLocal() as _db:
        refresh_role_perms(_db)
    logger.info(
        "Hanpei ERP %s 启动完成，数据库=%s",
        VERSION,
        "sqlite" if settings.database_url.startswith("sqlite") else "postgresql",
    )

    # 自动催办：每小时检查一轮（同一天同一提醒只发一次）
    import asyncio

    from app.services.reminders import run_reminders

    async def _reminder_loop():
        # 运维：跨进程租约，多实例 / 多 worker 下只有一个进程真正执行催办
        while True:
            try:
                with SessionLocal() as lease_db:
                    acquired = try_acquire(lease_db, "reminders", 3300)
                if acquired:
                    try:
                        with SessionLocal() as work_db:
                            run_reminders(work_db)
                    finally:
                        with SessionLocal() as done_db:
                            release_lease(done_db, "reminders")
            except Exception:
                logger.exception("自动催办执行失败（不影响主服务）")
            await asyncio.sleep(3600)

    task = asyncio.create_task(_reminder_loop())
    yield
    task.cancel()
    logger.info("Hanpei ERP 已停止")


app = FastAPI(title=settings.app_name, lifespan=lifespan)


@app.middleware("http")
async def upload_size_guard(request: Request, call_next):
    """只读取 Content-Length 请求头做大小预检，绝不读 body（避免破坏幂等中间件）。"""
    ctype = request.headers.get("content-type", "")
    if request.method in ("POST", "PUT", "PATCH") and "multipart/form-data" in ctype:
        try:
            length = int(request.headers.get("content-length") or 0)
        except ValueError:
            length = 0
        # 留出 multipart 边界与表单字段开销
        if length > MAX_UPLOAD_BYTES + 64 * 1024:
            return JSONResponse(status_code=413, content={"detail": "上传文件过大（上限 20 MB）"})
    return await call_next(request)


@app.middleware("http")
async def idempotency(request: Request, call_next):
    """P2：写接口幂等。只处理 JSON 响应，绝不吞掉 PDF/文件流。

    注意：访问日志中间件不读 request/response body，避免与此处的
    body_iterator 消费互相干扰。
    """
    key = request.headers.get("Idempotency-Key")
    if (not key or request.method not in ("POST", "PUT", "PATCH", "DELETE")
            or not request.url.path.startswith("/api/")):
        return await call_next(request)

    with SessionLocal() as db:
        hit = db.query(IdempotencyKey).filter_by(idempotency_key=key).first()
        if hit:
            return JSONResponse(
                content=hit.response_json or {"message": "重复请求已忽略"},
                status_code=200,
            )

    response = await call_next(request)
    ctype = (response.headers.get("content-type") or "").split(";")[0].strip()
    if not ctype.startswith("application/json"):
        return response  # PDF / Excel / 文件响应不参与幂等缓存

    chunks = b""
    async for chunk in response.body_iterator:
        chunks += chunk
    if response.status_code < 400:
        try:
            payload = json.loads(chunks.decode("utf-8"))
        except Exception:
            payload = {"message": "ok"}
        with SessionLocal() as db:
            try:
                db.add(IdempotencyKey(
                    idempotency_key=key,
                    endpoint=request.url.path,
                    user_name="",
                    response_json=payload,
                ))
                db.commit()
            except Exception:
                db.rollback()
    headers = {k: v for k, v in response.headers.items()
               if k.lower() not in ("content-length", "content-type")}
    return Response(content=chunks, status_code=response.status_code,
                    headers=headers, media_type=ctype)


@app.middleware("http")
async def access_log(request: Request, call_next):
    """结构化访问日志。注意：绝不读取请求/响应体。"""
    started = time.perf_counter()
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        logger.info(
            "%s %s -> %s %.1fms",
            request.method,
            request.url.path,
            response.status_code,
            (time.perf_counter() - started) * 1000,
        )
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    fields = ", ".join(str((err.get("loc") or ["?"])[-1]) for err in exc.errors()[:5])
    return JSONResponse(
        status_code=422,
        content={"detail": f"请求参数不合法：{fields or '字段缺失或格式错误'}", "code": 422},
    )


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception):
    logger.error(
        "unhandled error %s %s: %s",
        request.method,
        request.url.path,
        exc,
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "服务端内部错误，请联系管理员并查看服务端日志", "code": 500},
    )


_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()] or ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(categories.router)
app.include_router(customers.router)
app.include_router(quotations.router)
app.include_router(orders.router)
app.include_router(purchase.router)
app.include_router(stocktake.router)
app.include_router(finance.router)
app.include_router(system.router)
app.include_router(documents.router)
app.include_router(crm.router)
app.include_router(reports.router)
app.include_router(asset.router)
app.include_router(export.router)
app.include_router(growth.router)
app.include_router(mail.router)
app.include_router(inquiry.router)
app.include_router(portal.router)
app.include_router(search.router)
app.include_router(guards.router)
app.include_router(price_rules.router)

# ---- 健康检查 / 版本：必须注册在 SPA 通配符之前 ----
@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": VERSION,
        "database": "sqlite" if settings.database_url.startswith("sqlite") else "postgresql",
    }


@app.get("/api/system/version")
def version():
    return {"version": VERSION, "app": settings.app_name}


# ---- 前端静态托管：单端口独立运行（桌面客户端/内网部署直接指向后端端口即可） ----
_DIST = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "frontend",
    "dist",
)


@app.get("/{full_path:path}")
async def spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")
    if full_path:
        f = os.path.join(_DIST, full_path)
        if os.path.isfile(f):
            return FileResponse(f)
    index = os.path.join(_DIST, "index.html")
    if os.path.isfile(index):
        return FileResponse(index)
    raise HTTPException(status_code=404, detail="frontend not built")
