import { test } from 'node:test'
import assert from 'node:assert/strict'
import { CRITERIA, DEFAULTS, DEFAULT_WEIGHTS } from '../src/engine/types.ts'
import { moves, rank, score } from '../src/engine/rank.ts'
import { mulberry32, originFive, robustness } from '../src/engine/robust.ts'
import { delivery, gate, human, openField, supply } from '../src/engine/criteria.ts'
import { dryToWet, gramsFor, mass, per100g, percentDV } from '../src/engine/units.ts'
import { decodeChallenge, decodeSettings, decodeWeights, encodeChallenge, encodeSettings, encodeWeights } from '../src/engine/share.ts'
import { toCSV } from '../src/engine/csv.ts'

const cells = (points, grade = 'A') => Object.fromEntries(CRITERIA.map((c, i) => [c, { points: Array.isArray(points) ? points[i] : points, grade: Array.isArray(grade) ? grade[i] : grade }]))
const plant = (id, points, o = {}) => ({ id, name: o.name ?? id, benchmark: !!o.benchmark, cells: { sparkling: cells(points, o.grade), smoothie: cells(o.smoothie ?? points, o.grade), snack: o.snack === null ? null : cells(o.snack ?? points, o.grade) },
  gate: Object.fromEntries(['sparkling', 'smoothie', 'snack'].map((b) => [b, gate(o.status ?? 'listed', 'test')])) })
const with_ = (o) => ({ ...DEFAULTS, ...o })
const only = (...ids) => Object.fromEntries(CRITERIA.map((c) => [c, ids.includes(c) ? 1 : 0]))
const near = (a, b, e = 1e-9) => assert.ok(Math.abs(a - b) < e, `${a} is not ${b}`)

test('four points everywhere is 100, none is 0, and weights scale out', () => {
  near(score(cells(4), DEFAULTS).score, 100); near(score(cells(0), DEFAULTS).score, 0); near(score(cells(2), DEFAULTS).score, 50)
  const doubled = Object.fromEntries(CRITERIA.map((c) => [c, DEFAULT_WEIGHTS[c] * 2]))
  near(score(cells([4, 1, 0, 2, 3, 1, 2]), DEFAULTS).score, score(cells([4, 1, 0, 2, 3, 1, 2]), with_({ weights: doubled })).score)
})
test('score parts add up to the score', () => { const s = score(cells([4, 1, null, 2, 3, 1, 2.4]), DEFAULTS); near(s.parts.reduce((t, p) => t + p.share, 0), s.score) })

test('missing data: an unknown earns nothing, or leaves the sum with its weight', () => {
  const c = cells([4, null, 4, 4, 4, 4, 4])
  near(score(c, DEFAULTS).score, 100 * (17 / 20)); assert.equal(score(c, DEFAULTS).unknown, 1); near(score(c, with_({ unknown: 'aside' })).score, 100)
  const none = cells(null, null); near(score(none, DEFAULTS).score, 0); near(score(none, with_({ unknown: 'aside' })).score, 0); assert.equal(score(none, DEFAULTS).unknown, 7)
})
test('switching off weak evidence turns it into an unknown and never raises the default score', () => {
  const c = cells([4, 4, 4, 4, 4, 4, 4], ['A', 'D', 'C', 'B', 'B', 'D', 'A'])
  const [d, cc, b, a] = ['D', 'C', 'B', 'A'].map((floor) => score(c, with_({ floor })))
  assert.deepEqual([d.unknown, cc.unknown, b.unknown, a.unknown], [0, 2, 3, 5]); assert.ok(d.score > cc.score && cc.score > b.score && b.score > a.score)
  assert.ok(cc.parts.find((p) => p.id === 'stability').off)
})
test('zero weights', () => {
  const zero = with_({ weights: only() }); near(score(cells(4), zero).score, 0)
  const r = rank([plant('b', 1), plant('a', 4)], 'sparkling', zero); assert.deepEqual(r.map((x) => x.score), [0, 0]); assert.deepEqual(r.map((x) => x.id), ['a', 'b'])
  near(score(cells([0, 0, 0, 0, 0, 0, 4]), with_({ weights: only('open') })).score, 100)
  assert.throws(() => rank([], 'snack', with_({ weights: { ...DEFAULT_WEIGHTS, open: -1 } })), RangeError); assert.throws(() => rank([], 'snack', with_({ weights: { ...DEFAULT_WEIGHTS, open: NaN } })), RangeError)
})
test('ties break on fewer unknowns, then stronger evidence, then the name, whatever the input order', () => {
  const w = with_({ weights: only('function') })
  const a = plant('late', [4, 1, 1, 1, 1, 1, 1], { name: 'Zed' }), b = plant('gap', [4, null, 1, 1, 1, 1, 1], { name: 'Abe' }), c = plant('weak', [4, 1, 1, 1, 1, 1, 1], { name: 'Bee', grade: ['A', 'D', 'A', 'A', 'A', 'A', 'A'] }), d = plant('early', [4, 1, 1, 1, 1, 1, 1], { name: 'Cat' })
  for (const list of [[a, b, c, d], [d, c, b, a], [b, d, a, c]]) assert.deepEqual(rank(list, 'sparkling', w).map((r) => r.id), ['early', 'late', 'weak', 'gap'])
})
test('a held plant keeps its score, shows the place it would take, and takes no place from others', () => {
  const r = rank([plant('one', 4), plant('held', 3, { status: 'crop-only' }), plant('two', 2), plant('no', 1, { status: 'not-permitted' })], 'smoothie', DEFAULTS)
  assert.deepEqual(r.map((x) => [x.id, x.rank, x.open]), [['one', 1, true], ['held', 2, false], ['two', 2, true], ['no', 3, false]])
})
test('a plant with no sensible use in a brief is left out of it', () => assert.equal(rank([plant('x', 2, { snack: null }), plant('y', 1)], 'snack', DEFAULTS).length, 1))
test('moves report places gained and lost', () => {
  const p = [plant('a', 4, { smoothie: 1 }), plant('b', 3, { smoothie: 3 }), plant('c', 2, { smoothie: 4 })]
  assert.deepEqual([...moves(rank(p, 'sparkling', DEFAULTS), rank(p, 'smoothie', DEFAULTS))], [['c', 2], ['b', 0], ['a', -2]])
})

test('robustness is reproducible, adds up to five places, and ignores held plants', () => {
  const p = Array.from({ length: 9 }, (_, i) => plant('p' + i, CRITERIA.map((_, j) => ((i * 7 + j * 5) % 9) / 2), { status: i === 8 ? 'withdrawn' : 'listed' }))
  const a = robustness(p, 'sparkling', DEFAULTS, 'any', 4000), b = robustness(p, 'sparkling', DEFAULTS, 'any', 4000)
  assert.deepEqual(a, b); near(a.reduce((t, r) => t + r.top, 0), 5); near(a.reduce((t, r) => t + r.first, 0), 1); assert.ok(!a.some((r) => r.id === 'p8'))
})
test('a plant that dominates wins every weighting, a dominated one wins none', () => {
  const p = [plant('best', 4), ...['b', 'c', 'd', 'e', 'f'].map((x) => plant(x, 3)), plant('worst', 1)], r = robustness(p, 'snack', DEFAULTS, 'any', 2000)
  assert.equal(r.find((x) => x.id === 'best').first, 1); assert.equal(r.find((x) => x.id === 'worst').top, 0); assert.equal(r.find((x) => x.id === 'worst').central, null)
})
test('robustness agrees with the ranking when priorities barely matter', () => {
  const p = Array.from({ length: 8 }, (_, i) => plant('q' + i, 4 - i * 0.5)), order = rank(p, 'sparkling', DEFAULTS).slice(0, 5).map((r) => r.id)
  assert.deepEqual(robustness(p, 'sparkling', DEFAULTS, 'near', 500).filter((r) => r.top === 1).map((r) => r.id), order)
})
test('the five: one per brief first, one place per plant, no benchmarks, no held plants', () => {
  const lone = (id, brief, v, o = {}) => plant(id, brief === 'sparkling' ? v : 0, { ...o, smoothie: brief === 'smoothie' ? v : 0, snack: brief === 'snack' ? v : 0 })
  const p = [...['s1', 's2', 's3', 's4', 's5', 's6'].map((x, i) => lone(x, 'sparkling', 4 - i * 0.1)), lone('m1', 'smoothie', 2), lone('n1', 'snack', 1), lone('inc', 'snack', 4, { benchmark: true }), lone('held', 'snack', 4, { status: 'crop-only' })]
  const five = originFive(p, DEFAULTS, ['sparkling', 'smoothie', 'snack']); assert.equal(five.length, 5); assert.equal(new Set(five.map((x) => x.id)).size, 5)
  assert.deepEqual(new Set(five.map((x) => x.brief)), new Set(['sparkling', 'smoothie', 'snack'])); assert.ok(!five.some((x) => x.id === 'inc' || x.id === 'held'))
})
test('seeded generator is stable', () => { const r = mulberry32(5); assert.deepEqual([r(), r()].map((x) => x.toFixed(6)), ['0.689775', '0.772743']) })

test('unit conversions', () => {
  assert.equal(mass(1, 'g', 'mg'), 1000); near(mass(250, 'µg', 'mg'), 0.25); assert.throws(() => mass(1, 'oz', 'g'), RangeError)
  for (const [v, u] of [[1.2, '%'], [1.2, 'g/100 g'], [1200, 'mg/100 g'], [1.2e6, 'µg/100 g'], [12, 'mg/g'], [12, 'g/kg'], [12000, 'µg/g'], [12000, 'mg/kg'], [12000, 'ppm']]) near(per100g(v, u), 1.2)
  assert.throws(() => per100g(5, 'pH'), RangeError)
  near(percentDV('vitaminC', 90, 'mg/100 g', 100), 100); near(percentDV('vitaminC', 9, 'mg/g', 5), 50); near(percentDV('vitaminK', 120, 'µg/100 g', 100), 100); near(percentDV('fiber', 44, 'g/100 g', 5), (2.2 / 28) * 100)
  near(gramsFor('vitaminC', 300, 'mg/100 g', 20), 6); assert.equal(gramsFor('iron', 0, 'mg/100 g', 10), Infinity)
  near(dryToWet(10, 90), 1); assert.throws(() => dryToWet(10, 100), RangeError)
})
test('computed criteria follow the published cut-offs', () => {
  assert.deepEqual([20, 19.99, 10, 5, 1, 0.99].map((x) => delivery(x, 'B', 'notified use').points), [4, 3, 3, 2, 1, 0]); assert.equal(delivery(null, 'B', 'notified use').points, null); assert.equal(delivery(30, 'B', 'unknown').points, null)
  assert.equal(delivery(30, 'B', 'notified use').grade, 'B'); assert.equal(delivery(30, 'A', 'working assumption').grade, 'C')
  const h = (o) => human({ sameForm: 0, sameFavorable: 0, relatedForm: 0, relatedFavorable: 0, other: 0, fits: null, searched: true, ...o })
  assert.equal(h({ searched: false }).points, null); assert.equal(h({}).points, 0); assert.equal(h({ other: 2 }).points, 1); assert.equal(h({ relatedForm: 3, relatedFavorable: 3 }).points, 1); assert.equal(h({ sameForm: 4, sameFavorable: 0 }).points, 1)
  assert.equal(h({ sameForm: 1, sameFavorable: 1, fits: true }).points, 2); assert.equal(h({ sameForm: 2, sameFavorable: 2, fits: true }).points, 3); assert.equal(h({ sameForm: 5, sameFavorable: 4, fits: true }).points, 4)
  assert.equal(h({ sameForm: 5, sameFavorable: 4, fits: false }).points, 2); assert.equal(h({ sameForm: 6, sameFavorable: 3, fits: true }).points, 2)
  const f = (o) => supply({ harvest: 'cultivated', countries: 1, tonnes: null, usGrown: false, commercial: true, scarcity: false, ...o }, 'B').points
  assert.equal(f({ commercial: false }), 0); assert.equal(f({ harvest: 'wild', countries: 9, tonnes: 1e6 }), 1); assert.equal(f({ scarcity: true }), 1); assert.equal(f({}), 2); assert.equal(f({ countries: 2 }), 3); assert.equal(f({ tonnes: 1000 }), 3); assert.equal(f({ countries: 3, tonnes: 10000 }), 4); assert.equal(f({ usGrown: true, tonnes: 20000 }), 4); assert.equal(f({ harvest: 'unknown', commercial: null }), null)
  assert.equal(openField(0).points, 4); assert.equal(openField(999).points, 0); assert.equal(openField(5000).points, 0); near(openField(9).points, 8 / 3); assert.equal(openField(NaN).points, null)
})

const roster = Array.from({ length: 40 }, (_, i) => 'plant-' + i)
test('settings survive a round trip through the URL', () => {
  const s = { weights: { function: 10, stability: 0, handling: 3, delivery: 9, human: 1, supply: 7, open: 2 }, floor: 'B', unknown: 'aside' }
  assert.deepEqual(decodeSettings(new URLSearchParams(encodeSettings(s))), s); assert.deepEqual(encodeSettings(DEFAULTS), {}); assert.deepEqual(decodeSettings(new URLSearchParams('w=zz&e=Q&u=1')), DEFAULTS)
  assert.equal(decodeWeights('12345'), null); assert.equal(decodeWeights('b000000'), null); assert.equal(encodeWeights(s.weights), 'a039172')
})
test('challenge link round trip, with and without picks', () => {
  const base = { brief: 'smoothie', cards: ['plant-39', 'plant-0', 'plant-12', 'plant-36', 'plant-5'], settings: { weights: DEFAULT_WEIGHTS, floor: 'C', unknown: 'zero' }, pick: null, second: null }
  assert.deepEqual(decodeChallenge(encodeChallenge(base, roster), roster), base)
  const full = { ...base, pick: 'plant-12', second: { brief: 'snack', pick: 'plant-39' } }; assert.deepEqual(decodeChallenge(encodeChallenge(full, roster), roster), full)
})
test('damaged, foreign or invalid challenge links are refused', () => {
  const code = encodeChallenge({ brief: 'snack', cards: roster.slice(0, 5), settings: DEFAULTS, pick: 'plant-1', second: null }, roster)
  for (const bad of [null, '', 'x', code.slice(1), code + '0', code.replace(/.$/, (c) => (c === '0' ? '1' : '0')), '2' + code.slice(1)]) assert.equal(decodeChallenge(bad, roster), null)
  assert.equal(decodeChallenge(code, []), null)
  assert.throws(() => encodeChallenge({ brief: 'snack', cards: ['a'], settings: DEFAULTS, pick: null, second: null }, roster), RangeError)
  assert.throws(() => encodeChallenge({ brief: 'snack', cards: roster.slice(0, 5), settings: DEFAULTS, pick: 'plant-9', second: null }, roster), RangeError)
})
test('CSV quotes what needs it and disarms formulas', () => {
  assert.equal(toCSV([['a,b', 'say "hi"', 1.5, null, '=SUM(A1)', -2]]), '\uFEFF"a,b","say ""hi""",1.5,,\'=SUM(A1),-2\r\n')
})
