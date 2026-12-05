import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/* 验证：满屏内容区 + 侧栏/顶栏固定 + 内容独立滚动 */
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

// 出运看板满屏
await page.evaluate(() => [...document.querySelectorAll('.nav-item')].find((e) => e.textContent.includes('出运'))?.click())
await sleep(1500)
out.boardGridH = await page.evaluate(() => Math.round(document.querySelector('.board-grid')?.getBoundingClientRect().height || 0))
await page.screenshot({ path: path.join(ROOT, "output", "layout_board_fill.png") })

// 滚动内容区，侧栏/顶栏应不动
const before = await page.evaluate(() => ({
  side: document.querySelector('.sidebar').getBoundingClientRect().top,
  top: document.querySelector('.topbar').getBoundingClientRect().top
}))
await page.evaluate(() => {
  const c = document.querySelector('.content')
  c.scrollTop = 800
})
await sleep(500)
const after = await page.evaluate(() => ({
  side: document.querySelector('.sidebar').getBoundingClientRect().top,
  top: document.querySelector('.topbar').getBoundingClientRect().top,
  scrolled: document.querySelector('.content').scrollTop
}))
out.fixedOk = before.side === after.side && before.top === after.top && after.scrolled > 500
out.scrolled = after.scrolled
await page.screenshot({ path: path.join(ROOT, "output", "layout_scrolled.png") })

// 订单列表满屏
await page.evaluate(() => [...document.querySelectorAll('.nav-item')].find((e) => e.textContent.includes('销售订单'))?.click())
await sleep(1200)
out.ordersCardH = await page.evaluate(() => Math.round(document.querySelector('.card.fill')?.getBoundingClientRect().height || 0))
await page.screenshot({ path: path.join(ROOT, "output", "layout_orders_fill.png") })

console.log(JSON.stringify(out))
await browser.close()
