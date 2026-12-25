import raw from './index.json'
import type { BriefId, Entry, Gate, Cells } from '../engine/types.ts'
import { BY_ID, ROSTER } from './roster.ts'

export type Use = { form: string; amount: number | null; basis: string; job: string }
export type Summary = { id: string; hook: string; tease: string; labels: number; use: Record<BriefId, Use | null>; gate: Record<BriefId, Gate>; cells: Record<BriefId, Cells | null>; counts: { claims: number; sources: number; trials: number; changes: number } }

export const SUMMARIES = raw.plants as unknown as Summary[]
export const SUMMARY = Object.fromEntries(SUMMARIES.map((s) => [s.id, s])) as Record<string, Summary>
/** Plates with a finished record, in published order. */
export const PLATES = ROSTER.filter((p) => SUMMARY[p.id])
/** The Origin Five, chosen by rule when the data was compiled. A test recomputes them. */
export type Finalist = { id: string; brief: BriefId; /** Share of all priorities that keep it in the top five. */ top: number; objection: string; pilot: string; look: { hex: string; word: string; basis: 'measured' | 'photo' | 'reported' | 'drawn' } | null }
export const FIVE = (raw as unknown as { five: Finalist[] }).five
export const TOTALS = raw.totals as { sources: number; claims: number }
export const ENTRIES: Entry[] = SUMMARIES.map((s) => ({ id: s.id, name: BY_ID[s.id].name, benchmark: !!BY_ID[s.id].benchmark, cells: s.cells, gate: s.gate }))

export const BRIEF: Record<BriefId, { name: string; short: string; long: string; serving: string; grams: number }> = {
  sparkling: { name: 'Sparkling drink', short: 'Sparkling', long: 'a caffeine-free sparkling citrus drink that sits on the shelf', serving: '360 mL can', grams: 360 },
  smoothie: { name: 'Smoothie', short: 'Smoothie', long: 'a refrigerated smoothie', serving: '240 mL bottle', grams: 240 },
  snack: { name: 'Dry snack', short: 'Snack', long: 'a baked or puffed dry snack', serving: '30 g bag', grams: 30 },
}
