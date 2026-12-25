#!/usr/bin/env node
// Freeze the published ranking so anyone can reproduce it, and so a later edit that moves it has to say so.
// Usage: node research/tools/baseline.mjs          write research/baseline.json
//        node research/tools/baseline.mjs --show   print it, write nothing
import { existsSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { rank } from '../../src/engine/rank.ts'
import { originFive, robustness } from '../../src/engine/robust.ts'
import { BRIEFS, DEFAULTS } from '../../src/engine/types.ts'
import { ROSTER } from '../../src/data/roster.ts'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..'), out = join(ROOT, 'research/baseline.json')
const index = JSON.parse(readFileSync(join(ROOT, 'src/data/index.json'), 'utf8')), name = Object.fromEntries(ROSTER.map((r) => [r.id, r.name]))
const entries = index.plants.map((p) => ({ id: p.id, name: name[p.id], benchmark: !!ROSTER.find((r) => r.id === p.id).benchmark, cells: p.cells, gate: p.gate })), old = existsSync(out) ? JSON.parse(readFileSync(out, 'utf8')) : null
const ranking = {}, sure = {}
for (const b of BRIEFS) {
  ranking[b] = rank(entries, b, DEFAULTS).map((r) => [r.id, r.open, +r.score.toFixed(1)])
  sure[b] = Object.fromEntries(robustness(entries, b, DEFAULTS).filter((r) => r.top > 0).sort((x, y) => y.top - x.top).map((r) => [r.id, { top5: +r.top.toFixed(3), first: +r.first.toFixed(3) }]))
}
const five = originFive(entries, DEFAULTS, BRIEFS).map((f) => [f.id, f.brief])
for (const b of BRIEFS) {
  console.log(`\n${b}`)
  ranking[b].forEach(([id, open, score], i) => { const was = old?.ranking[b].findIndex((r) => r[0] === id) ?? -1; console.log(`${String(i + 1).padStart(3)}  ${String(score).padStart(5)}  ${name[id].padEnd(22)} ${open ? `top five under ${Math.round((sure[b][id]?.top5 ?? 0) * 100)}% of priorities, first under ${Math.round((sure[b][id]?.first ?? 0) * 100)}%` : 'held at the food-use gate'}${was >= 0 && was !== i ? `   was ${was + 1}` : ''}`) })
}
console.log(`\nThe Origin Five: ${five.map(([id, b]) => `${name[id]} (${b})`).join(', ')}`)
if (!process.argv.includes('--show')) {
  writeFileSync(out, `${JSON.stringify({ date: new Date().toISOString().slice(0, 10), weights: DEFAULTS.weights, floor: DEFAULTS.floor, unknown: DEFAULTS.unknown, five, ranking, robustness: sure }, null, 1)}\n`)
  console.log('wrote research/baseline.json')
}
