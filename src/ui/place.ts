/**
 * Going back returns the reader to where they were. The browser cannot do this alone, because rooms
 * load after the address changes. Each history entry carries a number and we remember its scroll position.
 */
const KEY = 'origin-five:places'
let at = 0, last = 0, spots = new Map<number, number>()
const number = () => (history.state as { place?: number } | null)?.place

export function remember() {
  history.scrollRestoration = 'manual'
  try { spots = new Map(JSON.parse(sessionStorage.getItem(KEY) ?? '[]')) } catch { /* private mode: start fresh */ }
  const n = number(); last = Math.max(0, n ?? 0, ...spots.keys())
  if (n === undefined) { at = last ? ++last : 0; stamp() } else { at = n; settle(spots.get(n) ?? 0) }
  addEventListener('scroll', () => spots.set(at, scrollY), { passive: true })
  addEventListener('pagehide', () => { try { sessionStorage.setItem(KEY, JSON.stringify([...spots])) } catch { /* nothing to do */ } })
}
const stamp = () => history.replaceState({ ...(history.state as object | null), place: at }, '')

/** Called after the room has changed. A new entry starts at the top; an old one goes back to its place. */
export function arrive() {
  const n = number()
  if (n === undefined) { at = ++last; stamp(); scrollTo(0, 0) } else { at = n; settle(spots.get(n) ?? 0) }
}

/** The room may still be loading, so keep trying until the page is long enough, the reader moves, or a second and a half has gone. */
function settle(y: number) {
  const mine = at, until = performance.now() + 1500; let stop = false
  const halt = () => { stop = true }; for (const e of ['wheel', 'touchstart', 'keydown'] as const) addEventListener(e, halt, { once: true, passive: true })
  const step = () => { if (stop || at !== mine) return; scrollTo(0, y); if (Math.abs(scrollY - y) > 1 && performance.now() < until) requestAnimationFrame(step) }
  step()
}
