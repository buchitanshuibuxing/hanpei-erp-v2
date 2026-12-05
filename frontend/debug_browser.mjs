import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const OUT = path.join(ROOT, "output")
const logs = []

const browser = await puppeteer.launch({
  executablePath: EDGE,
  headless: true,
  args: ['--no-sandbox', '--window-size=1440,900']
})
const page = await browser.newPage()
await page.setViewport({ width: 1440, height: 900 })
page.on('console', (msg) => logs.push(`[console.${msg.type()}] ${msg.text()}`))
page.on('pageerror', (err) => logs.push(`[pageerror] ${err.message}`))
page.on('requestfailed', (req) => logs.push(`[requestfailed] ${req.url()} ${req.failure()?.errorText || ''}`))
page.on('response', (res) => {
  if (res.status() >= 400) logs.push(`[http ${res.status()}] ${res.url()}`)
})

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const shot = (name) => page.screenshot({ path: `${OUT}\\debug-${name}.png` })

// 1. 打开站点
await page.goto('http://127.0.0.1:8008/', { waitUntil: 'networkidle2', timeout: 20000 })
await shot('01-initial')
console.log('url initial:', page.url())

// 2. 登录（密码框输入后回车）
try {
  await page.waitForSelector('input', { timeout: 5000 })
  const inputs = await page.$$('input')
  if (inputs.length >= 2) {
    await inputs[1].click()
    await inputs[1].type('admin123')
    await page.keyboard.press('Enter')
    await sleep(1800)
  }
} catch (e) {
  console.log('login step error:', e.message)
}
await shot('02-after-login')
console.log('url after login:', page.url())

// 3. 逐个点击菜单
for (const label of ['工作台', '快速查价', '产品中心', 'CRM', '询价导入', '报价编辑', '销售订单', '采购', '库存', '单证', '财务', '报表', '系统管理', '出运跟单', '素材管理', '获客工具']) {
  try {
    await page.evaluate((text) => {
      const el = [...document.querySelectorAll('.nav-item')].find((e) => e.textContent.includes(text))
      if (el) el.click()
    }, label)
    await sleep(1300)
    await shot(`menu-${label}`)
    const contentText = await page.evaluate(
      () => document.querySelector('.content')?.innerText?.slice(0, 150)?.replace(/\n/g, ' | ') || '(no .content)'
    )
    console.log(`menu [${label}] url=${page.url()} content="${contentText}"`)
  } catch (e) {
    console.log(`menu [${label}] ERROR: ${e.message}`)
  }
}

console.log('---- BROWSER LOGS ----')
console.log(logs.join('\n') || '(no logs)')
await browser.close()
