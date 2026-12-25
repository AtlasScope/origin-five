import { useLayoutEffect, useState, type RefObject } from 'react'

/** Element size in CSS pixels, updated on resize. This is the laid-out size, so an element caught in the middle of a turn or a zoom is not mistaken for a small one. */
export function useSize(ref: RefObject<HTMLElement | null>) {
  const [s, set] = useState<{ w: number; h: number } | null>(null)
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    const read = () => { const w = el.offsetWidth, h = el.offsetHeight; set((p) => (p && p.w === w && p.h === h ? p : { w, h })) }
    read()
    const o = new ResizeObserver(read)
    o.observe(el)
    return () => o.disconnect()
  }, [ref])
  return s
}
export const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches
export const dpr = (max = 3) => Math.min(max, Math.max(1, devicePixelRatio || 1))
