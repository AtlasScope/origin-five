#!/usr/bin/env node
/**
 * Lists numbers in our own sentences that do not appear in the quotes those sentences cite.
 * A hit is not always an error: a sum, a unit conversion or a rounded value also shows up here.
 * Each hit must be explained by simple arithmetic on the quoted numbers, or it is reported.
 *
 *   node research/tools/prose.mjs [plant ...]      exits 1 if a number has no origin
 *   --show also prints every number that needed a conversion or arithmetic, for a person to check
 */
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

const R = join(import.meta.dirname, '..'), read = (p) => JSON.parse(readFileSync(join(R, p), 'utf8'))
const WORDS = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12, half: 0.5, third: 1 / 3, quarter: 0.25, once: 1, twice: 2, dozen: 12, double: 2, triple: 3, twenty: 20, thirty: 30, forty: 40, fifty: 50, sixty: 60 }
/** Counts we made ourselves: notices in FDA's GRAS inventory file, and barcodes in USDA Branded Foods. */
const OURS = [1375, 466727]
/** Every number in a text, with thousands separators, decimal commas and middle dots read the way papers print them. */
export function numbers(text, loose = false) {
  const out = new Set(), t = String(text).replace(/[−–]/g, '-').replace(/(\d)[·∙](\d)/g, '$1.$2').replace(/(\d)['’](?=\d{3})/g, '$1')
  for (const m of t.matchAll(/\d[\d,. \u00a0\u2009\u202f]*\d|\d/g)) {
    const raw = m[0]
    for (const part of raw.split(/[,.](?=\s)|\s{2,}/)) {
      const p = part.trim(), joined = p.replace(/(\d)[, \u00a0\u2009\u202f](?=\d{3}(?!\d))/g, '$1')
      // A space can be a thousands separator or the gap between two table cells, so quotes are read both ways.
      for (const n of [...joined.split(/[ \u00a0\u2009\u202f]+/), ...(loose ? p.split(/[ \u00a0\u2009\u202f]+/) : [])]) { const v = Number(n.replace(/,(?=\d{3}(\D|$))/g, '')); if (Number.isFinite(v)) out.add(v); if (loose && /^\d+,\d+$/.test(n)) out.add(Number(n.replace(',', '.'))); if (loose) for (const q of n.split(/[,.]/)) if (q !== '') out.add(Number(q)) }
    }
  }
  if (loose) for (const [w, v] of Object.entries(WORDS)) if (new RegExp(`\\b${w}\\b`, 'i').test(t)) out.add(v)
  return [...out]
}
const near = (a, b) => { if (a === b) return true; const d = Math.max(0, (String(a).split('.')[1] ?? '').length), step = 10 ** -d, big = Number.isInteger(a) && a >= 100 ? 10 ** (String(a).match(/0*$/)[0].length) : step; return Math.abs(a - b) <= Math.max(step, big) * 0.5000001 }
const UNIT = [1, 10, 100, 1000, 1e4, 1e6, 0.1, 0.01, 0.001, 1e-4, 1e-6, 60, 1 / 60, 24, 1 / 24, 7, 1 / 7, 30, 1 / 30, 0.36, 0.24, 0.03, 0.036, 0.024, 3.6, 2.4, 0.3, 1 / 0.36, 1 / 0.24, 1 / 0.03]
/** Can `n` be reached from the quoted numbers by one conversion, sum, difference, ratio, share or product? */
export function origin(n, from) {
  if (from.some((q) => near(n, q))) return 'quoted'
  for (const q of from) for (const u of UNIT) if (near(n, q * u)) return 'converted'
  for (const q of from) if (near(n, 100 - q) || near(n, 100 * (1 - q)) || (q > 32 && near(n, ((q - 32) * 5) / 9))) return 'complement'
  for (const a of from) for (const b of from) {
    for (const v of [a + b, a - b, a / b, (100 * a) / b, 100 - (100 * a) / b, (100 * a) / b - 100, (a + b) / 2]) if (Number.isFinite(v) && near(n, v)) return 'arithmetic'
    for (const u of UNIT) if (near(n, a * b * u) || (b && near(n, (a / b) * u))) return 'arithmetic'
  }
  return null
}

/** Every number the cited quotes offer, plus the serving sizes and our own counts. */
export function offered(rec, claims, also = []) {
  const cited = claims.map((k) => rec.claims[k]).filter(Boolean), src = (c) => rec.sources[c.source]
  return [...numbers(cited.map((c) => `${c.quote} ${c.at ?? ''} ${c.note ?? ''}`).join(' | '), true), ...cited.map((c) => src(c)?.year).filter(Boolean), ...also, ...cited.flatMap((c) => numbers(`${src(c)?.title ?? ''} ${src(c)?.ref ?? ''}`, true)), 360, 240, 30, 100, ...OURS]
}
const ADDRESS = /\b(?:CFR(?: parts?)?|sections?|parts?)\s+\d[\d.]*(?:\([a-z0-9]+\))*(?:(?:,| and| or)+\s+\d+(?:\.\d+)?(?:\([a-z0-9]+\))*(?!\s*(?:%|mg|g\b|µg|people|°)))*/g
/** Each number in a sentence with where it came from, or null. The number of a rule is an address, not a measurement. */
export const trace = (text, from) => numbers(text.replace(ADDRESS, '')).filter((n) => !(Number.isInteger(n) && n <= 3)).map((n) => [n, origin(n, from)])

const ratings = existsSync(join(R, 'ratings.json')) ? read('ratings.json').cells : {}, teases = existsSync(join(R, 'teases.json')) ? read('teases.json') : {}
function* sentences(rec, map) {
  const walk = function* (x, path) {
    if (!x || typeof x !== 'object') return
    if (Array.isArray(x)) { for (const [i, v] of x.entries()) yield* walk(v, `${path}[${v?.id ?? i}]`); return }
    if (typeof x.text === 'string' && Array.isArray(x.claims)) yield { path, text: x.text, claims: x.claims, also: [x.amount, x.min, x.max, x.typical].filter((v) => typeof v === 'number') }
    if (typeof x.job === 'string' && Array.isArray(x.claims)) yield { path, text: x.job, claims: x.claims, also: [] }
    if (typeof x.result === 'string' && Array.isArray(x.claims)) yield { path, text: `${x.result} ${x.dose ?? ''}`, claims: x.claims, also: [] }
    for (const [k, v] of Object.entries(x)) if (!['claims', 'sources', 'searches', 'unknowns'].includes(k)) yield* walk(v, path ? `${path}.${k}` : k)
  }
  yield* walk(rec, ''); if (map) yield* walk(map, 'serving')
  if (teases[rec.id]) yield { path: 'card line', text: teases[rec.id], claims: rec.hook.claims, also: [] }
  for (const [b, row] of Object.entries(ratings[rec.id] ?? {})) for (const [c, x] of Object.entries(row ?? {})) yield { path: `rating ${b} ${c}`, text: x.why, claims: x.claims ?? [], also: [rec.briefs[b]?.use.amount].filter((v) => typeof v === 'number') }
}

if (process.argv[1] === import.meta.filename) {
  const show = process.argv.includes('--show'), want = process.argv.slice(2).filter((a) => a !== '--show'), ids = readdirSync(join(R, 'plants')).filter((f) => f.endsWith('.json')).map((f) => f.slice(0, -5)).filter((i) => !want.length || want.includes(i)), tally = {}
  let open = 0
  for (const id of ids) {
    const rec = read(`plants/${id}.json`), map = existsSync(join(R, `serving/${id}.json`)) ? read(`serving/${id}.json`) : null
    for (const s of sentences(rec, map)) {
      for (const [n, o] of trace(s.text, offered(rec, s.claims, s.also))) {
        tally[o ?? 'none'] = (tally[o ?? 'none'] ?? 0) + 1; if (!o) open++
        if (!o || (show && o !== 'quoted')) console.log(`${o ? o : 'NO ORIGIN'}  ${id}  ${s.path}\n   ${n} in “${s.text}”\n   cites ${s.claims.join(', ')}`)
      }
    }
  }
  console.log(Object.entries(tally).map(([k, v]) => `${v} ${k}`).join(', ')); process.exit(open ? 1 : 0)
}
