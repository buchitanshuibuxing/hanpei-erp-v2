"""new-erp 一键回归：自动起临时服务 → 跑端到端测试 → 关服务 → 汇总。

与 hanpei-erp v1.0.4 的 scripts/run_all.py 同一口径：CI 与人工共用一个入口。
测试是 HTTP 型（urllib），因此这里负责起停服务、准备干净的临时 SQLite 库并注入种子数据。

用法：
    python scripts/run_all.py             # 核心套件（默认，必须全绿）
    python scripts/run_all.py --all       # 全部 29 套
    python scripts/run_all.py --port 8019 # 换端口
"""
import argparse
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
SCRIPTS = ROOT / "scripts"
PY = sys.executable

CORE_TESTS = [
    "test_quote_flow",
    "test_order_flow",
    "test_purchase_flow",
    "test_crm_flow",
    "test_doc_template",
    "test_finance_flow",
    "test_stock_import",
    "test_stocktake_return",
    "test_price_memory",
    "test_price_memory_guards",
    "test_price_rules",
    "test_ops_guards",
    "test_scope_flow",
    "test_approval_flow",
    "test_pl_flow",
    "test_portal_flow",
    "test_p2_guards",
    "test_p0_guards",
]


def discover():
    return sorted(p.stem for p in SCRIPTS.glob("test_*.py"))


def wait_health(base, proc, timeout=40):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base + "/api/health", timeout=2) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            if proc.poll() is not None:
                return False
        time.sleep(0.25)
    return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="跑全部测试套件")
    ap.add_argument("--port", type=int, default=int(os.environ.get("ERP_TEST_PORT", "8018")))
    ap.add_argument("--list", action="store_true", help="只列出测试套件")
    args = ap.parse_args()

    names = discover()
    if args.list:
        print("\n".join(names))
        return 0
    selected = names if args.all else [n for n in CORE_TESTS if (SCRIPTS / f"{n}.py").exists()]

    db = Path(tempfile.gettempdir()) / f"nerp_regression_{args.port}.db"
    for suffix in ("", "-wal", "-shm"):
        try:
            Path(str(db) + suffix).unlink()
        except FileNotFoundError:
            pass

    base = f"http://127.0.0.1:{args.port}"
    env = os.environ.copy()
    env.update({
        "DATABASE_URL": "sqlite:///" + db.as_posix(),
        "ERP_BASE_URL": base,
        "BOOTSTRAP_ADMIN": "admin",
        "BOOTSTRAP_PASSWORD": "admin123",
        "LOG_LEVEL": "WARNING",
    })

    print(f"==> 准备临时数据库 {db}")
    seed = subprocess.run(
        [PY, "seed.py"], cwd=BACKEND, env=env, capture_output=True,
        text=True, encoding="utf-8", errors="replace", timeout=120,
    )
    if seed.returncode != 0:
        print("种子数据初始化失败：", (seed.stderr or seed.stdout)[-800:])
        return 2

    proc = subprocess.Popen(
        [PY, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
         "--port", str(args.port), "--log-level", "warning"],
        cwd=BACKEND, env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    try:
        if not wait_health(base, proc):
            print("服务启动失败（health 未就绪）")
            return 3

        fixture = subprocess.run(
            [PY, str(SCRIPTS / "fixtures.py")], cwd=BACKEND, env=env,
            capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=120,
        )
        if fixture.returncode != 0:
            print("回归夹具失败：", ((fixture.stdout or "") + (fixture.stderr or ""))[-800:])
            return 4
        print(f"==> 夹具就绪：{fixture.stdout.strip()}")
        print(f"==> 服务就绪 {base}，开始 {len(selected)} 套测试\n")

        results = []
        for name in selected:
            started = time.perf_counter()
            try:
                run = subprocess.run(
                    [PY, str(SCRIPTS / f"{name}.py")], cwd=BACKEND, env=env,
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=180,
                )
                ok = run.returncode == 0
                detail = ((run.stdout or "") + "\n--- stderr ---\n" + (run.stderr or "")).strip()[-1500:]
            except subprocess.TimeoutExpired:
                ok, detail = False, "超时 180s"
            results.append((name, ok, detail, time.perf_counter() - started))
            print(f"  {'PASS' if ok else 'FAIL'}  {name:<32} {time.perf_counter() - started:5.1f}s")

        passed = sum(1 for _, ok, _, _ in results if ok)
        print(f"\n==> {passed}/{len(results)} 通过")
        for name, ok, detail, _ in results:
            if not ok:
                print(f"\n--- {name} 失败详情 ---\n{detail}")
        return 0 if passed == len(results) else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
        for suffix in ("", "-wal", "-shm"):
            try:
                Path(str(db) + suffix).unlink()
            except (FileNotFoundError, PermissionError):
                pass


if __name__ == "__main__":
    sys.exit(main())
