import test from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { aliases, codes, hider, sheet, shuffled } from '../research/tools/dossier.mjs'

const dir = new URL('../research/plants/', import.meta.url), recs = readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => JSON.parse(readFileSync(new URL(f, dir), 'utf8')))
const rec = (id) => recs.find((r) => r.id === id)

test('raters never see a plant by its names, in any brief', () => {
  for (const r of recs) {
    const [genus, species] = r.scientific.replace('×', '').split(/\s+/)
    const names = [r.common, genus, species].filter((n) => n?.length > 3).map((n) => new RegExp(`(?<!\\p{L})${n.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}(?!\\p{L})`, 'iu'))
    for (const b of ['sparkling', 'smoothie', 'snack']) { const s = sheet(r, b, 'P00', true); for (const n of names) assert.ok(!n.test(s), `${r.id} ${b}: ${n} survives`) }
  }
})

test('names are hidden in scripts that put no spaces between words', () => {
  assert.equal(hider(rec('sansho'))('この飲料に、山椒の水蒸気蒸留抽出物を'), 'この飲料に、[plant]の水蒸気蒸留抽出物を')
  assert.equal(hider(rec('roxburgh-rose'))('刺梨果汁含量2.5～5％'), '[plant]果汁含量2.5～5％')
  assert.equal(hider(rec('purple-sweet-potato'))('tepung ubi jalar ungu 5%'), 'tepung [plant] 5%')
})

test('a compound or a relative that points to one plant keeps its role and loses its name', () => {
  assert.equal(hider(rec('jagua'))('gardenia blue, made with genipin'), '[relative] blue, made with [compound]')
  assert.equal(hider(rec('yerba-santa'))('30 ppm of homoeriodictyol'), '30 ppm of [compound]')
})

test('codes carry no order, and every reader gets the same sheets in another order', () => {
  const ids = recs.map((r) => r.id), c = codes(ids); assert.equal(new Set(Object.values(c)).size, ids.length); assert.notDeepEqual(Object.keys(c), [...ids].sort())
  const a = shuffled(ids, 11), b = shuffled(ids, 12); assert.notDeepEqual(a, b); assert.deepEqual([...a].sort(), [...b].sort())
})

test('a claim key that would name the plant is printed as a number', () => {
  for (const r of recs) for (const [k, shown] of Object.entries(aliases(r))) assert.equal(hider(r)(shown), shown, `${r.id} ${k}`)
})
