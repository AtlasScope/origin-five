import test from 'node:test'
import assert from 'node:assert/strict'
import { brings, depth, fromTrack, needs, scaleFor, toTrack } from '../src/engine/bench.ts'
import { chroma, hue, hueAt, hueWord, lch, toLab } from '../src/engine/color.ts'

const fiber = { nutrient: 'fiber', unit: 'g/100 g', low: 40, high: 60, lowDV: 0, highDV: 0 }

test('the dose slider reaches past every mark and comes back to the same gram', () => {
  for (const marks of [[9, 24], [0.45], [0.05, 0.3, 24], [360], []]) {
    const s = scaleFor(marks, 3); assert.ok(s.max > Math.max(...marks, 3), `${marks}`)
    for (const g of [...marks, 3]) assert.ok(Math.abs(fromTrack(toTrack(g, s), s) - g) <= s.step / 2 + 1e-9, `${g} g on a ${s.max} g slider`)
  }
  assert.equal(scaleFor([0.05, 24], null).power, 0.5, 'a wide spread bends the scale'); assert.equal(scaleFor([9, 24], null).power, 1)
  const s = scaleFor([10], null); assert.equal(fromTrack(-1, s), 0); assert.equal(fromTrack(2, s), s.max)
})
test('nutrients scale with the dose and nothing brings nothing', () => {
  const item = { ...fiber, lowDV: 12, highDV: 18 }
  assert.equal(brings(item, 18, 9).lowDV, 24); assert.equal(brings(item, 0, 9).highDV, 0); assert.equal(brings(item, 5, 0).lowDV, 0)
  assert.equal(brings(item, 10, 9).low, 4)
})
test('the grams needed for a label word come from the weakest lot', () => {
  const g = needs(fiber, 10); assert.ok(Math.abs(g - 7) < 1e-9, '2.8 g of fiber from a lot with 40 g per 100 g')
  assert.equal(needs({ ...fiber, low: 0 }, 10), Infinity)
})
test('color depth starts clear and only ever deepens', () => {
  assert.equal(depth(0, 1), 0); let last = 0
  for (const g of [0.1, 0.5, 1, 2, 5]) { const d = depth(g, 1); assert.ok(d > last && d < 1); last = d }
  assert.ok(Number.isFinite(depth(1, null)))
})
test('hue and chroma follow the CIELAB definitions', () => {
  assert.equal(hue([50, 10, 0]), 0); assert.equal(hue([50, 0, 10]), 90); assert.equal(hue([50, 0, -10]), 270); assert.equal(chroma([50, 3, 4]), 5)
})
test('screen colors keep their hue and give up only strength', () => {
  assert.equal(lch(100, 0, 0), '#ffffff'); assert.equal(lch(0, 0, 0), '#000000')
  const gray = lch(53.39, 0, 0); assert.match(gray, /^#(7f7f7f|808080)$/)
  for (let h = 0; h < 360; h += 15) assert.match(lch(40, 130, h), /^#[0-9a-f]{6}$/)
})
test('a screen color survives the trip to CIELAB and back', () => {
  for (const hex of ['#b875a4', '#6c6bb5', '#5d77c0', '#8e67ac']) { const l = toLab(hex), back = toLab(lch(l[0], chroma(l), hue(l))); l.forEach((v, i) => assert.ok(Math.abs(v - back[i]) < 0.7, hex)) }
})
test('a color is called real only on a sample, and never extends past the last one', () => {
  const p = [{ pH: 3, hex: '#ff0000' }, { pH: 5, hex: '#0000ff' }], red = hue(toLab('#ff0000')), blue = hue(toLab('#0000ff'))
  assert.ok(hueAt(p, 3).measured); assert.equal(hueAt(p, 4).measured, null); assert.ok(Math.abs(hueAt(p, 4).hue - (((red + 360 + blue) / 2) % 360)) < 1e-9, 'the short way round, through purple')
  assert.ok(hueAt(p, 2).outside); assert.equal(hueAt(p, 2).hue, red); assert.ok(hueAt(p, 9).outside); assert.equal(hueAt(p, 9).hue, blue)
})
test('every hue has a plain name', () => { for (let h = 0; h < 360; h += 3) assert.match(hueWord(h), /^[A-Z][a-z]+$/) })
