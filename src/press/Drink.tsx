import { useEffect, useRef, useState } from 'react'
import type { BriefId } from '../engine/types.ts'
import { dpr, reducedMotion, useSize } from '../ui/useSize'
import { cellFor, FlatPlate } from './Plate'
import { Press, plateInfo, type Maps } from './press'

const rgb = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255) as [number, number, number]

/** The finished product, dyed. `depth` runs from 0 (none of the ingredient) to 1. */
export function Drink({ brief, hex, depth, alt }: { brief: BriefId; hex: string; depth: number; alt: string }) {
  const box = useRef<HTMLDivElement>(null), cv = useRef<HTMLCanvasElement>(null), size = useSize(box), name = `${brief}-product`, info = plateInfo(name), [failed, setFailed] = useState(false), [round, again] = useState(0)
  const s = useRef<{ maps: Maps | null; now: number[]; raf: number; p: number; t0: number; w: number }>(null!); s.current ??= { maps: null, now: [...rgb(hex), depth], raf: 0, p: 0, t0: 0, w: 0 }
  const want = useRef<number[]>([]); want.current = [...rgb(hex), depth]; if (size) s.current.w = size.w
  const wake = () => { const q = s.current; if (!q.raf) q.raf = requestAnimationFrame(tick) }
  const tick = (t: number) => {
    const q = s.current, press = Press.get(), c = cv.current; q.raf = 0; if (!press || !c || !q.maps || !q.w) return
    const calm = reducedMotion(); let more = false
    q.now = q.now.map((v, i) => { const gap = want.current[i] - v; if (calm || Math.abs(gap) < 0.004) return want.current[i]; more = true; return v + gap * 0.22 })
    q.p = calm ? 1 : Math.min(1, (t - q.t0) / 1100); if (q.p < 1) more = true
    const d = more ? Math.min(2, dpr()) : dpr(), w = q.w, h = Math.round((w * info.h) / info.w), W = Math.round(w * d), H = Math.round(h * d); if (c.width !== W || c.height !== H) { c.width = W; c.height = H }
    press.print(c.getContext('2d')!, { w, h, dpr: d, a: q.maps, cell: cellFor(w, dpr()), progress: 1 - (1 - q.p) ** 1.6, tint: q.now as [number, number, number, number] })
    if (more) wake()
  }
  useEffect(() => { const f = () => again((n) => n + 1); addEventListener('press-restart', f); return () => removeEventListener('press-restart', f) }, [])
  useEffect(() => {
    const press = Press.get(), q = s.current; let live = true; if (!press) { setFailed(true); return }
    q.maps = null; let drop = () => {}
    // The print develops when the reader reaches it, not while it is off screen.
    const o = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) { o.disconnect(); const w = box.current?.clientWidth ?? 999, h = press.hold(name, w < 260 && w * dpr() < 900); drop = h.drop; h.ready.then((m) => { if (live) { q.maps = m; q.t0 = performance.now(); q.p = 0; wake() } }).catch(() => live && setFailed(true)) } }, { rootMargin: '80px 0px' })
    o.observe(box.current!); return () => { live = false; drop(); q.maps = null; o.disconnect(); cancelAnimationFrame(q.raf); q.raf = 0 }
  }, [name, round]) // eslint-disable-line
  useEffect(() => { wake() }, [hex, depth, size?.w]) // eslint-disable-line
  return <div ref={box} className="plate drink" style={{ aspectRatio: `${info.w} / ${info.h}` }} role="img" aria-label={alt}>{failed ? <FlatPlate name={name} info={info} dye={{ hex, depth }} /> : <canvas ref={cv} />}</div>
}
