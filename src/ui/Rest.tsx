import { useState, useSyncExternalStore, type ReactNode } from 'react'
import { flushSync } from 'react-dom'

const desk = matchMedia('(min-width: 1000px)')
export const useWide = () => useSyncExternalStore((f) => { desk.addEventListener('change', f); return () => desk.removeEventListener('change', f) }, () => desk.matches)

/**
 * On a phone a long list shows its first lines and opens in place. A desk has room for all of it.
 * It never hides a single last item, and closing it keeps the button where the thumb is.
 */
export function useFirst<T>(list: T[], first: number, what: string): [T[], ReactNode] {
  const wide = useWide(), [all, setAll] = useState(false)
  if (wide || list.length <= first + 1) return [list, null]
  const n = list.length - first
  return [all ? list : list.slice(0, first), (
    <button className="rest" aria-expanded={all} onClick={(e) => { const b = e.currentTarget, y = b.getBoundingClientRect().top; flushSync(() => setAll(!all)); if (all) scrollBy(0, b.getBoundingClientRect().top - y) }}>
      {all ? 'Show fewer' : `${n} more ${what}`}
    </button>
  )]
}
