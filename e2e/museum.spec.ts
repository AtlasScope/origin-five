import { expect, test, type Page } from '@playwright/test'
import { readFileSync } from 'node:fs'
import { ROSTER } from '../src/data/roster.ts'

const index = JSON.parse(readFileSync(new URL('../src/data/index.json', import.meta.url), 'utf8')) as { plants: { id: string; cells: Record<string, object | null>; gate: Record<string, { state: string }> }[]; five: { id: string; brief: string }[] }
const IDS = index.plants.map((p) => p.id)

/** Fail on any page error or console error, whichever test it happens in. */
test.beforeEach(async ({ page }) => {
  page.on('pageerror', (e) => { throw e })
  page.on('console', (m) => { if (m.type() === 'error') throw new Error(`console: ${m.text()}`) })
})
const open = async (page: Page, hash: string) => { await page.goto(`/#/${hash}`); await expect(page.locator('main h1').first()).toBeVisible() }
const isTouch = (page: Page) => (page.viewportSize()?.width ?? 0) < 1000
const isDesktop = (page: Page) => (page.viewportSize()?.width ?? 0) >= 1000

test('atlas: the product switch reorders the shelf at once', async ({ page }) => {
  await open(page, '')
  await expect(page.locator('canvas').first()).toBeVisible()
  const first = () => page.locator('.cabinet li').first().innerText(), one = await first()
  // The new order is in the page by the time the tap handler returns. The globe turns afterwards.
  const ms = await page.evaluate(() => {
    const top = () => document.querySelector('.cabinet li')!.textContent, times = [2, 0, 1, 2, 0].map((i) => { const was = top(), t = performance.now(); document.querySelectorAll<HTMLInputElement>('.switch input')[i].click(); return top() === was ? Infinity : performance.now() - t })
    return times.sort((x, y) => x - y)[2]
  })
  test.info().annotations.push({ type: 'product switch', description: `${ms.toFixed(0)} ms, median of five` })
  expect(ms).toBeLessThan(150)
  await page.locator('.switch label').nth(1).click(); await expect.poll(first).not.toBe(one)
})

test('atlas: pins work from the keyboard and open an exhibit', async ({ page }) => {
  await open(page, '')
  const pin = page.locator('.globe .pin[tabindex="0"]'); await pin.focus(); const from = await pin.getAttribute('aria-label')
  await page.keyboard.press('ArrowRight')
  await expect(page.locator('.globe .pin:focus')).not.toHaveAttribute('aria-label', from!)
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/#\/plant\//)
  await expect(page.locator('main h1')).toBeVisible()
})

for (const id of IDS) test(`exhibit ${id}: opens, cuts, cites`, async ({ page }) => {
  await open(page, `plant/${id}`)
  await expect(page.locator('main h1')).toHaveText(ROSTER.find((p) => p.id === id)!.name)
  const knife = page.getByRole('slider').first(); await knife.focus(); await page.keyboard.press('End'); await expect(knife).toHaveValue('100')
  const cite = page.locator('button.cite').first(); await cite.click()
  const sheet = page.locator('dialog.sheet[open]'); await expect(sheet.locator('blockquote').first()).not.toBeEmpty()
  await expect(sheet.locator('a').first()).toHaveAttribute('href', /^https:\/\//)
  await page.keyboard.press('Escape'); await expect(sheet).toHaveCount(0); await expect(cite).toBeFocused()
  // Open every folded list. One missing number in a record once blanked the whole museum from here.
  const folded = page.locator('main button[aria-expanded=false]')
  for (let n = await folded.count(); n > 0; n--) await folded.first().click()
  await expect(folded).toHaveCount(0); await expect(page.locator('main h1')).toHaveText(ROSTER.find((p) => p.id === id)!.name)
  expect((await page.locator('.range-num .data').allInnerTexts()).filter((s) => /^(other|undefined|null)\b/.test(s))).toEqual([])
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0)
})

test('bench: the dose moves by keyboard and the numbers follow', async ({ page }) => {
  await open(page, 'plant/baobab')
  const bench = page.locator('.bench'); await bench.scrollIntoViewIfNeeded()
  const dose = bench.getByRole('slider'), before = await bench.innerText(); await dose.focus()
  for (let i = 0; i < 6; i++) await page.keyboard.press('ArrowRight')
  await expect.poll(async () => bench.innerText()).not.toBe(before)
})

test('acidity: the slider separates measured colors from drawn ones', async ({ page }) => {
  await open(page, 'plant/butterfly-pea')
  const acid = page.locator('.acid'); await acid.scrollIntoViewIfNeeded(); const s = acid.getByRole('slider').first(); await s.focus(); await page.keyboard.press('Home')
  const low = await acid.innerText(); await page.keyboard.press('End'); await expect.poll(() => acid.innerText()).not.toBe(low)
  await expect(acid).toContainText('Photographed, 14 tubes'); await expect(acid).toContainText('Drawn by us'); await expect(acid).toContainText('Nothing here predicts how long')
})

test('ranking: priorities change by keyboard, reach zero, and survive a shared link', async ({ page, context }) => {
  await open(page, 'ranking')
  if (!isDesktop(page)) await page.getByRole('button', { name: 'Change priorities' }).click()
  const all = page.locator('.priorities input[type=range]'); await expect(all).toHaveCount(7)
  await all.nth(0).focus(); await page.keyboard.press('Home'); await expect(all.nth(0)).toHaveValue('0')
  await all.nth(4).focus(); await page.keyboard.press('End'); await expect(all.nth(4)).toHaveValue('10')
  const order = await page.locator('.rows ol .row-name').allInnerTexts(), link = page.url(); expect(link).toMatch(/w=/)
  const other = await (await context.browser()!.newContext({ viewport: page.viewportSize()! })).newPage(); await other.goto(link)
  await expect(other.locator('.rows ol .row-name').first()).toBeVisible(); await expect.poll(async () => (await other.locator('.rows ol .row-name').allInnerTexts()).map((t) => t.split('\n')[0])).toEqual(order.map((t) => t.split('\n')[0]))
  for (let i = 0; i < 7; i++) { await all.nth(i).focus(); await page.keyboard.press('Home') }
  await expect(page.locator('main h1')).toBeVisible(); expect(await page.locator('main').innerText()).not.toMatch(/NaN|Infinity|undefined/)
})

test('ranking: held plants are listed apart and never numbered', async ({ page }) => {
  await open(page, 'ranking'); const held = index.plants.filter((p) => p.cells.sparkling && p.gate.sparkling.state !== 'open').length
  await expect(page.locator('.held li')).toHaveCount(held)
  await expect(page.locator('.rows ol > li')).toHaveCount(index.plants.filter((p) => p.cells.sparkling && p.gate.sparkling.state === 'open').length)
})

test('blind draft: names stay hidden until the pick, then a friend can take the same challenge', async ({ page, context }) => {
  await open(page, 'draft')
  const names = ROSTER.flatMap((p) => [p.name, p.latin.split(' ').slice(0, 2).join(' ')]), html = await page.locator('main').innerHTML()
  for (const n of names) expect(html.toLowerCase(), `${n} leaked`).not.toContain(n.toLowerCase())
  await expect(page.locator('.board input[type=radio]')).toHaveCount(5)
  await page.locator('.board label').nth(1).click(); await page.getByRole('button', { name: /^Back plant B/ }).click()
  await expect(page.locator('main h1')).toContainText('Now make it'); await page.locator('.board label').nth(3).click(); await page.getByRole('button', { name: /Switch to D/ }).click()
  await expect(page.locator('main h1')).toContainText('You backed'); await expect(page.locator('.shift')).toContainText('What moved')
  // The cards turn over as they appear. Each print still has to match the screen's own sharpness.
  await expect.poll(() => page.locator('.shown canvas').evaluateAll((all) => all.map((c) => (c as HTMLCanvasElement).width / ((c as HTMLCanvasElement).offsetWidth * Math.min(3, devicePixelRatio))).every((k) => k > 0.97)), { timeout: 30_000 }).toBe(true)
  const link = page.url(); expect(link).toMatch(/c=/)
  const friend = await (await context.browser()!.newContext({ viewport: page.viewportSize()! })).newPage(); await friend.goto(link)
  await expect(friend.locator('header p').first()).toContainText('A friend dealt you these five')
  const mine = await page.locator('.shown b').allInnerTexts(); await friend.locator('.board label').nth(0).click(); await friend.getByRole('button', { name: /^Back plant A/ }).click(); await friend.locator('.board label').nth(0).click(); await friend.getByRole('button', { name: /Stay with A/ }).click()
  expect(await friend.locator('.shown b').allInnerTexts()).toEqual(mine); await expect(friend.locator('.friend')).toContainText('Your friend backed')
})

test('pilot briefs: each of the five prints on one page, saves a sheet and shares its priorities', async ({ page }) => {
  for (const f of index.five) {
    await open(page, `pilot/${f.brief}/${f.id}`); await expect(page.locator('.pi-ask p')).not.toBeEmpty(); await expect(page.locator('.pi-src li').first()).toBeAttached()
    const pdf = (await page.pdf({ format: 'Letter' })).toString('latin1'); expect((pdf.match(/\/Type\s*\/Page[^s]/g) ?? []).length, `${f.id} pages`).toBe(1)
  }
  const [file] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: /CSV|spreadsheet/i }).click()])
  const csv = readFileSync(await file.path(), 'utf8'); expect(csv).toContain('Pilot question'); expect(csv).toContain('https://'); expect(csv.split('\n').length).toBeGreaterThan(18)
})

test('every brief, however long, prints on one sheet at full width', async ({ page }) => {
  test.skip(!isDesktop(page), 'paper is the same size from every device'); test.setTimeout(240_000)
  const wide = Math.round(((215.9 - 26) * 96) / 25.4), pairs = index.plants.flatMap((p) => Object.keys(p.cells).filter((b) => p.cells[b]).map((b) => [b, p.id]))
  expect(pairs.length).toBeGreaterThan(60)
  for (const [brief, id] of pairs) {
    await open(page, `pilot/${brief}/${id}`); await expect(page.locator('.pi-src li').first()).toBeAttached()
    for (const format of ['Letter', 'A4']) expect(((await page.pdf({ format })).toString('latin1').match(/\/Type\s*\/Page[^s]/g) ?? []).length, `${id}, ${brief}, ${format}`).toBe(1)
    // Anything wider than the paper makes a browser shrink the whole sheet to fit it.
    await page.emulateMedia({ media: 'print' }); await page.setViewportSize({ width: wide, height: 973 })
    expect(await page.evaluate(() => document.documentElement.scrollWidth), `${id}, ${brief}`).toBeLessThanOrEqual(wide)
    await page.emulateMedia({ media: null }); await page.setViewportSize({ width: 1440, height: 900 })
  }
})

test('going back returns to the same place, and every room has its own title', async ({ page }) => {
  await open(page, ''); await expect(page).toHaveTitle('Origin Five')
  const card = page.locator('.cabinet li a').nth(9); await card.scrollIntoViewIfNeeded(); await page.mouse.wheel(0, 120); await page.waitForTimeout(300)
  const name = await card.locator('h3').innerText(); await page.evaluate(() => addEventListener('click', () => { document.documentElement.dataset.y = String(scrollY) }, { capture: true, once: true }))
  await card.click(); const y = Number(await page.locator('html').getAttribute('data-y')); expect(y).toBeGreaterThan(400)
  await expect(page).toHaveTitle(`${name} | Origin Five`); await expect.poll(() => page.evaluate(() => scrollY)).toBe(0)
  await page.goBack(); await expect(page).toHaveTitle('Origin Five')
  await expect.poll(async () => Math.abs((await page.evaluate(() => scrollY)) - y)).toBeLessThan(4)
  await page.goForward(); await expect(page.locator('main h1')).toHaveText(name)
})

test('sharing hands over a link with the product and the priorities in it', async ({ page, context }) => {
  // Phones get the share sheet. Everything else gets the link on the clipboard.
  await page.addInitScript(() => { Object.assign(navigator, { share: (d: { url: string }) => { (window as unknown as { sent: string }).sent = d.url; return Promise.resolve() } }) })
  if (!isTouch(page)) await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await open(page, 'ranking?b=smoothie&u=aside'); await expect(page).toHaveURL(/b=smoothie/)
  await page.getByRole('button', { name: 'Share this ranking' }).click()
  const url = isTouch(page) ? await page.evaluate(() => (window as unknown as { sent: string }).sent) : (await expect(page.getByRole('status')).toHaveText('Link copied'), await page.evaluate(() => navigator.clipboard.readText()))
  expect(url).toContain('b=smoothie'); expect(url).toContain('u=aside')
})

for (const w of [320, 360, 430, 768, 1024]) test(`no page scrolls sideways at ${w} pixels`, async ({ page }, info) => {
  test.skip(info.project.name !== 'phone', 'width is set here, so one project is enough')
  await page.setViewportSize({ width: w, height: 800 })
  for (const h of ['', 'plant/butterfly-pea', 'ranking', 'draft', `pilot/${index.five[0].brief}/${index.five[0].id}`, 'method']) { await open(page, h); expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), h || 'atlas').toBeLessThanOrEqual(0) }
})

test('without WebGL every plant is still drawn and reachable', async ({ page }) => {
  await page.addInitScript(() => { for (const C of [HTMLCanvasElement, OffscreenCanvas] as unknown as { prototype: { getContext: (...a: unknown[]) => unknown } }[]) { const g = C.prototype.getContext; C.prototype.getContext = function (t: unknown, ...a: unknown[]) { return /webgl/.test(String(t)) ? null : g.call(this, t, ...a) } } })
  await open(page, ''); await expect(page.locator('.globe[data-ready] canvas')).toBeVisible()
  await open(page, 'plant/butterfly-pea'); await expect(page.locator('.flat').first()).toBeAttached()
})

test('a room or a record that never arrives says so and leaves the way out open', async ({ page }) => {
  page.removeAllListeners('pageerror'); page.removeAllListeners('console') // the errors are the point here
  const room = /assets\/Ranking-[^/]*\.js/, record = /assets\/baobab-[^/]*\.js/, nav = (name: string) => page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name }).click(), h1 = page.locator('main h1')
  await page.route(room, (r) => r.abort()); await page.route(record, (r) => r.abort())
  await open(page, ''); await nav('Ranking'); await expect(h1).toHaveText('This room did not open')
  await nav('Atlas'); await expect(page.locator('.cabinet li').first()).toBeVisible()
  await open(page, 'pilot/smoothie/baobab'); await expect(page.locator('main')).toContainText('This brief did not load')
  await open(page, 'plant/baobab'); await expect(page.locator('main')).toContainText('This record did not load')
  await page.unroute(record); await page.getByRole('button', { name: 'Try again' }).click(); await expect(page.locator('.hook')).toBeVisible()
  // One lost part leaves the rest of its page standing.
  await page.route(/assets\/Acid-[^/]*\.js/, (r) => r.abort()); await open(page, 'plant/butterfly-pea')
  await expect(page.locator('main')).toContainText('The acidity test did not load'); await expect(page.getByRole('heading', { name: 'How it behaves' })).toBeVisible(); await expect(h1).toHaveText('Butterfly pea')
})

test('unknown addresses and broken links fail softly', async ({ page }) => {
  for (const h of ['nowhere', '%E0%A4%A', 'plant/%', 'plant/unicorn-root', 'pilot/sparkling/unicorn-root', 'draft?c=%%%', 'ranking?w=zzz&e=Q']) { await page.goto(`/#/${h}`); await page.reload(); await expect(page.locator('main h1').first()).toBeVisible() }
})
