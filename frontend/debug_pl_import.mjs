import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const XLSX = path.join(ROOT, "output", "domestic_pl_test.xlsx")

const browser = await puppeteer.launch({ executablePath: EDGE, headless: true })
const page = await browser.newPage()
await page.setViewport({ width: 1440, height: 900 })
page.on('console', (m) => console.log('[console]', m.type(), m.text().slice(0, 200)))
page.on('pageerror', (e) => console.log('[pageerror]', e.message))
page.on('response', async (r) => {
  if (r.url().includes('/api/shipments/') && r.url().includes('pl-')) {
    let body = ''
    try { body = (await r.text()).slice(0, 300) } catch { body = '<blob>' }
    console.log('[resp]', r.status(), r.url(), body)
  }
})

await page.goto('http://localhost:5173/', { waitUntil: 'networkidle2' })
// 登录
const inputs = await page.$$('input')
if (inputs.length >= 2) {
  await inputs[1].click()
  await inputs[1].type('admin123')
  await page.keyboard.press('Enter')
  await new Promise((r) => setTimeout(r, 1500))
}
// 进入单证页
await page.evaluate(() => {
  const el = [...document.querySelectorAll('.nav-item')].find((e) => e.textContent.includes('单证'))
  if (el) el.click()
})
await new Promise((r) => setTimeout(r, 1200))

// 点击第一个"导入国内PL" → 文件选择 → 预览弹窗 → 确认导入
const [chooser] = await Promise.all([
  page.waitForFileChooser({ timeout: 5000 }),
  page.evaluate(() => {
    const el = [...document.querySelectorAll('span')].find((e) => e.textContent.trim() === '导入国内PL')
    if (el) el.click()
  })
])
await chooser.accept([XLSX])
await new Promise((r) => setTimeout(r, 1500))

// 点击"确认导入"
await page.evaluate(() => {
  const btn = document.querySelector('#plConfirm')
  if (btn) btn.click()
})
await new Promise((r) => setTimeout(r, 2500))
const toastText = await page.evaluate(() => [...document.querySelectorAll('.toast')].map((t) => t.textContent).join(' | '))
const modalText = await page.evaluate(() => {
  const m = document.querySelector('.modal-mask')
  return m ? m.textContent.slice(0, 400) : '(no modal)'
})
console.log('TOAST:', toastText)
console.log('MODAL:', modalText.replace(/\s+/g, ' '))
await browser.close()
