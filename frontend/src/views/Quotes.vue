<template>
  <div>
    <div class="page-head">
      <h2>报价编辑 · 报价单</h2>
      <div class="actions">
        <button class="btn" @click="$router.push('/quote-import')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 询价导入</button>
        <button class="btn primary" @click="$router.push('/quotes/new')">＋ 新建报价</button>
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <div class="form-row">
        <div class="field" style="flex: 2">
          <label>搜索（报价单号 / 客户）</label>
          <input v-model="keyword" placeholder="如 QT20261117、Alhamdulillah" @keyup.enter="load()" />
        </div>
        <div class="field">
          <label>状态</label>
          <select v-model="status">
            <option value="">全部状态</option>
            <option value="DRAFT">草稿</option>
            <option value="SENT">已发送</option>
            <option value="CONFIRMED">客户确认</option>
            <option value="REJECTED">客户拒绝</option>
            <option value="CONVERTED">已转订单</option>
          </select>
        </div>
        <div class="field" style="flex: 0 0 90px; justify-content: flex-end">
          <label>&nbsp;</label>
          <button class="btn primary" style="width: 100%; justify-content: center" @click="load()">查询</button>
        </div>
      </div>
    </div>

    <div class="card fill">
      <table class="table">
        <thead>
          <tr>
            <th>报价单号</th><th>客户</th><th class="num">金额</th><th>币种</th><th>状态</th>
            <th>有效期至</th><th>发送记录</th><th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="q in itemsPg" :key="q.id" style="cursor: pointer" @click="$router.push(`/quotes/${q.id}`)">
            <td style="color: var(--blue); font-weight: 600">{{ q.quote_no }}</td>
            <td>{{ q.buyer_name || '—' }}</td>
            <td class="num">{{ Number(q.total).toLocaleString() }}</td>
            <td>{{ q.currency }}</td>
            <td>
              <span class="badge" :class="statusCls(q.status)">{{ statusText(q.status) }}</span>
            </td>
            <td>{{ q.valid_until || '—' }}</td>
            <td>
              <span v-if="q.sent_at" style="font-size: var(--fs-sm); color: var(--gray)">{{ q.sent_channel }} · {{ new Date(q.sent_at).toLocaleDateString() }}</span>
              <span v-else style="color: var(--muted)">未发送</span>
            </td>
            <td>
              <template v-if="q.status === 'PENDING_APPROVAL'">
                <span style="color: var(--blue); cursor: pointer" @click.stop="approve(q, 'approve')">批准</span>
                · <span style="color: var(--red); cursor: pointer" @click.stop="approve(q, 'reject')">拒绝</span>
                ·
              </template>
              <span style="color: var(--blue); cursor: pointer" @click.stop="duplicate(q)">复制</span>
              ·
              <span style="color: var(--blue); cursor: pointer" @click.stop="previewDoc(q)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7 M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6"/></svg> 预览</span>
              ·
              <span style="color: var(--blue); cursor: pointer" @click.stop="exportPdf(q)">下载 PDF</span>
              <template v-if="q.status !== 'CONVERTED'">
                ·
                <span style="color: var(--blue); cursor: pointer" @click.stop="toOrder(q)">转订单</span>
              </template>
            </td>
          </tr>
        </tbody>
      </table>
      <Pager :total="items.length" :page="qPage" :size="15" @update:page="qPage = $event" />
      <div class="hint">共 {{ items.length }} 张报价单 · 点击任意行进入报价编辑 · 导出 PDF 为 QT 版式</div>
    </div>
    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api'
import { confirmBox, previewPdf, toast } from '../ui'

const router = useRouter()

const items = ref([])
const qPage = ref(1)
const itemsPg = computed(() => items.value.slice((qPage.value - 1) * 15, qPage.value * 15))
const keyword = ref('')
const status = ref('')

const STATUS_TEXT = { DRAFT: '草稿', SENT: '已发送', PENDING_APPROVAL: '待审批', CONFIRMED: '客户确认', REJECTED: '客户拒绝', EXPIRED: '已过期', CONVERTED: '已转订单' }
const CLS = { DRAFT: 'b-gray', SENT: 'b-blue', PENDING_APPROVAL: 'b-yellow', CONFIRMED: 'b-green', REJECTED: 'b-red', EXPIRED: 'b-yellow', CONVERTED: 'b-green' }
const statusText = (s) => STATUS_TEXT[s] || s
const statusCls = (s) => CLS[s] || 'b-gray'

async function load() {
  try {
    items.value = await api.listQuotes({ keyword: keyword.value, status: status.value, page: 1, size: 500 })
  } catch (e) {
    toast(e.message)
  }
}
async function previewDoc(q) {
  try {
    const blob = await api.quotePdf(q.id)
    previewPdf(blob, `${q.quote_no}.pdf`)
  } catch (e) {
    toast(e.message)
  }
}
async function exportPdf(q) {
  try {
    const blob = await api.quotePdf(q.id)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${q.quote_no}.pdf`
    a.click()
  } catch (e) {
    toast(e.message)
  }
}
async function toOrder(q) {
  try {
    const o = await api.orderFromQuote(q.id)
    toast(`已转订单 ${o.order_no}`)
    router.push(`/orders/${o.id}`)
  } catch (e) {
    toast(e.message)
  }
}
async function approve(q, action) {
  if (!(await confirmBox(`确认${action === 'approve' ? '批准' : '拒绝'}报价 ${q.quote_no}？`))) return
  try {
    await api.quoteApprove(q.id, { action })
    toast(action === 'approve' ? '已批准，可发送' : '已拒绝')
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function duplicate(q) {
  try {
    const nq = await api.quoteDuplicate(q.id)
    toast(`已复制为 ${nq.quote_no}（草稿）`)
    router.push(`/quotes/${nq.id}`)
  } catch (e) {
    toast(e.message)
  }
}
onMounted(load)
</script>
