import type { CSSProperties } from 'react'
import marks from '../data/fading.json'
import type { Exhibit, Fade, FadeMark } from '../data/plant.ts'
import { BY_ID } from '../data/roster.ts'
import { href } from '../router'
import { Cite } from '../ui/Cite'
import { num } from '../ui/num'
import { useFirst } from '../ui/Rest'
import './fading.css'

const ALL = marks as { id: string; marks: FadeMark[] }[], FROM = 5, TO = 2100
const TICKS: [days: number, name: string][] = [[7, '1 week'], [30.4, '1 month'], [91, '3 months'], [365, '1 year'], [1826, '5 years']]
/** Days sit on a log scale, so a doubling is the same distance everywhere. */
const at = (days: number) => `${((Math.log(days) - Math.log(FROM)) / (Math.log(TO) - Math.log(FROM))) * 100}%`
const said = (r: Fade) => { const t = r.say ?? `${r.days.map((d) => num(Math.round(d))).join(' to ')} days`; return r.kind === 'longer' ? `More than ${t}` : r.kind === 'less' ? `Less than ${t}` : upperFirst(t) }
const upperFirst = (t: string) => t.charAt(0).toUpperCase() + t.slice(1)

const POINT = { half: 'M8 2.2a5.8 5.8 0 1 1 0 11.6a5.8 5.8 0 1 1 0-11.6Z', longer: 'M3 2.2 14 8 3 13.8Z', less: 'M13 2.2 2 8 13 13.8Z' }
function Glyph({ kind, projected }: { kind: FadeMark['kind']; projected?: boolean }) {
  const open = projected ? ' open' : ''
  return kind === 'range' || kind === 'between' ? <i className={`fade-bar${open}`} /> : <svg className={`fade-pt${open}`} viewBox="0 0 16 16"><path d={POINT[kind]} /></svg>
}
function Track({ of }: { of: FadeMark[] }) {
  return (
    <div className="fade-track" aria-hidden="true">{TICKS.map(([d]) => <i key={d} className="fade-tick" style={{ left: at(d) }} />)}
      {[...of].sort((a, b) => b.days.length - a.days.length).map((m) => <span key={m.kind + m.days.join()} className="fade-at" style={{ left: at(m.days[0]), ...(m.days[1] && { right: `calc(100% - ${at(m.days[1])})` }) }}><Glyph {...m} /></span>)}
    </div>
  )
}

/** How long each plant color lasted in a sour liquid: this plant test by test, the others on one line each. Nothing is averaged or predicted. */
export function Fading({ x }: { x: Exhibit }) {
  const { rows, left } = x.fading!, [shown, more] = useFirst(rows, 4, 'tests'), others = ALL.filter((p) => p.id !== x.id).sort((a, b) => BY_ID[a.id].name.localeCompare(BY_ID[b.id].name)), tint = (id: string) => ({ '--tint': BY_ID[id].tint }) as CSSProperties
  return (
    <section className="fading wrap" aria-labelledby="fading">
      <header><h2 id="fading">How long the color lasted</h2><p>Every test here kept a sour liquid at room temperature or a little above. A mark shows when half the color or pigment was gone. Recipes, light and labs differ, so a later mark does not prove a better color.</p></header>
      <div className="fade-chart">
        <div className="fade-axis small" aria-hidden="true">{TICKS.map(([d, t]) => <span key={d} style={{ left: at(d) }}>{t}</span>)}</div>
        <ul className="fade-own" style={tint(x.id)}>{shown.map((r) => (
          <li key={r.medium + r.days.join() + r.pH}><Track of={[r]} />
            <div><p className="fade-days"><b>{said(r)}</b> <span>{r.of}</span><Cite of={r.claims} /></p><p className="small">{r.medium}. pH {r.pH}, {r.temp === 'Room temperature' ? 'room temperature' : r.temp}, {r.light}. {r.note}</p></div></li>))}</ul>{more}
        <h3>The other colors in this museum</h3>
        <ul className="fade-rest">{others.map((p) => <li key={p.id} style={tint(p.id)}><a href={href(`plant/${p.id}`)}>{BY_ID[p.id].name}<span className="vh">, {p.marks.length} {p.marks.length === 1 ? 'test' : 'tests'}</span></a><Track of={p.marks} /></li>)}</ul>
        <ul className="fade-key small" aria-label="Key"><li><Glyph kind="half" />Half gone</li><li><Glyph kind="range" />Half gone somewhere in this span</li><li><Glyph kind="longer" />Over half left at the end</li><li><Glyph kind="less" />Over half gone at the first reading</li><li><Glyph kind="half" projected />Open marks are projected past the test</li></ul>
      </div>
      <p className="fade-out small">No test here used your recipe, so none predicts how long your drink keeps its color.{left.length > 0 && ` ${left.length === 1 ? 'One more test is' : 'More tests are'} not drawn, because ${left.length === 1 ? 'it leaves' : 'they leave'} out the acidity, the temperature or the amount left, or ran much warmer.`}{left.map((l, i) => <span key={i}> {l.text}<Cite of={l.claims} /></span>)}</p>
    </section>
  )
}
