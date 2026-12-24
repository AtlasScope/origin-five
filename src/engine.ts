export const briefs = ['Sparkling citrus', 'Smoothie', 'Dry snack']
export const profiles = [
  { name: 'Baobab', part: 'Fruit pulp', fit: [53, 90, 87], supply: 70 },
  { name: 'Butterfly pea', part: 'Flower', fit: [91, 57, 46], supply: 72 },
  {
    name: 'Finger lime',
    part: 'Juice vesicles',
    fit: [82, 70, 23],
    supply: 28,
  },
  { name: 'Black carrot', part: 'Root', fit: [78, 60, 83], supply: 80 },
  { name: 'Sea buckthorn', part: 'Fruit', fit: [45, 96, 64], supply: 41 },
  { name: 'Tart cherry', part: 'Fruit', fit: [68, 74, 80], supply: 91 },
]
export function rank(index: number, weight: number) {
  if (
    !Number.isInteger(index) ||
    index < 0 ||
    index >= briefs.length ||
    !(weight >= 0 && weight <= 100)
  )
    throw RangeError()
  return profiles
    .map((p) => ({
      ...p,
      score: (p.fit[index] * weight + p.supply * (100 - weight)) / 100,
    }))
    .sort((a, b) => b.score - a.score || a.name.localeCompare(b.name, 'en'))
}
