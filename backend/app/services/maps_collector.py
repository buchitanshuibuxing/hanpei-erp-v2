"""gosom/google-maps-scraper 一键驱动：输入关键词+城市 → 跑采集器 → 解析结果 CSV。"""
import csv
import io
import os
import shutil
import subprocess
import threading

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
JOBS_DIR = os.path.join(BASE_DIR, "data", "maps_jobs")

# 官方镜像一行命令；{jobdir} 会被替换为任务目录
DEFAULT_CMD = (
    "docker run --rm -v {jobdir}:/out gosom/google-maps-scraper "
    "-input /out/queries.txt -results /out/results.csv -exit-on-inactivity 1m"
)

JOBS: dict[str, dict] = {}


def _parse_csv(text: str) -> list[dict]:
    reader = csv.reader(io.StringIO(text))
    header = [h.strip().lower() for h in next(reader, [])]
    idx = {h: i for i, h in enumerate(header)}
    rows = []
    for row in reader:
        def cell(*names):
            for n in names:
                if n in idx and idx[n] < len(row):
                    return row[idx[n]].strip()
            return ""

        name = cell("name", "title", "business name")
        if not name:
            continue
        low = name.lower()
        rows.append({
            "contact_name": name,
            "company": name,
            "whatsapp": cell("phone", "telephone", "phone_number"),
            "phone": cell("phone", "telephone", "phone_number"),
            "facebook": cell("facebook", "fb"),
            "customer_type": "WHOLESALE" if any(k in low for k in ("wholesale", "distributor", "dealer", "supplier", "spare")) else "UNKNOWN",
            "country": cell("address", "city", "country"),
            "interest_products": cell("category", "type", "service"),
            "note": (cell("website", "url") + " " + cell("address")).strip()[:200],
            "channel": "MAP",
        })
    return rows


def start_job(job_id: str, query: str, location: str, max_results: int, cmd_template: str = ""):
    """后台线程执行采集任务。"""
    def _work():
        try:
            if not shutil.which("docker"):
                JOBS[job_id] = {"status": "error", "rows": [], "message": "未检测到 Docker：请先安装 Docker Desktop（或在服务器上安装 docker.io）后重试；也可用「导入 CSV」方式"}
                return
            jobdir = os.path.join(JOBS_DIR, job_id)
            os.makedirs(jobdir, exist_ok=True)
            line = f"{query};{location}" if location else query
            with open(os.path.join(jobdir, "queries.txt"), "w", encoding="utf-8") as f:
                f.write(line + "\n")
            cmd = (cmd_template or DEFAULT_CMD).format(jobdir=jobdir)
            proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=600)
            csv_path = os.path.join(jobdir, "results.csv")
            if not os.path.exists(csv_path):
                JOBS[job_id] = {"status": "error", "rows": [], "message": f"采集器未产出结果：{(proc.stderr or proc.stdout or '')[:300]}"}
                return
            with open(csv_path, encoding="utf-8-sig", errors="replace") as f:
                rows = _parse_csv(f.read())
            JOBS[job_id] = {"status": "done", "rows": rows[:max_results], "message": f"采集到 {len(rows)} 个商家"}
        except subprocess.TimeoutExpired:
            JOBS[job_id] = {"status": "error", "rows": [], "message": "采集超时（10 分钟），请缩小城市/关键词范围"}
        except Exception as e:
            JOBS[job_id] = {"status": "error", "rows": [], "message": f"采集失败：{e}"}

    JOBS[job_id] = {"status": "running", "rows": [], "message": ""}
    threading.Thread(target=_work, daemon=True).start()
