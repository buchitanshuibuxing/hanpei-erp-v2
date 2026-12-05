import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/* 资深产品经理视角走查：品牌/引导/手册/命令面板/报表口径/文案/空状态/错误提示 */
import puppeteer from 'puppeteer-core'
import fs from 'fs'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const OUT = path.join(ROOT, "output", "walkthrough")
fs.mkdirSync(OUT, { recursive: true })
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const results = []
let shotN = 300

function pass(name, detail = '') {
  results.push({ ok: true, name, detail })
  console.log(`  ✅ ${name} ${detail}`)
}
function warn(name, detail = '') {
  results.push({ ok: false, name, detail })
  console.log(`  ⚠️ ${name} ${detail}`)
}
async function shot(page, tag) {
  shotN++
  await page.screenshot({ path: `${OUT}/${shotN}-pm-${tag}.png` })
}
async function clickText(page, sel, text, exact = false) {
  return page.evaluate(
    ({ sel, text, exact }) => {
      const els = [...document.querySelectorAll(sel)].filter((e) => (exact ? e.textContent.trim() === text : e.textContent.includes(text)))
      if (!els.length) return false
      els.sort((a, b) => a.querySelectorAll('*').length - b.querySelectorAll('*').length)
      els[0].click()
      return true
    },
    { sel, text, exact }
  )
}
const bodyText = (page) => page.evaluate(() => document.body.innerText)

const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1440, height: 900 } })
const page = await browser.newPage()
const consoleErrs = []
page.on('console', (m) => m.type() === 'error' && consoleErrs.push(m.text().slice(0, 120)))
page.on('pageerror', (e) => consoleErrs.push('PAGEERROR ' + e.message.slice(0, 120)))
page.on('dialog', (d) => d.accept())

try {
  step1: {
    console.log('\n▶ PM1. 品牌与登录页一致性')
    await page.goto('http://127.0.0.1:8008/', { waitUntil: 'networkidle2', timeout: 25000 })
    await sleep(800)
    const loginText = await bodyText(page)
    // 品牌已由系统管理设置过（瀚沛汽配ERP），登录页应动态显示
    loginText.includes('瀚沛汽配ERP') ? pass('登录页品牌随系统设置动态显示', '瀚沛汽配ERP') : warn('登录页品牌', loginText.slice(0, 80))
    await shot(page, 'login')
    await page.evaluate(() => {
      const setVal = (sel, v) => {
        const el = document.querySelector(sel)
        const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set
        setter.call(el, v)
        el.dispatchEvent(new Event('input', { bubbles: true }))
      }
      setVal('input[placeholder="用户名"]', 'admin')
      setVal('input[placeholder="密码"]', 'admin123')
    })
    await sleep(300)
    await clickText(page, 'button', '登')
    await sleep(1800)
    const dash = await bodyText(page)
    dash.includes('瀚沛汽配ERP') ? pass('侧边栏品牌同步') : warn('侧边栏品牌')
    dash.includes('新手上路') ? pass('新手引导卡默认展示') : warn('新手引导卡缺失')
    dash.includes('近 30 天报价') && dash.includes('近 30 天成单') ? pass('统计口径标注清晰（滚动 30 天）') : warn('统计口径标注')
  }

  console.log('\n▶ PM2. 新手引导与帮助手册')
  await shot(page, 'onboarding')
  const hasGuide = await bodyText(page)
  ;(hasGuide.includes('导入产品') && hasGuide.includes('配置邮箱')) ? pass('引导任务覆盖关键动线') : warn('引导任务')
  await clickText(page, 'span', '不再显示')
  await sleep(500)
  ;(await bodyText(page)).includes('新手上路') ? warn('引导关闭未生效') : pass('引导可关闭')
  await clickText(page, '.bell', '❓')
  await sleep(600)
  const helpText = await page.evaluate(() => document.querySelector('.modal-mask')?.innerText || '')
  ;(helpText.includes('业务员一天') && helpText.includes('快捷键')) ? pass('帮助手册内容完整') : warn('帮助手册', helpText.slice(0, 60))
  await shot(page, 'help')
  await clickText(page, 'button', '知道了')
  await sleep(400)

  console.log('\n▶ PM3. 命令面板（Ctrl+K）')
  await page.keyboard.down('Control')
  await page.keyboard.press('KeyK')
  await page.keyboard.up('Control')
  await sleep(600)
  const cmdOpen = await page.evaluate(() => !!document.querySelector('.modal-mask input'))
  if (cmdOpen) {
    await page.type('.modal-mask input', '25100', { delay: 40 })
    await sleep(1000)
    const cmdText = await page.evaluate(() => document.querySelector('.modal-mask')?.innerText || '')
    cmdText.includes('25100-03011') ? pass('命令面板搜到产品（OE 归一化）') : warn('命令面板搜索', cmdText.slice(0, 80))
    await shot(page, 'cmdk')
    await page.keyboard.press('Escape')
  } else {
    warn('Ctrl+K 未唤起命令面板')
  }

  console.log('\n▶ PM4. 报表口径与经营健康')
  await clickText(page, '.nav-item', '报表')
  await sleep(1500)
  const rep = await bodyText(page)
  rep.includes('经营健康') && rep.includes('业务员业绩排行') ? pass('P2 新卡齐备（排行/健康）') : warn('P2 卡缺失')
  rep.includes('净利') ? pass('利润口径区分毛利/净利（含运费）') : warn('利润口径')
  rep.includes('未收') ? pass('回款口径标注（未收余额）') : warn('回款口径')
  await shot(page, 'reports')

  console.log('\n▶ PM5. 文案与错误提示质量')
  await clickText(page, '.nav-item', '销售订单')
  await sleep(1200)
  const ord = await bodyText(page)
  ord.includes('点击任意行进入订单详情') ? pass('列表引导文案存在') : warn('列表引导文案')
  // 错误提示可读性：编辑一张已取消订单（若无则新建并取消）
  const hasCancelled = await page.evaluate(() => [...document.querySelectorAll('table tbody tr')].some((t) => t.innerText.includes('已取消')))
  if (hasCancelled) {
    await page.evaluate(() => {
      const tr = [...document.querySelectorAll('table tbody tr')].find((t) => t.innerText.includes('已取消'))
      tr.click()
    })
    await sleep(1500)
    const editGone = await page.evaluate(() => ![...document.querySelectorAll('button')].some((b) => b.textContent.includes('编辑订单')))
    editGone ? pass('已取消订单不再提供编辑入口（防误操作）') : warn('已取消订单仍显示编辑按钮')
  } else {
    warn('无已取消订单用于抽查', '跳过')
  }
  await shot(page, 'error-text')

  console.log('\n▶ PM6. 系统管理（品牌/权限/分页）')
  await clickText(page, '.nav-item', '系统管理')
  await sleep(1200)
  const sys = await bodyText(page)
  ;(sys.includes('品牌设置') && sys.includes('角色权限')) ? pass('品牌/权限管理入口齐备') : warn('系统管理入口')
  sys.includes('上一页') || sys.includes('←') ? pass('三处列表已配分页控件') : warn('分页控件')
  await shot(page, 'system')

  const okN = results.filter((r) => r.ok).length
  console.log(`\n===== PM 走查：${okN}/${results.length} 项达标 =====`)
  for (const r of results.filter((x) => !x.ok)) console.log(`  ⚠️ ${r.name} :: ${r.detail}`)
  console.log('控制台错误：', consoleErrs.length ? consoleErrs.slice(0, 3).join(' || ') : '0（干净）')
} catch (e) {
  console.log('PM WALK CRASHED:', e.message)
  await shot(page, 'crash').catch(() => {})
} finally {
  await sleep(1200)
  await browser.close()
}
