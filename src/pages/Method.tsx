import { useMemo } from 'react'
import { BRIEF, ENTRIES, FIVE, SUMMARY, TOTALS } from '../data/index.ts'
import { CRITERION, GRADE, GROUPS, STATUS } from '../data/criteria.ts'
import raw from '../data/method.json'
import { BY_ID } from '../data/roster.ts'
import { CREDITS, GATES, RULES } from '../data/rules.ts'
import { rank } from '../engine/rank.ts'
import { robustness } from '../engine/robust.ts'
import { CRITERIA, DEFAULTS, GRADES } from '../engine/types.ts'
import { href } from '../router'
import { set, useStore } from '../store'
import { Switch } from '../ui/Switch'
import { Swatch, Textures } from '../ui/Texture'
import { upper, words } from '../ui/num'

type Raters = { cells: number; exact: number; scored: number; withinOne: number; kappa: number | null; knownSplit: number; table: number[][] }
type Log = { raters?: Raters; plants: number; claimsChecked: number; sourcesOpened: number; missed: number; counts: Record<'wrong' | 'overstated' | 'missing' | 'minor', number>; verdicts: Record<string, string>; log: { id: string; severity: string; field: string; why: string }[] }
const method = raw as unknown as Log
const pct = (x: number) => (x > 0 && x < 0.005 ? '<1%' : `${Math.round(x * 100)}%`)
const n = (x: number) => x.toLocaleString('en-US')

export function Method() {
  const { brief } = useStore()
  const rows = useMemo(() => rank(ENTRIES, brief, DEFAULTS), [brief]), open = rows.filter((r) => r.open), lead = open[0]
  const any = useMemo(() => robustness(ENTRIES, brief, DEFAULTS).sort((a, b) => b.top - a.top), [brief])
  const near = useMemo(() => new Map(robustness(ENTRIES, brief, DEFAULTS, 'near', 4000).map((r) => [r.id, r.top])), [brief])
  const total = CRITERIA.reduce((t, c) => t + DEFAULTS.weights[c], 0), sum = lead ? lead.parts.reduce((t, p) => t + DEFAULTS.weights[p.id] * (p.points ?? 0), 0) : 0
  return (
    <div className="method wrap">
      <Textures />
      <header>
        <h1>How a plant earns its place</h1>
        <p>Every score here rests on a published sentence you can open. This is each step, including the ones that took judgment.</p>
        <p>AI agents did the reading, the scoring and the checking, under rules fixed before the first plant record was written. No botanist, food scientist or lawyer has reviewed the result. So trust the links, not us.</p>
        <div className="mt-brief"><p className="small">Examples below use</p><Switch value={brief} onChange={(b) => set({ brief: b })} /></div>
      </header>

      <section aria-labelledby="m-eq">
        <h2 id="m-eq">One line of arithmetic</h2>
        <p>Each plant gets zero to four points on seven questions. Each question carries a priority, which you can change. We multiply, add, and scale the result so that a perfect plant scores 100.</p>
        {lead && (
          <figure className="sum">
            <figcaption>{lead.name}, first place today for {BRIEF[brief].long}</figcaption>
            <table className="data"><thead><tr><th scope="col">Question</th><th scope="col">Points</th><th scope="col">Priority</th><th scope="col"><span className="vh">Product</span></th></tr></thead>
              <tbody>{lead.parts.map((p) => <tr key={p.id}><th scope="row"><Swatch id={p.id} />{CRITERION[p.id].name}</th><td>{p.points === null ? 'unknown' : +p.points.toFixed(2)}</td><td>× {DEFAULTS.weights[p.id]}</td><td>{((p.points ?? 0) * DEFAULTS.weights[p.id]).toFixed(1)}</td></tr>)}</tbody>
              <tfoot><tr><th scope="row">Added up</th><td colSpan={3}>{sum.toFixed(1)}</td></tr><tr><th scope="row">Divided by all priorities, times 25</th><td colSpan={3}>{sum.toFixed(1)} ÷ {total} × 25 = <b>{lead.score.toFixed(1)}</b></td></tr></tfoot>
            </table>
          </figure>
        )}
        <p>An unknown earns nothing and keeps its priority, because a buyer cannot bank on it. On the ranking page you can set unknowns aside instead, or switch off weak evidence.</p>
      </section>

      <section aria-labelledby="m-q">
        <h2 id="m-q">Seven questions</h2>
        <p>The rules and the priorities were fixed and committed on December 25, 2026, before the first plant record was written. Four answers are computed from the record. Three need judgment.</p>
        {GROUPS.map(([g, name, list]) => (
          <div key={g} className="qs"><h3 className="small">{name}</h3>
            {list.map((c) => (
              <details key={c}><summary><Swatch id={c} w={30} h={20} /><span><b>{CRITERION[c].name}</b> {CRITERION[c].ask}</span><span className="small">{RULES[c].how === 'rated' ? 'Judged' : 'Computed'}</span></summary>
                <p>{RULES[c].note}</p><dl>{RULES[c].steps.map(([k, t]) => <div key={k}><dt className="data">{k}</dt><dd>{t}</dd></div>)}</dl>
              </details>
            ))}
          </div>
        ))}
      </section>

      {method.raters && <Twice r={method.raters} />}

      {rows.length > 0 && (
        <section aria-labelledby="m-map">
          <h2 id="m-map">What is known, and how well</h2>
          <p>One square per answer for {BRIEF[brief].long}. Darker means stronger evidence. A dashed square means we found no measurement.</p>
          <div className="map-key small">{GRADES.map((g) => <span key={g}><i className={`g g${g}`}>{g}</i>{GRADE[g]}</span>)}<span><i className="g g0">?</i>Unknown</span></div>
          <table className="map data"><thead><tr><th scope="col"><span className="vh">Plant</span></th>{CRITERIA.map((c) => <th key={c} scope="col"><span>{CRITERION[c].name}</span></th>)}</tr></thead>
            <tbody>{rows.map((r) => { const cells = SUMMARY[r.id].cells[brief]!; return <tr key={r.id} className={r.open ? '' : 'shut'}><th scope="row"><a href={href(`plant/${r.id}`)}>{r.name}</a></th>{CRITERIA.map((c) => <td key={c}><i className={`g g${cells[c].grade ?? 0}`}>{cells[c].grade ?? '?'}</i></td>)}</tr> })}</tbody>
          </table>
        </section>
      )}

      <section aria-labelledby="m-gate">
        <h2 id="m-gate">The food-use gate</h2>
        <p>Points cannot buy a way past the law. Before a plant can be recommended for a product, a public US document has to cover that form in that food. This is our reading of public documents, not legal advice.</p>
        {GATES.map((g) => { const here = ENTRIES.filter((e) => e.cells[brief] && g.list.includes(e.gate[brief].status)); return (
          <div key={g.id} className={`gate gate-${g.id}`}><h3>{g.name}</h3><p>{g.say}</p>
            {here.length > 0 && <ul>{here.map((e) => <li key={e.id}><a href={href(`plant/${e.id}`)}>{e.name}</a> <span className="small">{STATUS[e.gate[brief].status]} ({e.gate[brief].cite})</span></li>)}</ul>}
          </div>) })}
      </section>

      {any.length > 0 && (
        <section aria-labelledby="m-rob">
          <h2 id="m-rob">What if you disagree with us?</h2>
          <p>We drew 10,000 sets of priorities, evenly from every possible mix, and counted how often each plant finished in the top five. A long bar means it wins on almost anyone’s terms. The tick shows the same count when our own priorities move up or down by half.</p>
          <ol className="rob">{any.map((r) => <li key={r.id}><a href={href(`plant/${r.id}`)}>{BY_ID[r.id].name}</a><span className="rob-bar" style={{ ['--v' as never]: r.top, ['--n' as never]: near.get(r.id) ?? 0 }}><i /><b /></span><span className="data">{pct(r.top)}</span></li>)}</ol>
        </section>
      )}

      {FIVE.length > 0 && (
        <section aria-labelledby="m-five">
          <h2 id="m-five">How the five are chosen</h2>
          <p>We take the most robust plant for each product, then fill the last two places with the next most robust pairs. One place per plant. Tart cherry and acerola are benchmarks: scored so you can see when an ordinary fruit beats an unusual one, and never named among the five.</p>
          <ol className="five-list">{FIVE.map((f) => <li key={f.id}><a href={href(`pilot/${f.brief}/${f.id}`)}><b>{BY_ID[f.id].name}</b> <span>for {BRIEF[f.brief].long}</span></a><span className="data">{pct(f.top)}</span></li>)}</ol>
        </section>
      )}

      {method.plants > 0 && (
        <section aria-labelledby="m-rev">
          <h2 id="m-rev">Somebody tried to break it</h2>
          <p>A second agent, which had not written the record, reopened the sources for {method.plants === SUMMARY_COUNT ? 'every plant' : `${method.plants} plants`} and looked for reasons to distrust it. Together these skeptics checked {n(method.claimsChecked)} statements and opened {n(method.sourcesOpened)} sources. {upper(changed())}.</p>
          <ul className="log">{method.log.filter((c) => c.severity === 'wrong' || c.severity === 'overstated').slice(0, 12).map((c, i) => <li key={i}><a href={href(`plant/${c.id}`)}>{BY_ID[c.id].name}</a> {c.why}</li>)}</ul>
        </section>
      )}

      <section aria-labelledby="m-not">
        <h2 id="m-not">What this cannot tell you</h2>
        <ul className="limits">
          <li><b>How it tastes in your recipe.</b> Nobody here has made or tasted any of these products.</li>
          <li><b>How long it will last.</b> The studies tested other drinks and foods. None of them is a shelf-life prediction for yours.</li>
          <li><b>What it costs.</b> We give a price only where a published source prints one, with its year. No supplier has quoted us anything.</li>
          <li><b>That it is cleared.</b> Food law turns on the exact form, supplier and amount. Ask a regulatory specialist before you buy.</li>
          <li><b>That it is good for you.</b> We report what trials measured. That is not a health claim.</li>
          <li><b>What labels hide.</b> A flavor is often declared only as “natural flavor”, so a low label count is a floor.</li>
          <li><b>What we could not read.</b> Papers behind a paywall were read as abstracts, and they are graded down for it.</li>
        </ul>
      </section>

      <section aria-labelledby="m-src">
        <h2 id="m-src">Where it all comes from</h2>
        <p>{n(TOTALS.claims)} cited statements from {n(TOTALS.sources)} sources. Each one links from the sentence that uses it. The full records, the quotes and the scripts that check them are in the <a href="https://github.com/AtlasScope/origin-five/tree/main/research">public repository</a>.</p>
        <dl className="credits">{CREDITS.map((c) => <div key={c.what}><dt><a href={c.url} target="_blank" rel="noreferrer">{c.what}</a></dt><dd>{c.who}. <span className="small">{c.license}</span></dd></div>)}</dl>
        <p>The engravings are original. We modeled each plant in three dimensions from botanical descriptions, and the site prints them on your screen as you look.</p>
      </section>
    </div>
  )
}
const LEVELS = ['0', '1', '2', '3', '4', '?']
/** Where two blind readers landed. The diagonal is agreement. */
function Twice({ r }: { r: Raters }) {
  const most = Math.max(...r.table.flat())
  return (
    <section aria-labelledby="m-two">
      <h2 id="m-two">Read twice, without names</h2>
      <p>Function, stability and handling need judgment. Two agents scored them alone, with plant and place names hidden and the sheets in a different order. They gave the same points {n(r.exact)} times out of {n(r.cells)}. Where both gave a number, they landed within one point {n(r.withinOne)} times out of {n(r.scored)}. A third agent reread the evidence and settled every difference.</p>
      <figure className="twice">
        <table className="data"><caption>Points from the first reader, down the side, and the second, across the top. The outlined squares are agreement.</caption>
          <thead><tr><th scope="col"><span className="vh">First reader</span></th>{LEVELS.map((l) => <th key={l} scope="col"><span className="vh">Second reader </span>{l}</th>)}</tr></thead>
          <tbody>{r.table.map((row, i) => <tr key={i}><th scope="row">{LEVELS[i]}</th>{row.map((k, j) => <td key={j} className={i === j ? 'eq' : ''}><i style={{ ['--s' as never]: Math.sqrt(k / most) }} /><span>{k || <span className="vh">0</span>}</span></td>)}</tr>)}</tbody>
        </table>
      </figure>
    </section>
  )
}
const SUMMARY_COUNT = ENTRIES.length
function changed() {
  const c = method.counts, part = [c.wrong && `${words(c.wrong).toLowerCase()} ${c.wrong === 1 ? 'statement was' : 'statements were'} wrong`, c.overstated && `${words(c.overstated).toLowerCase()} said more than the source did`, c.missing && `${words(c.missing).toLowerCase()} left something out`].filter(Boolean) as string[]
  return part.length ? `${part.length > 1 ? `${part.slice(0, -1).join(', ')} and ${part.at(-1)}` : part[0]}. All were corrected before the scores were set` : 'no serious error was found'
}
