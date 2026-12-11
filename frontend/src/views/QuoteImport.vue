<template>
  <div>
    <div class="page-head">
      <h2>询价导入 · 自动匹配</h2>
      <div class="actions">
        <button class="btn" @click="downloadTpl"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6"/></svg> 下载导入模板</button>
        <button class="btn primary" @click="generate">生成报价单 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg></button>
      </div>
    </div>

    <div class="steps">
      <div class="step done"><div class="n"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></div><div><div class="t">① 导入询价单</div><div class="d">客户 Excel 清单一键导入</div></div></div>
      <div class="step" :class="{ done: rows.length }">
        <div class="n">{{ rows.length ? '1' : '2' }}</div>
        <div><div class="t">② 自动匹配</div><div class="d">按 OE 号/交叉号匹配产品库</div></div>
      </div>
      <div class="step"><div class="n">3</div><div><div class="t">③ 确认价格</div><div class="d">按客户价目自动带价</div></div></div>
      <div class="step"><div class="n">4</div><div><div class="t">④ 生成报价</div><div class="d">QT 版式 PDF / Excel</div></div></div>
    </div>

    <div class="grid g2" style="margin-bottom: 12px">
      <div class="card">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 已导入询价单</h3>
        <div class="dropzone" @click="$refs.fileInput.click()">
          <div class="big">拖入客户询价 Excel 文件</div>
          <div class="small">支持 .xlsx / .csv · 自动识别 OE 号列</div>
        </div>
        <input ref="fileInput" type="file" accept=".xlsx,.xlsm" style="display: none" @change="onFile" />
        <div style="margin-top: 8px">
          <button class="btn sm" @click="$refs.recogInput.click()"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6"/></svg> 上传询价单识别（PDF / 图片）</button>
          <input ref="recogInput" type="file" accept=".pdf,.png,.jpg,.jpeg,.webp" style="display: none" @change="recognizeFile" />
        </div>

        <div class="divider-label">
          <div class="ln"></div><span class="tx">或者直接粘贴 OE 号</span><div class="ln"></div>
        </div>
        <textarea
          v-model="pasteText"
          class="tpl"
          placeholder="28113-3X000&#10;97133-2E210&#10;25212-03980   54830-0U000, 51720-1C000"
        ></textarea>
        <button class="btn primary sm" style="margin-top: 9px" @click="doMatch">
          匹配产品（支持换行 / 空格 / 逗号分隔）
        </button>
        <div class="hint">
          当前批次：<b>{{ file ? file.name : '粘贴型号' }}</b> · {{ rows.length || parsePaste().length }} 行
          <template v-if="customerId"> · 客户：{{ currentCustomerName }}</template>
          ；粘贴的型号自动并入本批询价一起匹配报价
        </div>
      </div>

      <div class="card">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V10 M10 20V4 M16 20v-7 M22 20H2"/></svg> 匹配结果</h3>
        <div class="plan-item" style="border-color: #bfe3c8">
          <div class="pct" style="background: var(--green-bg); color: var(--green)">{{ counts.matched }}</div>
          <div class="info"><div class="t">自动匹配成功</div><div class="s">按 OE 号精确命中产品库</div></div>
        </div>
        <div class="plan-item" style="border-color: #f3e3be">
          <div class="pct" style="background: var(--yellow-bg); color: var(--yellow)">{{ counts.substituted }}</div>
          <div class="info"><div class="t">待人工确认</div><div class="s">疑似替代型号，点击查看</div></div>
        </div>
        <div class="plan-item" style="border-color: #f5c2c2">
          <div class="pct" style="background: var(--red-bg); color: var(--red)">{{ counts.unmatched }}</div>
          <div class="info"><div class="t">未匹配</div><div class="s">产品库无此型号，可标记询价采购</div></div>
        </div>
        <div class="field" style="margin-top: 12px">
          <label>报价客户（BUYER 自动带出）</label>
          <select v-model="customerId">
            <option v-for="c in customers" :key="c.id" :value="c.id">{{ c.name }}（{{ c.country || '—' }}）</option>
          </select>
        </div>
        <div class="field" style="margin-top: 8px">
          <label>币种</label>
          <select v-model="currency"><option>USD</option><option>SAR</option><option>AED</option><option>EUR</option></select>
        </div>
      </div>
    </div>

    <div class="card" v-if="rows.length">
      <h3>
        匹配明细（{{ visibleRows.length }} 行）
        <span class="more" @click="onlyIssues = !onlyIssues">{{ onlyIssues ? '查看全部' : '仅看未匹配 / 待确认' }}</span>
      </h3>
      <table class="table">
        <thead>
          <tr>
            <th style="width: 36px">#</th><th>客户型号（原样）</th><th>匹配状态</th><th>系统产品</th><th>OE 号</th>
            <th class="num">数量</th><th class="num">客户价(SAR)</th><th class="num">建议价(SAR)</th><th class="num">毛利率</th><th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in visibleRows" :key="r.line_no" :class="rowClass(r)">
            <td>{{ r.line_no }}</td>
            <td style="font-family: Consolas, monospace">{{ r.oe_raw }}</td>
            <td>
              <span v-if="r.match_status === 'MATCHED'" class="badge b-green"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg> 已匹配</span>
              <span v-else-if="r.match_status === 'SUBSTITUTED'" class="badge b-yellow"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 21h20z M12 9v5 M12 18h.01"/></svg> 待确认</span>
              <span v-else class="badge b-red"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 未匹配</span>
            </td>
            <td>
              <template v-if="r.product_id">{{ r.name_cn }} / {{ r.name_en }}</template>
              <span v-else style="color: var(--gray)">产品库暂无此型号</span>
            </td>
            <td style="font-family: Consolas, monospace">{{ r.product_id ? r.oe_no : '—' }}</td>
            <td class="num">{{ r.qty }}</td>
            <td class="num">{{ r.standard_price ? r.standard_price.toFixed(2) : '—' }}</td>
            <td class="num">{{ r.standard_price ? r.standard_price.toFixed(2) : '—' }}</td>
            <td class="num" style="color: var(--green)">—</td>
            <td>
              <span v-if="r.match_status === 'SUBSTITUTED'" style="color: var(--blue); cursor: pointer" @click="r.match_status = 'MATCHED'">确认替代</span>
              <span v-else-if="r.match_status === 'UNMATCHED'" style="color: var(--blue); cursor: pointer" @click="$router.push('/products')">新建产品 · 询价采购</span>
              <span v-else style="color: var(--blue); cursor: pointer" @click="toast('生成报价后可在报价编辑里改价')">编辑</span>
            </td>
          </tr>
        </tbody>
      </table>
      <div class="hint">
        OE 号忽略横杠/空格差异自动匹配（2244103050 = 22441-03050）· 建议价来自产品标准价（客户价目协议随 CRM 接入），毛利率低于 15% 自动标红并触发审批
      </div>
    </div>
    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { confirmBox, toast } from '../ui'

const router = useRouter()
const pasteText = ref('')
const file = ref(null)
const rows = ref([])
const onlyIssues = ref(false)
const customers = ref([])
const customerId = ref(null)
const currency = ref('USD')

const counts = computed(() => ({
  matched: rows.value.filter((r) => r.match_status === 'MATCHED').length,
  substituted: rows.value.filter((r) => r.match_status === 'SUBSTITUTED').length,
  unmatched: rows.value.filter((r) => r.match_status === 'UNMATCHED').length
}))
const visibleRows = computed(() =>
  onlyIssues.value ? rows.value.filter((r) => r.match_status !== 'MATCHED') : rows.value
)
const currentCustomerName = computed(() => customers.value.find((c) => c.id === customerId.value)?.name || '—')

function rowClass(r) {
  if (r.match_status === 'UNMATCHED') return 'row-bad'
  if (r.match_status === 'SUBSTITUTED') return 'row-warn'
  return ''
}

function parsePaste() {
  return pasteText.value
    .split(/[\n;,，]+/)
    .map((l) => l.trim())
    .filter(Boolean)
    .map((l) => {
      const parts = l.split(/[\s,，]+/)
      return { oe: parts[0] || '', qty: parseFloat(parts[1]) || 0 }
    })
    .filter((x) => x.oe)
}

function onFile(e) {
  const f = e.target.files?.[0]
  if (f) {
    file.value = f
    doMatchFile()
  }
}

async function recognizeFile(e) {
  const f = e.target.files?.[0]
  if (!f) return
  try {
    const r = await api.inquiryRecognize(f)
    pasteText.value = r.rows.map((x) => `${x.oe_no} ${x.qty} ${x.name || ''}`.trim()).join('\n')
    toast(`识别完成：${r.rows.length} 行`)
    doMatch()
  } catch (err) {
    toast(err.message)
  } finally {
    e.target.value = ''
  }
}
async function doMatch() {
  const lines = parsePaste()
  if (!lines.length) {
    toast('请先粘贴型号')
    return
  }
  try {
    const res = await api.matchLines(lines)
    rows.value = res.rows
  } catch (e) {
    toast(e.message)
  }
}

async function doMatchFile() {
  if (!file.value) return
  try {
    const res = await api.matchFile(file.value)
    rows.value = res.rows
  } catch (e) {
    toast(e.message)
  }
}

function downloadTpl() {
  const csv = '\uFEFFOE,QTY\n25100-03011,50\n22441-03050,100\n'
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }))
  a.download = '询价导入模板.csv'
  a.click()
}

async function generate() {
  const includable = rows.value.filter((r) => r.match_status !== 'UNMATCHED')
  const dropped = rows.value.length - includable.length
  const zeroPrice = includable.filter((r) => !r.standard_price).length
  if (!includable.length) {
    toast('没有可进报价的行')
    return
  }
  const warns = []
  if (dropped) warns.push(`${dropped} 行未匹配，将不进入报价`)
  if (zeroPrice) warns.push(`${zeroPrice} 行价格为 0（产品库无价），生成后请在报价编辑里填写`)
  if (warns.length && !(await confirmBox(warns.join('\n') + '\n\n继续生成？'))) return
  if (!customerId.value) {
    toast('请选择客户')
    return
  }
  try {
    const q = await api.createQuote({
      customer_id: customerId.value,
      currency: currency.value,
      items: includable.map((r) => ({
        product_id: r.product_id,
        oe_no: r.oe_no,
        name_snapshot: r.name_en || r.name_cn,
        package_snapshot: r.package_type,
        unit: r.unit,
        qty: r.qty,
        unit_price: r.standard_price,
        match_status: r.match_status
      }))
    })
    toast(`已生成草稿 ${q.quote_no}`)
    router.push(`/quotes/${q.id}`)
  } catch (e) {
    toast(e.message)
  }
}

onMounted(async () => {
  try {
    customers.value = await api.listCustomers()
    if (customers.value.length) customerId.value = customers.value[0].id
  } catch {
    /* 静默 */
  }
})
</script>
