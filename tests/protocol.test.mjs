import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { DEFAULTS } from '../src/engine/types.ts'
import { delivery, gateState, openField } from '../src/engine/criteria.ts'
import { GATES, RULES } from '../src/data/rules.ts'

// The protocol was written before any plant was researched. The app must apply the same numbers.
const text = readFileSync(new URL('../research/PROTOCOL.md', import.meta.url), 'utf8')
const NAME = { function: 'Function', stability: 'Stability', handling: 'Handling', delivery: 'Delivery', human: 'Human evidence', supply: 'Supply', open: 'Open field' }
const numbers = (s) => (s.match(/\d[\d,.]*\d|\d/g) ?? []).map((n) => Number(n.replace(/,/g, '')))

test('the default weights are the ones the protocol fixed', () => {
  const line = text.match(/\*\*Default weights\.\*\* ([^.]+)\./)[1]
  for (const [id, name] of Object.entries(NAME)) assert.equal(DEFAULTS.weights[id], Number(line.match(new RegExp(`${name} (\\d)`))[1]), name)
  assert.equal(Object.keys(DEFAULTS.weights).length, 7)
})

test('every anchor on the method page carries the numbers of the protocol', () => {
  for (const [id, name] of Object.entries(NAME)) {
    if (id === 'open') continue // described there as a log scale, checked below
    const row = text.split('\n').find((l) => l.startsWith(`- **${name}** (`)); assert.ok(row, name)
    assert.ok(row.startsWith(`- **${name}** (${RULES[id].how})`), `${name} is ${RULES[id].how}`)
    for (const [points, step] of RULES[id].steps) {
      const anchor = row.match(new RegExp(`(?:^|[ .])${points}: (.*?)(?= [0-3]: | \`null\`|$)`))?.[1]; assert.ok(anchor, `${name} ${points}`)
      assert.deepEqual(numbers(step), numbers(anchor), `${name} ${points}: "${step}" against "${anchor}"`)
    }
  }
})

test('the two graded scales land on the points the page prints', () => {
  for (const [share, points] of [[20, 4], [19.9, 3], [10, 3], [9.9, 2], [5, 2], [4.9, 1], [1, 1], [0.9, 0]]) assert.equal(delivery(share, 'B', 'regulatory maximum').points, points, `${share}%`)
  for (const [labels, points] of [[0, 4], [5, 3], [30, 2], [180, 1], [1000, 0], [40000, 0]]) { const got = openField(labels).points; assert.ok(Math.abs(got - points) < 0.1, `${labels} labels give ${got}`) }
})

test('every food-use status opens, holds or closes as the protocol says', () => {
  const rows = [...text.matchAll(/^\| `([a-z-]+)` \| (open|held|closed) \|/gm)].map((m) => [m[1], m[2]]); assert.equal(rows.length, 8)
  for (const [status, gate] of rows) { assert.equal(GATES.find((g) => g.list.includes(status))?.id, gate, status); assert.equal(gateState(status), gate, status) }
})
