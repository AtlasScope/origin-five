import type { CriterionId, Grade, Status } from '../engine/types.ts'

/** Plain names for the seven criteria, in three groups. */
export const CRITERION: Record<CriterionId, { name: string; ask: string; group: 'product' | 'body' | 'business' }> = {
  function: { name: 'Function', ask: 'Does it do a job the recipe needs?', group: 'product' },
  stability: { name: 'Stability', ask: 'Does that job survive in this product?', group: 'product' },
  handling: { name: 'Handling', ask: 'Can a factory use it without special steps?', group: 'product' },
  delivery: { name: 'Nutrients', ask: 'How much of a Daily Value reaches one serving?', group: 'body' },
  human: { name: 'Human trials', ask: 'Has it been tested in people?', group: 'body' },
  supply: { name: 'Supply', ask: 'Can you buy it every year?', group: 'business' },
  open: { name: 'Open field', ask: 'How few US foods already name it?', group: 'business' },
}
export const GROUPS = [['product', 'In the product', ['function', 'stability', 'handling']], ['body', 'In the body', ['delivery', 'human']], ['business', 'In the business', ['supply', 'open']]] as const satisfies readonly (readonly [string, string, readonly CriterionId[]])[]

export const GRADE: Record<Grade, string> = {
  A: 'Measured in this product type, or named in current rules',
  B: 'Measured on this ingredient, full paper read',
  C: 'A related form, other conditions, or only an abstract',
  D: 'A review or trade statement without a measurement',
}
export const STATUS: Record<Status, string> = {
  listed: 'Listed in a US food regulation for this use',
  'no-questions': 'FDA answered a safety notice for this use with no questions',
  conventional: 'A common US food, named in a federal food standard or rule',
  'other-use': 'Cleared in the US, but not for this form, food or amount',
  withdrawn: 'A US safety notice was filed, then dropped before FDA answered',
  'crop-only': 'Known as a crop or sold here, with no public basis for this use',
  'none-found': 'No US food-use document found',
  'not-permitted': 'A US authority has said no',
}
