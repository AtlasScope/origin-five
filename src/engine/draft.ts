/** Rules of the blind draft, kept apart from the screen so they can be tested. */
type Row = { id: string; open: boolean }
export type Placed = { n: number | null; open: boolean }

/** One card from each of k equal slices, best to worst, so a deal always holds a strong, a middling and a weak one. */
function spread(list: string[], k: number, random: () => number): string[] {
  const size = Math.min(k, list.length)
  return Array.from({ length: size }, (_, i) => {
    const from = Math.floor((i * list.length) / size), to = Math.floor(((i + 1) * list.length) / size)
    return list[from + Math.floor(random() * (to - from))]
  })
}

/** Five plants from a ranked list: three that clear the US food-use gate and two that do not. A short side is filled from the other. */
export function dealFive(rows: readonly Row[], random: () => number = Math.random): string[] {
  const open = rows.filter((r) => r.open).map((r) => r.id), held = rows.filter((r) => !r.open).map((r) => r.id)
  const yes = spread(open, Math.max(3, 5 - held.length), random), cards = [...yes, ...spread(held, 5 - yes.length, random)]
  for (let i = cards.length - 1; i > 0; i--) { const j = Math.floor(random() * (i + 1)); [cards[i], cards[j]] = [cards[j], cards[i]] }
  return cards
}

/** Where each of the five finishes. A held plant gets no number, because evidence cannot buy a way past the gate. */
export function placeFive(rows: readonly Row[], cards: readonly string[]): Map<string, Placed> {
  let n = 0
  return new Map(rows.filter((r) => cards.includes(r.id)).map((r) => [r.id, { n: r.open ? ++n : null, open: r.open }]))
}
