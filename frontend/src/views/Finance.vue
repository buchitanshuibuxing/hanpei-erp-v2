<template>
  <div>
    <div class="page-head">
      <h2>财务管理</h2>
      <div class="actions">
        <button class="btn" :class="{ primary: tab === 'bills' }" @click="tab = 'bills'">付款与报销</button>
        <button class="btn" :class="{ primary: tab === 'reconcile' }" @click="setTab('reconcile')">对账中心</button>
        <button class="btn" :class="{ primary: tab === 'profit' }" @click="setTab('profit')">利润核算</button>
        <button class="btn" :class="{ primary: tab === 'commission' }" @click="setTab('commission')">提成</button>
        <button class="btn" :class="{ primary: tab === 'rebate' }" @click="setTab('rebate')">退税</button>
        <button class="btn" :class="{ primary: tab === 'claims' }" @click="setTab('claims')">售后索赔</button>
      </div>
    </div>

    <!-- 付款与报销 -->
    <div v-if="tab === 'bills'">
      <div class="card" style="margin-bottom: 12px">
        <h3>付款 / 报销单 <span class="more" @click="billVisible = true">＋ 新建</span></h3>
        <table class="table">
          <thead>
            <tr><th>单号</th><th>类型</th><th>收款方</th><th>用途</th><th class="num">金额</th><th>关联单据</th><th>状态</th><th>操作</th></tr>
          </thead>
          <tbody>
            <tr v-for="b in paged(bills, 'bills')" :key="b.id">
              <td style="color: var(--blue); font-weight: 600">{{ b.bill_no }}</td>
              <td>{{ typeText(b.bill_type) }}</td>
              <td>{{ b.payee }}</td>
              <td>{{ b.purpose }}</td>
              <td class="num">{{ b.currency }} {{ b.amount.toFixed(2) }}</td>
              <td>{{ b.ref_no || '—' }}</td>
              <td>
                <span class="badge" :class="billCls(b.status)">{{ billText(b.status) }}</span>
                <span v-if="b.need_approve && b.status === 'PENDING'" class="badge b-yellow" style="margin-left: 4px">超额度需审批</span>
              </td>
              <td>
                <template v-if="b.status === 'PENDING'">
                  <span style="color: var(--blue); cursor: pointer" @click="approve(b, 'approve')">批准</span> ·
                  <span style="color: var(--red); cursor: pointer" @click="approve(b, 'reject')">拒绝</span>
                </template>
                <span v-else-if="b.status === 'APPROVED'" style="color: var(--blue); cursor: pointer" @click="pay(b)">标记已付</span>
                <span v-else style="color: var(--muted)">—</span>
              </td>
            </tr>
          </tbody>
        </table>
        <Pager :total="bills.length" :page="pg.bills" :size="10" @update:page="pg.bills = $event" />
        <div class="hint">金额 ≥ 限额（系统参数可配，默认 5,000）自动进入审批 · 采购付款、费用报销、退货退款统一走此流程</div>
      </div>
    </div>

    <!-- 对账中心 -->
    <div v-if="tab === 'reconcile'">
      <div class="card">
        <h3>
          对账中心
          <span class="more">
            <span class="tag-pill" :style="rtype === 'customer' ? '' : 'opacity:.5;cursor:pointer'" @click="setReconcile('customer')">客户对账</span>
            <span class="tag-pill" :style="rtype === 'supplier' ? '' : 'opacity:.5;cursor:pointer'" @click="setReconcile('supplier')">供应商对账</span>
            <span class="tag-pill" :style="rtype === 'forwarder' ? '' : 'opacity:.5;cursor:pointer'" @click="setReconcile('forwarder')">货代代收对账</span>
          </span>
        </h3>
        <table class="table">
          <thead>
            <tr><th>单据</th><th>对方</th><th>日期</th><th class="num">应收/应付</th><th class="num">已收/已付</th><th class="num">余额</th><th>币种</th></tr>
          </thead>
          <tbody>
            <tr v-for="r in paged(recon, 'recon')" :key="r.ref">
              <td style="color: var(--blue); font-weight: 600">{{ r.ref }}</td>
              <td>{{ r.party }}</td>
              <td>{{ r.date }}</td>
              <td class="num">{{ r.amount.toFixed(2) }}</td>
              <td class="num">{{ r.received.toFixed(2) }}</td>
              <td class="num" :style="r.balance > 0 ? 'color:var(--red)' : 'color:var(--green)'">{{ r.balance.toFixed(2) }}</td>
              <td>{{ r.currency }}</td>
            </tr>
          </tbody>
        </table>
        <Pager :total="recon.length" :page="pg.recon" :size="10" @update:page="pg.recon = $event" />
        <div class="hint">余额红色为未结清 · 货代代收对账含手续费（余额列）· 数据可导出 Excel 与对方核对</div>
      </div>
    </div>

    <!-- 利润 -->
    <div v-if="tab === 'profit'">
      <div class="card">
        <h3>订单利润核算</h3>
        <table class="table">
          <thead>
            <tr><th>订单号</th><th>客户</th><th class="num">销售额</th><th class="num">采购成本</th><th class="num">运费/其他</th><th class="num">毛利</th><th class="num">净利</th><th class="num">毛利率</th><th>状态</th></tr>
          </thead>
          <tbody>
            <tr v-for="p in paged(profits, 'profits')" :key="p.order_no">
              <td style="color: var(--blue); font-weight: 600">{{ p.order_no }}</td>
              <td>{{ p.buyer_name }}</td>
              <td class="num">{{ p.currency }} {{ p.revenue.toFixed(2) }}</td>
              <td class="num">{{ p.cost ? `${p.currency} ${p.cost.toFixed(2)}` : '待归集' }}</td>
              <td class="num">{{ p.shipping_cost ? p.shipping_cost.toFixed(2) : '—' }}</td>
              <td class="num" :style="p.profit > 0 ? 'color:var(--green)' : ''">{{ p.profit != null ? p.profit.toFixed(2) : '—' }}</td>
              <td class="num" :style="p.net_profit > 0 ? 'color:var(--green);font-weight:700' : ''">{{ p.net_profit != null ? p.net_profit.toFixed(2) : '—' }}</td>
              <td class="num">{{ p.margin != null ? p.margin + '%' : '—' }}</td>
              <td>{{ p.status }}</td>
            </tr>
          </tbody>
        </table>
        <Pager :total="profits.length" :page="pg.profits" :size="10" @update:page="pg.profits = $event" />
        <div class="hint">毛利 = 销售额 − 采购成本 · <b>净利 = 毛利 − 运费/港杂/其他费用</b>（运费在订单「编辑订单」里维护）· 结案后利润锁定进提成</div>
      </div>
    </div>

    <!-- 提成 -->
    <div v-if="tab === 'commission'">
      <div class="card" style="margin-bottom: 12px">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1"/></svg> 按业务员汇总（回款 × {{ (commission.rate * 100).toFixed(2) }}%）</h3>
        <table class="table">
          <thead><tr><th>业务员</th><th class="num">订单数</th><th class="num">回款合计</th><th class="num">提成合计</th><th class="num">已发放</th><th class="num">未发放</th></tr></thead>
          <tbody>
            <tr v-for="o in commission.by_owner" :key="o.owner_name">
              <td><b>{{ o.owner_name }}</b></td>
              <td class="num">{{ o.orders }}</td>
              <td class="num">{{ o.received.toLocaleString() }}</td>
              <td class="num" style="color: var(--green); font-weight: 700">{{ o.commission.toFixed(2) }}</td>
              <td class="num" style="color: var(--green)">{{ (o.paid || 0).toFixed(2) }}</td>
              <td class="num" style="color: var(--red)">{{ (o.unpaid || 0).toFixed(2) }}</td>
            </tr>
            <tr v-if="!commission.by_owner?.length"><td colspan="6" style="text-align:center;color:var(--muted);padding:12px">暂无数据</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card">
        <h3>业务员提成明细（按最终回款 × {{ (commission.rate * 100).toFixed(2) }}%）<span class="tag-pill">比例可在系统管理配置</span></h3>
        <table class="table">
          <thead>
            <tr><th>订单号</th><th>客户</th><th class="num">最终回款</th><th class="num">比例</th><th class="num">提成</th><th>状态</th><th>发放</th></tr>
          </thead>
          <tbody>
            <tr v-for="c in paged(commission.rows, 'comm')" :key="c.order_no">
              <td style="color: var(--blue); font-weight: 600">{{ c.order_no }}</td>
              <td>{{ c.buyer_name }}</td>
              <td class="num">{{ c.currency }} {{ c.received.toFixed(2) }}</td>
              <td class="num">{{ (c.rate * 100).toFixed(2) }}%</td>
              <td class="num" style="color: var(--green)">{{ c.commission.toFixed(2) }}</td>
              <td>{{ c.status }}</td>
              <td>
                <span v-if="c.paid" class="badge b-green">已发放 {{ (c.paid_at || '').slice(5) }}</span>
                <span v-if="c.paid" style="color: var(--muted); cursor: pointer" @click="markPaid([c.order_no], false)">撤销</span>
                <span v-if="!c.paid" style="color: var(--blue); cursor: pointer" @click="markPaid([c.order_no], true)">标记发放</span>
              </td>
            </tr>
          </tbody>
        </table>
        <Pager :total="commission.rows.length" :page="pg.comm" :size="10" @update:page="pg.comm = $event" />
        <div class="hint">提成合计：{{ commission.total.toFixed(2) }} · 回款到账才计提 · 发放标记入审计留痕</div>
      </div>
    </div>

    <!-- 售后索赔 -->
    <div v-if="tab === 'claims'">
      <div class="card">
        <h3>
          售后索赔 / 退货台账
          <span class="more">
            <button class="btn sm" @click="exportXlsx('claims')">导出 Excel</button>
            <button class="btn sm primary" style="margin-left: 8px" @click="claimVisible = true">＋ 登记售后</button>
          </span>
        </h3>
        <table class="table">
          <thead><tr><th>订单号</th><th>客户</th><th>类型</th><th class="num">金额</th><th>原因</th><th>状态</th><th>处理结果</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="c in paged(claims, 'claims')" :key="c.id">
              <td style="color: var(--blue); font-weight: 600">{{ c.order_no || '—' }}</td>
              <td>{{ c.customer_name }}</td>
              <td><span class="badge" :class="c.claim_type === 'CLAIM' ? 'b-red' : c.claim_type === 'REFUND' ? 'b-yellow' : 'b-blue'">{{ c.claim_type_text }}</span></td>
              <td class="num">{{ c.amount.toFixed(2) }}</td>
              <td>{{ c.reason || '—' }}</td>
              <td><span class="badge" :class="c.status === 'RESOLVED' ? 'b-green' : c.status === 'REJECTED' ? 'b-red' : 'b-yellow'">{{ c.status_text }}</span></td>
              <td>{{ c.resolution || '—' }}</td>
              <td>
                <template v-if="c.status === 'OPEN'">
                  <span style="color: var(--blue); cursor: pointer" @click="claimAct(c, 'RESOLVED')">解决</span>
                  · <span style="color: var(--red); cursor: pointer" @click="claimAct(c, 'REJECTED')">驳回</span>
                </template>
                <span v-else style="color: var(--muted)">{{ c.created_at }}</span>
              </td>
            </tr>
            <tr v-if="!claims.length"><td colspan="8" style="text-align:center;color:var(--muted);padding:16px">暂无售后记录</td></tr>
          </tbody>
        </table>
        <Pager :total="claims.length" :page="pg.claims" :size="10" @update:page="pg.claims = $event" />
        <div class="hint">类型：退货（退款）/ 补货 / 索赔 · 状态流转：处理中 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 已解决 / 已拒 · 登记后自动站内通知</div>
      </div>

      <!-- 登记售后 -->
      <div v-if="claimVisible" class="modal-mask" @click.self="claimVisible = false">
        <div class="modal-box" style="width: 480px">
          <div style="display: flex; align-items: center; margin-bottom: 12px">
            <h3 style="margin: 0; font-size: var(--fs-lg)">登记售后（退货/补货/索赔）</h3>
            <button class="btn sm" style="margin-left: auto" @click="claimVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
          </div>
          <div class="form-row">
            <div class="field"><label>订单号（可空）</label><input v-model="claimForm.order_no" /></div>
            <div class="field"><label>客户</label><input v-model="claimForm.customer_name" /></div>
          </div>
          <div class="form-row" style="margin-top: 10px">
            <div class="field">
              <label>类型</label>
              <select v-model="claimForm.claim_type">
                <option value="REFUND">退货</option><option value="REPLACE">补货</option><option value="CLAIM">索赔</option>
              </select>
            </div>
            <div class="field"><label>金额</label><input v-model.number="claimForm.amount" type="number" /></div>
          </div>
          <div class="field" style="margin-top: 10px"><label>原因</label><input v-model="claimForm.reason" /></div>
          <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
            <button class="btn" @click="claimVisible = false">取消</button>
            <button class="btn primary" @click="saveClaim">登记</button>
          </div>
        </div>
      </div>
    </div>

    <div class="foot-note">汽配外贸 ERP</div>

    <!-- 新建付款单 -->
    <div v-if="billVisible" class="modal-mask" @click.self="billVisible = false">
      <div class="modal-box" style="width: 480px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">新建付款 / 报销单</h3>
          <button class="btn sm" style="margin-left: auto" @click="billVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field">
            <label>类型</label>
            <select v-model="billForm.bill_type"><option value="PURCHASE">采购付款</option><option value="EXPENSE">费用报销</option><option value="REFUND">退款/冲抵</option></select>
          </div>
          <div class="field"><label>收款方</label><input v-model="billForm.payee" /></div>
          <div class="field"><label>金额</label><input v-model.number="billForm.amount" type="number" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>用途</label><input v-model="billForm.purpose" /></div>
          <div class="field"><label>关联单据</label><input v-model="billForm.ref_no" placeholder="采购单号 / 订单号" /></div>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="billVisible = false">取消</button>
          <button class="btn primary" @click="saveBill">提交</button>
        </div>
      </div>
    </div>
    <!-- 退税 -->
    <div v-if="tab === 'rebate'">
      <div class="card">
        <h3>
          出口退税台账
          <span class="more">
            <button class="btn sm" @click="exportXlsx('rebates')">导出 Excel</button>
            <button class="btn sm primary" style="margin-left: 8px" @click="rebateVisible = true">＋ 登记退税</button>
          </span>
        </h3>
        <table class="table">
          <thead><tr><th>订单号</th><th>报关单号</th><th>发票号</th><th class="num">退税金额</th><th>状态</th><th>到账日期</th><th>备注</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="r in paged(rebates, 'rebates')" :key="r.id">
              <td style="color: var(--blue); font-weight: 600">{{ r.order_no || '—' }}</td>
              <td>{{ r.customs_doc_no || '—' }}</td>
              <td>{{ r.invoice_no || '—' }}</td>
              <td class="num">{{ r.rebate_amount.toFixed(2) }}</td>
              <td><span class="badge" :class="r.status === 'RECEIVED' ? 'b-green' : r.status === 'APPLIED' ? 'b-blue' : 'b-yellow'">{{ r.status_text }}</span></td>
              <td>{{ r.received_at || '—' }}</td>
              <td>{{ r.note || '—' }}</td>
              <td>
                <span v-if="r.status !== 'RECEIVED'" style="color: var(--blue); cursor: pointer" @click="advanceRebate(r)">推进 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> {{ r.status === 'PENDING' ? '已申报' : '已到账' }}</span>
                <span v-else style="color: var(--muted)">已完成</span>
              </td>
            </tr>
            <tr v-if="!rebates.length"><td colspan="8" style="text-align:center;color:var(--muted);padding:16px">暂无退税记录</td></tr>
          </tbody>
        </table>
        <Pager :total="rebates.length" :page="pg.rebates" :size="10" @update:page="pg.rebates = $event" />
        <div class="hint">状态流转：未申报 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 已申报 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 已到账 · 到账后计入订单利润（利润核算随退税回填）</div>
      </div>
    </div>

    <!-- 新建退税 -->
    <div v-if="rebateVisible" class="modal-mask" @click.self="rebateVisible = false">
      <div class="modal-box" style="width: 480px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">登记出口退税</h3>
          <button class="btn sm" style="margin-left: auto" @click="rebateVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field"><label>订单号</label><input v-model="rebateForm.order_no" /></div>
          <div class="field"><label>退税金额</label><input v-model.number="rebateForm.rebate_amount" type="number" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>报关单号</label><input v-model="rebateForm.customs_doc_no" /></div>
          <div class="field"><label>发票号</label><input v-model="rebateForm.invoice_no" /></div>
        </div>
        <div class="field" style="margin-top: 10px"><label>备注</label><input v-model="rebateForm.note" /></div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="rebateVisible = false">取消</button>
          <button class="btn primary" @click="saveRebate">登记</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, reactive, ref } from 'vue'
import api from '../api'
import { confirmBox, toast } from '../ui'

const pg = reactive({ bills: 1, recon: 1, profits: 1, comm: 1, claims: 1, rebates: 1 })
function paged(list, key, size = 10) {
  const arr = Array.isArray(list) ? list : []
  return arr.slice((pg[key] - 1) * size, pg[key] * size)
}

const tab = ref('bills')
const bills = ref([])
const recon = ref([])
const rtype = ref('customer')
const profits = ref([])
const commission = ref({ rate: 0.015, rows: [], by_owner: [], total: 0 })
const rebates = ref([])
const rebateVisible = ref(false)
const rebateForm = reactive({ order_no: '', customs_doc_no: '', invoice_no: '', rebate_amount: 0, note: '' })
const claims = ref([])
const claimVisible = ref(false)
const claimForm = reactive({ order_no: '', customer_name: '', claim_type: 'REFUND', amount: 0, reason: '' })

async function saveClaim() {
  try {
    await api.createClaim({ ...claimForm })
    toast('售后已登记')
    claimVisible.value = false
    claims.value = await api.claims()
  } catch (e) {
    toast(e.message)
  }
}
async function claimAct(c, status) {
  const resolution = window.prompt(`处理结果（${status === 'RESOLVED' ? '已解决' : '驳回'}）：`, '')
  if (resolution === null) return
  try {
    await api.claimStatus(c.id, { status, resolution })
    toast('状态已更新')
    claims.value = await api.claims()
  } catch (e) {
    toast(e.message)
  }
}
async function markPaid(orderNos, paid) {
  if (!(await confirmBox(`确认${paid ? '发放' : '撤销发放'}提成（${orderNos.join('、')}）？发放记录入审计`))) return
  try {
    await api.commissionsMarkPaid({ order_nos: orderNos, paid })
    toast(paid ? '已标记发放' : '已撤销发放')
    commission.value = await api.financeCommissions()
  } catch (e) {
    toast(e.message)
  }
}
const billVisible = ref(false)
const billForm = reactive({ bill_type: 'PURCHASE', payee: '', amount: 0, purpose: '', ref_no: '' })

const typeText = (t) => ({ PURCHASE: '采购付款', EXPENSE: '费用报销', REFUND: '退款冲抵' }[t] || t)
const billText = (s) => ({ PENDING: '待审批', APPROVED: '已批准', PAID: '已付款', REJECTED: '已拒绝' }[s] || s)
const billCls = (s) => ({ PENDING: 'b-yellow', APPROVED: 'b-blue', PAID: 'b-green', REJECTED: 'b-red' }[s] || 'b-gray')

async function setTab(t) {
  tab.value = t
  if (t === 'reconcile') setReconcile(rtype.value)
  if (t === 'profit') profits.value = await api.financeProfits()
  if (t === 'commission') commission.value = await api.financeCommissions()
  if (t === 'rebate') rebates.value = await api.rebates()
  if (t === 'claims') claims.value = await api.claims()
}
async function saveRebate() {
  if (!rebateForm.rebate_amount) return toast('请填写退税金额')
  try {
    await api.createRebate({ ...rebateForm })
    toast('退税已登记')
    rebateVisible.value = false
    rebates.value = await api.rebates()
  } catch (e) {
    toast(e.message)
  }
}
async function advanceRebate(r) {
  if (!(await confirmBox(`确认推进退税状态（当前：${r.status_text}）？`))) return
  const next = r.status === 'PENDING' ? 'APPLIED' : 'RECEIVED'
  try {
    await api.rebateStatus(r.id, { status: next, received_at: next === 'RECEIVED' ? new Date().toISOString().slice(0, 10) : '' })
    toast(next === 'RECEIVED' ? '退税已到账' : '已标记申报')
    rebates.value = await api.rebates()
  } catch (e) {
    toast(e.message)
  }
}
function download(blob, name) {
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  a.click()
}
async function exportXlsx(kind) {
  try {
    const blob = await api.exportXlsx(kind)
    download(blob, `${kind}.xlsx`)
  } catch (e) {
    toast(e.message)
  }
}
async function setReconcile(t) {
  rtype.value = t
  recon.value = await api.financeReconcile(t)
}
async function loadBills() {
  bills.value = await api.listBills()
}
async function saveBill() {
  if (!billForm.payee || !billForm.amount) return toast('请填写收款方与金额')
  try {
    const r = await api.createBill({ ...billForm })
    toast(r.need_approve ? `已提交（超额度，待审批）${r.bill_no}` : `已创建 ${r.bill_no}`)
    billVisible.value = false
    loadBills()
  } catch (e) {
    toast(e.message)
  }
}
async function approve(b, action) {
  if (!(await confirmBox(`确认${action === 'approve' ? '批准' : '拒绝'}付款单 ${b.bill_no}？`))) return
  try {
    await api.approveBill(b.id, { action })
    toast(action === 'approve' ? '已批准' : '已拒绝')
    loadBills()
  } catch (e) {
    toast(e.message)
  }
}
async function pay(b) {
  if (!(await confirmBox(`确认将付款单 ${b.bill_no} 标记为已付？`))) return
  try {
    await api.payBill(b.id)
    toast('已标记付款')
    loadBills()
  } catch (e) {
    toast(e.message)
  }
}
onMounted(loadBills)
</script>
