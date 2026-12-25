export const BRIEFS = ['sparkling', 'smoothie', 'snack'] as const
export type BriefId = (typeof BRIEFS)[number]

export const CRITERIA = ['function', 'stability', 'handling', 'delivery', 'human', 'supply', 'open'] as const
export type CriterionId = (typeof CRITERIA)[number]

export type Grade = 'A' | 'B' | 'C' | 'D'
export const GRADES: Grade[] = ['A', 'B', 'C', 'D']

export type Status = 'listed' | 'no-questions' | 'conventional' | 'other-use' | 'withdrawn' | 'crop-only' | 'none-found' | 'not-permitted'
export type GateState = 'open' | 'held' | 'closed'

/** One score with the grade of the evidence behind it. `null` points mean nobody has measured it. */
export type Cell = { points: number | null; grade: Grade | null }
export type Cells = Record<CriterionId, Cell>
export type Gate = { status: Status; state: GateState; cite: string }

/** A plant as the ranking sees it. `cells[brief]` is null when the brief makes no sense for the plant. */
export type Entry = {
  id: string
  name: string
  /** Known ingredients scored for comparison. They cannot be named one of the five. */
  benchmark: boolean
  cells: Record<BriefId, Cells | null>
  gate: Record<BriefId, Gate>
}

export type Weights = Record<CriterionId, number>
export type Settings = {
  weights: Weights
  /** Cells graded below this are switched off and count as unknown. */
  floor: Grade
  /** 'zero': an unknown earns nothing. 'aside': it leaves the sum, along with its weight. */
  unknown: 'zero' | 'aside'
}

export const DEFAULT_WEIGHTS: Weights = { function: 5, stability: 3, handling: 2, delivery: 2, human: 2, supply: 3, open: 3 }
export const DEFAULTS: Settings = { weights: DEFAULT_WEIGHTS, floor: 'D', unknown: 'zero' }
export const MAX_WEIGHT = 10
