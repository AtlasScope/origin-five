import type { CSSProperties } from 'react'
import type { SideTest } from '../data/plant.ts'
import { BY_ID } from '../data/roster.ts'
import { href } from '../router'
import { Cite } from '../ui/Cite'
import './side.css'

const TICKS = [0, 25, 50, 75, 100]
type Row = SideTest['panels'][number]['rows'][number]
const span = (r: Row) => { const all = [...r.left, ...(r.deep ?? [])], low = Math.min(...all), high = Math.max(...all); return low === high ? `${low}%` : `${low} to ${high}%` }
const spoken = (r: Row, deep?: string) => [...r.left.map((v) => `${v}%`), ...(r.deep ?? []).map((v) => `${v}% (${deep?.toLowerCase()})`)].join(', ')

/** Several plants through one test in one lab. Every product is its own dot, and nothing is averaged. */
export function Side({ id, tests }: { id: string; tests: SideTest[] }) {
  return tests.map((t, i) => (
    <section key={t.id} className="side wrap" aria-labelledby={i ? `side-${t.id}` : 'side'}>
      <header><h2 id={i ? `side-${t.id}` : 'side'}>{t.title}</h2><p>{t.text}<Cite of={t.claims} /></p></header>
      <div className="side-panels">{t.panels.map((p) => (
        <div key={p.name}>
          <h3>{p.name}</h3><p className="small">{p.how}<Cite of={p.claims} /></p>
          <div className="side-axis small" aria-hidden="true">{TICKS.map((v) => <span key={v} style={{ left: `${v}%` }}>{v}%</span>)}</div>
          <ul>{p.rows.map((r) => (
            <li key={r.name} className={r.plant === id ? 'side-me' : undefined} style={{ '--tint': r.plant ? BY_ID[r.plant].tint : undefined } as CSSProperties}>
              <span className="side-name">{r.plant && r.plant !== id ? <a href={href(`plant/${r.plant}`)}>{r.name}</a> : r.name}</span>
              <span className="side-span data" aria-hidden="true">{span(r)}</span><span className="vh">: {spoken(r, t.key.deep)}</span>
              <span className="side-track" aria-hidden="true">{TICKS.map((v) => <i key={v} style={{ left: `${v}%` }} />)}{r.left.map((v, n) => <b key={`l${n}`} style={{ left: `${v}%` }} />)}{r.deep?.map((v, n) => <b key={`d${n}`} className="deep" style={{ left: `${v}%` }} />)}</span>
            </li>))}</ul>
        </div>))}</div>
      <ul className="side-key small" aria-label="Key"><li><b />{t.key.left}</li>{t.key.deep && <li><b className="deep" />{t.key.deep}</li>}</ul>
      <div className="side-notes"><p>{t.note.text}<Cite of={t.note.claims} /></p>{t.also && <p>{t.also.text}<Cite of={t.also.claims} /></p>}</div>
    </section>))
}
