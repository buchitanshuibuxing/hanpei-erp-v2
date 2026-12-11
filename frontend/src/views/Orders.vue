<template>
  <div>
    <div class="page-head">
      <h2>销售订单 · 全部订单</h2>
      <div class="actions">
        <button class="btn" @click="exportXlsx">导出 Excel</button>
        <button class="btn" @click="$refs.openingInput.click()"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 期初导入</button>
        <button class="btn" @click="dlTemplate('opening-orders')">模板</button>
        <select v-model="status" style="height: 32px; border: 1px solid var(--line); border-radius: var(--radius-md); padding: 0 10px; font-size: var(--fs-sm)" @change="reload">
          <option value="">全部状态</option>
          <option value="PENDING_DEPOSIT">待收定金</option>
          <option value="PREPARING">备货中</option>
          <option value="PENDING_BALANCE">待收尾款</option>
          <option value="READY_SHIP">待出运</option>
          <option value="PARTIAL_SHIPPED">部分出运</option>
          <option value="SHIPPED">已出运</option>
          <option value="COLLECTING">代收回款</option>
          <option value="CLOSED">已结案</option>
          <option value="CANCELLED">已取消</option>
        </select>
        <button class="btn primary" @click="$router.push('/quotes')">＋ 新建订单（从报价转入）</button>
        <input ref="openingInput" type="file" accept=".xlsx,.xlsm" style="display: none" @change="importOpening" />
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <div class="form-row">
        <div class="field" style="flex: 2">
          <label>搜索（订单号 / 客户 / 型号）</label>
          <input v-model="keyword" placeholder="如 SO20261117、Alhamdulillah" @keyup.enter="load" />
        </div>
        <div class="field">
          <label>状态</label>
          <select v-model="status">
            <option value="">全部状态</option>
            <option v-for="(t, k) in STATUS_TEXT" :key="k" :value="k">{{ t }}</option>
          </select>
        </div>
        <div class="field">
          <label>业务员</label>
          <select v-model="ownerSel" @change="load">
            <option value="">全部</option>
            <option v-for="u in users" :key="u.id" :value="u.name || u.username">{{ u.name || u.username }}</option>
          </select>
        </div>
        <div class="field"><label>付款方式</label><select><option>全部</option><option>T/T</option><option>货代代收</option></select></div>
        <div class="field"><label>日期范围</label><input placeholder="2026-09-01 ~ 今天" /></div>
      </div>
    </div>

    <div class="card fill">
      <table class="table">
        <thead>
          <tr>
            <th>订单号</th><th>客户</th><th>下单日期</th><th class="num">金额</th><th>币种</th><th>付款方式</th>
            <th>分批出运</th><th>交期</th><th>业务员</th><th>状态</th><th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="o in orders" :key="o.id" style="cursor: pointer" @click="$router.push('/orders/' + o.id)">
            <td style="color: var(--blue); font-weight: 600">
              {{ o.order_no }}
              <span v-if="o.credit_exceeded" class="badge b-red" style="margin-left: 4px"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 21h20z M12 9v5 M12 18h.01"/></svg> 超信用</span>
            </td>
            <td>{{ o.buyer_name || '—' }}</td>
            <td>{{ (o.created_at || '').slice(5, 10) }}</td>
            <td class="num">{{ Number(o.total).toLocaleString() }}</td>
            <td>{{ o.currency }}</td>
            <td>{{ payText(o) }}</td>
            <td>{{ o.batch_total ? `${o.batch_shipped}/${o.batch_total} 批` : '未安排' }}</td>
            <td>{{ o.delivery_date || '—' }}</td>
            <td>{{ o.owner_name || '—' }}</td>
            <td><span class="badge" :class="statusCls(o.status)">{{ o.status_text }}</span></td>
            <td>查看</td>
          </tr>
        </tbody>
      </table>
      <div class="hint">点击任意行进入订单详情 · 分批订单显示"已出 X/Y 批" · 逾期交期与超期回款自动标红</div>
      <div style="display: flex; align-items: center; gap: 10px; margin-top: 10px">
        <button class="btn sm" :disabled="page <= 1" @click="page--; load()"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M19 12H5 M11 18l-6-6 6-6"/></svg> 上一页</button>
        <span class="hint" style="margin: 0">第 {{ page }} 页 · 本页 {{ orders.length }} 条</span>
        <button class="btn sm" :disabled="orders.length < 50" @click="page++; load()">下一页 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg></button>
      </div>
    </div>
    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import api from '../api'
import { toast } from '../ui'

const STATUS_TEXT = {
  PENDING_DEPOSIT: '待收定金', PREPARING: '备货中', PENDING_BALANCE: '待收尾款', READY_SHIP: '待出运',
  PARTIAL_SHIPPED: '部分出运', SHIPPED: '已出运', COLLECTING: '代收回款', CLOSED: '已结案', CANCELLED: '已取消'
}
const CLS = {
  PENDING_DEPOSIT: 'b-yellow', PREPARING: 'b-blue', PENDING_BALANCE: 'b-yellow', READY_SHIP: 'b-blue',
  PARTIAL_SHIPPED: 'b-blue', SHIPPED: 'b-green', COLLECTING: 'b-green', CLOSED: 'b-gray', CANCELLED: 'b-gray'
}
const statusCls = (s) => CLS[s] || 'b-gray'

const orders = ref([])
const keyword = ref('')
const status = ref('')
const page = ref(1)

function reload() {
  page.value = 1
  load()
}
const ownerSel = ref('')
const users = ref([])

function payText(o) {
  const t = o.payment_terms || []
  if (t.length === 2) return `T/T ${t[0].pct}%+${t[1].pct}%`
  if (t.length === 1 && String(t[0].label).includes('代收')) return '货代代收'
  return t.length ? `T/T ${t.map((x) => x.pct + '%').join('+')}` : '—'
}

async function load() {
  try {
    orders.value = await api.listOrders({ keyword: keyword.value, status: status.value, owner: ownerSel.value, page: page.value, size: 50 })
  } catch (e) {
    toast(e.message)
  }
}
onMounted(() => {
  load()
  api.sysUsers().then((us) => (users.value = us)).catch(() => {})
})

function download(blob, name) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  a.click()
}
async function exportXlsx() {
  try {
    const blob = await api.exportXlsx('orders')
    download(blob, '订单明细.xlsx')
  } catch (e) {
    toast(e.message)
  }
}
async function dlTemplate(kind) {
  try {
    const blob = await api.importTemplate(kind)
    download(blob, `导入模板_${kind}.xlsx`)
  } catch (e) {
    toast(e.message)
  }
}
async function importOpening(e) {
  const f = e.target.files?.[0]
  if (!f) return
  try {
    const r = await api.importOpeningOrders(f)
    toast(`期初导入完成：新增 ${r.created} 张，跳过 ${r.skipped} 张`)
    load()
  } catch (err) {
    toast(err.message)
  } finally {
    e.target.value = ''
  }
}
</script>
