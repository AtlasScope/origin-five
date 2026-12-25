import { BRIEFS, CRITERIA, DEFAULTS, GRADES, MAX_WEIGHT, type BriefId, type Settings, type Weights } from './types.ts'

/** Everything a shared link carries. No server, no account: the state is the URL. */

const DIGITS = '0123456789a'
export const encodeWeights = (w: Weights) => CRITERIA.map((c) => DIGITS[Math.round(w[c])] ?? '0').join('')
export function decodeWeights(t: string | null): Weights | null {
  if (!t || t.length !== CRITERIA.length) return null
  const v = [...t].map((c) => DIGITS.indexOf(c))
  return v.some((x) => x < 0 || x > MAX_WEIGHT) ? null : (Object.fromEntries(CRITERIA.map((c, i) => [c, v[i]])) as Weights)
}

export function encodeSettings(s: Settings): Record<string, string> {
  const o: Record<string, string> = {}
  if (encodeWeights(s.weights) !== encodeWeights(DEFAULTS.weights)) o.w = encodeWeights(s.weights)
  if (s.floor !== DEFAULTS.floor) o.e = s.floor
  if (s.unknown !== DEFAULTS.unknown) o.u = s.unknown
  return o
}
export function decodeSettings(q: URLSearchParams): Settings {
  const e = q.get('e') as Settings['floor'] | null, u = q.get('u')
  return { weights: decodeWeights(q.get('w')) ?? DEFAULTS.weights, floor: e && GRADES.includes(e) ? e : DEFAULTS.floor, unknown: u === 'aside' ? 'aside' : 'zero' }
}

export type Challenge = {
  brief: BriefId
  /** Five plants, in the order the cards are dealt. */
  cards: string[]
  settings: Settings
  /** What the sender chose first, and what they chose after the product changed. */
  pick: string | null
  second: { brief: BriefId; pick: string } | null
}

const sum = (t: string) => { let h = 7; for (const c of t) h = (h * 31 + c.charCodeAt(0)) % 1296; return h.toString(36).padStart(2, '0') }

/** `roster` is the published, append-only list of plant ids, so old links keep working. */
export function encodeChallenge(c: Challenge, roster: readonly string[]): string {
  const at = (id: string) => { const i = roster.indexOf(id); if (i < 0) throw new RangeError(`Unknown plant: ${id}`); return i.toString(36).padStart(2, '0') }
  if (c.cards.length !== 5 || new Set(c.cards).size !== 5) throw new RangeError('A challenge needs five different plants')
  const slot = (id: string | null) => (id === null ? '-' : String(c.cards.indexOf(id)))
  if (c.pick !== null && !c.cards.includes(c.pick)) throw new RangeError('The pick must be one of the five')
  if (c.second && !c.cards.includes(c.second.pick)) throw new RangeError('The second pick must be one of the five')
  const body = ['1', BRIEFS.indexOf(c.brief), c.cards.map(at).join(''), encodeWeights(c.settings.weights), c.settings.floor, c.settings.unknown === 'aside' ? 1 : 0, slot(c.pick), c.second ? BRIEFS.indexOf(c.second.brief) : '-', slot(c.second?.pick ?? null)].join('')
  return body + sum(body)
}

export function decodeChallenge(t: string | null, roster: readonly string[]): Challenge | null {
  if (!t || t.length !== 26 || t[0] !== '1') return null
  const body = t.slice(0, -2)
  if (sum(body) !== t.slice(-2)) return null
  const brief = BRIEFS[+body[1]], cards = body.slice(2, 12).match(/../g)!.map((x) => roster[parseInt(x, 36)]), weights = decodeWeights(body.slice(12, 19)), floor = body[19] as Settings['floor']
  if (!brief || cards.some((c) => !c) || new Set(cards).size !== 5 || !weights || !GRADES.includes(floor)) return null
  const slot = (c: string) => (c === '-' ? null : cards[+c] ?? null), pick = slot(body[21]), b2 = body[22] === '-' ? null : BRIEFS[+body[22]], p2 = slot(body[23])
  return { brief, cards, settings: { weights, floor, unknown: body[20] === '1' ? 'aside' : 'zero' }, pick, second: b2 && p2 ? { brief: b2, pick: p2 } : null }
}
