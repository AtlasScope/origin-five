#!/usr/bin/env node
// Write the tables of research/FINDINGS.md and the short list in README.md from the compiled data, so neither can drift from the site.
// The hand-written parts stay as they are. Only the text between <!-- name --> and <!-- /name --> is replaced.
// Usage: node research/tools/findings.mjs           rewrite the tables
//        node research/tools/findings.mjs --check   exit 1 if a table is out of date
import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { flip, rank } from '../../src/engine/rank.ts'
import { robustness } from '../../src/engine/robust.ts'
import { BRIEFS, DEFAULTS, GRADES } from '../../src/engine/types.ts'
import { CRITERION, STATUS } from '../../src/data/criteria.ts'
import { ROSTER } from '../../src/data/roster.ts'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..'), read = (p) => JSON.parse(readFileSync(join(ROOT, p), 'utf8'))
const index = read('src/data/index.json'), method = read('src/data/method.json'), team = read('research/redteam.json'), P = Object.fromEntries(ROSTER.map((r) => [r.id, r]))
const X = Object.fromEntries(index.plants.map((p) => [p.id, read(`src/data/plants/${p.id}.json`)])), NAME = { sparkling: 'Sparkling citrus drink', smoothie: 'Refrigerated smoothie', snack: 'Dry snack' }
const entries = index.plants.map((p) => ({ id: p.id, name: P[p.id].name, benchmark: !!P[p.id].benchmark, cells: p.cells, gate: p.gate })), pct = (v) => `${Math.round(v * 100)}%`, cell = (s) => String(s).replace(/\|/g, '/').replace(/\s+/g, ' ').trim()
const table = (head, rows) => [`| ${head.join(' | ')} |`, `|${head.map((h) => (/^(#|Score|Top five|First)$/.test(h) ? '--:' : '---')).join('|')}|`, ...rows.map((r) => `| ${r.map(cell).join(' | ')} |`)].join('\n')
const say = (t) => (typeof t === 'string' ? t : t?.text ?? '')

const parts = {}
parts.five = index.five.map((f, i) => {
  const b = X[f.id].briefs[f.brief], u = index.plants.find((p) => p.id === f.id).use[f.brief]
  return [`${i + 1}. **${P[f.id].name}, ${NAME[f.brief].toLowerCase()}.** ${say(u.job)}${u.amount === null ? '' : `, ${u.amount} g a serving`}. Top five under ${pct(f.top)} of priorities.`,
    `   - *The case against.* ${say(b.objection)}`, `   - *Consider instead.* ${say(b.alternative)}`, `   - *What one pilot would answer.* ${say(b.pilot)}`].join('\n')
}).join('\n')

parts.ranking = BRIEFS.map((b) => {
  const rows = rank(entries, b, DEFAULTS).filter((r) => r.open), sure = Object.fromEntries(robustness(entries, b, DEFAULTS).map((r) => [r.id, r])), cells = Object.fromEntries(entries.map((e) => [e.id, e.cells[b]]))
  return [`### ${NAME[b]}`, '', table(['#', 'Plant', 'Score', 'Top five', 'First', 'Unknown or weak', 'What it takes to lose the place'], rows.map((r, i) => {
    const weak = r.parts.filter((p) => p.points === null).map((p) => `${CRITERION[p.id].name} unknown`).concat(r.parts.filter((p) => p.points !== null && GRADES.indexOf(cells[r.id][p.id].grade) >= 2).map((p) => `${CRITERION[p.id].name} ${cells[r.id][p.id].grade}`))
    const next = rows[i + 1], f = next && flip(entries, b, DEFAULTS, r.id, next.id)
    return [i + 1, `${P[r.id].name}${P[r.id].benchmark ? ' (benchmark)' : ''}`, r.score.toFixed(1), pct(sure[r.id].top), pct(sure[r.id].first), weak.join(', ') || 'none', !next ? '' : f ? `${CRITERION[f.id].name} from ${f.from} to ${f.to} puts ${P[next.id].name} ahead` : `No single priority puts ${P[next.id].name} ahead`]
  }))].join('\n')
}).join('\n\n')

parts.held = table(['Plant', 'Product', 'Score', 'Would rank', 'What stops it', 'Citation'], BRIEFS.flatMap((b) => rank(entries, b, DEFAULTS).filter((r) => !r.open).map((r) => { const g = entries.find((e) => e.id === r.id).gate[b]; return [P[r.id].name, NAME[b], r.score.toFixed(1), r.rank, STATUS[g.status], g.cite] })))

parts.review = [`- ${method.claimsChecked.toLocaleString('en-US')} cited statements checked against their source, ${method.sourcesOpened.toLocaleString('en-US')} sources opened, ${method.missed} studies or documents the first researcher had missed.`,
  `- Corrections: ${method.counts.wrong} wrong, ${method.counts.overstated} overstated, ${method.counts.missing} missing, ${method.counts.minor} minor.`,
  ...Object.entries(Object.entries(method.verdicts).reduce((t, [id, v]) => ({ ...t, [v]: [...(t[v] ?? []), P[id].name] }), {})).map(([v, list]) => `- ${v[0].toUpperCase() + v.slice(1)}: ${list.join(', ')}.`)].join('\n')

parts.redteam = Object.entries(team).flatMap(([id, list]) => list.map((t) => `- **${P[id].name}, ${NAME[t.brief].toLowerCase()}.** ${t.text}${t.answer ? ` *Our answer:* ${t.answer}` : ''}`)).join('\n') || 'No objections recorded.'

parts.unknown = index.five.map((f) => `- **${P[f.id].name}.** ${(X[f.id].unknowns ?? []).slice(0, 3).map((u) => `${u.text} *To settle it:* ${u.settle}`).join(' ')}`).join('\n')

const picks = { picks: table(['', 'Plant', 'Product', 'Job', 'Top five'], index.five.map((f, i) => [i + 1, P[f.id].name, NAME[f.brief], say(X[f.id].briefs[f.brief].job) || say(index.plants.find((p) => p.id === f.id).use[f.brief].job), pct(f.top)])) }

const stale = []
for (const [file, set] of [['research/FINDINGS.md', parts], ['README.md', picks]]) {
  let doc = readFileSync(join(ROOT, file), 'utf8'); const was = doc
  for (const [k, v] of Object.entries(set)) {
    const re = new RegExp(`(<!-- ${k} -->\\n)[\\s\\S]*?(\\n<!-- /${k} -->)`); if (!re.test(doc)) throw new Error(`${file} has no place for "${k}"`)
    const next = doc.replace(re, (_, a, z) => `${a}${v}${z}`); if (next !== doc) stale.push(`${file} ${k}`); doc = next
  }
  if (doc !== was && !process.argv.includes('--check')) writeFileSync(join(ROOT, file), doc)
}
if (!process.argv.includes('--check')) console.log(stale.length ? `updated: ${stale.join(', ')}` : 'nothing changed')
else if (stale.length) { console.error(`Out of date: ${stale.join(', ')}. Run node --experimental-strip-types research/tools/findings.mjs`); process.exit(1) }
else console.log('README.md and research/FINDINGS.md match the data')
