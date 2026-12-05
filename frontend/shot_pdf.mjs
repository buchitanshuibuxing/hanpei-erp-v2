import path from 'node:path'
import { fileURLToPath } from 'node:url'
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
import puppeteer from 'puppeteer-core'

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe'
const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const browser = await puppeteer.launch({ executablePath: EDGE, headless: false, defaultViewport: { width: 1280, height: 1000 } })
const page = await browser.newPage()
await page.goto('file:///' + path.join(ROOT, "output", "arabic_test.pdf").replace(/\\/g, '/'), { waitUntil: 'domcontentloaded', timeout: 25000 }).catch(() => {})
await sleep(6000)
await page.screenshot({ path: path.join(ROOT, "output", "arabic_test_view.png") })
await browser.close()
console.log('screenshot saved')
