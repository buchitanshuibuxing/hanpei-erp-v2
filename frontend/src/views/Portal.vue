<template>
  <div style="min-height: 100vh; background: #f1f5f9">
    <!-- 顶栏 -->
    <div style="height: 56px; background: #fff; border-bottom: 1px solid var(--line); display: flex; align-items: center; padding: 0 24px">
      <div style="display: flex; align-items: center; gap: 10px">
        <div class="brand-logo">H</div>
        <div>
          <div style="font-weight: 800; font-size: var(--fs-lg)">Hanpei Auto Parts · 客户门户</div>
          <div style="font-size: var(--fs-sm); color: var(--muted)">Customer Portal</div>
        </div>
      </div>
      <div style="margin-left: auto; display: flex; align-items: center; gap: var(--space-3)">
        <template v-if="me">
          <span class="badge b-blue">{{ me.name }}</span>
          <button class="btn sm" @click="logout">退出</button>
        </template>
      </div>
    </div>

    <!-- 登录 -->
    <div v-if="!me" style="display: flex; align-items: center; justify-content: center; height: calc(100vh - 56px)">
      <div class="card" style="width: 380px">
        <h3>客户登录</h3>
        <div class="hint" style="margin-bottom: 12px">查看订单进度 / 下载单据 / 对账余额</div>
        <div class="field"><label>账号</label><input v-model="form.username" placeholder="门户账号" @keyup.enter="login" /></div>
        <div class="field" style="margin-top: 10px"><label>密码</label><input v-model="form.password" type="password" placeholder="密码" @keyup.enter="login" /></div>
        <button class="btn primary" style="width: 100%; margin-top: 16px" @click="login">登 录</button>
        <div class="hint" style="margin-top: 12px">账号由汉沛贸易开通；忘记密码请联系您的业务员</div>
      </div>
    </div>

    <!-- 门户主体 -->
    <div v-else style="max-width: 1100px; margin: 20px auto; padding: 0 16px">
      <div style="display: flex; gap: var(--space-2); margin-bottom: 14px">
        <button class="btn" :class="{ primary: tab === 'orders' }" @click="tab = 'orders'">我的订单</button>
        <button class="btn" :class="{ primary: tab === 'statement' }" @click="tab = 'statement'">对账单</button>
      </div>

      <!-- 订单 -->
      <div v-if="tab === 'orders'">
        <div v-for="o in orders" :key="o.id" class="card" style="margin-bottom: 12px">
          <h3>
            {{ o.order_no }}
            <span class="badge" :class="statusCls(o.status)" style="margin-left: 8px">{{ statusText(o.status) }}</span>
            <span class="more">{{ o.currency }} {{ o.total?.toLocaleString() }} · 未收 {{ o.balance?.toLocaleString() }}</span>
          </h3>
          <table class="table" style="font-size: var(--fs-sm)">
            <thead><tr><th>OE 号</th><th>品名</th><th class="num">数量</th><th class="num">单价</th><th class="num">金额</th></tr></thead>
            <tbody>
              <tr v-for="(i, idx) in o.items" :key="idx">
                <td style="font-family: Consolas, monospace; color: var(--blue)">{{ i.oe_no }}</td>
                <td>{{ i.name }}</td>
                <td class="num">{{ i.qty }}</td>
                <td class="num">{{ i.unit_price?.toFixed(2) }}</td>
                <td class="num">{{ i.amount?.toFixed(2) }}</td>
              </tr>
            </tbody>
          </table>
          <div style="display: flex; gap: var(--space-2); margin-top: 8px; align-items: center">
            <button v-if="!o.customer_confirmed_at" class="btn sm primary" @click="confirmOrder(o)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg> 确认订单</button>
            <span v-else class="badge b-green">已确认 {{ (o.customer_confirmed_at || '').slice(0, 10) }}</span>
            <button class="btn sm" @click="dlPi(o)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6"/></svg> 下载 PI</button>
            <button v-for="s in o.shipments" :key="s.id" class="btn sm" @click="dlPl(s)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z M3 7.5 12 12l9-4.5 M12 12v9"/></svg> 装箱单 {{ s.shipment_no }}</button>
            <span class="hint" style="margin-left: auto">交期：{{ o.delivery_date || '—' }}</span>
          </div>
        </div>
        <div v-if="!orders.length" class="card" style="text-align: center; color: var(--muted); padding: 40px">暂无订单</div>
      </div>

      <!-- 对账 -->
      <div v-if="tab === 'statement'">
        <div class="stats" style="margin-bottom: 12px">
          <div class="stat"><div class="label">累计订单</div><div class="value">{{ stmt.total?.toLocaleString() }}</div></div>
          <div class="stat"><div class="label">累计已付</div><div class="value" style="color: var(--green)">{{ stmt.received?.toLocaleString() }}</div></div>
          <div class="stat"><div class="label">未付余额</div><div class="value" style="color: var(--red)">{{ stmt.balance?.toLocaleString() }}</div></div>
        </div>
        <div v-for="r in stmt.rows" :key="r.order_no" class="card" style="margin-bottom: 12px">
          <h3>{{ r.order_no }} <span class="more">{{ r.currency }} {{ r.total?.toLocaleString() }} · 已付 {{ r.received?.toLocaleString() }} · 余额 {{ r.balance?.toLocaleString() }}</span></h3>
          <table class="table" style="font-size: var(--fs-sm)">
            <thead><tr><th>款项</th><th>方式</th><th class="num">金额</th><th>日期</th></tr></thead>
            <tbody>
              <tr v-for="(p, idx) in r.payments" :key="idx">
                <td>{{ p.stage }}</td>
                <td>{{ p.method }}</td>
                <td class="num">{{ p.amount?.toFixed(2) }}</td>
                <td>{{ p.paid_at }}</td>
              </tr>
              <tr v-if="!r.payments.length"><td colspan="4" style="color: var(--muted)">暂无收款记录</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="foot-note">Beijing Hanpei International Trade Co., Ltd · 客户服务 WhatsApp +86 13522862025</div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import api from '../api'
import { previewPdf, toast } from '../ui'

const me = ref(null)
const tab = ref('orders')
const orders = ref([])
const stmt = ref({ rows: [], total: 0, received: 0, balance: 0 })
const form = reactive({ username: '', password: '' })

const statusText = (s) => ({ PENDING_DEPOSIT: '待收定金', PREPARING: '备货中', PENDING_BALANCE: '待收尾款', READY_SHIP: '待出运', PARTIAL_SHIPPED: '部分出运', SHIPPED: '已出运', COLLECTING: '代收回款', CLOSED: '已结案', CANCELLED: '已取消' }[s] || s)
const statusCls = (s) => ({ PENDING_DEPOSIT: 'b-yellow', PREPARING: 'b-blue', PENDING_BALANCE: 'b-yellow', READY_SHIP: 'b-blue', PARTIAL_SHIPPED: 'b-blue', SHIPPED: 'b-green', COLLECTING: 'b-yellow', CLOSED: 'b-green', CANCELLED: 'b-red' }[s] || 'b-gray')

async function login() {
  if (!form.username || !form.password) return toast('请输入账号和密码')
  try {
    const r = await api.portalLogin({ ...form })
    localStorage.setItem('portal_token', r.token)
    me.value = r.customer
    load()
  } catch (e) {
    toast(e.message)
  }
}
function logout() {
  localStorage.removeItem('portal_token')
  me.value = null
}
async function load() {
  try {
    const [os, st] = await Promise.all([api.portalOrders(), api.portalStatements()])
    orders.value = os
    stmt.value = st
  } catch (e) {
    toast(e.message)
  }
}
async function dlPi(o) {
  try {
    previewPdf(await api.portalPi(o.id), `PI-${o.order_no}.pdf`)
  } catch (e) {
    toast(e.message)
  }
}
async function confirmOrder(o) {
  if (!(await window.confirm(`确认订单 ${o.order_no}？确认后后台将收到通知。`))) return
  try {
    await api.portalConfirm(o.id)
    toast('已确认，后台已通知')
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function dlPl(s) {
  try {
    previewPdf(await api.portalPl(s.id), `PL-${s.shipment_no}.pdf`)
  } catch (e) {
    toast(e.message)
  }
}
onMounted(async () => {
  if (localStorage.getItem('portal_token')) {
    try {
      me.value = await api.portalMe()
      load()
    } catch {
      localStorage.removeItem('portal_token')
    }
  }
})
</script>
