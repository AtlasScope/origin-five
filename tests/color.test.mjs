import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { hue, hueAt, hueWord, toLab } from '../src/engine/color.ts'

const read = (p) => JSON.parse(readFileSync(new URL(`../${p}`, import.meta.url), 'utf8'))
const flower = read('research/color.json')['butterfly-pea'], { points, window: brief } = flower

test('the acidity exhibit takes its colors from the photograph, not from the meter that read a nearly black drink', () => {
  assert.equal(points.length, 14); assert.ok(points.every((p) => p.lab[0] < 5), 'every meter reading is close to black')
  const words = points.map((p) => hueWord(hue(toLab(p.hex))))
  assert.deepEqual([...new Set(words)], ['Pink', 'Purple', 'Violet', 'Blue'], 'pink, purple, violet, blue, in that order')
  assert.equal(points.at(-1).pH, 3.98); assert.equal(words.at(-1), 'Blue'); assert.ok(hue(points.at(-1).lab) > 340, 'the meter called the same tube magenta')
})
test('the tubes run left to right across the photograph and from sour to less sour', () => {
  for (let i = 1; i < points.length; i++) { assert.ok(points[i].pH > points[i - 1].pH); assert.ok(points[i].at > points[i - 1].at) }
  assert.ok(points[0].at > 0 && points.at(-1).at < 1); assert.ok(flower.from <= points[0].pH && points.at(-1).pH <= flower.to)
})
test('the exhibit agrees with the reading recorded in the pigment survey', () => {
  const series = read('research/pigments.json').pigments.find((p) => p.plant === 'butterfly-pea').series.find((s) => s.id === 'bpea-lakshan-drink-ph')
  for (const p of points) { const q = series.points.find((x) => x.pH === p.pH); assert.deepEqual([q.L, q.a, q.b], p.lab); assert.equal(q.photo.hex, p.hex); const off = Math.abs(((hue(toLab(p.hex)) - q.photo.h + 540) % 360) - 180); assert.ok(off <= 2, `pH ${p.pH} is ${off.toFixed(1)} degrees off`) }
})
test('drinks measured by other labs never join the line, and the page knows what it drew', () => {
  for (const o of flower.others.items) for (const c of o.claims) assert.ok(flower.claims[c] && !points.some((p) => p.claim === c))
  const mid = hueAt(points, (brief.from + brief.to) / 2); assert.equal(mid.outside, false); assert.equal(hueWord(mid.hue), 'Violet', 'the middle of the citrus brief is violet')
  for (const d of flower.drinks) assert.ok(d.pH >= flower.from && d.pH <= flower.to && flower.claims[d.claim])
})
