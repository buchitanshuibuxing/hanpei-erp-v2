<template>
  <div>
    <div class="page-head">
      <h2>产品中心</h2>
      <div class="actions">
        <button class="btn" @click="importVisible = true"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg> Excel 导入</button>
        <button class="btn" @click="imgVisible = true"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18v14H3z M3 16l5-5 4 4 3-3 6 6 M8.5 9a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3"/></svg> 批量上传图片</button>
        <button class="btn primary" @click="openCreate">＋ 新增产品</button>
      </div>
    </div>

    <div class="card" style="margin-bottom: 12px">
      <div class="form-row">
        <div class="field" style="flex: 2.2">
          <label>搜索（OE 号 / 中英文名称 · 输入即搜）</label>
          <input v-model="keyword" placeholder="输入即搜，如 25100-03011、水泵、filter" @input="onTypeSearch" @keyup.enter="load(1)" />
        </div>
        <div class="field">
          <label>分类</label>
          <select v-model="categoryId">
            <option value="">全部分类</option>
            <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
          </select>
        </div>
        <div class="field">
          <label>状态</label>
          <select v-model="status">
            <option value="">全部</option>
            <option>在售</option>
            <option>停售</option>
            <option>待开发</option>
          </select>
        </div>
        <div class="field">
          <label>仓库（库存显示）</label>
          <select v-model="warehouseId" @change="load(1)">
            <option value="">全部仓库</option>
            <option v-for="w in warehouses" :key="w.id" :value="w.id">{{ w.name }}</option>
          </select>
        </div>
        <div class="field" style="flex: 0 0 90px; justify-content: flex-end">
          <label>&nbsp;</label>
          <button class="btn primary" style="width: 100%; justify-content: center" @click="load(1)">查询</button>
        </div>
      </div>
    </div>

    <div class="card" style="min-height: calc(100vh - 300px)">
      <table class="table">
        <thead>
          <tr>
            <th>产品编码</th><th>OE 号</th><th>品名（中 / 英）</th><th>分类</th><th>包装方式</th>
            <th class="num">库存</th><th class="num">标准价(SAR)</th><th class="center">图片</th><th>状态</th><th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in items" :key="p.id">
            <td>{{ p.code }}</td>
            <td style="color: var(--blue); font-family: Consolas, monospace">{{ p.oe_numbers[0]?.oe_no || '—' }}</td>
            <td>{{ p.name_cn }} / {{ p.name_en || '—' }}</td>
            <td>{{ catName(p.category_id) }}</td>
            <td>{{ p.package_type || '—' }}</td>
            <td class="num" :style="p.stock_qty < 50 ? 'color:var(--red)' : ''">{{ p.stock_qty ? p.stock_qty.toLocaleString() : '0' }}</td>
            <td class="num">{{ Number(p.standard_price).toFixed(2) }}</td>
            <td class="center"><span class="badge b-red">无图</span></td>
            <td><span class="badge b-green">{{ p.status }}</span></td>
            <td><span style="color: var(--blue); cursor: pointer" @click="openEdit(p)">查看 · 编辑</span></td>
          </tr>
        </tbody>
      </table>
      <div style="display: flex; align-items: center; gap: var(--space-2); margin-top: 10px">
        <div class="hint" style="margin: 0; flex: 1">
          共 {{ total }} 条产品 · 第 {{ page }} / {{ pages }} 页 · 库存红色表示低于安全库存 · 图片支持按文件名 OE 号批量上传自动匹配，或从素材库同步
        </div>
        <button class="btn sm" :disabled="page <= 1" @click="load(page - 1)">上一页</button>
        <button class="btn sm" :disabled="page >= pages" @click="load(page + 1)">下一页</button>
      </div>
    </div>
    <div class="foot-note">汽配外贸 ERP</div>

    <!-- 新增/编辑（原型同款 field 布局） -->
    <div v-if="editVisible" class="modal-mask" @click.self="editVisible = false">
      <div class="modal-box" style="width: 680px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">{{ form.id ? '编辑产品' : '新增产品' }}</h3>
          <button class="btn sm" style="margin-left: auto" @click="editVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="form-row">
          <div class="field" style="flex: 1"><label>产品编码 *</label><input v-model="form.code" /></div>
          <div class="field" style="flex: 1"><label>状态</label>
            <select v-model="form.status"><option>在售</option><option>停售</option><option>待开发</option></select>
          </div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field" style="flex: 1"><label>中文名 *</label><input v-model="form.name_cn" /></div>
          <div class="field" style="flex: 1"><label>英文名（客户单据用）</label><input v-model="form.name_en" /></div>
        </div>
        <div class="form-row" style="margin-top: 10px">
          <div class="field" style="flex: 1"><label>包装方式（PACKAGE 列）</label><input v-model="form.package_type" /></div>
          <div class="field" style="flex: 0 0 100px"><label>单位</label><input v-model="form.unit" /></div>
          <div class="field" style="flex: 0 0 130px"><label>标准价</label><input v-model.number="form.standard_price" type="number" step="0.01" /></div>
          <div class="field" style="flex: 0 0 120px"><label>安全库存</label><input v-model.number="form.safety_qty" type="number" placeholder="0=不预警" /></div>
          <div class="field" style="flex: 0 0 100px"><label>币种</label>
            <select v-model="form.currency"><option>USD</option><option>SAR</option><option>AED</option><option>EUR</option></select>
          </div>
        </div>
        <div class="field" style="margin-top: 10px">
          <label>OE 号（逗号分隔多个，首个为主 OE）</label>
          <input v-model="oeText" placeholder="如 25100-03011, 25100-03012" />
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 16px; justify-content: flex-end">
          <button class="btn" @click="editVisible = false">取消</button>
          <button class="btn primary" @click="save">保存</button>
        </div>
      </div>
    </div>

    <!-- 批量上传图片（文件名含 OE 自动匹配） -->
    <div v-if="imgVisible" class="modal-mask" @click.self="imgVisible = false">
      <div class="modal-box" style="width: 520px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">批量上传图片</h3>
          <button class="btn sm" style="margin-left: auto" @click="imgVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="dropzone" @click="$refs.imgInput.click()">
          <div class="big">选择图片（可多选）</div>
          <div class="small">文件名含 OE 号自动匹配产品（如 25100-03011_main.jpg）· 未匹配的进待处理列表</div>
        </div>
        <input ref="imgInput" type="file" accept="image/*" multiple style="display: none" @change="onImgFiles" />
        <div v-if="imgFiles.length" class="hint">已选 {{ imgFiles.length }} 张：<b>{{ imgFiles.map((f) => f.name).join('、') }}</b></div>
        <div v-if="imgResult" class="hint">
          <div><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg> 匹配成功 {{ imgResult.matched.length }} 张：<span v-for="m in imgResult.matched" :key="m.filename" class="tag-pill">{{ m.product }} <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M19 12H5 M11 18l-6-6 6-6"/></svg> {{ m.filename }}</span></div>
          <div v-if="imgResult.unmatched.length" style="color: var(--red)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 未匹配 {{ imgResult.unmatched.length }} 张（文件名无 OE 号，请重命名后重传）：<span v-for="u in imgResult.unmatched" :key="u.filename" class="tag-pill" style="background: var(--red-bg); color: var(--red)">{{ u.filename }}</span></div>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 14px; justify-content: flex-end">
          <button class="btn" @click="imgVisible = false">关闭</button>
          <button class="btn primary" :disabled="!imgFiles.length" @click="doImgUpload">开始上传</button>
        </div>
      </div>
    </div>

    <!-- Excel 导入（原型 dropzone） -->
    <div v-if="importVisible" class="modal-mask" @click.self="importVisible = false">
      <div class="modal-box" style="width: 520px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)">导入产品 Excel</h3>
          <button class="btn sm" style="margin-left: auto" @click="importVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div class="dropzone" @click="$refs.fileInput.click()">
          <div class="big">拖入 .xlsx 文件，或点击选择</div>
          <div class="small">表头支持中英文：编码 / 品名 / 英文名 / OE号 / 包装方式 / 单位 / 标准价 / 分类…</div>
          <button class="btn sm" style="margin-top: 8px" @click="dlTemplate('products')"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6"/></svg> 下载导入模板</button>
        </div>
        <input ref="fileInput" type="file" accept=".xlsx,.xlsm" style="display: none" @change="onFile" />
        <div v-if="importFile" class="hint">已选择：<b>{{ importFile.name }}</b></div>
        <div v-if="importResult" class="hint">
          新增 {{ importResult.created }} 条 · 更新 {{ importResult.updated }} 条 · 新增 OE {{ importResult.oe_added }} 个
          <div v-for="(err, i) in importResult.errors" :key="i" style="color: var(--red)">{{ err }}</div>
        </div>
        <div style="display: flex; gap: var(--space-2); margin-top: 16px; justify-content: flex-end">
          <button class="btn" @click="importVisible = false">关闭</button>
          <button class="btn primary" :disabled="!importFile" @click="doImport">开始导入</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api'
import { confirmBox, toast } from '../ui'

const route = useRoute()
const items = ref([])
const total = ref(0)
const page = ref(1)
const size = 20
const pages = computed(() => Math.max(1, Math.ceil(total.value / size)))
const keyword = ref(route.query.keyword || '')
const status = ref('')
const categoryId = ref('')
const warehouseId = ref('')
const categories = ref([])
const warehouses = ref([])

const editVisible = ref(false)
const importVisible = ref(false)
const importFile = ref(null)
const importResult = ref(null)
const oeText = ref('')
const form = reactive({})

function catName(id) {
  return categories.value.find((c) => c.id === id)?.name || '—'
}

async function load(p = 1) {
  page.value = p
  try {
    const res = await api.listProducts({
      page: p,
      size,
      keyword: keyword.value,
      status: status.value,
      warehouse_id: warehouseId.value || undefined
    })
    items.value = res.items
    total.value = res.total
  } catch (e) {
    toast(e.message)
  }
}

// 输入即搜（300ms 防抖，无需按钮/回车）
let typeTimer = null
function onTypeSearch() {
  clearTimeout(typeTimer)
  typeTimer = setTimeout(() => load(1), 300)
}

function openCreate() {
  Object.assign(form, {
    id: null, code: '', name_cn: '', name_en: '', package_type: '', unit: 'pcs',
    standard_price: 0, safety_qty: 0, currency: 'USD', status: '在售'
  })
  oeText.value = ''
  editVisible.value = true
}

function openEdit(p) {
  Object.assign(form, {
    id: p.id, code: p.code, name_cn: p.name_cn, name_en: p.name_en, package_type: p.package_type,
    unit: p.unit, standard_price: p.standard_price, safety_qty: p.safety_qty || 0, currency: p.currency, status: p.status
  })
  oeText.value = p.oe_numbers.map((o) => o.oe_no).join(', ')
  editVisible.value = true
}

async function save() {
  if (!form.code || !form.name_cn) {
    toast('编码和中文名为必填')
    return
  }
  const oe_numbers = oeText.value
    .split(/[,，;；\s]+/)
    .map((s) => s.trim())
    .filter(Boolean)
    .map((oe_no, i) => ({ oe_no, oe_type: 'OE', is_primary: i === 0 }))
  try {
    if (form.id) await api.updateProduct(form.id, { ...form, oe_numbers })
    else await api.createProduct({ ...form, oe_numbers })
    toast('保存成功')
    editVisible.value = false
    load()
  } catch (e) {
    toast(e.message)
  }
}

function onFile(e) {
  importFile.value = e.target.files?.[0] || null
  importResult.value = null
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

// 批量上传图片（文件名含 OE 号自动匹配）
const imgVisible = ref(false)
const imgFiles = ref([])
const imgResult = ref(null)
function onImgFiles(e) {
  imgFiles.value = Array.from(e.target.files || [])
  imgResult.value = null
}
async function doImgUpload() {
  if (!imgFiles.value.length) return
  try {
    imgResult.value = await api.assetUploadImages(imgFiles.value)
    toast(`匹配 ${imgResult.value.matched.length} 张，待处理 ${imgResult.value.unmatched.length} 张`)
  } catch (e) {
    toast(e.message)
  }
}

async function doImport() {
  if (!importFile.value) return
  try {
    importResult.value = await api.importProducts(importFile.value)
    toast('导入完成')
    load(1)
  } catch (e) {
    toast(e.message)
  }
}

function uploadTip() {
  toast('批量上传图片将按文件名 OE 号自动匹配（随图片功能批次启用）')
}

onMounted(() => {
  load(1)
  api.listCategories().then((cs) => (categories.value = cs)).catch(() => {})
  api.listWarehouses().then((ws) => (warehouses.value = ws)).catch(() => {})
})
</script>
