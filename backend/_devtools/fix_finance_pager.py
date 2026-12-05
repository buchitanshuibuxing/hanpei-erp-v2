"""Finance.vue 批量插入翻页：按每个 </table> 前最近的 v-for 判断属于哪个列表。"""
import re

P = r"C:\harness\new-erp\frontend\src\views\Finance.vue"
lines = open(P, encoding="utf-8").read().splitlines()

MAP = {
    "b in bills": ('bills', 'pg.bills'),
    "r in recon": ('recon', 'pg.recon'),
    "p in profits": ('profits', 'pg.profits'),
    "c in commission.rows": ('commission.rows', 'pg.comm'),
    "c in claims": ('claims', 'pg.claims'),
    "r in rebates": ('rebates', 'pg.rebates'),
}

# 找每个 </table>，向上找最近 v-for
closes = [i for i, ln in enumerate(lines) if ln.strip() == "</table>"]
out = list(lines)
for idx in reversed(closes):
    vfor = None
    for j in range(idx, max(0, idx - 25), -1):
        m = re.search(r'v-for="([^"]+)"', lines[j])
        if m:
            vfor = m.group(1)
            break
    key = None
    for k in MAP:
        if vfor and k in vfor:
            key = k
            break
    if not key:
        continue
    total_expr, page_expr = MAP[key]
    indent = "        "
    pager = f'{indent}<Pager :total="{total_expr}.length" :page="{page_expr}" :size="10" @update:page="{page_expr} = $event" />'
    out.insert(idx + 1, pager)

# v-for 改切片函数
subs = {
    'v-for="b in bills"': 'v-for="b in paged(bills, \'bills\')"',
    'v-for="r in recon"': 'v-for="r in paged(recon, \'recon\')"',
    'v-for="p in profits"': 'v-for="p in paged(profits, \'profits\')"',
    'v-for="c in commission.rows"': 'v-for="c in paged(commission.rows, \'comm\')"',
    'v-for="c in claims"': 'v-for="c in paged(claims, \'claims\')"',
    'v-for="r in rebates"': 'v-for="r in paged(rebates, \'rebates\')"',
}
text = "\n".join(out) + "\n"
for a, b in subs.items():
    text = text.replace(a, b)

# 脚本区插入 pg/paged（放在 import 区后）
helper = """
const pg = reactive({ bills: 1, recon: 1, profits: 1, comm: 1, claims: 1, rebates: 1 })
function paged(list, key, size = 10) {
  const arr = Array.isArray(list) ? list : []
  return arr.slice((pg[key] - 1) * size, pg[key] * size)
}
"""
text = text.replace("import { confirmBox, toast } from '../ui'", "import { confirmBox, toast } from '../ui'\n" + helper, 1)

open(P, "wb").write(text.encode("utf-8"))
import ast  # not for vue; just syntax of nothing
print("Finance.vue pagers inserted")
