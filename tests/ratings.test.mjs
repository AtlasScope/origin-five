import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { test } from 'node:test'
import { aliases, codes, hider, sheet, shuffled } from '../research/tools/dossier.mjs'
import { agreement, check, merge, resolve } from '../research/tools/ratings.mjs'

const ids = ['aaa', 'bbb', 'ccc']
const rec = (id) => ({ id, common: `Plant ${id}`, scientific: `${id} species`, otherNames: [], places: [], briefs: { sparkling: {}, smoothie: null, snack: null }, claims: { c1: {}, c2: {} } })
const row = (id, criterion, points, grade, claims = ['c1'], why = 'Kept most of its color for a month in the dark.') => ({ code: codes(ids)[id], criterion, points, grade, why, claims })
const full = (points, grade) => ids.flatMap((id) => ['function', 'stability', 'handling'].map((c) => row(id, c, points, grade)))
const raw = (first, second, third) => ({ date: '2026-12-25', sparkling: { first, second, third }, smoothie: {}, snack: {} })

test('a dossier hides the plant’s names, Latin and places, and keeps the numbers', () => {
  const hide = hider({ id: 'butterfly-pea', common: 'Butterfly pea', scientific: 'Clitoria ternatea L.', otherNames: [{ name: 'Telang, bunga telang' }, { name: 'Cunhã (cunha)' }], places: [{ place: 'Chiang Mai, Thailand', iso3: 'THA' }] })
  const out = hide('Butterfly pea (C. ternatea, or bunga telang) from Chiang Mai kept 84% at pH 3.5. Clitoria lost 2.5 mg. The appease test ran in Thailand.')
  assert.doesNotMatch(out, /butterfly|ternatea|telang|chiang|thailand|clitoria/i); assert.match(out, /84% at pH 3\.5/); assert.match(out, /2\.5 mg/); assert.match(out, /appease/)
})

test('no published dossier gives a plant away by name', () => {
  const dir = new URL('../research/plants/', import.meta.url)
  for (const f of readdirSync(dir).filter((f) => f.endsWith('.json'))) {
    const r = JSON.parse(readFileSync(new URL(f, dir), 'utf8')), hide = hider(r), genus = r.scientific.split(' ')[0], said = JSON.stringify([r.briefs, r.behavior, r.unknowns, Object.values(r.claims).map((c) => [c.quote, c.at, c.note])])
    const plain = said.replace(/"form":"[^"]*"/g, ''), out = hide(plain), shown = Object.values(aliases(r))
    assert.equal(new Set(shown).size, shown.length, `${r.id}: two claims share a label`); for (const k of shown) assert.equal(hide(k), k, `${r.id}: label ${k}`)
    for (const w of [r.common, genus]) assert.doesNotMatch(out, new RegExp(`(?<!\\p{L})${w}(?!\\p{L})`, 'iu'), `${r.id}: ${w}`)
  }
})

test('neutral claim labels turn back into the real ones', () => {
  const r = { ...rec('aaa'), common: 'Lucuma', scientific: 'Lucuma bifera', otherNames: [], places: [], claims: { 'kb-lucuma': {}, x1: {}, plain: {} } }
  assert.deepEqual(aliases(r), { 'kb-lucuma': 'x2', x1: 'x1', plain: 'plain' })
  const out = resolve({ date: 'd', sparkling: { first: [{ code: codes(['aaa']).aaa, claims: ['x2', 'plain'] }] } }, [r]); assert.deepEqual(out.sparkling.first[0].claims, ['kb-lucuma', 'plain'])
})

test('codes stay put and orders repeat for a seed', () => {
  assert.deepEqual(codes(ids), codes([...ids].reverse())); assert.equal(new Set(Object.values(codes(ids))).size, 3)
  const many = Array.from({ length: 24 }, (_, i) => i); assert.deepEqual(shuffled(many, 11), shuffled(many, 11)); assert.notDeepEqual(shuffled(many, 11), shuffled(many, 12)); assert.deepEqual([...shuffled(many, 5)].sort((a, b) => a - b), many)
})

test('agreement counts matches, near misses and splits over what is known', () => {
  const a = agreement([[4, 4], [3, 2], [0, 0], [null, null], [2, null], [1, 3]])
  assert.deepEqual([a.cells, a.exact, a.scored, a.withinOne, a.knownSplit], [6, 3, 4, 3, 1])
  assert.equal(a.table[4][4], 1); assert.equal(a.table[3][2], 1); assert.equal(a.table[5][5], 1); assert.equal(a.table[2][5], 1); assert.equal(a.table.flat().reduce((x, y) => x + y), 6)
  assert.equal(agreement([[0, 0], [2, 2], [4, 4]]).kappa, 1); assert.ok(agreement([[0, 4], [4, 0], [0, 4]]).kappa < 0)
})

test('where two readers match the score stands, where they differ the third decides', () => {
  const second = full(3, 'B'); second[0] = row('aaa', 'function', 2, 'C'); const third = full(3, 'B'); third[0] = row('aaa', 'function', 2, 'C')
  const out = merge(raw(full(3, 'B'), second, third), ids.map(rec))
  assert.deepEqual(out.faults, []); assert.equal(out.open.length, 1); assert.deepEqual(out.cells.aaa.sparkling.function.raters, [3, 2]); assert.equal(out.cells.aaa.sparkling.function.points, 2); assert.equal(out.cells.bbb.sparkling.stability.points, 3)
})

test('the merge refuses a third reader who overrules agreement, unknown claims, bare scores, gaps and unprintable sentences', () => {
  const ok = full(3, 'B'), bad = (i, r) => { const x = full(3, 'B'); x[i] = r; return x }, faults = (a, b, c) => merge(raw(a, b, c), ids.map(rec)).faults.join('\n')
  assert.match(faults(ok, ok, bad(0, row('aaa', 'function', 4, 'A'))), /may not change/)
  assert.match(faults(bad(1, row('aaa', 'stability', 3, 'B', ['zz'])), ok, ok), /unknown claim zz/)
  assert.match(faults(bad(1, row('aaa', 'stability', 3, 'B', [])), ok, ok), /cites nothing/)
  assert.match(faults(bad(1, row('aaa', 'stability', null, 'B')), ok, ok), /grade B with points null/)
  assert.match(faults(ok.slice(1), ok, ok), /no row/)
  assert.match(faults(ok, ok, bad(2, row('aaa', 'handling', 3, 'B', ['c1'], 'P07 dissolves in cold water.'))), /not fit to print/)
  assert.match(faults(ok, ok, bad(2, row('aaa', 'handling', 3, 'B', ['c1'], 'x'.repeat(191)))), /not fit to print/)
})

test('values read off a table picture reach the raters, with the name hidden, and count as evidence', () => {
  const x = { id: 'acerola', common: 'Acerola', scientific: 'Malpighia emarginata', otherNames: [], places: [], forms: [], unknowns: [], behavior: {}, sources: { s: { year: 2023, type: 'patent', read: 'full text' } },
    claims: { c1: { quote: 'the results are shown in Table 2', source: 's', note: 'Read from the table picture: acerola juice kept 92% of its color.' } }, briefs: { sparkling: { job: 'color', form: 'juice', use: { amount: 2, basis: 'per serving', text: '', claims: [] }, stability: { text: 'It kept most of its color.', claims: ['c1'] } } } }
  const code = codes(['acerola']).acerola, page = sheet(x, 'sparkling', code); assert.match(page, /Note: Read from the table picture: \[plant\] juice kept 92% of its color/); assert.doesNotMatch(page, /acerola/i)
  const rows = [['function', 2, 'B'], ['stability', 3, 'B'], ['handling', null, null]].map(([criterion, points, grade]) => ({ code, criterion, points, grade, why: criterion === 'stability' ? 'The maker’s own test kept 92% of the color.' : 'Fine.', claims: points === null ? [] : ['c1'] }))
  assert.deepEqual(check(rows, 'sparkling', [x]), [])
})

test('a reader can check their own rows by code', () => {
  const r = { ...rec('aaa'), briefs: { sparkling: { use: { amount: 0.9 } } }, sources: { s: { year: 2020 } }, claims: { c1: { quote: 'retained 84.2% after 12 weeks', source: 's' } } }, code = codes(['aaa']).aaa
  const good = [['function', 2, 'C', 'At 0.9 g it tints the drink.'], ['stability', 3, 'B', 'Kept 84% of its color after 12 weeks.'], ['handling', null, null, 'Nobody reports how it dissolves.']].map(([criterion, points, grade, why]) => ({ code, criterion, points, grade, why, claims: points === null ? [] : ['c1'] }))
  assert.deepEqual(check(good, 'sparkling', [r]), [])
  const bad = structuredClone(good); bad[1].why = 'Kept 71% of its color.'; bad[0].claims = ['c9']; bad[0].points = null; bad.push({ ...good[0], code: 'P24' })
  const out = check(bad, 'sparkling', [r]).join('\n'); for (const m of [/71 is not in any quote/, /no such claim on this sheet: c9/, /function always gets a number/, /P24 function: this sheet/]) assert.match(out, m)
  assert.match(check(good.slice(1), 'sparkling', [r]).join(), /0 rows, expected 1/)
})
