import { useLayoutEffect, useRef } from 'react'
import { reducedMotion } from './useSize'

/** Slide children to their new places when their order changes. Children carry data-flip="id". */
export function useFlip(order: string, ms = 340) {
  const ref = useRef<HTMLElement | null>(null), was = useRef(new Map<string, DOMRect>())
  useLayoutEffect(() => {
    const el = ref.current; if (!el) return
    const now = new Map<string, DOMRect>(), kids = [...el.querySelectorAll<HTMLElement>('[data-flip]')]
    for (const k of kids) { k.getAnimations().forEach((a) => a.id === 'flip' && a.cancel()); now.set(k.dataset.flip!, k.getBoundingClientRect()) }
    if (!reducedMotion()) for (const k of kids) {
      const a = was.current.get(k.dataset.flip!), b = now.get(k.dataset.flip!)!; if (!a) continue
      const dx = a.left - b.left, dy = a.top - b.top; if (Math.abs(dx) < 1 && Math.abs(dy) < 1) continue
      const an = k.animate([{ transform: `translate(${dx}px,${dy}px)` }, { transform: 'none' }], { duration: ms, easing: 'cubic-bezier(.2,.7,.1,1)' }); an.id = 'flip'
    }
    was.current = now
  }, [order, ms])
  return ref
}
