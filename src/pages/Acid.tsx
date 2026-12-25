import { useEffect, useMemo, useRef, useState, type CSSProperties, type KeyboardEvent, type PointerEvent } from 'react'
import type { ColorSeries } from '../data/plant.ts'
import { chroma, hue, hueAt, hueWord, lch } from '../engine/color.ts'
import { Plate } from '../press/Plate'
import { Cite } from '../ui/Cite'
import { num } from '../ui/num'
import { reducedMotion, useSize } from '../ui/useSize'
import './acid.css'

/** Depth on screen is ours, the same for every reading. Each lab used its own dose and glass, so only hue can be compared. */
const deep = (h: number) => lch(38, 50, h), bright = (h: number) => lch(52, 58, h)
const f1 = (n: number) => n.toFixed(1), f2 = (n: number) => n.toFixed(2)

/**
 * The screen becomes the drink. Acidity moves the pigment through its published colors.
 * A solid bar is a reading from a paper; hatching is a line we drew between two of them.
 */
export default function Acid({ id, name, data }: { id: string; name: string; data: ColorSeries }) {
  const root = useRef<HTMLElement>(null), strip = useRef<HTMLDivElement>(null), size = useSize(strip), calm = reducedMotion()
  const [pH, setPH] = useState(calm ? data.land : data.start), move = useRef({ raf: 0, touched: calm })
  const at = useMemo(() => hueAt(data.points, pH), [data, pH]), drink = data.drinks.find((d) => Math.abs(d.pH - pH) < 0.004), odd = data.odd?.find((o) => Math.abs(o.pH - pH) < 0.004)
  const wave = useWave(pH, calm)

  const glide = (to: number, ms = 900) => {
    const m = move.current; cancelAnimationFrame(m.raf); if (calm) { setPH(to); return }
    let from = NaN, t0 = 0
    const step = (t: number) => { if (!t0) t0 = t; const k = Math.min(1, (t - t0) / ms), e = k < 0.5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2; setPH((v) => { if (Number.isNaN(from)) from = v; return k === 1 ? to : +(from + (to - from) * e).toFixed(3) }); if (k < 1) m.raf = requestAnimationFrame(step) }
    m.raf = requestAnimationFrame(step)
  }
  // The drink is blue when a visitor arrives. Then it is made as sour as a real citrus soda.
  useEffect(() => {
    if (move.current.touched || !strip.current) return
    const o = new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting)) { o.disconnect(); setTimeout(() => { if (!move.current.touched) { move.current.touched = true; glide(data.land, 3200) } }, 700) } }, { threshold: 0.9 })
    o.observe(strip.current); return () => o.disconnect()
  }, []) // eslint-disable-line
  useEffect(() => () => cancelAnimationFrame(move.current.raf), [])

  const span = data.to - data.from, go = (v: number) => { move.current.touched = true; cancelAnimationFrame(move.current.raf); setPH(Math.max(data.from, Math.min(data.to, v))) }
  const drag = useRef(false), from = (e: PointerEvent) => {
    const r = strip.current!.getBoundingClientRect(), v = data.from + ((e.clientX - r.left) / r.width) * span
    const near = data.points.reduce((m, p) => (Math.abs(p.pH - v) < Math.abs(m.pH - v) ? p : m)); go(Math.abs(near.pH - v) * (r.width / span) < 5 ? near.pH : +v.toFixed(2))
  }
  const key = (e: KeyboardEvent) => {
    const p = [...data.points.map((x) => x.pH)].sort((a, b) => a - b)
    if (e.key === 'PageUp') { e.preventDefault(); go(p.find((x) => x > pH + 0.004) ?? data.to) } else if (e.key === 'PageDown') { e.preventDefault(); go([...p].reverse().find((x) => x < pH - 0.004) ?? data.from) }
  }
  const state = at.measured ? `Measured in ${data.media[at.measured.in].label}.` : at.outside ? 'Nobody we found has measured this. The color is held at the nearest reading.' : at.from.in === at.to.in ? `Not measured. Our line between pH ${f2(at.from.pH)} and ${f2(at.to.pH)}.` : `Not measured. Our line between two different drinks, at pH ${f2(at.from.pH)} and ${f2(at.to.pH)}.`
  return (
    <section ref={root} className="acid" aria-labelledby="acid" style={{ '--wet': deep(at.hue) } as CSSProperties}>
      <div className="acid-wet" aria-hidden="true"><svg viewBox="0 0 100 10" preserveAspectRatio="none"><path ref={wave} d="M0 10V6H100V10Z" /></svg></div>
      <div className="acid-in wrap">
        <header><h2 id="acid">{data.title}</h2><p>{data.lead}</p></header>
        <div className="acid-flower"><Plate id={id} alt={`Engraving of ${name}, half under the surface of the drink`} still /></div>
        <div className="acid-read">
          <p className="acid-ph"><b>pH {f1(Math.round(pH * 10) / 10)}</b><span>{hueWord(at.hue)}</span></p>
          <p className="acid-state" data-real={at.measured ? '' : undefined}>{drink && <><strong>{drink.label}</strong> sits here.<Cite of={[drink.claim]} /> </>}{state}{at.measured && <Cite of={[at.measured.claim]} />}{odd && <> {odd.text}</>}</p>
          <div ref={strip} className="litmus" onPointerDown={(e) => { if (e.pointerType === 'mouse' && e.button) return; drag.current = true; e.currentTarget.setPointerCapture(e.pointerId); from(e) }} onPointerMove={(e) => { if (drag.current) from(e) }} onPointerUp={() => { drag.current = false }} onPointerCancel={() => { drag.current = false }}>
            {size && <Strip data={data} w={size.w} pH={pH} />}
            <input type="range" min={data.from} max={data.to} step={0.01} value={pH} onChange={(e) => go(+e.target.value)} onKeyDown={key} aria-label="Acidity, as pH" aria-valuetext={`pH ${f2(pH)}, ${hueWord(at.hue).toLowerCase()}. ${state}`} />
          </div>
          <p className="acid-key data"><span><i className="k-real" />Measured, {data.points.length} readings</span><span><i className="k-drawn" />Drawn by us</span></p>
          <div className="acid-try"><p className="data" id="acid-try">As sour as</p><ul aria-labelledby="acid-try">{data.drinks.map((d) => <li key={d.label}><button className="data" aria-pressed={drink === d} onClick={() => { move.current.touched = true; glide(d.pH) }}>{d.label} <b>{f1(d.pH)}</b></button></li>)}</ul></div>
        </div>
      </div>
      <div className="acid-dry"><div className="wrap">
        {data.agree && <p>{data.agree.text}<Cite of={data.agree.claims} /></p>}
        {data.light && <figure className="lamp"><figcaption><h3>Then light gets to it</h3><p>{data.light.text}<Cite of={data.light.claims} /></p></figcaption>
          <Vial left={data.light.covered} name="Kept covered" h={hueAt(data.points, data.light.pH).hue} /><Vial left={data.light.lit} name="Under a lamp" h={hueAt(data.points, data.light.pH).hue} /></figure>}
        {data.life && <p className="life"><b>{num(data.life.lo)} to {num(data.life.hi)}</b> {data.life.text}<Cite of={data.life.claims} /></p>}
        <p className="acid-warn">{data.warning}</p>
        <details className="acid-table"><summary className="data">All {data.points.length} readings</summary>
          <div className="scroll" tabIndex={0} role="region" aria-label="Readings table"><table className="data"><thead><tr><th>pH</th><th>L*</th><th>a*</th><th>b*</th><th>Hue</th><th>Measured in</th></tr></thead>
            <tbody>{data.points.map((p) => <tr key={p.claim}><td>{f2(p.pH)}</td><td>{f2(p.lab[0])}</td><td>{f2(p.lab[1])}</td><td>{f2(p.lab[2])}</td><td><i style={{ background: bright(hue(p.lab)) }} />{Math.round(hue(p.lab))}°</td><td>{data.media[p.in].label}<Cite of={[p.claim]} /></td></tr>)}</tbody></table></div>
          <p className="small">Hue is the angle of a* and b*, worked out from each reading. Depth on this page is ours and is the same everywhere: the readings range from L* {f1(Math.min(...data.points.map((p) => p.lab[0])))} to {f1(Math.max(...data.points.map((p) => p.lab[0])))} and chroma {f1(Math.min(...data.points.map((p) => chroma(p.lab))))} to {f1(Math.max(...data.points.map((p) => chroma(p.lab))))}, because every lab used its own dose and glass. {Object.values(data.media).map((m) => m.detail).join('. ')}.</p></details>
      </div></div>
    </section>
  )
}

/** A paper test strip. Readings are printed solid; the space between them is hatched. */
function Strip({ data, w, pH }: { data: ColorSeries; w: number; pH: number }) {
  const H = 66, x = (v: number) => ((v - data.from) / (data.to - data.from)) * w
  const hatch = useMemo(() => { const n = Math.floor((w + 20) / 5); return Array.from({ length: n }, (_, i) => { const cx = i * 5 - 6, v = data.from + ((cx + 6) / w) * (data.to - data.from), a = hueAt(data.points, v); return a.outside ? null : { cx, c: bright(a.hue) } }) }, [data, w]) // eslint-disable-line
  return (
    <svg className="lit-print" viewBox={`0 0 ${w} ${H + 24}`} width={w} height={H + 24} aria-hidden="true">
      <defs><clipPath id="strip-in"><rect x="0" y="0" width={w} height={H} /></clipPath></defs>
      <rect className="lit-paper" x="0" y="0" width={w} height={H} />
      <g clipPath="url(#strip-in)">
        {hatch.map((l, i) => l && <path key={i} d={`M${l.cx} ${H - 17}L${l.cx + 12} 17`} stroke={l.c} strokeWidth="1.1" />)}
        {data.points.map((p) => <rect key={p.claim} x={x(p.pH) - 2.8} y={6} width={5.6} height={H - 12} fill={bright(hue(p.lab))} />)}
      </g>
      {Array.from({ length: data.to - data.from + 1 }, (_, i) => data.from + i).map((v) => <text key={v} className="data" x={x(v)} y={H + 19} textAnchor={v === data.from ? 'start' : v === data.to ? 'end' : 'middle'}>{v}</text>)}
      <g transform={`translate(${x(pH).toFixed(2)} 0)`}><path className="lit-hand" d={`M0 -9V${H + 7}`} /><path className="lit-grip" d="M-7 -9H7L0 3Z" /></g>
    </svg>
  )
}

function Vial({ left, name, h }: { left: number; name: string; h: number }) {
  // Pigment left sets the depth of the wash, so the picture is a drawing of the number and not a photograph.
  return <div className="vial"><i style={{ background: lch(94 - 0.56 * left, 0.5 * left, h) }} /><b>{left}%</b><span className="data">{name}</span></div>
}

/** The surface tips when the acidity moves and settles again. It costs nothing at rest. */
function useWave(v: number, calm: boolean) {
  const path = useRef<SVGPathElement>(null), s = useRef({ tilt: 0, vel: 0, last: v, raf: 0, t: 0 })
  useEffect(() => {
    const q = s.current, d = v - q.last; q.last = v; if (calm || !d) return
    q.vel += Math.max(-9, Math.min(9, d * 26))
    const step = (t: number) => {
      const dt = Math.min(0.032, (t - (q.t || t)) / 1000 || 0.016); q.t = t; q.vel += (-q.tilt * 74 - q.vel * 3.1) * dt; q.tilt += q.vel * dt; q.tilt = Math.max(-3.4, Math.min(3.4, q.tilt))
      const y = (k: number) => (6 + q.tilt * Math.cos(Math.PI * k) + q.tilt * 0.28 * Math.cos(3 * Math.PI * k)).toFixed(2), pts = Array.from({ length: 21 }, (_, i) => `${i * 5} ${y(i / 20)}`)
      path.current?.setAttribute('d', `M0 11L${pts.join('L')}L100 11Z`)
      if (Math.abs(q.tilt) > 0.012 || Math.abs(q.vel) > 0.04) q.raf = requestAnimationFrame(step); else { q.raf = 0; q.t = 0; q.tilt = q.vel = 0; path.current?.setAttribute('d', 'M0 11V6H100V11Z') }
    }
    if (!q.raf) q.raf = requestAnimationFrame(step)
  }, [v, calm])
  useEffect(() => () => cancelAnimationFrame(s.current.raf), [])
  return path
}
