import test from 'node:test'
import assert from 'node:assert/strict'
import { best, gateFor, mapFaults, mapFor } from '../research/tools/compile.mjs'

const claim = { source: 's', quote: 'a quote', at: 'Table 1', level: 'composition' }
const row = (id, min, max, typical = null, unit = 'mg/100 g', basis = 'as sold', nutrient = 'vitaminC') => ({ id, nutrient, what: id, form: 'powder', unit, basis, min, max, typical, claims: ['c'] })
const rec = (measurements, human = [], amount = 10) => ({ id: 'x', forms: [{ id: 'powder', label: 'Powder' }, { id: 'juice', label: 'Juice' }], claims: { c: claim, t1: claim, t2: claim }, sources: { s: { read: 'full text' } }, measurements, human, regulatory: [], briefs: { sparkling: null, smoothie: { form: 'powder', use: { amount, basis: 'trial dose' } }, snack: null } })
const look = { hex: '#aabbcc', word: 'Pale', basis: 'drawn', text: 'Ours.', claims: [] }
const map = (measures, trials = []) => ({ id: 'x', trials, measures, supplyGrade: 'C', supplyWhy: 'A journal.', briefs: { smoothie: { marks: [], look } } })
const top = (r, m) => best(r, 'smoothie', mapFor(r, 'smoothie', m))[0]

test('delivery takes the weakest lot of every mapped study', () => {
  const one = rec([row('poor', 20, 60)]), two = rec([row('poor', 20, 60), row('rich', 400, 900)])
  assert.equal(top(one, map({ poor: 'powder' })).low, 20)
  const both = top(two, map({ poor: 'powder', rich: 'powder' }))
  assert.equal(both.low, 20); assert.equal(both.high, 900)
  assert.equal(both.lowDV, top(one, map({ poor: 'powder' })).lowDV, 'a flattering study cannot raise the score')
})
test('a row measured in another form never counts', () => {
  const r = rec([row('raw', 500, 900), row('dried', 20, 60)])
  assert.equal(top(r, map({ raw: 'other', dried: 'powder' })).low, 20)
  assert.equal(top(r, map({ raw: 'juice', dried: 'powder' })).low, 20)
})
test('an average with no range is flagged, because it hides the weak lots', () => {
  assert.equal(top(rec([row('mean', null, null, 50)]), map({ mean: 'powder' })).mean, true)
  assert.equal(top(rec([row('mean', null, null, 50), row('range', 20, 60)]), map({ mean: 'powder', range: 'powder' })).mean, false)
})
test('values per volume and on dry weight need a stated conversion', () => {
  const juice = rec([row('j', 10, 20, null, 'mg/100 mL')]), dry = rec([row('d', 100, 100, null, 'mg/100 g', 'dry')])
  assert.match(mapFaults(juice, map({ j: 'powder' })).join(), /density/)
  assert.match(mapFaults(dry, map({ d: 'powder' })).join(), /moisture/)
  assert.equal(top(juice, map({ j: { form: 'powder', density: 1.25 } })).low, 8)
  assert.equal(top(dry, map({ d: { form: 'powder', moisture: 80 } })).low, 20)
})
test('an unmapped nutrient row or human study stops the build', () => {
  const h = { claims: ['t1'], text: 'A trial in people.', controlled: true, result: 'favorable' }
  assert.match(mapFaults(rec([row('a', 1, 2)]), map({})).join(), /not mapped: a/)
  assert.throws(() => mapFor(rec([], [h]), 'smoothie', map({})), /human study not mapped/)
})
test('only repeated-dose controlled trials of the same form count in full', () => {
  const h = (c, result = 'favorable', controlled = true) => ({ claims: [c], text: 'A trial in people.', controlled, result }), t = (claim, form, kind, grams = 20) => ({ claim, form, kind, grams, why: 'Because.' })
  const count = (hs, ts, amount) => { const r = rec([], hs, amount); return mapFor(r, 'smoothie', map({}, ts)).human }
  assert.deepEqual(count([h('t1')], [t('t1', 'powder', 'repeated')], 10), { sameForm: 1, sameFavorable: 1, relatedForm: 0, relatedFavorable: 0, other: 0, fits: true, searched: true, claims: ['t1'] })
  assert.equal(count([h('t1')], [t('t1', 'powder', 'repeated')], 9).fits, false, '20 g does not fit in two servings of 9 g')
  assert.equal(count([h('t1')], [t('t1', 'powder', 'acute')]).other, 1)
  assert.equal(count([h('t1')], [t('t1', 'other', 'repeated')]).relatedForm, 1)
  assert.equal(count([h('t1', 'favorable', false)], [t('t1', 'powder', 'repeated')]).other, 1)
})
test('the food-use gate reads the row for the same form first', () => {
  const r = rec([]); r.regulatory = [{ market: 'US', briefs: ['smoothie'], form: 'juice', status: 'listed', cite: 'A' }, { market: 'US', briefs: ['smoothie'], form: 'powder', status: 'crop-only', cite: 'B' }]
  assert.equal(gateFor(r, 'smoothie').state, 'held'); assert.equal(gateFor(r, 'smoothie').cite, 'B')
  r.regulatory.push({ market: 'US', briefs: ['smoothie'], form: 'powder', status: 'not-permitted', cite: 'C' })
  assert.equal(gateFor(r, 'smoothie').state, 'closed', 'a refusal beats everything')
  assert.equal(gateFor(rec([]), 'smoothie').status, 'none-found')
})
