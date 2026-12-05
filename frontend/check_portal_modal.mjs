import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/* 验证：客户详情门户弹窗（居中/双模式/密码设置）—— 带轮询与降级 */
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const out = {}
const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1440, height: 900 } })
const page = await browser.newPage()
page.on('dialog', (d) => d.accept())
const bodyText = () => page.evaluate(() => document.body.innerText)
const shot = (tag) => page.screenshot({ path: path.join(ROOT, "output", `${tag}.png`) })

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

await page.evaluate(() => [...document.querySelectorAll('.nav-item')].find((e) => /CRM|客户/.test(e.textContent))?.click())
for (let i = 0; i < 10 && !(await page.$('table tbody tr')); i++) await sleep(400)
out.rows = await page.evaluate(() => document.querySelectorAll('table tbody tr').length)

await page.evaluate(() => {
  const tr = document.querySelector('table tbody tr')
  const el = tr && [...tr.querySelectorAll('span')].find((x) => x.textContent.trim() === '详情')
  if (el) el.click()
})
await sleep(1500)
out.detailOpen = (await bodyText()).includes('邮件往来')

await page.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('门户账号'))?.click())
await sleep(800)
const t1 = await bodyText()
out.createModal = t1.includes('开通门户账号') && t1.includes('确认密码') && t1.includes('登录名')
await shot('portal_modal')

const nIn = await page.evaluate(() => document.querySelectorAll('.modal-box input').length)
out.modalInputs = nIn
if (nIn >= 3) {
  await page.evaluate(() => {
    const ins = [...document.querySelectorAll('.modal-box input')]
    const setVal = (el, v) => {
      if (!el) return
      try {
        Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set.call(el, v)
      } catch {
        el.value = v
      }
      el.dispatchEvent(new Event('input', { bubbles: true }))
    }
    setVal(ins[ins.length - 2], 'pass8888')
    setVal(ins[ins.length - 1], 'pass8888')
  })
  await page.evaluate(() => [...document.querySelectorAll('.modal-box button')].find((b) => b.textContent.includes('开通账号'))?.click())
  await sleep(1500)
  const t2 = await bodyText()
  out.created = t2.includes('登录信息已复制') || t2.includes('已开通')
}

await page.evaluate(() => [...document.querySelectorAll('button')].find((b) => b.textContent.includes('重置密码'))?.click())
await sleep(800)
const t3 = await bodyText()
out.resetModal = t3.includes('重置门户密码') && t3.includes('重置密码') && t3.includes('登录名')
await shot('portal_modal_reset')

console.log(JSON.stringify(out))
await browser.close()
