import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const read = (p) => JSON.parse(readFileSync(new URL(`../${p}`, import.meta.url)))
const labels = read('src/data/labels.json'), plates = read('src/data/plates.json'), index = read('src/data/index.json')
const ids = (index.plants ?? index).map((p) => p.id)

test('every plant has two plates, plain captions, a true width and named parts', () => {
  assert.deepEqual(Object.keys(labels).sort(), [...ids].sort())
  for (const id of ids) {
    const l = labels[id]
    for (const view of ['whole', 'section']) { assert.ok(plates[`${id}-${view}`], `${id}: no ${view} plate`); assert.ok(l[view].length > 20 && l[view].length < 130, `${id}: ${view} caption`) }
    assert.ok(l.width > 0.5 && l.width < 60, `${id}: frame width ${l.width} cm`)
    assert.ok(l.note.length > 15 && l.note.length <= 190, `${id}: scale note is ${l.note.length} letters`)
    assert.ok(l.parts.length >= 4 && l.parts.length <= 7, `${id}: ${l.parts.length} parts`)
  }
})

test('part names stay on the plate, apart from each other and off their own structure', () => {
  for (const id of ids) {
    const { w, h } = plates[`${id}-section`], parts = labels[id].parts
    assert.equal(new Set(parts.map((p) => p.text)).size, parts.length, `${id}: two parts share a name`)
    for (const p of parts) {
      for (const [k, v] of Object.entries({ x: p.x, y: p.y, ax: p.ax, ay: p.ay })) assert.ok(v > 0.02 && v < 0.98, `${id} ${p.text}: ${k} = ${v}`)
      const reach = Math.hypot(p.ax - p.x, ((p.ay - p.y) * h) / w)
      assert.ok(reach > 0.04 && reach < 0.65, `${id} ${p.text}: leader is ${reach.toFixed(2)} of the plate`)
      // At 13 thousandths a letter the name fits beside the plate on the smallest laptop.
      const end = p.side === 'r' ? p.ax + p.text.length * 0.013 : p.ax - p.text.length * 0.013
      assert.ok(end > -0.1 && end < 1.1, `${id} ${p.text}: runs off the page`)
      for (const q of parts) if (q !== p) assert.ok(Math.hypot(p.ax - q.ax, ((p.ay - q.ay) * h) / w) > 0.06, `${id}: ${p.text} and ${q.text} touch on a phone`)
    }
  }
})
