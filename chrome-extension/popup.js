/* Hanpei ERP 剪藏获客 */
const $ = (id) => document.getElementById(id)

async function loadCfg() {
  return new Promise((r) => chrome.storage.local.get(['erpUrl', 'token'], r))
}

async function api(path, options = {}) {
  const { erpUrl, token } = await loadCfg()
  const res = await fetch(erpUrl.replace(/\/+$/, '') + path, {
    ...options,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(options.headers || {}) }
  })
  if (!res.ok) {
    let msg = '请求失败 ' + res.status
    try {
      const j = await res.json()
      if (j.detail) msg = typeof j.detail === 'string' ? j.detail : JSON.stringify(j.detail)
    } catch { /* keep */ }
    throw new Error(msg)
  }
  return res.json()
}

function show(el) {
  $('cfg').style.display = el === 'cfg' ? 'block' : 'none'
  $('cap').style.display = el === 'cap' ? 'block' : 'none'
}

async function init() {
  const { erpUrl, token } = await loadCfg()
  if (!erpUrl || !token) {
    $('erpUrl').value = erpUrl || 'http://127.0.0.1:8008'
    show('cfg')
    return
  }
  show('cap')
  await parsePage()
}

$('login').onclick = async () => {
  try {
    const url = $('erpUrl').value.trim().replace(/\/+$/, '')
    const res = await fetch(url + '/api/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username: $('user').value, password: $('pass').value })
    })
    if (!res.ok) throw new Error('登录失败，请检查地址/账号')
    const j = await res.json()
    await chrome.storage.local.set({ erpUrl: url, token: j.access_token })
    $('cfgSt').textContent = '✓ 登录成功'
    $('cfgSt').className = 'st ok'
    setTimeout(() => { show('cap'); parsePage() }, 400)
  } catch (e) {
    $('cfgSt').textContent = '✗ ' + e.message
    $('cfgSt').className = 'st err'
  }
}

async function getPageText() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true })
  let title = tab.title || ''
  let url = tab.url || ''
  let text = ''
  try {
    const [{ result }] = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: () => document.body ? document.body.innerText.slice(0, 5000) : ''
    })
    text = result || ''
  } catch { /* 无权限页面 */ }
  const saved = await new Promise((r) => chrome.storage.session.get(['clipText'], r))
  if (saved.clipText) {
    text = saved.clipText + '\n' + text
    chrome.storage.session.remove('clipText')
  }
  return { title, url, text: `${title}\n${url}\n${text}` }
}

async function parsePage() {
  $('capSt').textContent = '正在智能解析页面…'
  $('capSt').className = 'st'
  try {
    const { title, url, text } = await getPageText()
    const r = await api('/api/growth/smart-parse', { method: 'POST', body: JSON.stringify({ text }) })
    const row = (r.rows || [])[0] || {}
    $('contact_name').value = row.contact_name || title.slice(0, 30)
    $('company').value = row.company || ''
    $('whatsapp').value = row.whatsapp || ''
    $('facebook').value = row.facebook || ''
    $('customer_type').value = row.customer_type || 'UNKNOWN'
    $('country').value = row.country || ''
    $('interest_products').value = row.interest_products || ''
    $('note').value = `${title} | ${url}`
    $('capSt').textContent = r.rows && r.rows.length ? `✓ 已解析（${r.engine === 'llm' ? 'AI 语义' : '规则'}引擎），核对后保存` : '未解析到联系方式，可手动填写'
    $('capSt').className = 'st ok'
  } catch (e) {
    $('capSt').textContent = '✗ ' + e.message
    $('capSt').className = 'st err'
  }
}

$('reparse').onclick = parsePage

$('save').onclick = async () => {
  try {
    const row = {
      contact_name: $('contact_name').value,
      company: $('company').value,
      whatsapp: $('whatsapp').value,
      facebook: $('facebook').value,
      customer_type: $('customer_type').value,
      country: $('country').value,
      interest_products: $('interest_products').value,
      note: $('note').value,
      channel: 'MANUAL'
    }
    if (!row.contact_name && !row.whatsapp && !row.facebook) throw new Error('姓名/WhatsApp/Facebook 至少填一项')
    const r = await api('/api/growth/capture', { method: 'POST', body: JSON.stringify({ rows: [row] }) })
    $('capSt').textContent = `✓ 已存入客户名录（${r.created} 条）`
    $('capSt').className = 'st ok'
  } catch (e) {
    $('capSt').textContent = '✗ ' + e.message
    $('capSt').className = 'st err'
  }
}

init()
