import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { sideFor } from '../research/tools/compile.mjs'
import { ROSTER } from '../src/data/roster.ts'

const data = JSON.parse(readFileSync(new URL('../research/side.json', import.meta.url), 'utf8')), names = Object.fromEntries(ROSTER.map((r) => [r.id, r.name]))

test('every plant named in a side-by-side test is in the museum under the same name', () => {
  for (const t of data.tests) for (const p of t.panels) for (const r of p.rows) if (r.plant) assert.equal(r.name, names[r.plant])
})

test('the reds: every dot is 100 minus the loss printed in the patent’s table', () => {
  const t = data.tests.find((x) => x.id === 'reds'), said = data.claims['side-reds-kept'].note
  const table = [...said.matchAll(/1-\d+ ([a-z ]+) (\d\.\d\d), (\d\.\d\d)/g)].map(([, who, light, heat]) => ({ who: who.replace('red grape', 'grape'), light: 100 - Math.round(light * 100), heat: 100 - Math.round(heat * 100) }))
  assert.equal(table.length, 13)
  const word = { 'Purple sweet potato': 'purple sweet potato', 'Black carrot': 'purple carrot', 'Red perilla': 'red perilla', 'Red grape': 'grape', Blackcurrant: 'blackcurrant', Maqui: 'maqui' }
  for (const [i, k] of ['light', 'heat'].entries()) for (const r of t.panels[i].rows) {
    const mine = [...r.left, ...(r.deep ?? [])].sort((a, b) => a - b), theirs = table.filter((x) => x.who === word[r.name]).map((x) => x[k]).sort((a, b) => a - b)
    assert.deepEqual(mine, theirs, `${r.name}, ${k}`)
  }
})

test('the sodas: nine unchanged and three slightly faded, as the note says', () => {
  const grades = [...data.claims['side-reds-eye'].note.matchAll(/4-\d+ ([A-D])/g)].map((m) => m[1])
  assert.equal(grades.length, 12); assert.equal(grades.filter((g) => g === 'A').length, 9); assert.equal(grades.filter((g) => g === 'B').length, 3)
})

test('the note about the uneven start repeats the patent’s own readings', () => {
  const t = data.tests.find((x) => x.id === 'reds'), q = data.claims, red = (c) => Math.round(+q[c].quote.match(/an a value of (\d+\.\d)/)[1])
  assert.deepEqual(['side-reds-grape', 'side-reds-maqui', 'side-reds-potato', 'side-reds-deep-grape'].map(red), [17, 15, 48, 62])
  const [one, two] = [...q['side-reds-potato'].note.matchAll(/at (0\.\d+)%/g)].map((m) => +m[1]); assert.equal(one, two)
  assert.deepEqual(t.panels.map((p) => p.rows.find((r) => r.name === 'Red grape').deep[0]), [81, 25]); for (const n of ['17 and 15', '48', '62', '81%', '25%']) assert.ok(t.note.text.includes(n), n)
})

test('a test shows up only for the plants that were in it, and a missing claim stops the build', () => {
  assert.equal(sideFor('butterfly-pea', data), null); assert.equal(sideFor('black-carrot', data).tests.length, 1)
  const broken = structuredClone(data); delete broken.claims['side-reds-light']; assert.throws(() => sideFor('black-carrot', broken), /unknown claim side-reds-light/)
})
