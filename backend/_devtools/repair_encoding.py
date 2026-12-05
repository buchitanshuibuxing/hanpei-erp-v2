"""乱码修复（最终版）：PowerShell GBK 误解码的逆向重建。

模型（经受控样本验证）：
  - GBK 流式解码：ASCII 单字节直通；高位引导字节 + 1 字节成对解码；
    非法对（如"字符尾字节+换行"）消耗 2 字节并输出 1 个替换字符（?/�/PUA 等）。
  - 逆向：乱码字符 -> .NET GBK 解码反查 2 字节；替换字符 -> 2 字节搜索（UTF-8 合法性剪枝）。
  - 有歧义时按语法校验（ast.parse）回环重搜：失败则禁止该回退点组合重试。
"""
import ast
import base64
import json
import os
import sys

sys.setrecursionlimit(500000)
MAP = {
    int(k): base64.b64decode(v)
    for k, v in json.load(open(r"C:\harness\new-erp\output\gbk_reverse_map.json", encoding="utf-8-sig")).items()
}
FALLBACK_CHARS = {"?", "\ufffd", "\u20ac", "\u00b0", "\u00bf", "\u00e9", "\u00fc", "\u00a0"}
FILES = sys.argv[1:] or ["crm.py", "customers.py", "export.py", "orders.py", "quotations.py", "search.py"]
FILES = [os.path.join(r"C:\harness\new-erp\backend\app\api", f) if not os.path.isabs(f) else f for f in FILES]


def valid_utf8_prefix(buf: bytearray) -> bool:
    i, n = 0, len(buf)
    while i < n:
        b = buf[i]
        if b < 0x80:
            i += 1
            continue
        if 0xC2 <= b <= 0xDF:
            need = 1
        elif 0xE0 <= b <= 0xEF:
            need = 2
        elif 0xF0 <= b <= 0xF4:
            need = 3
        else:
            return False
        if i + need >= n:
            for j in range(1, n - i):
                if not (0x80 <= buf[i + j] <= 0xBF):
                    return False
            return True
        for j in range(1, need + 1):
            if not (0x80 <= buf[i + j] <= 0xBF):
                return False
        i += need + 1
    return True


def rebuild(text: str):
    banned: set = set()

    def solve():
        out = bytearray()
        choices = {}

        def dfs(i: int) -> bool:
            if i == len(text):
                return True
            ch = text[i]
            o = ord(ch)
            if ch in FALLBACK_CHARS:
                b1_order = list(range(0x80, 0xC0)) + [b for b in range(0xC0, 0x100) if b >= 0x81] + list(range(0x00, 0x80))
                b2_order = list(range(0x20, 0x7F)) + list(range(0x00, 0x20)) + list(range(0x80, 0x100))
                cand = [bytes([b1, b2]) for b1 in b1_order for b2 in b2_order]
            elif o < 128:
                cand = [bytes([o])]
            elif o in MAP:
                cand = [MAP[o]]
            else:
                try:
                    cand = [ch.encode("cp936")]
                except Exception:
                    return False
            for b in cand:
                if (i, b) in banned:
                    continue
                out.extend(b)
                if ch in FALLBACK_CHARS:
                    choices[i] = b
                if valid_utf8_prefix(out) and dfs(i + 1):
                    return True
                del out[len(out) - len(b):]
                if ch in FALLBACK_CHARS:
                    choices.pop(i, None)
            return False

        if dfs(0):
            return bytes(out), choices
        return None, None

    for attempt in range(60):
        raw, choices = solve()
        if raw is None:
            return None, f"exhausted after {attempt} tries"
        try:
            fixed = raw.decode("utf-8", errors="strict")
            ast.parse(fixed)
            return fixed, None
        except (UnicodeDecodeError, SyntaxError) as e:
            # 禁止最近一次所有回退点选择中“最后几个”的组合，逼出下一组解
            for pos in sorted(choices.keys(), reverse=True)[:1]:
                banned.add((pos, choices[pos]))
            last_err = e
        if attempt == 59:
            return None, f"syntax-invalid after tries: {last_err}"
    return None, "unreachable"


for f in FILES:
    text = open(f, encoding="utf-8", errors="replace").read()
    try:
        ast.parse(text)
        print(os.path.basename(f), "already valid, skip")
        continue
    except SyntaxError:
        pass
    fixed, err = rebuild(text)
    if err:
        print(os.path.basename(f), "FAIL", str(err)[:120].encode("ascii", "replace").decode())
        continue
    open(f, "wb").write(fixed.encode("utf-8"))
    print(os.path.basename(f), "REPAIRED ok")
