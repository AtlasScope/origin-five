import { Fragment, lazy, Suspense, useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { BRIEF, ENTRIES, PLATES, SUMMARY } from '../data/index.ts'
import { CRITERION, GRADE, STATUS } from '../data/criteria.ts'
import { loadPlant, type Exhibit, type Measurement, type Said, type Trial } from '../data/plant.ts'
import { BY_ID } from '../data/roster.ts'
import { rank } from '../engine/rank.ts'
import { robustness } from '../engine/robust.ts'
import { CRITERIA, DEFAULTS, type BriefId } from '../engine/types.ts'
import { DAILY_VALUE, type Nutrient } from '../engine/units.ts'
import { Bench } from './Bench'
import { Fading } from './Fading'
import { Side } from './Side'
import { Globe, loadGeo, type Pin } from '../globe/Globe'
import { Knife, type PlatePart } from '../press/Knife'
import { Molecule, type Shape } from '../press/Molecule'
import { href } from '../router'
import { set, useStore } from '../store'
import { Catch, Lost, Plain } from '../ui/Catch'
import { Cite, Citations } from '../ui/Cite'
import { Finder } from '../ui/Finder'
import { useFirst, useWide } from '../ui/Rest'
import { bare, list, lower, num, span, upper, words as count } from '../ui/num'
import { Switch } from '../ui/Switch'
import { Bar, Swatch, Textures } from '../ui/Texture'
import shapes from '../data/molecules.json'
import labels from '../data/labels.json'

const SHAPES = shapes as unknown as Record<string, Shape>, LABELS = labels as unknown as Record<string, { whole: string; section: string; width?: number; note?: string; parts?: PlatePart[] }>
const Acid = lazy(() => import('./Acid'))

export function ExhibitPage({ id }: { id: string }) {
  const p = BY_ID[id], [x, setX] = useState<Exhibit | null>(null), [lost, setLost] = useState(false), { brief } = useStore()
  useEffect(() => { let on = true; setX(null); setLost(false); loadPlant(id).then((d) => on && setX(d), () => on && setLost(true)); return () => { on = false } }, [id])
  const order = useMemo(() => rank(ENTRIES, brief, DEFAULTS), [brief])
  const seq = [...order.filter((r) => r.open), ...order.filter((r) => !r.open)].map((r) => r.id), rest = PLATES.map((r) => r.id).filter((r) => !seq.includes(r)), all = [...seq, ...rest], next = all[(all.indexOf(id) + 1) % all.length]
  if (!p) return <Plain title="No such plate"><p><a href="#/">Back to the atlas</a></p></Plain>
  const stops = useMemo(() => (x ? [['inside', 'What is inside'], ['bench', 'One serving'], x.color && ['acid', 'Acid and color'], x.fading && ['fading', 'Fading'], x.side && ['side', 'Side by side'], ['behaves', 'Behavior'], ['people', 'People'], ['safety', 'Safety'], ['rules', 'Rules'], ['places', 'Growing'], ['unknown', 'Unknowns'], ['sources', 'Sources']].filter((s): s is string[] => !!s).map(([id, name]) => ({ id, name })) : []), [x])
  const words: (typeof LABELS)[string] = LABELS[id] ?? { whole: `${p.name}, whole`, section: `${p.name}, cut open` }
  const head = (
    <div className="ex-first">
      <div className="ex-plate"><Knife id={id} whole={words.whole} section={words.section} parts={words.parts} cm={words.width} /></div>
      <div className="ex-say wrap">
        <header><h1>{p.name}</h1><p className="latin">{x?.scientific ?? p.latin}</p></header>
        {x && <><p className="hook">{x.hook.text}<Cite of={x.hook.claims} /></p><p>{x.summary.text}<Cite of={x.summary.claims} /></p></>}
        {lost && <Lost what="This record" />}
        {x && <Label x={x} />}
        {x && <Verdict x={x} brief={brief} />}
      </div>
    </div>
  )
  return (
    <article className="exhibit"><Textures />
      {x ? <Citations claims={x.claims} sources={x.sources}>
        {head}
        <Finder name={p.name} stops={stops} />
        <Inside x={x} />
        <Bench x={x} />
        {x.color && <Catch at={p.id} or={<section className="wrap" id="acid"><Lost what="The acidity test" /></section>}><Suspense fallback={<div className="acid-wait" />}><Acid id={p.id} name={p.name} data={x.color} /></Suspense></Catch>}
        {x.fading && <Fading x={x} />}
        {x.side && <Side id={x.id} tests={x.side} />}
        <div className="ex-rest wrap">
          <Behavior x={x} /><People x={x} brief={brief} /><Safety x={x} /><Rules x={x} brief={brief} /><Places x={x} /><div><Tradition x={x} /><Unknown x={x} /></div><Second x={x} /><Sources x={x} />
        </div>
      </Citations> : head}
      <nav className="ex-next wrap" aria-label="More plates"><a href={href(`plant/${next}`)}><span className="small">Next for {BRIEF[brief].name.toLowerCase()}</span><b>{BY_ID[next].name}</b></a><a href="#/">Back to the atlas</a></nav>
    </article>
  )
}

const Part = ({ title, children, id }: { title: string; children: ReactNode; id?: string }) => <section className="part" aria-labelledby={id}><h2 id={id}>{title}</h2>{children}</section>

function Label({ x }: { x: Exhibit }) {
  const p = BY_ID[x.id], [range, setRange] = useState<{ native: number; introduced: number } | null>(null)
  useEffect(() => { let on = true; loadGeo().then((g) => { const r = g.ranges[x.id]; if (on && r) setRange({ native: r.native.length, introduced: r.introduced.length }) }).catch(() => {}); return () => { on = false } }, [x.id])
  const pins: Pin[] = useMemo(() => [{ id: p.id, name: p.name, home: p.home, tint: p.tint, rank: null, held: false }], [p])
  const frame = useCallback((w: number, h: number) => ({ x: w / 2, y: h / 2, r: Math.min(w, h) * 0.47 }), [])
  return (
    <div className="label">
      <Globe pins={pins} focus={p.id} frame={frame} start={[p.home[0] * 0.5, p.home[1] - 50]} label={`Where ${p.name.toLowerCase()} grows wild`} />
      <dl>
        <div><dt>Native range</dt><dd>{range ? `${range.native} ${range.native === 1 ? 'region' : 'regions'} on Kew’s map, shaded${range.introduced ? `. Grown or gone wild in ${range.introduced} more` : ''}` : 'Shaded on the globe'}</dd></div>
        <div><dt>Part used</dt><dd>{x.foodPart}</dd></div>
        <div><dt>Family</dt><dd>{x.family}</dd></div>
        {x.otherNames.length > 0 && <div><dt>Also called</dt><dd>{x.otherNames.slice(0, 4).map((n, i) => <span key={n.name}>{i > 0 && ', '}<i>{n.name}</i> ({n.where})<Cite of={n.claims} /></span>)}</dd></div>}
        {x.first && <div><dt>Oldest pressed specimen we found</dt><dd>{x.first.date}, {x.first.place}.{x.first.collector ? ` ${x.first.collector}.` : ''} <a href={x.first.url} target="_blank" rel="noreferrer">{x.first.herbarium}</a>.<span className="small">{x.first.note ? ` ${x.first.note}` : ''}{x.first.date.startsWith('By') ? ' The exact year is unknown, so this is the latest it can be.' : x.first.sure ? '' : ' An undated sheet could be older.'}</span></dd></div>}
        {LABELS[x.id]?.note && <div><dt>The plate</dt><dd>{LABELS[x.id].note}</dd></div>}
        <div><dt>US foods naming it</dt><dd>{SUMMARY[x.id].labels === 0 ? 'None of 466,727' : `${SUMMARY[x.id].labels.toLocaleString('en-US')} of 466,727`}</dd></div>
      </dl>
      <p className="label-no data">Plate {p.no}</p>
    </div>
  )
}

const A: Record<BriefId, string> = { sparkling: 'a sparkling drink', smoothie: 'a smoothie', snack: 'a dry snack' }

function Verdict({ x, brief }: { x: Exhibit; brief: BriefId }) {
  const { settings } = useStore(), rows = useMemo(() => rank(ENTRIES, brief, settings), [brief, settings]), row = rows.find((r) => r.id === x.id), n = rows.filter((r) => r.open).length
  const sure = useMemo(() => robustness(ENTRIES, brief, settings, 'any', 4000).find((r) => r.id === x.id), [brief, settings.floor, settings.unknown, x.id]) // eslint-disable-line
  const b = x.briefs[brief], cells = SUMMARY[x.id].cells[brief], gate = SUMMARY[x.id].gate[brief]
  return (
    <section className="verdict" aria-labelledby="verdict">
      <h2 id="verdict">In {A[brief]}</h2>
      <Switch value={brief} onChange={(v) => set({ brief: v })} />
      {!row || !b || !cells ? <p className="lead">{x.briefs.notes?.[brief] ?? 'No sensible use in this product, so it is not scored.'}</p> : <>
        <div className="v-head"><p className={`v-rank${row.open ? '' : ' held'}`}>{row.open ? <><b>{row.rank}</b><span className="small">of {n}</span></> : <b>Held</b>}</p>
          <p>{b.job}{b.use.amount === null ? '. The amount is unknown' : b.use.text.startsWith(`${num(b.use.amount)} g `) ? '' : `, at ${num(b.use.amount)} g per ${BRIEF[brief].serving}`}.<Cite of={b.use.claims} /> {b.use.text}</p></div>
        <p className={`v-gate${row.open ? '' : ' no'}`}><b className="data">{row.open ? 'Food use' : 'Held at the gate'}</b> {STATUS[gate.status]}. {gate.cite}.</p>
        <Bar parts={row.parts} h={18} />
        <ul className="v-cells">{CRITERIA.map((c) => { const part = row.parts.find((q) => q.id === c)!, cell = cells[c]; return (
          <li key={c}><details><summary><Swatch id={c} /><b>{CRITERION[c].name}</b><span className="data">{part.off ? 'switched off' : cell.points === null ? 'unknown' : `${+cell.points.toFixed(1)} of 4`}</span><span className="v-grade data" title={cell.grade ? GRADE[cell.grade] : undefined}>{cell.grade ?? '–'}</span></summary>
            <p>{x.why[brief]?.[c] ?? CRITERION[c].ask}<Cite of={x.cites[brief]?.[c]} /></p></details></li>) })}</ul>
        <p className="small v-key">Points out of 4, then the grade of the evidence from A to D.{sure && row.open ? ` It finishes in the top five under ${Math.round(sure.top * 100)}% of all possible priorities.` : ''}</p>
        <div className="against"><h3>The strongest objection</h3><p>{b.objection.text}<Cite of={b.objection.claims} /></p></div>
        {(x.redTeam ?? []).filter((t) => t.brief === brief).map((t) => <div key={t.text} className="against"><h3>What the red team said</h3><p>{t.text}<Cite of={t.claims} /></p><p>{t.answer}</p></div>)}
        {b.alternative && <div className="against"><h3>Consider instead</h3><p>{b.alternative}</p></div>}
        <div className="against"><h3>What one pilot would answer</h3><p>{b.pilot}</p></div>
        <p className="acts"><a className="act solid" href={href(`pilot/${brief}/${x.id}`)}>One-page pilot brief</a><a className="act" href={href('ranking', { b: brief })}>See the ranking</a></p>
      </>}
    </section>
  )
}

/** Lets a long chemical name break at its brackets instead of pushing the page sideways. */
const chem = (n: string) => (n.length > 26 ? n.replace(/([)(])(?=[a-z])/g, (b) => (b === ')' ? ')\u200b' : '\u200b(')) : n)
/** Which color is which atom, naming only the atoms this molecule has. */
const atoms = (s: Shape) => (s.kind === 'protein' ? 'One bead per amino acid; gold marks sulfur.' : ['Gray carbon', s.el.includes('O') && 'red oxygen', s.el.includes('N') && 'blue nitrogen', s.el.includes('S') && 'gold sulfur', s.el.includes('P') && 'orange phosphorus'].filter(Boolean).join(', ') + '.')

function Inside({ x }: { x: Exhibit }) {
  const drawn = x.compounds.filter((c) => c.shape && SHAPES[c.shape]), others = x.compounds.filter((c) => !drawn.includes(c))
  return (
    <section className="inside" aria-labelledby="inside">
      <div className="wrap"><h2 id="inside">What is inside</h2></div>
      {drawn.length > 0 && <ul className={`molecules n${Math.min(drawn.length, 4)}`} tabIndex={0} aria-label="Molecules, turn them by dragging">{drawn.map((c) => { const s = SHAPES[c.shape!]; return (
        <li key={c.name}><Molecule shape={s} /><h3>{chem(c.name)}<Cite of={c.claims} /></h3><p>{c.job}</p><p className="small">{s.formula}{s.mass ? `, ${num(s.mass)} g/mol` : ''}. {atoms(s)} {s.source}</p></li>) })}</ul>}
      <div className="wrap">
        {drawn.length > 0 && <p className="small">{drawn.some((c) => SHAPES[c.shape!].kind === 'crystal') ? 'The shape is one pose, measured in a crystal.' : 'Each shape is one computed pose.'} Real molecules bend and turn.</p>}
        {others.length > 0 && <ul className="others">{others.map((c) => <li key={c.name}><b>{chem(c.name)}.</b> {c.job}<Cite of={c.claims} /></li>)}</ul>}
        <Ranges all={x.measurements} />
      </div>
    </section>
  )
}

/** Measured ranges. Rows share an axis only when they share a unit and a substance. */
/** The unit follows the number, except that a percent sign hugs it and pH goes first. */
function Amount({ m }: { m: Measurement }) {
  const pH = m.unit === 'pH', part = m.unit === '%', unit = [!pH && !part && m.unit, m.as && `as ${m.as}`].filter(Boolean).join(' '), basis = m.basis === 'not stated' ? 'basis not stated' : m.basis === 'solution' ? 'in solution' : m.basis === 'fresh' || m.basis === 'dry' ? `${part && !m.as ? 'by ' : ''}${m.basis} weight` : m.basis
  return <p className="range-num"><b>{pH && 'pH '}{span(m.min, m.max, m.typical)}{part && '%'}</b> <span className="data">{unit && `${unit}, `}{basis}</span><Cite of={m.claims} /></p>
}
function Ranges({ all }: { all: Measurement[] }) {
  const groups = useMemo(() => {
    const g = new Map<string, Measurement[]>()
    for (const m of all) { const k = `${m.nutrient ?? m.what.toLowerCase()}|${m.unit}`; g.set(k, [...(g.get(k) ?? []), m]) }
    return [...g.values()].sort((a, b) => Number(!!b[0].nutrient) - Number(!!a[0].nutrient) || b.length - a.length)
  }, [all])
  const first = useWide() ? 6 : 4, [more, setMore] = useState(false), shown = more ? groups : groups.slice(0, first)
  const hi = (m: Measurement) => m.max ?? m.typical ?? m.min ?? 0, lo = (m: Measurement) => m.min ?? m.typical ?? m.max ?? 0
  return (
    <div className="ranges"><h3>Measured, with the basis kept</h3>
      <div className="range-grid">{shown.map((g) => { const top = Math.max(...g.map(hi)), axis = g.length > 1 && top > 0; return (
        <section key={g[0].id} className="range"><h4>{g[0].nutrient ? DAILY_VALUE[g[0].nutrient as Nutrient].label : g[0].what}</h4>
          {g.map((m) => <div key={m.id} className="range-row">
            <Amount m={m} />
            {axis && <span className="range-line" aria-hidden="true"><i style={{ left: `${(lo(m) / top) * 100}%`, right: `${100 - (hi(m) / top) * 100}%` }} /></span>}
            <p className="small">{m.typical !== null && (m.min !== null || m.max !== null) ? `Typical ${num(m.typical)}. ` : ''}{m.nutrient && m.what !== DAILY_VALUE[m.nutrient as Nutrient].label ? `${m.what}. ` : ''}{upper(m.form)}. {m.subject === 'whole food' ? 'Whole food' : m.subject === 'extract' ? 'Extract, not the food itself' : 'Finished serving'}{m.n ? `, ${m.n}` : ''}{m.year ? `, ${m.year}` : ''}</p>
          </div>)}
        </section>) })}</div>
      {groups.length > first && <button className="act" aria-expanded={more} onClick={() => setMore(!more)}>{more ? 'Show fewer' : `Show ${groups.length - first} more measurements`}</button>}
    </div>
  )
}

function Behavior({ x }: { x: Exhibit }) {
  const parts = ([['color', 'Color'], ['taste', 'Taste'], ['solubility', 'In water'], ['stability', 'Over time'], ['processing', 'In the factory']] as const).filter(([k]) => x.behavior[k]?.length)
  return <Part title="How it behaves" id="behaves"><dl className="behave">{parts.map(([k, name]) => <Habit key={k} name={name} notes={x.behavior[k]} />)}</dl></Part>
}
function Habit({ name, notes }: { name: string; notes: Said[] }) {
  const [shown, more] = useFirst(notes, 2, `on ${name === 'Over time' ? 'storage' : name === 'In the factory' ? 'processing' : name === 'In water' ? 'mixing' : name.toLowerCase()}`)
  return <div><dt>{name}</dt>{shown.map((n) => <dd key={n.text}>{n.text}<Cite of={n.claims} /></dd>)}{more && <dd>{more}</dd>}</div>
}

const RESULT: Record<Trial['result'], string> = { favorable: 'Moved the measure', null: 'No difference', mixed: 'Mixed result', adverse: 'Unwanted effect' }
const TALLY: [Trial['result'], string][] = [['favorable', 'moved the measure tested'], ['mixed', 'gave mixed results'], ['null', 'found no difference'], ['adverse', 'found an unwanted effect']]
function People({ x, brief }: { x: Exhibit; brief: BriefId }) {
  const use = x.briefs[brief]?.use
  // Controlled and larger studies come first, whatever they found. The tally above the list counts all of them.
  const sorted = useMemo(() => [...x.human].sort((a, b) => Number(b.controlled) - Number(a.controlled) || (b.n ?? 0) - (a.n ?? 0)), [x]), [shown, more] = useFirst(sorted, 3, 'studies')
  const tally = TALLY.map(([r, what]) => [x.human.filter((t) => t.result === r).length, what] as const).filter(([n]) => n > 0)
  return (
    <Part title={x.human.length ? 'Tested in people' : 'No study in people found'} id="people">
      {x.noHumanEvidence && <p>{x.noHumanEvidence.text} <span className="small">We searched PubMed for “{x.noHumanEvidence.search}” on {x.noHumanEvidence.date} and got {x.noHumanEvidence.hits} results.</span></p>}
      {x.human.length > 1 && <p>{count(x.human.length)} studies. {tally.length === 1 ? `${x.human.length === 2 ? 'Both' : 'All'} ${tally[0][1]}` : upper(list(tally.map(([n, what]) => `${count(n).toLowerCase()} ${what}`)))}.</p>}
      <ul className="trials">{shown.map((t) => (
        <li key={t.text}>{t.n !== null && <Crowd n={t.n} />}
          <p className="trial-head"><b>{RESULT[t.result]}</b> <span className="data">{t.n === null ? 'Group size not reported' : `${t.n.toLocaleString('en-US')} ${t.n === 1 ? 'person' : 'people'}`}, {lower(t.duration)}</span></p>
          <p>{t.text}<Cite of={t.claims} /></p>
          <p className="small">{bare(t.design)}. {t.subject === 'extract' ? 'They took an extract' : t.subject === 'whole food' ? 'They ate the food' : 'They had a finished product'}: {bare(t.dose)}. {t.controlled ? '' : 'No control group.'}</p></li>))}</ul>
      {more}
      {x.human.length > 0 && use?.amount != null && <p className="small">For comparison, our {BRIEF[brief].name.toLowerCase()} would hold {num(use.amount)} g per {BRIEF[brief].serving}. None of these results is a claim about that product.</p>}
    </Part>
  )
}
/** One dot per person, so a trial of twelve looks like a trial of twelve. */
function Crowd({ n }: { n: number }) {
  const m = Math.min(n, 400), per = 40, rows = Math.ceil(m / per)
  return <svg className="crowd" viewBox={`0 0 ${per * 6} ${rows * 6}`} style={{ width: `${Math.min(100, (Math.min(m, per) / per) * 100)}%`, maxWidth: Math.min(m, per) * 8 }} preserveAspectRatio="xMinYMin meet" aria-hidden="true"><g transform={`scale(${per / Math.min(m, per)})`}>{Array.from({ length: m }, (_, i) => <circle key={i} cx={(i % per) * 6 + 3 + ((i * 37) % 7) * 0.12} cy={Math.floor(i / per) * 6 + 3 + ((i * 53) % 9) * 0.1} r={2} />)}</g></svg>
}

const SEVERITY = { note: 'Note', watch: 'Watch', limit: 'Limit', stop: 'Stop' } as const, GRAVE = ['stop', 'limit', 'watch', 'note']
function Safety({ x }: { x: Exhibit }) {
  // Only plain notes may wait behind a button. A limit or a warning is always on the page.
  const all = useMemo(() => [...x.safety].sort((a, b) => GRAVE.indexOf(a.severity) - GRAVE.indexOf(b.severity)), [x]), [shown, more] = useFirst(all, Math.max(3, all.filter((s) => s.severity !== 'note').length), 'notes')
  return <Part title="Safety" id="safety"><ul className="lines">{shown.map((s) => <li key={s.text}><b className="data">{SEVERITY[s.severity]}</b><p><strong>{s.topic}.</strong> {s.text}<Cite of={s.claims} /></p></li>)}</ul>{more}</Part>
}

const MANY: Record<BriefId, string> = { sparkling: 'sparkling drinks', smoothie: 'smoothies', snack: 'dry snacks' }
/** The finding first, then the products it speaks about when it does not speak about all three. */
const ruling = (r: Exhibit['regulatory'][number]) => {
  const what = r.market === 'US' && r.briefs.length > 0 && r.briefs.length < 3 ? list(r.briefs.map((b) => MANY[b])) : ''
  switch (r.status) {
    case 'listed': return what ? `Listed for ${what}` : 'Listed'
    case 'no-questions': return `No questions from FDA${what && ` on ${what}`}`
    case 'conventional': return `A common food${what && ` in ${what}`}`
    case 'other-use': return `Cleared, but not for ${what || 'this use'}`
    case 'withdrawn': return 'Notice dropped before an answer'
    case 'crop-only': return `A crop, with no public basis for ${what || 'this use'}`
    case 'not-permitted': return `Not permitted${what && ` in ${what}`}`
    default: return r.market === 'US' ? `Nothing found for ${what || 'this use'}` : 'No approval found'
  }
}
/** What each rule says, kept under the form of the plant it speaks about. The form this product uses comes first. */
function Rules({ x, brief }: { x: Exhibit; brief: BriefId }) {
  const cite = SUMMARY[x.id].gate[brief].cite, rules = useMemo(() => { const w = (r: Exhibit['regulatory'][number]) => (r.market === 'US' && r.cite === cite && r.briefs.includes(brief) ? 0 : r.market === 'US' && r.briefs.includes(brief) ? 1 : r.market === 'US' ? 2 : 3); const by = [...x.regulatory].sort((a, b) => w(a) - w(b)); return [...new Set(by.map((r) => r.form))].flatMap((f) => by.filter((r) => r.form === f)) }, [x, brief, cite]), [shown, more] = useFirst(rules, 3, 'documents'), forms = [...new Set(shown.map((r) => r.form))]
  return (
    <Part title="What the rules say" id="rules">{forms.map((f) => <Fragment key={f}>{x.forms.length > 1 && <h3 className="rule-form">{x.forms.find((y) => y.id === f)?.label ?? f}</h3>}<ul className="lines">{shown.filter((r) => r.form === f).map((r) => <li key={r.market + r.use + r.cite}><b className="data">{r.market === 'other' ? 'Other' : r.market}</b>
      <p><strong>{ruling(r)}.</strong> {r.text}<Cite of={r.claims} /> <span className="small">{r.cite}</span></p></li>)}</ul></Fragment>)}{more}
      <p className="small">This is a reading of public documents, not legal advice.</p></Part>
  )
}

const KIND: Record<string, string> = { 'wild harvest': 'Wild', cultivated: 'Farmed', mixed: 'Both', processing: 'Made' }
function Places({ x }: { x: Exhibit }) {
  const [where, moreWhere] = useFirst(x.places, 3, 'places'), [supply, moreSupply] = useFirst(x.supply, 3, 'on supply')
  return (
    <Part title="Where it comes from now" id="places"><ul className="lines">{where.map((p) => <li key={p.place + p.text}><b className="data">{KIND[p.kind]}</b><p><strong>{p.place}.</strong> {p.text}<Cite of={p.claims} /></p></li>)}</ul>{moreWhere}
      {supply.map((s) => <p key={s.text}>{s.text}<Cite of={s.claims} /></p>)}{moreSupply}</Part>
  )
}
const Tradition = ({ x }: { x: Exhibit }) => (x.tradition.length ? <Part title="Long-standing food use">{x.tradition.map((t) => <p key={t.text}><strong>{t.place}.</strong> {t.text}<Cite of={t.claims} /></p>)}</Part> : null)
const Unknown = ({ x }: { x: Exhibit }) => <Part title="Still unknown" id="unknown"><ul className="unknowns">{x.unknowns.map((u) => <li key={u.text}><p>{u.text}</p><p className="small">What would settle it: {lower(u.settle)}</p></li>)}</ul></Part>

const WORST = ['wrong', 'overstated', 'missing']
function Second({ x }: { x: Exhibit }) {
  const r = x.review, real = WORST.flatMap((s) => r?.changes.filter((c) => c.severity === s) ?? []), [shown, more] = useFirst(real, 3, 'corrections'); if (!r) return null
  const minor = r.changes.length - real.length
  return (
    <Part title="What a skeptic changed">
      <p>A second agent tried to break this record. It opened {r.sourcesOpened} sources, checked {r.claimsChecked} statements{r.missed ? ` and turned up ${r.missed} ${r.missed === 1 ? 'thing' : 'things'} the first had missed` : ''}. Verdict: {r.verdict}. Its lasting doubt:</p>
      <blockquote className="doubt">{r.doubt}</blockquote>
      {real.length > 0 && <ul className="changes">{shown.map((c) => <li key={c.field + c.why}><p><span className="vh">Before: </span><s>{c.was}</s><span className="vh">. Now:</span> <span>{c.now}</span></p><p className="small">{c.why}</p></li>)}</ul>}{more}
      {minor > 0 && <p className="small">{minor === 1 ? 'One smaller correction is' : `${minor} smaller corrections are`} in the repository.</p>}
    </Part>
  )
}
const READ = { 'full text': 'read in full', abstract: 'abstract only', page: 'page read' }
function Sources({ x }: { x: Exhibit }) {
  const all = Object.entries(x.sources), [shown, more] = useFirst(all, 4, 'sources'), full = all.filter(([, s]) => s.read === 'full text').length
  return (
    <Part title="Sources" id="sources"><p>We used {all.length} and read {full} in full.</p>
      <ol className="sources">{shown.map(([k, s]) => <li key={k}><a href={s.url} target="_blank" rel="noreferrer">{s.title}</a> <span className="small">{[s.by, s.where, s.year].filter(Boolean).join(', ')}{s.by || s.where || s.year ? '; ' : ''}{READ[s.read]}{s.retracted ? '; retracted' : ''}</span></li>)}</ol>{more}</Part>
  )
}
