import { CRITERIA, GRADES, type BriefId, type Cells, type CriterionId, type Entry, type Settings, type Weights } from './types.ts'

export type Part = { id: CriterionId; points: number | null; share: number; off: boolean }
export type Row = {
  id: string; name: string; benchmark: boolean
  score: number
  /** Position among plants that may be recommended. Held plants get the place they would have taken. */
  rank: number
  open: boolean
  unknown: number
  parts: Part[]
}

export function checkSettings(s: Settings) {
  for (const c of CRITERIA) if (!Number.isFinite(s.weights[c]) || s.weights[c] < 0) throw new RangeError(`Weight for ${c} must be zero or more`)
  if (!GRADES.includes(s.floor)) throw new RangeError('Unknown evidence grade')
}

/** Points that count under these settings: weak evidence can be switched off, and then it is unknown. */
export function visible(cells: Cells, floor: Settings['floor']) {
  return CRITERIA.map((id) => {
    const c = cells[id], off = c.points !== null && c.grade !== null && c.grade > floor
    return { id, points: off ? null : c.points, off }
  })
}

/** score = 25 × Σ(weight × points) ÷ Σ(weight). Four points on everything is 100. */
export function score(cells: Cells, s: Settings) {
  const seen = visible(cells, s.floor)
  const total = seen.reduce((t, c) => t + (s.unknown === 'aside' && c.points === null ? 0 : s.weights[c.id]), 0)
  const parts: Part[] = seen.map((c) => ({ ...c, share: total > 0 && c.points !== null ? (25 * s.weights[c.id] * c.points) / total : 0 }))
  return { score: parts.reduce((t, p) => t + p.share, 0), unknown: seen.filter((c) => c.points === null).length, parts }
}

const strength = (cells: Cells) => CRITERIA.reduce((t, c) => t + (cells[c].grade === null ? 0 : 4 - GRADES.indexOf(cells[c].grade!)), 0)

/** Every plant that can be scored for a brief, best first. Held plants keep the score they earned but never a recommendation. */
export function rank(entries: Entry[], brief: BriefId, s: Settings): Row[] {
  checkSettings(s)
  const all = entries.filter((e) => e.cells[brief]).map((e) => ({ e, cells: e.cells[brief]!, ...score(e.cells[brief]!, s) }))
  all.sort((a, b) => (Math.abs(b.score - a.score) > 1e-9 ? b.score - a.score : a.unknown - b.unknown || strength(b.cells) - strength(a.cells) || a.e.name.localeCompare(b.e.name, 'en')))
  let open = 0
  return all.map(({ e, score, unknown, parts }) => {
    const ok = e.gate[brief].state === 'open'
    return { id: e.id, name: e.name, benchmark: e.benchmark, score, unknown, parts, open: ok, rank: ok ? ++open : open + 1 }
  })
}

/** What moved between two rankings of the same plants. */
export function moves(before: Row[], after: Row[]) {
  const was = new Map(before.filter((r) => r.open).map((r) => [r.id, r.rank]))
  return new Map(after.filter((r) => r.open).map((r) => [r.id, was.has(r.id) ? was.get(r.id)! - r.rank : null]))
}

export const sameWeights = (a: Weights, b: Weights) => CRITERIA.every((c) => a[c] === b[c])

export type Flip = { id: CriterionId; from: number; to: number }
/** The smallest change to one priority that puts `b` ahead of `a`. Null when no single slider can do it. */
export function flip(entries: Entry[], brief: BriefId, s: Settings, a: string, b: string, max = 10): Flip | null {
  const pair = entries.filter((e) => e.id === a || e.id === b); let best: Flip | null = null
  for (const id of CRITERIA) for (let to = 0; to <= max; to++) {
    const from = s.weights[id]; if (to === from || (best && Math.abs(to - from) >= Math.abs(best.to - best.from))) continue
    const cells = (x: string) => score(pair.find((e) => e.id === x)!.cells[brief]!, { ...s, weights: { ...s.weights, [id]: to } }).score
    if (cells(b) > cells(a) + 1e-9) best = { id, from, to }
  }
  return best
}
