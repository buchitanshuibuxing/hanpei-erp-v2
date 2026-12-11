<template>
  <div v-if="o">
    <div class="page-head">
      <h2>
        销售订单
        <span class="badge b-blue" style="vertical-align: middle">{{ o.order_no }}</span>
        <span class="badge" :class="statusCls(o.status)" style="vertical-align: middle">{{ o.status_text }}</span>
        <span v-if="o.owner_name" class="badge b-gray" style="vertical-align: middle; margin-left: 6px"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1"/></svg> {{ o.owner_name }}</span>
        <span v-if="o.credit_exceeded" class="badge b-red" style="vertical-align: middle; margin-left: 6px"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 21h20z M12 9v5 M12 18h.01"/></svg> 超信用额度，需放行</span>
      </h2>
      <div class="actions">
        <button class="btn" @click="previewPi"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7-10-7-10-7 M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6"/></svg> 预览 PI</button>
        <button v-if="o.credit_exceeded" class="btn warn" @click="approveCredit"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg> 信用放行</button>
        <button v-if="!['CLOSED', 'CANCELLED'].includes(o.status)" class="btn" style="color: var(--red)" @click="cancelOrder"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 取消订单</button>
        <button v-if="!['CLOSED', 'CANCELLED'].includes(o.status)" class="btn" @click="openEdit"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 编辑订单</button>
        <button class="btn" @click="exportPi">生成 PI</button>
        <button class="btn" @click="payVisible = true">登记收款</button>
        <button class="btn" @click="advance">推进状态</button>
        <button class="btn primary" @click="batchVisible = true">＋ 新增批次</button>
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <div class="sm">
        <div v-for="(n, i) in FLOW" :key="n" class="node" :class="nodeClass(i)">
          <div class="bar"></div>
          <div class="lb">{{ nodeLabel(i, n) }}</div>
        </div>
      </div>
      <div class="hint" style="margin: 0">
        财务登记收款后状态自动推进：收定金 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 备货中；收尾款 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 待出运；代收回款 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 已结案。老客户货到付款订单跳过"待收定金"。
      </div>
    </div>

    <div class="grid g2">
      <div>
        <div class="card" style="margin-bottom: 12px">
          <h3>订单明细</h3>
          <table class="table">
            <thead><tr><th>OE 号</th><th>品名</th><th class="num">数量</th><th class="num">已出运</th><th class="num">单价</th><th class="num">金额</th></tr></thead>
            <tbody>
              <tr v-for="it in o.items" :key="it.id">
                <td style="font-family: Consolas, monospace">{{ it.oe_no }}</td>
                <td>{{ it.name_snapshot }}</td>
                <td class="num">{{ it.qty }}</td>
                <td class="num">{{ it.qty_shipped }}</td>
                <td class="num">{{ o.currency }} {{ it.unit_price.toFixed(2) }}</td>
                <td class="num">{{ o.currency }} {{ it.amount.toFixed(2) }}</td>
              </tr>
            </tbody>
          </table>
          <div class="hint">
            总额（含 {{ o.discount_pct }}% 折扣）：{{ o.currency }} {{ o.total.toLocaleString() }} ·
            {{ o.trade_terms }} {{ o.loading_port }} <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> {{ o.destination }} · 交期 {{ o.delivery_days }} 天 · 应收到期日 <b>{{ o.due_date || '（出运后自动算）' }}</b> ·
            已收 {{ o.currency }} {{ o.received_amount.toLocaleString() }}
          </div>
        </div>

        <div class="card" style="margin-bottom: 12px">
          <h3>分批出运明细 <span class="more" @click="batchVisible = true">＋ 新增批次 · 批次转出运单</span></h3>
          <table class="table">
            <thead><tr><th>批次</th><th>出运内容</th><th class="num">数量</th><th class="num">箱数/体积</th><th>提单号</th><th>状态</th><th class="num">本批金额</th><th>操作</th></tr></thead>
            <tbody>
              <tr v-for="s in o.shipments" :key="s.id">
                <td><b>第 {{ s.batch_seq }} 批</b></td>
                <td>{{ s.items.map((i) => `${i.name_snapshot} ×${i.qty}`).join(' · ') || '—' }}</td>
                <td class="num">{{ s.items.reduce((a, i) => a + i.qty, 0) }}</td>
                <td class="num">{{ s.total_ctn ? `${s.total_ctn} CTN / ${s.total_cbm || '—'} CBM` : '未安排' }}</td>
                <td style="font-family: Consolas, monospace">{{ s.bl_no || '—' }}</td>
                <td><span class="badge" :class="batchCls(s.status)">{{ batchText(s.status) }}</span></td>
                <td class="num">{{ o.currency }} {{ s.amount.toLocaleString() }}</td>
                <td>
                  <span style="color: var(--blue); cursor: pointer" @click="advanceBatch(s)">推进</span>
                  · <span style="color: var(--blue); cursor: pointer" @click="plGenerate(s)">装箱单</span>
                  · <span style="color: var(--blue); cursor: pointer" @click="importPl(s)">导入国内PL</span>
                  · <span style="color: var(--blue); cursor: pointer" @click="showMark(s)">唛头</span>
                </td>
              </tr>
            </tbody>
          </table>
          <div class="hint">
            一张订单可拆多批发货：每批独立生成出运单/装箱单/单证、独立跟踪状态与收款；利润按批次归集，全部批次完成后订单自动进入"已结案"。"导入PL"支持国内装箱单 Excel 自动生成客户版（英文品名自动匹配）。
          </div>
        </div>

        <div class="card">
          <h3>收款计划与动态 <span class="more">变更记录 · 审批记录</span></h3>
          <div v-for="(t, i) in payPlan" :key="i" class="plan-item">
            <div class="pct" :style="t.received ? 'background:var(--green-bg);color:var(--green)' : ''">{{ t.pct }}%</div>
            <div class="info">
              <div class="t">
                {{ t.label }}
                <span class="badge" :class="t.received ? 'b-green' : 'b-yellow'">{{ t.received ? '已收' : '待收' }}</span>
              </div>
              <div class="s">{{ t.note || '收齐自动流转状态并提醒跟单' }}</div>
            </div>
            <div class="amt">{{ o.currency }} {{ t.amount.toFixed(2) }}</div>
          </div>
          <div v-for="p in o.payments" :key="p.id" class="tl-item">
            <div class="when">{{ p.received_at }}</div>
            <div class="what"><b>{{ payStageText(p.stage) }}</b> · {{ p.method }} {{ p.currency }} {{ p.amount.toLocaleString() }}<template v-if="p.fee_amount">（手续费 {{ p.fee_amount }}）</template><template v-if="p.water_bill_no"> · 水单 {{ p.water_bill_no }}</template></div>
          </div>
          <div class="hint">催办：PI 发出满 3 天未收定金自动提醒；出运后代收回款超期 7 天自动提醒（站内 + 飞书）</div>
        </div>
      </div>

      <div>
        <div class="card" style="margin-bottom: 12px">
          <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7a2 2 0 0 1 2-2h13v14H5a2 2 0 0 1-2-2z M16 11h4v4h-4a2 2 0 0 1 0-4"/></svg> 利润预估</h3>
          <div class="tl-item"><div class="when">售价</div><div class="what" style="text-align: right; width: 100%"><b>{{ o.currency }} {{ o.subtotal.toLocaleString() }}</b></div></div>
          <div class="tl-item"><div class="when">折扣</div><div class="what" style="text-align: right; width: 100%">− {{ o.currency }} {{ (o.subtotal - o.total).toFixed(2) }}</div></div>
          <div class="tl-item"><div class="when">采购成本</div><div class="what" style="text-align: right; width: 100%">— <span class="badge b-gray">采购模块上线后自动归集</span></div></div>
          <div class="tl-item"><div class="when">运费分摊</div><div class="what" style="text-align: right; width: 100%">— <span class="badge b-gray">拼柜按体积分摊</span></div></div>
          <div class="tl-item"><div class="when"><b>预估净利</b></div><div class="what" style="text-align: right; width: 100%; color: var(--green); font-size: var(--fs-lg)"><b>待成本归集</b></div></div>
          <div class="hint">出运后按实际成本/运费刷新；结案后利润锁定，进入提成计算（按最终回款 × 1.5%）</div>
        </div>

        <div class="card">
          <h3>跟进记录</h3>
          <div v-if="!o.logs?.length" class="hint" style="margin: 0">暂无记录</div>
          <div v-for="(lg, i) in o.logs" :key="i" class="tl-item">
            <div class="when">{{ lg.at.slice(5, 10) }}</div>
            <div class="what"><b>{{ lg.trigger }}</b>：{{ lg.note || `${lg.from} → ${lg.to}` }}</div>
          </div>
        </div>
      </div>
    </div>
    <div class="foot-note">汽配外贸 ERP</div>

    <!-- 登记收款 -->
    <div v-if="payVisible" class="modal-mask" @click.self="payVisible = false">
      <div class="modal-box" style="width: 480px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">登记收款</h3>
          <button class="btn sm" style="margin-left: auto" @click="payVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field"><label>收款阶段</label>
            <select v-model="payForm.stage"><option value="DEPOSIT">定金</option><option value="BALANCE">尾款</option><option value="COLLECTION">货代代收</option></select>
          </div>
          <div class="field"><label>方式</label>
            <select v-model="payForm.method"><option>TT</option><option>COLLECTION</option><option>CASH</option></select>
          </div>
          <div class="field"><label>金额（{{ o.currency }}）</label><input v-model.number="payForm.amount" type="number" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>代收手续费</label><input v-model.number="payForm.fee_amount" type="number" /></div>
          <div class="field"><label>水单号</label><input v-model="payForm.water_bill_no" /></div>
          <div class="field"><label>货代</label><input v-model="payForm.forwarder" /></div>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 16px; justify-content: flex-end">
          <button class="btn" @click="payVisible = false">取消</button>
          <button class="btn primary" @click="submitPayment">登记并推进状态</button>
        </div>
      </div>
    </div>

    <!-- 新增批次 -->
    <div v-if="batchVisible" class="modal-mask" @click.self="batchVisible = false">
      <div class="modal-box" style="width: 560px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">新增出运批次</h3>
          <button class="btn sm" style="margin-left: auto" @click="batchVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <table class="table">
          <thead><tr><th>OE 号</th><th>品名</th><th class="num">订单数量</th><th class="num">本批发运</th></tr></thead>
          <tbody>
            <tr v-for="it in o.items" :key="it.id">
              <td style="font-family: Consolas, monospace">{{ it.oe_no }}</td>
              <td>{{ it.name_snapshot }}</td>
              <td class="num">{{ it.qty }}</td>
              <td class="num"><input v-model.number="batchQtys[it.id]" type="number" min="0" style="width: 72px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
            </tr>
          </tbody>
        </table>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>箱数</label><input v-model.number="batchForm.total_ctn" type="number" /></div>
          <div class="field"><label>体积 CBM</label><input v-model.number="batchForm.total_cbm" type="number" step="0.01" /></div>
          <div class="field"><label>重量 KG</label><input v-model.number="batchForm.total_weight" type="number" /></div>
        </div>

        <!-- 分箱明细（多箱时装箱单输出 CARTON DETAILS） -->
        <div style="margin-top: 12px">
          <div style="display: flex; align-items: center; margin-bottom: 6px">
            <b style="font-size: var(--fs-sm)">分箱明细（可选，多箱必填）</b>
            <button class="btn sm" style="margin-left: auto" @click="cartons.push({ ctn_no: String(cartons.length + 1), length: null, width: null, height: null, weight: null, note: '' })">＋ 加一箱</button>
            <button class="btn sm" style="margin-left: 8px" @click="calcLoading"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v16H4z M4 9h16 M9 9v11 M14 9v11 M7 6h.01 M11 6h.01 M15 6h.01"/></svg> 装柜计算</button>
          </div>
          <table class="table" v-if="cartons.length">
            <thead><tr><th>箱号</th><th>长 M</th><th>宽 M</th><th>高 M</th><th>重量 KG</th><th>备注</th><th></th></tr></thead>
            <tbody>
              <tr v-for="(c, i) in cartons" :key="i">
                <td><input v-model="c.ctn_no" style="width: 52px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
                <td><input v-model.number="c.length" type="number" step="0.01" style="width: 66px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
                <td><input v-model.number="c.width" type="number" step="0.01" style="width: 66px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
                <td><input v-model.number="c.height" type="number" step="0.01" style="width: 66px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
                <td><input v-model.number="c.weight" type="number" style="width: 70px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
                <td><input v-model="c.note" style="width: 110px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
                <td style="cursor: pointer; color: var(--red)" @click="cartons.splice(i, 1)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg></td>
              </tr>
            </tbody>
          </table>
          <div v-if="loadInfo" class="hint"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v16H4z M4 9h16 M9 9v11 M14 9v11 M7 6h.01 M11 6h.01 M15 6h.01"/></svg> 装柜建议：<b style="color: var(--dark)">{{ loadInfo.suggestion }}</b> · 总体积 {{ loadInfo.total_cbm }} CBM · 总重 {{ loadInfo.total_weight }} KG · 每箱 {{ loadInfo.cbm_each }} CBM</div>
          <div class="hint">填了分箱明细则箱数/体积/重量按箱自动汇总，装箱单输出 CARTON DETAILS 分箱表</div>
        </div>

        <div style="display: flex; gap: var(--space-2); margin-top: 16px; justify-content: flex-end">
          <button class="btn" @click="batchVisible = false">取消</button>
          <button class="btn primary" @click="submitBatch">创建批次</button>
        </div>
      </div>
    </div>

    <!-- 唛头 -->
    <div v-if="markVisible" class="modal-mask" @click.self="markVisible = false">
      <div class="modal-box" style="width: 420px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">唛头（Shipping Mark）</h3>
          <button class="btn sm" style="margin-left: auto" @click="markVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <textarea v-model="markText" class="tpl" style="height: 150px; font-size: var(--fs-md); line-height: 1.8"></textarea>
        <div class="hint">可编辑后复制给仓库印唛 / 发货代</div>
        <div style="display: flex; gap: var(--space-2); margin-top: 12px; justify-content: flex-end">
          <button class="btn" @click="markVisible = false">关闭</button>
          <button class="btn primary" @click="copyMark"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 复制唛头</button>
        </div>
      </div>
    </div>

    <!-- 编辑订单（变更留痕） -->
    <div v-if="editVisible" class="modal-mask" @click.self="editVisible = false">
      <div class="modal-box" style="width: 640px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">编辑订单（变更自动留痕）</h3>
          <button class="btn sm" style="margin-left: auto" @click="editVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field"><label>交期</label><input v-model="editForm.delivery_date" type="date" /></div>
          <div class="field"><label>应收到期日（账龄起算）</label><input v-model="editForm.due_date" type="date" /></div>
          <div class="field"><label>运费 / 港杂（利润核算）</label><input v-model.number="editForm.shipping_cost" type="number" /></div>
          <div class="field"><label>其他费用</label><input v-model.number="editForm.other_cost" type="number" /></div>
        </div>
        <div class="field" style="margin-top: 10px"><label>备注</label><input v-model="editForm.remark" /></div>
        <table class="table" style="margin-top: 10px">
          <thead><tr><th>型号 / 品名</th><th class="num">数量</th><th class="num">单价</th><th class="num">金额</th></tr></thead>
          <tbody>
            <tr v-for="it in editForm.items" :key="it.id">
              <td>{{ it.oe_no }} {{ it.name }}</td>
              <td class="num"><input v-model.number="it.qty" type="number" style="width: 72px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
              <td class="num"><input v-model.number="it.unit_price" type="number" step="0.01" style="width: 80px; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
              <td class="num">{{ ((it.qty || 0) * (it.unit_price || 0)).toFixed(2) }}</td>
            </tr>
          </tbody>
        </table>
        <div class="hint">保存后自动重算总额，改动会记录到订单日志与操作日志（谁改的、改了什么）</div>
        <div style="display: flex; gap: var(--space-2); margin-top: 12px; justify-content: flex-end">
          <button class="btn" @click="editVisible = false">取消</button>
          <button class="btn primary" @click="saveEdit">保存变更</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'
import { confirmBox, plImportFlow, previewPdf, toast } from '../ui'

const route = useRoute()
const o = ref(null)
const payVisible = ref(false)
const batchVisible = ref(false)
const batchQtys = reactive({})
const plRefs = reactive({})
const payForm = reactive({ stage: 'DEPOSIT', method: 'TT', amount: 0, fee_amount: 0, water_bill_no: '', forwarder: '' })
const batchForm = reactive({ total_ctn: 1, total_cbm: null, total_weight: null })
const cartons = ref([])
const loadInfo = ref(null)
const markVisible = ref(false)
const markText = ref('')

const FLOW = ['PENDING_DEPOSIT', 'PREPARING', 'PENDING_BALANCE', 'READY_SHIP', 'SHIPPED', 'COLLECTING', 'CLOSED']
const FLOW_TEXT = { PENDING_DEPOSIT: '待收定金', PREPARING: '备货中', PENDING_BALANCE: '待收尾款', READY_SHIP: '待出运', SHIPPED: '已出运', COLLECTING: '代收回款', CLOSED: '已结案' }
const BATCH_FLOW = ['PLANNED', 'BOOKING', 'LOADED', 'CLEARED', 'DEPARTED', 'ARRIVED', 'RECEIVED']
const BATCH_TEXT = { PLANNED: '未安排', BOOKING: '已订舱', LOADED: '已装柜', CLEARED: '已报关', DEPARTED: '已出运 · 在途', ARRIVED: '已到港', RECEIVED: '已签收' }
const batchText = (s) => BATCH_TEXT[s] || s
const batchCls = (s) => (['DEPARTED', 'ARRIVED', 'RECEIVED'].includes(s) ? 'b-green' : s === 'PLANNED' ? 'b-gray' : 'b-blue')
const statusCls = (s) => ({ PENDING_DEPOSIT: 'b-yellow', PREPARING: 'b-blue', PENDING_BALANCE: 'b-yellow', READY_SHIP: 'b-blue', PARTIAL_SHIPPED: 'b-blue', SHIPPED: 'b-green', COLLECTING: 'b-green', CLOSED: 'b-gray' }[s] || 'b-gray')
const payStageText = (s) => ({ DEPOSIT: '定金 T/T', BALANCE: '尾款', COLLECTION: '货代代收回款' }[s] || s)

const curIdx = computed(() => {
  const s = o.value?.status
  if (s === 'PARTIAL_SHIPPED') return 4
  return Math.max(0, FLOW.indexOf(s))
})
function nodeClass(i) {
  return i < curIdx.value ? 'done' : i === curIdx.value ? 'cur' : ''
}
function nodeLabel(i, n) {
  return i < curIdx.value ? `✓ ${FLOW_TEXT[n]}` : i === curIdx.value ? `● ${FLOW_TEXT[n]}` : FLOW_TEXT[n]
}
const payPlan = computed(() => {
  if (!o.value) return []
  const terms = o.value.payment_terms?.length ? o.value.payment_terms : [{ pct: 100, label: 'Before shipment' }]
  let received = o.value.received_amount
  return terms.map((t) => {
    const amount = (o.value.total * (t.pct || 0)) / 100
    const got = received > 0
    received -= amount
    return { pct: t.pct, label: t.label, amount, received: got }
  })
})

async function load() {
  try {
    o.value = await api.getOrder(route.params.id)
    for (const it of o.value.items) batchQtys[it.id] = 0
  } catch (e) {
    toast(e.message)
  }
}
async function exportPi() {
  const blob = await api.orderPi(o.value.id)
  download(blob, `${o.value.order_no}.pdf`)
}
async function previewPi() {
  try {
    const blob = await api.orderPi(o.value.id)
    previewPdf(blob, `PI-${o.value.order_no}.pdf`)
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
async function advance() {
  if (!(await confirmBox(`确认推进订单 ${o.value.order_no} 到下一状态？（状态流转会记入订单日志）`))) return
  try {
    o.value = await api.advanceOrder(o.value.id)
    toast(`已推进至：${o.value.status_text}`)
  } catch (e) {
    toast(e.message)
  }
}
async function approveCredit() {
  try {
    await api.orderApproveCredit(o.value.id)
    toast('已放行（信用额度）')
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function cancelOrder() {
  const reason = window.prompt('取消订单原因（将留痕，已出运批次不能取消）：', '')
  if (reason === null) return
  try {
    await api.orderCancel(o.value.id, { reason })
    toast('订单已取消')
    load()
  } catch (e) {
    toast(e.message)
  }
}

// 订单编辑（变更留痕）
const editVisible = ref(false)
const editForm = reactive({ delivery_date: '', due_date: '', shipping_cost: 0, other_cost: 0, remark: '', items: [] })
function openEdit() {
  editForm.delivery_date = o.value.delivery_date || ''
  editForm.due_date = o.value.due_date || ''
  editForm.shipping_cost = o.value.shipping_cost || 0
  editForm.other_cost = o.value.other_cost || 0
  editForm.remark = o.value.remark || ''
  editForm.items = (o.value.items || []).map((i) => ({ id: i.id, oe_no: i.oe_no, name: i.name_snapshot, qty: i.qty, unit_price: i.unit_price }))
  editVisible.value = true
}
async function saveEdit() {
  try {
    await api.orderUpdate(o.value.id, {
      delivery_date: editForm.delivery_date,
      due_date: editForm.due_date,
      shipping_cost: editForm.shipping_cost,
      other_cost: editForm.other_cost,
      remark: editForm.remark,
      items: editForm.items.map((i) => ({ id: i.id, qty: i.qty, unit_price: i.unit_price }))
    })
    toast('订单已更新（变更已留痕）')
    editVisible.value = false
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function advanceBatch(s) {
  if (!(await confirmBox(`确认推进批次 ${s.shipment_no} 到下一状态？`))) return
  const idx = BATCH_FLOW.indexOf(s.status)
  const next = BATCH_FLOW[Math.min(idx + 1, BATCH_FLOW.length - 1)]
  try {
    o.value = await api.updateBatch(s.id, { status: next })
    toast(`批次 ${s.shipment_no} → ${batchText(next)}`)
  } catch (e) {
    toast(e.message)
  }
}
async function submitPayment() {
  try {
    o.value = await api.registerPayment(o.value.id, payForm)
    toast(`已登记收款，当前状态：${o.value.status_text}`)
    payVisible.value = false
  } catch (e) {
    toast(e.message)
  }
}
async function submitBatch() {
  const items = Object.entries(batchQtys)
    .filter(([, q]) => q > 0)
    .map(([id, q]) => ({ order_item_id: Number(id), qty: q, ctn_no: String(batchForm.total_ctn || 1) }))
  if (!items.length) {
    toast('请填写本批发运数量')
    return
  }
  try {
    o.value = await api.createBatch(o.value.id, {
      items,
      cartons: cartons.value.filter((c) => c.ctn_no),
      total_ctn: batchForm.total_ctn,
      total_cbm: batchForm.total_cbm,
      total_weight: batchForm.total_weight
    })
    toast('批次已创建')
    batchVisible.value = false
  } catch (e) {
    toast(e.message)
  }
}
async function calcLoading() {
  const first = cartons.value[0]
  if (!first || !first.length) {
    toast('请先填写至少一箱的尺寸')
    return
  }
  try {
    loadInfo.value = await api.loadingCalc({
      carton_l: first.length,
      carton_w: first.width,
      carton_h: first.height,
      carton_weight: first.weight,
      carton_count: cartons.value.length
    })
  } catch (e) {
    toast(e.message)
  }
}
async function showMark(s) {
  try {
    const r = await api.shippingMark(s.id)
    markText.value = r.mark
    markVisible.value = true
  } catch (e) {
    toast(e.message)
  }
}
async function copyMark() {
  try {
    await navigator.clipboard.writeText(markText.value)
    toast('唛头已复制')
  } catch {
    toast('复制失败，请手动选中复制')
  }
}
async function plGenerate(s) {
  try {
    const blob = await api.plPreview(s.id)
    previewPdf(blob, `PL-${s.shipment_no}.pdf`)
  } catch (e) {
    toast(e.message)
  }
}
function importPl(s) {
  plImportFlow(s.id, load)
}
onMounted(load)
</script>
