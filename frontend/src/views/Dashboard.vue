<template>
  <div>
    <div class="page-head">
      <h2>工作台</h2>
      <div class="actions">
        <button class="btn" @click="$router.push('/quick-price')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2 4 14h6l-1 8 9-12h-6z"/></svg> 快速查价</button>
        <button class="btn" @click="$router.push('/quote-import')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 导入询价</button>
        <button class="btn primary" @click="$router.push('/quotes/new')">＋ 新建报价</button>
      </div>
    </div>

    <!-- 新手引导（可关闭） -->
    <div v-if="showOnboarding" class="card" style="margin-bottom: 14px">
      <h3>
        <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 15c-1 2-1 5-1 5s3 0 5-1 M9 15l-3-3c2-6 7-9 14-9 0 7-3 12-9 14l-3-3 M14 10a1 1 0 1 0 0-2 1 1 0 0 0 0 2"/></svg> 新手上路（点任务直达，完成后自动打勾）
        <span class="more" @click="dismissOnboarding">不再显示</span>
      </h3>
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: var(--space-2)">
        <div v-for="t in onboarding" :key="t.text" class="todo" style="cursor: pointer" @click="$router.push(t.go)">
          <div class="ic" :style="t.done ? 'background:var(--green-bg);color:var(--green)' : 'background:var(--blue-light);color:var(--blue)'"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg></div>
          <div class="txt"><b>{{ t.text }}</b><div class="s">{{ t.done ? '已完成' : t.todo }}</div></div>
        </div>
      </div>
    </div>

    <div class="grid g4" style="margin-bottom: 14px">
      <div class="stat"><div class="label">近 30 天报价</div><div class="value">{{ stats.quotes }}</div><div class="delta up">▲ 报价单（滚动 30 天）</div></div>
      <div class="stat"><div class="label">近 30 天成单</div><div class="value">{{ stats.confirmed }}</div><div class="delta up">▲ 转化率 {{ stats.rate }}</div></div>
      <div class="stat"><div class="label">本月回款</div><div class="value">{{ monthReceived.toLocaleString() }}</div><div class="delta up">▲ 达成目标 {{ targetPct }}%</div></div>
      <div class="stat"><div class="label">待我处理</div><div class="value" style="color: var(--red)">{{ todos.length }}</div><div class="delta down">含报价催办</div></div>
    </div>

    <div class="grid g2">
      <div class="card">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8a6 6 0 1 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9 M10 21h4"/></svg> 待办与提醒 <span class="more">全部 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg></span></h3>
        <div v-for="(t, i) in todosPg" :key="i" class="todo">
          <div class="ic" :style="{ background: t.bg, color: t.color }">{{ t.icon }}</div>
          <div class="txt">
            <b>{{ t.title }}</b>
            <div class="s">{{ t.sub }}</div>
          </div>
          <div class="go" @click="t.action && t.action()">{{ t.go || '查看 →' }}</div>
        </div>
        <Pager :total="todos.length" :page="todoPage" :size="6" @update:page="todoPage = $event" style="margin-top: 10px" />
      </div>

      <div>
        <div class="card" style="margin-bottom: 14px">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 17l6-6 4 4 8-8 M15 7h6v6"/></svg> 我的商机管道</h3>
          <div class="funnel">
            <div class="fr"><div class="lbl">询价</div><div class="track"><div class="fill" :style="{ width: funnel.w1 }">{{ funnel.inquiry }}</div></div></div>
            <div class="fr"><div class="lbl">已报价</div><div class="track"><div class="fill" :style="{ width: funnel.w2 }">{{ funnel.quoted }}</div></div></div>
            <div class="fr"><div class="lbl">谈价中</div><div class="track"><div class="fill" :style="{ width: funnel.w3 }">{{ funnel.talking }}</div></div></div>
            <div class="fr"><div class="lbl">成单</div><div class="track"><div class="fill" :style="{ width: funnel.w4, background: 'var(--green)' }">{{ funnel.won }}</div></div></div>
          </div>
          <div class="hint">询价 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 成单转化率 {{ stats.rate }}（近 30 天滚动口径，月头不再失真）</div>
        </div>

        <div class="card">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10 M12 13a1 1 0 1 0 0-2 1 1 0 0 0 0 2"/></svg> 本月目标</h3>
          <div class="hint" style="margin: 0 0 8px">回款目标：{{ monthTarget.toLocaleString() }}（系统管理可调）</div>
          <div class="funnel">
            <div class="fr"><div class="lbl">进度</div><div class="track"><div class="fill" :style="{ width: targetPct + '%' }">{{ targetPct }}%</div></div></div>
          </div>
          <div class="hint">已回款 {{ monthReceived.toLocaleString() }}，{{ monthReceived >= monthTarget ? '目标达成' : `还差 ${(monthTarget - monthReceived).toLocaleString()}，加油` }}</div>
        </div>
      </div>
    </div>

    <div class="card" style="margin-top: 14px">
      <h3>
        <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 我的订单状态一览
        <span class="more" @click="$router.push('/orders')">全部订单 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg></span>
      </h3>
      <table class="table">
        <thead>
          <tr>
            <th>订单号</th><th>客户</th><th class="num">金额</th><th>付款方式</th><th>分批出运进度</th><th>下一节点</th><th>状态</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="o in myOrders" :key="o.id" style="cursor: pointer" @click="$router.push('/orders/' + o.id)">
            <td style="color: var(--blue); font-weight: 600">{{ o.no }}</td>
            <td>{{ o.cust }}</td>
            <td class="num">{{ o.amt }}</td>
            <td>{{ o.pay }}</td>
            <td>{{ o.batch }}</td>
            <td>{{ o.next }}</td>
            <td><span class="badge" :class="o.cls">{{ o.status }}</span></td>
          </tr>
          <tr v-if="!myOrders.length"><td colspan="7" style="text-align:center;color:var(--muted);padding:16px">暂无订单</td></tr>
        </tbody>
      </table>
      <div class="hint">点击任意行进入订单详情 · 分批出运进度按实际发运数量统计</div>
    </div>
    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'

const router = useRouter()
const quotes = ref([])
const orders = ref([])
const leads = ref([])

// 新手引导
const showOnboarding = ref(localStorage.getItem('hideOnboarding') !== '1')
const todoPage = ref(1)
const todosPg = computed(() => todos.value.slice((todoPage.value - 1) * 6, todoPage.value * 6))
const onboarding = ref([
  { icon: '📦', text: '导入产品', todo: 'Excel 批量导入产品与 OE 号', go: '/products', done: false },
  { icon: '👥', text: '建立客户', todo: '录入或导入客户档案', go: '/crm', done: false },
  { icon: '🧾', text: '发出第一份报价', todo: '新建报价并生成 PDF', go: '/quotes/new', done: false },
  { icon: '📋', text: '开出第一张订单', todo: '报价转订单', go: '/orders', done: false },
  { icon: '📮', text: '配置邮箱', todo: '系统管理里填 SMTP/IMAP', go: '/system', done: false },
  { icon: '🎨', text: '设置公司 LOGO', todo: '左上角品牌换成公司标识', go: '/system', done: false }
])
function dismissOnboarding() {
  localStorage.setItem('hideOnboarding', '1')
  showOnboarding.value = false
}
async function checkOnboarding() {
  try {
    const [prod, cust, sys] = await Promise.all([api.listProducts({ page: 1, size: 1 }), api.listCustomers(''), api.sysSettings()])
    const nProd = prod.items?.length ? 1 : 0
    onboarding.value[0].done = nProd > 0
    onboarding.value[1].done = cust.length > 0
    onboarding.value[2].done = quotes.value.length > 0
    onboarding.value[3].done = orders.value.length > 0
    onboarding.value[4].done = !!(sys.smtp_host && sys.mail_from)
    onboarding.value[5].done = !!(sys.brand_name && sys.brand_name !== 'Hanpei ERP')
  } catch {
    /* 静默 */
  }
}
const stats = reactive({ quotes: 0, confirmed: 0, rate: '0%' })
const monthReceived = ref(0)
const monthTarget = ref(0)
const targetPct = computed(() =>
  monthTarget.value ? Math.min(100, Math.round((monthReceived.value / monthTarget.value) * 100)) : 0
)
const funnel = reactive({ inquiry: 0, quoted: 0, talking: 0, won: 0, w1: '0%', w2: '0%', w3: '0%', w4: '0%' })

const myOrders = computed(() => {
  const NEXT = {
    PENDING_DEPOSIT: '催定金', PREPARING: '备货/收尾款', PENDING_BALANCE: '收尾款',
    READY_SHIP: '安排出运', PARTIAL_SHIPPED: '剩余批次出运', SHIPPED: '盯代收/签收',
    COLLECTING: '催货代回款', CLOSED: '—', CANCELLED: '—'
  }
  const CLS = {
    PENDING_DEPOSIT: 'b-yellow', PREPARING: 'b-blue', PENDING_BALANCE: 'b-yellow',
    READY_SHIP: 'b-blue', PARTIAL_SHIPPED: 'b-blue', SHIPPED: 'b-green',
    COLLECTING: 'b-yellow', CLOSED: 'b-gray', CANCELLED: 'b-red'
  }
  return orders.value.slice(0, 8).map((o) => {
    const totalQty = (o.items || []).reduce((n, i) => n + (i.qty || 0), 0)
    const shippedQty = (o.shipments || []).reduce((n, s) => n + (s.items || []).reduce((m, i) => m + (i.qty || 0), 0), 0)
    return {
      id: o.id,
      no: o.order_no,
      cust: o.buyer_name,
      amt: `${o.currency} ${(o.total || 0).toLocaleString()}`,
      pay: Array.isArray(o.payment_terms)
          ? (o.payment_terms
              .map((t) => (t && typeof t === 'object' ? `${t.pct ? t.pct + '% ' : ''}${t.label || ''}`.trim() : String(t)))
              .filter(Boolean)
              .join(' / ') || 'T/T')
          : o.payment_terms || 'T/T',
      batch: totalQty ? `已出 ${Math.round(shippedQty)}/${Math.round(totalQty)}` : '—',
      next: NEXT[o.status] || o.status_text,
      status: o.status_text,
      cls: CLS[o.status] || 'b-gray'
    }
  })
})

const todos = computed(() => {
  const list = []
  const now = Date.now()
  for (const q of quotes.value) {
    const sentDays = q.sent_at ? Math.floor((now - new Date(q.sent_at).getTime()) / 86400000) : 0
    if (q.status === 'SENT' && sentDays >= 3) {
      list.push({
        icon: '⏰', bg: 'var(--red-bg)', color: 'var(--red)',
        title: `报价 ${q.quote_no} 已发 ${sentDays} 天未回音`,
        sub: `客户：${q.buyer_name} · 金额 ${q.currency} ${q.total.toLocaleString()} · 建议今天跟一下`,
        go: '查看 →', action: () => router.push(`/quotes/${q.id}`)
      })
    }
    if (q.valid_until) {
      const days = Math.floor((new Date(q.valid_until).getTime() - now) / 86400000)
      if (days <= 1 && q.status !== 'CONVERTED') {
        list.push({
          icon: '🕐', bg: 'var(--yellow-bg)', color: 'var(--yellow)',
          title: `报价单 ${q.quote_no} ${days < 0 ? '已过期' : '明天到期'}`,
          sub: `客户：${q.buyer_name} · ${q.items.length} 个型号`,
          go: '查看 →', action: () => router.push(`/quotes/${q.id}`)
        })
      }
    }
  }
  // 真实待办：超期收款 / 尾款待收 / 新线索待跟进
  for (const o of orders.value) {
    const balance = (o.total || 0) - (o.received_amount || 0)
    const collecting = (o.shipments || []).some((s) => s.collection_flag) || o.status === 'COLLECTING'
    if (collecting && balance > 0 && (o.status === 'SHIPPED' || o.status === 'COLLECTING')) {
      list.push({
        icon: '🚚', bg: 'var(--red-bg)', color: 'var(--red)',
        title: `订单 ${o.order_no} 代收回款待跟进`,
        sub: `客户：${o.buyer_name} · 未收 ${o.currency} ${balance.toLocaleString()} · 请催货代回款`,
        go: '跟进 →', action: () => router.push(`/orders/${o.id}`)
      })
    } else if (balance > 0 && (o.status === 'PENDING_BALANCE' || o.status === 'PREPARING' || o.status === 'PENDING_DEPOSIT')) {
      list.push({
        icon: '💵', bg: 'var(--green-bg)', color: 'var(--green)',
        title: `${o.status === 'PENDING_DEPOSIT' ? '定金' : '尾款'}待收：订单 ${o.order_no}`,
        sub: `客户：${o.buyer_name} · 未收 ${o.currency} ${balance.toLocaleString()}`,
        go: '登记收款 →', action: () => router.push(`/orders/${o.id}`)
      })
    }
  }
  for (const l of (leads.value || []).filter((x) => x.status === 'NEW').slice(0, 3)) {
    list.push({
      icon: '💬', bg: 'var(--blue-light)', color: 'var(--blue)',
      title: `新线索待跟进：${l.contact_name || l.whatsapp || l.facebook}`,
      sub: `${l.whatsapp || l.facebook || ''} · ${l.interest_products || '待补意向产品'}`,
      go: '去跟进 →', action: () => router.push('/growth')
    })
  }
  return list
})

onMounted(async () => {
  try {
    quotes.value = await api.listQuotes({ page: 1, size: 100 })
    // 近 30 天滚动口径（月头不失真）
    const cutoff = Date.now() - 30 * 86400000
    const recent = quotes.value.filter((q) => new Date(q.created_at || q.sent_at || 0).getTime() >= cutoff)
    const total = recent.length
    const confirmed = recent.filter((q) => q.status === 'CONFIRMED').length
    const talking = recent.filter((q) => q.status === 'SENT').length
    stats.quotes = total
    stats.confirmed = confirmed
    stats.rate = total ? `${((confirmed / total) * 100).toFixed(1)}%` : '0%'
    funnel.inquiry = total
    funnel.quoted = total
    funnel.talking = talking
    funnel.won = confirmed
    const mx = Math.max(total, 1)
    funnel.w1 = '100%'
    funnel.w2 = '100%'
    funnel.w3 = `${Math.round((talking / mx) * 100)}%`
    funnel.w4 = `${Math.round((confirmed / mx) * 100)}%`
  } catch {
    /* 静默 */
  }
  try {
    const [sales, sys] = await Promise.all([api.reportSales(), api.sysSettings()])
    const thisMonth = new Date().toISOString().slice(0, 7)
    const m = (sales.monthly || []).find((x) => x.month === thisMonth)
    monthReceived.value = Math.round(m?.received || 0)
    monthTarget.value = Number(sys.sales_target || 0)
  } catch {
    /* 静默 */
  }
  try {
    const [os, ls] = await Promise.all([api.listOrders({ page: 1, size: 50 }), api.crmLeads()])
    orders.value = os
    leads.value = ls
    checkOnboarding()
  } catch {
    /* 静默 */
  }
})
</script>
