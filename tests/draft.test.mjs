import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { ROSTER } from '../src/data/roster.ts'
import { dealFive, placeFive } from '../src/engine/draft.ts'

const { plants } = JSON.parse(readFileSync(new URL('../src/data/index.json', import.meta.url), 'utf8'))
const rows = (open, held) => [...Array.from({ length: open }, (_, i) => ({ id: `o${i}`, open: true })), ...Array.from({ length: held }, (_, i) => ({ id: `h${i}`, open: false }))]
const random = (s) => () => ((s = (s * 1103515245 + 12345) % 2147483648) / 2147483648)

test('no hint in the blind draft names its own plant', () => {
  for (const p of plants) {
    const r = ROSTER.find((x) => x.id === p.id), own = [r.name, ...r.latin.split(' ').slice(0, 2)].map((s) => s.toLowerCase())
    for (const [brief, use] of Object.entries(p.use)) for (const name of own) assert.ok(!(use?.job ?? '').toLowerCase().includes(name), `${p.id} in ${brief}: "${use?.job}"`)
  }
})

test('a deal is five different plants, three of them cleared for use', () => {
  for (let s = 1; s < 300; s++) {
    const cards = dealFive(rows(9, 13), random(s))
    assert.equal(new Set(cards).size, 5); assert.equal(cards.filter((c) => c[0] === 'o').length, 3)
    const best = cards.filter((c) => c[0] === 'o').map((c) => +c.slice(1)).sort((a, b) => a - b); assert.ok(best[0] < 3 && best[1] < 6 && best[2] >= 6, best.join())
  }
})

test('a deal still finds five when one side is short', () => {
  for (const [o, h] of [[2, 10], [10, 0], [10, 1], [3, 2], [0, 6], [5, 0]]) for (let s = 1; s < 40; s++) assert.equal(new Set(dealFive(rows(o, h), random(s))).size, 5, `${o} open, ${h} held`)
})

test('held plants never take a place', () => {
  const place = placeFive([{ id: 'x', open: false }, { id: 'a', open: true }, { id: 'y', open: true }, { id: 'b', open: false }, { id: 'c', open: true }], ['a', 'b', 'c', 'x'])
  assert.deepEqual([...place], [['x', { n: null, open: false }], ['a', { n: 1, open: true }], ['b', { n: null, open: false }], ['c', { n: 2, open: true }]])
})
