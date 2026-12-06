"""运维护栏回归：催办跨进程租约、上传类型白名单、历史数据保留 dry-run/apply。"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8018")
PASSWORD = os.environ.get("BOOTSTRAP_PASSWORD", "admin123")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:200].decode("utf-8", "ignore")


def upload_raw(path, filename, payload=b"dummy", token=None):
    boundary = "----erpopsprobe"
    head = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        "Content-Type: application/octet-stream\r\n\r\n"
    ).encode()
    body = head + payload + f"\r\n--{boundary}--\r\n".encode()
    req = urllib.request.Request(BASE + path, data=body, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read()[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:200]


def main():
    status, login = call("/api/auth/login", "POST", {"username": "admin", "password": PASSWORD})
    assert status == 200, (status, login)
    token = login["access_token"]

    # 1) 上传白名单：可执行文件应被 415 拒绝，合法 xlsx 可进入业务解析
    st, _ = upload_raw("/api/quotations/match-file", "evil.exe", token=token)
    assert st == 415, f"不允许的扩展名应 415，实际 {st}"
    print("  upload whitelist: 415 ok")

    # 2) 租约：同一时刻只允许一个持有者，释放后可再次获取
    db_path = os.path.join(tempfile.gettempdir(), "nerp_lease_probe.db").replace("\\", "/")
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(db_path + suffix)
        except OSError:
            pass
    os.environ["DATABASE_URL"] = "sqlite:///" + db_path
    sys.path.insert(0, BACKEND)
    import app.models  # noqa: F401
    from app.core.lease import release as release_lease, try_acquire
    from app.database import Base, SessionLocal, engine

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        assert try_acquire(db, "reminders", 3600) is True, "首次应取得租约"
    with SessionLocal() as db:
        assert try_acquire(db, "reminders", 3600) is False, "第二个进程不得重复执行催办"
    with SessionLocal() as db:
        release_lease(db, "reminders")
    with SessionLocal() as db:
        assert try_acquire(db, "reminders", 3600) is True, "释放后应可再次取得"
    print("  reminder lease: single-owner ok")

    # 3) 数据保留：dry-run 不删，--apply 只删过期行
    old = (datetime.utcnow() - timedelta(days=400)).isoformat(sep=" ")
    new = datetime.utcnow().isoformat(sep=" ")
    with engine.begin() as conn:
        from sqlalchemy import text
        conn.execute(text("INSERT INTO audit_logs (user_name, action, module, actor_type, ip, ref_type, ref_id, detail, created_at) "
                          "VALUES ('old','OPS','order','user','','','','old', :t)"), {"t": old})
        conn.execute(text("INSERT INTO audit_logs (user_name, action, module, actor_type, ip, ref_type, ref_id, detail, created_at) "
                          "VALUES ('new','OPS','order','user','','','','new', :t)"), {"t": new})
    env = dict(os.environ, DATABASE_URL="sqlite:///" + db_path)
    script = os.path.join(ROOT, "scripts", "purge_old_data.py")
    dry = subprocess.run([sys.executable, script, "--days", "180"], env=env,
                         capture_output=True, text=True)
    assert dry.returncode == 0 and "DRY-RUN" in dry.stdout, dry.stdout + dry.stderr
    with engine.connect() as conn:
        from sqlalchemy import text
        assert conn.execute(text("select count(*) from audit_logs")).scalar() == 2, "dry-run 不得删除"
    apply_ = subprocess.run([sys.executable, script, "--days", "180", "--apply"], env=env,
                            capture_output=True, text=True)
    assert apply_.returncode == 0 and "已删除" in apply_.stdout, apply_.stdout + apply_.stderr
    with engine.connect() as conn:
        from sqlalchemy import text
        assert conn.execute(text("select count(*) from audit_logs")).scalar() == 1, "只应删除过期行"
    print("  data retention: dry-run / apply ok")
    engine.dispose()
    for suffix in ("", "-wal", "-shm"):
        try:
            os.remove(db_path + suffix)
        except OSError:
            pass
    print("PASS 运维护栏：上传白名单 / 催办租约 / 数据保留")


if __name__ == "__main__":
    main()
