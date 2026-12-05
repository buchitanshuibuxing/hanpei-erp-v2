"""Material/Growth 批量翻页 + Reports/System 版式微调。"""
import re

def insert_pagers(path, vfor_map, helper_anchor, helper_code):
    lines = open(path, encoding="utf-8").read().splitlines()
    closes = [i for i, ln in enumerate(lines) if "</table>" in ln]
    out = list(lines)
    for idx in reversed(closes):
        vfor = None
        for j in range(idx, max(0, idx - 25), -1):
            m = re.search(r'v-for="([^"]+)"', lines[j])
            if m:
                vfor = m.group(1)
                break
        hit = None
        for k in vfor_map:
            if k == "_subs":
                continue
            if vfor and k in vfor:
                hit = k
                break
        if not hit:
            continue
        total_expr, page_expr = vfor_map[hit]
        out.insert(idx + 1, f'        <Pager :total="{total_expr}.length" :page="{page_expr}" :size="10" @update:page="{page_expr} = $event" />')
    text = "\n".join(out) + "\n"
    # v-for 换切片（直接字符串替换表）
    for old, new in vfor_map.get("_subs", {}).items():
        text = text.replace(old, new)
    text = text.replace(helper_anchor, helper_anchor + "\n" + helper_code, 1)
    open(path, "wb").write(text.encode("utf-8"))
    print(path.split("\\")[-1], "paged")

HELPER = """
const pg = reactive({})
function paged(list, key, size = 10) {
  const arr = Array.isArray(list) ? list : []
  if (!pg[key]) pg[key] = 1
  return arr.slice((pg[key] - 1) * size, pg[key] * size)
}
"""

# ---- Material.vue：发帖记录 posts ----
insert_pagers(
    r"C:\harness\new-erp\frontend\src\views\Material.vue",
    {
        "p in posts": ("posts", "pg.posts"),
        "_subs": {'v-for="p in posts"': 'v-for="p in paged(posts, \'pg.posts\')"'},
    },
    "import { onMounted, reactive, ref } from 'vue'",
    HELPER,
)

# ---- Growth.vue：客户名录 leads + 海关 customs ----
insert_pagers(
    r"C:\harness\new-erp\frontend\src\views\Growth.vue",
    {
        "l in filtered": ("filtered", "pg.leads"),
        "r in customs": ("customs", "pg.customs"),
        "_subs": {
            'v-for="l in filtered"': 'v-for="l in paged(filtered, \'pg.leads\')"',
            'v-for="r in customs"': 'v-for="r in paged(customs, \'pg.customs\')"',
        },
    },
    "import { computed, onMounted, reactive, ref } from 'vue'",
    HELPER,
)
