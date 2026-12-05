import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  { path: '/login', component: () => import('./views/Login.vue'), meta: { title: '登录' } },
  { path: '/portal', component: () => import('./views/Portal.vue'), meta: { title: '客户门户' } },
  {
    path: '/',
    component: () => import('./views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', component: () => import('./views/Dashboard.vue'), meta: { title: '工作台' } },
      { path: 'quick-price', component: () => import('./views/QuickPrice.vue'), meta: { title: '快速查价' } },
      { path: 'products', component: () => import('./views/Products.vue'), meta: { title: '产品中心' } },
      { path: 'crm', component: () => import('./views/CRM.vue'), meta: { title: 'CRM' } },
      { path: 'quote-import', component: () => import('./views/QuoteImport.vue'), meta: { title: '询价导入' } },
      { path: 'quotes', component: () => import('./views/Quotes.vue'), meta: { title: '报价编辑' } },
      { path: 'quotes/:id', component: () => import('./views/QuoteEdit.vue'), meta: { title: '报价编辑' } },
      { path: 'orders', component: () => import('./views/Orders.vue'), meta: { title: '销售订单' } },
      { path: 'orders/:id', component: () => import('./views/OrderDetail.vue'), meta: { title: '订单详情' } },
      { path: 'shipping-board', component: () => import('./views/ShippingBoard.vue'), meta: { title: '出运跟单' } },
      { path: 'purchase', component: () => import('./views/Purchase.vue'), meta: { title: '采购管理' } },
      { path: 'stock', component: () => import('./views/Stock.vue'), meta: { title: '库存管理' } },
      { path: 'finance', component: () => import('./views/Finance.vue'), meta: { title: '财务管理' } },
      { path: 'reports', component: () => import('./views/Reports.vue'), meta: { title: '报表看板' } },
      { path: 'system', component: () => import('./views/System.vue'), meta: { title: '系统管理' } },
      { path: 'documents', component: () => import('./views/Documents.vue'), meta: { title: '单证管理' } },
      { path: 'material', component: () => import('./views/Material.vue'), meta: { title: '素材管理' } },
      { path: 'growth', component: () => import('./views/Growth.vue'), meta: { title: '获客工具' } },
      { path: 'stub/:key', component: () => import('./views/Stub.vue'), meta: { title: '模块规划中' } }
    ]
  },
  { path: '/:pathMatch(.*)*', redirect: '/dashboard' }
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach((to) => {
  const token = localStorage.getItem('token')
  // /portal 是客户门户独立入口（自带 portal_token 鉴权），不走内部登录守卫
  if (!['/login', '/portal'].includes(to.path) && !token) return '/login'
  if (to.path === '/login' && token) return '/dashboard'
})

export default router
