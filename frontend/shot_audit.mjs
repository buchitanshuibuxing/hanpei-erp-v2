import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1440, height: 900 } })
const page = await browser.newPage()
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
await page.evaluate(() => [...document.querySelectorAll('.nav-item')].find((e) => e.textContent.includes('系统管理'))?.click())
await sleep(1500)
await page.screenshot({ path: path.join(ROOT, "output", "audit_clean_view.png") })
const t = await page.evaluate(() => document.body.innerText)
const bad = t.includes('锛') || t.includes('閿') || t.includes('璁') || /[鍘鎶閲绱]{2}/.test(t)
console.log(JSON.stringify({ garbleVisible: bad }))
await browser.close()
