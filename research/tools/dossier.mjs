#!/usr/bin/env node
/**
 * Prints the evidence for one brief with plant and place names hidden, so raters judge what was
 * measured and not which plant they like. Order is shuffled by seed; codes stay the same.
 *
 *   node research/tools/dossier.mjs <sparkling|smoothie|snack> <seed> [--only P03,P11] [--full] > dossier.md
 *   node research/tools/dossier.mjs --key            prints which plant each code is
 *
 * --full adds the quote behind every line of the behavior list as well.
 */
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

const R = join(import.meta.dirname, '..'), read = (p) => JSON.parse(readFileSync(join(R, p), 'utf8'))
const LAND = { AUS: 'Australian?', BOL: 'Bolivian?', BRA: 'Brazil(?:ian)?', CAN: 'Canad(?:a|ian)', CHL: 'Chile(?:an)?', CHN: 'China|Chinese', COL: 'Colombian?', CIV: "Ivory Coast|Côte d['’]Ivoire", CRI: 'Costa Rican?', DEU: 'German(?:y)?', ECU: 'Ecuador(?:ian)?', ESP: 'Spain|Spanish', ETH: 'Ethiopian?', FJI: 'Fiji(?:an)?', FRA: 'France|French', GBR: 'Britain|British|UK|England|English', GHA: 'Ghana(?:ian)?', GTM: 'Guatemalan?', IDN: 'Indonesian?', IND: 'Indian?', IRN: 'Iran(?:ian)?', ISR: 'Israeli?', ITA: 'Ital(?:y|ian)', JAM: 'Jamaican?', JPN: 'Japan(?:ese)?', KEN: 'Kenyan?', KOR: '(?:South )?Korean?', LKA: 'Sri Lankan?', MEX: 'Mexic(?:o|an)', MNG: 'Mongolian?', MWI: 'Malawi(?:an)?', MYS: 'Malaysian?', NGA: 'Nigerian?', PAK: 'Pakistani?', PER: 'Peru(?:vian)?', PHL: 'Philippines|Filipino', PNG: 'Papua New Guinea', POL: 'Poland|Polish', PRI: 'Puerto Ric(?:o|an)', RUS: 'Russian?', SEN: 'Senegal(?:ese)?', THA: 'Thai(?:land)?', TUR: 'Turk(?:ey|ish)', TWN: 'Taiwan(?:ese)?', USA: 'US|United States|American?', VNM: 'Vietnam(?:ese)?', ZAF: 'South African?', ZWE: 'Zimbabwe(?:an)?' }
/** Words that give a plant away without being its name. */
const GIVEAWAY = { 'butterfly-pea': 'ternatins?|blue pea|asian pigeonwings|telang|anchan|aparajita|đậu biếc|astral purple', sansho: 'sanshools?|sichuan pepper|szechuan pepper|chopi|kinome', 'miracle-fruit': 'miraculins?|miracle berr(?:y|ies)', jagua: 'huito|genipap|jenipapo|xagua|genipina', kokum: 'garcinols?|isogarcinols?|amsuls?', 'sea-buckthorn': 'seabuckthorn|buckthorn', 'purple-sweet-potato': 'sweet ?potato(?:es)?|ayamurasaki|okinawan?|murasakimasari|ubi jalar(?: ungu)?|batatas|beni ?imo', 'black-carrot': 'carrots?|purple carrots?', 'tart-cherry': 'cherr(?:y|ies)|montmorency|balaton', 'cacao-pulp': 'cacao|cocoa|cacau|muc[ií]lagos?|theobroma', 'water-lentil': 'gibba|minor|arrhiza|globosa|duckweeds?|lentils?|lemna|wolffia|mankai', acerola: 'barbados cherr(?:y|ies)|malpighia', haskap: 'honeyberr(?:y|ies)|honeysuckles?', gac: 'momordica|gấc', breadfruit: 'ulu|breadnuts?', 'canary-seed': 'canary ?seeds?|canary ?grass|phalaris', 'roxburgh-rose': 'tratt\\.?|cili|chestnut rose|roses?', 'yerba-santa': 'eriodictyon', 'grains-of-paradise': 'paradols?|aframomum|melegueta|alligator pepper', 'kakadu-plum': 'kakadu|gubinge|terminalia|plums?', waxflower: 'geraldton wax|chamelaucium', lucuma: 'l[uú]cumas?|pouteria', 'finger-lime': 'finger ?limes?|microcitrus|caviar', baobab: 'adansonia' }
/** Compounds, dishes and products that point to one plant. They keep their role in the sentence and lose their name. */
const SWAP = { jagua: [['genipins?', '[compound]'], ['gardenias?', '[relative]']], 'yerba-santa': [['(?:homo)?eriodictyol|sterubin', '[compound]']], 'black-carrot': [['shalgam|şalgam|kanji', '[local drink]']], 'cacao-pulp': [['chocolates?', '[seed product]']], 'roxburgh-rose': [['roxburghi+', '[plant]']], kokum: [['garcinols?|hydroxycitric', '[compound]']], 'grains-of-paradise': [['paradols?', '[compound]'], ['afperfit', '[brand]']], 'finger-lime': [['faustrimes?', '[hybrid]']], 'water-lentil': [['rubisco', '[leaf protein]']] }
/** Names in scripts that do not put spaces between words, where "whole word only" cannot work. */
const SCRIPT = { 'butterfly-pea': 'バタフライピー|チョウマメ|蝶豆|อัญชัน|나비완두콩|버터플라이피', sansho: '山椒|サンショウ|さんしょう|サンショオール|サンショール|花椒|초피|산초', 'miracle-fruit': 'ミラクルフルーツ|ミラクリン|神秘果', 'sea-buckthorn': '沙棘|облепих\\p{L}*', 'purple-sweet-potato': '紫サツマイモ|ムラサキイモ|アヤムラサキ|ムラサキマサリ|紫甘薯|甘薯|紫薯|紫芋|자색고구마', 'black-carrot': '黒ニンジン|紫ニンジン|紫にんじん|黑胡萝卜|紫胡萝卜|胡萝卜', acerola: 'アセロラ|西印度樱桃', haskap: 'ハスカップ|蓝靛果|жимолост\\p{L}*', 'cacao-pulp': 'カカオ|ココア|チョコレート|可可', 'grains-of-paradise': 'ギニアショウガ', gac: '木鳖|ฟักข้าว', 'finger-lime': 'フィンガーライム|手指柠檬|指橙', 'kakadu-plum': '카카두', 'roxburgh-rose': '刺梨', 'water-lentil': '浮萍|ผำ', 'tart-cherry': 'チェリー|サクランボ' }
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')

export function hider(rec) {
  const [genus, species] = rec.scientific.replace(/[×]/g, '').split(/\s+/)
  const own = [rec.common, `${rec.common}s`, ...rec.otherNames.flatMap((n) => [n.name, ...n.name.split(/[,(]/).map((s) => s.replace(/\)/g, '').trim())]), `${genus} ${species}`, `${genus[0]}. ${species}`, genus, species].filter((s) => s && s.length > 2).sort((a, b) => b.length - a.length).map(esc)
  const plant = new RegExp(`(?<![\\p{L}])(?:${[...own, GIVEAWAY[rec.id]].filter(Boolean).join('|')})(?![\\p{L}])`, 'giu')
  const script = SCRIPT[rec.id] && new RegExp(`(?:${SCRIPT[rec.id]})`, 'giu')
  const places = [...new Set(rec.places.flatMap((p) => p.place.split(/[,(]/)).map((s) => s.replace(/\)/g, '').trim()).filter((s) => s.length > 3))].map(esc), lands = [...new Set(rec.places.map((p) => LAND[p.iso3]).filter(Boolean))]
  const place = [...places, ...lands].length ? new RegExp(`(?<![\\p{L}])(?:${[...places, ...lands].join('|')})(?![\\p{L}])`, 'gu') : null
  const swap = (SWAP[rec.id] ?? []).map(([w, to]) => [new RegExp(`(?<![\\p{L}])(?:${w})(?![\\p{L}])`, 'giu'), to])
  return (s) => { const t = swap.reduce((x, [w, to]) => x.replace(w, to), script ? String(s ?? '').replace(script, '[plant]') : String(s ?? '')).replace(plant, '[plant]'); return place ? t.replace(place, '[place]') : t }
}

/** Some claim keys carry a plant's name. Those are printed as x1, x2 and so on, and ratings.mjs turns them back. */
export function aliases(rec) {
  const hide = hider(rec), taken = new Set(Object.keys(rec.claims)); let n = 0
  return Object.fromEntries(Object.keys(rec.claims).map((k) => { if (hide(k) === k) return [k, k]; do n++; while (taken.has(`x${n}`)); return [k, `x${n}`] }))
}

/** Small seeded shuffle, so a dossier can be printed again exactly. */
export function shuffled(list, seed) {
  let s = seed >>> 0; const next = () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
  const a = [...list]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(next() * (i + 1)); [a[i], a[j]] = [a[j], a[i]] }
  return a
}

const load = () => readdirSync(join(R, 'plants')).filter((f) => f.endsWith('.json')).sort().map((f) => read(`plants/${f}`))
/** Codes come from one fixed shuffle of the alphabet, so they carry no order and no name. */
export const codes = (ids) => Object.fromEntries(shuffled([...ids].sort(), 2026).map((id, i) => [id, `P${String(i + 1).padStart(2, '0')}`]))

export function sheet(rec, brief, code, full) {
  const hide = hider(rec), shown = aliases(rec), b = rec.briefs[brief], out = [`## ${code}`]
  if (!b) return [...out, `Not proposed for this product: ${hide(rec.briefs.notes?.[brief])}`, ''].join('\n')
  const quote = (ids = []) => ids.map((k) => { const c = rec.claims[k], s = rec.sources[c.source]; return `   - [${shown[k]}] “${hide(c.quote)}” (${s.type ?? 'source'} ${s.year ?? 'no year'}, read: ${s.read ?? 'not stated'}${c.at ? `, ${hide(c.at)}` : ''})${c.note ? ` Note: ${hide(c.note)}` : ''}` }), used = new Set()
  const block = (title, x) => { if (!x?.text) return; out.push(`**${title}.** ${hide(x.text)}`, ...quote(x.claims)); x.claims?.forEach((k) => used.add(k)) }
  out.push(`**Form.** ${hide(rec.forms.find((f) => f.id === b.form)?.label ?? b.form)}`, `**Job in this product.** ${hide(b.job)}`)
  block(`Amount per serving${b.use.amount === null ? '' : `, ${b.use.amount} g`} (${b.use.basis})`, b.use)
  block('Notes on function', b.function); block('Notes on stability', b.stability); block('Notes on handling', b.handling); block('Strongest objection', b.objection)
  out.push('**Behavior on record, all products**')
  for (const [k, list] of Object.entries(rec.behavior)) for (const x of list ?? []) out.push(` - ${k} (${x.subject}, ${x.level}): ${hide(x.text)}`, ...(full ? quote(x.claims.filter((c) => !used.has(c))) : []))
  out.push('**Not known.** ' + rec.unknowns.map((u) => hide(u.text)).join(' '), '')
  return out.join('\n')
}

if (process.argv[1] === import.meta.filename) {
  const recs = load(), code = codes(recs.map((r) => r.id)), [brief, seed] = process.argv.slice(2), only = process.argv.includes('--only') ? new Set(process.argv[process.argv.indexOf('--only') + 1].split(',')) : null
  if (brief === '--key') console.log(JSON.stringify(Object.fromEntries(Object.entries(code).map(([id, c]) => [c, id]).sort()), null, 1))
  else console.log(shuffled(recs, Number(seed) || 1).filter((r) => !only || only.has(code[r.id])).map((r) => sheet(r, brief, code[r.id], process.argv.includes('--full'))).join('\n'))
}
