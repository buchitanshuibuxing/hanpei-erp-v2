<template>
  <div>
    <div class="page-head">
      <h2>采购管理</h2>
      <div class="actions">
        <button class="btn" @click="supVisible = true">＋ 新增供应商</button>
        <button class="btn primary" @click="openCreate">＋ 新建采购单</button>
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <div class="form-row">
        <div class="field" style="flex: 2">
          <label>搜索（采购单号 / 供应商）</label>
          <input v-model="keyword" placeholder="如 PO20261117" @keyup.enter="load" />
        </div>
        <div class="field">
          <label>状态</label>
          <select v-model="status">
            <option value="">全部状态</option>
            <option value="ORDERED">已下单</option>
            <option value="PARTIAL_RECEIVED">部分到货</option>
            <option value="RECEIVED">全部到货</option>
          </select>
        </div>
        <div class="field" style="flex: 0 0 90px; justify-content: flex-end">
          <label>&nbsp;</label>
          <button class="btn primary" style="width: 100%; justify-content: center" @click="load">查询</button>
        </div>
      </div>
    </div>

    <div class="card fill">
      <table class="table">
        <thead>
          <tr><th>采购单号</th><th>供应商</th><th>下单日期</th><th>预计到货</th><th class="num">金额</th><th>状态</th><th>操作</th></tr>
        </thead>
        <tbody>
          <template v-for="po in posPg" :key="po.id">
            <tr>
              <td style="color: var(--blue); font-weight: 600">{{ po.po_no }}</td>
              <td>{{ po.supplier_name }}</td>
              <td>{{ (po.created_at || '').slice(5, 10) }}</td>
              <td>{{ po.expected_date || '—' }}</td>
              <td class="num">{{ po.total.toFixed(2) }}</td>
              <td><span class="badge" :class="po.status === 'RECEIVED' ? 'b-green' : po.status === 'PARTIAL_RECEIVED' ? 'b-yellow' : 'b-blue'">{{ po.status_text }}</span></td>
              <td><span style="color: var(--blue); cursor: pointer" @click="openReceive(po)">到货入库</span></td>
            </tr>
            <tr v-for="it in po.items" :key="it.id" style="background: var(--row-alt)">
              <td></td>
              <td style="font-family: Consolas, monospace; color: var(--blue)">{{ it.oe_no }}</td>
              <td>{{ it.name_snapshot }}</td>
              <td></td>
              <td class="num">{{ it.qty }} {{ it.unit }}（已到 {{ it.qty_received }}）</td>
              <td class="num">单价 {{ it.price.toFixed(2) }}</td>
              <td></td>
            </tr>
          </template>
        </tbody>
      </table>
      <Pager :total="pos.length" :page="posPage" :size="10" @update:page="posPage = $event" />
      <div class="hint">采购到货自动入库并按移动加权更新成本（为利润核算供数）· 采购付款审批流随财务模块启用</div>
    </div>
    <!-- 采购退货 -->
    <div class="card" style="margin-top: 12px">
      <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z M3 7.5 12 12l9-4.5 M12 12v9"/></svg> 采购退货 <span class="more"><button class="btn primary sm" @click="openNewRet">＋ 新建退货单</button></span></h3>
      <table class="table" style="font-size: var(--fs-sm)">
        <thead><tr><th>退货单号</th><th>供应商</th><th>仓库</th><th>关联采购单</th><th class="num">退货金额</th><th>状态</th><th>创建时间</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="r in retsPg" :key="r.id">
            <td style="color: var(--blue); font-weight: 600">{{ r.return_no }}</td>
            <td>{{ r.supplier }}</td>
            <td>{{ r.warehouse }}</td>
            <td>{{ r.po_no }}</td>
            <td class="num">{{ Number(r.amount).toFixed(2) }}</td>
            <td><span class="badge" :class="r.status === 'CONFIRMED' ? 'b-green' : 'b-yellow'">{{ r.status_text }}</span></td>
            <td>{{ (r.created_at || '').slice(5, 16).replace('T', ' ') }}</td>
            <td>
              <span style="color: var(--blue); cursor: pointer" @click="openRet(r.id)">查看</span>
              <template v-if="r.status === 'DRAFT'"> · <span style="color: var(--green); cursor: pointer" @click="confirmRet(r)">确认出库</span></template>
            </td>
          </tr>
          <tr v-if="!rets.length"><td colspan="8" style="text-align:center;color:var(--muted);padding:12px">暂无退货单 · 退货自动减库存并生成退款付款单</td></tr>
        </tbody>
      </table>
      <Pager :total="rets.length" :page="rtPage" :size="10" @update:page="rtPage = $event" />
      <div class="hint">流程：建退货单（可关联采购单自动带明细）<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 确认出库（库存扣减 + OUT_RETURN 流水）<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 自动生成退款付款单进入付款审批流</div>
    </div>

    <!-- 新建/查看退货单 -->
    <div v-if="retVisible" class="modal-mask" @click.self="retVisible = false">
      <div class="modal-box" style="width: 760px; max-height: 86vh; overflow-y: auto">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z M3 7.5 12 12l9-4.5 M12 12v9"/></svg>{{ retForm.id ? '退货单 ' + retForm.return_no : '新建采购退货单' }}</h3>
          <button class="btn sm" style="margin-left: auto" @click="retVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <template v-if="!retForm.id">
          <div class="form-row">
            <div class="field"><label>供应商</label>
              <select v-model="retForm.supplier_id"><option v-for="s in suppliers" :key="s.id" :value="s.id">{{ s.name }}</option></select>
            </div>
            <div class="field"><label>退货仓库</label>
              <select v-model="retForm.warehouse_id"><option v-for="w in retWarehouses" :key="w.id" :value="w.id">{{ w.name }}</option></select>
            </div>
          </div>
          <div class="form-row" style="margin-top: 8px">
            <div class="field"><label>关联采购单（自动带明细，可空）</label>
              <select v-model="retForm.purchase_order_id">
                <option :value="null">不关联（手动填明细）</option>
                <option v-for="p in pos" :key="p.id" :value="p.id">{{ p.po_no }}</option>
              </select>
            </div>
            <div class="field"><label>备注</label><input v-model="retForm.note" /></div>
          </div>
          <div v-if="!retForm.purchase_order_id" style="margin-top: 10px">
            <div style="display: flex; align-items: center; margin-bottom: 6px">
              <b style="font-size: var(--fs-sm)">退货明细</b>
              <button class="btn sm" style="margin-left: auto" @click="retForm.items.push({ product_id: retProducts[0]?.id, qty: 1, price: 0 })">＋ 加一行</button>
            </div>
            <table class="table" style="font-size: var(--fs-sm)">
              <thead><tr><th>产品</th><th class="num">数量</th><th class="num">单价</th><th></th></tr></thead>
              <tbody>
                <tr v-for="(it, i) in retForm.items" :key="i">
                  <td><select v-model="it.product_id" style="width: 100%"><option v-for="p in retProducts" :key="p.id" :value="p.id">{{ p.code }} {{ p.name_cn }}</option></select></td>
                  <td class="num"><input v-model.number="it.qty" type="number" style="width: 76px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
                  <td class="num"><input v-model.number="it.price" type="number" step="0.01" style="width: 88px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
                  <td style="cursor: pointer" @click="retForm.items.splice(i, 1)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg></td>
                </tr>
              </tbody>
            </table>
          </div>
          <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
            <button class="btn" @click="retVisible = false">取消</button>
            <button class="btn primary" @click="createRet">创建退货单</button>
          </div>
        </template>
        <template v-else>
          <div class="hint" style="margin: 0 0 8px">{{ retForm.supplier }} · {{ retForm.warehouse }} · {{ retForm.status_text }} · 合计 {{ Number(retForm.amount).toFixed(2) }}</div>
          <table class="table" style="font-size: var(--fs-sm)">
            <thead><tr><th>品名</th><th class="num">数量</th><th class="num">单价</th><th class="num">金额</th></tr></thead>
            <tbody>
              <tr v-for="it in retForm.items" :key="it.id">
                <td>{{ it.name }}</td>
                <td class="num">{{ it.qty }}</td>
                <td class="num">{{ Number(it.price).toFixed(2) }}</td>
                <td class="num">{{ Number(it.amount).toFixed(2) }}</td>
              </tr>
            </tbody>
          </table>
          <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
            <button class="btn" @click="retVisible = false">关闭</button>
            <button v-if="retForm.status === 'DRAFT'" class="btn primary" @click="confirmRet()">确认出库（生成退款付款单）</button>
          </div>
        </template>
      </div>
    </div>

    <div class="foot-note">汽配外贸 ERP</div>

    <!-- 新建采购单 -->
    <div v-if="createVisible" class="modal-mask" @click.self="createVisible = false">
      <div class="modal-box" style="width: 620px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">新建采购单</h3>
          <button class="btn sm" style="margin-left: auto" @click="createVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field">
            <label>供应商</label>
            <select v-model="poForm.supplier_id">
              <option v-for="s in suppliers" :key="s.id" :value="s.id">{{ s.name }}</option>
            </select>
          </div>
          <div class="field"><label>预计到货</label><input v-model="poForm.expected_date" type="date" /></div>
        </div>
        <div class="field" style="margin-top: 10px">
          <label>添加产品（模糊搜索 OE / 名称）</label>
          <input v-model="searchKw" placeholder="输入后回车搜索" @input="searchProducts" />
        </div>
        <div v-if="searchResults.length" class="hint" style="margin: 6px 0">
          <span v-for="p in searchResults" :key="p.id" class="tag-pill" style="cursor: pointer" @click="addItem(p)">
            ＋ {{ p.oe_numbers[0]?.oe_no || '' }} {{ p.name_cn }}
          </span>
        </div>
        <table class="table" style="margin-top: 8px">
          <thead><tr><th>OE 号</th><th>品名</th><th class="num">数量</th><th class="num">单价</th><th></th></tr></thead>
          <tbody>
            <tr v-for="(it, i) in poForm.items" :key="i">
              <td style="font-family: Consolas, monospace">{{ it.oe_no }}</td>
              <td>{{ it.name_snapshot }}</td>
              <td class="num"><input v-model.number="it.qty" type="number" style="width: 70px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
              <td class="num"><input v-model.number="it.price" type="number" step="0.01" style="width: 80px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
              <td style="cursor: pointer" @click="poForm.items.splice(i, 1)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg></td>
            </tr>
          </tbody>
        </table>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="createVisible = false">取消</button>
          <button class="btn primary" @click="savePo">创建采购单</button>
        </div>
      </div>
    </div>

    <!-- 到货入库 -->
    <div v-if="recvVisible && recvPo" class="modal-mask" @click.self="recvVisible = false">
      <div class="modal-box" style="width: 520px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">到货入库 · {{ recvPo.po_no }}</h3>
          <button class="btn sm" style="margin-left: auto" @click="recvVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <table class="table">
          <thead><tr><th>OE 号</th><th>品名</th><th class="num">采购数量</th><th class="num">本次到货</th></tr></thead>
          <tbody>
            <tr v-for="it in recvPo.items" :key="it.id">
              <td style="font-family: Consolas, monospace">{{ it.oe_no }}</td>
              <td>{{ it.name_snapshot }}</td>
              <td class="num">{{ it.qty }}（已到 {{ it.qty_received }}）</td>
              <td class="num"><input v-model.number="recvQtys[it.id]" type="number" min="0" style="width: 72px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" /></td>
            </tr>
          </tbody>
        </table>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="recvVisible = false">取消</button>
          <button class="btn primary" @click="submitReceive">确认入库</button>
        </div>
      </div>
    </div>

    <!-- 新增供应商 -->
    <div v-if="supVisible" class="modal-mask" @click.self="supVisible = false">
      <div class="modal-box" style="width: 420px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">新增供应商</h3>
          <button class="btn sm" style="margin-left: auto" @click="supVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="field"><label>名称</label><input v-model="supForm.name" /></div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>联系人</label><input v-model="supForm.contact_name" /></div>
          <div class="field"><label>电话</label><input v-model="supForm.phone" /></div>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="supVisible = false">取消</button>
          <button class="btn primary" @click="saveSup">保存</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import api from '../api'
import { confirmBox, toast } from '../ui'

const pos = ref([])
const posPage = ref(1)
const posPg = computed(() => pos.value.slice((posPage.value - 1) * 10, posPage.value * 10))

// ============ 采购退货 ============
const rets = ref([])
const rtPage = ref(1)
const retsPg = computed(() => rets.value.slice((rtPage.value - 1) * 10, rtPage.value * 10))
const retVisible = ref(false)
const retWarehouses = ref([])
const retProducts = ref([])
const retForm = reactive({ id: null, supplier_id: null, warehouse_id: null, purchase_order_id: null, note: '', items: [], return_no: '', status: 'DRAFT', status_text: '', amount: 0, supplier: '', warehouse: '' })
async function loadRets() {
  try {
    rets.value = await api.listPurchaseReturns()
  } catch {
    /* 静默 */
  }
}
async function openNewRet() {
  Object.assign(retForm, { id: null, supplier_id: suppliers.value[0]?.id || null, warehouse_id: retWarehouses.value[0]?.id || null, purchase_order_id: null, note: '', items: [], return_no: '', status: 'DRAFT', status_text: '', amount: 0, supplier: '', warehouse: '' })
  if (!retProducts.value.length) {
    try {
      const res = await api.listProducts({ page: 1, size: 500 })
      retProducts.value = res.items || []
    } catch {
      /* 静默 */
    }
  }
  if (!retWarehouses.value.length) {
    try {
      retWarehouses.value = await api.listWarehouses()
    } catch {
      /* 静默 */
    }
  }
  retVisible.value = true
}
async function createRet() {
  try {
    const r = await api.createPurchaseReturn({
      supplier_id: retForm.supplier_id,
      warehouse_id: retForm.warehouse_id,
      purchase_order_id: retForm.purchase_order_id || undefined,
      note: retForm.note,
      items: retForm.purchase_order_id ? [] : retForm.items.filter((i) => i.product_id && i.qty > 0)
    })
    Object.assign(retForm, r)
    toast('退货单已创建，确认后出库并生成退款付款单')
    loadRets()
  } catch (e) {
    toast(e.message)
  }
}
async function openRet(id) {
  try {
    Object.assign(retForm, await api.getPurchaseReturn(id))
    retVisible.value = true
  } catch (e) {
    toast(e.message)
  }
}
async function confirmRet(r) {
  const t = r || retForm
  if (!(await confirmBox(`确认退货 ${t.return_no} 出库？将扣减库存并生成退款付款单（不可撤销）`))) return
  try {
    const res = await api.confirmPurchaseReturn(t.id)
    Object.assign(retForm, res)
    toast(`已出库，退款付款单 ${res.refund_bill_no || ''} 已生成`)
    loadRets()
    load()
  } catch (e) {
    toast(e.message)
  }
}
const suppliers = ref([])
const keyword = ref('')
const status = ref('')
const createVisible = ref(false)
const recvVisible = ref(false)
const supVisible = ref(false)
const recvPo = ref(null)
const recvQtys = reactive({})
const searchKw = ref('')
const searchResults = ref([])
const poForm = reactive({ supplier_id: null, expected_date: '', items: [] })
const supForm = reactive({ name: '', contact_name: '', phone: '' })

async function load() {
  try {
    pos.value = await api.listPurchaseOrders({ keyword: keyword.value, status: status.value })
    suppliers.value = await api.listSuppliers()
    if (!poForm.supplier_id && suppliers.value.length) poForm.supplier_id = suppliers.value[0].id
  } catch (e) {
    toast(e.message)
  }
}
function openCreate() {
  poForm.items = []
  createVisible.value = true
}
let timer = null
function searchProducts() {
  clearTimeout(timer)
  if (!searchKw.value.trim()) return (searchResults.value = [])
  timer = setTimeout(async () => {
    const res = await api.listProducts({ keyword: searchKw.value.trim(), page: 1, size: 5 })
    searchResults.value = res.items
  }, 250)
}
function addItem(p) {
  poForm.items.push({
    product_id: p.id,
    oe_no: p.oe_numbers[0]?.oe_no || '',
    name_snapshot: p.name_en || p.name_cn,
    unit: p.unit,
    qty: 10,
    price: p.standard_price
  })
  searchResults.value = []
  searchKw.value = ''
}
async function savePo() {
  if (!poForm.items.length) return toast('请添加采购产品')
  try {
    await api.createPurchaseOrder({ ...poForm, items: poForm.items })
    toast('采购单已创建')
    createVisible.value = false
    load()
  } catch (e) {
    toast(e.message)
  }
}
function openReceive(po) {
  recvPo.value = po
  for (const it of po.items) recvQtys[it.id] = Math.max(0, it.qty - it.qty_received)
  recvVisible.value = true
}
async function submitReceive() {
  const items = Object.entries(recvQtys)
    .filter(([, q]) => q > 0)
    .map(([id, q]) => ({ item_id: Number(id), qty: q }))
  if (!items.length) return toast('请填写到货数量')
  try {
    await api.receivePurchaseOrder(recvPo.value.id, { items })
    toast('已入库，库存与成本已更新')
    recvVisible.value = false
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function saveSup() {
  if (!supForm.name) return toast('请填写供应商名称')
  try {
    await api.createSupplier({ ...supForm })
    toast('供应商已创建')
    supVisible.value = false
    load()
  } catch (e) {
    toast(e.message)
  }
}
onMounted(() => {
  load()
  loadRets()
})
</script>
