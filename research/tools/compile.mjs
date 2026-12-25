#!/usr/bin/env node
// Turn the reviewed records in research/ into the data the app ships.
// Usage: node research/tools/compile.mjs [--check]    --check fails if the committed output is stale
import { existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { hueAt, lch } from '../../src/engine/color.ts'
import { delivery, gate, human, openField, supply } from '../../src/engine/criteria.ts'
import { originFive } from '../../src/engine/robust.ts'
import { BRIEFS, DEFAULTS } from '../../src/engine/types.ts'
import { DAILY_VALUE, mass, per100g, percentDV } from '../../src/engine/units.ts'
import { ROSTER } from '../../src/data/roster.ts'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..', '..'), R = join(ROOT, 'research'), OUT = join(ROOT, 'src/data')
const read = (p, or) => (existsSync(p) ? JSON.parse(readFileSync(p, 'utf8')) : or)
const fmt = (n) => (n >= 100 ? Math.round(n).toLocaleString('en-US') : String(+n.toPrecision(3)))
const lower = (s) => (/^[A-Z][a-z]/.test(s) ? s[0].toLowerCase() + s.slice(1) : s)
const people = (n) => (n === 1 ? 'One' : n === 2 ? 'Two' : n === 3 ? 'Three' : n === 4 ? 'Four' : n === 5 ? 'Five' : String(n))
const VOLUME = { 'g/L': 0.1, 'mg/L': 1e-4, 'mg/100 mL': 1e-3 }
const MASS = new Set(['g/100 g', 'mg/100 g', 'µg/100 g', 'mg/g', 'µg/g', 'mg/kg', 'g/kg', '%', 'ppm'])

/** The US document that decides whether this form may be used in this product. An open one wins, then the closest miss. */
export function gateFor(rec, brief) {
  const b = rec.briefs?.[brief]; if (!b) return gate('none-found', 'Not used in this product')
  const all = rec.regulatory.filter((r) => r.market === 'US' && r.briefs.includes(brief)), same = all.filter((r) => r.form === b.form), pool = same.length ? same : all
  const order = ['not-permitted', 'listed', 'no-questions', 'conventional', 'other-use', 'withdrawn', 'crop-only', 'none-found']
  const best = [...pool].sort((x, y) => order.indexOf(x.status) - order.indexOf(y.status))[0]
  return best ? gate(best.status, best.cite) : gate('none-found', 'No US document found for this form')
}

/** What one mapped row says per 100 g as used. Values per volume need a density, and dry-weight values need the moisture; without them the build stops. */
function asUsed(rec, m, how) {
  let k = 1, unit = m.unit
  if (VOLUME[unit]) { if (!(how.density > 0.7 && how.density < 1.6)) throw new Error(`${rec.id}: ${m.id} is per volume and needs a density in serving/${rec.id}.json`); k = VOLUME[unit] / how.density; unit = 'g/100 g' }
  else if (!MASS.has(unit)) throw new Error(`${rec.id}: ${m.id} is in ${unit}, which is not a nutrient concentration`)
  if (m.basis === 'dry') { if (typeof how.moisture !== 'number') throw new Error(`${rec.id}: ${m.id} is on dry weight and needs the moisture in serving/${rec.id}.json`); k *= 1 - how.moisture / 100 }
  const g = (v) => per100g(v * k, unit), low = m.min ?? m.typical ?? m.max, high = m.max ?? m.typical ?? m.min
  return { low: g(low), high: g(high), mean: m.min == null }
}
/**
 * Nutrients in one serving of the form this product uses. Every mapped study of a nutrient is pooled:
 * the weakest lot sets the low end and the strongest sets the high end, so mapping a flattering study can never raise a score.
 */
export function best(rec, brief, map) {
  const grams = rec.briefs[brief]?.use.amount, by = {}
  if (grams == null) return []
  for (const [id, how] of map?.same ?? []) {
    const m = rec.measurements.find((x) => x.id === id); if (!m?.nutrient) throw new Error(`${rec.id}: ${id} in serving/${rec.id}.json is not a nutrient measurement`)
    const v = asUsed(rec, m, how), n = (by[m.nutrient] ??= { ids: [], low: Infinity, high: 0, mean: false })
    if (v.low < n.low) { n.low = v.low; n.mean = v.mean } n.high = Math.max(n.high, v.high); n.ids.push(id)
  }
  return Object.entries(by).map(([nutrient, n]) => {
    const { label, unit } = DAILY_VALUE[nutrient], k = mass(1, 'g', unit)
    return { ids: n.ids, nutrient, what: label, unit: `${unit}/100 g`, low: tidy(n.low * k), high: tidy(n.high * k), mean: n.mean, lowDV: tidy(percentDV(nutrient, n.low, 'g/100 g', grams)), highDV: tidy(percentDV(nutrient, n.high, 'g/100 g', grams)) }
  }).sort((x, y) => y.lowDV - x.lowDV)
}
const tidy = (n) => +n.toPrecision(6)
const SERVE = { sparkling: 360, smoothie: 240, snack: 30 }
/** Every fault in an evidence map, in words. */
export function mapFaults(rec, map) {
  const out = [], forms = [...rec.forms.map((f) => f.id), 'other'], cited = (p, list, need = true) => { if (need && !list?.length) out.push(`${p}: needs a claim`); for (const c of list ?? []) if (!rec.claims[c]) out.push(`${p}: unknown claim ${c}`) }
  const text = (p, v, max) => { if (typeof v !== 'string' || !v.trim()) out.push(`${p}: text required`); else if (v.length > max) out.push(`${p}: ${v.length} characters, limit ${max}`); else if (/\u2014/.test(v)) out.push(`${p}: no em dashes`) }
  if (map.id !== rec.id) out.push('id does not match')
  for (const h of rec.human) if (!map.trials?.some((t) => h.claims.includes(t.claim))) out.push(`human study not mapped: ${h.claims[0]} (${h.text.slice(0, 60)}...)`)
  for (const t of map.trials ?? []) {
    const p = `trials ${t.claim}`; if (!rec.human.some((h) => h.claims.includes(t.claim))) out.push(`${p}: no human study cites this claim`)
    if (!forms.includes(t.form)) out.push(`${p}: form "${t.form}" is not one of ${forms.join(', ')}`); if (!['repeated', 'acute', 'uncontrolled', 'tiny'].includes(t.kind)) out.push(`${p}: kind`); if (t.grams !== null && !(t.grams > 0)) out.push(`${p}: grams of this form per day, or null`); text(`${p} why`, t.why, 160)
  }
  for (const m of rec.measurements) if (m.nutrient && !(m.id in (map.measures ?? {}))) out.push(`nutrient row not mapped: ${m.id} (${m.form})`)
  for (const [id, f] of Object.entries(map.measures ?? {})) { const m = rec.measurements.find((x) => x.id === id), how = typeof f === 'string' ? { form: f } : f; if (!m?.nutrient) { out.push(`measures ${id}: not a nutrient measurement`); continue } if (!forms.includes(how.form)) out.push(`measures ${id}: form "${how.form}"`); if (how.form !== 'other') try { asUsed(rec, m, how) } catch (e) { out.push(e.message) } }
  if (!['B', 'C', 'D'].includes(map.supplyGrade)) out.push('supplyGrade: B statistics, C journal or agency statement, D trade source'); text('supplyWhy', map.supplyWhy, 160)
  for (const b of BRIEFS) {
    const x = map.briefs?.[b]; if (!rec.briefs[b]) { if (x) out.push(`briefs.${b}: the record has no such brief`); continue } if (!x) { out.push(`briefs.${b}: missing`); continue }
    if (!Array.isArray(x.marks) || x.marks.length > 5) out.push(`briefs.${b}.marks: a list of up to five`)
    for (const [i, m] of (x.marks ?? []).entries()) { const p = `briefs.${b}.marks[${i}]`; if (!(m.grams > 0 && m.grams <= SERVE[b])) out.push(`${p}: grams per serving`); if (!['rule', 'panel', 'trial', 'process'].includes(m.kind)) out.push(`${p}: kind`); text(`${p}.label`, m.label, 36); text(`${p}.text`, m.text, 240); cited(p, m.claims) }
    const l = x.look; if (!l) { out.push(`briefs.${b}.look: missing`); continue } if (!/^#[0-9a-f]{6}$/i.test(l.hex ?? '') && typeof l.pH !== 'number') out.push(`briefs.${b}.look: hex color needed`)
    if (!['measured', 'photo', 'reported', 'drawn'].includes(l.basis)) out.push(`briefs.${b}.look.basis`); text(`briefs.${b}.look.word`, l.word, 28); text(`briefs.${b}.look.text`, l.text, 220); cited(`briefs.${b}.look`, l.claims, l.basis !== 'drawn')
  }
  return out
}
/** Turn one plant's evidence map into what the computed criteria need for one brief. The rules are in PROTOCOL.md; the map only says which study used which form. */
export function mapFor(rec, brief, map) {
  const b = rec.briefs?.[brief]; if (!b || !map) return null
  const faults = mapFaults(rec, map); if (faults.length) throw new Error(`${rec.id}: ${faults.join('; ')}`)
  const use = b.use.amount, form = b.form, s = { sameForm: 0, sameFavorable: 0, relatedForm: 0, relatedFavorable: 0, other: 0, fits: null, searched: true }
  for (const h of rec.human) {
    const t = map.trials.find((q) => h.claims.includes(q.claim))
    if (!h.controlled || t.kind !== 'repeated') { s.other++; continue }
    const good = h.result === 'favorable'
    if (t.form !== form) { s.relatedForm++; s.relatedFavorable += good } else { s.sameForm++; s.sameFavorable += good; if (good && t.grams != null && use != null) s.fits = s.fits === true || t.grams <= 2 * use }
  }
  const here = map.briefs?.[brief] ?? {}
  const same = Object.entries(map.measures).map(([m, f]) => [m, typeof f === 'string' ? { form: f } : f]).filter(([, f]) => f.form === form)
  // Cite the studies the sentence is about: this form if there were any, then a related form, then the rest.
  const kind = (t, h) => (!h.controlled || t.kind !== 'repeated' ? 'other' : t.form === form ? 'same' : 'related'), about = s.sameForm ? 'same' : s.relatedForm ? 'related' : 'other'
  s.claims = map.trials.filter((t) => kind(t, rec.human.find((h) => h.claims.includes(t.claim))) === about).map((t) => t.claim).slice(0, 5)
  return { same, human: s, supplyGrade: map.supplyGrade, marks: here.marks ?? [], look: here.look ?? null }
}
const readGrade = (rec, claims) => (claims.every((c) => rec.sources[rec.claims[c].source].read !== 'abstract') ? 'B' : 'C')

export function cellsFor(rec, brief, rated, map, labels) {
  const b = rec.briefs?.[brief]; if (!b || !rated) return { cells: null, why: {}, cites: {} }
  const why = {}, cites = {}, cell = (k) => { why[k] = rated[k].why; cites[k] = rated[k].claims ?? b[k]?.claims ?? []; return { points: rated[k].points, grade: rated[k].points === null ? null : rated[k].grade } }
  const cells = { function: cell('function'), stability: cell('stability'), handling: cell('handling') }
  const top = best(rec, brief, map)[0], rows = top ? rec.measurements.filter((x) => top.ids.includes(x.id)) : []
  // A single published average hides the weak lots, so it cannot earn better than C.
  cells.delivery = delivery(top ? top.lowDV : null, top ? (top.mean ? 'C' : readGrade(rec, rows.flatMap((m) => m.claims))) : null, b.use.basis)
  why.delivery = !top ? (b.use.amount == null ? 'We found no published amount for this product, so nutrients per serving cannot be worked out.' : 'We found no nutrient measured in the form this product would use.')
    : `${fmt(b.use.amount)} g brings ${top.lowDV < 1 ? 'under 1%' : `${top.mean ? 'about' : 'at least'} ${fmt(top.lowDV)}%`} of a Daily Value of ${lower(top.what)}, using ${top.mean ? 'the only average published' : 'the lowest value measured'}.`
  cites.delivery = [...new Set([...rows.flatMap((m) => m.claims), ...(b.use.amount == null ? [] : b.use.claims)])]
  const h = map?.human; cells.human = h ? human(h) : { points: null, grade: null }
  why.human = h ? humanWhy(h) : 'Not searched.'; cites.human = h?.claims ?? []
  const f = rec.supplyFacts; cells.supply = supply(f, map?.supplyGrade ?? 'D'); why.supply = supplyWhy(f); cites.supply = f.claims
  cells.open = openField(labels); why.open = labels === 0 ? 'None of 466,727 US packaged foods names it.' : `${labels.toLocaleString('en-US')} of 466,727 US packaged foods ${labels === 1 ? 'names' : 'name'} it.`
  return { cells, why, cites }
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

/** A measurement as the page shows it: its real unit in place of the code "other", and every missing value an explicit null. */
export const measured = ({ unitText, ...m }) => ({ ...m, unit: m.unit === 'other' ? unitText : m.unit, min: m.min ?? null, max: m.max ?? null, typical: m.typical ?? null })

/** Everything one exhibit page needs, with sources numbered in reading order. */
export function exhibitFor(rec, { review = null, lib = {}, why = {}, cites = {}, bench = {}, extra = {} }) {
  const used = [], see = (list) => { for (const c of list ?? []) if (rec.claims[c] && !used.includes(c)) used.push(c) }
  see(rec.hook.claims); see(rec.summary.claims); rec.otherNames.slice(0, 4).forEach((x) => see(x.claims))
  for (const k of BRIEFS) { const b = rec.briefs[k]; if (b) for (const f of ['use', 'function', 'stability', 'handling', 'objection']) see(b[f]?.claims) }
  for (const c of Object.values(cites)) for (const list of Object.values(c)) see(list)
  for (const k of ['compounds', 'measurements']) rec[k].forEach((x) => see(x.claims))
  for (const k of Object.keys(rec.behavior)) rec.behavior[k].forEach((x) => see(x.claims))
  for (const k of ['human', 'safety', 'regulatory', 'places', 'supply', 'tradition']) rec[k].forEach((x) => see(x.claims))
  for (const b of Object.values(bench)) { b.marks.forEach((m) => see(m.claims)); see(b.look?.claims) }
  extra.fading?.rows.forEach((r) => see(r.claims)); extra.fading?.left.forEach((r) => see(r.claims))
  // A paper opened two ways (its page and its PDF, say) is one source, read as well as the better reading.
  const claims = {}, sources = {}, same = {}, READ = ['abstract', 'page', 'full text']
  for (const c of used) {
    let id = rec.claims[c].source; const s = sourceFor(rec.sources[id], lib), names = [s.url, work(s)].filter(Boolean), twin = names.map((n) => same[n]).find((x) => x && x !== id)
    if (twin) { const kept = sources[twin]; sources[twin] = READ.indexOf(s.read) > READ.indexOf(kept.read) ? { ...kept, ...s } : { ...s, ...kept }; id = twin } else sources[id] ??= s
    for (const n of names) same[n] ??= id
    claims[c] = id === rec.claims[c].source ? rec.claims[c] : { ...rec.claims[c], source: id }
  }
  const { schema, searches, supplyFacts, claims: _c, sources: _s, ...keep } = rec
  return { ...keep, measurements: rec.measurements.map(measured), places: rec.places.map(({ iso3, ...p }) => p), claims, sources, why, cites, bench, review: review && { ...review, missed: review.missed.length }, ...extra }
}

/** Typographer's quotes and true minus signs for everything we wrote. Verbatim source quotes are never touched. */
export const curl = (t) => t.replace(/(^|[\s(\[“])-(?=\.?\d)/g, '$1−').replace(/(^|[\s(\[“])"/g, '$1“').replace(/"/g, '”').replace(/(^|[\s(\[“])'(?=\w)/g, '$1‘').replace(/'/g, '’')
function typeset(v, key = '') {
  if (typeof v === 'string') return ['id', 'form', 'claim', 'cite', 'search', 'date', 'url', 'nutrient', 'unit', 'shape', 'pattern'].includes(key) ? v : curl(v)
  if (Array.isArray(v)) return key === 'claims' || key === 'briefs' ? v : v.map((x) => typeset(x, key))
  return v && typeof v === 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, k === 'claims' || k === 'sources' || k === 'cites' ? x : typeset(x, k)])) : v
}

/** Fold claims kept outside a record (pigment readings, storage tests) into its exhibit, so each one can show its own sentence. */
function fold(x, claims, sources, lib) {
  const at = Object.fromEntries(Object.entries(x.sources).map(([k, s]) => [s.ref, k]))
  for (const [id, q] of Object.entries(claims)) {
    if (x.claims[id]) throw new Error(`${x.id}: claim ${id} clashes with the record`)
    if (!at[q.ref]) { at[q.ref] = `more-${Object.keys(at).length + 1}`; x.sources[at[q.ref]] = sourceFor({ ref: q.ref, ...sources[q.ref] }, lib) }
    x.claims[id] = { source: at[q.ref], quote: q.quote, at: q.at, level: q.level, ...(q.note && { note: q.note }) }
  }
}
const FADE = { half: 1, range: 2, between: 2, longer: 1, less: 1 }
/** The storage tests drawn on one exhibit, checked. `math` stays in the research file, where it shows how a day count was worked out. */
export function fadingFor(rec, data) {
  const rows = data.rows.filter((r) => r.plant === rec.id), left = data.left_out.filter((r) => r.plant === rec.id), own = data.claims[rec.id] ?? {}
  for (const r of [...rows, ...left]) for (const c of r.claims) if (!rec.claims[c] && !own[c]) throw new Error(`fading.json, ${rec.id}: unknown claim ${c}`)
  for (const r of rows) if (!r.claims.length || FADE[r.kind] !== r.days.length || r.days.some((d, i) => !(d > (r.days[i - 1] ?? 0)))) throw new Error(`fading.json, ${rec.id}: ${r.medium} needs a kind, its days in order and a claim`)
  return rows.length ? { rows: rows.map(({ plant, math, ...r }) => r), left: left.map(({ plant, ...r }) => r) } : null
}
/** Tests that put several plants through one product in one lab. Each exhibit gets the ones its plant was in. */
export function sideFor(id, data) {
  const tests = data.tests.filter((t) => t.plants.includes(id))
  for (const t of tests) {
    const cited = [...t.claims, ...t.note.claims, ...(t.also?.claims ?? []), ...t.panels.flatMap((p) => p.claims)], lost = cited.filter((c) => !data.claims[c]); if (lost.length) throw new Error(`side.json, ${t.id}: unknown claim ${lost.join(', ')}`)
    for (const p of t.panels) { const mine = p.rows.filter((r) => r.plant).map((r) => r.plant); if (t.plants.some((k) => !mine.includes(k)) || mine.some((k) => !t.plants.includes(k))) throw new Error(`side.json, ${t.id}: ${p.name} does not show the plants it lists`); if (p.rows.some((r) => [...r.left, ...(r.deep ?? [])].some((v) => !(v >= 0 && v <= 100)))) throw new Error(`side.json, ${t.id}: a share outside 0 to 100`) }
  }
  return tests.length ? { tests, claims: Object.fromEntries([...new Set(tests.flatMap((t) => [...t.claims, ...t.note.claims, ...(t.also?.claims ?? []), ...t.panels.flatMap((p) => p.claims)]))].map((c) => [c, data.claims[c]])) } : null
}
/** A journal's own name, without the translations and subtitles that library catalogs add to it. */
export const journal = (t) => t.replace(/\s*\(.*\)$/, '').replace(/ = (Journal .*)$/, ' [$1]').replace(/ [=:] .*$/, '').replace(' + [i.e. und] ', ' und ').replace(/\. (?:Food science \+|Internationale ).*$/, '').replace(/(Part [A-Z]),.*$/, '$1').replace(/\.$/, '')
/** Catalog titles arrive with stray line breaks, gaps inside brackets and, now and then, in capitals. */
export const titled = (t) => { const s = t.replace(/\s+/g, ' ').replace(/\( /g, '(').replace(/ \)/g, ')').trim(); return /\p{Ll}/u.test(s) ? s : s.slice(0, 1) + s.slice(1).toLowerCase() }
/** Surnames filed in capitals, but not the initials after them or an agency's own letters. */
export const authored = (t) => t.replace(/\p{Lu}{4,}(?: \p{Lu}{4,})*(?= \p{Lu}{1,3}(?![\p{L}]))/gu, (names) => names.split(' ').map((w) => w[0] + w.slice(1).toLowerCase()).join(' '))
/** One work, whatever address it was opened at. */
const work = (s) => `${s.title.toLowerCase().replace(/[^\p{L}\p{N}]+/gu, ' ').trim()}, ${s.year}`
function sourceFor(s, lib) {
  const l = lib[s.ref] ?? {}
  return { type: s.type, ref: s.ref, read: s.read, title: titled(l.title ?? s.title), year: l.year ?? s.year ?? null, url: l.url ?? '', ...(l.by && { by: authored(l.by) }), ...(l.where && { where: journal(l.where) }), ...(l.doi && { doi: l.doi }), ...(l.retracted && { retracted: true }) }
}

const sheet = (s) => s ? { date: s.date, place: s.place, collector: s.collector, herbarium: s.herbarium, catalog: s.catalog, url: s.url, sure: s.sure, ...(s.note && { note: s.note }) } : null

/** What the second readers did, for the method page. The most serious corrections come first. */
function methodFor(reviews) {
  const rank = ['wrong', 'overstated', 'missing', 'minor'], all = reviews.flatMap((r) => r.changes.map((c) => ({ id: r.id, severity: c.severity, field: c.field, why: curl(c.why) })))
  const sum = (k) => reviews.reduce((t, r) => t + r[k], 0)
  return { plants: reviews.length, claimsChecked: sum('claimsChecked'), sourcesOpened: sum('sourcesOpened'), missed: reviews.reduce((t, r) => t + r.missed.length, 0),
    counts: Object.fromEntries(rank.map((s) => [s, all.filter((c) => c.severity === s).length])), verdicts: Object.fromEntries(reviews.map((r) => [r.id, r.verdict])), log: all.sort((a, b) => rank.indexOf(a.severity) - rank.indexOf(b.severity)) }
}

export function compile() {
  const lib = read(join(R, 'library.json'), { sources: {} }).sources, market = read(join(R, 'market.json')).plants, ratings = read(join(R, 'ratings.json'), { cells: {} }), shapes = read(join(R, 'shapes.json'), {}), first = read(join(R, 'first-sheets.json'), { sheets: {} }).sheets, team = read(join(R, 'redteam.json'), {}), teases = read(join(R, 'teases.json'), {}), color = read(join(R, 'color.json'), {}), storage = read(join(R, 'fading.json'), { rows: [], left_out: [], claims: {}, sources: {} }), side = read(join(R, 'side.json'), { tests: [], sources: {}, claims: {} })
  const files = {}, plants = [], seen = new Set(), reviews = [], more = {}; let claims = 0
  for (const { id } of ROSTER) {
    const p = join(R, 'plants', `${id}.json`); if (!existsSync(p)) continue
    const rec = JSON.parse(readFileSync(p, 'utf8')), review = read(join(R, 'reviews', `${id}.json`), null), map = read(join(R, 'serving', `${id}.json`), null), labels = market[id].labels, by = {}, why = {}, cites = {}, bench = {}
    for (const b of BRIEFS) {
      const m = mapFor(rec, b, map), c = cellsFor(rec, b, ratings.cells[id]?.[b], m, labels); by[b] = c.cells; why[b] = c.why; cites[b] = c.cites
      if (rec.briefs[b] && m) bench[b] = { items: best(rec, b, m).slice(0, 3), marks: m.marks.map((k) => ({ ...k, grams: +k.grams })).sort((p, q) => p.grams - q.grams), look: m.look }
    }
    for (const t of team[id] ?? []) { const lost = t.claims.filter((k) => !rec.claims[k]); if (!t.claims.length || lost.length || !BRIEFS.includes(t.brief)) throw new Error(`redteam.json, ${id}: every objection needs a brief and claims from the record. Unknown: ${lost.join(', ') || 'none cited'}`) }
    rec.compounds = rec.compounds.map((c) => ({ ...c, ...(shapes[id]?.[c.name] && { shape: shapes[id][c.name] }) }))
    const fading = fadingFor(rec, storage), x = exhibitFor(rec, { review, lib, why, cites, bench, extra: { first: sheet(first[id]), ...(team[id] && { redTeam: team[id] }), ...(fading && { fading }) } })
    if (color[id]) { const { claims: said, sources, ...keep } = color[id]; fold(x, said, sources, lib); x.color = keep }
    fold(x, storage.claims[id] ?? {}, storage.sources, lib)
    const beside = sideFor(id, side); if (beside) { fold(x, beside.claims, side.sources, lib); x.side = beside.tests.map(({ plants, ...t }) => t) }
    for (const b of Object.values(x.bench)) if (b.look?.pH !== undefined) b.look = { ...b.look, hex: lch(38, 52, hueAt(color[id].points, b.look.pH).hue) }
    more[id] = Object.fromEntries(BRIEFS.map((b) => [b, rec.briefs[b] && { objection: curl(rec.briefs[b].objection.text), pilot: curl(rec.briefs[b].pilot), look: x.bench[b]?.look ? { hex: x.bench[b].look.hex, word: x.bench[b].look.word, basis: x.bench[b].look.basis } : null }]))
    if (review) reviews.push(review)
    files[`plants/${id}.json`] = typeset(x); claims += Object.keys(x.claims).length; Object.values(x.sources).forEach((s) => seen.add(work(s)))
    plants.push({ id, hook: curl(rec.hook.text), tease: curl(teases[id] ?? rec.hook.text), labels, gate: Object.fromEntries(BRIEFS.map((b) => [b, gateFor(rec, b)])), cells: by,
      use: Object.fromEntries(BRIEFS.map((b) => { const u = rec.briefs[b]; return [b, u ? { form: rec.forms.find((f) => f.id === u.form)?.label ?? u.form, amount: u.use.amount, basis: u.use.basis, job: curl(u.job) } : null] })),
      counts: { claims: Object.keys(x.claims).length, sources: Object.keys(x.sources).length, trials: rec.human.length, changes: review?.changes.length ?? 0 } })
  }
  const entries = plants.map((p) => ({ id: p.id, name: p.id, benchmark: !!ROSTER.find((r) => r.id === p.id).benchmark, cells: p.cells, gate: p.gate }))
  files['index.json'] = { compiled: ratings.date ?? null, plants, five: originFive(entries, DEFAULTS, BRIEFS).map((f) => ({ ...f, ...more[f.id][f.brief] })), totals: { sources: seen.size, claims } }
  files['fading.json'] = [...new Set(storage.rows.map((r) => r.plant))].map((id) => ({ id, marks: storage.rows.filter((r) => r.plant === id).map(({ kind, days, projected }) => ({ kind, days, ...(projected && { projected }) })) }))
  files['method.json'] = { ...methodFor(reviews), ...(ratings.agreement && { raters: ratings.agreement }) }
  return files
}

/** One plant on its own: faults in its map, then what the published rules make of it. Writes nothing. */
function showOne(id) {
  const rec = JSON.parse(readFileSync(join(R, 'plants', `${id}.json`), 'utf8')), map = read(join(R, 'serving', `${id}.json`), null), labels = read(join(R, 'market.json')).plants[id].labels
  if (!map) return console.log(`No research/serving/${id}.json yet`), 1
  const faults = mapFaults(rec, map); if (faults.length) return faults.forEach((f) => console.log('ERROR', f)), 1
  const blank = { points: null, grade: null, why: '' }
  for (const b of BRIEFS) {
    if (!rec.briefs[b]) { console.log(`${b}: not used`); continue }
    const m = mapFor(rec, b, map), { cells, why } = cellsFor(rec, b, { function: blank, stability: blank, handling: blank }, m, labels), g = gateFor(rec, b)
    console.log(`\n${b} (${rec.briefs[b].form}, ${rec.briefs[b].use.amount ?? 'no amount'} g)\n  food use: ${g.state}, ${g.status}, ${g.cite}`)
    for (const k of ['delivery', 'human', 'supply', 'open']) console.log(`  ${k}: ${cells[k].points === null ? 'unknown' : +cells[k].points.toFixed(2)} ${cells[k].grade ?? ''}  ${why[k]}`)
    for (const i of best(rec, b, m)) console.log(`    ${i.what}: ${fmt(i.low)} to ${fmt(i.high)} ${i.unit}, ${fmt(i.lowDV)}% to ${fmt(i.highDV)}% of a Daily Value${i.mean ? ' (average only)' : ''}`)
  }
  return 0
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href && process.argv.includes('--plant')) process.exit(showOne(process.argv[process.argv.indexOf('--plant') + 1]))
if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const files = compile(), check = process.argv.includes('--check'); let stale = 0
  mkdirSync(join(OUT, 'plants'), { recursive: true })
  for (const [name, data] of Object.entries(files)) { const text = JSON.stringify(data) + '\n', p = join(OUT, name); if (check) { if (!existsSync(p) || readFileSync(p, 'utf8') !== text) { stale++; console.log('stale:', name) } } else writeFileSync(p, text) }
  const blank = Object.entries(files).filter(([n]) => n.startsWith('plants/')).flatMap(([n, x]) => Object.values(x.sources).filter((s) => !s.url).map((s) => `${n.slice(7, -5)} ${s.ref}`)); if (blank.length) console.log(`${blank.length} sources have no link yet. Run research/tools/library.py: ${blank.slice(0, 4).join(', ')}${blank.length > 4 ? ' ...' : ''}`)
  const extra = readdirSync(join(OUT, 'plants')).filter((f) => !files[`plants/${f}`]); if (extra.length) console.log('not from a record:', extra.join(', '))
  console.log(`${files['index.json'].plants.length} exhibits, ${files['index.json'].totals.claims} cited statements, ${files['index.json'].totals.sources} sources${check ? `, ${stale} stale` : ''}`)
  if (check && (stale || extra.length)) process.exit(1)
}
