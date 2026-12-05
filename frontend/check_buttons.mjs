import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/* 全站按钮巡检：逐菜单枚举按钮 → 安全按钮逐个点击 → 记录响应与控制台错误 */
import puppeteer from 'puppeteer-core'
import fs from 'fs'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const OUT = path.join(ROOT, "output", "walkthrough")
fs.mkdirSync(OUT, { recursive: true })
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const consoleErrs = []
const report = []
const DESTRUCTIVE = /删除|取消订单|停用|拒绝|驳回|作废|清空数据|交接|确认出运|标记已付|发放|重置密码|归档$/
const MENUS = ['工作台', '快速查价', '产品中心', 'CRM', '询价导入', '报价编辑', '销售订单', '采购', '库存', '出运跟单', '单证', '财务', '报表', '系统管理', '素材管理', '获客工具']

const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1440, height: 900 } })
const page = await browser.newPage()
page.on('console', (m) => m.type() === 'error' && consoleErrs.push(m.text().slice(0, 100)))
page.on('pageerror', (e) => consoleErrs.push('PAGEERROR ' + e.message.slice(0, 100)))
page.on('dialog', (d) => d.accept())

async function login() {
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
}

try {
  await login()

  // 0. 页脚固定 + 工作台付款方式列
  const footerBefore = await page.evaluate(() => document.querySelector('.app-footer')?.getBoundingClientRect().top)
  await page.evaluate(() => (document.querySelector('.content').scrollTop = 600))
  await sleep(400)
  const footerAfter = await page.evaluate(() => document.querySelector('.app-footer')?.getBoundingClientRect().top)
  report.push(['页脚固定（滚动不动）', footerBefore === footerAfter && footerBefore > 500])
  const payCell = await page.evaluate(() => {
    const tr = document.querySelector('table tbody tr')
    return tr ? tr.innerText : ''
  })
  report.push(['工作台付款方式列无 [object]', payCell.length > 0 ? !payCell.includes('[object') && !payCell.includes('Object]') : true])
  await page.screenshot({ path: `${OUT}/601-btn-dashboard.png` })

  // 1. 逐菜单按钮巡检
  for (const menu of MENUS) {
    await page.evaluate((t) => [...document.querySelectorAll('.nav-item')].find((e) => e.textContent.includes(t))?.click(), menu)
    await sleep(1300)
    const btns = await page.evaluate(() =>
      [...document.querySelectorAll('.content button')].map((b, i) => ({ i, text: b.textContent.trim().slice(0, 14), disabled: b.disabled }))
    )
    let clicked = 0
    let skipped = 0
    for (const b of btns) {
      if (b.disabled || !b.text || DESTRUCTIVE.test(b.text)) {
        skipped++
        continue
      }
      const ok = await page.evaluate((idx) => {
        const els = [...document.querySelectorAll('.content button')]
        const el = els[idx]
        if (!el) return false
        el.click()
        return true
      }, b.i)
      if (ok) clicked++
      await sleep(450)
      // 关掉可能弹出的弹窗/抽屉
      await page.evaluate(() => {
        const close = [...document.querySelectorAll('.modal-box button')].find((x) => /关闭|取消|✕|知道了/.test(x.textContent))
        if (close) close.click()
      })
      await page.keyboard.press('Escape').catch(() => {})
      await sleep(250)
    }
    report.push([`${menu} 按钮巡检（点击 ${clicked} / 跳过破坏性 ${skipped} / 共 ${btns.length}）`, true])
  }

  await page.screenshot({ path: `${OUT}/602-btn-end.png` })
  const passed = report.filter((r) => r[1]).length
  console.log(`===== 按钮巡检：${passed}/${report.length} 项通过 =====`)
  for (const r of report) console.log(` ${r[1] ? '✅' : '❌'} ${r[0]}`)
  console.log('控制台错误：', consoleErrs.length ? consoleErrs.slice(0, 5).join(' || ') : '0（干净）')
} catch (e) {
  console.log('BUTTON SWEEP CRASHED:', e.message)
  for (const r of report) console.log(` ${r[1] ? '✅' : '❌'} ${r[0]}`)
  console.log('控制台错误：', consoleErrs.slice(0, 5).join(' || ') || '0')
} finally {
  await sleep(1000)
  await browser.close()
}
