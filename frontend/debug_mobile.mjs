import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const browser = await puppeteer.launch({ executablePath: EDGE, headless: true })
const page = await browser.newPage()
await page.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true })
const errs = []
page.on('pageerror', (e) => errs.push(e.message))
page.on('console', (m) => m.type() === 'error' && errs.push(m.text()))

await page.goto('http://127.0.0.1:8008/', { waitUntil: 'networkidle2', timeout: 20000 })

// manifest / sw 可达
const ok = await page.evaluate(async () => {
  const m = await fetch('/manifest.webmanifest')
  const s = await fetch('/sw.js')
  const i = await fetch('/icons/icon-192.png')
  return { manifest: m.ok, sw: s.ok, icon: i.ok, hasSW: 'serviceWorker' in navigator }
})
console.log('PWA assets:', JSON.stringify(ok))

const inputs = await page.$$('input')
if (inputs.length >= 2) {
  await inputs[1].click()
  await inputs[1].type('admin123')
  await page.keyboard.press('Enter')
  await new Promise((r) => setTimeout(r, 1800))
}
const navVisible = await page.evaluate(() => {
  const el = [...document.querySelectorAll('.nav-item')].find((e) => e.textContent.includes('工作台'))
  return el ? el.getBoundingClientRect().height < 60 : false
})
console.log('mobile nav horizontal:', navVisible)
await page.screenshot({ path: path.join(ROOT, "output", "mobile-workbench.png") })
console.log('console errors:', errs.length ? errs.slice(0, 3) : 'none')
await browser.close()
