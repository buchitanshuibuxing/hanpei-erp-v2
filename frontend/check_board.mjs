import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/* 验证：看板单选 + 业务员筛选 + 大卡片信息 */
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const out = {}
const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1440, height: 900 } })
const page = await browser.newPage()
page.on('dialog', (d) => d.accept())

await page.goto('http://127.0.0.1:8008/', { waitUntil: 'networkidle2', timeout: 25000 })
await sleep(700)
await page.evaluate(() => {
  const setVal = (sel, v) => {
    const el = document.querySelector(sel)
    if (!el) return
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
await page.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('登'))?.click())
await sleep(1800)
await page.evaluate(() => [...document.querySelectorAll('.nav-item')].find((e) => e.textContent.includes('出运'))?.click())
await sleep(1500)

out.sections = await page.evaluate(() => document.querySelectorAll('.board-section').length)
out.tabs = await page.evaluate(() => document.querySelectorAll('.board-tab').length)
out.onTabs = await page.evaluate(() => document.querySelectorAll('.board-tab.on').length)
out.rowsPerCard = await page.evaluate(() => document.querySelector('.kcard-lg .kcard-rows')?.children.length || 0)
await page.screenshot({ path: path.join(ROOT, "output", "board_v3_single.png") })

// 切到"备货中"
await page.evaluate(() => [...document.querySelectorAll('.board-tab')].find((t) => t.textContent.includes('备货中'))?.click())
await sleep(500)
out.switchedHead = await page.evaluate(() => document.querySelector('.board-section-head')?.textContent.includes('备货中'))
out.sectionsAfter = await page.evaluate(() => document.querySelectorAll('.board-section').length)

// 业务员筛选
const owners = await page.evaluate(() => {
  const s = document.querySelector('.page-head select')
  return s ? [...s.options].map((o) => o.value) : []
})
out.ownerOptions = owners.length
const target = owners.find((o) => o) // 第一个业务员
if (target) {
  await page.evaluate((v) => {
    const s = document.querySelector('.page-head select')
    s.value = v
    s.dispatchEvent(new Event('change', { bubbles: true }))
  }, target)
  await sleep(600)
  out.filterShown = await page.evaluate(() => document.body.innerText.includes('业务员：'))
  out.filteredCards = await page.evaluate(() => document.querySelectorAll('.kcard-lg').length)
}
await page.screenshot({ path: path.join(ROOT, "output", "board_v3_filtered.png") })

console.log(JSON.stringify(out))
await browser.close()
