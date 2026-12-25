import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { ROSTER } from '../src/data/roster.ts'
const geo = (f) => JSON.parse(readFileSync(new URL('../public/geo/' + f, import.meta.url)))
const regions = geo('regions.json'), ranges = geo('ranges.json')
const inside = ([lat, lon], code) => regions[code].p.some((ring) => {
  const pts = []; let x = 0, y = 0
  for (let i = 0; i < ring.length; i += 2) { x += ring[i]; y += ring[i + 1]; pts.push([x / 20, y / 20]) }
  let hit = false
  for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) { const [a, b] = pts[i], [c, d] = pts[j]; if (b > lat !== d > lat && lon < ((c - a) * (lat - b)) / (d - b) + a) hit = !hit }
  return hit
})
test('roster ids are unique and complete', () => { assert.equal(new Set(ROSTER.map((p) => p.id)).size, 24); assert.equal(ROSTER.filter((p) => p.benchmark).length, 2) })
for (const p of ROSTER) test(`${p.id}: the pin stands inside the native range`, () => {
  assert.ok(p.latin.startsWith(ranges[p.id].accepted), `Kew accepts ${ranges[p.id].accepted}`)
  assert.ok(ranges[p.id].native.some((c) => inside(p.home, c)), `${p.home} is outside ${ranges[p.id].native.join(' ')}`)
})
