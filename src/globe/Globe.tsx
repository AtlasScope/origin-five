import { useEffect, useRef, type KeyboardEvent, type PointerEvent } from 'react'
import { GlobeGL, project, type Cell, type Regions, type View } from './globe'
import { loadLand, woodcut } from './woodcut'
import { dpr, reducedMotion, useSize } from '../ui/useSize'

export type Pin = { id: string; name: string; home: [number, number]; tint: string; rank: number | null; held: boolean }
export type Frame = (w: number, h: number) => { x: number; y: number; r: number }
type Geo = { regions: Regions; ranges: Record<string, { native: string[]; introduced: string[] }>; sheets: Record<string, { cells: Cell[] }> }

let geo: Promise<Geo> | undefined
export const loadGeo = () => (geo ??= Promise.all(['regions', 'ranges', 'gbif'].map((n) => fetch(`/geo/${n}.json`).then((r) => r.json()))).then(([regions, ranges, sheets]) => ({ regions, ranges, sheets })))

const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255) as [number, number, number]
const wrap = (d: number) => ((((d + 180) % 360) + 360) % 360) - 180
const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2)

/**
 * The engraved globe. Drag to spin it; the plant nearest the middle comes into focus.
 * Pins are real buttons: arrow keys walk through them in order and Enter opens one.
 */
export function Globe({ pins, focus, onFocus, onOpen, frame, start, tilt = 0.72, still = false, sheets = true, label }: {
  pins: Pin[]; focus: string; onFocus?: (id: string, by: 'globe' | 'key') => void; onOpen?: (id: string) => void
  frame: Frame; start?: [lat: number, lon: number]; tilt?: number; still?: boolean; sheets?: boolean; label: string
}) {
  const box = useRef<HTMLDivElement>(null), cv = useRef<HTMLCanvasElement | null>(null), marks = useRef(new Map<string, HTMLButtonElement>()), size = useSize(box)
  const world = useRef<{ gl: GlobeGL | null; /** Set only when WebGL is missing. */ land: Uint8Array | null; geo: Geo | null; view: View; fly: { a: [number, number]; b: [number, number]; t0: number; ms: number } | null; v: number; drag: { x: number; y: number; t: number; moved: number } | null; range: { id: string; on: number; want: string; since: number }; raf: number; last: number; slow: number; scale: number }>(null!)
  world.current ??= { gl: null, land: null, geo: null, view: { lon: start?.[1] ?? 20, lat: start?.[0] ?? 12, r: 100, x: 0, y: 0 }, fly: null, v: 0, drag: null, range: { id: '', on: 0, want: '', since: 0 }, raf: 0, last: 0, slow: 0, scale: 1 }
  const latest = useRef({ pins, focus, onFocus, sheets }); latest.current = { pins, focus, onFocus, sheets }

  const place = () => {
    const { view } = world.current
    for (const p of latest.current.pins) {
      const el = marks.current.get(p.id); if (!el) continue
      const q = project(p.home[0], p.home[1], view), on = q.z > 0.04
      el.style.transform = `translate3d(${q.x.toFixed(1)}px,${q.y.toFixed(1)}px,0)`; el.style.opacity = on ? String(Math.min(1, (q.z - 0.04) * 6)) : '0'; el.style.visibility = on || el === document.activeElement ? 'visible' : 'hidden'
    }
  }
  const nearest = (x: number, y: number, within: number, squash = 0.75) => {
    let best: string | null = null, d = within
    for (const p of latest.current.pins) { const q = project(p.home[0], p.home[1], world.current.view); if (q.z < 0.12) continue; const k = Math.hypot(q.x - x, (q.y - y) * squash); if (k < d) { d = k; best = p.id } }
    return best
  }

  const tick = (t: number) => {
    const s = world.current, dt = Math.min(48, t - (s.last || t)); let busy = false; s.last = t; s.raf = 0
    if (s.fly) {
      const k = Math.min(1, (t - s.fly.t0) / s.fly.ms), e = ease(k)
      s.view.lat = s.fly.a[0] + (s.fly.b[0] - s.fly.a[0]) * e; s.view.lon = s.fly.a[1] + wrap(s.fly.b[1] - s.fly.a[1]) * e
      if (k >= 1) s.fly = null; else busy = true
    } else if (!s.drag && Math.abs(s.v) > 0.002) { s.view.lon += s.v * dt; s.v *= Math.exp(-dt / 340); busy = true } else if (!s.drag) s.v = 0
    if (s.drag || Math.abs(s.v) > 0.002) { const id = nearest(s.view.x, s.view.y, s.view.r * 0.8); if (id && id !== latest.current.focus) latest.current.onFocus?.(id, 'globe') }
    // Swap the painted range once the hand slows down, so spinning stays smooth.
    const r = s.range
    if (r.want !== r.id && t - r.since > 130 && s.geo && s.gl) {
      r.on = Math.max(0, r.on - dt / 110); busy = true
      if (r.on <= 0) { const g = s.geo.ranges[r.want], p = latest.current.pins.find((x) => x.id === r.want); if (g && p) { s.gl.setRange(s.geo.regions, g.native, g.introduced); s.gl.setDots(s.geo.sheets[r.want]?.cells ?? []); s.gl.tint = hex(p.tint) } r.id = r.want }
    } else if (r.want !== r.id) busy = true
    else if (r.on < 1) { r.on = Math.min(1, r.on + dt / 420); busy = true }
    if (busy && dt > 26) s.slow++; if (s.slow > 6 && s.scale > 0.55) { s.scale = Math.max(0.5, s.scale * 0.75); s.slow = 0 }
    paint(busy || !!s.drag); place()
    if (busy) wake()
  }
  const paint = (moving: boolean) => {
    const s = world.current, c = cv.current; if (!c || (!s.gl?.ready && !s.land)) return
    const w = c.clientWidth, h = c.clientHeight, d = moving ? Math.min(dpr(2.5), 2.5) * s.scale : dpr(3), W = Math.round(w * d), H = Math.round(h * d)
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H }
    if (s.land) { const g = s.geo?.ranges[s.range.want], p = latest.current.pins.find((x) => x.id === s.range.want); woodcut(c.getContext('2d')!, d, s.view, s.land, g && p && s.geo ? { regions: s.geo.regions, native: g.native, introduced: g.introduced, tint: p.tint } : undefined) }
    else s.gl!.draw(s.view, { dpr: d, range: s.range.on, dots: latest.current.sheets ? s.range.on : 0 })
  }
  const wake = () => { const s = world.current; if (!s.raf) s.raf = requestAnimationFrame(tick) }

  useEffect(() => {
    const s = world.current, host = box.current!; let live = true
    // The canvas is made here, not in the markup, because a canvas that has lost WebGL can never draw again.
    const canvas = () => { cv.current?.remove(); const c = document.createElement('canvas'); c.setAttribute('aria-hidden', 'true'); host.prepend(c); return (cv.current = c) }
    const byHand = () => { s.gl = null; canvas(); void Promise.all([loadLand(), loadGeo()]).then(([l, g]) => { if (live) { s.land = l; s.geo = g; host.setAttribute('data-ready', ''); wake() } }).catch(() => {}) }
    const c = canvas(), lost = (e: Event) => { e.preventDefault(); if (live) byHand() }
    try { s.gl = new GlobeGL(c); c.addEventListener('webglcontextlost', lost); Promise.all([loadGeo(), s.gl.load()]).then(([g]) => { if (live) { s.geo = g; host.setAttribute('data-ready', ''); wake() } }).catch(() => live && byHand()) } catch { byHand() }
    return () => { live = false; cancelAnimationFrame(s.raf); s.raf = 0; c.removeEventListener('webglcontextlost', lost); s.gl?.gl.getExtension('WEBGL_lose_context')?.loseContext(); s.gl = null; s.land = null; s.range = { ...s.range, id: '', on: 0 }; cv.current?.remove(); cv.current = null; host.removeAttribute('data-ready') }
  }, []) // eslint-disable-line
  useEffect(() => { if (!size) return; Object.assign(world.current.view, frame(size.w, size.h)); wake() }, [size?.w, size?.h, frame])
  useEffect(() => {
    const s = world.current, p = pins.find((x) => x.id === focus); if (!p) return
    if (s.range.want !== focus) { s.range.want = focus; s.range.since = performance.now() }
    if (!s.drag && Math.abs(s.v) <= 0.002) {
      const to: [number, number] = [Math.max(-46, Math.min(46, p.home[0] * tilt)), p.home[1]], a: [number, number] = [s.view.lat, wrap(s.view.lon)], far = Math.hypot(wrap(to[1] - a[1]), to[0] - a[0])
      if (reducedMotion() || far < 0.5) { s.view.lat = to[0]; s.view.lon = to[1]; s.fly = null } else s.fly = { a, b: to, t0: performance.now(), ms: Math.min(1500, 520 + far * 7) }
    }
    wake()
  }, [focus]) // eslint-disable-line
  useEffect(wake, [pins, sheets]) // eslint-disable-line

  const down = (e: PointerEvent) => { if (still || (e.pointerType === 'mouse' && e.button !== 0)) return; const s = world.current; s.fly = null; s.v = 0; s.drag = { x: e.clientX, y: e.clientY, t: e.timeStamp, moved: 0 }; e.currentTarget.setPointerCapture(e.pointerId) }
  const move = (e: PointerEvent) => {
    const s = world.current, d = s.drag; if (!d) return
    const dx = e.clientX - d.x, dy = e.clientY - d.y, k = 57.3 / s.view.r, dt = Math.max(1, e.timeStamp - d.t)
    s.view.lon -= dx * k; if (e.pointerType !== 'touch') s.view.lat = Math.max(-62, Math.min(62, s.view.lat + dy * k))
    s.v = s.v * 0.6 + ((-dx * k) / dt) * 0.4; d.moved += Math.abs(dx) + Math.abs(dy); d.x = e.clientX; d.y = e.clientY; d.t = e.timeStamp; wake()
  }
  const up = (e: PointerEvent) => {
    const s = world.current, d = s.drag; if (!d) return
    s.drag = null
    if (d.moved < 7 && e.type === 'pointerup') { s.v = 0; const b = box.current!.getBoundingClientRect(), id = nearest(e.clientX - b.left, e.clientY - b.top, 44, 1); if (id) { if (id === focus) onOpen?.(id); else onFocus?.(id, 'key') } }
    else if (reducedMotion() || e.timeStamp - d.t > 90) s.v = 0
    wake()
  }
  const key = (e: KeyboardEvent) => {
    const i = pins.findIndex((p) => p.id === focus), step = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? -1 : 0
    if (!step) return
    e.preventDefault(); const next = pins[(i + step + pins.length) % pins.length], el = marks.current.get(next.id); onFocus?.(next.id, 'key')
    // The next pin may still be on the far side. A hidden button cannot take focus, so show it first and let the globe turn to it.
    if (el) { el.style.visibility = 'visible'; el.focus({ preventScroll: true }) }
  }
  return (
    <div ref={box} className={`globe${still ? ' still' : ''}`} role="group" aria-label={label} onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onKeyDown={key}>
      {pins.map((p) => (
        <button key={p.id} ref={(el) => { if (el) marks.current.set(p.id, el); else marks.current.delete(p.id) }} className={`pin${p.id === focus ? ' on' : ''}${p.rank && p.rank <= 5 && !p.held ? ' top5' : ''}${p.held ? ' held' : ''}`}
          tabIndex={p.id === focus ? 0 : -1} aria-label={`${p.name}${p.rank && !p.held ? `, ranked ${p.rank}` : p.held ? ', held at the food-use gate' : ''}`} onClick={(e) => { if (e.detail === 0) onOpen?.(p.id) }}>
          <i>{p.rank && p.rank <= 5 && !p.held ? p.rank : ''}</i>
        </button>
      ))}
    </div>
  )
}
