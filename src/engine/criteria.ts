import type { Cell, Gate, GateState, Grade, Status } from './types.ts'

/** The published rules that turn record fields into points. Judgment lives in research/ratings.json, never here. */

const worse = (...g: (Grade | null)[]) => g.filter((x): x is Grade => x !== null).sort().at(-1) ?? null

export function gateState(status: Status): GateState {
  return status === 'listed' || status === 'no-questions' || status === 'conventional' ? 'open' : status === 'not-permitted' ? 'closed' : 'held'
}
export const gate = (status: Status, cite: string): Gate => ({ status, state: gateState(status), cite })

export type UseBasis = 'regulatory maximum' | 'notified use' | 'published formulation' | 'trial dose' | 'working assumption' | 'unknown'
export const useGrade = (b: UseBasis): Grade | null =>
  b === 'regulatory maximum' || b === 'notified use' ? 'A' : b === 'published formulation' || b === 'trial dose' ? 'B' : b === 'working assumption' ? 'C' : null

/** Points for the best nutrient per serving, from its share of the Daily Value. */
export function delivery(percentDV: number | null, composition: Grade | null, basis: UseBasis): Cell {
  if (percentDV === null || basis === 'unknown') return { points: null, grade: null }
  const points = percentDV >= 20 ? 4 : percentDV >= 10 ? 3 : percentDV >= 5 ? 2 : percentDV >= 1 ? 1 : 0
  return { points, grade: worse(composition, useGrade(basis)) }
}

export type HumanSummary = {
  /** Controlled trials that tested this form of the ingredient, and how many came out favorable. */
  sameForm: number; sameFavorable: number
  /** Controlled trials on a related form. They count only as weak support. */
  relatedForm: number; relatedFavorable: number
  /** Uncontrolled, acute or very small human studies. */
  other: number
  /** Whether the dose that worked fits in two servings of this product. */
  fits: boolean | null
  searched: boolean
}

export function human(s: HumanSummary): Cell {
  if (!s.searched) return { points: null, grade: null }
  const grade: Grade = s.sameForm > 0 ? 'B' : s.relatedForm > 0 || s.other > 0 ? 'C' : 'B'
  const most = s.sameFavorable * 2 > s.sameForm
  let points = 0
  if (s.sameForm + s.relatedForm + s.other > 0) points = 1
  if (s.sameFavorable >= 1) points = 2
  if (s.sameFavorable >= 2 && most && s.fits === true) points = 3
  if (s.sameForm >= 3 && s.sameFavorable >= 3 && most && s.fits === true) points = 4
  return { points, grade }
}

export type SupplyFacts = { harvest: 'cultivated' | 'wild' | 'mixed' | 'unknown'; countries: number | null; tonnes: number | null; usGrown: boolean | null; commercial: boolean | null; scarcity: boolean | null }

export function supply(f: SupplyFacts, grade: Grade): Cell {
  if (f.commercial === false) return { points: 0, grade }
  if (f.harvest === 'unknown' && f.commercial === null) return { points: null, grade: null }
  if (f.harvest === 'wild' || f.scarcity) return { points: 1, grade }
  const t = f.tonnes ?? 0, n = f.countries ?? 1
  if ((f.usGrown && t >= 10000) || (n >= 3 && t >= 10000)) return { points: 4, grade }
  if (n >= 2 || t >= 1000) return { points: 3, grade }
  return { points: 2, grade }
}

/** Fewer packaged foods naming the plant means more room. None scores 4, a thousand or more scores 0. */
export function openField(labels: number): Cell {
  if (!(labels >= 0)) return { points: null, grade: null }
  return { points: Math.max(0, 4 * (1 - Math.log10(labels + 1) / 3)), grade: 'A' }
}
