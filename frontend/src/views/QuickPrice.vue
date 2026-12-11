<template>
  <div>
    <div class="page-head">
      <h2><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2 4 14h6l-1 8 9-12h-6z"/></svg> 快速查价 <span style="font-size: var(--fs-sm); color: var(--gray); font-weight: 400">— WhatsApp 沟通场景，输入型号秒查价格</span></h2>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <div class="qp-input">
        <input
          v-model="kw"
          placeholder="输入型号即查（支持 OE 号 / 交叉号，忽略横杠空格，回车亦可）…"
          @input="debouncedSearch"
          @keyup.enter="search"
        />
        <button class="btn primary" style="height: 44px; padding: 0 22px" @click="search">查 价</button>
      </div>

      <div v-for="p in results" :key="p.id" class="price-card">
        <div>
          <div class="oe">{{ p.oe_numbers[0]?.oe_no || kw }}</div>
          <div class="nm">{{ p.name_cn }} / {{ p.name_en }}</div>
          <div class="stock">{{ p.package_type || '标准包装' }} · {{ p.unit }}{{ p.carton_qty ? ` · ${p.carton_qty} pcs/箱` : '' }}</div>
        </div>
        <div class="pr">
          <div class="p">{{ p.currency }} {{ Number(p.standard_price).toFixed(2) }}</div>
          <div class="u">标准价（客户协议价随 CRM 接入）</div>
        </div>
        <button class="btn sm primary" @click="addFragment(p)">加入报价片段</button>
      </div>
      <div v-if="searched && !results.length" class="hint" style="color: var(--red)">
        产品库暂无此型号，询价采购？<span style="color: var(--blue); cursor: pointer" @click="$router.push('/products')">新建产品 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg></span>
      </div>
      <div class="hint">回车可连续查多个型号 · 找不到时提示"产品库暂无，询价采购？" · 底价与成本不显示</div>
    </div>

    <div class="grid g2">
      <div class="card">
        <h3>已选型号（报价片段） <span class="more" @click="fragment = []">清空</span></h3>
        <table class="table">
          <thead>
            <tr><th>OE 号</th><th>品名</th><th class="num">数量</th><th class="num">单价</th><th class="num">金额</th><th></th></tr>
          </thead>
          <tbody>
            <tr v-for="(f, i) in fragment" :key="i">
              <td style="font-family: Consolas, monospace">{{ f.oe_no }}</td>
              <td>{{ f.name_snapshot }}</td>
              <td class="num">
                <input v-model.number="f.qty" type="number" min="1" style="width: 64px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" />
              </td>
              <td class="num">{{ f.unit_price.toFixed(2) }}</td>
              <td class="num">{{ (f.qty * f.unit_price).toFixed(2) }}</td>
              <td style="cursor: pointer" @click="fragment.splice(i, 1)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg></td>
            </tr>
          </tbody>
        </table>
        <div style="margin-top: 12px; display: flex; gap: var(--space-2)">
          <button class="btn primary" :disabled="!fragment.length" @click="exportFragment">导出价格片段（简版报价）</button>
          <button class="btn" :disabled="!fragment.length" @click="toFullQuote">转为完整报价单</button>
        </div>
        <div class="hint">导出的简版报价带公司抬头和有效期，可直接截图/发 PDF 给 WhatsApp 客户</div>
      </div>

      <div class="card">
        <h3>最近查价记录</h3>
        <div v-if="!history.length" class="hint" style="margin: 0">查价后这里显示记录</div>
        <div v-for="(h, i) in history" :key="i" class="tl-item">
          <div class="when">{{ h.time }}</div>
          <div class="what"><b>{{ h.oe }}</b> {{ h.name }} <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> {{ h.price }}</div>
        </div>
      </div>
    </div>
    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { toast } from '../ui'

const router = useRouter()
const kw = ref('')
let qpTimer = null
function debouncedSearch() {
  clearTimeout(qpTimer)
  qpTimer = setTimeout(search, 300)
}
const results = ref([])
const searched = ref(false)
const fragment = ref([])
const history = ref([])

async function search() {
  const q = kw.value.trim()
  if (!q) return
  searched.value = true
  try {
    const res = await api.listProducts({ keyword: q, page: 1, size: 5 })
    results.value = res.items
    if (res.items.length) {
      const p = res.items[0]
      history.value.unshift({
        time: new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }),
        oe: p.oe_numbers[0]?.oe_no || q,
        name: p.name_en || p.name_cn,
        price: `${p.currency} ${Number(p.standard_price).toFixed(2)}`
      })
      history.value = history.value.slice(0, 8)
    }
  } catch (e) {
    toast(e.message)
  }
}

function addFragment(p) {
  const oe = p.oe_numbers[0]?.oe_no || ''
  const exist = fragment.value.find((x) => x.product_id === p.id)
  if (exist) {
    exist.qty += 1
    toast('已存在，数量 +1')
    return
  }
  fragment.value.push({
    product_id: p.id, oe_no: oe, name_snapshot: p.name_en || p.name_cn,
    unit: p.unit, qty: 1, unit_price: Number(p.standard_price)
  })
  toast('已加入报价片段')
}

function fragItems() {
  return fragment.value.map((f) => ({
    product_id: f.product_id, oe_no: f.oe_no, name_snapshot: f.name_snapshot,
    package_snapshot: '', unit: f.unit, qty: f.qty, unit_price: f.unit_price, match_status: 'MATCHED'
  }))
}

async function exportFragment() {
  try {
    const q = await api.createQuote({ currency: 'USD', items: fragItems() })
    const blob = await api.quotePdf(q.id)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${q.quote_no}.pdf`
    a.click()
    toast('简版报价 PDF 已导出')
  } catch (e) {
    toast(e.message)
  }
}

async function toFullQuote() {
  try {
    const q = await api.createQuote({ currency: 'USD', items: fragItems() })
    toast(`已生成 ${q.quote_no}`)
    router.push(`/quotes/${q.id}`)
  } catch (e) {
    toast(e.message)
  }
}
</script>
