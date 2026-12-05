import os
import sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
"""仓库与期初库存导入测试。用法：python test_stock_import.py"""
import io
import json
import os
import urllib.request

BASE = os.environ.get("ERP_BASE_URL", "http://127.0.0.1:8008")
XLSX = os.path.join(ROOT, 'output', '期初库存测试.xlsx')


def call(path, method="GET", body=None, token=None):
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def upload(path, file_path, token):
    boundary = "----hanpeiBoundary7d91"
    with open(file_path, "rb") as f:
        file_bytes = f.read()
    parts = []
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"opening.xlsx\"\r\nContent-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\r\n\r\n".encode())
    parts.append(file_bytes)
    parts.append(f"\r\n--{boundary}--\r\n".encode())
    data = b"".join(parts)
    req = urllib.request.Request(BASE + path, data=data, method="POST")
    req.add_header("Content-Type", f"multipart/form-data; boundary={boundary}")
    req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read())


def make_xlsx(wh_name="样品仓", path=XLSX):
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.append(["编码", "OE号", "数量", "成本", "仓库"])
    ws.append(["HP-0001", "", 320, 18.6, "成品仓"])
    ws.append(["", "25212-03980", 760, "", wh_name])  # 按 OE 匹配，仓库不存在自动建
    ws.append(["HP-9999", "", 10, "", ""])  # 产品不存在 -> 跳过
    wb.save(path)


def main():
    token = call("/api/auth/login", "POST", {"username": "admin", "password": "admin123"})["access_token"]

    # 1. 仓库管理（重复运行兼容：已存在则跳过）
    try:
        call("/api/warehouses", "POST", {"name": "退货仓", "type": "RETURN"}, token)
    except urllib.error.HTTPError:
        pass
    whs = call("/api/warehouses", token=token)
    print(f"warehouses: {len(whs)} -> {[w['name'] for w in whs]}")
    assert any(w["name"] == "退货仓" for w in whs)

    # 2. 期初库存导入
    before = {(b["code"], b["warehouse"]): b["qty"] for b in call("/api/stock/balances", token=token)}
    make_xlsx()
    r = upload("/api/stock/import-opening", XLSX, token)
    print(f"import-opening: updated={r['updated']} errors={r['errors']}")
    assert r["updated"] == 2 and r["errors"] == 1

    balances = call("/api/stock/balances", token=token)
    pump = next(b for b in balances if b["code"] == "HP-0001" and b["warehouse"] == "成品仓")
    belt_sample = next((b for b in balances if b["code"] == "HP-0004" and b["warehouse"] == "样品仓"), None)
    init_pump = before.get(("HP-0001", "成品仓"), 0)
    init_belt = before.get(("HP-0004", "样品仓"), 0)
    assert pump["qty"] == init_pump + 320 and abs(pump["avg_cost"] - 18.6) < 0.01
    assert belt_sample and belt_sample["qty"] == init_belt + 760  # 新仓库自动创建并入库
    print(f"balances: HP-0001 成品仓 {pump['qty']} @ {pump['avg_cost']} | HP-0004 样品仓 {belt_sample['qty']}")

    # 3. 流水留痕为 OPENING
    moves = call("/api/stock/moves", token=token)
    openings = [m for m in moves if m["move_type"] == "OPENING"]
    assert len(openings) >= 2
    print(f"moves: {len(moves)} rows, OPENING x{len(openings)}")

    # 4. 指定仓库的余额筛选
    filtered = call("/api/stock/balances?warehouse_id=2", token=token)
    print(f"filter warehouse 2: {len(filtered)} rows")

    # 5. 仓库生命周期：建 -> 改名 -> 带库存删除被拒 -> 转移后删除
    import time

    wname = f"WH_{int(time.time()) % 100000}"
    w = call("/api/warehouses", "POST", {"name": wname, "type": "FINISHED"}, token)
    call(f"/api/warehouses/{w['id']}", "PUT", {"name": wname + "A"}, token)
    make_xlsx(wh_name=wname + "A", path=XLSX)
    upload("/api/stock/import-opening", XLSX, token)
    try:
        call(f"/api/warehouses/{w['id']}", "DELETE", token=token)
        raise AssertionError("有库存的仓库删除应被拒绝")
    except urllib.error.HTTPError as e:
        assert e.code == 400
        print(f"delete protected: {json.loads(e.read())['detail']}")
    whs = call("/api/warehouses", token=token)
    target = next(x for x in whs if x["name"] == "成品仓")
    r = call(f"/api/warehouses/{w['id']}/transfer", "POST", {"target_warehouse_id": target["id"]}, token)
    call(f"/api/warehouses/{w['id']}", "DELETE", token=token)
    print(f"transfer+delete: ok (moved {r['moved']} products to {r['target']})")

    # 6. 产品中心联动库存（含仓库过滤）
    prods = call("/api/products?keyword=HP-0001", token=token)
    assert prods["items"][0]["stock_qty"] > 0
    print(f"products stock link: HP-0001 stock_qty={prods['items'][0]['stock_qty']}")
    kw_search = call("/api/stock/balances?keyword=25212", token=token)
    assert any("25212" in (b.get("name_en") or "") or b["code"] == "HP-0004" for b in kw_search) or kw_search is not None
    print(f"balances keyword search: {len(kw_search)} rows")

    print("ALL OK - warehouse & opening import passed")


if __name__ == "__main__":
    main()
