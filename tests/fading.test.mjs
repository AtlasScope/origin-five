import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { fadingFor } from '../research/tools/compile.mjs'

const read = (p) => JSON.parse(readFileSync(new URL(`../${p}`, import.meta.url), 'utf8')), data = read('research/fading.json'), rec = (id) => read(`research/plants/${id}.json`)
const numbers = (t) => (t.replace(/(\d),(\d{3})/g, '$1$2').match(/\d+(?:\.\d+)?/g) ?? []).map(Number)
const quotes = (r, claims = rec(r.plant).claims) => r.claims.map((c) => (claims[c] ?? data.claims[r.plant][c]).quote).join(' ')

test('every day count in the fading chart is printed in its source or worked out in the open', () => {
  for (const r of data.rows) {
    const there = numbers(quotes(r)), sums = numbers(r.math ?? '')
    for (const d of r.days) assert.ok(there.some((n) => n === d || Math.round(n) === d) || sums.includes(d) || (r.kind === 'less' && /one\s*…?\s*week/.test(quotes(r)) && d === 7) || (r.say && /month/.test(r.say) && [1, 2, 3, 4, 12].some((m) => Math.round(m * 30.42) === d)), `${r.plant}, ${r.medium}: ${d} days has no origin`)
  }
})

test('rates and shares in the chart recompute', () => {
  const half = (k) => Math.round(Math.LN2 / k)
  assert.equal(half(0.0042), 165); assert.equal(half(0.0013), 533)
  assert.equal(Math.round((27 / 49.86) * 100), 54); assert.equal(Math.round((22.97 / 49.86) * 100), 46)
  assert.equal(Math.round((109.87 / 186.37) * 100), 59); assert.equal(Math.round((84.38 / 186.37) * 100), 45)
  assert.equal(Math.round((0.18 / 0.28) * 100), 64); assert.equal(Math.round(((90 - 32) * 5) / 9), 32)
})

test('the chart keeps to its own rule on acidity and temperature', () => {
  for (const r of data.rows) {
    for (const p of numbers(r.pH)) assert.ok(p >= 2.5 && p <= 4, `${r.plant}: pH ${p}`)
    if (r.temp !== 'Room temperature') for (const c of numbers(r.temp)) assert.ok(c >= 20 && c <= 32, `${r.plant}: ${c} °C`)
    if (r.kind === 'longer') assert.ok(r.days[0] >= 28, `${r.plant}: too short to say`)
  }
})

test('a storage test with a lost claim or a muddled span stops the build', () => {
  const plant = rec('jagua'), bad = (change) => () => fadingFor(plant, { ...data, rows: data.rows.map((r) => (r.plant === 'jagua' ? { ...r, ...change } : r)) })
  assert.throws(bad({ claims: ['nobody-said-this'] }), /unknown claim/); assert.throws(bad({ days: [96, 64], kind: 'range' }), /in order/); assert.throws(bad({ days: [5], kind: 'range' }), /needs a kind/)
  assert.equal(fadingFor(rec('kokum'), data), null)
})
