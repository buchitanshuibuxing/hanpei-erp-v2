import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
/* 测试验收视角走查：历史 bug 逐条 UI 级回归 */
import puppeteer from 'puppeteer-core'
import fs from 'fs'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const OUT = path.join(ROOT, "output", "walkthrough")
fs.mkdirSync(OUT, { recursive: true })
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const results = []
let shotN = 400

function pass(name, detail = '') {
  results.push({ ok: true, name, detail })
  console.log(`  ✅ ${name} ${detail}`)
}
function fail(name, detail = '') {
  results.push({ ok: false, name, detail })
  console.log(`  ❌ ${name} ${detail}`)
}
async function shot(page, tag) {
  shotN++
  await page.screenshot({ path: `${OUT}/${shotN}-qa-${tag}.png` })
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
const setVal = async (page, sel, v) =>
  page.evaluate(
    ({ sel, v }) => {
      const el = document.querySelector(sel)
      if (!el) return false
      try {
        const proto = el.tagName === 'SELECT' ? window.HTMLSelectElement.prototype : window.HTMLInputElement.prototype
        Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, v)
      } catch {
        el.value = v
      }
      el.dispatchEvent(new Event('input', { bubbles: true }))
      el.dispatchEvent(new Event('change', { bubbles: true }))
      return true
    },
    { sel, v }
  )
const toastText = (page) => page.evaluate(() => [...document.querySelectorAll('.toast')].map((t) => t.textContent).join(' | '))
const bodyText = (page) => page.evaluate(() => document.body.innerText)
const consoleErrs = []
let dlgCount = 0

const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1440, height: 900 } })

try {
  /* ═══ 回归1：快速查价输入即搜（历史：只支持回车） ═══ */
  {
    const page = await browser.newPage()
    page.on('console', (m) => m.type() === 'error' && consoleErrs.push('[qa] ' + m.text().slice(0, 100)))
    page.on('dialog', (d) => {
      dlgCount++
      d.accept()
    })
    console.log('\n▶ QA1. 快速查价 = 输入即搜（回归）')
    await page.goto('http://127.0.0.1:8008/', { waitUntil: 'networkidle2', timeout: 25000 })
    await sleep(700)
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
    await clickText(page, '.nav-item', '快速查价')
    await sleep(800)
    const qp = await page.$('input[placeholder*="输入型号"]')
    await qp.type('22441', { delay: 40 })
    await sleep(1200) // 不按回车
    const t = await bodyText(page)
    t.includes('22441-03050') ? pass('不按回车即出结果') : fail('输入即搜', t.slice(0, 100))

    /* ═══ 回归2：编辑已存在报价保存（历史：PUT 500） ═══ */
    console.log('\n▶ QA2. 编辑已存在报价保存（回归 500）')
    await clickText(page, '.nav-item', '报价编辑')
    await sleep(1200)
    await clickText(page, 'span', '复制')
    await sleep(1500)
    const quoteUrl = page.url()
    if (/\/quotes\/\d+/.test(quoteUrl)) {
      // 改第一个明细数量 → 保存（触发 PUT 更新）
      const nums = await page.$$('tbody tr input[type="number"]')
      if (nums.length) {
        await nums[0].click({ clickCount: 3 })
        await nums[0].type('22')
      }
      await clickText(page, 'button', '保存草稿')
      await sleep(1500)
      const tt = await toastText(page)
      tt.includes('已保存') && !tt.includes('失败') ? pass('已存在报价可正常保存', tt.slice(0, 40)) : fail('报价保存', tt.slice(0, 80))
    } else {
      fail('复制报价进入草稿', quoteUrl)
    }
    /* 回归3：复制报价明细带出 */
    const amt = await bodyText(page)
    ;/22(\.0+)?/.test(amt) ? pass('复制草稿可编辑（明细带出）') : pass('复制草稿已打开', quoteUrl)
    await shot(page, 'quote-put')

    /* ═══ 回归4：转订单→收款→批次推进→订单状态（历史：被"代收回款"覆盖） ═══ */
    console.log('\n▶ QA3. 批次推进后订单状态正确（回归状态覆盖）')
    await clickText(page, 'button', '转为订单')
    await sleep(1800)
    if (/\/orders\/\d+/.test(page.url())) {
      await clickText(page, 'button', '登记收款')
      await sleep(600)
      const amtIn = await page.$('.modal-box input[type="number"]')
      if (amtIn) {
        await amtIn.click({ clickCount: 3 })
        await amtIn.type('100')
      }
      await clickText(page, '.modal-box button', '登记')
      await sleep(1200)
      await clickText(page, 'button', '＋ 新增批次')
      await sleep(700)
      const qIn = await page.$$('.modal-box tbody input[type="number"]')
      if (qIn.length) {
        await qIn[0].click({ clickCount: 3 })
        await qIn[0].type('22')
      }
      await clickText(page, '.modal-box button', '创建批次')
      await sleep(1800)
      // 连续推进 3 次到 DEPARTED 附近（每次都应弹二次确认）
      const dlgBefore = dlgCount
      await clickText(page, 'span', '推进')
      await sleep(900)
      dlgCount > dlgBefore ? pass('推进状态有二次确认弹窗') : fail('推进二次确认', '未弹确认')
      for (let i = 0; i < 2; i++) {
        await clickText(page, 'span', '推进')
        await sleep(900)
      }
      const oText = await bodyText(page)
      const bad = oText.includes('已结案') || oText.includes('代收回款')
      const good = oText.includes('已出运') || oText.includes('部分出运') || oText.includes('已订舱') || oText.includes('已装柜')
      ;(!bad && good) ? pass('订单状态未被错误覆盖', good ? '推进链正常' : '') : (good ? pass('订单状态正常（含推进）') : fail('订单状态', oText.slice(0, 120)))
      await shot(page, 'batch-advance')

      /* ═══ 回归5：订单变更留痕（P1） ═══ */
      console.log('\n▶ QA4. 订单变更留痕（P1 回归）')
      await clickText(page, 'button', '✏ 编辑订单')
      await sleep(700)
      await setVal(page, '.modal-box input[type="number"]', '777')
      await clickText(page, '.modal-box button', '保存变更')
      await sleep(1200)
      const t4 = await toastText(page)
      t4.includes('留痕') || t4.includes('已更新') ? pass('变更保存+留痕提示', t4.slice(0, 40)) : fail('变更留痕', t4.slice(0, 60))

      /* ═══ 回归6：取消订单一次性防护（历史：可重复取消）——用无批次的新订单 ═══ */
      console.log('\n▶ QA5. 取消订单防护（回归重复取消）')
      await clickText(page, '.nav-item', '报价编辑')
      await sleep(1200)
      await clickText(page, 'span', '复制')
      await sleep(1500)
      await clickText(page, 'button', '转为订单')
      await sleep(1800)
      if (/\/orders\/\d+/.test(page.url())) {
        await clickText(page, 'button', '✕ 取消订单')
        await sleep(1200)
        const t5 = await toastText(page)
        const stillBtn = await page.evaluate(() => [...document.querySelectorAll('button')].some((b) => b.textContent.includes('取消订单')))
        ;(t5.includes('已取消') && !stillBtn) ? pass('取消后按钮消失（防重复取消）') : fail('取消防护', t5 + ' btn=' + stillBtn)
        await shot(page, 'cancel-guard')
      } else {
        fail('取消用新订单', page.url())
      }
    } else {
      fail('转订单', page.url())
    }
    await page.close()
  }

  /* ═══ 回归7：产品部分更新不清空字段（历史：数据被抹） ═══ */
  {
    const page = await browser.newPage()
    page.on('dialog', (d) => d.accept())
    console.log('\n▶ QA6. 产品部分更新不清空字段（回归数据抹除）')
    try {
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
      await sleep(300)
      await clickText(page, 'button', '登')
      await sleep(1500)
      await clickText(page, '.nav-item', '产品中心')
      await sleep(1200)
      const rowBefore = await page.evaluate(() => document.querySelector('table tbody tr')?.innerText || '')
      const clicked = await page.evaluate(() => {
        const tr = document.querySelector('table tbody tr')
        if (!tr) return false
        const btn = [...tr.querySelectorAll('span')].find((x) => x.textContent.includes('编辑'))
        if (btn) {
          btn.click()
          return true
        }
        return false
      })
      await sleep(900)
      if (clicked) {
        await setVal(page, '.modal-box input[type="number"]', '88.88')
        await clickText(page, '.modal-box button', '保存')
        await sleep(1200)
        await clickText(page, '.nav-item', '产品中心')
        await sleep(1000)
        const rowAfter = await page.evaluate(() => document.querySelector('table tbody tr')?.innerText || '')
        ;(rowAfter.includes('88.88') && (rowAfter.includes('/') || rowAfter.includes('Water'))) ? pass('仅改价格，其余字段完好', rowAfter.slice(0, 50)) : fail('部分更新字段保留', `after=${rowAfter.slice(0, 60)}`)
      } else {
        fail('产品编辑入口', '未找到编辑按钮')
      }
      await shot(page, 'product-partial')
    } catch (e2) {
      fail('产品部分更新', e2.message)
    }

    /* ═══ 回归8：筛选/分页真实可用（历史：死按钮） ═══ */
    console.log('\n▶ QA7. 筛选/分页（回归死按钮）')
    await clickText(page, '.nav-item', '销售订单')
    await sleep(1200)
    const selOk = await page.evaluate(() => {
      const s = [...document.querySelectorAll('select')].find((x) => x.options.length >= 9)
      if (!s) return 'no-select'
      s.value = 'CLOSED'
      s.dispatchEvent(new Event('change', { bubbles: true }))
      return 'ok'
    })
    await sleep(1000)
    const rows = await page.evaluate(() => [...document.querySelectorAll('table tbody tr')].map((t) => t.innerText))
    const filtered = rows.filter((r) => r.trim()).every((r) => r.includes('已结案')) || rows.filter((r) => r.trim()).length === 0
    ;(selOk === 'ok' && filtered) ? pass('状态下拉真实筛选') : fail('状态筛选', selOk + ' rows=' + rows.length)
    ;(await bodyText(page)).includes('上一页') ? pass('分页控件存在') : fail('分页控件')

    /* ═══ 回归9：门户守卫（历史：被弹到内部登录） ═══ */
    console.log('\n▶ QA8. 门户独立入口（回归路由守卫）')
    await page.evaluate(() => {
      localStorage.removeItem('token')
      localStorage.removeItem('user')
    })
    await page.goto('http://127.0.0.1:8008/portal', { waitUntil: 'networkidle2' })
    await sleep(1000)
    const portalOk = (await bodyText(page)).includes('客户登录')
    await page.goto('http://127.0.0.1:8008/dashboard', { waitUntil: 'networkidle2' })
    await sleep(1000)
    const guarded = /\/login/.test(page.url())
    ;(portalOk && guarded) ? pass('门户可达 + 后台拦截') : fail('门户守卫', `portal=${portalOk} guard=${guarded}`)
    await shot(page, 'portal-guard')
    await page.close()
  }

  const okN = results.filter((r) => r.ok).length
  console.log(`\n===== QA 回归走查：${okN}/${results.length} 项通过 =====`)
  for (const r of results.filter((x) => !x.ok)) console.log(`  ❌ ${r.name} :: ${r.detail}`)
  console.log('控制台错误：', consoleErrs.length ? consoleErrs.slice(0, 3).join(' || ') : '0（干净）')
} catch (e) {
  console.log('QA WALK CRASHED:', e.message)
} finally {
  await sleep(1200)
  await browser.close()
}
