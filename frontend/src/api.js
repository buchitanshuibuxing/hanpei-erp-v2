import axios from 'axios'

const api = axios.create({ baseURL: '/', timeout: 30000 })

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token')
  if (token && !config.headers.Authorization) config.headers.Authorization = `Bearer ${token}`
  return config
})

api.interceptors.response.use(
  (res) => res.data,
  async (err) => {
    let detail = err?.response?.data?.detail
    // blob 响应的错误体需要异步解析，否则只能拿到 axios 默认文案
    if (!detail && err?.response?.data instanceof Blob && err.response.data.type.includes('json')) {
      try {
        const parsed = JSON.parse(await err.response.data.text())
        detail = parsed.detail
      } catch {
        /* 保底 */
      }
    }
    let msg = '请求失败'
    if (typeof detail === 'string') msg = detail
    else if (detail) {
      try {
        msg = Array.isArray(detail)
          ? detail.map((d) => `${(d.loc || []).join('.')} ${d.msg || ''}`.trim()).join('；')
          : JSON.stringify(detail)
      } catch {
        /* 保底 */
      }
    } else if (err?.message) {
      msg = err.message
    }
    if (err?.response?.status === 401) {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
      if (location.pathname !== '/login') location.href = '/login'
    }
    return Promise.reject(new Error(msg))
  }
)

export default {
  // 认证
  login: (username, password) => api.post('/api/auth/login', { username, password }),
  me: () => api.get('/api/auth/me'),
  // 产品
  listProducts: (params) => api.get('/api/products', { params }),  getProduct: (id) => api.get(`/api/products/${id}`),
  createProduct: (data) => api.post('/api/products', data),
  updateProduct: (id, data) => api.put(`/api/products/${id}`, data),
  deleteProduct: (id) => api.delete(`/api/products/${id}`),
  importProducts: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/products/import', form, { timeout: 120000 })
  },
  // 分类
  listCategories: () => api.get('/api/categories'),
  // 客户 / 收款账户
  listCustomers: (keyword = '') => api.get('/api/customers', { params: { keyword } }),
  createCustomer: (data) => api.post('/api/customers', data),
  importCustomers: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/customers/import', form, { timeout: 120000 })
  },
  importOpeningOrders: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/orders/import-opening', form, { timeout: 120000 })
  },
  exportXlsx: (kind) => api.get(`/api/export/${kind}`, { responseType: 'blob' }),
  listBanks: () => api.get('/api/bank-accounts'),
  // 询价匹配
  matchLines: (lines) => api.post('/api/quotations/match', { lines }),
  matchFile: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/quotations/match-file', form, { timeout: 120000 })
  },
  // 报价单
  listQuotes: (params) => api.get('/api/quotations', { params }),
  getQuote: (id) => api.get(`/api/quotations/${id}`),
  createQuote: (data) => api.post('/api/quotations', data),
  updateQuote: (id, data) => api.put(`/api/quotations/${id}`, data),
  sendQuote: (id, channel) => api.post(`/api/quotations/${id}/send?channel=${channel}`),
  quoteDuplicate: (id) => api.post(`/api/quotations/${id}/duplicate`),
  quoteSubmitApproval: (id) => api.post(`/api/quotations/${id}/submit-approval`),
  quoteApprove: (id, data) => api.post(`/api/quotations/${id}/approve`, data),
  quotePdf: (id, lang) => api.get(`/api/quotations/${id}/pdf${lang ? `?lang=${lang}` : ''}`, { responseType: 'blob' }),
  // 订单
  listOrders: (params) => api.get('/api/orders', { params }),
  getOrder: (id) => api.get(`/api/orders/${id}`),
  orderFromQuote: (quoteId) => api.post(`/api/orders/from-quote/${quoteId}`),
  advanceOrder: (id) => api.post(`/api/orders/${id}/advance`),
  orderCancel: (id, data) => api.post(`/api/orders/${id}/cancel`, data || {}),
  orderUpdate: (id, data) => api.put(`/api/orders/${id}`, data),
  orderApproveCredit: (id) => api.post(`/api/orders/${id}/approve-credit`),
  registerPayment: (id, data) => api.post(`/api/orders/${id}/payments`, data),
  createBatch: (id, data) => api.post(`/api/orders/${id}/shipments`, data),
  updateBatch: (id, data) => api.put(`/api/shipments/${id}`, data),
  loadingCalc: (data) => api.post('/api/shipments/loading-calc', data),
  shippingMark: (id, data) => api.post(`/api/shipments/${id}/mark`, data || {}),
  orderPi: (id) => api.get(`/api/orders/${id}/pi`, { responseType: 'blob' }),
  plPdf: (sid, data) => api.post(`/api/shipments/${sid}/pl-pdf`, data || {}, { responseType: 'blob' }),
  plPreview: (sid) => api.get(`/api/shipments/${sid}/pl-pdf`, { responseType: 'blob' }),
  plParse: (sid, file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post(`/api/shipments/${sid}/pl-parse`, form, { timeout: 120000 })
  },
  plImport: (sid, file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post(`/api/shipments/${sid}/pl-import`, form, { responseType: 'blob', timeout: 120000 })
  },
  // 采购 / 库存
  listSuppliers: () => api.get('/api/suppliers'),
  createSupplier: (data) => api.post('/api/suppliers', data),
  listPurchaseOrders: (params) => api.get('/api/purchase-orders', { params }),
  // 盘点与采购退货
  listStocktakes: () => api.get('/api/stocktakes'),
  createStocktake: (body) => api.post('/api/stocktakes', body),
  getStocktake: (id) => api.get(`/api/stocktakes/${id}`),
  saveStocktakeCounts: (id, body) => api.put(`/api/stocktakes/${id}/count`, body),
  confirmStocktake: (id) => api.post(`/api/stocktakes/${id}/confirm`),
  exportStocktake: (id) => api.get(`/api/stocktakes/${id}/export`, { responseType: 'blob' }),
  listPurchaseReturns: () => api.get('/api/purchase-returns'),
  createPurchaseReturn: (body) => api.post('/api/purchase-returns', body),
  getPurchaseReturn: (id) => api.get(`/api/purchase-returns/${id}`),
  confirmPurchaseReturn: (id) => api.post(`/api/purchase-returns/${id}/confirm`),
  quotePriceMemory: (params) => api.get('/api/quotations/price-memory', { params }),
  quotePriceMemoryBatch: (body) => api.post('/api/quotations/price-memory/batch', body),
  reportAging: () => api.get('/api/reports/aging'),
  customerUpdate: (id, body) => api.put(`/api/customers/${id}`, body),
  createPurchaseOrder: (data) => api.post('/api/purchase-orders', data),
  receivePurchaseOrder: (id, data) => api.post(`/api/purchase-orders/${id}/receive`, data),
  stockBalances: (warehouseId, keyword) =>
    api.get('/api/stock/balances', {
      params: { ...(warehouseId ? { warehouse_id: warehouseId } : {}), ...(keyword ? { keyword } : {}) }
    }),
  stockMoves: () => api.get('/api/stock/moves'),
  stockMove: (data) => api.post('/api/stock/moves', data),
  listWarehouses: () => api.get('/api/warehouses'),
  createWarehouse: (data) => api.post('/api/warehouses', data),
  updateWarehouse: (id, data) => api.put(`/api/warehouses/${id}`, data),
  deleteWarehouse: (id) => api.delete(`/api/warehouses/${id}`),
  transferWarehouse: (id, data) => api.post(`/api/warehouses/${id}/transfer`, data),
  importOpening: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/stock/import-opening', form, { timeout: 120000 })
  },
  // 财务
  listBills: () => api.get('/api/finance/bills'),
  createBill: (data) => api.post('/api/finance/bills', data),
  approveBill: (id, data) => api.post(`/api/finance/bills/${id}/approve`, data),
  payBill: (id) => api.post(`/api/finance/bills/${id}/pay`),
  financeReconcile: (type) => api.get('/api/finance/reconcile', { params: { type } }),
  financeProfits: () => api.get('/api/finance/profits'),
  financeCommissions: () => api.get('/api/finance/commissions'),
  rebates: () => api.get('/api/finance/rebates'),
  createRebate: (data) => api.post('/api/finance/rebates', data),
  rebateStatus: (id, data) => api.post(`/api/finance/rebates/${id}/status`, data),
  claims: () => api.get('/api/finance/claims'),
  createClaim: (data) => api.post('/api/finance/claims', data),
  claimStatus: (id, data) => api.post(`/api/finance/claims/${id}/status`, data),
  commissionsMarkPaid: (data) => api.post('/api/finance/commissions/mark-paid', data),
  portalConfirm: (id) => api.post(`/api/portal/orders/${id}/confirm`, {}, { headers: portalAuth() }),
  importTemplate: (kind) => api.get(`/api/system/import-template/${kind}`, { responseType: 'blob' }),
  // 系统管理
  sysUsers: () => api.get('/api/system/users'),
  sysCreateUser: (data) => api.post('/api/system/users', data),
  sysResetPassword: (id, data) => api.post(`/api/system/users/${id}/reset-password`, data),
  sysToggleUser: (id) => api.post(`/api/system/users/${id}/toggle`),
  sysSettings: () => api.get('/api/system/settings'),
  sysSaveSettings: (data) => api.post('/api/system/settings', data),
  listPriceRules: () => api.get('/api/price-rules', { params: { size: 100 } }),
  createPriceRule: (data) => api.post('/api/price-rules', data),
  updatePriceRule: (id, data) => api.put(`/api/price-rules/${id}`, data),
  togglePriceRule: (id) => api.post(`/api/price-rules/${id}/toggle`),
  deletePriceRule: (id) => api.delete(`/api/price-rules/${id}`),
  sysAudit: () => api.get('/api/system/audit'),
  sysNotifications: () => api.get('/api/system/notifications'),
  sysTestNotify: () => api.post('/api/system/test-notify'),
  sysRunReminders: () => api.post('/api/system/run-reminders'),
  sealFile: () => api.get('/api/system/seal-file', { responseType: 'blob' }),
  sealUpload: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/system/seal', form)
  },
  // 单证
  listDocuments: () => api.get('/api/documents'),
  docDownload: (d) => api.get(d.download, { responseType: 'blob' }),
  // CRM
  crmOverview: () => api.get('/api/crm/overview'),
  crmCustomers: (keyword) => api.get('/api/crm/customers', { params: keyword ? { keyword } : {} }),
  crmCustomerDetail: (id) => api.get(`/api/crm/customers/${id}`),
  crmAddContact: (id, data) => api.post(`/api/crm/customers/${id}/contacts`, data),
  crmDeleteContact: (id) => api.delete(`/api/crm/contacts/${id}`),
  crmAddFollowup: (id, data) => api.post(`/api/crm/customers/${id}/followups`, data),
  crmTransfer: (id, data) => api.post(`/api/crm/customers/${id}/transfer`, data),
  crmLeads: (status) => api.get('/api/crm/leads', { params: status ? { status } : {} }),
  crmCreateLead: (data) => api.post('/api/crm/leads', data),
  crmCreateLeadsBatch: (data) => api.post('/api/crm/leads/batch', data),
  crmUpdateLead: (id, data) => api.put(`/api/crm/leads/${id}`, data),
  crmLeadStatus: (id, data) => api.post(`/api/crm/leads/${id}/status`, data),
  crmConvertLead: (id) => api.post(`/api/crm/leads/${id}/convert`),
  // 报表
  reportSales: () => api.get('/api/reports/sales'),
  reportProducts: () => api.get('/api/reports/products'),
  reportChannels: () => api.get('/api/reports/channels'),
  reportProfits: () => api.get('/api/reports/profits'),
  // 素材本地功能
  assetTemplates: () => api.get('/api/assets/watermark-templates'),
  assetCreateTemplate: (data) => api.post('/api/assets/watermark-templates', data),
  assetUpdateTemplate: (id, data) => api.put(`/api/assets/watermark-templates/${id}`, data),
  assetDeleteTemplate: (id) => api.delete(`/api/assets/watermark-templates/${id}`),
  assetPosts: () => api.get('/api/assets/posts'),
  assetCreatePost: (data) => api.post('/api/assets/posts', data),
  assetUploadImages: (files) => {
    const form = new FormData()
    for (const f of files) form.append('files', f)
    return api.post('/api/assets/images/upload', form, { timeout: 120000 })
  },
  // 获客工具
  growthCustoms: (keyword = '') => api.get('/api/growth/customs', { params: { keyword } }),
  growthImportCustoms: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/growth/customs/import', form, { timeout: 120000 })
  },
  growthCustomsToLead: (id) => api.post(`/api/growth/customs/${id}/to-lead`),
  growthMapToLead: (data) => api.post('/api/growth/map-to-lead', data),
  growthSummary: () => api.get('/api/growth/summary'),
  growthAliImport: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/growth/ali-import', form, { timeout: 120000 })
  },
  growthSmartParse: (data) => api.post('/api/growth/smart-parse', data),
  growthCapture: (data) => api.post('/api/growth/capture', data),
  growthCollectConfig: () => api.get('/api/growth/collect-config'),
  growthSaveCollectConfig: (data) => api.post('/api/growth/collect-config', data),
  growthMapsSearch: (data) => api.post('/api/growth/maps-search', data, { timeout: 60000 }),
  growthFbSync: () => api.post('/api/growth/fb-sync', {}, { timeout: 60000 }),
  growthWhatsappImport: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/growth/whatsapp-import', form, { timeout: 120000 })
  },
  growthMapsImport: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/growth/maps-import', form, { timeout: 120000 })
  },
  growthMapsCollect: (data) => api.post('/api/growth/maps-collect', data),
  growthMapsCollectStatus: (id) => api.get(`/api/growth/maps-collect/${id}`),
  growthSignalsScan: (data) => api.post('/api/growth/signals/scan', data, { timeout: 120000 }),
  growthEnrich: (data) => api.post('/api/growth/enrich', data, { timeout: 120000 }),
  growthAgentRun: (data) => api.post('/api/growth/agent-run', data, { timeout: 60000 }),
  growthAgentJob: (id) => api.get(`/api/growth/agent-jobs/${id}`),
  inquiryRecognize: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/api/inquiry/recognize', form, { timeout: 120000 })
  },
  // 邮件
  mailConfig: () => api.get('/api/mail/config'),
  mailSaveConfig: (data) => api.post('/api/mail/config', data),
  mailTest: () => api.post('/api/mail/test'),
  mailSend: (data) => api.post('/api/mail/send', data),
  mailSync: () => api.post('/api/mail/sync'),
  mailMessages: (params) => api.get('/api/mail/messages', { params }),
  // 客户门户（独立令牌）
  portalLogin: (data) => api.post('/api/portal/login', data),
  portalMe: () => api.get('/api/portal/me', { headers: portalAuth() }),
  portalOrders: () => api.get('/api/portal/orders', { headers: portalAuth() }),
  portalStatements: () => api.get('/api/portal/statements', { headers: portalAuth() }),
  portalPi: (id) => api.get(`/api/portal/orders/${id}/pi`, { responseType: 'blob', headers: portalAuth() }),
  portalPl: (sid) => api.get(`/api/portal/shipments/${sid}/pl`, { responseType: 'blob', headers: portalAuth() }),
  portalCreate: (customerId, data) => api.post(`/api/customers/${customerId}/portal`, data),
  // 全局搜索 / 时间线 / 备份
  globalSearch: (q) => api.get('/api/search/global', { params: { q } }),
  crmTimeline: (id) => api.get(`/api/crm/customers/${id}/timeline`),
  sysBackup: () => api.post('/api/system/backup'),
  sysBrand: () => api.get('/api/system/brand'),
  sysBrandLogo: () => api.get('/api/system/brand-logo', { responseType: 'blob' }),
  sysSetBrand: (form) => api.post('/api/system/brand', form),
  reportHealth: () => api.get('/api/reports/health'),
  sysBackups: () => api.get('/api/system/backups'),
  sysBackupDownload: (name) => api.get(`/api/system/backups/${name}/download`, { responseType: 'blob' })
}
function portalAuth() {
  return { Authorization: `Bearer ${localStorage.getItem('portal_token') || ''}` }
}
