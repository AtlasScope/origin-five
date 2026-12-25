import { useDeferredValue, useEffect, useMemo, useRef, useState } from 'react'
import { BRIEF, ENTRIES, SUMMARY } from '../data/index.ts'
import { CRITERION, GROUPS, STATUS } from '../data/criteria.ts'
import { BY_ID } from '../data/roster.ts'
import { loadPlant, type Exhibit } from '../data/plant.ts'
import { moves, rank, sameWeights, type Row } from '../engine/rank.ts'
import { robustness, type Robust } from '../engine/robust.ts'
import { decodeSettings } from '../engine/share.ts'
import { BRIEFS, CRITERIA, DEFAULTS, DEFAULT_WEIGHTS, type BriefId, type CriterionId, type Settings, type Status } from '../engine/types.ts'
import { Plate } from '../press/Plate'
import { href, mark, useRoute } from '../router'
import { get, set, shareQuery, useStore } from '../store'
import { Lost } from '../ui/Catch'
import { share } from '../ui/share'
import { Choice, Slider } from '../ui/Slider'
import { Switch } from '../ui/Switch'
import { Bar, Swatch, Textures } from '../ui/Texture'
import { useFlip } from '../ui/useFlip'
import { reducedMotion } from '../ui/useSize'

/** Every way to be held, from the nearest miss to a plain no. */
const WHY_HELD: Status[] = ['withdrawn', 'other-use', 'crop-only', 'none-found', 'not-permitted']
const pct = (x: number) => (x > 0 && x < 0.005 ? 'under 1%' : `${Math.round(x * 100)}%`)

export function Ranking() {
  const { query } = useRoute(), { brief, settings } = useStore()
  // A shared link carries its own product and priorities.
  const read = useRef(false)
  if (!read.current) { read.current = true; const b = query.get('b') as BriefId; if (BRIEFS.includes(b) || query.get('w') || query.get('e') || query.get('u')) queueMicrotask(() => set({ brief: BRIEFS.includes(b) ? b : get().brief, settings: decodeSettings(query) })) }
  useEffect(() => { mark('ranking', shareQuery()) }, [brief, settings])

  const rows = useMemo(() => rank(ENTRIES, brief, settings), [brief, settings]), base = useMemo(() => rank(ENTRIES, brief, DEFAULTS), [brief])
  const moved = useMemo(() => moves(base, rows), [base, rows]), late = useDeferredValue(settings)
  const sure = useMemo(() => new Map(robustness(ENTRIES, brief, late).map((r) => [r.id, r])), [brief, late.floor, late.unknown]) // eslint-disable-line
  const near = useMemo(() => new Map(robustness(ENTRIES, brief, late, 'near', 2000).map((r) => [r.id, r])), [brief, late])
  const open = rows.filter((r) => r.open), held = rows.filter((r) => !r.open), custom = !sameWeights(settings.weights, DEFAULT_WEIGHTS) || settings.floor !== 'D' || settings.unknown !== 'zero'
  const [shown, setShown] = useState<string | null>(null), [panel, setPanel] = useState(false), [said, say] = useState('')
  const list = useFlip(open.map((r) => r.id).join()), lead = open[0]
  const put = (s: Partial<Settings>) => set({ settings: { ...settings, ...s } })
  return (
    <div className="ranking wrap">
      <Textures />
      <header>
        <h1 aria-live="polite">{lead ? <>{lead.name} leads for {brief === 'sparkling' ? 'a sparkling drink' : brief === 'smoothie' ? 'a smoothie' : 'a dry snack'}{custom ? ', your way' : ''}</> : 'Nothing can be recommended yet'}</h1>
        <Switch value={brief} onChange={(b) => set({ brief: b })} />
      </header>
      <aside className={`priorities${panel ? ' open' : ''}`} id="priorities" aria-label="Your priorities">
        <div className="pr-head"><h2>Priorities</h2><button className="data" disabled={!custom} onClick={() => set({ settings: DEFAULTS })}>Reset</button><button className="data pr-close" onClick={() => setPanel(false)}>Done</button></div>
        {GROUPS.map(([id, name, list]) => (
          <div key={id} className="pr-group"><h3 className="small">{name}</h3>
            {list.map((c) => <Slider key={c} label={CRITERION[c].name} hint={CRITERION[c].ask} swatch={<Swatch id={c} />} value={settings.weights[c]} was={DEFAULT_WEIGHTS[c]} onChange={(v) => put({ weights: { ...settings.weights, [c]: v } })} />)}
          </div>
        ))}
        <Choice legend="Weakest evidence that counts" value={settings.floor} options={[['D', 'Any'], ['C', 'C'], ['B', 'B'], ['A', 'A only']]} onChange={(floor) => put({ floor })} />
        <Choice legend="Unknowns" value={settings.unknown} options={[['zero', 'Earn nothing'], ['aside', 'Set aside']]} onChange={(unknown) => put({ unknown })} />
      </aside>
      <section className="rows" aria-label={`Ranking for ${BRIEF[brief].long}`}>
        <ol ref={list as never}>
          {open.map((r) => <Line key={r.id} row={r} brief={brief} move={moved.get(r.id) ?? 0} sure={sure.get(r.id)} near={near.get(r.id)} open={shown === r.id} onToggle={() => setShown(shown === r.id ? null : r.id)} weights={settings.weights} />)}
        </ol>
        {held.length > 0 && (
          <section className="held" aria-labelledby="held"><h2 id="held">Held at the food-use gate</h2>
            <p>These are scored but not recommended, because no public US document covers this use. Under each is the place its points alone would earn.</p>
            {WHY_HELD.map((s) => [s, held.filter((r) => SUMMARY[r.id].gate[brief].status === s)] as const).filter(([, l]) => l.length > 0).map(([s, l]) => (
              <div key={s} className="held-why"><h3>{STATUS[s]}</h3>
                <ul>{l.map((r) => <li key={r.id}><a href={href(`plant/${r.id}`)}><Plate id={r.id} alt="" still /><span><b>{r.name}</b><i className="small">{r.rank === 1 ? 'Would lead' : `Would rank ${r.rank}`}</i></span></a></li>)}</ul></div>
            ))}
          </section>
        )}
        <p className="equation data">Score = 25 × Σ(priority × points) ÷ Σ(priority), with points from 0 to 4. <a href={href('method')}>How each point is earned</a></p>
        <button className="act" onClick={async () => say(await share('Origin Five ranking', `My ranking for ${BRIEF[brief].long}`, href('ranking', shareQuery())))}>Share this ranking</button> <span className="small" role="status">{said}</span>
      </section>
      <button className="act solid pr-open" aria-expanded={panel} aria-controls="priorities" onClick={() => { setPanel(!panel); if (!panel) document.querySelector('.rows')?.scrollIntoView({ block: 'start', behavior: reducedMotion() ? 'auto' : 'smooth' }) }}>{custom ? 'Your priorities' : 'Change priorities'}</button>
    </div>
  )
}

function Line({ row, brief, move, sure, near, open, onToggle, weights }: { row: Row; brief: BriefId; move: number; sure?: Robust; near?: Robust; open: boolean; onToggle: () => void; weights: Settings['weights'] }) {
  const p = BY_ID[row.id]
  return (
    <li data-flip={row.id} className={`row${row.rank <= 5 ? ' top5' : ''}${open ? ' open' : ''}`}>
      <button onClick={onToggle} aria-expanded={open}>
        <span className="row-no">{row.rank}</span>
        <span className="row-plate"><Plate id={row.id} alt="" still /></span>
        <span className="row-name">{row.name}{row.benchmark && <i className="small">benchmark</i>}{move !== 0 && <i className="data move">{move > 0 ? `up ${move}` : `down ${-move}`}</i>}</span>
        <span className="row-score data">{row.score.toFixed(0)}</span>
        <span className="row-bar"><Bar parts={row.parts} /></span>
        <span className="row-sure small">{sure && <>Top five under {pct(sure.top)} of all priorities</>}{row.unknown > 0 && <>, {row.unknown} unknown</>}</span>
      </button>
      {open && <Detail row={row} brief={brief} weights={weights} sure={sure} near={near} part={p.part} />}
    </li>
  )
}

function Detail({ row, brief, weights, sure, near, part }: { row: Row; brief: BriefId; weights: Settings['weights']; sure?: Robust; near?: Robust; part: string }) {
  const [x, setX] = useState<Exhibit | null>(null), [lost, setLost] = useState(false)
  useEffect(() => { let on = true; loadPlant(row.id).then((d) => on && setX(d), () => on && setLost(true)); return () => { on = false } }, [row.id])
  const cells = SUMMARY[row.id].cells[brief]!, use = SUMMARY[row.id].use[brief], total = CRITERIA.reduce((t, c) => t + weights[c], 0)
  const need = sure?.central && (Object.entries(sure.central) as [CriterionId, number][]).sort((a, b) => b[1] - a[1]).slice(0, 2).map(([c]) => CRITERION[c].name.toLowerCase())
  return (
    <div className="detail">
      <p className="small">{part}{use ? `, used as ${use.form.charAt(0).toLowerCase() + use.form.slice(1)}` : ''}{use?.amount ? `, ${use.amount} g per ${BRIEF[brief].serving}` : ''}</p>
      <table className="data"><thead><tr><th scope="col">Criterion</th><th scope="col">Points</th><th scope="col">Priority</th><th scope="col">Adds</th><th scope="col">Grade</th></tr></thead>
        <tbody>{row.parts.map((c) => (
          <tr key={c.id} className={c.points === null ? 'unknown' : ''}>
            <th scope="row"><Swatch id={c.id} />{CRITERION[c.id].name}</th><td>{c.off ? 'off' : c.points === null ? '?' : +c.points.toFixed(1)}</td><td>{weights[c.id]}/{total}</td><td>{c.share.toFixed(1)}</td><td>{cells[c.id].grade ?? '–'}</td>
            {x?.why[brief]?.[c.id] && <td className="why">{x.why[brief]![c.id]}</td>}
          </tr>
        ))}</tbody></table>
      {lost && <Lost what="The reason for each score" />}
      {sure && near && <p className="small">First place under {pct(sure.first)} of all priorities. With yours moved up or down by half, it stays in the top five {pct(near.top)} of the time.{need && sure.top > 0 && sure.top < 0.6 ? ` It needs a buyer who cares most about ${need[0]} and ${need[1]}.` : ''}</p>}
      <p className="acts"><a className="act" href={href(`plant/${row.id}`)}>Open the exhibit</a><a className="act" href={href(`pilot/${brief}/${row.id}`)}>Pilot brief</a></p>
    </div>
  )
}
