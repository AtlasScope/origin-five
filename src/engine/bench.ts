import { gramsFor, per100g, type Nutrient } from './units.ts'

/** Dose arithmetic for the formulation bench. Everything is per serving and by weight. */
export type Dose = { grams: number; kind: string; label: string }
export type Scale = { max: number; step: number; power: number }

/** A slider that reaches past the last mark. It bends when the smallest mark would otherwise vanish into the corner. */
export function scaleFor(marks: number[], start: number | null): Scale {
  const all = [...marks, ...(start ? [start] : [])].filter((g) => g > 0), top = all.length ? Math.max(...all) : 5, low = all.length ? Math.min(...all) : 1, max = nice(top * 1.35)
  return { max, step: max <= 3 ? 0.05 : max <= 20 ? 0.1 : max <= 100 ? 0.5 : 1, power: top / low > 12 ? 0.5 : 1 }
}
function nice(x: number) { const p = 10 ** Math.floor(Math.log10(x)), m = x / p; return +((m <= 1.2 ? 1.2 : m <= 1.5 ? 1.5 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 3 ? 3 : m <= 4 ? 4 : m <= 5 ? 5 : m <= 6 ? 6 : m <= 8 ? 8 : 10) * p).toPrecision(4) }
export const toTrack = (g: number, s: Scale) => Math.min(1, Math.max(0, g / s.max)) ** s.power
export const fromTrack = (t: number, s: Scale) => { const g = Math.min(1, Math.max(0, t)) ** (1 / s.power) * s.max; return +(Math.round(g / s.step) * s.step).toFixed(3) }

/** What one serving brings, from the weakest lot to the strongest. */
export function brings(item: { nutrient: string; low: number; high: number; unit: string; lowDV: number; highDV: number }, grams: number, at: number) {
  const k = at > 0 ? grams / at : 0; return { lowDV: item.lowDV * k, highDV: item.highDV * k, low: (per100g(item.low, item.unit) * grams) / 100, high: (per100g(item.high, item.unit) * grams) / 100 }
}
/** Grams needed before even the weakest lot reaches a share of the Daily Value. */
export const needs = (item: { nutrient: string; low: number; unit: string }, percent: number) => gramsFor(item.nutrient as Nutrient, item.low, item.unit, percent)

/** How deep the ingredient colors the product on screen. A drawing rule, not a measurement: it levels off as the dose climbs. */
export const depth = (grams: number, at: number | null) => 1 - Math.exp((-1.7 * grams) / (at && at > 0 ? at : 1))
