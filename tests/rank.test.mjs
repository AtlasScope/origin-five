import { test } from 'node:test'
import assert from 'node:assert/strict'
import { rank, profiles } from '../src/engine.ts'
test('brief changes the winner', () =>
  assert.deepEqual(
    [0, 1, 2].map((i) => rank(i, 100)[0].name),
    ['Butterfly pea', 'Sea buckthorn', 'Baobab'],
  ))
test('supply only and stable ordering', () => {
  assert.equal(rank(0, 0)[0].name, 'Tart cherry')
  assert.deepEqual(rank(0, 0), rank(2, 0))
  assert.equal(profiles[0].name, 'Baobab')
})
test('bounds', () => {
  assert.throws(() => rank(3, 50))
  assert.throws(() => rank(0, NaN))
})
