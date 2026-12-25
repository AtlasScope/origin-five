/** Numbers as a careful label would print them: no false digits, thousands separated. */
export function num(n: number): string {
  if (n === 0) return '0'
  if (n < 0) return `−${num(-n)}`
  if (n >= 1000) return n.toLocaleString('en-US', { maximumFractionDigits: 0 })
  if (n >= 100) return String(+n.toFixed(1))
  if (n >= 1) return String(+n.toFixed(2))
  return String(+n.toPrecision(3))
}
export const span = (lo: number | null, hi: number | null, typical: number | null = null) =>
  lo !== null && hi !== null ? (lo === hi ? num(lo) : `${num(lo)}${lo < 0 ? ' to ' : '–'}${num(hi)}`) : lo !== null ? `from ${num(lo)}` : hi !== null ? `up to ${num(hi)}` : typical !== null ? num(typical) : 'not reported'
/** Percent of a Daily Value, rounded the way a reader can use it. */
export const dv = (p: number) => (p < 0.5 ? 'under 1%' : p < 10 ? `${+p.toFixed(1)}%` : `${Math.round(p)}%`)
export const list = (a: string[]) => (a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a.at(-1)}`)
export const lower = (t: string) => (/^(?:[A-Z][a-z]|A )/.test(t) ? t.charAt(0).toLowerCase() + t.slice(1) : t)
export const upper = (t: string) => t.charAt(0).toUpperCase() + t.slice(1)
/** A phrase from a record without its closing period, so a sentence can go on. */
export const bare = (t: string) => t.trim().replace(/\.$/, '')
const ONES = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen']
/** Counts at the start of a sentence are written out. */
export const words = (n: number) => (n < 20 ? ONES[n] : n < 30 ? `Twenty${n > 20 ? `-${ONES[n - 20].toLowerCase()}` : ''}` : String(n))

const HELD = /^%$|pp[mb]|(?:\/|per )(?:\d+ )?(?:k?g|m?L)$/, SHARE = /\b(?:left|kept|lost|removed|dissolves|digested|uptake|taken up|drop|score|solubility|foam|passing|held by|share (?:of (?!the whole)|that))/i
/** Fresh, dry or as sold means something only for an amount held in a weight or volume of the plant. A pH, a day count, a taste score or the share of something that was left has no such basis. */
export const basisOf = (m: { unit: string; basis: string; what: string; as?: string | null }) =>
  !HELD.test(m.unit) || (m.unit === '%' && SHARE.test(m.what)) ? '' : m.basis === 'not stated' ? 'basis not stated' : m.basis === 'solution' ? 'in solution' : m.basis === 'fresh' || m.basis === 'dry' ? `${m.unit === '%' && !m.as ? 'by ' : ''}${m.basis} weight` : m.basis
