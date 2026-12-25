import { useLayoutEffect, useState, type RefObject } from 'react'

/** Element size in CSS pixels, rounded, updated on resize. */
export function useSize(ref: RefObject<HTMLElement | null>) {
  const [s, set] = useState<{ w: number; h: number } | null>(null)
  useLayoutEffect(() => {
    const el = ref.current
    if (!el) return
    const read = () => { const r = el.getBoundingClientRect(), w = Math.round(r.width), h = Math.round(r.height); set((p) => (p && p.w === w && p.h === h ? p : { w, h })) }
    read()
    const o = new ResizeObserver(read)
    o.observe(el)
    return () => o.disconnect()
  }, [ref])
  return s
}
export const reducedMotion = () => matchMedia('(prefers-reduced-motion: reduce)').matches
export const dpr = (max = 3) => Math.min(max, Math.max(1, devicePixelRatio || 1))
