import { useEffect, useRef, useState } from 'react'
import { Press, plateInfo, type PlateInfo } from './press'
import { dpr, reducedMotion, useSize } from '../ui/useSize'

export const cellFor = (w: number, ratio: number) => Math.max(ratio >= 2.5 ? 1.18 : 1.4, Math.min(2.05, 1.2 + w * 0.0014))

/* Print a few plates per frame so a wall of specimens never blocks scrolling. */
const queue: (() => void)[] = []
let running = false
function enqueue(job: () => void) {
  queue.push(job)
  if (running) return
  running = true
  const step = () => { const t = performance.now(); while (queue.length && performance.now() - t < 9) queue.shift()!(); if (queue.length) requestAnimationFrame(step); else running = false }
  requestAnimationFrame(step)
}

/** A printed specimen. It fills its box, and develops like a print the first time it is seen. */
export function Plate({ id, view = 'whole', alt, eager = false, still = false, className = '' }: { id: string; view?: 'whole' | 'section'; alt: string; eager?: boolean; still?: boolean; className?: string }) {
  const box = useRef<HTMLDivElement>(null), cv = useRef<HTMLCanvasElement>(null), size = useSize(box), name = `${id}-${view}`, info = plateInfo(name)
  const [seen, setSeen] = useState(eager), [failed, setFailed] = useState(false), [round, again] = useState(0), shown = useRef('')
  useEffect(() => {
    if (seen || !box.current) return
    const o = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) { setSeen(true); o.disconnect() } }, { rootMargin: '160px 0px' })
    o.observe(box.current)
    return () => o.disconnect()
  }, [seen])
  useEffect(() => { const f = () => again((n) => n + 1); addEventListener('press-restart', f); return () => removeEventListener('press-restart', f) }, [])
  useEffect(() => {
    if (!seen || !size || !size.w || !cv.current) return
    const press = Press.get(), c = cv.current, ctx = c.getContext('2d')
    if (!press || !ctx) { setFailed(true); return }
    let stop = false, raf = 0
    const d = dpr(), w = size.w, h = Math.round((w * info.h) / info.w), small = w * d < 900 && w < 260
    press.maps(name, small).then((a) => {
      if (stop) return
      c.width = Math.round(w * d); c.height = Math.round(h * d)
      const first = shown.current !== name && !still && !reducedMotion(); shown.current = name
      const base = { w, h, dpr: d, cell: cellFor(w, d) }
      if (!first) { enqueue(() => { if (!stop) press.maps(name, small).then((m) => !stop && press.print(ctx, { ...base, a: m })) }); return }
      const t0 = performance.now(), len = small ? 620 : 1100
      const frame = (t: number) => {
        if (stop) return
        const p = Math.min(1, (t - t0) / len)
        press.maps(name, small).then((m) => { if (stop) return; press.print(ctx, { ...base, a: m, progress: 1 - (1 - p) ** 1.6 }); if (p < 1) raf = requestAnimationFrame(frame) })
      }
      raf = requestAnimationFrame(frame)
    }).catch(() => !stop && setFailed(true))
    return () => { stop = true; cancelAnimationFrame(raf) }
  }, [seen, size?.w, name, round, still]) // eslint-disable-line
  return (
    <div ref={box} className={`plate ${className}`} style={{ aspectRatio: `${info.w} / ${info.h}` }} role="img" aria-label={alt}>
      {failed ? <FlatPlate name={name} info={info} /> : <canvas ref={cv} />}
    </div>
  )
}

/** Without WebGL the four tiles are composed with CSS: a softer print, but the same specimen. */
export function FlatPlate({ name, info, dye }: { name: string; info: PlateInfo; dye?: { hex: string; depth: number } }) {
  const tile = (i: number) => ({ backgroundImage: `url(/plates/${name}.webp)`, backgroundSize: `100% ${info.tiles * 100}%`, backgroundPosition: `0 ${(i / (info.tiles - 1)) * 100}%` })
  return <div className="flat" aria-hidden="true"><i style={tile(0)} />{dye && info.tiles > 4 && <i style={{ background: dye.hex, opacity: dye.depth, maskImage: `url(/plates/${name}.webp)`, maskSize: `100% ${info.tiles * 100}%`, maskPosition: '0 100%', maskMode: 'luminance', mixBlendMode: 'multiply' }} />}<i style={{ ...tile(3), mixBlendMode: 'lighten', filter: 'invert(1)' }} /><i style={{ ...tile(2), mixBlendMode: 'multiply', filter: 'invert(1)' }} /></div>
}
