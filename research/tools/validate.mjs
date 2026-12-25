#!/usr/bin/env node
// Structural rules for research/plants/*.json. Usage: node research/tools/validate.mjs [file...]
import { readFileSync, readdirSync } from 'node:fs'
import { pathToFileURL } from 'node:url'

export const BRIEFS = ['sparkling', 'smoothie', 'snack']
export const SUBJECTS = ['whole food', 'extract', 'finished serving']
export const LEVELS = ['composition', 'process', 'in vitro', 'animal', 'human', 'regulatory', 'market', 'history', 'sensory']
export const BASES = ['fresh', 'dry', 'as sold', 'solution', 'not stated']
export const STATUSES = ['listed', 'no-questions', 'conventional', 'other-use', 'withdrawn', 'crop-only', 'none-found', 'not-permitted']
export const NUTRIENTS = ['vitaminC', 'fiber', 'potassium', 'iron', 'calcium', 'magnesium', 'manganese', 'copper', 'zinc', 'vitaminA', 'vitaminE', 'vitaminK', 'folate', 'protein', 'vitaminB12']
export const UNITS = ['g/100 g', 'mg/100 g', 'µg/100 g', 'mg/g', 'µg/g', 'mg/kg', 'g/kg', 'g/L', 'mg/L', 'mg/100 mL', '%', '°Brix', 'pH', 'nm', 'days', 'hours', 'min', 'ppm', 'CFU/g', 'kcal/100 g', 'U/g', 'g', 'mg', 'other']
const BANNED = /superfood|powerhouse|\bboasts?\b|\brich in\b|may help|natural goodness|nature's|treasure trove|\bdelve|tapestry|\u2014/i

export function validate(r, file = '') {
  const errors = [], warn = []
  const bad = (p, m) => errors.push(`${p}: ${m}`)
  const claims = r.claims ?? {}, sources = r.sources ?? {}
  const used = new Set()
  const str = (p, v, max, min = 2) => {
    if (typeof v !== 'string' || v.trim().length < min) return bad(p, 'text required')
    if (v.length > max) bad(p, `${v.length} characters, limit ${max}`)
    const b = v.match(BANNED); if (b) bad(p, `banned wording or em dash: "${b[0]}"`)
  }
  const cite = (p, list, need = true) => {
    if (!Array.isArray(list)) return bad(p, 'claims array required')
    if (need && !list.length) bad(p, 'needs at least one claim')
    for (const c of list) { used.add(c); if (!claims[c]) bad(p, `unknown claim ${c}`) }
  }
  const one = (p, v, set) => { if (!set.includes(v)) bad(p, `"${v}" must be one of: ${set.join(', ')}`) }
  const list = (p, v) => { if (!Array.isArray(v)) { bad(p, 'array required'); return [] } return v }

  if (r.schema !== 1) bad('schema', 'must be 1')
  if (!/^[a-z-]+$/.test(r.id ?? '')) bad('id', 'kebab-case id required')
  if (file && !file.endsWith(`/${r.id}.json`) && file !== `${r.id}.json`) bad('id', 'must match the file name')
  str('common', r.common, 40); str('scientific', r.scientific, 80); str('family', r.family, 40); str('foodPart', r.foodPart, 40)
  for (const [k, max] of [['hook', 170], ['summary', 360]]) { str(`${k}.text`, r[k]?.text, max, 20); cite(`${k}.claims`, r[k]?.claims) }
  list('otherNames', r.otherNames).forEach((x, i) => { str(`otherNames[${i}].name`, x.name, 40); str(`otherNames[${i}].where`, x.where, 40); cite(`otherNames[${i}]`, x.claims) })
  const forms = list('forms', r.forms).map((x, i) => { str(`forms[${i}].label`, x.label, 60); cite(`forms[${i}]`, x.claims ?? [], false); return x.id })
  if (!forms.length) bad('forms', 'at least one purchasable or testable form')
  if (!list('places', r.places).length) warn.push('places: no production region recorded')
  r.places?.forEach((x, i) => {
    const p = `places[${i}]`; str(`${p}.place`, x.place, 50); str(`${p}.text`, x.text, 170); cite(p, x.claims)
    if (!/^[A-Z]{3}$/.test(x.iso3 ?? '')) bad(`${p}.iso3`, 'ISO 3166 alpha-3 code'); one(`${p}.kind`, x.kind, ['cultivated', 'wild harvest', 'mixed', 'processing'])
    if (!(Math.abs(x.lat) <= 90 && Math.abs(x.lon) <= 180)) bad(p, 'lat and lon required')
  })
  list('tradition', r.tradition).forEach((x, i) => { str(`tradition[${i}].text`, x.text, 240); str(`tradition[${i}].place`, x.place, 60); cite(`tradition[${i}]`, x.claims) })
  list('compounds', r.compounds).forEach((x, i) => {
    const p = `compounds[${i}]`; str(`${p}.name`, x.name, 80); str(`${p}.job`, x.job, 150); cite(p, x.claims)
    if (x.pubchemCid !== null && !Number.isInteger(x.pubchemCid)) bad(`${p}.pubchemCid`, 'integer or null')
  })
  const mids = new Set()
  list('measurements', r.measurements).forEach((m, i) => {
    const p = `measurements[${i}] ${m.id ?? ''}`
    if (!m.id || mids.has(m.id)) bad(p, 'unique id required'); mids.add(m.id)
    str(`${p}.what`, m.what, 70); str(`${p}.form`, m.form, 80); str(`${p}.method`, m.method, 100); one(`${p}.subject`, m.subject, SUBJECTS); one(`${p}.basis`, m.basis, BASES); one(`${p}.unit`, m.unit, UNITS)
    if (m.unit === 'other') str(`${p}.unitText`, m.unitText, 40)
    if (m.nutrient != null) one(`${p}.nutrient`, m.nutrient, NUTRIENTS)
    const v = [m.min, m.max, m.typical].filter((x) => x != null)
    if (!v.length || v.some((x) => typeof x !== 'number' || !Number.isFinite(x))) bad(p, 'min, max or typical must be a number')
    if (m.min != null && m.max != null && m.min > m.max) bad(p, 'min is above max')
    if (!(m.year >= 1950 && m.year <= 2026)) bad(`${p}.year`, 'publication year')
    cite(p, m.claims)
    // Each number must be visible in a quote, unless the record says how it was converted.
    const q = (m.claims ?? []).map((c) => claims[c]?.quote ?? '').join(' ').replace(/(\d)[,\u2009\u202f\u00a0 ](?=\d{3}\b)/g, '$1')
    // A dash is a minus sign only when it opens the number: "-28.97" is negative, "18%-21%" and "5 – 10" are ranges.
    const nums = [...q.matchAll(/(^|[\s|([,;:=])([-\u2212\u2013])?(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)/g)].map((g) => (g[4] !== undefined ? +g[4] : g[2] ? -g[3] : +g[3]))
    for (const x of v) if (!nums.some((n) => Math.abs(n - x) < 1e-9)) {
      if (m.converted) str(`${p}.converted`, m.converted, 160); else bad(p, `${x} does not appear in its quote. Quote the number, or explain in "converted"`)
    }
  })
  for (const k of ['color', 'taste', 'solubility', 'stability', 'processing']) list(`behavior.${k}`, r.behavior?.[k]).forEach((x, i) => {
    const p = `behavior.${k}[${i}]`; str(p, x.text, 260); one(`${p}.subject`, x.subject, SUBJECTS); one(`${p}.level`, x.level, LEVELS); cite(p, x.claims)
  })
  list('human', r.human).forEach((h, i) => {
    const p = `human[${i}]`; str(`${p}.text`, h.text, 280); str(`${p}.design`, h.design, 90); str(`${p}.dose`, h.dose, 120); str(`${p}.outcome`, h.outcome, 90); str(`${p}.duration`, h.duration, 50); str(`${p}.population`, h.population, 90)
    one(`${p}.subject`, h.subject, SUBJECTS); one(`${p}.result`, h.result, ['favorable', 'null', 'mixed', 'adverse']); if (typeof h.controlled !== 'boolean') bad(`${p}.controlled`, 'true or false')
    if (h.n !== null && !Number.isInteger(h.n)) bad(`${p}.n`, 'integer or null'); cite(p, h.claims)
  })
  if (!r.human?.length && !r.noHumanEvidence) bad('noHumanEvidence', 'required when no trial is listed: {text, search, hits, date}')
  if (r.noHumanEvidence) { str('noHumanEvidence.text', r.noHumanEvidence.text, 200); str('noHumanEvidence.search', r.noHumanEvidence.search, 300) }
  list('safety', r.safety).forEach((x, i) => { str(`safety[${i}].text`, x.text, 280); str(`safety[${i}].topic`, x.topic, 50); one(`safety[${i}].severity`, x.severity, ['note', 'watch', 'limit', 'stop']); cite(`safety[${i}]`, x.claims) })
  if (!list('regulatory', r.regulatory).some((x) => x.market === 'US')) bad('regulatory', 'needs at least one US row')
  r.regulatory?.forEach((x, i) => {
    const p = `regulatory[${i}]`; one(`${p}.market`, x.market, ['US', 'EU', 'other']); one(`${p}.status`, x.status, STATUSES); str(`${p}.text`, x.text, 300); str(`${p}.use`, x.use, 220); str(`${p}.cite`, x.cite, 80)
    if (!forms.includes(x.form)) bad(`${p}.form`, 'must match a form id'); cite(p, x.claims, x.status !== 'none-found')
  })
  list('supply', r.supply).forEach((x, i) => { str(`supply[${i}].text`, x.text, 240); cite(`supply[${i}]`, x.claims) })
  const s = r.supplyFacts
  if (!s) bad('supplyFacts', 'required'); else {
    one('supplyFacts.harvest', s.harvest, ['cultivated', 'wild', 'mixed', 'unknown'])
    for (const k of ['countries', 'tonnes']) if (s[k] !== null && !(typeof s[k] === 'number' && s[k] >= 0)) bad(`supplyFacts.${k}`, 'number or null')
    for (const k of ['usGrown', 'commercial', 'scarcity']) if (![true, false, null].includes(s[k])) bad(`supplyFacts.${k}`, 'true, false or null')
    cite('supplyFacts', s.claims, s.harvest !== 'unknown'); str('supplyFacts.basis', s.basis, 240)
  }
  for (const b of BRIEFS) {
    const x = r.briefs?.[b], p = `briefs.${b}`
    if (x === undefined) { bad(p, 'required, or null with a reason in briefs.notes'); continue }
    if (x === null) { if (!r.briefs?.notes?.[b]) bad(p, 'null needs briefs.notes.' + b); continue }
    if (!forms.includes(x.form)) bad(`${p}.form`, 'must match a form id'); str(`${p}.job`, x.job, 40)
    const u = x.use; if (!u) bad(`${p}.use`, 'required'); else {
      if (u.amount !== null && !(u.amount > 0)) bad(`${p}.use.amount`, 'grams per serving, or null'); str(`${p}.use.text`, u.text, 200)
      one(`${p}.use.basis`, u.basis, ['regulatory maximum', 'notified use', 'published formulation', 'trial dose', 'working assumption', 'unknown']); cite(`${p}.use`, u.claims ?? [], !['working assumption', 'unknown'].includes(u.basis))
    }
    for (const k of ['function', 'stability', 'handling']) {
      const y = x[k]; if (!y) { bad(`${p}.${k}`, 'required'); continue }
      str(`${p}.${k}.text`, y.text, 300); if (y.grade !== null) one(`${p}.${k}.grade`, y.grade, ['A', 'B', 'C', 'D'])
      cite(`${p}.${k}`, y.claims, y.grade !== null && y.grade !== 'D'); if (y.grade === null && !/not measured|no (published |public )?(data|measurement|information|study|record)|unknown/i.test(y.text)) bad(`${p}.${k}`, 'grade null means unknown: say what was not found')
    }
    str(`${p}.objection.text`, x.objection?.text, 260, 20); cite(`${p}.objection`, x.objection?.claims ?? [], false)
    str(`${p}.alternative`, x.alternative, 200); str(`${p}.pilot`, x.pilot, 220, 20); if (x.pilot && !x.pilot.trim().endsWith('?')) bad(`${p}.pilot`, 'one question, ending in ?')
  }
  if (list('unknowns', r.unknowns).length < 2) bad('unknowns', 'at least two open questions'); r.unknowns?.forEach((x, i) => { str(`unknowns[${i}].text`, x.text, 200); str(`unknowns[${i}].settle`, x.settle, 200) })
  for (const [id, c] of Object.entries(claims)) {
    const p = `claims.${id}`; if (!sources[c.source]) bad(p, `unknown source ${c.source}`); str(`${p}.quote`, c.quote?.replace(/\u2014/g, '-').replace(BANNED, 'x'), 420, 8); one(`${p}.level`, c.level, LEVELS); if (!used.has(id)) warn.push(`${p}: never used`)
  }
  for (const [id, x] of Object.entries(sources)) {
    const p = `sources.${id}`; one(`${p}.type`, x.type, ['journal', 'review', 'regulation', 'agency', 'dataset', 'patent', 'book', 'web']); one(`${p}.read`, x.read, ['full text', 'abstract', 'page'])
    if (!/^(PMC\d+|\d{5,9}|10\.\d{4,}\/\S+|https?:\/\/\S+|cfr:\d+\/[\d.]+|grn:\d+)$/.test(x.ref ?? '')) bad(`${p}.ref`, 'PMCID, PMID, DOI, URL, cfr:21/73.69 or grn:273'); str(`${p}.title`, x.title?.replace(BANNED, 'x'), 400)
    if (x.type === 'web' || x.type === 'book') if (!x.why) warn.push(`${p}: say why a better source was not available ("why")`)
  }
  return { errors, warn }
}

if (import.meta.url === pathToFileURL(process.argv[1] ?? '').href) {
  const files = process.argv.slice(2).length ? process.argv.slice(2) : readdirSync(new URL('../plants/', import.meta.url)).filter((f) => f.endsWith('.json')).map((f) => new URL('../plants/' + f, import.meta.url).pathname)
  let failed = 0
  for (const f of files) {
    let r; try { r = JSON.parse(readFileSync(f, 'utf8')) } catch (e) { console.log(`✗ ${f}: ${e.message}`); failed++; continue }
    const { errors, warn } = validate(r, f)
    console.log(`${errors.length ? '✗' : '✓'} ${r.id}: ${Object.keys(r.claims ?? {}).length} claims, ${Object.keys(r.sources ?? {}).length} sources, ${r.measurements?.length} measurements, ${r.human?.length} human studies`)
    errors.forEach((e) => console.log('   ERROR ' + e)); if (errors.length) failed++; warn.slice(0, 12).forEach((e) => console.log('   note  ' + e))
  }
  process.exit(failed ? 1 : 0)
}
