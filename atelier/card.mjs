#!/usr/bin/env node
// Print the picture that a shared link shows: the live globe, the question and three of the five engravings.
// Usage: npm run build && npx vite preview &  then  node atelier/card.mjs [http://127.0.0.1:4173]
import { createRequire } from 'node:module'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
const { chromium } = createRequire(import.meta.url)('@playwright/test'), ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), base = process.argv[2] ?? 'http://127.0.0.1:4173', out = process.argv[3] ?? join(ROOT, 'public/card.jpg')
const five = JSON.parse(readFileSync(join(ROOT, 'src/data/index.json'), 'utf8')).five.map((f) => f.id), ids = (five.length ? five : ['butterfly-pea', 'finger-lime', 'cacao-pulp']).slice(0, 3)
const AT = [[26, 388, 186], [198, 398, 178], [364, 392, 182]]
const css = `
  nav, .strip, .five, .cabinet, .origin, .switch, footer, .skip { visibility: hidden !important }
  .atlas-say h1 { font-size: 62px !important; line-height: 1.02 !important }
  .shelf li, .shelf a { transform: none !important; contain: none !important }
  ${ids.map((id, i) => `.shelf li[data-flip="${id}"] .plate { visibility: visible !important; position: fixed !important; left: ${AT[i][0]}px !important; top: ${AT[i][1]}px !important; width: ${AT[i][2]}px !important; z-index: 9 }`).join('\n')}`
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const page = await (await browser.newContext({ viewport: { width: 1200, height: 630 }, deviceScaleFactor: 1 })).newPage()
await page.goto(`${base}/#/`); await page.waitForSelector('main h1'); await page.addStyleTag({ content: css })
await page.evaluate(() => { document.querySelector('.atlas-say p').textContent = 'Twenty-four edible plants, ranked on published evidence.' })
await page.waitForTimeout(9000)
await page.screenshot({ path: out, type: 'jpeg', quality: 90 }); await browser.close(); console.log('wrote', out)
