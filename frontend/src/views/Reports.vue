<template>
  <div>
    <div class="page-head">
      <h2>报表看板</h2>
      <div class="actions">
        <button class="btn" @click="exportXlsx('profits')">导出利润表</button>
        <button class="btn" @click="exportXlsx('commissions')">导出提成表</button>
        <button class="btn primary" @click="load">刷新</button>
      </div>
    </div>

    <!-- 顶部紧凑汇总 -->
    <div style="display: flex; gap: var(--space-2); flex-wrap: wrap; margin-bottom: 12px; align-items: center">
      <span class="badge b-blue">订单 {{ sales.total_orders }}</span>
      <span class="badge b-blue">销售 {{ sales.total_amount?.toLocaleString() }}</span>
      <span class="badge b-green">回款 {{ sales.total_received?.toLocaleString() }}</span>
      <span class="badge b-red">未收 {{ sales.outstanding?.toLocaleString() }}</span>
      <span class="badge b-gray">毛利 {{ profitReport.total_profit != null ? profitReport.total_profit.toLocaleString() : '—' }}</span>
      <span class="badge b-gray">毛利率 {{ avgMargin }}%</span>
    </div>

    <!-- 四分析单屏仪表盘 -->
    <div class="grid g2" style="align-items: start">
      <div class="card">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V10 M10 20V4 M16 20v-7 M22 20H2"/></svg> 月度销售</h3>
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th style="padding:7px 10px">月份</th><th class="num" style="padding:7px 10px">订单</th><th class="num" style="padding:7px 10px">销售额</th><th class="num" style="padding:7px 10px">回款</th><th style="padding:7px 10px">回款率</th></tr></thead>
          <tbody>
            <tr v-for="m in sales.monthly" :key="m.month">
              <td style="padding:6px 10px"><b>{{ m.month }}</b></td>
              <td class="num" style="padding:6px 10px">{{ m.count }}</td>
              <td class="num" style="padding:6px 10px">{{ m.amount.toLocaleString() }}</td>
              <td class="num" style="padding:6px 10px">{{ m.received.toLocaleString() }}</td>
              <td style="padding:6px 10px">
                <div class="funnel" style="margin:0"><div class="fr" style="margin:0"><div class="track"><div class="fill" :style="{ width: pct(m.received, m.amount) }">{{ pct(m.received, m.amount) }}</div></div></div></div>
              </td>
            </tr>
            <tr v-if="!sales.monthly?.length"><td colspan="5" style="text-align:center;color:var(--muted);padding:14px">暂无数据</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10v6a5 5 0 0 1-10 0z M7 5H4v2a3 3 0 0 0 3 3 M17 5h3v2a3 3 0 0 1-3 3 M12 14v4 M9 21h6 M10 18h4"/></svg> TOP 客户</h3>
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th style="padding:7px 10px">客户</th><th class="num" style="padding:7px 10px">订单</th><th class="num" style="padding:7px 10px">销售额</th><th class="num" style="padding:7px 10px">回款</th></tr></thead>
          <tbody>
            <tr v-for="c in sales.top_customers" :key="c.customer">
              <td style="padding:6px 10px"><b>{{ c.customer }}</b></td>
              <td class="num" style="padding:6px 10px">{{ c.count }}</td>
              <td class="num" style="padding:6px 10px">{{ c.amount.toLocaleString() }}</td>
              <td class="num" style="padding:6px 10px">{{ c.received.toLocaleString() }}</td>
            </tr>
            <tr v-if="!sales.top_customers?.length"><td colspan="4" style="text-align:center;color:var(--muted);padding:14px">暂无数据</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22c4 0 7-2.7 7-6.5 0-3.5-2-5.5-3-8.5-1 2-2.5 2.5-3 1.5-.5-1.5 0-3-1-5-1 3-4 5-4 9 0 1 .5 2 .5 2C6 13 5 12 5 10c-1.5 2-2 4-2 6 0 3.5 3 6 9 6"/></svg> 畅销产品 TOP 10</h3>
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th style="padding:7px 10px">产品（OE / 品名）</th><th class="num" style="padding:7px 10px">销量</th><th class="num" style="padding:7px 10px">销售额</th><th style="padding:7px 10px">占比</th></tr></thead>
          <tbody>
            <tr v-for="p in productReport.top_products?.slice(0, 10)" :key="p.item">
              <td style="padding:6px 10px"><b>{{ p.item }}</b></td>
              <td class="num" style="padding:6px 10px">{{ p.qty }}</td>
              <td class="num" style="padding:6px 10px">{{ p.amount.toLocaleString() }}</td>
              <td style="padding:6px 10px">
                <div class="funnel" style="margin:0"><div class="fr" style="margin:0"><div class="track"><div class="fill" :style="{ width: share(p.amount) }"></div></div></div></div>
              </td>
            </tr>
            <tr v-if="!productReport.top_products?.length"><td colspan="4" style="text-align:center;color:var(--muted);padding:14px">暂无数据</td></tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 渠道转化</h3>
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th style="padding:7px 10px">渠道</th><th class="num" style="padding:7px 10px">线索</th><th class="num" style="padding:7px 10px">转化</th><th style="padding:7px 10px">转化率</th></tr></thead>
          <tbody>
            <tr v-for="c in channelReport.channels" :key="c.channel">
              <td style="padding:6px 10px"><b>{{ channelText(c.channel) }}</b></td>
              <td class="num" style="padding:6px 10px">{{ c.total }}</td>
              <td class="num" style="padding:6px 10px">{{ c.converted }}</td>
              <td style="padding:6px 10px">
                <div class="funnel" style="margin:0"><div class="fr" style="margin:0"><div class="track"><div class="fill" :style="{ width: Math.max(2, c.rate) + '%', background: 'var(--green)' }">{{ c.rate }}%</div></div></div></div>
              </td>
            </tr>
            <tr v-if="!channelReport.channels?.length"><td colspan="4" style="text-align:center;color:var(--muted);padding:14px">暂无数据</td></tr>
          </tbody>
        </table>
        <div class="hint">客户归属：<span v-for="(n, owner) in channelReport.owners" :key="owner" class="tag-pill">{{ owner }} {{ n }}</span></div>
      </div>

      <div class="card" style="grid-column: span 2">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7a2 2 0 0 1 2-2h13v14H5a2 2 0 0 1-2-2z M16 11h4v4h-4a2 2 0 0 1 0-4"/></svg> 订单利润明细 <span class="more">成本来自采购实际成本；未归集显示"待归集"</span></h3>
        <div class="table-scroll" style="height: 380px">
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th style="padding:7px 10px">订单号</th><th style="padding:7px 10px">客户</th><th class="num" style="padding:7px 10px">销售额</th><th class="num" style="padding:7px 10px">成本</th><th class="num" style="padding:7px 10px">运费/其他</th><th class="num" style="padding:7px 10px">毛利</th><th class="num" style="padding:7px 10px">净利</th><th class="num" style="padding:7px 10px">毛利率</th><th style="padding:7px 10px">状态</th></tr></thead>
          <tbody>
            <tr v-for="p in paged(profitReport.rows, 'profit')" :key="p.order_no">
              <td style="padding:6px 10px; color: var(--blue); font-weight: 600">{{ p.order_no }}</td>
              <td style="padding:6px 10px">{{ p.buyer_name }}</td>
              <td class="num" style="padding:6px 10px">{{ p.currency }} {{ p.revenue.toFixed(2) }}</td>
              <td class="num" style="padding:6px 10px">{{ p.cost != null ? p.cost.toFixed(2) : '—' }}</td>
              <td class="num" style="padding:6px 10px">{{ p.shipping_cost ? p.shipping_cost.toFixed(2) : '—' }}</td>
              <td class="num" style="padding:6px 10px" :style="p.profit > 0 ? 'color:var(--green)' : ''">{{ p.profit != null ? p.profit.toFixed(2) : '—' }}</td>
              <td class="num" style="padding:6px 10px; font-weight: 700">{{ p.net_profit != null ? p.net_profit.toFixed(2) : '—' }}</td>
              <td class="num" style="padding:6px 10px">{{ p.margin != null ? p.margin + '%' : '—' }}</td>
              <td style="padding:6px 10px">{{ p.status }}</td>
            </tr>
            <tr v-if="!profitReport.rows?.length"><td colspan="9" style="text-align:center;color:var(--muted);padding:14px">暂无数据</td></tr>
          </tbody>
        </table>
        </div>
        <Pager :total="profitReport.rows?.length || 0" :page="pg.profit" :size="10" @update:page="pg.profit = $event" />
      </div>
    </div>
    <!-- 应收账龄分析 -->
    <div class="card" style="margin-bottom: 12px">
      <h3>⏰ 应收账龄分析 <span class="more">账龄起算日 = 应收到期日（提单日 + 客户账期；无账期默认出运日起算，可在订单编辑中修改）</span></h3>
      <div style="display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 10px">
        <div v-for="(v, k) in aging.buckets || {}" :key="k" class="stat" style="flex: 1; min-width: 128px; padding: 10px 12px">
          <div class="label">{{ k }}</div>
          <div class="value" :style="k === '90+' && v.count ? 'color: var(--red)' : ''" style="font-size: var(--fs-lg)">{{ v.count }} 单 · {{ v.amount.toLocaleString() }}</div>
        </div>
        <div class="stat" style="flex: 1; min-width: 128px; padding: 10px 12px">
          <div class="label">未收合计</div>
          <div class="value" style="font-size: var(--fs-lg); color: var(--blue)">{{ (aging.total_unpaid || 0).toLocaleString() }}</div>
        </div>
      </div>
      <div class="table-scroll" style="max-height: 380px">
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th>订单号</th><th>客户</th><th>业务员</th><th>币种</th><th class="num">未收</th><th>到期日</th><th>口径</th><th class="num">账龄天数</th><th>分桶</th></tr></thead>
          <tbody>
            <tr v-for="r in paged(aging.rows || [], 'aging')" :key="r.order_no" :style="r.bucket === '90+' ? 'background:#FEF2F2' : ''">
              <td style="color: var(--blue); font-weight: 600">{{ r.order_no }}</td>
              <td>{{ r.buyer_name }}</td>
              <td>{{ r.owner_name }}</td>
              <td>{{ r.currency }}</td>
              <td class="num" style="font-weight: 700">{{ r.unpaid.toLocaleString() }}</td>
              <td>{{ r.due_date || '—' }}</td>
              <td><span class="badge b-gray">{{ r.basis }}</span></td>
              <td class="num" :style="r.bucket === '90+' ? 'color: var(--red); font-weight: 700' : ''">{{ r.aging_days }}</td>
              <td><span class="badge" :class="r.bucket === '90+' ? 'b-yellow' : r.bucket === '未到期' ? 'b-green' : 'b-blue'" :style="r.bucket === '90+' ? 'background: var(--red-bg); color: var(--red)' : ''">{{ r.bucket }}</span></td>
            </tr>
            <tr v-if="!(aging.rows || []).length"><td colspan="9" style="text-align:center;color:var(--muted);padding:14px">暂无未收订单</td></tr>
          </tbody>
        </table>
      </div>
      <Pager :total="(aging.rows || []).length" :page="pg.aging" :size="10" @update:page="pg.aging = $event" />
      <div class="hint">口径：到期日 = 提单/出运当日 + 客户账期天数（0=无账期，出运日起算）；无到期日按出运日/下单日兜底并标注；金额为各币种原币未收之和</div>
    </div>

    <!-- 业绩排行 + 经营健康 -->
    <div class="grid g2" style="align-items: start; margin-bottom: 12px">
      <div class="card" style="max-height: 500px; overflow-y: auto">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M7 3h10v6a5 5 0 0 1-10 0z M7 5H4v2a3 3 0 0 0 3 3 M17 5h3v2a3 3 0 0 1-3 3 M12 14v4 M9 21h6 M10 18h4"/></svg> 业务员业绩排行（近回款口径）</h3>
        <table class="table" style="font-size: var(--fs-sm)">
          <thead><tr><th>业务员</th><th class="num">回款</th><th>目标</th><th>完成度</th></tr></thead>
          <tbody>
            <tr v-for="o in rankRows" :key="o.owner_name">
              <td><b>{{ o.owner_name }}</b></td>
              <td class="num">{{ o.received.toLocaleString() }}</td>
              <td>
                <input v-model.number="targets[o.owner_name]" type="number" placeholder="月目标"
                  style="width: 90px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" @change="saveTargets" />
              </td>
              <td>
                <div class="funnel" style="margin: 0">
                  <div class="fr" style="margin: 0">
                    <div class="track">
                      <div class="fill" :style="{ width: targetPctFor(o) + '%', background: targetPctFor(o) >= 100 ? 'var(--green)' : undefined }">{{ targetPctFor(o) }}%</div>
                    </div>
                  </div>
                </div>
              </td>
            </tr>
            <tr v-if="!rankRows.length"><td colspan="4" style="text-align:center;color:var(--muted);padding:12px">暂无数据</td></tr>
          </tbody>
        </table>
        <div class="hint">目标可按人设定（月回款目标，留空不考核）· 自动保存</div>
      </div>

      <div class="card" style="max-height: 500px; overflow-y: auto">
        <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 经营健康（流失预警 / 毛利 / 补货）</h3>
        <div v-if="health.lost_customers?.length">
          <b style="font-size: var(--fs-sm); color: var(--red)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 21h20z M12 9v5 M12 18h.01"/></svg> 90 天未复购客户</b>
          <div v-for="c in health.lost_customers" :key="c.name" class="todo" style="padding: 4px 0">
            <div class="ic" style="background: var(--red-bg); color: var(--red)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 21h20z M12 9v5 M12 18h.01"/></svg></div>
            <div class="txt"><b>{{ c.name }}</b><div class="s">末次下单 {{ c.last_order }} · 累计 {{ c.count }} 单 / {{ c.total.toLocaleString() }}</div></div>
          </div>
        </div>
        <div v-else class="hint" style="margin: 0 0 10px"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg> 暂无流失预警客户</div>
        <div v-if="health.replenish?.length" style="margin-top: 10px">
          <b style="font-size: var(--fs-sm); color: var(--yellow)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z M3 7.5 12 12l9-4.5 M12 12v9"/></svg> 补货建议（低于安全库存）</b>
          <table class="table" style="font-size: var(--fs-sm)">
            <thead><tr><th>产品</th><th class="num">库存</th><th class="num">安全线</th><th class="num">建议补</th></tr></thead>
            <tbody>
              <tr v-for="r in health.replenish" :key="r.code">
                <td>{{ r.code }} {{ r.name }}</td>
                <td class="num" style="color: var(--red)">{{ r.stock }}</td>
                <td class="num">{{ r.safety }}</td>
                <td class="num" style="font-weight: 700">{{ r.suggest }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div v-if="health.top_margin?.length" style="margin-top: 10px; font-size: var(--fs-sm)">
          <b><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 22c4 0 7-2.7 7-6.5 0-3.5-2-5.5-3-8.5-1 2-2.5 2.5-3 1.5-.5-1.5 0-3-1-5-1 3-4 5-4 9 0 1 .5 2 .5 2C6 13 5 12 5 10c-1.5 2-2 4-2 6 0 3.5 3 6 9 6"/></svg> 毛利 TOP</b>
          <span v-for="t in health.top_margin" :key="t.oe" class="tag-pill">{{ t.oe }} {{ t.margin }}%</span>
          <b style="margin-left: 10px"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 毛利洼地</b>
          <span v-for="t in health.low_margin" :key="'l' + t.oe" class="tag-pill" style="background: var(--red-bg); color: var(--red)">{{ t.oe }} {{ t.margin }}%</span>
        </div>
      </div>
    </div>

    <div class="foot-note">汽配外贸 ERP</div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import api from '../api'
import { toast } from '../ui'

const sales = ref({})
const productReport = ref({ top_products: [] })
const channelReport = ref({ channels: [], owners: {} })
const profitReport = ref({ rows: [], total_revenue: 0, total_cost: 0, total_profit: 0 })
const rankRows = ref([])
const aging = ref({})
const pg = reactive({ profit: 1, aging: 1 })
function paged(list, key, size = 10) {
  const arr = Array.isArray(list) ? list : []
  return arr.slice((pg[key] - 1) * size, pg[key] * size)
}
const targets = reactive({})
const health = ref({})

function targetPctFor(o) {
  const t = Number(targets[o.owner_name] || 0)
  return t ? Math.min(100, Math.round((o.received / t) * 100)) : 0
}
async function saveTargets() {
  try {
    await api.sysSaveSettings({ user_targets: JSON.stringify(targets) })
    toast('目标已保存')
  } catch (e) {
    toast(e.message)
  }
}

const avgMargin = computed(() => {
  const r = profitReport.value
  return r.total_revenue && r.total_profit != null ? ((r.total_profit / r.total_revenue) * 100).toFixed(1) : '—'
})
const channelText = (c) => ({ FB_POST: 'Facebook 帖子', FB_AD: 'Facebook 广告', WHATSAPP: 'WhatsApp', EXHIBITION: '展会', ALIBABA: '阿里', REFERRAL: '转介绍', MANUAL: '手工' }[c] || c)
function pct(a, b) {
  return b ? `${Math.round((a / b) * 100)}%` : '—'
}
function share(amount) {
  const mx = Math.max(...(productReport.value.top_products || []).map((p) => p.amount), 1)
  return `${Math.max(2, Math.round((amount / mx) * 100))}%`
}
async function load() {
  try {
    const [s, p, c, pr] = await Promise.all([api.reportSales(), api.reportProducts(), api.reportChannels(), api.reportProfits()])
    sales.value = s
    productReport.value = p
    channelReport.value = c
    profitReport.value = pr
  } catch (e) {
    toast(e.message)
  }
  try {
    const [comm, h, sys, ag] = await Promise.all([api.financeCommissions(), api.reportHealth(), api.sysSettings(), api.reportAging()])
    rankRows.value = (comm.by_owner || []).slice().sort((a, b) => b.received - a.received)
    health.value = h
    aging.value = ag
    Object.assign(targets, JSON.parse(sys.user_targets || '{}'))
  } catch (e) {
    toast(e.message)
  }
}
async function exportXlsx(kind) {
  try {
    const blob = await api.exportXlsx(kind)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${kind}.xlsx`
    a.click()
  } catch (e) {
    toast(e.message)
  }
}
onMounted(load)
</script>
