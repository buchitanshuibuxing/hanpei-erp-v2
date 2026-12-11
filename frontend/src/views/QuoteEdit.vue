<template>
  <div>
    <div class="page-head">
      <h2>
        报价编辑
        <span class="badge b-blue" style="vertical-align: middle">{{ form.id ? (form.status === 'DRAFT' ? '草稿' : form.status) + ' ' + form.quote_no : '新报价' }}</span>
      </h2>
      <div class="actions">
        <button class="btn" @click="save()">保存草稿</button>
        <span class="hint" style="align-self: center; margin-right: 4px">{{ savedAt ? `已自动保存 ${savedAt}` : '' }}</span>
        <button class="btn" @click="submitApproval">提交审批</button>
        <button v-if="form.id && form.status !== 'CONVERTED'" class="btn" @click="toOrder">转为订单</button>
        <button class="btn primary" @click="exportPdf">生成报价单 PDF</button>
        <button class="btn" @click="exportArabic">生成阿拉伯语 PDF</button>
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <div class="form-row">
        <div class="field">
          <label>客户</label>
          <select v-model="form.customer_id" @change="onCustomer">
            <option v-for="c in customers" :key="c.id" :value="c.id">{{ c.name }}（{{ c.country || '—' }}）</option>
          </select>
        </div>
        <div class="field">
          <label>币种</label>
          <select v-model="form.currency"><option>SAR</option><option>USD</option><option>AED</option><option>EUR</option></select>
        </div>
        <div class="field"><label>汇率（锁定）</label><input v-model.number="form.exchange_rate" type="number" step="0.0001" /></div>
        <div class="field"><label>有效期至</label><input v-model="form.valid_until" type="date" /></div>
        <div class="field">
          <label>付款条款</label>
          <select v-model="payPreset">
            <option value="30/70">T/T 30% 定金 + 70% 发货前</option>
            <option value="100">100% 发货前</option>
            <option value="cod">货到付款（物流代收）</option>
          </select>
        </div>
        <div class="field">
          <label>收款账户</label>
          <select v-model="form.bank_account_id">
            <option v-for="b in banks" :key="b.id" :value="b.id">{{ b.name }}</option>
          </select>
        </div>
      </div>
      <div class="hint">
        客户信息来自 CRM：选择客户自动带出联系人/地址（BUYER 栏）、币种、付款条款与专属协议价；新客户可
        <span style="color: var(--blue); cursor: pointer" @click="quickCustomer">＋ 快速建档</span> 直接创建 CRM 档案，不打断报价
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <h3>报价明细 <span class="more" @click="addManual">＋ 添加行 · 从询价单带入</span></h3>
      <div style="display: flex; gap: var(--space-2); margin-bottom: 6px">
        <input
          v-model="searchKw"
          class="tpl"
          placeholder="模糊搜索产品直接加入报价：OE 号 / 编码 / 中英文名称（试试输入 filter、水泵、25100）…"
          @input="searchProducts"
        />
        <button class="btn primary" @click="searchProducts">搜索添加</button>
      </div>
      <div v-if="searchResults.length" class="card" style="padding: var(--space-2); margin-bottom: 8px; box-shadow: none">
        <div
          v-for="p in searchResults"
          :key="p.id"
          class="price-card"
          style="margin-top: 0; cursor: pointer"
          @click="addFromProduct(p)"
        >
          <div>
            <div class="oe">{{ p.oe_numbers[0]?.oe_no || '—' }}</div>
            <div class="nm">{{ p.name_cn }} / {{ p.name_en }}</div>
            <div class="stock">{{ p.package_type || '标准包装' }} · {{ p.unit }}</div>
          </div>
          <div class="pr"><div class="p">{{ p.currency }} {{ Number(p.standard_price).toFixed(2) }}</div><div class="u">点击加入明细</div></div>
        </div>
      </div>
      <div class="hint" style="margin: 0 0 10px">
        输入即出候选列表（含库存与客户协议价），点击一行直接加入下方明细；重复添加自动合并数量；数量支持"按箱"输入自动换算 pcs
      </div>

      <table class="table">
        <thead>
          <tr>
            <th style="width: 36px">#</th><th>OE 号</th><th>品名</th><th>PACKAGE</th><th>单位</th>
            <th class="num">数量</th><th class="num">单价({{ form.currency }})</th><th class="num">金额({{ form.currency }})</th><th class="num">成本</th><th class="num">毛利率</th><th></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(it, i) in form.items" :key="i">
            <td>{{ i + 1 }}</td>
            <td style="font-family: Consolas, monospace">{{ it.oe_no }}</td>
            <td>{{ it.name_snapshot }}</td>
            <td>{{ it.package_snapshot }}</td>
            <td>{{ it.unit }}</td>
            <td class="num"><input v-model.number="it.qty" type="number" min="0" style="width: 70px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
            <td class="num">
              <input v-model.number="it.unit_price" type="number" min="0" step="0.01" style="width: 80px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" />
              <div v-if="it._memory" style="font-size: var(--fs-sm); color: var(--green); white-space: nowrap">{{ it._memory }}</div>
              <details v-if="it._memoryLines && it._memoryLines.length > 1" style="font-size: var(--fs-sm); color: var(--gray); white-space: nowrap">
                <summary style="cursor: pointer">近 {{ it._memoryLines.length }} 次报价</summary>
                <div v-for="(line, k) in it._memoryLines" :key="k">{{ line }}</div>
              </details>
            </td>
            <td class="num">{{ fmt((it.qty || 0) * (it.unit_price || 0)) }}</td>
            <td class="num" style="color: #9ca3af">{{ it.cost_snapshot ? fmt(it.cost_snapshot) : '—' }}</td>
            <td class="num" style="color: var(--green)">{{ marginOf(it) }}</td>
            <td style="cursor: pointer" @click="form.items.splice(i, 1)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg></td>
          </tr>
        </tbody>
      </table>

      <div class="grid g2" style="margin-top: 14px">
        <div>
          <div class="notice">
            <span><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 18h6 M10 22h4 M12 2a7 7 0 0 0-4 12.7c.7.6 1 1.3 1 2.3h6c0-1 .3-1.7 1-2.3A7 7 0 0 0 12 2"/></svg></span>
            <div>
              <b>成本列与底价仅业务员不可见</b>（字段权限脱敏）。毛利率低于 15% 或低于底价时，"提交审批"自动触发主管审批；整单折扣超过 5% 同样触发审批。
            </div>
          </div>
          <div class="qt-strip" style="margin-top: 12px">
            <b>生成的报价单按 QT 版式输出</b>（与现有报价单完全同款）：SELLER/BUYER 卡片 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 条款卡片 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 明细表（OE NO./品名/PACKAGE/UNIT/QTY/单价/金额）<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> Subtotal / Discount (2%) / TOTAL <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 付款条款自动拆分金额 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 银行信息 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 有效期页脚。支持阿拉伯语客户名。
          </div>
        </div>
        <div>
          <div class="plan-item">
            <div class="pct">Σ</div>
            <div class="info"><div class="t">小计 Subtotal</div></div>
            <div class="amt">{{ form.currency }} {{ fmt(subtotal) }}</div>
          </div>
          <div class="plan-item">
            <div class="pct" style="background: var(--yellow-bg); color: var(--yellow)">%</div>
            <div class="info">
              <div class="t">
                整单折扣
                <input v-model.number="form.discount_pct" type="number" min="0" max="100" style="width: 52px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" />%
                <span class="badge b-yellow">{{ form.discount_pct <= 5 ? '权限内' : '需审批' }}</span>
              </div>
            </div>
            <div class="amt" style="color: var(--red)">− {{ form.currency }} {{ fmt(discount) }}</div>
          </div>
          <div class="plan-item" style="border-color: var(--blue)">
            <div class="pct" style="background: var(--blue); color: #fff">=</div>
            <div class="info"><div class="t">总计 TOTAL</div></div>
            <div class="amt" style="font-size: 16px">{{ form.currency }} {{ fmt(total) }}</div>
          </div>
          <div class="qt-strip">
            <b>付款条款自动拆分：</b><br />
            <template v-for="(t, i) in paymentSplit" :key="i">{{ t.label }} — {{ form.currency }} {{ fmt(t.amount) }}<br /></template>
          </div>
        </div>
      </div>
    </div>
    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api'
import { confirmBox, toast } from '../ui'
import { applyPriceMemory, hydrateQuoteItems } from '../priceMemory'

const route = useRoute()
const router = useRouter()
const isNew = computed(() => route.params.id === 'new')

const customers = ref([])
const banks = ref([])
const searchKw = ref('')
const searchResults = ref([])
const savedAt = ref('')
const payPreset = ref('30/70')

const form = ref({
  id: null, quote_no: '', status: 'DRAFT',
  customer_id: null, currency: 'SAR', exchange_rate: 1,
  trade_terms: 'FOB', loading_port: 'China, Guangzhou', destination: 'Dubai', delivery_days: 45,
  valid_until: null, discount_pct: 2, bank_account_id: null, footer_note: '',
  items: []
})

const subtotal = computed(() => form.value.items.reduce((s, i) => s + (i.qty || 0) * (i.unit_price || 0), 0))
const discount = computed(() => (subtotal.value * (form.value.discount_pct || 0)) / 100)
const total = computed(() => subtotal.value - discount.value)
const paymentSplit = computed(() => {
  const pct = payPreset.value === '30/70' ? [{ pct: 30, label: 'T/T 30%（定金）' }, { pct: 70, label: 'T/T 70%（发货前）' }]
    : payPreset.value === '100' ? [{ pct: 100, label: 'T/T 100%（发货前）' }]
    : [{ pct: 100, label: '货到付款（物流代收）' }]
  return pct.map((x) => ({ ...x, amount: (total.value * x.pct) / 100 }))
})

function fmt(n) {
  return Number(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}
function marginOf(it) {
  if (!it.cost_snapshot || !it.unit_price) return '—'
  return `${(((it.unit_price - it.cost_snapshot) / it.unit_price) * 100).toFixed(0)}%`
}
function onCustomer(id) {
  const c = customers.value.find((x) => x.id === id)
  if (c) form.value.currency = c.currency || form.value.currency
  hydrateQuoteItems(form.value.items, form)
}
function quickCustomer() {
  const name = window.prompt('新客户名称（快速建档）')
  if (!name) return
  api.createCustomer({ name }).then((c) => {
    customers.value.unshift(c)
    form.value.customer_id = c.id
    toast(`已建档：${c.name}`)
  }).catch((e) => toast(e.message))
}
let searchTimer = null
function searchProducts() {
  clearTimeout(searchTimer)
  if (!searchKw.value.trim()) {
    searchResults.value = []
    return
  }
  searchTimer = setTimeout(async () => {
    try {
      const res = await api.listProducts({ keyword: searchKw.value.trim(), page: 1, size: 5 })
      searchResults.value = res.items
    } catch {
      /* 静默 */
    }
  }, 250)
}
function addFromProduct(p) {
  const oe = p.oe_numbers[0]?.oe_no || ''
  const exist = form.value.items.find((x) => x.product_id === p.id)
  if (exist) {
    exist.qty += 1
    toast('已存在该产品，数量 +1（重复添加自动合并数量）')
    return
  }
  const it = {
    product_id: p.id, oe_no: oe, name_snapshot: p.name_en || p.name_cn,
    package_snapshot: p.package_type, unit: p.unit, qty: 1,
    unit_price: p.standard_price, cost_snapshot: 0, match_status: 'MATCHED'
  }
  form.value.items.push(it)
  searchResults.value = []
  searchKw.value = ''
  // 客户价格记忆：同客户同 OE/产品；仅同币种才自动套用，跨币种只展示
  applyPriceMemory(it, form).then((m) => {
    if (!m) return
    if (m.rule && m.rule.same_currency && m.rule.price) {
      toast(`已带出${m.rule.scope}协议价：${m.rule.currency || form.value.currency} ${Number(m.rule.price).toFixed(2)}`)
    } else if (m.last && m.last.same_currency && m.last.price) {
      toast(`已带出该客户上次报价：${m.last.currency} ${Number(m.last.price).toFixed(2)}`)
    }
  })
}
function addManual() {
  form.value.items.push({ product_id: null, oe_no: '', name_snapshot: '', package_snapshot: '', unit: 'pcs', qty: 1, unit_price: 0, cost_snapshot: 0, match_status: 'MATCHED' })
}
function payload() {
  return {
    ...form.value,
    payment_terms: paymentSplit.value.map((x) => ({ pct: x.pct, label: x.label.replace(/^T\/T \d+%（|）$/g, '') })),
    items: form.value.items.filter((i) => i.oe_no || i.name_snapshot)
  }
}
async function save(silent = false) {
  try {
    if (!form.value.id) {
      const q = await api.createQuote(payload())
      form.value.id = q.id
      form.value.quote_no = q.quote_no
      router.replace(`/quotes/${q.id}`)
      if (!silent) toast(`已保存 ${q.quote_no}`)
    } else {
      await api.updateQuote(form.value.id, payload())
      if (!silent) toast('已保存')
    }
    savedAt.value = new Date().toLocaleTimeString()
  } catch (e) {
    toast(e.message)
    throw e
  }
}
async function submitApproval() {
  try {
    await save(true)
    await api.quoteSubmitApproval(form.value.id)
    toast('已提交审批（主管批准后方可发送）')
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function exportPdf() {
  try {
    await save(true)
    const blob = await api.quotePdf(form.value.id)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${form.value.quote_no}.pdf`
    a.click()
  } catch (e) {
    toast(e.message)
  }
}
async function exportArabic() {
  try {
    await save(true)
    const blob = await api.quotePdf(form.value.id, 'ar')
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${form.value.quote_no}-AR.pdf`
    a.click()
    toast('阿拉伯语报价单已生成')
  } catch (e) {
    toast(e.message)
  }
}
async function toOrder() {
  try {
    await save(true)
    const o = await api.orderFromQuote(form.value.id)
    toast(`已转订单 ${o.order_no}`)
    router.push(`/orders/${o.id}`)
  } catch (e) {
    toast(e.message)
  }
}

let saveTimer = null
watch(form, () => {
  if (!form.value.items.length) return
  clearTimeout(saveTimer)
  saveTimer = setTimeout(() => save(true).catch(() => {}), 30000)
}, { deep: true })
onUnmounted(() => clearTimeout(saveTimer))

onMounted(async () => {
  const [cs, bs] = await Promise.all([api.listCustomers(), api.listBanks()])
  customers.value = cs
  banks.value = bs
  if (cs.length) form.value.customer_id = cs[0].id
  if (bs.length) form.value.bank_account_id = bs[0].id
  if (!isNew.value) {
    try {
      const q = await api.getQuote(route.params.id)
      Object.assign(form.value, q)
      if (q.payment_terms?.length === 2) payPreset.value = '30/70'
      else if (q.payment_terms?.[0]?.label?.includes('代收')) payPreset.value = 'cod'
      else payPreset.value = '100'
    } catch (e) {
      toast(e.message)
    }
  }
  // 询价单导入 / 快速报价片段转入的草稿，打开时批量补齐客户历史价
  hydrateQuoteItems(form.value.items, form)
})
</script>
