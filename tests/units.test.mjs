import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { bare, basisOf, lower, num, span } from '../src/ui/num.ts'
import { authored, curl, journal, measured, titled } from '../research/tools/compile.mjs'
import { ROSTER } from '../src/data/roster.ts'

const plants = ROSTER.map((r) => JSON.parse(readFileSync(new URL(`../src/data/plants/${r.id}.json`, import.meta.url), 'utf8')))

test('numbers print without false digits, and below zero with a true minus', () => {
  assert.deepEqual([0, 0.0091, 3.14159, 123.456, 12345.6, -0.41, -41.59, -1200].map(num), ['0', '0.0091', '3.14', '123.5', '12,346', '−0.41', '−41.59', '−1,200'])
  assert.equal(span(26, 61.4), '26–61.4'); assert.equal(span(5, 5), '5'); assert.equal(span(null, 9), 'up to 9'); assert.equal(span(9, null), 'from 9'); assert.equal(span(null, null, 7.1), '7.1'); assert.equal(span(null, null), 'not reported')
  assert.equal(span(-2.83, -2.03), '−2.83 to −2.03', 'a dash between two minus signs cannot be read')
  assert.equal(bare('Two capsules a day. '), 'Two capsules a day')
  assert.deepEqual(['A 12-week test', 'Ask FDA', 'FDA’s answer', 'HPLC of the juice'].map(lower), ['a 12-week test', 'ask FDA', 'FDA’s answer', 'HPLC of the juice'])
  assert.equal(curl('from -11.32 to (-6.74), pH 3-4 and C-3 "kept"'), 'from −11.32 to (−6.74), pH 3-4 and C-3 “kept”')
})
test('the page gets the real unit, and every missing value as an explicit null', () => {
  const raw = { id: 'a', unit: 'other', unitText: 'µg/kg', typical: 754.7 }
  assert.deepEqual(measured(raw), { id: 'a', unit: 'µg/kg', min: null, max: null, typical: 754.7 })
  assert.deepEqual(measured({ id: 'b', unit: 'mg/g', min: 1, max: 2 }), { id: 'b', unit: 'mg/g', min: 1, max: 2, typical: null })
})
test('every measurement in the museum has a unit a reader knows and a value that prints', () => {
  for (const p of plants) for (const m of p.measurements) {
    const at = `${p.id} ${m.id}`
    assert.ok(m.unit && m.unit !== 'other' && m.unit !== 'undefined', `${at}: unit ${m.unit}`)
    for (const k of ['min', 'max', 'typical']) assert.ok(m[k] === null || Number.isFinite(m[k]), `${at}: ${k} is ${m[k]}`)
    assert.match(span(m.min, m.max, m.typical), /\d/, at)
  }
})

test('a journal goes by its own name, not by every name a library catalog gives it', () => {
  assert.deepEqual([
    'Lebensmittel-Wissenschaft + [i.e. und] Technologie. Food science + technology. Science + technologie alimentaire',
    'International journal for vitamin and nutrition research. Internationale Zeitschrift fur Vitamin- und Ernahrungsforschung. Journal international de vitaminologie et de nutrition',
    'Food science and technology international = Ciencia y tecnologia de los alimentos internacional',
    'Food additives & contaminants. Part A, Chemistry, analysis, control, exposure & risk assessment',
    'Wei sheng yan jiu = Journal of hygiene research',
    'Drug metabolism and disposition: the biological fate of chemicals',
    'Foods (Basel, Switzerland)', 'Food chemistry: X', 'Comparative biochemistry and physiology. Toxicology & pharmacology',
  ].map(journal), [
    'Lebensmittel-Wissenschaft und Technologie',
    'International journal for vitamin and nutrition research',
    'Food science and technology international',
    'Food additives & contaminants. Part A',
    'Wei sheng yan jiu [Journal of hygiene research]',
    'Drug metabolism and disposition: the biological fate of chemicals',
    'Foods', 'Food chemistry: X', 'Comparative biochemistry and physiology. Toxicology & pharmacology',
  ])
})

test('titles and names lose their catalog capitals and stray gaps', () => {
  assert.equal(titled('Wheat Biscuits Fortified with Baobab (\n      Adansonia Digitata L.\n   )'), 'Wheat Biscuits Fortified with Baobab (Adansonia Digitata L.)')
  assert.equal(titled('SENSORY ATTRIBUTES OF SWEET POTATO CULTIVARS'), 'Sensory attributes of sweet potato cultivars')
  assert.equal(titled('GRAS Notice 1144 as filed'), 'GRAS Notice 1144 as filed')
  assert.deepEqual(['REVILLA ESCOBAR K and others', 'BASSA L and FRANCIS F', 'EFSA Panel on Nutrition and others', 'Mes JJ and others', 'JECFA'].map(authored),
    ['Revilla Escobar K and others', 'Bassa L and Francis F', 'EFSA Panel on Nutrition and others', 'Mes JJ and others', 'JECFA'])
})

test('a basis is printed only where it says something about the number', () => {
  const say = (unit, basis, what = 'Vitamin C', as = null) => basisOf({ unit, basis, what, as })
  assert.deepEqual([say('mg/100 g', 'fresh'), say('%', 'dry'), say('%', 'dry', 'Phenolics', 'gallic acid'), say('µg/kg', 'not stated'), say('mg/L', 'solution'), say('ppm', 'as sold'), say('%', 'fresh', 'Aril as a share of the whole fruit')],
    ['fresh weight', 'by dry weight', 'dry weight', 'basis not stated', 'in solution', 'as sold', 'by fresh weight'])
  // "23 to 33% by dry weight" would read as the content of the pulp, when it is the share that survived.
  assert.deepEqual([say('%', 'dry', 'Miraculin left in dried pulp after 5 min'), say('pH', 'fresh'), say('points of 9', 'as sold', 'Overall liking'), say('days', 'solution', 'Color half-life'), say('°C', 'solution'), say('g per 100 g oil', 'not stated')], ['', '', '', '', '', ''])
})
