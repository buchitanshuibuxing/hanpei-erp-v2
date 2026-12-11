<template>
  <div>
    <div class="page-head">
      <h2>单证管理</h2>
      <div class="actions">
        <input v-model="kw" placeholder="搜索订单号 / 客户（输入即搜）" style="width: 220px; height: 32px; border: 1px solid var(--line); border-radius: var(--radius-md); padding: 0 10px; font-size: var(--fs-sm)" @input="onSearch" />
        <select v-model="typeFilter" style="height: 32px; border: 1px solid var(--line); border-radius: var(--radius-md); padding: 0 10px; font-size: var(--fs-sm)" @change="group">
          <option value="">全部单证</option><option value="PI">PI 形式发票</option><option value="CI">CI 商业发票</option><option value="PL">PL 装箱单</option>
        </select>
        <button class="btn primary" @click="load">刷新</button>
      </div>
    </div>

    <!-- 紧凑汇总条 -->
    <div style="display: flex; gap: var(--space-2); flex-wrap: wrap; margin-bottom: 12px; align-items: center">
      <span class="badge b-blue">单据 {{ docs.length }}</span>
      <span class="badge b-blue">PI × {{ count('PI') }}</span>
      <span class="badge b-green">CI × {{ count('CI') }}</span>
      <span class="badge b-yellow">PL × {{ count('PL') }}</span>
      <span class="badge b-gray">覆盖订单 {{ groups.length }} 张</span>
    </div>

    <!-- 按订单分组：每张订单一张卡，单据在卡内 -->
    <div class="grid" style="grid-template-columns: 1fr 1fr; align-items: start">
      <div v-for="g in groupsPg" :key="g.order_no" class="card" style="margin-bottom: 12px">
        <h3>
          <span style="color: var(--blue); cursor: pointer" @click="$router.push('/orders/' + g.order_id)">{{ g.order_no }}</span>
          <span style="font-weight: 400; color: var(--gray); font-size: var(--fs-sm); margin-left: 8px">{{ g.buyer_name }}</span>
          <span class="more">{{ g.currency }} {{ Number(g.amount).toLocaleString() }}</span>
        </h3>
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th style="padding: 7px 10px">单据</th><th style="padding: 7px 10px">单据号</th><th style="padding: 7px 10px">批次</th><th style="padding: 7px 10px">状态</th><th style="padding: 7px 10px">操作</th></tr></thead>
          <tbody>
            <tr v-for="d in g.docs" :key="d.doc_no">
              <td style="padding: 6px 10px"><span class="badge" :class="typeCls(d.doc_type)">{{ d.doc_type }}</span> {{ typeText(d.doc_type) }}</td>
              <td style="padding: 6px 10px; font-family: Consolas, monospace; color: var(--blue); white-space: nowrap">{{ d.doc_no }}</td>
              <td style="padding: 6px 10px; white-space: nowrap">{{ d.shipment_no || '—' }}</td>
              <td style="padding: 6px 10px"><span class="badge b-green">{{ d.status }}</span></td>
              <td style="padding: 6px 10px; white-space: nowrap">
                <span style="color: var(--blue); cursor: pointer" @click="preview(d)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7 M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6"/></svg> 预览</span>
                · <span style="color: var(--blue); cursor: pointer" @click="download(d)">下载</span>
                <template v-if="d.doc_type === 'PL'">
                  · <span style="color: var(--blue); cursor: pointer" @click="importPl(d)">导入国内PL</span>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="!groups.length" class="card">
      <div class="stub-wrap">
        <div class="big"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6"/></svg></div>
        <h2>暂无单据</h2>
        <p>报价转订单并创建出运批次后，PI / CI / PL 将在此自动汇总</p>
        <button class="btn primary" @click="$router.push('/quotes')">去报价管理</button>
      </div>
    </div>

    <Pager :total="groups.length" :page="gPage" :size="6" @update:page="gPage = $event" />
    <div class="hint">PI = 形式发票 · CI = 商业发票 · PL = 装箱单 · 「预览」在线查看无需下载 · 「导入国内PL」支持国内装箱单 Excel 自动生成客户版</div>
    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '../api'
import { plImportFlow, previewPdf, toast } from '../ui'

const docs = ref([])
const kw = ref('')
const typeFilter = ref('')

const typeText = (t) => ({ PI: '形式发票', CI: '商业发票', PL: '装箱单' }[t] || t)
const typeCls = (t) => ({ PI: 'b-blue', CI: 'b-green', PL: 'b-yellow' }[t] || 'b-gray')
const count = (t) => docs.value.filter((d) => d.doc_type === t).length

// 按订单分组（带搜索/类型过滤）
const groups = computed(() => {
  let rows = docs.value
  if (typeFilter.value) rows = rows.filter((d) => d.doc_type === typeFilter.value)
  if (kw.value.trim()) {
    const k = kw.value.trim().toLowerCase()
    rows = rows.filter((d) => (d.order_no + d.buyer_name).toLowerCase().includes(k))
  }
  const map = new Map()
  for (const d of rows) {
    if (!map.has(d.order_no)) map.set(d.order_no, { order_no: d.order_no, order_id: d.order_id, buyer_name: d.buyer_name, currency: d.currency, amount: d.amount, docs: [] })
    map.get(d.order_no).docs.push(d)
    if (d.amount > map.get(d.order_no).amount) map.get(d.order_no).amount = d.amount
  }
  return [...map.values()]
})
function group() {} // computed 自动生效
const gPage = ref(1)
const groupsPg = computed(() => groups.value.slice((gPage.value - 1) * 6, gPage.value * 6))
let t = null
function onSearch() {
  clearTimeout(t)
  t = setTimeout(() => {}, 300) // computed 实时过滤
}

async function load() {
  try {
    docs.value = await api.listDocuments()
  } catch (e) {
    toast(e.message)
  }
}
async function preview(d) {
  try {
    const blob = await api.docDownload(d)
    previewPdf(blob, `${d.doc_no}.pdf`)
  } catch (e) {
    toast(e.message)
  }
}
async function download(d) {
  try {
    const blob = await api.docDownload(d)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${d.doc_no}.pdf`
    a.click()
  } catch (e) {
    toast(e.message)
  }
}
function importPl(d) {
  const sid = d.download.split('/shipments/')[1]?.split('/')[0]
  plImportFlow(sid, load)
}
onMounted(load)
</script>
