<template>
  <div>
    <div class="page-head">
      <h2>出运跟单看板</h2>
      <div class="actions">
        <select v-model="ownerFilter" class="btn" style="padding: 8px 12px">
          <option value="">按业务员筛选（全部）</option>
          <option v-for="ow in owners" :key="ow" :value="ow">{{ ow }}</option>
        </select>
        <button class="btn primary" @click="$router.push('/quotes')">＋ 新建订单</button>
      </div>
    </div>

    <!-- 看板名称横排：单选切换 -->
    <div class="board-tabs">
      <div
        v-for="col in columns"
        :key="col.key"
        class="board-tab"
        :class="{ on: selected === col.key }"
        @click="selected = col.key"
      >
        <span class="dot" :style="{ background: col.color }"></span>{{ col.title }}
        <span class="cnt">{{ col.cards.length }}</span>
      </div>
    </div>

    <!-- 当前选中的看板（卡片式） -->
    <div v-if="selectedCol" class="board-section">
      <div class="board-section-head" :style="{ color: selectedCol.color }">
        ● {{ selectedCol.title }} <span class="cnt">{{ selectedCol.cards.length }}</span>
        <span v-if="ownerFilter" class="hint" style="margin: 0 0 0 10px">业务员：{{ ownerFilter }}</span>
      </div>
      <div class="board-grid">
        <div v-for="c in selectedCol.cards" :key="c.id" class="kcard kcard-lg" @click="$router.push('/orders/' + c.id)">
          <div class="kcard-top">
            <div class="no">{{ c.order_no }}</div>
            <div v-if="c.warn" class="warn" :style="{ color: c.warnColor }">{{ c.warn }}</div>
          </div>
          <div class="cust">{{ c.buyer_name || '—' }}</div>
          <div class="kcard-rows">
            <div class="row"><span>业务员</span><b>{{ c.owner_name || '未分配' }}</b></div>
            <div class="row"><span>当前节点</span><b>{{ c.meta }}</b></div>
            <div class="row"><span>订单金额</span><b class="amt">{{ c.currency }} {{ Number(c.total).toLocaleString() }}</b></div>
            <div class="row"><span>已收 / 未收</span><b>{{ c.currency }} {{ Number(c.received).toLocaleString() }} / {{ c.currency }} {{ Number(c.unpaid).toLocaleString() }}</b></div>
            <div class="row"><span>交期</span><b>{{ c.delivery || '—' }}</b></div>
          </div>
        </div>
        <div v-if="!selectedCol.cards.length" class="hint" style="grid-column: 1 / -1">该看板暂无订单</div>
      </div>
    </div>
    <div class="hint" style="margin-top: 10px">
      卡片含：订单号 / 客户 / 业务员 / 当前节点 / 金额 / 已收未收 / 交期 / 逾期预警 · 点击卡片进入订单详情 · 数据随订单状态实时分列
    </div>
    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '../api'
import { toast } from '../ui'

const orders = ref([])

// 看板单选 + 业务员筛选
const selected = ref('PENDING_DEPOSIT')
const ownerFilter = ref('')
const owners = computed(() => [...new Set(orders.value.map((o) => o.owner_name || '未分配'))].sort())

const COLS = [
  { key: 'PENDING_DEPOSIT', title: '待收定金', color: 'var(--yellow)' },
  { key: 'PREPARING', title: '备货中', color: 'var(--blue)' },
  { key: 'PENDING_BALANCE', title: '待收尾款', color: 'var(--yellow)' },
  { key: 'READY_SHIP', title: '待出运', color: 'var(--blue)' },
  { key: 'SHIPPED', title: '已出运', color: 'var(--green)' },
  { key: 'COLLECTING', title: '代收回款', color: 'var(--green)' }
]

function metaOf(o) {
  if (o.status === 'PENDING_DEPOSIT') return `PI 已发 ${Math.max(1, Math.floor((Date.now() - new Date(o.created_at)) / 86400000))} 天`
  if (o.status === 'PREPARING') return o.batch_total ? `已安排 ${o.batch_total} 批出运` : '备货中'
  if (o.status === 'PENDING_BALANCE') return `已收 ${o.currency} ${Number(o.received_amount).toLocaleString()}`
  if (o.status === 'READY_SHIP') return o.batch_total ? `${o.batch_total} 批待发` : '待安排批次'
  if (o.status === 'PARTIAL_SHIPPED' || o.status === 'SHIPPED') return `已出 ${o.batch_shipped}/${o.batch_total} 批`
  return `已收 ${o.currency} ${Number(o.received_amount).toLocaleString()}`
}

const columns = computed(() => {
  const base = ownerFilter.value
    ? orders.value.filter((o) => (o.owner_name || '未分配') === ownerFilter.value)
    : orders.value
  return COLS.map((col) => ({
    ...col,
    cards: base
      .filter((o) => o.status === col.key || (col.key === 'SHIPPED' && o.status === 'PARTIAL_SHIPPED'))
      .map((o) => ({
        id: o.id,
        order_no: o.order_no,
        buyer_name: o.buyer_name,
        total: o.total,
        currency: o.currency,
        owner_name: o.owner_name,
        received: o.received_amount || 0,
        unpaid: Math.max(0, Number(o.total) - Number(o.received_amount || 0)),
        delivery: (o.delivery_date || '').slice(0, 10),
        meta: metaOf(o),
        warn:
          o.status === 'PENDING_DEPOSIT' && Date.now() - new Date(o.created_at) > 3 * 86400000
            ? '⏰ 该催定金了'
            : o.status === 'COLLECTING'
            ? '⏰ 代收回款跟进'
            : '',
        warnColor: 'var(--red)'
      }))
  }))
})

const selectedCol = computed(() => columns.value.find((c) => c.key === selected.value))

onMounted(async () => {
  try {
    orders.value = await api.listOrders({ page: 1, size: 100 })
  } catch (e) {
    toast(e.message)
  }
})
</script>
