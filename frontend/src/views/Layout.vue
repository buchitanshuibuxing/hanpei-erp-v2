<template>
  <div class="app">
    <a class="skip-link" href="#main-content">跳到主内容</a>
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
        <div class="nav-item" role="link" tabindex="0" aria-label="工作台" @keydown.enter="go('/dashboard')" :class="{ active: isActive('/dashboard') }" @click="go('/dashboard')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 10.5 12 3l9 7.5 M5 9.5V21h14V9.5 M9.5 21v-6h5v6"/></svg></span>工作台
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="快速查价" @keydown.enter="go('/quick-price')" :class="{ active: isActive('/quick-price') }" @click="go('/quick-price')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2 4 14h6l-1 8 9-12h-6z"/></svg></span>快速查价
        </div>
      </div>

      <div class="nav-group">
        <div class="nav-title">基础数据</div>
        <div class="nav-item" role="link" tabindex="0" aria-label="产品中心" @keydown.enter="go('/products')" :class="{ active: isActive('/products') }" @click="go('/products')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z M3 7.5 12 12l9-4.5 M12 12v9"/></svg></span>产品中心
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="CRM" @keydown.enter="go('/crm')" :class="{ active: isActive('/crm') }" @click="go('/crm')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M16 20v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M9 10a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M22 20v-2a4 4 0 0 0-3-3.9 M16 2.1a4 4 0 0 1 0 7.8"/></svg></span>CRM
        </div>
      </div>

      <div class="nav-group">
        <div class="nav-title">业务主线</div>
        <div class="nav-item" role="link" tabindex="0" aria-label="询价导入" @keydown.enter="go('/quote-import')" :class="{ active: isActive('/quote-import') }" @click="go('/quote-import')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v12 M7 10l5 5 5-5 M4 20h16"/></svg></span>询价导入
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="报价编辑" @keydown.enter="go('/quotes')" :class="{ active: isActive('/quotes') }" @click="go('/quotes')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3h14v18l-3-2-2 2-2-2-2 2-2-2-3 2z M8 8h8 M8 12h8"/></svg></span>报价编辑
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="销售订单" @keydown.enter="go('/orders')" :class="{ active: isActive('/orders') }" @click="go('/orders')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z M9 4V2h6v2 M9 10h6 M9 14h6"/></svg></span>销售订单
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="采购" @keydown.enter="go('/purchase')" :class="{ active: isActive('/purchase') }" @click="go('/purchase')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 4h2l2.4 11.2a2 2 0 0 0 2 1.6h7.7a2 2 0 0 0 2-1.6L21 8H6 M9 21a1 1 0 1 0 0-2 1 1 0 0 0 0 2 M18 21a1 1 0 1 0 0-2 1 1 0 0 0 0 2"/></svg></span>采购
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="库存" @keydown.enter="go('/stock')" :class="{ active: isActive('/stock') }" @click="go('/stock')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9 4.5 4h15L21 9 M3 9v11h18V9 M8 20v-6h4v6 M14 20v-6h3v6"/></svg></span>库存
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="出运跟单" @keydown.enter="go('/shipping-board')" :class="{ active: isActive('/shipping-board') }" @click="go('/shipping-board')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 17l2-6h14l2 6 M5 11V7h14v4 M12 7V3 M2 21c2 0 2-2 4-2s2 2 4 2 2-2 4-2 2 2 4 2 2-2 4-2"/></svg></span>出运跟单
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="单证" @keydown.enter="go('/documents')" :class="{ active: isActive('/documents') }" @click="go('/documents')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3h8l4 4v14H6z M14 3v5h4 M9 12h6 M9 16h6"/></svg></span>单证
        </div>
      </div>

      <div class="nav-group">
        <div class="nav-title">财务与支撑</div>
        <div class="nav-item" role="link" tabindex="0" aria-label="财务" @keydown.enter="go('/finance')" :class="{ active: isActive('/finance') }" @click="go('/finance')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 7a2 2 0 0 1 2-2h13v14H5a2 2 0 0 1-2-2z M16 11h4v4h-4a2 2 0 0 1 0-4"/></svg></span>财务
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="报表" @keydown.enter="go('/reports')" :class="{ active: isActive('/reports') }" @click="go('/reports')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V10 M10 20V4 M16 20v-7 M22 20H2"/></svg></span>报表
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="系统管理" @keydown.enter="go('/system')" :class="{ active: isActive('/system') }" @click="go('/system')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7 M12 2v2 M12 20v2 M2 12h2 M20 12h2 M4.9 4.9l1.4 1.4 M17.7 17.7l1.4 1.4 M19.1 4.9l-1.4 1.4 M6.3 17.7l-1.4 1.4"/></svg></span>系统管理
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="素材管理" @keydown.enter="go('/material')" :class="{ active: isActive('/material') }" @click="go('/material')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h18v14H3z M3 16l5-5 4 4 3-3 6 6 M8.5 9a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3"/></svg></span>素材管理
        </div>
        <div class="nav-item" role="link" tabindex="0" aria-label="获客工具" @keydown.enter="go('/growth')" :class="{ active: isActive('/growth') }" @click="go('/growth')">
          <span class="ico"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 17a5 5 0 1 0 0-10 5 5 0 0 0 0 10 M12 13a1 1 0 1 0 0-2 1 1 0 0 0 0 2"/></svg></span>获客工具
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
          <div class="bell" style="cursor: pointer" title="帮助手册" aria-label="打开帮助手册" @click="helpVisible = true"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.8.4-1 1-1 1.7 M12 17h.01"/></svg></div>
        <div class="bell"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 8a6 6 0 1 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9 M10 21h4"/></svg><span class="dot"></span></div>
          <div class="avatar">{{ (user.name || '用')[0] }}</div>
          <div class="user-name" style="cursor: pointer" title="点击退出登录" aria-label="退出登录" @click="logout">
            {{ user.name || '用户' }} · {{ user.role || '业务' }}
          </div>
        </div>
      </header>

      <main class="content" id="main-content" role="main">
        <router-view />
      </main>
      <footer class="app-footer">汽配外贸 ERP · 汽车配件外贸管理系统</footer>
    </div>

    <!-- 命令面板（Ctrl+K） -->
    <div v-if="cmdVisible" class="modal-mask" style="align-items: flex-start; padding-top: 12vh" @click.self="cmdVisible = false">
      <div class="modal-box" style="width: 560px; padding: 0; overflow: hidden">
        <input
          ref="cmdInput"
          v-model="cmdQ"
          placeholder="搜索客户 / 订单号 / OE 号 / 产品 / 线索……（上下键选择，Enter 打开）"
          style="width: 100%; height: 48px; border: 0; border-bottom: 1px solid var(--line); padding: 0 16px; font-size: var(--fs-lg); outline: none"
          @input="cmdSearch"
          @keydown.down.prevent="cmdMove(1)"
          @keydown.up.prevent="cmdMove(-1)"
          @keydown.enter.prevent="cmdEnter"
        />
        <div style="max-height: 380px; overflow: auto">
          <template v-for="grp in cmdGroups" :key="grp.name">
            <div v-if="grp.items.length" style="padding: 8px 16px 2px; font-size: var(--fs-sm); color: var(--muted); letter-spacing: 1px">{{ grp.name }}</div>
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
                <div style="font-size: var(--fs-sm); font-weight: 600">{{ it.label }}</div>
                <div style="font-size: var(--fs-sm); color: var(--muted)">{{ it.sub }}</div>
              </div>
            </div>
          </template>
          <div v-if="!cmdGroups.some((g) => g.items.length)" class="hint" style="padding: 18px; text-align: center">输入关键词搜索，或试试 OE 号 / 订单号</div>
        </div>
        <div style="display: flex; gap: 14px; padding: 8px 16px; border-top: 1px solid var(--line); font-size: var(--fs-sm); color: var(--muted)">
          <span><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5 M6 11l6-6 6 6"/></svg><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14 M6 13l6 6 6-6"/></svg> 选择</span><span>Enter 打开</span><span>Esc 关闭</span><span style="margin-left: auto">Ctrl+K 随时唤起</span>
        </div>
      </div>
    </div>
    <!-- 帮助手册 -->
    <div v-if="helpVisible" class="modal-mask" @click.self="helpVisible = false">
      <div class="modal-box" style="width: 640px">
        <div style="display: flex; align-items: center; margin-bottom: 12px">
          <h3 style="margin: 0; font-size: var(--fs-lg)"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18 M12 8v5 M12 16h.01"/></svg> 操作手册（速查版）</h3>
          <button class="btn sm" style="margin-left: auto" @click="helpVisible = false"><svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M18 6 6 18 M6 6l12 12"/></svg> 关闭</button>
        </div>
        <div style="max-height: 60vh; overflow: auto; font-size: var(--fs-sm); line-height: 1.9">
          <b>业务员一天</b>：快速查价（输入型号秒查）<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 新建报价（选客户/加产品/存草稿）<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 生成 PDF 发客户 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 客户确认后「转为订单」<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 登记定金（状态自动变备货中）<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 让跟单建批次出运。<br />
          <b>报价技巧</b>：列表行「复制」= 砍价改价不重录；折扣超阈值自动进审批（批准后才能发送）；Ctrl+K 随时全局搜索。<br />
          <b>财务</b>：付款单超额度自动待审批；利润表看「净利」（已扣运费）；提成按业务员汇总、发放一键标记。<br />
          <b>跟单</b>：订单详情建批次（可填分箱明细）<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 装箱单/唛头/PI 在线预览 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 批次「推进」流转状态 <svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14 M13 6l6 6-6 6"/></svg> 国内箱单导入覆盖。<br />
          <b>获客</b>：FB 评论区/群消息整段粘贴自动拆解建档；Chrome 剪藏扩展一键存客户；Maps 一键批量采集。<br />
          <b>客户</b>：CRM 客户详情有 360 时间线；「<svg class="ui-ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 7a4 4 0 1 1-3.5 6L3 21v-3l2-2v-2l2-2h2l1.5-1.5A4 4 0 0 1 15 7"/></svg> 门户账号」给客户开自助查单。<br />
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
