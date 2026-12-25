#!/usr/bin/env node
/**
 * Two blind raters, one published score.
 *
 * research/ratings-raw.json holds what each reader returned, by dossier code:
 *   { date, <brief>: { first: [...], second: [...], third: [...] } }
 * where a row is { code, criterion, points, grade, why, claims } and `third` holds one row for every cell:
 * the settled score where the first two differed, and the clearer of the two sentences where they agreed.
 *
 *   node research/tools/ratings.mjs            check the raw rows and write research/ratings.json
 *   node research/tools/ratings.mjs --splits   print the cells where the first two readers differ
 *   node research/tools/ratings.mjs --resolve  put real claim keys back where the dossier printed neutral ones (run once, before any record changes)
 */
import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { aliases, codes } from './dossier.mjs'

const R = join(import.meta.dirname, '..'), read = (p) => JSON.parse(readFileSync(join(R, p), 'utf8')), BRIEFS = ['sparkling', 'smoothie', 'snack'], RATED = ['function', 'stability', 'handling'], GRADES = ['A', 'B', 'C', 'D']
const same = (a, b) => a.points === b.points && a.grade === b.grade

/** How often two raters agreed, and Cohen's kappa with quadratic weights, which forgives near misses and punishes far ones. */
export function agreement(pairs) {
  const n = pairs.length, exact = pairs.filter(([a, b]) => a === b).length, scored = pairs.filter(([a, b]) => a !== null && b !== null), within = scored.filter(([a, b]) => Math.abs(a - b) <= 1).length
  const table = Array.from({ length: 6 }, () => Array(6).fill(0)); for (const [a, b] of pairs) table[a ?? 5][b ?? 5]++
  const k = 5, m = scored.length, O = Array.from({ length: k }, () => new Float64Array(k)), r = new Float64Array(k), c = new Float64Array(k)
  for (const [a, b] of scored) { O[a][b]++; r[a]++; c[b]++ }
  let seen = 0, chance = 0; for (let i = 0; i < k; i++) for (let j = 0; j < k; j++) { const w = (i - j) ** 2 / (k - 1) ** 2; seen += w * O[i][j]; chance += (w * r[i] * c[j]) / m }
  return { cells: n, exact, scored: m, withinOne: within, kappa: chance > 0 ? +(1 - seen / chance).toFixed(2) : null, knownSplit: pairs.filter(([a, b]) => (a === null) !== (b === null)).length, table }
}

/** Real claim keys for the neutral ones a dossier prints. */
export function resolve(raw, recs) {
  const by = Object.fromEntries(recs.map((r) => [codes(recs.map((x) => x.id))[r.id], Object.fromEntries(Object.entries(aliases(r)).map(([k, shown]) => [shown, k]))]))
  return Object.fromEntries(Object.entries(raw).map(([k, v]) => [k, BRIEFS.includes(k) ? Object.fromEntries(Object.entries(v).map(([who, rows]) => [who, rows.map((r) => ({ ...r, claims: r.claims.map((c) => by[r.code]?.[c] ?? c) }))])) : v]))
}

export function merge(raw, recs) {
  const code = codes(recs.map((r) => r.id)), cells = {}, faults = [], pairs = [], open = []
  for (const brief of BRIEFS) for (const rec of recs) {
    if (!rec.briefs[brief]) continue
    for (const crit of RATED) {
      const at = `${brief} ${rec.id} ${crit}`, find = (who) => raw[brief]?.[who]?.find((x) => x.code === code[rec.id] && x.criterion === crit), a = find('first'), b = find('second'), c = find('third')
      if (!a || !b) { faults.push(`${at}: ${a ? 'second' : 'first'} rater has no row`); continue }
      for (const [who, x] of [['first', a], ['second', b], ['third', c]]) {
        if (!x) continue
        if (!(x.points === null || [0, 1, 2, 3, 4].includes(x.points))) faults.push(`${at}: ${who} points ${x.points}`)
        if ((x.points === null) !== (x.grade === null) || (x.grade !== null && !GRADES.includes(x.grade))) faults.push(`${at}: ${who} grade ${x.grade} with points ${x.points}`)
        for (const k of x.claims) if (!rec.claims[k]) faults.push(`${at}: ${who} cites unknown claim ${k}`)
        if (x.points !== null && !x.claims.length) faults.push(`${at}: ${who} gives a score and cites nothing`)
      }
      pairs.push([a.points, b.points]); if (!same(a, b)) open.push({ brief, id: rec.id, code: code[rec.id], criterion: crit, a, b })
      if (!c) { faults.push(`${at}: no settled row`); continue }
      if (same(a, b) && !same(a, c)) faults.push(`${at}: the raters agreed on ${a.points}${a.grade ?? ''}, and the third reader may not change it to ${c.points}${c.grade ?? ''}`)
      if (/\bP\d\d\b|\[(?:plant|place)\]|\u2014/.test(c.why) || c.why.length > 190) faults.push(`${at}: sentence not fit to print (${c.why.length}): ${c.why}`)
      ;((cells[rec.id] ??= {})[brief] ??= {})[crit] = { points: c.points, grade: c.grade, why: c.why, claims: c.claims, raters: [a.points, b.points] }
    }
  }
  return { cells, faults, open, agreement: agreement(pairs) }
}

if (process.argv[1] === import.meta.filename) {
  const raw = read('ratings-raw.json'), recs = readdirSync(join(R, 'plants')).filter((f) => f.endsWith('.json')).sort().map((f) => read(`plants/${f}`)), out = merge(resolve(raw, recs), recs)
  if (process.argv.includes('--resolve')) { writeFileSync(join(R, 'ratings-raw.json'), JSON.stringify(resolve(raw, recs), null, 1) + '\n'); process.exit(0) }
  if (process.argv.includes('--splits')) { for (const s of out.open) console.log(`${s.brief} ${s.code} ${s.criterion}: ${s.a.points}${s.a.grade ?? ''} / ${s.b.points}${s.b.grade ?? ''}`); process.exit(0) }
  out.faults.forEach((f) => console.log('ERROR', f)); console.log(out.agreement)
  if (out.faults.length) process.exit(1)
  writeFileSync(join(R, 'ratings.json'), JSON.stringify({ date: raw.date, agreement: out.agreement, cells: out.cells }, null, 1) + '\n'); console.log('wrote research/ratings.json')
}
