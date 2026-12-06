import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""MCP 服务器 / 官网深挖 / Agent 任务测试。用法：python test_agent_mcp_flow.py"""
import json
import subprocess
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
PY = sys.executable
MCP = os.path.join(ROOT, "backend", "mcp_server.py")


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        html = """<html><body>
        <h1>Al-Noor Auto Parts Wholesale</h1>
        <a href="mailto:sales@alnoor.example">sales@alnoor.example</a>
        <a href="https://wa.me/966501234567">WhatsApp</a>
        <a href="https://facebook.com/alnoor.parts">Facebook</a>
        <p>Water pump, brake pads, filters wholesale supplier</p>
        </body></html>"""
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode())

    def log_message(self, *a):
        pass


def main():
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]

    # 1. MCP 服务器（stdio JSON-RPC）
    proc = subprocess.Popen([PY, MCP], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
    msgs = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "capture_text", "arguments": {"text": "Mohammed +966 50 999 8888 wholesale pumps"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "search_products", "arguments": {"keyword": "25100-03011"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "save_leads", "arguments": {"rows": [{"contact_name": "MCP客户", "whatsapp": "+966500000001", "customer_type": "WHOLESALE"}]}}},
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "list_leads", "arguments": {"customer_type": "WHOLESALE", "keyword": "MCP客户"}}},
        {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "list_orders", "arguments": {"keyword": "SO"}}},
        {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "finance_overview", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "delete_order", "arguments": {"id": 1}}},
        {"jsonrpc": "2.0", "id": 10, "method": "tools/call", "params": {"name": "list_customers", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 11, "method": "tools/call", "params": {"name": "get_stock", "arguments": {"keyword": "水泵"}}},
    ]
    out = proc.communicate("\n".join(json.dumps(m) for m in msgs) + "\n", timeout=60)[0]
    proc.terminate()
    results = {}
    for ln in out.splitlines():
        try:
            r = json.loads(ln)
            if r.get("id"):
                results[r["id"]] = r.get("result")
        except json.JSONDecodeError:
            print("NON-JSON LINE:", repr(ln[:120]))
            continue
    tools = [t["name"] for t in results[2]["tools"]]
    for k in (3, 4, 5, 6, 7, 8, 9, 10, 11):
        if k not in results or not results[k] or not results[k].get("content"):
            print(f"MISSING RESULT {k}: {results.get(k)}")
    cap = json.loads(results[3]["content"][0]["text"])
    prod = json.loads(results[4]["content"][0]["text"])
    saved = json.loads(results[5]["content"][0]["text"])
    listed = json.loads(results[6]["content"][0]["text"])
    orders = json.loads(results[7]["content"][0]["text"])
    fin = json.loads(results[8]["content"][0]["text"])
    denied = results[9]
    custs = json.loads(results[10]["content"][0]["text"])
    stock = json.loads(results[11]["content"][0]["text"])
    print(f"mcp tools: {tools}")
    assert "capture_text" in tools and "list_orders" in tools and len(tools) == 10
    assert "delete_order" not in tools and "update_order" not in tools, "MCP 不得暴露写入工具（获客除外）"
    assert cap["rows"][0]["customer_type"] == "WHOLESALE" and "966" in cap["rows"][0]["whatsapp"]
    assert prod["rows"] and prod["rows"][0]["code"] == "HP-0001"
    assert saved["created"] == 1 and listed["rows"][0]["contact_name"] == "MCP客户"
    assert isinstance(orders["rows"], list) and fin["total"] > 0
    assert denied.get("isError") and "unknown tool" in denied["content"][0]["text"], "非白名单工具必须拒绝"
    assert isinstance(custs.get("rows"), list) and isinstance(stock.get("rows"), list), f"custs={str(custs)[:120]} stock={str(stock)[:120]}"
    print("mcp read tools ok; write policy enforced (delete_order rejected)")

    # 2. 官网深挖（本地 HTTP 模拟客户官网）
    srv = HTTPServer(("127.0.0.1", 0), Page)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    r = call("/api/growth/enrich", "POST", {"rows": [{"contact_name": "Al-Noor", "website": f"http://127.0.0.1:{port}/"}]}, token)
    row = r["rows"][0]
    print(f"enrich: email={row.get('email')} whatsapp={row.get('whatsapp')} fb={row.get('facebook')} cats={row.get('interest_products')} enriched={row['enriched']}")
    assert row["enriched"] and row["email"] == "sales@alnoor.example"
    assert "966501234567" in row["whatsapp"] and "facebook.com" in row["facebook"]
    assert "水泵" in row["interest_products"]
    srv.shutdown()
    print("website enrich: ok")

    # 3. Agent 任务：未配 LLM → 友好报错
    try:
        call("/api/growth/agent-run", "POST", {"task": "test"}, token)
        raise AssertionError("未配 LLM 应报错")
    except urllib.error.HTTPError as e:
        assert e.code == 400 and "LLM" in json.loads(e.read())["detail"]
    print("agent without llm -> friendly error ok")

    # 4. Maps 一键采集：外部可选能力（依赖 Docker），只验证接口不炸、任务状态可查询。
    #    本地无 Docker 时任务立即 error；CI runner 自带 Docker，任务可能长时间 running
    #    （还会尝试拉取采集镜像）。两者都合法，不把它作为回归闸门。
    r = call("/api/growth/maps-collect", "POST", {"query": "auto parts wholesale", "location": "Jeddah"}, token)
    assert r.get("job_id") and r.get("status") == "running", r
    import time as _t

    j = None
    for _ in range(10):
        j = call(f"/api/growth/maps-collect/{r['job_id']}", token=token)
        if j.get("status") in ("done", "error"):
            break
        _t.sleep(0.5)
    print(f"maps-collect job: status={j['status']} msg={j.get('message', '')[:60]}")
    assert j["status"] in ("done", "error", "running"), j
    if j["status"] == "error":
        msg = j.get("message", "")
        assert "Docker" in msg or "采集" in msg or "失败" in msg, j

    print("ALL OK - agent & mcp flow passed")


if __name__ == "__main__":
    main()
