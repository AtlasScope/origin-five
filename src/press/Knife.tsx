import { useEffect, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent } from 'react'
import { Press, plateInfo, type Maps } from './press'
import { cellFor, FlatPlate } from './Plate'
import { dpr, reducedMotion, useSize } from '../ui/useSize'

/** A named structure in the cut view: its point, and the blank spot for its name, as fractions of the plate. */
export type PlatePart = { text: string; x: number; y: number; ax: number; ay: number; side: 'l' | 'r' }
const pc = (v: number) => `${v * 100}%`
/** The longest round length that fits in a quarter of the plate. */
const ruler = (cm: number) => [10, 5, 2, 1, 0.5, 0.2, 0.1].find((l) => l <= cm * 0.26) ?? 0.1

/**
 * The specimen under the knife. Drag across the plate to cut it open: the blade follows the finger,
 * and everything behind it is lifted away to show the inside. Each structure gets its name as the blade passes it.
 */
export function Knife({ id, whole, section, parts = [], cm }: { id: string; whole: string; section: string; parts?: PlatePart[]; cm?: number }) {
  const fig = useRef<HTMLElement>(null), seen = useRef('')
  const box = useRef<HTMLDivElement>(null), cv = useRef<HTMLCanvasElement>(null), size = useSize(box), now = useRef(size), info = plateInfo(`${id}-whole`)
  now.current = size
  const [cut, setCut] = useState(0), [failed, setFailed] = useState(false), [round, again] = useState(0)
  const s = useRef<{ a: Maps | null; b: Maps | null; at: number; to: number; raf: number; p: number; t0: number; last: number; moving: boolean; hint: boolean }>(null!)
  s.current ??= { a: null, b: null, at: 0, to: 0, raf: 0, p: 0, t0: 0, last: 0, moving: false, hint: true }

  const draw = () => {
    const q = s.current, c = cv.current, size = now.current, press = Press.get(); if (!c || !q.a || !size || !press) return
    const w = size.w, h = Math.round((w * info.h) / info.w), d = q.moving ? Math.min(2, dpr()) : dpr(), W = Math.round(w * d), H = Math.round(h * d), ctx = c.getContext('2d')!
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H }
    // The blade leans a little, like a knife held in the right hand.
    const lean = 0.14, len = Math.hypot(1, lean), x = -0.09 * w + q.at * 1.18 * w
    press.print(ctx, { w, h, dpr: d, a: q.a, b: q.b, knife: q.b && q.at > 0 ? [x, h / 2, -1 / len, lean / len] : undefined, cell: cellFor(w, dpr()), progress: q.p })
    box.current!.style.setProperty('--x', `${x.toFixed(1)}px`)
    const shown = parts.map((c) => (q.b && q.at > 0 && c.x * w < x + lean * (c.y * h - h / 2) ? '1' : '0')).join('')
    if (shown !== seen.current) { seen.current = shown; fig.current!.querySelectorAll<HTMLElement>('[data-part]').forEach((e) => e.toggleAttribute('data-on', shown[+e.dataset.part!] === '1')) }
  }
  const tick = (t: number) => {
    const q = s.current, dt = Math.min(40, t - (q.last || t)); q.last = t; q.raf = 0; let more = false
    if (q.p < 1) { q.p = Math.min(1, 1 - (1 - Math.min(1, (t - q.t0) / 1300)) ** 1.6); more = true }
    const gap = q.to - q.at
    if (Math.abs(gap) > 0.0008) { q.at += gap * (1 - Math.exp(-dt / 55)); more = true } else q.at = q.to
    q.moving = more; draw(); if (more) q.raf = requestAnimationFrame(tick)
  }
  const wake = () => { const q = s.current; if (!q.raf) { q.last = 0; q.raf = requestAnimationFrame(tick) } }
  const to = (v: number, now = false) => { const q = s.current; q.to = Math.max(0, Math.min(1, v)); if (now) q.at = q.to; setCut(Math.round(q.to * 100)); wake() }

  useEffect(() => { const f = () => again((n) => n + 1); addEventListener('press-restart', f); return () => removeEventListener('press-restart', f) }, [])
  useEffect(() => {
    const press = Press.get(); let live = true; if (!press) { setFailed(true); return }
    const q = s.current, whole = press.hold(`${id}-whole`); let inside = { drop: () => {} }; q.a = q.b = null; q.p = reducedMotion() ? 1 : 0
    whole.ready.then((a) => {
      if (!live) return; q.a = a; q.t0 = performance.now(); wake()
      const h = press.hold(`${id}-section`); inside = h
      return h.ready.then((b) => {
        if (!live) return; q.b = b; wake()
        // A short first cut shows what the plate can do, then the hand takes over.
        if (!reducedMotion() && q.hint) setTimeout(() => { if (live && q.hint && q.to === 0) to(0.36) }, 1500)
      })
    }).catch(() => live && setFailed(true))
    return () => { live = false; whole.drop(); inside.drop(); q.a = q.b = null; cancelAnimationFrame(q.raf); q.raf = 0 }
  }, [id, round]) // eslint-disable-line
  useEffect(() => { if (size) wake() }, [size?.w]) // eslint-disable-line

  const drag = useRef(false)
  const at = (e: PointerEvent) => { const r = box.current!.getBoundingClientRect(); return ((e.clientX - r.left) / r.width + 0.09) / 1.18 }
  const down = (e: PointerEvent) => { if (e.pointerType === 'mouse' && e.button) return; s.current.hint = false; drag.current = true; e.currentTarget.setPointerCapture(e.pointerId); to(at(e)) }
  const move = (e: PointerEvent) => { if (drag.current) to(at(e)) }
  const up = () => { drag.current = false }
  const key = (e: KeyboardEvent) => { if (e.key === 'Home') { e.preventDefault(); to(0) } if (e.key === 'End') { e.preventDefault(); to(1) } s.current.hint = false }
  return (
    <figure className="knife" ref={fig} style={{ '--ratio': info.w / info.h } as CSSProperties}>
      <div ref={box} className="knife-plate" style={{ aspectRatio: `${info.w} / ${info.h}` }} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up}>
        {failed ? <FlatPlate name={cut > 50 ? `${id}-section` : `${id}-whole`} info={info} /> : <canvas ref={cv} aria-hidden="true" />}
        {parts.length > 0 && !failed && <div className="parts" aria-hidden="true">
          <svg viewBox="0 0 100 100" preserveAspectRatio="none">{parts.map((c, i) => { const d = `M${c.ax * 100} ${c.ay * 100}L${c.x * 100} ${c.y * 100}`; return <g key={i} data-part={i}><path d={d} pathLength="1" className="halo" /><path d={d} pathLength="1" /></g> })}</svg>
          {parts.map((c, i) => <i key={i} data-part={i} className="part-dot" style={{ left: pc(c.x), top: pc(c.y) }} />)}
          {parts.map((c, i) => <span key={i} data-part={i} className={`part-name ${c.side}`} style={{ left: pc(c.ax), top: pc(c.ay) }}><i className="data">{i + 1}</i><b>{c.text}</b></span>)}
        </div>}
        <span className="blade" aria-hidden="true" data-on={cut > 0 && cut < 100 ? '' : undefined}><i /></span>
      </div>
      <figcaption className="knife-key small">
        <span aria-hidden="true">Whole</span>
        <input type="range" min={0} max={100} value={cut} aria-label="Cut the specimen open" aria-valuetext={cut < 8 ? whole : cut > 92 ? section : `Cut ${cut} percent across. ${section}`}
          onChange={(e) => { s.current.hint = false; to(+e.target.value / 100) }} onKeyDown={key} />
        <span aria-hidden="true">Cut open</span>
      </figcaption>
      {(parts.length > 0 || cm) && <div className="knife-foot small">
        {parts.length > 0 && <ol aria-label="Parts shown when cut open">{parts.map((c, i) => <li key={i} data-part={i}><i>{i + 1}</i>{c.text}</li>)}</ol>}
        {cm && size && <span className="scale"><i style={{ width: `${((ruler(cm) / cm) * size.w).toFixed(1)}px` }} />{ruler(cm) < 1 ? `${ruler(cm) * 10} mm` : `${ruler(cm)} cm`}</span>}
      </div>}
    </figure>
  )
}
