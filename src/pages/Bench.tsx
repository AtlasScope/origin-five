import { useEffect, useMemo, useRef, useState, type PointerEvent } from 'react'
import { BRIEF } from '../data/index.ts'
import type { Exhibit, Mark } from '../data/plant.ts'
import { BY_ID } from '../data/roster.ts'
import { brings, depth, fromTrack, needs, scaleFor, toTrack } from '../engine/bench.ts'
import { hueAt, lch } from '../engine/color.ts'
import type { BriefId } from '../engine/types.ts'
import { Drink } from '../press/Drink'
import { Cite } from '../ui/Cite'
import { dv, lower, num } from '../ui/num'
import { useStore } from '../store'
import './bench.css'

const VESSEL: Record<BriefId, string> = { sparkling: 'can', smoothie: 'bottle', snack: 'bag' }
type Step = { grams: number; kind: Mark['kind'] | 'start' | 'dv'; label: string; text: string; claims: string[] }

export function Bench({ x }: { x: Exhibit }) {
  const { brief } = useStore(), b = x.briefs[brief], data = x.bench[brief]
  if (!b || !data) return null
  return <Serving key={brief} x={x} brief={brief} />
}

function Serving({ x, brief }: { x: Exhibit; brief: BriefId }) {
  const b = x.briefs[brief]!, { items, marks, look } = x.bench[brief]!, start = b.use.amount, form = lower(x.forms.find((f) => f.id === b.form)?.label ?? b.form), B = BRIEF[brief]
  const lead = items.find((i) => i.highDV >= 1), first = useMemo(() => scaleFor(marks.map((m) => m.grams), start), [marks, start])
  const steps = useMemo(() => {
    const list: Step[] = marks.map((m) => ({ ...m })), same = start !== null && list.find((m) => Math.abs(m.grams - start) < 1e-6)
    if (start !== null && !same) list.push({ grams: start, kind: 'start', label: 'Where we would start', text: b.use.text, claims: b.use.claims })
    if (lead && start) { const g = needs(lead, 10); if (g <= first.max && g > 0) list.push({ grams: +g.toPrecision(2), kind: 'dv', label: `10% of ${lower(lead.what)}, weakest lot`, text: `Even the poorest lot measured reaches a tenth of a Daily Value here. That is FDA’s floor for the words “good source”.`, claims: [] }) }
    return list.sort((p, q) => p.grams - q.grams)
  }, [marks, start, lead, first.max]) // eslint-disable-line
  const [grams, setGrams] = useState(start ?? marks[0]?.grams ?? 1), track = useRef<HTMLDivElement>(null), drag = useRef(false), S = first
  useEffect(() => setGrams(start ?? marks[0]?.grams ?? 1), [start, marks])
  const limit = marks.filter((m) => m.kind === 'rule').map((m) => m.grams).sort((p, q) => q - p)[0], over = limit !== undefined && grams > limit + 1e-9
  const here = [...steps].reverse().find((s) => s.grams <= grams + 1e-9), hex = look?.pH !== undefined && x.color ? lch(38, 52, hueAt(x.color.points, look.pH).hue) : look?.hex ?? BY_ID[x.id].tint
  const from = (e: PointerEvent) => { const r = track.current!.getBoundingClientRect(); let g = fromTrack((e.clientX - r.left) / r.width, S); const near = steps.find((s) => Math.abs(toTrack(s.grams, S) - toTrack(g, S)) < 0.022); if (near) g = near.grams; setGrams(g) }
  const rows = items.filter((i) => i.highDV > 0).map((i) => ({ i, v: brings(i, grams, start ?? 1), most: i.highDV * 1.6 })), top = Math.max(25, Math.min(100, Math.max(0, ...rows.map((r) => r.most))))
  const best = lead && brings(lead, grams, start ?? 1), part = (100 * grams) / B.grams
  return (
    <section className="bench" aria-labelledby="bench"><div className="wrap bench-in">
      <header><h2 id="bench">Make one {VESSEL[brief]}</h2><p>Slide the amount of {form}. The marks are doses that a rule, a taste panel or a trial has something to say about.</p></header>
      <figure className="bench-look"><Drink brief={brief} hex={hex} depth={depth(grams, start)} alt={`${B.name} with ${num(grams)} g of ${form}${look ? `, drawn ${look.word.toLowerCase()}` : ''}`} />
        {look && <figcaption><b>{look.word}</b> <span className="small">{look.basis === 'measured' ? 'Hue measured, depth drawn.' : look.basis === 'reported' ? 'Color described in a source, drawn by us.' : 'Color drawn by us.'}</span> {look.text}<Cite of={look.claims} /></figcaption>}</figure>
      <div className="bench-do">
        <p className="bench-g"><b>{num(grams)} g</b><span className="data">{part < 0.1 ? 'under 0.1' : num(+part.toPrecision(2))}% of a {B.serving}</span></p>
        <div ref={track} className="dose" style={{ ['--v' as never]: toTrack(grams, S), ['--lim' as never]: limit === undefined ? 1 : toTrack(limit, S) }} onPointerDown={(e) => { if (e.pointerType === 'mouse' && e.button) return; drag.current = true; e.currentTarget.setPointerCapture(e.pointerId); from(e) }} onPointerMove={(e) => { if (drag.current) from(e) }} onPointerUp={() => { drag.current = false }} onPointerCancel={() => { drag.current = false }}>
          <span className="dose-line" aria-hidden="true"><i /><em /></span>
          {steps.map((s) => <span key={s.kind + s.grams + s.label} className={`dose-mark k-${s.kind}`} style={{ left: `${toTrack(s.grams, S) * 100}%` }} aria-hidden="true" />)}
          <span className="dose-hand" aria-hidden="true" />
          <input type="range" min={0} max={S.max} step={S.step} value={grams} onChange={(e) => setGrams(+e.target.value)} aria-label={`Grams of ${form} per ${B.serving}`} aria-valuetext={`${num(grams)} grams${here ? `. ${here.label}` : ''}${over ? '. Past the highest level in the rule' : ''}`} />
        </div>
        <ol className="steps">{steps.map((s) => (
          <li key={s.kind + s.grams + s.label} className={s === here ? 'on' : ''}><button onClick={() => setGrams(s.grams)} aria-pressed={Math.abs(s.grams - grams) < 1e-9}><i className={`k-${s.kind}`} aria-hidden="true" /><span className="data">{num(s.grams)} g</span><b>{s.label}</b></button>{s === here && <p>{s.text}<Cite of={s.claims} /></p>}</li>))}</ol>
        {over && <p className="over"><b>Past the rule.</b> This is more than {num(limit!)} g, the highest level we found on paper.</p>}
        {rows.length > 0 && lead ? <>
          <h3>What that brings</h3>
          <ul className="dvs">{rows.map(({ i, v }) => <li key={i.nutrient}><span className="data">{i.what}</span><span className="dv-bar" aria-hidden="true"><i style={{ left: `${Math.min(100, (v.lowDV / top) * 100)}%`, right: `${Math.max(0, 100 - (v.highDV / top) * 100)}%` }} /><em style={{ left: `${(10 / top) * 100}%` }} /><em style={{ left: `${(20 / top) * 100}%` }} /></span><span className="data dv-num">{dv(v.lowDV)} to {dv(v.highDV)}</span></li>)}</ul>
          <p className="small">Share of an FDA Daily Value, from the weakest lot measured to the strongest. The ticks stand at 10% and 20%.</p>
          <p>{best!.lowDV >= 20 ? `Every lot measured clears 20% for ${lower(lead.what)}, FDA’s floor for the word “high”.` : best!.lowDV >= 10 ? `Every lot measured clears 10% for ${lower(lead.what)}, FDA’s floor for the words “good source”.` : best!.highDV >= 10 ? `The best lot clears 10% for ${lower(lead.what)}, FDA’s floor for “good source”. The weakest does not, so the word on the label depends on the lot.` : `Even the best lot stays under 10% for ${lower(lead.what)}, FDA’s floor for the words “good source”.`} <a className="small" href="https://www.ecfr.gov/current/title-21/section-101.54" target="_blank" rel="noreferrer">21 CFR 101.54</a></p>
        </> : <p>No nutrient reaches 1% of a Daily Value at these amounts{items.length ? '' : ', as far as anyone has measured'}. It is here for {lower(b.job)}.</p>}
      </div>
    </div></section>
  )
}
