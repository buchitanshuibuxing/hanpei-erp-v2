<template>
  <div>
    <div class="page-head">
      <h2>库存管理</h2>
      <div class="actions">
        <button class="btn" @click="openWh"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 仓库管理</button>
        <button class="btn" @click="openingVisible = true"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> 期初导入</button>
        <button class="btn" @click="dlTemplate('opening-stock')">模板</button>
        <button class="btn" @click="moveVisible = true">± 手工出入库</button>
        <button class="btn" @click="exportStock">导出 Excel</button>
        <button class="btn primary" @click="load">刷新</button>
      </div>
    </div>

    <!-- 紧凑汇总条 -->
    <div style="display: flex; gap: var(--space-2); flex-wrap: wrap; margin-bottom: 12px; align-items: center">
      <span class="badge b-blue">产品种类 {{ balances.length }}</span>
      <span class="badge b-blue">总件数 {{ totalQty.toLocaleString() }}</span>
      <span class="badge b-blue">成本金额 {{ totalValue.toLocaleString() }}</span>
      <span class="badge b-gray" v-for="w in warehouses" :key="w.id">{{ w.name }}</span>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <h3>
        库存余额
        <span class="more" style="display: flex; gap: var(--space-2); align-items: center">
          <input
            v-model="searchKw"
            placeholder="输入 OE 号或产品名搜索（自动模糊匹配）"
            style="width: 260px; height: 28px; border: 1px solid var(--line); border-radius: var(--radius-md); padding: 0 10px; font-size: var(--fs-sm)"
            @input="onSearch"
          />
          <select v-model="whFilter" style="height: 28px; border: 1px solid var(--line); border-radius: var(--radius-md); font-size: var(--fs-sm); padding: 0 8px" @change="load">
            <option value="">全部仓库</option>
            <option v-for="w in warehouses" :key="w.id" :value="w.id">{{ w.name }}</option>
          </select>
        </span>
      </h3>
      <div class="table-scroll" style="height: 360px">
      <table class="table" style="font-size: var(--fs-sm)">
        <thead>
          <tr><th style="padding: 7px 10px">产品编码</th><th style="padding: 7px 10px">OE 号</th><th style="padding: 7px 10px">品名（中 / 英）</th><th style="padding: 7px 10px">仓库</th><th class="num" style="padding: 7px 10px">库存数量</th><th class="num" style="padding: 7px 10px">加权成本</th><th class="num" style="padding: 7px 10px">库存金额</th></tr>
        </thead>
        <tbody>
          <tr v-for="b in balancesPg" :key="b.product_id + '-' + b.warehouse_id" :style="b.safety_qty > 0 && b.qty < b.safety_qty ? 'background:#FEF2F2' : ''">
            <td style="padding: 6px 10px">{{ b.code }}</td>
            <td style="padding: 6px 10px; font-family: Consolas, monospace; color: var(--blue)">{{ b.oe_no || '—' }}</td>
            <td style="padding: 6px 10px">{{ b.name_cn }} / {{ b.name_en || '—' }}</td>
            <td style="padding: 6px 10px"><span class="badge b-gray">{{ b.warehouse }}</span></td>
            <td class="num" style="padding: 6px 10px" :style="b.safety_qty > 0 && b.qty < b.safety_qty ? 'color:var(--red);font-weight:700' : ''">
              {{ b.qty }}
              <span v-if="b.safety_qty > 0 && b.qty < b.safety_qty" class="badge b-red" style="margin-left: 2px">低</span>
            </td>
            <td class="num" style="padding: 6px 10px">{{ b.avg_cost != null ? b.avg_cost.toFixed(2) : '—' }}</td>
            <td class="num" style="padding: 6px 10px">{{ b.value != null ? b.value.toFixed(2) : '—' }}</td>
          </tr>
          <tr v-if="!balances.length">
            <td colspan="7" style="text-align: center; color: var(--muted); padding: 20px">无匹配库存</td>
          </tr>
          <tr v-if="balances.length" style="background: var(--card); font-weight: 700">
            <td colspan="4" style="padding: 8px 10px">合计（{{ balances.length }} 条）</td>
            <td class="num" style="padding: 8px 10px">{{ totalQty.toLocaleString() }}</td>
            <td class="num" style="padding: 8px 10px"></td>
            <td class="num" style="padding: 8px 10px; color: var(--blue)">{{ totalValue.toFixed(2) }}</td>
          </tr>
        </tbody>
      </table>
      </div>
      <Pager :total="balances.length" :page="balPage" :size="12" @update:page="balPage = $event" />
      <div class="hint"><b style="color: var(--dark)">当前库存总金额：{{ totalValue.toLocaleString() }}</b>（随搜索/仓库筛选实时变化）· 输入即搜（无需回车）· 库存低于安全库存标红 · 移动加权成本为利润核算依据</div>
    </div>

    <div class="card">
      <h3>最近库存流水 <span class="more">每笔变动可追溯</span></h3>
      <div class="table-scroll" style="height: 300px">
      <table class="table" style="font-size: var(--fs-sm)">
        <thead>
          <tr><th style="padding: 7px 10px">时间</th><th style="padding: 7px 10px">产品</th><th style="padding: 7px 10px">仓库</th><th style="padding: 7px 10px">类型</th><th class="num" style="padding: 7px 10px">变动</th><th style="padding: 7px 10px">关联单据</th><th style="padding: 7px 10px">备注</th></tr>
        </thead>
        <tbody>
          <tr v-for="m in movesPg" :key="m.id">
            <td style="padding: 6px 10px">{{ m.at.slice(5, 16).replace('T', ' ') }}</td>
            <td style="padding: 6px 10px">{{ m.product }}</td>
            <td style="padding: 6px 10px">{{ m.warehouse }}</td>
            <td style="padding: 6px 10px"><span class="badge" :class="m.qty > 0 ? 'b-green' : 'b-red'">{{ typeText(m.move_type) }}</span></td>
            <td class="num" style="padding: 6px 10px">{{ m.qty > 0 ? '+' : '' }}{{ m.qty }}</td>
            <td style="padding: 6px 10px">{{ m.ref_no || '—' }}</td>
            <td style="padding: 6px 10px">{{ m.note || '—' }}</td>
          </tr>
        </tbody>
      </table>
      </div>
      <Pager :total="moves.length" :page="mvPage" :size="10" @update:page="mvPage = $event" />
    </div>
    <!-- 库存盘点单 -->
    <div class="card" style="margin-top: 12px">
      <h3><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg> 库存盘点单 <span class="more"><button class="btn primary sm" @click="openNewTake">＋ 新建盘点单</button></span></h3>
      <table class="table" style="font-size: var(--fs-sm)">
        <thead><tr><th>盘点单号</th><th>仓库</th><th class="num">盘点项</th><th class="num">差异项</th><th>状态</th><th>创建时间</th><th>操作</th></tr></thead>
        <tbody>
          <tr v-for="s in takesPg" :key="s.id">
            <td style="color: var(--blue); font-weight: 600">{{ s.take_no }}</td>
            <td>{{ s.warehouse }}</td>
            <td class="num">{{ s.item_count }}</td>
            <td class="num" :style="s.diff_count ? 'color: var(--red); font-weight: 700' : ''">{{ s.diff_count }}</td>
            <td><span class="badge" :class="s.status === 'CONFIRMED' ? 'b-green' : 'b-yellow'">{{ s.status_text }}</span></td>
            <td>{{ (s.created_at || '').slice(5, 16).replace('T', ' ') }}</td>
            <td>
              <span style="color: var(--blue); cursor: pointer" @click="openTake(s.id)">查看</span>
              · <span style="color: var(--blue); cursor: pointer" @click="exportTake(s.id)">导出</span>
              <template v-if="s.status === 'DRAFT'"> · <span style="color: var(--green); cursor: pointer" @click="confirmTake(s)">确认盘点</span></template>
            </td>
          </tr>
          <tr v-if="!takes.length"><td colspan="7" style="text-align:center;color:var(--muted);padding:12px">暂无盘点单 · 点「新建盘点单」按仓库生成账面快照</td></tr>
        </tbody>
      </table>
      <Pager :total="takes.length" :page="tkPage" :size="10" @update:page="tkPage = $event" />
      <div class="hint">盘点流程：建单锁账面 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 录实盘 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 确认自动生成盘盈/盘亏调账流水（每笔进库存流水可追溯）</div>
    </div>

    <!-- 盘点单（新建/查看） -->
    <div v-if="takeVisible" class="modal-mask" @click.self="takeVisible = false">
      <div class="modal-box" style="width: 880px; max-height: 86vh; overflow-y: auto">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg>{{ takeForm.id ? '盘点单 ' + takeForm.take_no : '新建盘点单' }}</h3>
          <button class="btn sm" style="margin-left: auto" @click="takeVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div v-if="!takeForm.id" class="form-row">
          <div class="field"><label>盘点仓库</label>
            <select v-model="takeForm.warehouse_id"><option v-for="w in warehouses" :key="w.id" :value="w.id">{{ w.name }}</option></select>
          </div>
          <div class="field"><label>备注</label><input v-model="takeForm.note" placeholder="季度盘点 / 交接盘点…" /></div>
          <button class="btn primary" style="align-self: flex-end" @click="createTake">生成盘点表</button>
        </div>
        <template v-else>
          <div class="hint" style="margin: 0 0 8px">{{ takeForm.warehouse }} · {{ takeForm.status_text }} · 共 {{ takeForm.items.length }} 项</div>
          <div class="table-scroll" style="max-height: 430px">
            <table class="table" style="font-size: var(--fs-sm)">
              <thead><tr><th>编码</th><th>品名</th><th class="num">账面数</th><th class="num">实盘数</th><th class="num">差异</th></tr></thead>
              <tbody>
                <tr v-for="it in takeForm.items" :key="it.id">
                  <td>{{ it.code }}</td>
                  <td>{{ it.name }}</td>
                  <td class="num">{{ it.book_qty }}</td>
                  <td class="num">
                    <input v-model.number="it.real_qty" type="number" :disabled="takeForm.status === 'CONFIRMED'"
                      style="width: 82px; text-align: right; border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 2px 6px" />
                  </td>
                  <td class="num" :style="((it.real_qty ?? it.book_qty) - it.book_qty) ? 'color: var(--red); font-weight: 700' : ''">
                    {{ ((it.real_qty ?? it.book_qty) - it.book_qty) || 0 }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
            <button class="btn" @click="exportTake(takeForm.id)">导出盘点表</button>
            <template v-if="takeForm.status === 'DRAFT'">
              <button class="btn" @click="saveCounts">保存实盘数</button>
              <button class="btn primary" @click="confirmTake()">确认盘点（生成调账）</button>
            </template>
          </div>
        </template>
      </div>
    </div>

    <div class="foot-note">汽配外贸 ERP</div>

    <!-- 手工出入库 -->
    <div v-if="moveVisible" class="modal-mask" @click.self="moveVisible = false">
      <div class="modal-box" style="width: 480px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">手工出入库</h3>
          <button class="btn sm" style="margin-left: auto" @click="moveVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="field">
          <label>产品（模糊搜索）</label>
          <input v-model="prodKw" placeholder="OE / 名称，输入即搜" @input="searchProducts" />
        </div>
        <div v-if="searchResults.length" class="hint" style="margin: 6px 0">
          <span v-for="p in searchResults" :key="p.id" class="tag-pill" style="cursor: pointer" @click="pickProduct(p)">
            {{ p.oe_numbers[0]?.oe_no || '' }} {{ p.name_cn }}
          </span>
        </div>
        <div class="hint" style="margin: 4px 0" v-if="mvForm.product_id">已选：{{ pickedName }}</div>
        <div class="form-row" style="margin-top: 8px">
          <div class="field">
            <label>类型</label>
            <select v-model="mvForm.move_type">
              <option value="SAMPLE">样品领用（出）</option>
              <option value="IN_RETURN">退货入库（入）</option>
              <option value="OUT_RETURN">退货出库（出）</option>
              <option value="ADJUST">盘盈亏调账（±）</option>
            </select>
          </div>
          <div class="field">
            <label>仓库</label>
            <select v-model="mvForm.warehouse_id">
              <option v-for="w in warehouses" :key="w.id" :value="w.id">{{ w.name }}</option>
            </select>
          </div>
          <div class="field"><label>数量（正入负出）</label><input v-model.number="mvForm.qty" type="number" /></div>
        </div>
        <div class="field" style="margin-top: 10px"><label>备注</label><input v-model="mvForm.note" /></div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="moveVisible = false">取消</button>
          <button class="btn primary" @click="submitMove">确认</button>
        </div>
      </div>
    </div>

    <!-- 仓库管理 -->
    <div v-if="whVisible" class="modal-mask" @click.self="whVisible = false">
      <div class="modal-box" style="width: 480px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">仓库管理</h3>
          <button class="btn sm" style="margin-left: auto" @click="whVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <table class="table">
          <thead><tr><th>仓库名称</th><th>类型</th><th>库存数</th><th>操作</th></tr></thead>
          <tbody>
            <tr v-for="w in warehouses" :key="w.id">
              <td>{{ w.name }}</td>
              <td><span class="badge b-gray">{{ whTypeText(w.type) }}</span></td>
              <td class="num">{{ whQty(w.id) }}</td>
              <td>
                <span style="color: var(--blue); cursor: pointer" @click="renameWh(w)">重命名</span>
                ·
                <span style="color: var(--red); cursor: pointer" @click="deleteWh(w)">删除</span>
              </td>
            </tr>
          </tbody>
        </table>
        <div class="form-row" style="margin-top: 10px">
          <div class="field"><label>新仓库名称</label><input v-model="whForm.name" placeholder="如 样品仓 / 退货仓 / 义乌仓" /></div>
          <div class="field" style="flex: 0 0 130px">
            <label>类型</label>
            <select v-model="whForm.type">
              <option value="FINISHED">成品仓</option>
              <option value="SAMPLE">样品仓</option>
              <option value="RETURN">退货仓</option>
            </select>
          </div>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 12px; justify-content: flex-end">
          <button class="btn" @click="whVisible = false">关闭</button>
          <button class="btn primary" @click="saveWh">＋ 添加仓库</button>
        </div>
      </div>
    </div>

    <!-- 转移库存（删除仓库前） -->
    <div v-if="transferVisible && transferWh" class="modal-mask" @click.self="transferVisible = false">
      <div class="modal-box" style="width: 420px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">转移库存后删除「{{ transferWh.name }}」</h3>
          <button class="btn sm" style="margin-left: auto" @click="transferVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="notice">
          <span><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3 2 21h20z M12 9v5 M12 18h.01"/></svg></span>
          <div>该仓库仍有库存（{{ whQty(transferWh.id) }} 件）。删除前需将全部库存转移到其他仓库，转移记录会进流水。</div>
        </div>
        <div class="field" style="margin-top: 12px">
          <label>转移到哪个仓库</label>
          <select v-model="transferTarget">
            <option v-for="w in warehouses.filter((x) => x.id !== transferWh.id)" :key="w.id" :value="w.id">{{ w.name }}</option>
          </select>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="transferVisible = false">取消</button>
          <button class="btn primary" :disabled="!transferTarget" @click="doTransferDelete">转移并删除</button>
        </div>
      </div>
    </div>

    <!-- 期初库存导入 -->
    <div v-if="openingVisible" class="modal-mask" @click.self="openingVisible = false">
      <div class="modal-box" style="width: 520px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">期初库存导入</h3>
          <button class="btn sm" style="margin-left: auto" @click="openingVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="dropzone" @click="$refs.openingInput.click()">
          <div class="big">拖入期初库存 Excel，或点击选择</div>
          <div class="small">列支持：编码 / OE号 · 数量 · 成本（可选，缺省用标准价）· 仓库（可选，缺省成品仓）</div>
        </div>
        <input ref="openingInput" type="file" accept=".xlsx,.xlsm" style="display: none" @change="onOpeningFile" />
        <div v-if="openingFile" class="hint">已选择：<b>{{ openingFile.name }}</b></div>
        <div v-if="openingResult" class="hint">
          导入成功 <b style="color: var(--green)">{{ openingResult.updated }}</b> 条 ·
          跳过 <b style="color: var(--red)">{{ openingResult.errors }}</b> 条（产品不存在或数量无效）
        </div>
        <div class="hint">按 编码 或 OE 号匹配产品；重复导入累加数量（流水留痕"期初导入"）；仓库不存在自动创建</div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="downloadOpeningTpl"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6"/></svg> 下载模板</button>
          <button class="btn" @click="openingVisible = false">关闭</button>
          <button class="btn primary" :disabled="!openingFile" @click="doOpeningImport">开始导入</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import api from '../api'
import { confirmBox, toast } from '../ui'

const balances = ref([])
const moves = ref([])
const balPage = ref(1)
const mvPage = ref(1)
const balancesPg = computed(() => balances.value.slice((balPage.value - 1) * 12, balPage.value * 12))
const movesPg = computed(() => moves.value.slice((mvPage.value - 1) * 10, mvPage.value * 10))

// ============ 库存盘点单 ============
const takes = ref([])
const tkPage = ref(1)
const takesPg = computed(() => takes.value.slice((tkPage.value - 1) * 10, tkPage.value * 10))
const takeVisible = ref(false)
const takeForm = reactive({ id: null, items: [], warehouse_id: null, note: '', take_no: '', warehouse: '', status: 'DRAFT', status_text: '', diff_total: 0 })
async function loadTakes() {
  try {
    takes.value = await api.listStocktakes()
  } catch {
    /* 静默 */
  }
}
function openNewTake() {
  Object.assign(takeForm, { id: null, items: [], warehouse_id: warehouses.value[0]?.id || null, note: '', take_no: '', warehouse: '', status: 'DRAFT', status_text: '', diff_total: 0 })
  takeVisible.value = true
}
async function createTake() {
  try {
    const r = await api.createStocktake({ warehouse_id: takeForm.warehouse_id, note: takeForm.note })
    Object.assign(takeForm, r)
    toast('盘点表已生成，录入实盘数后确认')
    loadTakes()
  } catch (e) {
    toast(e.message)
  }
}
async function openTake(id) {
  try {
    Object.assign(takeForm, await api.getStocktake(id))
    takeVisible.value = true
  } catch (e) {
    toast(e.message)
  }
}
async function saveCounts() {
  try {
    const r = await api.saveStocktakeCounts(takeForm.id, {
      items: takeForm.items.map((i) => ({ item_id: i.id, real_qty: i.real_qty, note: i.note }))
    })
    Object.assign(takeForm, r)
    toast('实盘数已保存')
    loadTakes()
  } catch (e) {
    toast(e.message)
  }
}
async function confirmTake(s) {
  const t = s || takeForm
  if (!(await confirmBox(`确认盘点 ${t.take_no}？差异项将自动生成盘盈/盘亏调账流水（不可撤销）`))) return
  try {
    Object.assign(takeForm, await api.confirmStocktake(t.id))
    toast('盘点已确认，调账流水已生成')
    loadTakes()
    load()
  } catch (e) {
    toast(e.message)
  }
}
function exportTake(id) {
  api
    .exportStocktake(id)
    .then((blob) => {
      const a = document.createElement('a')
      a.href = URL.createObjectURL(blob)
      a.download = '盘点表.xlsx'
      a.click()
    })
    .catch((e) => toast(e.message))
}
const warehouses = ref([])
const whFilter = ref('')
const searchKw = ref('')
const moveVisible = ref(false)
const whVisible = ref(false)
const transferVisible = ref(false)
const openingVisible = ref(false)
const prodKw = ref('')
const searchResults = ref([])
const pickedName = ref('')
const openingFile = ref(null)
const openingResult = ref(null)
const transferWh = ref(null)
const transferTarget = ref(null)
const mvForm = reactive({ product_id: null, move_type: 'SAMPLE', qty: -1, note: '', warehouse_id: null })
const whForm = reactive({ name: '', type: 'FINISHED' })

const totalQty = computed(() => balances.value.reduce((s, b) => s + (b.qty || 0), 0))
const totalValue = computed(() => balances.value.reduce((s, b) => s + (b.value || 0), 0))
const typeText = (t) => ({ IN_PURCHASE: '采购入库', OUT_SALE: '销售出库', IN_RETURN: '退货入库', OUT_RETURN: '退货出库', SAMPLE: '样品领用', ADJUST: '调账', OPENING: '期初导入' }[t] || t)
const whTypeText = (t) => ({ FINISHED: '成品仓', SAMPLE: '样品仓', RETURN: '退货仓' }[t] || t)

async function load() {
  try {
    const [bs, ms, ws, ts] = await Promise.all([
      api.stockBalances(whFilter.value || undefined, searchKw.value || undefined),
      api.stockMoves(),
      api.listWarehouses(),
      api.listStocktakes()
    ])
    balances.value = bs
    moves.value = ms
    warehouses.value = ws
    takes.value = ts
    if (!mvForm.warehouse_id && ws.length) mvForm.warehouse_id = ws[0].id
  } catch (e) {
    toast(e.message)
  }
}

// 实时模糊搜索：输入即查（300ms 防抖，无需按钮/回车）
let searchTimer = null
function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(load, 300)
}

function whQty(whId) {
  return balances.value.filter((b) => b.warehouse_id === whId).reduce((s, b) => s + (b.qty || 0), 0)
}
function openWh() {
  whVisible.value = true
  api.listWarehouses().then((ws) => (warehouses.value = ws)).catch(() => {})
}
async function renameWh(w) {
  const name = window.prompt(`修改仓库名称（当前：${w.name}）`, w.name)
  if (!name || name === w.name) return
  try {
    await api.updateWarehouse(w.id, { name })
    toast('仓库已重命名')
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function deleteWh(w) {
  try {
    await api.deleteWarehouse(w.id)
    toast('仓库已删除')
    load()
  } catch (e) {
    // 仍有库存 → 弹出转移对话框
    if (String(e.message).includes('库存')) {
      transferWh.value = w
      transferTarget.value = warehouses.value.find((x) => x.id !== w.id)?.id || null
      transferVisible.value = true
    } else {
      toast(e.message)
    }
  }
}
async function doTransferDelete() {
  if (!transferWh.value || !transferTarget.value) return
  try {
    const r = await api.transferWarehouse(transferWh.value.id, { target_warehouse_id: transferTarget.value })
    toast(`已转移 ${r.moved} 个产品到 ${r.target}`)
    await api.deleteWarehouse(transferWh.value.id)
    toast('仓库已删除')
    transferVisible.value = false
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function saveWh() {
  if (!whForm.name.trim()) return toast('请填写仓库名称')
  try {
    await api.createWarehouse({ ...whForm })
    toast('仓库已添加')
    whForm.name = ''
    load()
  } catch (e) {
    toast(e.message)
  }
}
let prodTimer = null
function searchProducts() {
  clearTimeout(prodTimer)
  if (!prodKw.value.trim()) return (searchResults.value = [])
  prodTimer = setTimeout(async () => {
    const res = await api.listProducts({ keyword: prodKw.value.trim(), page: 1, size: 5 })
    searchResults.value = res.items
  }, 250)
}
function pickProduct(p) {
  mvForm.product_id = p.id
  pickedName.value = `${p.oe_numbers[0]?.oe_no || ''} ${p.name_cn}`
  searchResults.value = []
}
async function submitMove() {
  if (!mvForm.product_id) return toast('请选择产品')
  if (['SAMPLE', 'OUT_RETURN'].includes(mvForm.move_type)) mvForm.qty = -Math.abs(mvForm.qty)
  if (mvForm.move_type === 'IN_RETURN') mvForm.qty = Math.abs(mvForm.qty)
  try {
    await api.stockMove({ ...mvForm })
    toast('库存已更新')
    moveVisible.value = false
    load()
  } catch (e) {
    toast(e.message)
  }
}
function onOpeningFile(e) {
  openingFile.value = e.target.files?.[0] || null
  openingResult.value = null
}
function downloadOpeningTpl() {
  const csv = '\uFEFF编码,OE号,数量,成本,仓库\nHP-0001,,320,18.6,成品仓\n,25212-03980,760,,成品仓\n'
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }))
  a.download = '期初库存导入模板.csv'
  a.click()
}
async function doOpeningImport() {
  if (!openingFile.value) return
  try {
    openingResult.value = await api.importOpening(openingFile.value)
    toast('期初库存导入完成')
    load()
  } catch (e) {
    toast(e.message)
  }
}
async function exportStock() {
  try {
    const blob = await api.exportXlsx('stock')
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = '库存余额.xlsx'
    a.click()
  } catch (e) {
    toast(e.message)
  }
}
async function dlTemplate(kind) {
  try {
    const blob = await api.importTemplate(kind)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `导入模板_${kind}.xlsx`
    a.click()
  } catch (e) {
    toast(e.message)
  }
}
onMounted(load)
</script>
