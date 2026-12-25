/** FDA Daily Values for adults and children four and older, 21 CFR 101.9(c)(8)(iv) and (c)(9). */
export const DAILY_VALUE = {
  vitaminC: { label: 'Vitamin C', amount: 90, unit: 'mg' },
  fiber: { label: 'Dietary fiber', amount: 28, unit: 'g' },
  potassium: { label: 'Potassium', amount: 4700, unit: 'mg' },
  iron: { label: 'Iron', amount: 18, unit: 'mg' },
  calcium: { label: 'Calcium', amount: 1300, unit: 'mg' },
  magnesium: { label: 'Magnesium', amount: 420, unit: 'mg' },
  manganese: { label: 'Manganese', amount: 2.3, unit: 'mg' },
  copper: { label: 'Copper', amount: 0.9, unit: 'mg' },
  zinc: { label: 'Zinc', amount: 11, unit: 'mg' },
  vitaminA: { label: 'Vitamin A', amount: 900, unit: 'µg' },
  vitaminE: { label: 'Vitamin E', amount: 15, unit: 'mg' },
  vitaminK: { label: 'Vitamin K', amount: 120, unit: 'µg' },
  folate: { label: 'Folate', amount: 400, unit: 'µg' },
  protein: { label: 'Protein', amount: 50, unit: 'g' },
  vitaminB12: { label: 'Vitamin B12', amount: 2.4, unit: 'µg' },
} as const
export type Nutrient = keyof typeof DAILY_VALUE

const MASS: Record<string, number> = { kg: 1e3, g: 1, mg: 1e-3, µg: 1e-6, ug: 1e-6 }

/** Convert between kg, g, mg and µg. */
export function mass(value: number, from: string, to: string) {
  const a = MASS[from], b = MASS[to]
  if (!a || !b) throw new RangeError(`Unknown mass unit: ${a ? to : from}`)
  return (value * a) / b
}

/** Grams of a nutrient in 100 g of material, from any concentration unit used in the record. */
export function per100g(value: number, unit: string): number {
  switch (unit) {
    case '%': case 'g/100 g': return value
    case 'mg/100 g': return value * 1e-3
    case 'µg/100 g': return value * 1e-6
    case 'mg/g': return value * 0.1
    case 'g/kg': return value * 0.1
    case 'µg/g': case 'mg/kg': case 'ppm': return value * 1e-4
    default: throw new RangeError(`Not a mass concentration: ${unit}`)
  }
}

/** Share of the Daily Value, in percent, from `grams` of an ingredient. */
export function percentDV(nutrient: Nutrient, value: number, unit: string, grams: number) {
  const dv = DAILY_VALUE[nutrient], g = (per100g(value, unit) * grams) / 100
  return (100 * mass(g, 'g', dv.unit)) / dv.amount
}

/** Grams of ingredient needed to reach a share of the Daily Value. */
export function gramsFor(nutrient: Nutrient, value: number, unit: string, percent: number) {
  const one = percentDV(nutrient, value, unit, 1)
  return one > 0 ? percent / one : Infinity
}

/** Dry-basis concentration to as-is, for a material with the given moisture (percent). */
export function dryToWet(value: number, moisture: number) {
  if (!(moisture >= 0 && moisture < 100)) throw new RangeError('Moisture must be 0 to under 100 percent')
  return value * (1 - moisture / 100)
}
