import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/* UI 设计师验收：翻页/固定高度/滚动/对齐 逐页核查 */
import puppeteer from 'puppeteer-core'
import fs from 'fs'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const OUT = path.join(ROOT, "output", "walkthrough")
fs.mkdirSync(OUT, { recursive: true })
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const results = []
let shotN = 500

function pass(name, detail = '') {
  results.push({ ok: true, name })
  console.log(`  ✅ ${name} ${detail}`)
}
function fail(name, detail = '') {
  results.push({ ok: false, name, detail })
  console.log(`  ❌ ${name} ${detail}`)
}

const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1440, height: 900 } })
const page = await browser.newPage()
const consoleErrs = []
page.on('console', (m) => m.type() === 'error' && consoleErrs.push(m.text().slice(0, 100)))
page.on('pageerror', (e) => consoleErrs.push('PAGEERROR ' + e.message.slice(0, 100)))
page.on('dialog', (d) => d.accept())

async function login() {
  await page.goto('http://127.0.0.1:8008/', { waitUntil: 'networkidle2', timeout: 25000 })
  await sleep(700)
  await page.evaluate(() => {
    const setVal = (sel, v) => {
      const el = document.querySelector(sel)
      try {
        Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(el, v)
      } catch {
        el.value = v
      }
      el.dispatchEvent(new Event('input', { bubbles: true }))
    }
    setVal('input[placeholder="用户名"]', 'admin')
    setVal('input[placeholder="密码"]', 'admin123')
  })
  await page.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('登')).click())
  await sleep(1800)
}
async function goMenu(label) {
  await page.evaluate((t) => {
    const el = [...document.querySelectorAll('.nav-item')].find((e) => e.textContent.includes(t))
    if (el) el.click()
  }, label)
  await sleep(1300)
}
const countPager = () => page.evaluate(() => document.querySelectorAll('.pager').length)
const pageHas = (page, text) => page.evaluate((t) => document.body.innerText.includes(t), text)

try {
  await login()

  console.log('\n▶ 工作台：待办翻页')
  const p1 = await countPager()
  p1 >= 1 ? pass('待办与提醒已配翻页', `Pager×${p1}`) : fail('待办翻页')
  ;(await pageHas(page, '新手上路')) ? pass('引导/统计布局正常') : fail('工作台布局')
  await page.screenshot({ path: `${OUT}/${++shotN}-ui-dashboard.png` })

  console.log('\n▶ 产品中心：列表占一屏 + 翻页')
  await goMenu('产品中心')
  const cardH = await page.evaluate(() => {
    const cards = [...document.querySelectorAll('.card')]
    const c = cards.find((x) => x.querySelector('table'))
    return c ? c.getBoundingClientRect().height : 0
  })
  cardH >= 500 ? pass('产品列表区域占一屏', `高 ${Math.round(cardH)}px`) : fail('产品列表高度', `${Math.round(cardH)}px`)
  ;((await countPager()) >= 1 || (await pageHas(page, '上一页'))) ? pass('产品翻页可用') : fail('产品翻页')
  await page.screenshot({ path: `${OUT}/${++shotN}-ui-products.png` })

  console.log('\n▶ CRM：客户列表翻页')
  await goMenu('CRM')
  const p2 = await countPager()
  p2 >= 1 ? pass('CRM 客户列表翻页', `Pager×${p2}`) : fail('CRM 翻页')

  console.log('\n▶ 报价编辑（列表）翻页')
  await goMenu('报价编辑')
  const p3 = await countPager()
  p3 >= 1 ? pass('报价列表翻页') : fail('报价翻页')

  console.log('\n▶ 采购翻页')
  await goMenu('采购')
  const p4 = await countPager()
  p4 >= 1 ? pass('采购列表翻页') : fail('采购翻页')

  console.log('\n▶ 库存：双区域固定高度内滚 + 翻页')
  await goMenu('库存')
  const scrolls = await page.evaluate(() => [...document.querySelectorAll('.table-scroll')].map((x) => Math.round(x.getBoundingClientRect().height)))
  const p5 = await countPager()
  ;(scrolls.length >= 2 && p5 >= 2) ? pass('库存双区域固定高+双翻页', `高 ${scrolls.join('/')}px · Pager×${p5}`) : fail('库存区域', `scrolls=${scrolls} pager=${p5}`)
  await page.screenshot({ path: `${OUT}/${++shotN}-ui-stock.png` })

  console.log('\n▶ 出运跟单：单选看板 + 满屏卡片区')
  await goMenu('出运跟单')
  const board = await page.evaluate(() => ({
    tabs: document.querySelectorAll('.board-tab').length,
    on: document.querySelectorAll('.board-tab.on').length,
    sections: document.querySelectorAll('.board-section').length,
    gridH: Math.round(document.querySelector('.board-grid')?.getBoundingClientRect().height || 0)
  }))
  ;(board.tabs >= 6 && board.on === 1 && board.sections === 1 && board.gridH > 400)
    ? pass('看板单选 + 满屏卡片区', JSON.stringify(board))
    : fail('看板布局', JSON.stringify(board))
  await page.screenshot({ path: `${OUT}/${++shotN}-ui-board.png` })

  console.log('\n▶ 单证翻页')
  await goMenu('单证')
  const p6 = await countPager()
  p6 >= 1 ? pass('单证翻页') : fail('单证翻页')

  console.log('\n▶ 财务多表翻页')
  await goMenu('财务')
  let finP = await countPager()
  finP >= 1 ? pass('付款单表翻页', `Pager×${finP}`) : fail('付款单翻页')
  await page.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('利润核算'))?.click())
  await sleep(1000)
  finP = await countPager()
  finP >= 1 ? pass('利润表翻页') : fail('利润表翻页')
  await page.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('提成'))?.click())
  await sleep(1000)
  finP = await countPager()
  finP >= 1 ? pass('提成表翻页') : fail('提成表翻页')
  await page.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('售后索赔'))?.click())
  await sleep(1000)
  finP = await countPager()
  finP >= 1 ? pass('索赔表翻页') : fail('索赔表翻页')
  await page.screenshot({ path: `${OUT}/${++shotN}-ui-finance.png` })

  console.log('\n▶ 报表：固定区域 + 利润明细翻页')
  await goMenu('报表')
  const fixedCards = await page.evaluate(() => [...document.querySelectorAll('.card')].filter((c) => (c.getAttribute('style') || '').includes('max-height')).length)
  const p7 = await countPager()
  ;(fixedCards >= 2 && p7 >= 1) ? pass('报表固定区域+利润翻页', `固定卡×${fixedCards} Pager×${p7}`) : fail('报表版式', `fixed=${fixedCards} pager=${p7}`)
  await page.screenshot({ path: `${OUT}/${++shotN}-ui-reports.png` })

  console.log('\n▶ 系统管理：滚动区 + 翻页 + 对齐')
  await goMenu('系统管理')
  const sysScroll = await page.evaluate(() => document.querySelectorAll('.table-scroll-sm').length)
  const p8 = await countPager()
  ;(sysScroll >= 2 && p8 >= 3) ? pass('系统页滚动区+三处翻页', `scroll×${sysScroll} Pager×${p8}`) : fail('系统页版式', `scroll=${sysScroll} pager=${p8}`)
  await page.screenshot({ path: `${OUT}/${++shotN}-ui-system.png` })

  console.log('\n▶ 素材/获客翻页')
  await goMenu('素材管理')
  ;((await countPager()) >= 1) ? pass('发帖记录翻页') : fail('发帖翻页')
  await goMenu('获客工具')
  await page.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('客户名录'))?.click())
  await sleep(1000)
  const g1 = await countPager()
  await page.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('海关数据'))?.click())
  await sleep(1000)
  const g2 = await countPager()
  ;(g1 >= 1 && g2 >= 1) ? pass('名录/海关双翻页') : fail('获客翻页', `dir=${g1} customs=${g2}`)
  await page.screenshot({ path: `${OUT}/${++shotN}-ui-growth.png` })

  const okN = results.filter((r) => r.ok).length
  console.log(`\n===== UI 验收：${okN}/${results.length} 项达标 =====`)
  for (const r of results.filter((x) => !x.ok)) console.log(`  ❌ ${r.name} :: ${r.detail}`)
  console.log('控制台错误：', consoleErrs.length ? consoleErrs.slice(0, 3).join(' || ') : '0（干净）')
} catch (e) {
  console.log('UI WALK CRASHED:', e.message)
} finally {
  await sleep(1200)
  await browser.close()
}
