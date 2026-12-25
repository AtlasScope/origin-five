import { useEffect, useRef, useState, type PointerEvent } from 'react'
import { Press, type Ball } from './press'
import { dpr, reducedMotion, useSize } from '../ui/useSize'

export type Shape = { label: string; kind: 'molecule' | 'protein' | 'crystal'; source: string; formula: string; mass: number | null; el: string; xyz: number[]; bonds: number[] }

const RADIUS: Record<string, number> = { C: 0.36, O: 0.39, N: 0.39, S: 0.52, P: 0.5 }
const TILT = 0.32 // resting tilt, radians
const rgb = (h: string) => parseInt(h.slice(1), 16)
const COLOR: Record<string, number> = { C: rgb('#a39a86'), O: rgb('#c8472c'), N: rgb('#3f6fae'), S: rgb('#d9a72c'), P: rgb('#e08f2e') }

export function ball(s: Shape): Ball {
  const n = s.el.length / 2, big = s.kind === 'protein'
  const atoms = Array.from({ length: n }, (_, i) => { const e = s.el.slice(i * 2, i * 2 + 2).trim(); return { x: s.xyz[i * 3] / 100, y: s.xyz[i * 3 + 1] / 100, z: s.xyz[i * 3 + 2] / 100, r: big ? (e === 'S' ? 1.35 : 1.1) : (RADIUS[e] ?? 0.4), color: big && e !== 'S' ? COLOR.C : (COLOR[e] ?? COLOR.C) } })
  const bonds: Ball['bonds'] = []; for (let i = 0; i < s.bonds.length; i += 3) bonds.push([s.bonds[i], s.bonds[i + 1], s.bonds[i + 2]])
  return { atoms, bonds, radius: Math.max(...atoms.map((a) => Math.hypot(a.x, a.y, a.z) + a.r)) }
}

/** An engraved molecule the reader can turn. */
export function Molecule({ shape, className = '', max = 1 }: { shape: Shape; className?: string; max?: number }) {
  const box = useRef<HTMLDivElement>(null), cv = useRef<HTMLCanvasElement>(null), size = useSize(box), now = useRef(size), [on, setOn] = useState(false), [failed, setFailed] = useState(false)
  now.current = size
  const s = useRef({ rx: -TILT, ry: 0.42, v: 0, vy: 0, raf: 0, last: 0, p: 0, t0: 0, drag: null as null | { x: number; y: number; t: number }, b: null as Ball | null })
  const extent = useRef({ x: 1, y: 1 })
  useEffect(() => { const b = ball(shape); s.current.b = b; extent.current = { x: Math.max(...b.atoms.map((a) => Math.hypot(a.x, a.z) + a.r)), y: Math.max(...b.atoms.map((a) => Math.abs(a.y) * Math.cos(TILT) + Math.hypot(a.x, a.z) * Math.sin(TILT) + a.r)) }; s.current.p = 0; s.current.t0 = 0; wake() }, [shape]) // eslint-disable-line
  useEffect(() => { const o = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) { setOn(true); o.disconnect() } }, { rootMargin: '-8% 0px' }); o.observe(box.current!); return () => o.disconnect() }, [])
  const draw = () => {
    const q = s.current, c = cv.current, size = now.current, press = Press.get(); if (!c || !size || !q.b) return
    if (!press) { setFailed(true); return }
    const d = q.drag || Math.abs(q.v) > 0.0001 ? Math.min(2, dpr()) : dpr(), W = Math.round(size.w * d), H = Math.round(size.h * d); if (!W || !H) return
    if (c.width !== W || c.height !== H) { c.width = W; c.height = H }
    const [sx, cx, sy, cy] = [Math.sin(q.rx), Math.cos(q.rx), Math.sin(q.ry), Math.cos(q.ry)]
    const m = new Float32Array([cy, sx * sy, -cx * sy, 0, cx, sx, sy, -sx * cy, cx * cy])
    const zoom = Math.min((size.w * 0.47) / extent.current.x, (size.h * 0.47) / extent.current.y, (shape.kind === 'protein' ? 9 : 34) * max)
    press.molecule(c.getContext('2d')!, { w: size.w, h: size.h, dpr: d, ball: q.b, m, zoom, progress: q.p })
  }
  const tick = (t: number) => {
    const q = s.current, dt = Math.min(40, t - (q.last || t)); q.last = t; q.raf = 0; q.t0 ||= t; let more = false
    if (q.p < 1) { q.p = reducedMotion() ? 1 : Math.min(1, (t - q.t0) / 900); if (!reducedMotion()) q.ry += dt * 0.0007 * (1 - q.p); more = q.p < 1 }
    if (!q.drag && Math.hypot(q.v, q.vy) > 0.00006) { q.ry += q.v * dt; q.rx = Math.max(-1.35, Math.min(1.35, q.rx + q.vy * dt)); const k = Math.exp(-dt / 420); q.v *= k; q.vy *= k; more = true } else if (!q.drag) q.v = q.vy = 0
    draw(); if (more) q.raf = requestAnimationFrame(tick)
  }
  const wake = () => { const q = s.current; if (!q.raf) { q.last = 0; q.raf = requestAnimationFrame(tick) } }
  useEffect(() => { if (on && size) wake() }, [on, size?.w, size?.h]) // eslint-disable-line
  useEffect(() => () => { cancelAnimationFrame(s.current.raf); s.current.raf = 0 }, [])
  const down = (e: PointerEvent) => { s.current.drag = { x: e.clientX, y: e.clientY, t: e.timeStamp }; s.current.v = s.current.vy = 0; e.currentTarget.setPointerCapture(e.pointerId) }
  const move = (e: PointerEvent) => {
    const q = s.current, d = q.drag; if (!d) return
    const dx = e.clientX - d.x, dy = e.pointerType === 'touch' ? 0 : e.clientY - d.y, dt = Math.max(1, e.timeStamp - d.t)
    q.ry += dx * 0.009; q.rx = Math.max(-1.35, Math.min(1.35, q.rx + dy * 0.009)); q.v = q.v * 0.5 + ((dx * 0.009) / dt) * 0.5; q.vy = q.vy * 0.5 + ((dy * 0.009) / dt) * 0.5; Object.assign(d, { x: e.clientX, y: e.clientY, t: e.timeStamp }); wake()
  }
  const up = (e: PointerEvent) => { const q = s.current; if (q.drag && (e.timeStamp - q.drag.t > 80 || reducedMotion())) q.v = q.vy = 0; q.drag = null; wake() }
  const key = (e: React.KeyboardEvent) => { const d = e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : 0; if (d) { e.preventDefault(); s.current.ry += d * 0.35; wake() } }
  return (
    <div ref={box} className={`molecule ${className}`} role="img" tabIndex={0} aria-label={`${shape.label}, ${shape.formula}. ${{ protein: 'Backbone of the protein, one bead per amino acid.', crystal: 'Shape measured by X-ray.', molecule: 'Computed shape.' }[shape.kind]} Arrow keys turn it.`}
      onPointerDown={down} onPointerMove={move} onPointerUp={up} onPointerCancel={up} onKeyDown={key}>
      {failed ? <p className="small">{shape.formula}</p> : <canvas ref={cv} aria-hidden="true" />}
    </div>
  )
}
