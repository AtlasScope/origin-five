#!/usr/bin/env node
// Turn the reviewed records in research/ into the data the app ships.
// Usage: node research/tools/compile.mjs [--check]    --check fails if the committed output is stale
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { delivery, gate, human, openField, supply } from '../../src/engine/criteria.ts'
import { originFive } from '../../src/engine/robust.ts'
import { BRIEFS, DEFAULTS } from '../../src/engine/types.ts'
import { DAILY_VALUE, percentDV } from '../../src/engine/units.ts'
import { ROSTER } from '../../src/data/roster.ts'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..'), R = join(ROOT, 'research'), OUT = join(ROOT, 'src/data')
const read = (p, or) => (existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : or)
const fmt = (n) => (n >= 100 ? Math.round(n).toLocaleString('en-US') : String(+n.toPrecision(3)))
const people = (n) => (n === 1 ? 'One' : n === 2 ? 'Two' : n === 3 ? 'Three' : n === 4 ? 'Four' : n === 5 ? 'Five' : String(n))
const MASS = new Set(['g/100 g', 'mg/100 g', 'µg/100 g', 'mg/g', 'µg/g', 'mg/kg', 'g/kg', '%', 'ppm'])

/** The US document that decides whether this form may be used in this product. An open one wins, then the closest miss. */
export function gateFor(rec, brief) {
  const b = rec.briefs?.[brief]; if (!b) return gate('none-found', 'Not used in this product')
  const all = rec.regulatory.filter((r) => r.market === 'US' && r.briefs.includes(brief)), same = all.filter((r) => r.form === b.form), pool = same.length ? same : all
  const order = ['not-permitted', 'listed', 'no-questions', 'conventional', 'other-use', 'withdrawn', 'crop-only', 'none-found']
  const best = [...pool].sort((x, y) => order.indexOf(x.status) - order.indexOf(y.status))[0]
  return best ? gate(best.status, best.cite) : gate('none-found', 'No US document found for this form')
}

/** Best nutrient in one serving at the low end of what was measured in the same form. */
export function best(rec, brief, map) {
  const b = rec.briefs[brief], grams = b?.use.amount, items = []
  for (const id of map?.same ?? []) {
    const m = rec.measurements.find((x) => x.id === id); if (!m?.nutrient || !MASS.has(m.unit) || grams == null) continue
    const low = m.min ?? m.typical ?? m.max, high = m.max ?? m.typical ?? m.min
    items.push({ id, nutrient: m.nutrient, what: DAILY_VALUE[m.nutrient].label, unit: m.unit, low, high, lowDV: percentDV(m.nutrient, low, m.unit, grams), highDV: percentDV(m.nutrient, high, m.unit, grams) })
  }
  return items.sort((x, y) => y.lowDV - x.lowDV)
}
/** Turn one plant's evidence map into what the computed criteria need for one brief. The rules are in PROTOCOL.md; the map only says which study used which form. */
export function mapFor(rec, brief, map) {
  const b = rec.briefs?.[brief]; if (!b || !map) return null
  const missing = rec.human.filter((h) => !map.trials.some((t) => h.claims.includes(t.claim))); if (missing.length) throw new Error(`${rec.id}: ${missing.length} human studies are not mapped (${missing.map((h) => h.claims[0]).join(', ')})`)
  const use = b.use.amount, form = b.form, s = { sameForm: 0, sameFavorable: 0, relatedForm: 0, relatedFavorable: 0, other: 0, fits: null, searched: true }
  for (const h of rec.human) {
    const t = map.trials.find((q) => h.claims.includes(q.claim))
    if (!h.controlled || t.kind !== 'repeated') { s.other++; continue }
    const good = h.result === 'favorable'
    if (t.form !== form) { s.relatedForm++; s.relatedFavorable += good } else { s.sameForm++; s.sameFavorable += good; if (good && t.grams != null && use != null) s.fits = s.fits === true || t.grams <= 2 * use }
  }
  const here = map.briefs?.[brief] ?? {}
  return { same: Object.entries(map.measures).filter(([, f]) => f === form).map(([m]) => m), human: s, supplyGrade: map.supplyGrade, marks: here.marks ?? [], look: here.look ?? null }
}
const readGrade = (rec, claims) => (claims.every((c) => rec.sources[rec.claims[c].source].read !== 'abstract') ? 'B' : 'C')

export function cellsFor(rec, brief, rated, map, labels) {
  const b = rec.briefs?.[brief]; if (!b || !rated) return { cells: null, why: {} }
  const why = {}, cell = (k) => { why[k] = rated[k].why; return { points: rated[k].points, grade: rated[k].points === null ? null : rated[k].grade } }
  const cells = { function: cell('function'), stability: cell('stability'), handling: cell('handling') }
  const top = best(rec, brief, map)[0], m = top && rec.measurements.find((x) => x.id === top.id)
  cells.delivery = delivery(top ? top.lowDV : null, m ? readGrade(rec, m.claims) : null, b.use.basis)
  why.delivery = !top ? (b.use.amount == null ? 'Nobody has published a workable amount, so nutrients per serving cannot be worked out.' : 'No nutrient has been measured in the form this product would use.')
    : `${fmt(b.use.amount)} g brings at least ${top.lowDV < 1 ? 'under 1%' : `${fmt(top.lowDV)}%`} of a Daily Value of ${top.what.toLowerCase()}, using the lowest lot measured.`
  const h = map?.human; cells.human = h ? human(h) : { points: null, grade: null }
  why.human = h ? humanWhy(h) : 'Not searched.'
  const f = rec.supplyFacts; cells.supply = supply(f, map?.supplyGrade ?? 'D'); why.supply = supplyWhy(f)
  cells.open = openField(labels); why.open = labels === 0 ? 'None of 466,727 US packaged foods names it.' : `${labels.toLocaleString('en-US')} of 466,727 US packaged foods ${labels === 1 ? 'names' : 'name'} it.`
  return { cells, why }
}
function humanWhy(h) {
  if (h.sameForm) return `${people(h.sameForm)} controlled ${h.sameForm === 1 ? 'trial' : 'trials'} of this form, ${h.sameFavorable === 0 ? 'none favorable' : h.sameFavorable === h.sameForm ? (h.sameForm === 1 ? 'favorable' : 'all favorable') : `${h.sameFavorable} favorable`}.${h.sameFavorable > 0 && h.fits === false ? ' The dose that worked does not fit in two servings.' : ''}`
  if (h.relatedForm) return `Trials used a related form, not this one, so they count for one point.`
  return h.other ? 'Only single-dose, uncontrolled or very small studies in people.' : 'We searched and found no study in people.'
}
function supplyWhy(f) {
  const where = f.countries ? `in ${f.countries} ${f.countries === 1 ? 'country' : 'countries'}` : 'in an unknown number of countries'
  if (f.commercial === false) return 'No commercial supply found.'
  if (f.harvest === 'unknown' && f.commercial === null) return 'Nothing published on supply.'
  return `${f.harvest === 'wild' ? 'Gathered from the wild' : f.harvest === 'mixed' ? 'Farmed and gathered' : f.harvest === 'cultivated' ? 'Farmed' : 'Sold'} ${where}${f.tonnes ? `, about ${f.tonnes.toLocaleString('en-US')} t ${f.tonnesYear ? `in ${f.tonnesYear}` : 'a year'}` : ', with no published tonnage'}${f.scarcity ? '. Scarcity is documented' : ''}.`
}

/** Everything one exhibit page needs, with sources numbered in reading order. */
export function exhibitFor(rec, { review = null, lib = {}, why = {}, bench = {}, extra = {} }) {
  const used = [], see = (list) => { for (const c of list ?? []) if (rec.claims[c] && !used.includes(c)) used.push(c) }
  see(rec.hook.claims); see(rec.summary.claims); rec.otherNames.slice(0, 4).forEach((x) => see(x.claims))
  for (const k of BRIEFS) { const b = rec.briefs[k]; if (b) for (const f of ['use', 'function', 'stability', 'handling', 'objection']) see(b[f]?.claims) }
  for (const k of ['compounds', 'measurements']) rec[k].forEach((x) => see(x.claims))
  for (const k of Object.keys(rec.behavior)) rec.behavior[k].forEach((x) => see(x.claims))
  for (const k of ['human', 'safety', 'regulatory', 'places', 'supply', 'tradition']) rec[k].forEach((x) => see(x.claims))
  for (const b of Object.values(bench)) { b.marks.forEach((m) => see(m.claims)); see(b.look?.claims) }
  review?.missed?.forEach((x) => see(x.claims))
  const claims = Object.fromEntries(used.map((c) => [c, rec.claims[c]])), sources = {}
  for (const c of used) { const id = rec.claims[c].source; sources[id] ??= sourceFor(rec.sources[id], lib) }
  const { schema, searches, supplyFacts, claims: _c, sources: _s, ...keep } = rec
  return { ...keep, places: rec.places.map(({ iso3, ...p }) => p), claims, sources, why, bench, review, ...extra }
}

/** Typographer's quotes for everything we wrote. Verbatim source quotes are never touched. */
const curl = (t) => t.replace(/(^|[\s(\[“])"/g, '$1“').replace(/"/g, '”').replace(/(^|[\s(\[“])'(?=\w)/g, '$1‘').replace(/'/g, '’')
function typeset(v, key = '') {
  if (typeof v === 'string') return ['id', 'form', 'claim', 'cite', 'search', 'date', 'url', 'nutrient', 'unit', 'shape', 'pattern'].includes(key) ? v : curl(v)
  if (Array.isArray(v)) return key === 'claims' || key === 'briefs' ? v : v.map((x) => typeset(x, key))
  return v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, k === 'claims' || k === 'sources' ? x : typeset(x, k)])) : v
}

/** Fold the pigment readings into an exhibit, so each one can show its own table row. */
function addColor(x, { claims, sources, ...keep }, lib) {
  const at = Object.fromEntries(Object.entries(x.sources).map(([k, s]) => [s.ref, k]))
  for (const [id, q] of Object.entries(claims)) {
    if (x.claims[id]) throw new Error(`color claim ${id} clashes with the record`)
    if (!at[q.ref]) { at[q.ref] = `color-${Object.keys(at).length + 1}`; x.sources[at[q.ref]] = sourceFor({ ref: q.ref, ...sources[q.ref] }, lib) }
    x.claims[id] = { source: at[q.ref], quote: q.quote, at: q.at, level: q.level }
  }
  x.color = keep
}
function sourceFor(s, lib) {
  const l = lib[s.ref] ?? {}
  return { type: s.type, ref: s.ref, read: s.read, title: l.title ?? s.title, year: l.year ?? s.year ?? null, url: l.url ?? '', ...(l.by && { by: l.by }), ...(l.where && { where: l.where.replace(/\s*\(.*\)$/, '').replace(/\.$/, '') }), ...(l.doi && { doi: l.doi }), ...(l.retracted && { retracted: true }) }
}

/** What the second readers did, for the method page. The most serious corrections come first. */
function methodFor(reviews) {
  const rank = ['wrong', 'overstated', 'missing', 'minor'], all = reviews.flatMap((r) => r.changes.map((c) => ({ id: r.id, severity: c.severity, field: c.field, why: curl(c.why) })))
  const sum = (k) => reviews.reduce((t, r) => t + r[k], 0)
  return { plants: reviews.length, claimsChecked: sum('claimsChecked'), sourcesOpened: sum('sourcesOpened'), missed: reviews.reduce((t, r) => t + r.missed.length, 0),
    counts: Object.fromEntries(rank.map((s) => [s, all.filter((c) => c.severity === s).length])), verdicts: Object.fromEntries(reviews.map((r) => [r.id, r.verdict])), log: all.sort((a, b) => rank.indexOf(a.severity) - rank.indexOf(b.severity)) }
}

export function compile() {
  const lib = read(join(R, 'library.json'), { sources: {} }).sources, market = read(join(R, 'market.json')).plants, ratings = read(join(R, 'ratings.json'), { cells: {} }), serving = read(join(R, 'serving.json'), {}), shapes = read(join(R, 'shapes.json'), {}), first = read(join(R, 'first-sheets.json'), {}), team = read(join(R, 'redteam.json'), {}), color = read(join(R, 'color.json'), {})
  const files = {}, plants = [], seen = new Set(), reviews = []; let claims = 0
  for (const { id } of ROSTER) {
    const p = join(R, 'plants', `${id}.json`); if (!existsSync(p)) continue
    const rec = JSON.parse(readFileSync(p, 'utf8')), review = read(join(R, 'reviews', `${id}.json`), null), labels = market[id].labels, by = {}, why = {}, bench = {}
    for (const b of BRIEFS) {
      const map = mapFor(rec, b, serving[id]), c = cellsFor(rec, b, ratings.cells[id]?.[b], map, labels); by[b] = c.cells; why[b] = c.why
      if (rec.briefs[b] && map) bench[b] = { items: best(rec, b, map).slice(0, 3), marks: map.marks.map((m) => ({ ...m, grams: +m.grams })).sort((p, q) => p.grams - q.grams), look: map.look }
    }
    rec.compounds = rec.compounds.map((c) => ({ ...c, ...(shapes[id]?.[c.name] && { shape: shapes[id][c.name] }) }))
    const x = exhibitFor(rec, { review, lib, why, bench, extra: { first: first[id] ?? null, ...(team[id] && { redTeam: team[id] }) } })
    if (color[id]) addColor(x, color[id], lib)
    if (review) reviews.push(review)
    files[`plants/${id}.json`] = typeset(x); claims += Object.keys(x.claims).length; Object.values(x.sources).forEach((s) => seen.add(s.ref))
    plants.push({ id, hook: curl(rec.hook.text), labels, gate: Object.fromEntries(BRIEFS.map((b) => [b, gateFor(rec, b)])), cells: by,
      use: Object.fromEntries(BRIEFS.map((b) => { const u = rec.briefs[b]; return [b, u ? { form: rec.forms.find((f) => f.id === u.form)?.label ?? u.form, amount: u.use.amount, basis: u.use.basis, job: curl(u.job) } : null] })),
      counts: { claims: Object.keys(x.claims).length, sources: Object.keys(x.sources).length, trials: rec.human.length, changes: review?.changes.length ?? 0 } })
  }
  const entries = plants.map((p) => ({ id: p.id, name: p.id, benchmark: !!ROSTER.find((r) => r.id === p.id).benchmark, cells: p.cells, gate: p.gate }))
  files['index.json'] = { compiled: ratings.date ?? null, plants, five: originFive(entries, DEFAULTS, BRIEFS), totals: { sources: seen.size, claims } }
  files['method.json'] = methodFor(reviews)
  return files
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const files = compile(), check = process.argv.includes('--check'); let stale = 0
  mkdirSync(join(OUT, 'plants'), { recursive: true })
  for (const [name, data] of Object.entries(files)) { const text = JSON.stringify(data) + '\n', p = join(OUT, name); if (check) { if (!existsSync(p) || readFileSync(p, 'utf8') !== text) { stale++; console.log('stale:', name) } } else writeFileSync(p, text) }
  const extra = readdirSync(join(OUT, 'plants')).filter((f) => !files[`plants/${f}`]); if (extra.length) console.log('not from a record:', extra.join(', '))
  console.log(`${files['index.json'].plants.length} exhibits, ${files['index.json'].totals.claims} cited statements, ${files['index.json'].totals.sources} sources${check ? `, ${stale} stale` : ''}`)
  if (check && (stale || extra.length)) process.exit(1)
}
