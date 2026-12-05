<template>
  <div class="app">
    <!-- ======================= SIDEBAR（与原型一致） ======================= -->
    <aside class="sidebar">
      <div class="logo">
        <img v-if="brand.logo" :src="brand.logo" class="logomark" style="object-fit: contain" />
        <div v-else class="logomark">H</div>
        <div>
          <div class="name">{{ brand.name }}</div>
          <div class="sub">{{ brand.sub }}</div>
        </div>
      </div>

      <div class="nav-group">
        <div class="nav-title">工作</div>
        <div class="nav-item" :class="{ active: isActive('/dashboard') }" @click="go('/dashboard')">
          <span class="ico">🏠</span>工作台
        </div>
        <div class="nav-item" :class="{ active: isActive('/quick-price') }" @click="go('/quick-price')">
          <span class="ico">⚡</span>快速查价
        </div>
      </div>

      <div class="nav-group">
        <div class="nav-title">基础数据</div>
        <div class="nav-item" :class="{ active: isActive('/products') }" @click="go('/products')">
          <span class="ico">📦</span>产品中心
        </div>
        <div class="nav-item" :class="{ active: isActive('/crm') }" @click="go('/crm')">
          <span class="ico">👥</span>CRM
        </div>
      </div>

      <div class="nav-group">
        <div class="nav-title">业务主线</div>
        <div class="nav-item" :class="{ active: isActive('/quote-import') }" @click="go('/quote-import')">
          <span class="ico">📥</span>询价导入
        </div>
        <div class="nav-item" :class="{ active: isActive('/quotes') }" @click="go('/quotes')">
          <span class="ico">🧾</span>报价编辑
        </div>
        <div class="nav-item" :class="{ active: isActive('/orders') }" @click="go('/orders')">
          <span class="ico">📋</span>销售订单
        </div>
        <div class="nav-item" :class="{ active: isActive('/purchase') }" @click="go('/purchase')">
          <span class="ico">🛒</span>采购
        </div>
        <div class="nav-item" :class="{ active: isActive('/stock') }" @click="go('/stock')">
          <span class="ico">🏬</span>库存
        </div>
        <div class="nav-item" :class="{ active: isActive('/shipping-board') }" @click="go('/shipping-board')">
          <span class="ico">🚢</span>出运跟单
        </div>
        <div class="nav-item" :class="{ active: isActive('/documents') }" @click="go('/documents')">
          <span class="ico">📄</span>单证
        </div>
      </div>

      <div class="nav-group">
        <div class="nav-title">财务与支撑</div>
        <div class="nav-item" :class="{ active: isActive('/finance') }" @click="go('/finance')">
          <span class="ico">💰</span>财务
        </div>
        <div class="nav-item" :class="{ active: isActive('/reports') }" @click="go('/reports')">
          <span class="ico">📊</span>报表
        </div>
        <div class="nav-item" :class="{ active: isActive('/system') }" @click="go('/system')">
          <span class="ico">⚙️</span>系统管理
        </div>
        <div class="nav-item" :class="{ active: isActive('/material') }" @click="go('/material')">
          <span class="ico">🖼️</span>素材管理
        </div>
        <div class="nav-item" :class="{ active: isActive('/growth') }" @click="go('/growth')">
          <span class="ico">🎯</span>获客工具
        </div>
      </div>

      <div class="foot">原型仅展示 MVP 核心动线<br>完整规划见《ERP系统规划方案.md》</div>
    </aside>

    <!-- ======================= MAIN ======================= -->
    <div class="main">
      <header class="topbar">
        <div class="crumb">
          <span class="dim">首页</span><span class="sep">/</span><span>{{ $route.meta.title || '工作台' }}</span>
        </div>
        <div class="top-search">
          <input placeholder="全局搜索：OE 号 / 编码 / 客户 / 单号…（Ctrl + K）" @keyup.enter="globalSearch" />
          <div class="bell" style="cursor: pointer" title="帮助手册" @click="helpVisible = true">❓</div>
        <div class="bell">🔔<span class="dot"></span></div>
          <div class="avatar">{{ (user.name || '用')[0] }}</div>
          <div class="user-name" style="cursor: pointer" title="点击退出登录" @click="logout">
            {{ user.name || '用户' }} · {{ user.role || '业务' }}
          </div>
        </div>
      </header>

      <div class="content">
        <router-view />
      </div>
      <footer class="app-footer">汽配外贸 ERP · 汽车配件外贸管理系统</footer>
    </div>

    <!-- 命令面板（Ctrl+K） -->
    <div v-if="cmdVisible" class="modal-mask" style="align-items: flex-start; padding-top: 12vh" @click.self="cmdVisible = false">
      <div class="modal-box" style="width: 560px; padding: 0; overflow: hidden">
        <input
          ref="cmdInput"
          v-model="cmdQ"
          placeholder="搜索客户 / 订单号 / OE 号 / 产品 / 线索……（↑↓ 选择，Enter 打开）"
          style="width: 100%; height: 48px; border: 0; border-bottom: 1px solid var(--line); padding: 0 16px; font-size: 14px; outline: none"
          @input="cmdSearch"
          @keydown.down.prevent="cmdMove(1)"
          @keydown.up.prevent="cmdMove(-1)"
          @keydown.enter.prevent="cmdEnter"
        />
        <div style="max-height: 380px; overflow: auto">
          <template v-for="grp in cmdGroups" :key="grp.name">
            <div v-if="grp.items.length" style="padding: 8px 16px 2px; font-size: 10px; color: var(--muted); letter-spacing: 1px">{{ grp.name }}</div>
            <div
              v-for="(it, i) in grp.items"
              :key="grp.name + i"
              class="cmd-item"
              :class="{ active: cmdFlatIndex(grp, i) === cmdSel }"
              style="display: flex; align-items: center; gap: 10px; padding: 8px 16px; cursor: pointer"
              @mouseenter="cmdSel = cmdFlatIndex(grp, i)"
              @click="cmdOpen(it)"
            >
              <span class="badge" :class="cmdBadge(it.type)">{{ cmdTypeText(it.type) }}</span>
              <div style="flex: 1">
                <div style="font-size: 12.5px; font-weight: 600">{{ it.label }}</div>
                <div style="font-size: 11px; color: var(--muted)">{{ it.sub }}</div>
              </div>
            </div>
          </template>
          <div v-if="!cmdGroups.some((g) => g.items.length)" class="hint" style="padding: 18px; text-align: center">输入关键词搜索，或试试 OE 号 / 订单号</div>
        </div>
        <div style="display: flex; gap: 14px; padding: 8px 16px; border-top: 1px solid var(--line); font-size: 10.5px; color: var(--muted)">
          <span>↑↓ 选择</span><span>Enter 打开</span><span>Esc 关闭</span><span style="margin-left: auto">Ctrl+K 随时唤起</span>
        </div>
      </div>
    </div>
    <!-- 帮助手册 -->
    <div v-if="helpVisible" class="modal-mask" @click.self="helpVisible = false">
      <div class="modal-box" style="width: 640px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: 15px">📖 操作手册（速查版）</h3>
          <button class="btn sm" style="margin-left: auto" @click="helpVisible = false">✕ 关闭</button>
        </div>
        <div style="max-height: 60vh; overflow: auto; font-size: 12.5px; line-height: 1.9">
          <b>业务员一天</b>：快速查价（输入型号秒查）→ 新建报价（选客户/加产品/存草稿）→ 生成 PDF 发客户 → 客户确认后「转为订单」→ 登记定金（状态自动变备货中）→ 让跟单建批次出运。<br />
          <b>报价技巧</b>：列表行「复制」= 砍价改价不重录；折扣超阈值自动进审批（批准后才能发送）；Ctrl+K 随时全局搜索。<br />
          <b>财务</b>：付款单超额度自动待审批；利润表看「净利」（已扣运费）；提成按业务员汇总、发放一键标记。<br />
          <b>跟单</b>：订单详情建批次（可填分箱明细）→ 装箱单/唛头/PI 在线预览 → 批次「推进」流转状态 → 国内箱单导入覆盖。<br />
          <b>获客</b>：FB 评论区/群消息整段粘贴自动拆解建档；Chrome 剪藏扩展一键存客户；Maps 一键批量采集。<br />
          <b>客户</b>：CRM 客户详情有 360 时间线；「🔑 门户账号」给客户开自助查单。<br />
          <b>快捷键</b>：Ctrl+K 全局搜索 · Esc 关弹窗 · 输入即搜无需回车。<br />
          <b>安全</b>：业务员看不到成本和别人的单据；关键操作都有日志留痕。
        </div>
        <div style="margin-top: 12px; text-align: right">
          <button class="btn primary" @click="helpVisible = false">知道了</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '../api'

const route = useRoute()
const router = useRouter()
const user = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('user') || '{}')
  } catch {
    return {}
  }
})

function isActive(path) {
  return route.path === path || route.path.startsWith(path + '/')
}
function go(path) {
  router.push(path)
}
function globalSearch(e) {
  const kw = e.target.value?.trim()
  if (kw) router.push({ path: '/products', query: { keyword: kw } })
}
function logout() {
  if (!window.confirm('退出登录？')) return
  localStorage.removeItem('token')
  localStorage.removeItem('user')
  router.push('/login')
}

// ---------------- 命令面板（Ctrl+K） ----------------
const helpVisible = ref(false)
const brand = reactive({ name: 'Hanpei ERP', sub: '汽配外贸管理系统', logo: '' })
async function loadBrand() {
  try {
    const b = await api.sysBrand()
    brand.name = b.brand_name
    brand.sub = b.brand_sub
    if (b.has_logo) {
      const blob = await api.sysBrandLogo()
      brand.logo = URL.createObjectURL(blob)
    }
  } catch {
    /* 默认品牌 */
  }
}
onMounted(loadBrand)
const cmdVisible = ref(false)
const cmdQ = ref('')
const cmdSel = ref(0)
const cmdResults = ref({ customers: [], orders: [], quotes: [], products: [], leads: [] })
const cmdInput = ref(null)

const cmdGroups = computed(() => [
  { name: '客户', items: cmdResults.value.customers || [] },
  { name: '订单', items: cmdResults.value.orders || [] },
  { name: '报价', items: cmdResults.value.quotes || [] },
  { name: '产品', items: cmdResults.value.products || [] },
  { name: '线索', items: cmdResults.value.leads || [] }
])
function cmdFlatIndex(grp, i) {
  let n = 0
  for (const g of cmdGroups.value) {
    if (g === grp) return n + i
    n += g.items.length
  }
  return n
}
const cmdBadge = (t) => ({ customer: 'b-blue', order: 'b-green', quote: 'b-yellow', product: 'b-gray', lead: 'b-blue' }[t] || 'b-gray')
const cmdTypeText = (t) => ({ customer: '客户', order: '订单', quote: '报价', product: '产品', lead: '线索' }[t] || t)

let cmdTimer = null
function cmdSearch() {
  clearTimeout(cmdTimer)
  cmdSel.value = 0
  cmdTimer = setTimeout(async () => {
    try {
      cmdResults.value = await api.globalSearch(cmdQ.value)
    } catch {
      /* 静默 */
    }
  }, 250)
}
function cmdMove(d) {
  const total = cmdGroups.value.reduce((n, g) => n + g.items.length, 0)
  if (!total) return
  cmdSel.value = (cmdSel.value + d + total) % total
}
function cmdOpen(it) {
  cmdVisible.value = false
  cmdQ.value = ''
  const map = { customer: '/crm', order: `/orders/${it.id}`, quote: `/quotes/${it.id}`, product: '/products', lead: '/growth' }
  router.push(map[it.type] || '/dashboard')
}
function cmdEnter() {
  const flat = cmdGroups.value.flatMap((g) => g.items)
  if (flat[cmdSel.value]) cmdOpen(flat[cmdSel.value])
}
function onKey(e) {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    cmdVisible.value = !cmdVisible.value
    if (cmdVisible.value) {
      cmdSearch()
      setTimeout(() => cmdInput.value?.focus(), 50)
    }
  }
  if (e.key === 'Escape') cmdVisible.value = false
}
onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>
