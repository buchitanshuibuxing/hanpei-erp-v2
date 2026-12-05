"""残余体检：乱码字符行 + 注释吞代码行。"""
import os
import re

GARBLE = re.compile(r"[\uE000-\uF8FF\uFFE0-\uFFEF\u20AC]|\?[,;:)\"]|锛|閿|鐨|銝|鈥|鐢|鍣|椋|鍗|纭|鏂|鐨")
CODE_IN_COMMENT = re.compile(r"#.*\S\s{2,}(q = |db\.|raise |return |audit\(|notify\(|_set_status|changes\.|s\.total|import |from )")

for root in (r"C:\harness\new-erp\backend\app",):
    for d, _, fs in os.walk(root):
        for f in sorted(fs):
            if not f.endswith(".py"):
                continue
            p = os.path.join(d, f)
            for i, ln in enumerate(open(p, encoding="utf-8", errors="replace").read().splitlines()):
                if GARBLE.search(ln):
                    s = "".join(ch if (ord(ch) < 128 or 0x4E00 <= ord(ch) <= 0x9FFF) else "[X]" for ch in ln)
                    print("GARBLE", os.path.relpath(p, root), i + 1, s[:110])
                if CODE_IN_COMMENT.search(ln):
                    s = "".join(ch if (ord(ch) < 128 or 0x4E00 <= ord(ch) <= 0x9FFF) else "[X]" for ch in ln)
                    print("COMMENT-SWALLOW", os.path.relpath(p, root), i + 1, s[:110])
print("scan done")
