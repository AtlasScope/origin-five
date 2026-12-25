import type { Lab } from '../engine/color.ts'
import type { BriefId, CriterionId, Grade, Status } from '../engine/types.ts'

export type Said = { text: string; claims: string[] }
export type Level = 'composition' | 'process' | 'in vitro' | 'animal' | 'human' | 'regulatory' | 'market' | 'history' | 'sensory'
export type Claim = { source: string; quote: string; at: string; level: Level; note?: string }
export type Source = { type: string; ref: string; read: 'full text' | 'abstract' | 'page'; title: string; year: number | null; url: string; by?: string; where?: string; doi?: string; retracted?: boolean }
export type Measurement = { id: string; what: string; nutrient?: string; form: string; subject: 'whole food' | 'extract' | 'finished serving'; min: number | null; max: number | null; typical: number | null; unit: string; basis: string; as?: string; n?: string; method: string | null; year: number | null; converted?: string; claims: string[] }
export type Note = Said & { subject: string; level: string }
export type Trial = { subject: string; controlled: boolean; design: string; n: number | null; population: string; dose: string; duration: string; outcome: string; result: 'favorable' | 'null' | 'mixed' | 'adverse'; text: string; claims: string[] }
export type Judged = Said & { grade: Grade | null }
export type BriefNote = { form: string; job: string; use: Said & { amount: number | null; basis: string }; function: Judged; stability: Judged; handling: Judged; objection: Said; alternative: string; pilot: string }
/** One tube in the authors' photograph. `hex` is its color there, `at` its place across the picture, `lab` what their color meter printed. */
export type ColorPoint = { pH: number; hex: string; at: number; lab: Lab; claim: string }
/** One drink at many acidities. The page may draw between two tubes, but must say when it does. */
export type ColorSeries = {
  title: string; lead: string; from: number; to: number; start: number; land: number
  points: ColorPoint[]; window: { from: number; to: number; label: string }
  drinks: { label: string; pH: number; claim: string }[]; odd?: { pH: number; text: string }[]
  photo: Said & { src: string; w: number; h: number; title: string; alt: string; by: string; url: string; license: string; licenseUrl: string }
  meter: Said; agree: Said
  /** Drinks measured in other labs, at other strengths. They never join the line. */
  others: { title: string; text: string; items: { label: string; word: string; labs: Lab[]; claims: string[] }[] }
  light?: { pH: number; covered: number; lit: number; text: string; claims: string[] }
  warning: string; table: string
}
export type Mark = { grams: number; kind: 'rule' | 'panel' | 'trial' | 'process'; label: string; text: string; claims: string[] }
/** How the finished product would look. `photo` was read off a published photograph. `drawn` means we found no measurement or description, so the color is ours. */
export type Look = { hex: string; /** Set when the hue comes from the acidity series at this pH. */ pH?: number; word: string; basis: 'measured' | 'photo' | 'reported' | 'drawn'; text: string; claims: string[] }
export type BenchItem = { ids: string[]; /** Only an average was published, so the weak lots are unknown. */ mean: boolean; nutrient: string; what: string; unit: string; low: number; high: number; lowDV: number; highDV: number }
/**
 * One storage test. half: the day half was gone. range: half was gone somewhere in this span of samples. between: half went between two readings.
 * longer: more than half was left when the test ended. less: more than half was gone at the first reading.
 */
export type FadeMark = { kind: 'half' | 'range' | 'between' | 'longer' | 'less'; days: number[]; projected?: boolean }
export type Fade = FadeMark & { say?: string; of: 'color' | 'pigment'; pH: string; temp: string; light: string; medium: string; note: string; claims: string[] }
/** One lab, one product, several plants. `left` is the share kept by each product tested. `deep` marks the ones dosed too high for a clear drink. */
export type SideTest = {
  id: string; title: string; text: string; claims: string[]; measure: string; key: { left: string; deep?: string }; note: Said; also?: Said
  panels: { name: string; how: string; claims: string[]; rows: { name: string; plant?: string; left: number[]; deep?: number[] }[] }[]
}
export type BenchData = { items: BenchItem[]; marks: Mark[]; look: Look | null }
export type Exhibit = {
  id: string; common: string; scientific: string; family: string; foodPart: string
  hook: Said; summary: Said
  otherNames: { name: string; where: string; claims: string[] }[]
  forms: { id: string; label: string; claims: string[] }[]
  places: (Said & { place: string; lat: number; lon: number; kind: string })[]
  tradition: (Said & { place: string })[]
  compounds: { name: string; job: string; signature: boolean; claims: string[]; shape?: string }[]
  measurements: Measurement[]
  behavior: Record<'color' | 'taste' | 'solubility' | 'stability' | 'processing', Note[]>
  human: Trial[]; noHumanEvidence: { text: string; search: string; hits: number; date: string } | null
  safety: (Said & { topic: string; severity: 'note' | 'watch' | 'limit' | 'stop' })[]
  regulatory: (Said & { market: string; form: string; use: string; status: Status; cite: string; briefs: BriefId[] })[]
  supply: Said[]
  briefs: Partial<Record<BriefId, BriefNote | null>> & { notes?: Record<string, string> }
  unknowns: { text: string; settle: string }[]
  claims: Record<string, Claim>; sources: Record<string, Source>
  /** One sentence per score, from the raters or from the published rule that computed it. */
  why: Partial<Record<BriefId, Partial<Record<CriterionId, string>>>>
  /** The claims behind each of those sentences. */
  cites: Partial<Record<BriefId, Partial<Record<CriterionId, string[]>>>>
  /** Nutrients per serving, doses the evidence speaks about, and the look of the product. */
  bench: Partial<Record<BriefId, BenchData>>
  review: { date: string; claimsChecked: number; sourcesOpened: number; changes: { field: string; was: string; now: string; why: string; severity: string }[]; missed: number; doubt: string; verdict: string } | null
  /** Raised by a separate team once the ranking was known. */
  redTeam?: { brief: BriefId; text: string; claims: string[]; answer: string }[]
  /** Measured pigment color, when a reviewed series exists. */
  color?: ColorSeries
  /** Published storage tests in sour liquids, for the plants used as colors. */
  fading?: { rows: Fade[]; left: Said[] }
  /** Tests in which this plant stood next to others under the same conditions. */
  side?: SideTest[]
  first?: { date: string; place: string; collector: string | null; herbarium: string; catalog: string; url: string; sure: boolean; note?: string } | null
}

const files = import.meta.glob<{ default: Exhibit }>('./plants/*.json'), held = new Map<string, Promise<Exhibit>>()
/** Each exhibit is its own file, fetched when a visitor walks up to it. */
export function loadPlant(id: string): Promise<Exhibit> {
  const f = files[`./plants/${id}.json`]
  // A failed load is forgotten, so the next visit asks again.
  if (!held.has(id)) held.set(id, f ? f().then((m) => m.default).catch((e) => { held.delete(id); throw e }) : Promise.reject(new Error(`No record for ${id}`)))
  return held.get(id)!
}
