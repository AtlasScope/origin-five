/** Numbers as a careful label would print them: no false digits, thousands separated. */
export function num(n: number) {
  if (n === 0) return '0'
  const a = Math.abs(n)
  if (a >= 1000) return n.toLocaleString('en-US', { maximumFractionDigits: 0 })
  if (a >= 100) return String(+n.toFixed(1))
  if (a >= 1) return String(+n.toFixed(2))
  return String(+n.toPrecision(3))
}
export const span = (lo: number | null, hi: number | null, typical: number | null = null) =>
  lo !== null && hi !== null ? (lo === hi ? num(lo) : `${num(lo)}–${num(hi)}`) : lo !== null && typical !== null ? `${num(lo)} and up` : hi !== null && typical !== null ? `up to ${num(hi)}` : typical !== null ? num(typical) : lo !== null ? `from ${num(lo)}` : hi !== null ? `up to ${num(hi)}` : 'not reported'
/** Percent of a Daily Value, rounded the way a reader can use it. */
export const dv = (p: number) => (p < 0.5 ? 'under 1%' : p < 10 ? `${+p.toFixed(1)}%` : `${Math.round(p)}%`)
export const list = (a: string[]) => (a.length < 2 ? a.join('') : `${a.slice(0, -1).join(', ')} and ${a.at(-1)}`)
export const lower = (t: string) => (/^[A-Z][a-z]/.test(t) ? t.charAt(0).toLowerCase() + t.slice(1) : t)
export const upper = (t: string) => t.charAt(0).toUpperCase() + t.slice(1)
const ONES = ['No', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen', 'Seventeen', 'Eighteen', 'Nineteen']
/** Counts at the start of a sentence are written out. */
export const words = (n: number) => (n < 20 ? ONES[n] : n < 30 ? `Twenty${n > 20 ? `-${ONES[n - 20].toLowerCase()}` : ''}` : String(n))
