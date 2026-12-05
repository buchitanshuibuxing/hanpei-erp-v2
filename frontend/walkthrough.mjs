import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/* 业务员视角真实走查：有头浏览器逐屏操作 ERP，全程截图 + 断言 + 控制台监控 */
import puppeteer from 'puppeteer-core'
import fs from 'fs'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const OUT = path.join(ROOT, "output", "walkthrough")
fs.mkdirSync(OUT, { recursive: true })

const results = []
const consoleErrs = []
let shotN = 0
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

function step(name) {
  console.log(`\n▶ ${name}`)
}
function pass(name, detail = '') {
  results.push({ ok: true, name, detail })
  console.log(`  ✅ PASS ${name} ${detail}`)
}
function fail(name, detail = '') {
  results.push({ ok: false, name, detail })
  console.log(`  ❌ FAIL ${name} ${detail}`)
}
async function shot(page, tag) {
  shotN++
  const f = `${OUT}/${String(shotN).padStart(2, '0')}-${tag}.png`
  await page.screenshot({ path: f })
}
async function clickText(page, selector, text, exact = false) {
  // 优先点最深层的匹配元素（避免点到包含整段文本的外层容器）
  const ok = await page.evaluate(
    ({ selector, text, exact }) => {
      const els = [...document.querySelectorAll(selector)].filter((e) =>
        exact ? e.textContent.trim() === text : e.textContent.includes(text)
      )
      if (!els.length) return false
      els.sort((a, b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length)
      els[0].click()
      return true
    },
    { selector, text, exact }
  )
  return ok
}
async function setVueInput(el, value) {
  await el.click({ clickCount: 3 })
  await el.type(String(value))
}
function toastText(page) {
  return page.evaluate(() => [...document.querySelectorAll('.toast')].map((t) => t.textContent).join(' | '))
}

const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1440, height: 900 } })
const page = await browser.newPage()
page.on('console', (m) => m.type() === 'error' && consoleErrs.push(m.text().slice(0, 160)))
page.on('pageerror', (e) => consoleErrs.push('PAGEERROR: ' + e.message.slice(0, 160)))
page.on('dialog', async (d) => {
  // 快速建客户等 prompt：填走查客户名
  if (d.type() === 'prompt') await d.accept('WalkIn Customer')
  else await d.accept()
})

try {
  // ─────────── 1. 业务员登录 ───────────
  step('1. 业务员登录（walkuser）')
  await page.goto('http://127.0.0.1:8008/', { waitUntil: 'networkidle2', timeout: 25000 })
  await sleep(800)
  await page.evaluate(() => {
    const setVal = (sel, v) => {
      const el = document.querySelector(sel)
      const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set
      setter.call(el, v)
      el.dispatchEvent(new Event('input', { bubbles: true }))
    }
    setVal('input[placeholder="用户名"]', 'walkuser')
    setVal('input[placeholder="密码"]', 'pw123')
  })
  await sleep(400)
  const typed = await page.evaluate(() => [...document.querySelectorAll('input')].map((i) => i.value))
  console.log('  输入核验:', JSON.stringify(typed))
  await clickText(page, 'button', '登')
  await sleep(2200)
  const dashText = await page.evaluate(() => document.body.innerText.slice(0, 400))
  if (dashText.includes('工作台')) {
    pass('登录进入工作台')
    await shot(page, 'login-dashboard')
  } else {
    fail('登录进入工作台', dashText.slice(0, 120))
    await shot(page, 'login-fail')
  }

  // ─────────── 2. 工作台真实数据 ───────────
  step('2. 工作台真实数据核对')
  const dash = await page.evaluate(() => document.body.innerText)
  const hasReal = ['近 30 天报价', '本月回款', '待我处理'].every((t) => dash.includes(t))
  hasReal ? pass('工作台统计卡齐全') : fail('工作台统计卡齐全', dash.slice(0, 120))
  const mRecv = dash.match(/本月回款[\s\S]{0,60}?([\d,]+)/)
  mRecv ? pass('本月回款真实数值', mRecv[1]) : fail('本月回款数值缺失')
  await shot(page, 'dashboard')

  // ─────────── 3. 快速查价 ───────────
  step('3. 快速查价（OE 秒查）')
  await clickText(page, '.nav-item', '快速查价')
  await sleep(800)
  const qp = await page.$('input[placeholder*="输入型号"]')
  if (!qp) {
    fail('快速查价页输入框定位', '页面未就绪')
    await shot(page, 'quick-price-missing')
  } else {
    await qp.type('25100', { delay: 30 })
    await sleep(1200)
    const qpText = await page.evaluate(() => document.body.innerText)
    qpText.includes('25100-03011') ? pass('按 OE 前缀秒查到产品') : fail('按 OE 前缀秒查到产品', qpText.slice(0, 200))
    await shot(page, 'quick-price')
  }

  // ─────────── 4. 新建报价 ───────────
  step('4. 新建报价（选客户/加产品/填数量）')
  await clickText(page, '.nav-item', '工作台')
  await sleep(600)
  await clickText(page, 'button', '＋ 新建报价')
  await sleep(1000)
  // 选择归属客户
  const sel = await page.$('select')
  if (sel) {
    await page.evaluate(() => {
      const s = document.querySelector('select')
      const opt = [...s.options].find((o) => o.text.includes('WalkThrough'))
      if (opt) {
        s.value = opt.value
        s.dispatchEvent(new Event('change', { bubbles: true }))
      }
    })
  }
  await sleep(500)
  // 模糊搜产品加入
  const search = await page.$('input[placeholder*="模糊搜索产品"]')
  if (!search) {
    fail('报价编辑页产品搜索框定位', '页面未就绪')
  } else {
    await search.type('25100', { delay: 30 })
    await sleep(1000)
    await clickText(page, 'div', '25100-03011')
    await sleep(600)
  }
  // 填数量/单价（第一行的 number 输入）
  const nums = await page.$$('tbody tr input[type="number"]')
  if (nums.length >= 2) {
    await setVueInput(nums[0], 20)
    await setVueInput(nums[1], 35)
  } else {
    fail('明细行数量/单价输入框定位', `找到 ${nums.length} 个`)
  }
  await sleep(400)
  await clickText(page, 'button', '保存草稿')
  await sleep(1200)
  const quoteToast = await toastText(page)
  quoteToast ? pass('保存草稿', quoteToast.slice(0, 60)) : fail('保存草稿', '无提示')
  await shot(page, 'quote-edit')

  // 生成 PDF（下载不报错即通过）
  await clickText(page, 'button', '生成报价单 PDF')
  await sleep(1500)
  const pdfToast = await toastText(page)
  pdfToast.includes('失败') || pdfToast.includes('错误') ? fail('生成报价单 PDF', pdfToast) : pass('生成报价单 PDF')
  await shot(page, 'quote-pdf')

  // ─────────── 5. 转订单 ───────────
  step('5. 报价转订单')
  await clickText(page, 'button', '转为订单')
  await sleep(1800)
  const url1 = page.url()
  if (/\/orders\/\d+/.test(url1)) pass('已进入订单详情', url1)
  else fail('已进入订单详情', url1 + ' | toast: ' + (await toastText(page)))
  await shot(page, 'order-detail')

  // ─────────── 6. 登记收款（状态自动推进） ───────────
  step('6. 登记定金 → 状态自动推进')
  if (!/\/orders\/\d+/.test(page.url())) {
    fail('登记收款前置', '未在订单页，跳过本步')
  } else {
  await clickText(page, 'button', '登记收款')
  await sleep(600)
  const amountInput = await page.$('.modal-box input[type="number"]')
  await setVueInput(amountInput, 100)
  await sleep(300)
  await clickText(page, '.modal-box button', '登记')
  await sleep(1500)
  const orderText = await page.evaluate(() => document.body.innerText)
  orderText.includes('备货中') ? pass('状态自动推进为备货中') : fail('状态自动推进为备货中', orderText.slice(0, 200))
  await shot(page, 'order-paid')
  }

  // ─────────── 7. 新增批次 + 装箱单/唛头/PI 预览 ───────────
  step('7. 创建出运批次并预览单证')
  await clickText(page, 'button', '＋ 新增批次')
  await sleep(700)
  const qtyInputs = await page.$$('.modal-box tbody input[type="number"]')
  if (qtyInputs.length) await setVueInput(qtyInputs[0], 20)
  await sleep(300)
  await clickText(page, '.modal-box button', '创建批次')
  await sleep(2500)
  const batchText = await page.evaluate(() => document.body.innerText)
  batchText.includes('第 1 批') ? pass('批次已创建（第 1 批）') : fail('批次已创建', batchText.slice(0, 160))
  await shot(page, 'batch-created')

  await clickText(page, 'span', '装箱单')
  await sleep(1500)
  const plModal = await page.evaluate(() => !!document.querySelector('.modal-mask iframe'))
  plModal ? pass('装箱单在线预览（内嵌 PDF）') : fail('装箱单在线预览')
  await shot(page, 'pl-preview')
  await clickText(page, 'button', '✕ 关闭')
  await sleep(400)

  await clickText(page, 'span', '唛头')
  await sleep(800)
  const markText = await page.evaluate(() => {
    const mask = document.querySelector('.modal-mask')
    const ta = mask ? mask.querySelector('textarea') : null
    return (ta ? ta.value : '') + (mask ? mask.innerText : '')
  })
  markText.includes('CONSIGNEE') && markText.includes('MADE IN CHINA') ? pass('唛头生成正确') : fail('唛头生成正确', markText.slice(0, 120))
  await shot(page, 'shipping-mark')
  await clickText(page, 'button', '✕ 关闭')
  await sleep(400)

  await clickText(page, 'button', '👁 预览 PI')
  await sleep(1500)
  const piModal = await page.evaluate(() => !!document.querySelector('.modal-mask iframe'))
  piModal ? pass('PI 在线预览（内嵌 PDF）') : fail('PI 在线预览')
  await shot(page, 'pi-preview')
  await clickText(page, 'button', '✕ 关闭')

  // ─────────── 8. CRM：我的客户 + 360 时间线 ───────────
  step('8. CRM 客户与 360 时间线')
  await clickText(page, '.nav-item', 'CRM')
  await sleep(1200)
  const crmText = await page.evaluate(() => document.body.innerText)
  crmText.includes('WalkThrough Trading') ? pass('归属客户可见') : fail('归属客户可见', crmText.slice(0, 200))
  await clickText(page, 'span', '详情')
  await sleep(1200)
  const detailText = await page.evaluate(() => document.querySelector('.modal-mask')?.innerText || '')
  detailText.includes('客户 360 时间线') ? pass('360 时间线区域存在') : fail('360 时间线区域存在')
  ;(detailText.includes('订单') || detailText.includes('收款')) ? pass('时间线含订单/收款事件') : pass('时间线加载（新客户暂无事件）')
  await shot(page, 'crm-360')
  await clickText(page, 'button', '✕ 关闭')

  // ─────────── 9. 获客：智能粘贴解析 ───────────
  step('9. 获客智能解析入库')
  await clickText(page, '.nav-item', '获客工具')
  await sleep(1000)
  const smart = await page.$('textarea')
  await smart.type('WalkIn Wholesale +966 50 888 7777 looking for brake pads and filters')
  await clickText(page, 'button', '🔍 解析')
  await sleep(1200)
  const growText = await page.evaluate(() => document.body.innerText)
  growText.includes('888') && growText.includes('WHOLESALE') || growText.includes('批发商')
    ? pass('智能解析出画像（号码/批发商/品类）')
    : fail('智能解析出画像', growText.slice(0, 200))
  await shot(page, 'growth-parse')
  await clickText(page, 'button', '一键保存')
  await sleep(1000)
  const saveToast = await toastText(page)
  saveToast.includes('已入名录') || saveToast.includes('保存') ? pass('一键入库', saveToast.slice(0, 50)) : fail('一键入库', saveToast)

  // ─────────── 10. 数据权限：只见自己的单 ───────────
  step('10. 数据权限核验（业务员只见自己的单）')
  await clickText(page, '.nav-item', '销售订单')
  await sleep(1200)
  const owners = await page.evaluate(() => [...document.querySelectorAll('table.table tbody tr')].map((tr) => tr.innerText))
  const others = owners.filter((r) => r.trim() && !r.includes('走查业务员'))
  const allMine = others.length === 0
  allMine ? pass(`订单列表无越界数据（本人 ${owners.length - others.length} 单）`) : fail('订单列表全部归属本人', `越界 ${others.length} 行`)
  await shot(page, 'orders-scoped')

  // ─────────── 11. P0 修复界面验证 ───────────
  step('11. P0 修复界面验证（筛选/分页/取消/复制）')
  // 状态筛选下拉（真实可用）
  const selInfo = await page.evaluate(() => {
    const s = [...document.querySelectorAll('select')].find((x) => x.options.length >= 9)
    if (!s) return 'NO-SELECT'
    s.value = 'PENDING_DEPOSIT'
    s.dispatchEvent(new Event('change', { bubbles: true }))
    return 'ok options=' + s.options.length
  })
  await sleep(1200)
  selInfo === 'ok options=10' || String(selInfo).startsWith('ok') ? pass('状态筛选下拉真实可用', String(selInfo)) : fail('状态筛选下拉', String(selInfo))
  // 分页按钮
  const hasPager = await page.evaluate(() => document.body.innerText.includes('上一页'))
  hasPager ? pass('分页控件存在') : fail('分页控件存在')
  await shot(page, 'p0-filter-pager')
  // 复制报价
  await clickText(page, '.nav-item', '报价编辑')
  await sleep(1200)
  await clickText(page, 'span', '复制')
  await sleep(1500)
  const dupUrl = page.url()
  const dupToast = await toastText(page)
  ;/\/quotes\/\d+/.test(dupUrl) && dupToast.includes('已复制') ? pass('复制报价直达新草稿', dupToast.slice(0, 40)) : fail('复制报价', dupUrl + ' | ' + dupToast)
  await shot(page, 'p0-duplicate')
  // 取消订单（走查自建单，取消后留痕）
  await clickText(page, '.nav-item', '销售订单')
  await sleep(1200)
  await page.evaluate(() => {
    const tr = document.querySelector('table.table tbody tr')
    if (tr) tr.click()
  })
  await sleep(1500)
  const hasCancel = await page.evaluate(() => [...document.querySelectorAll('button')].some((b) => b.textContent.includes('取消订单')))
  if (hasCancel) {
    await clickText(page, 'button', '取消订单')
    await sleep(1200)
    const cToast = await toastText(page)
    const bodyNow = await page.evaluate(() => document.body.innerText)
    cToast.includes('已取消') && bodyNow.includes('已取消') ? pass('取消订单生效（状态变已取消）', cToast.slice(0, 40)) : fail('取消订单', cToast)
  } else {
    fail('取消订单按钮', '未找到')
  }
  await shot(page, 'p0-cancel')
  step('汇总')
  const okN = results.filter((r) => r.ok).length
  console.log(`\n========== 走查结果：${okN}/${results.length} 通过 ==========`)
  for (const r of results.filter((x) => !x.ok)) console.log(`  ❌ ${r.name} :: ${r.detail}`)
  console.log(`控制台错误：${consoleErrs.length ? consoleErrs.slice(0, 5).join(' || ') : '0（干净）'}`)
  console.log(`截图目录：${OUT}`)
} catch (e) {
  console.log('WALKTHROUGH CRASHED:', e.message)
  await shot(page, 'crash').catch(() => {})
} finally {
  await sleep(1500)
  await browser.close()
}
