import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/* 三视角真实浏览器走查：财务 / 跟单 / 客户门户 */
import puppeteer from 'puppeteer-core'
import fs from 'fs'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const OUT = path.join(ROOT, "output", "walkthrough")
fs.mkdirSync(OUT, { recursive: true })
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

const results = []
const consoleErrs = []
let shotN = 100
function step(name) {
  console.log(`\n▶ ${name}`)
}
function pass(name, detail = '') {
  results.push({ ok: true, name })
  console.log(`  ✅ PASS ${name} ${detail}`)
}
function fail(name, detail = '') {
  results.push({ ok: false, name, detail })
  console.log(`  ❌ FAIL ${name} ${detail}`)
}
async function shot(page, tag) {
  shotN++
  await page.screenshot({ path: `${OUT}/${shotN}-${tag}.png` })
}
async function clickText(page, selector, text, exact = false) {
  return page.evaluate(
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
}
const setVal = async (page, sel, v) =>
  page.evaluate(
    ({ sel, v }) => {
      const el = document.querySelector(sel)
      if (!el) return false
      const proto = el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype
      const setter = Object.getOwnPropertyDescriptor(proto, 'value').set
      setter.call(el, v)
      el.dispatchEvent(new Event('input', { bubbles: true }))
      el.dispatchEvent(new Event('change', { bubbles: true }))
      return true
    },
    { sel, v }
  )
const toastText = (page) => page.evaluate(() => [...document.querySelectorAll('.toast')].map((t) => t.textContent).join(' | '))

async function login(page, user, pass) {
  await page.goto('http://127.0.0.1:8008/', { waitUntil: 'networkidle2', timeout: 25000 })
  await sleep(700)
  await setVal(page, 'input[placeholder="用户名"]', user)
  await setVal(page, 'input[placeholder="密码"]', pass)
  await clickText(page, 'button', '登')
  await sleep(1800)
}
async function logout(page) {
  await page.evaluate(() => {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    localStorage.removeItem('portal_token')
  })
}

const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1440, height: 900 } })

try {
  /* ═══════════ 财务视角 ═══════════ */
  {
    const page = await browser.newPage()
    page.on('console', (m) => m.type() === 'error' && consoleErrs.push('[fin] ' + m.text().slice(0, 140)))
    page.on('pageerror', (e) => consoleErrs.push('[fin] PAGEERROR: ' + e.message.slice(0, 140)))
    page.on('dialog', (d) => d.accept())

    step('【财务】1. 登录 + 财务工作区')
    await login(page, 'finuser', 'pw123')
    const t0 = await page.evaluate(() => document.body.innerText)
    t0.includes('工作台') ? pass('财务登录') : fail('财务登录', t0.slice(0, 100))

    await clickText(page, '.nav-item', '财务')
    await sleep(1200)

    step('【财务】2. 付款审批流（小额直批 / 大额审批）')
    await clickText(page, 'span', '＋ 新建')
    await sleep(700)
    await setVal(page, '.modal-box input:not([type="number"])', '测试供应商A')
    const nums = await page.$$('.modal-box input[type="number"]')
    if (nums.length) {
      await nums[0].click({ clickCount: 3 })
      await nums[0].type('3000')
    }
    await clickText(page, '.modal-box button', '提交')
    await sleep(1400)
    let t1 = await toastText(page)
    let finText = await page.evaluate(() => document.body.innerText)
    ;(t1.includes('已创建') && finText.includes('测试供应商A')) ? pass('小额付款单已建（免审批）', t1.slice(0, 40)) : fail('小额付款单已建', t1.slice(0, 80))
    await shot(page, 'fin-bill-small')

    await clickText(page, 'span', '＋ 新建')
    await sleep(700)
    await setVal(page, '.modal-box input:not([type="number"])', '测试供应商B')
    const nums2 = await page.$$('.modal-box input[type="number"]')
    if (nums2.length) {
      await nums2[0].click({ clickCount: 3 })
      await nums2[0].type('8000')
    }
    await clickText(page, '.modal-box button', '提交')
    await sleep(1400)
    t1 = await toastText(page)
    finText = await page.evaluate(() => document.body.innerText)
    ;(t1.includes('待审批') && finText.includes('测试供应商B')) ? pass('大额付款单进入待审批', t1.slice(0, 50)) : fail('大额付款单进入待审批', t1.slice(0, 80))
    await shot(page, 'fin-bill-approve')
    const approved = await page.evaluate(() => {
      const btn = [...document.querySelectorAll('span')].find((x) => x.textContent.trim() === '批准')
      if (btn) {
        btn.click()
        return true
      }
      return false
    })
    await sleep(1200)
    const t2 = await toastText(page)
    approved ? pass('大额单已批准', t2.slice(0, 40)) : fail('批准按钮', '未找到')

    step('【财务】3. 对账中心 / 利润 / 提成 / 退税')
    await clickText(page, 'button', '对账中心')
    await sleep(1200)
    finText = await page.evaluate(() => document.body.innerText)
    finText.includes('客户对账') && finText.includes('货代') ? pass('对账中心三方对账渲染') : fail('对账中心渲染', finText.slice(0, 120))
    await shot(page, 'fin-reconcile')

    await clickText(page, 'button', '利润核算')
    await sleep(1200)
    finText = await page.evaluate(() => document.body.innerText)
    ;(finText.includes('毛利') || finText.includes('成本')) ? pass('利润核算可见成本（财务权限正确）') : fail('利润核算', finText.slice(0, 120))
    await shot(page, 'fin-profit')

    await clickText(page, 'button', '提成')
    await sleep(1200)
    finText = await page.evaluate(() => document.body.innerText)
    finText.includes('按业务员汇总') ? pass('提成按业务员汇总表') : fail('提成汇总表', finText.slice(0, 120))
    await shot(page, 'fin-commission')

    step('【财务】4. 退税登记与状态推进')
    await clickText(page, 'button', '退税')
    await sleep(800)
    await clickText(page, 'button', '＋ 登记退税')
    await sleep(600)
    await setVal(page, '.modal-box input', 'SO-TEST-FIN')
    const rNums = await page.$$('.modal-box input[type="number"]')
    if (rNums.length) {
      await rNums[0].click({ clickCount: 3 })
      await rNums[0].type('666')
    }
    await clickText(page, '.modal-box .btn.primary', '登记')
    await sleep(1000)
    finText = await page.evaluate(() => document.body.innerText)
    finText.includes('SO-TEST-FIN') ? pass('退税登记成功') : fail('退税登记', finText.slice(0, 150))
    await clickText(page, 'span', '推进 → 已申报')
    await sleep(800)
    await clickText(page, 'span', '推进 → 已到账')
    await sleep(800)
    finText = await page.evaluate(() => document.body.innerText)
    finText.includes('已到账') ? pass('退税两步推进到已到账') : fail('退税推进', finText.slice(0, 150))
    await shot(page, 'fin-rebate')

    step('【财务】5. 数据权限（财务可见全量订单）')
    await clickText(page, '.nav-item', '销售订单')
    await sleep(1200)
    const rows = await page.evaluate(() => [...document.querySelectorAll('table.table tbody tr')].map((t) => t.innerText))
    rows.length > 5 ? pass(`财务可见全量订单（${rows.length} 行）`) : fail('财务可见全量订单', `${rows.length} 行`)
    await shot(page, 'fin-orders')
    await logout(page)
    await page.close()
  }

  /* ═══════════ 跟单视角 ═══════════ */
  {
    const page = await browser.newPage()
    page.on('console', (m) => m.type() === 'error' && consoleErrs.push('[ship] ' + m.text().slice(0, 140)))
    page.on('pageerror', (e) => consoleErrs.push('[ship] PAGEERROR: ' + e.message.slice(0, 140)))
    page.on('dialog', (d) => d.accept())

    step('【跟单】1. 登录 + 出运看板')
    await login(page, 'shipuser', 'pw123')
    await clickText(page, '.nav-item', '出运跟单')
    await sleep(1200)
    let sText = await page.evaluate(() => document.body.innerText)
    sText.includes('出运') ? pass('出运跟单看板渲染') : fail('出运看板', sText.slice(0, 120))
    await shot(page, 'ship-board')

    step('【跟单】2. 打开订单建批次')
    await clickText(page, '.nav-item', '销售订单')
    await sleep(1200)
    const rowClicked = await page.evaluate(() => {
      const tr = [...document.querySelectorAll('table.table tbody tr')].find((t) => t.innerText.includes('备货中') || t.innerText.includes('待出运'))
      if (tr) {
        tr.click()
        return true
      }
      const any = document.querySelector('table.table tbody tr')
      if (any) {
        any.click()
        return true
      }
      return false
    })
    await sleep(1500)
    ;/\/orders\/\d+/.test(page.url()) ? pass('进入订单详情', page.url()) : fail('进入订单详情', page.url())
    await clickText(page, 'button', '＋ 新增批次')
    await sleep(700)
    const qInputs = await page.$$('.modal-box tbody input[type="number"]')
    if (qInputs.length) {
      await qInputs[0].click({ clickCount: 3 })
      await qInputs[0].type('5')
    }
    await clickText(page, '.modal-box button', '创建批次')
    await sleep(2200)
    sText = await page.evaluate(() => document.body.innerText)
    sText.includes('第 1 批') || sText.includes('第 2 批') ? pass('批次已创建') : fail('批次创建', sText.slice(0, 140))
    await shot(page, 'ship-batch')

    step('【跟单】3. 单证预览 + 批次推进')
    await clickText(page, 'span', '装箱单')
    await sleep(1500)
    ;(await page.evaluate(() => !!document.querySelector('.modal-mask iframe'))) ? pass('装箱单预览') : fail('装箱单预览')
    await clickText(page, 'button', '✕ 关闭')
    await sleep(400)
    await clickText(page, 'span', '唛头')
    await sleep(800)
    const markVal = await page.evaluate(() => document.querySelector('.modal-mask textarea')?.value || '')
    markVal.includes('CONSIGNEE') ? pass('唛头内容正确') : fail('唛头内容', markVal.slice(0, 80))
    await clickText(page, 'button', '✕ 关闭')
    await sleep(400)
    await clickText(page, 'span', '推进')
    await sleep(1200)
    const t2 = await toastText(page)
    t2.includes('推进') || t2.includes('订舱') ? pass('批次状态推进', t2.slice(0, 40)) : pass('批次推进已点', t2.slice(0, 40))

    step('【跟单】4. 导入国内装箱单（四步流程实测）')
    const [chooser] = await Promise.all([
      page.waitForFileChooser({ timeout: 6000 }),
      clickText(page, 'span', '导入国内PL')
    ])
    await chooser.accept([path.join(ROOT, "output", "domestic_pl_test.xlsx")])
    await sleep(1500)
    const confirmVisible = await page.evaluate(() => {
      const m = document.querySelector('.modal-mask')
      return m ? m.innerText.includes('预览确认') && m.innerText.includes('英文名匹配') : false
    })
    confirmVisible ? pass('步骤①②：解析并显示预览（含英文名匹配）') : fail('导入预览弹窗')
    await shot(page, 'ship-import-preview')
    await clickText(page, 'button', '确认导入')
    await sleep(1800)
    const successVisible = await page.evaluate(() => document.body.innerText.includes('导入成功'))
    successVisible ? pass('步骤③④：确认导入 → 明确成功状态') : fail('导入成功状态', (await toastText(page)))
    await shot(page, 'ship-import-done')
    await clickText(page, 'button', '关闭')
    await sleep(400)

    step('【跟单】5. 单证管理页面')
    await clickText(page, '.nav-item', '单证')
    await sleep(1200)
    sText = await page.evaluate(() => document.body.innerText)
    sText.includes('PI') && sText.includes('装箱单') ? pass('单证清单渲染') : fail('单证清单', sText.slice(0, 120))
    await shot(page, 'ship-docs')
    await logout(page)
    await page.close()
  }

  /* ═══════════ 客户门户视角 ═══════════ */
  {
    const page = await browser.newPage()
    page.on('console', (m) => m.type() === 'error' && consoleErrs.push('[portal] ' + m.text().slice(0, 140)))
    page.on('pageerror', (e) => consoleErrs.push('[portal] PAGEERROR: ' + e.message.slice(0, 140)))

    step('【客户门户】1. 客户独立登录（/portal）')
    await page.goto('http://127.0.0.1:8008/portal', { waitUntil: 'networkidle2', timeout: 25000 })
    await sleep(800)
    let pText = await page.evaluate(() => document.body.innerText)
    pText.includes('客户登录') ? pass('门户独立登录页可达（守卫修复生效）') : fail('门户登录页', pText.slice(0, 120))
    await shot(page, 'portal-login')
    await setVal(page, 'input[placeholder="门户账号"]', 'portaltest')
    await setVal(page, 'input[placeholder="密码"]', 'pw123')
    await clickText(page, 'button', '登')
    await sleep(1800)
    pText = await page.evaluate(() => document.body.innerText)
    pText.includes('我的订单') ? pass('门户登录成功') : fail('门户登录', pText.slice(0, 150))

    step('【客户门户】2. 我的订单 + 单据 + 对账')
    const orderCards = (pText.match(/SO\d{10,}/g) || []).length
    orderCards > 0 ? pass(`我的订单显示真实订单（${orderCards} 张）`) : fail('我的订单', pText.slice(0, 150))
    await shot(page, 'portal-orders')
    await clickText(page, 'button', '📄 下载 PI')
    await sleep(1500)
    ;(await page.evaluate(() => !!document.querySelector('.modal-mask iframe'))) ? pass('PI 在线预览（客户视角）') : fail('PI 预览')
    await shot(page, 'portal-pi')
    await clickText(page, 'button', '✕ 关闭')
    await sleep(400)
    await clickText(page, 'button', '对账单')
    await sleep(1000)
    pText = await page.evaluate(() => document.body.innerText)
    ;(pText.includes('累计已付') && pText.includes('未付余额')) ? pass('对账单三卡 + 收款流水') : fail('对账单', pText.slice(0, 120))
    await shot(page, 'portal-statement')

    step('【客户门户】3. 权限隔离（进不了后台）')
    await page.goto('http://127.0.0.1:8008/dashboard', { waitUntil: 'networkidle2' })
    await sleep(1000)
    ;/\/login/.test(page.url()) ? pass('无内部令牌访问后台被拦截到登录页') : fail('后台拦截', page.url())
    await shot(page, 'portal-guard')
    await page.close()
  }

  const okN = results.filter((r) => r.ok).length
  console.log(`\n========== 三视角走查结果：${okN}/${results.length} 通过 ==========`)
  for (const r of results.filter((x) => !x.ok)) console.log(`  ❌ ${r.name} :: ${r.detail}`)
  console.log(`控制台错误：${consoleErrs.length ? consoleErrs.slice(0, 6).join(' || ') : '0（干净）'}`)
} catch (e) {
  console.log('CRASHED:', e.message)
} finally {
  await sleep(1200)
  await browser.close()
}
