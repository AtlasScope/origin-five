import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { BRIEF, ENTRIES, SUMMARY } from '../data/index.ts'
import { CRITERION, STATUS } from '../data/criteria.ts'
import { loadPlant, type Exhibit, type Source } from '../data/plant.ts'
import { BY_ID } from '../data/roster.ts'
import { toCSV } from '../engine/csv.ts'
import { flip, rank } from '../engine/rank.ts'
import { decodeSettings, encodeWeights } from '../engine/share.ts'
import { BRIEFS, CRITERIA, type BriefId } from '../engine/types.ts'
import { Plate } from '../press/Plate'
import { href, mark, useRoute } from '../router'
import { set, shareQuery, useStore } from '../store'
import { Lost, Plain } from '../ui/Catch'
import { Citations, Cite } from '../ui/Cite'
import { lower, num } from '../ui/num'
import { download, printPage, share } from '../ui/share'
import { Bar, Swatch, Textures } from '../ui/Texture'

const A: Record<BriefId, string> = { sparkling: 'a sparkling drink', smoothie: 'a smoothie', snack: 'a dry snack' }

/** A source in one printed line: who, where, when, and an address that can be typed. */
const inShort = (s: Source) => {
  const at = s.doi ? `doi.org/${s.doi}` : /^PMC\d+$/.test(s.ref) ? `ncbi.nlm.nih.gov/pmc/${s.ref}` : /^\d+$/.test(s.ref) ? `pubmed.gov/${s.ref}` : s.ref.startsWith('grn:') ? `FDA GRAS notice ${s.ref.slice(4)}` : s.ref.startsWith('cfr:') ? 'ecfr.gov' : s.url.replace(/^https?:\/\/(www\.)?/, '').split('/')[0]
  return [[s.by && s.where ? `${s.by}, ${s.where}` : s.title, s.year].filter(Boolean).join(', '), at]
}

/** A long brief is printed in smaller type, so that every one fits on a single sheet. Its load is its letters, with each source line counted as 78. */
const setType = (el: HTMLElement | null) => {
  if (!el) return
  const letters = (css: string, first = 99) => [...el.querySelectorAll(css)].slice(0, first).reduce((n, e) => n + (e.textContent ?? '').length, 0)
  const load = letters('.pi-cols section:not(.pi-wide) p') + 0.8 * letters('.pi-wide li', 3) + 78 * el.querySelectorAll('.pi-src li').length
  el.classList.toggle('snug', load > 3250 && load <= 3450); el.classList.toggle('tight', load > 3450)
}

/** One page a buyer can print, send or argue with. */
export function Pilot({ brief, id }: { brief: BriefId; id: string }) {
  const { query } = useRoute(), { settings } = useStore(), [x, setX] = useState<Exhibit | null>(null), [y, setY] = useState<Exhibit | null>(null), [lost, setLost] = useState(false), [said, say] = useState('')
  const read = useRef(false), sheet = useRef<HTMLElement>(null)
  useLayoutEffect(() => setType(sheet.current))
  if (!read.current) { read.current = true; if (query.get('w') || query.get('e') || query.get('u')) queueMicrotask(() => set({ brief, settings: decodeSettings(query) })) }
  const q = useMemo(() => { const { b: _b, ...rest } = shareQuery({ brief, settings }); return rest }, [brief, settings])
  useEffect(() => { mark(`pilot/${brief}/${id}`, q) }, [brief, id, q])
  const rows = useMemo(() => rank(ENTRIES, brief, settings), [brief, settings]), open = rows.filter((r) => r.open), row = rows.find((r) => r.id === id)
  const rival = open.find((r) => r.id !== id && r.rank >= (row?.rank ?? 1)) ?? open.filter((r) => r.id !== id).at(-1), turn = useMemo(() => (row && rival ? flip(ENTRIES, brief, settings, id, rival.id) : null), [row, rival, brief, settings, id])
  useEffect(() => { let on = true; loadPlant(id).then((d) => on && setX(d), () => on && setLost(true)); return () => { on = false } }, [id])
  useEffect(() => { let on = true; if (rival) loadPlant(rival.id).then((d) => on && setY(d), () => on && setY(null)); return () => { on = false } }, [rival?.id])
  const p = BY_ID[id], b = x?.briefs[brief], cells = SUMMARY[id]?.cells[brief]
  if (!p || !BRIEFS.includes(brief)) return <Plain title="No such brief"><p><a href="#/ranking">See the ranking</a></p></Plain>
  if (!x) return lost ? <Plain title={p.name}><Lost what="This brief" /></Plain> : <div className="pilot wrap"><h1>{p.name}</h1></div>
  if (!b || !row || !cells) return <div className="pilot wrap"><h1>{p.name} has no place in {A[brief]}</h1><p>{x.briefs.notes?.[brief]}</p><p className="acts"><a className="act" href={href(`plant/${id}`)}>Open the exhibit</a></p></div>
  const red = (x.redTeam ?? []).filter((t) => t.brief === brief)
  const save = async () => {
    const src = (list: string[] = []) => [...new Set(list.map((c) => x.sources[x.claims[c]?.source]?.url).filter(Boolean))].join(' ')
    const out: unknown[][] = [['Origin Five pilot brief'], ['Product', BRIEF[brief].name], ['Ingredient', p.name, x.scientific], ['Form', SUMMARY[id].use[brief]?.form], ['Amount per serving (g)', b.use.amount, b.use.basis], ['US food-use basis', STATUS[SUMMARY[id].gate[brief].status], SUMMARY[id].gate[brief].cite], ['Score', +row.score.toFixed(1)], ['Rank', row.open ? row.rank : 'held'], ['Priorities code', encodeWeights(settings.weights)], [],
      ['Criterion', 'Points (0 to 4)', 'Evidence grade', 'Priority', 'Adds to score', 'Reason', 'Sources'],
      ...CRITERIA.map((c) => { const k = row.parts.find((z) => z.id === c)!; return [CRITERION[c].name, k.off ? 'switched off' : cells[c].points ?? 'unknown', cells[c].grade ?? '', settings.weights[c], +k.share.toFixed(2), x.why[brief]?.[c] ?? '', src(x.cites[brief]?.[c])] }), [],
      ['Strongest objection', b.objection.text, src(b.objection.claims)], ...red.map((t) => ['Red team', `${t.text} ${t.answer}`, src(t.claims)]), ['Alternative', b.alternative], ['Pilot question', b.pilot], ['Runner-up', rival ? BY_ID[rival.id].name : '', rival ? +rival.score.toFixed(1) : ''], [], ['Still unknown', 'What would settle it'], ...x.unknowns.map((u) => [u.text, u.settle])]
    say(await download(`origin-five-${brief}-${id}.csv`, toCSV(out)))
  }
  return (
    <Citations claims={x.claims} sources={x.sources}>
      <article className="pilot wrap" ref={sheet}><Textures />
        <header><div><h1>{p.name} in {A[brief]}</h1><p className="latin">{x.scientific}, {x.foodPart.toLowerCase()}</p></div><Plate id={id} alt={`Engraving of ${p.name}`} eager still /></header>
        <p className="pi-stand data">{row.open ? `Ranked ${row.rank} of ${open.length}` : 'Held at the food-use gate'}. Score {row.score.toFixed(0)} of 100{Object.keys(q).length ? ' with your priorities' : ' with the default priorities'}. {STATUS[SUMMARY[id].gate[brief].status]}, {SUMMARY[id].gate[brief].cite}.</p>
        <section className="pi-ask"><h2>The one question</h2><p>{b.pilot}</p></section>
        <div className="pi-cols">
          <section><h2>Make</h2><p>{b.job}, from {lower(SUMMARY[id].use[brief]?.form ?? 'an unnamed form')}. {b.use.amount === null ? 'The pilot has to find the amount. ' : b.use.text.includes(num(b.use.amount)) ? '' : `Start at ${num(b.use.amount)} g per ${BRIEF[brief].serving}. `}{b.use.text}<Cite of={b.use.claims} /></p></section>
          <section><h2>Why it might work</h2><p>{b.function.text}<Cite of={b.function.claims} /></p><p>{b.stability.text}<Cite of={b.stability.claims} /></p></section>
          <section><h2>Why it might not</h2><p>{b.objection.text}<Cite of={b.objection.claims} /></p>{red.map((t) => <p key={t.text}>{t.text}<Cite of={t.claims} /> {t.answer}</p>)}</section>
          <section><h2>In the factory</h2><p>{b.handling.text}<Cite of={b.handling.claims} /></p></section>
          {rival && <section><h2>Runner-up: <a href={href(`pilot/${brief}/${rival.id}`, q)}>{rival.name}</a></h2><p>{Math.abs(row.score - rival.score) < 0.05 ? 'Level on points.' : `${Math.abs(row.score - rival.score).toFixed(1)} points ${row.score > rival.score ? 'behind' : 'ahead'}.`} {turn ? `Move ${CRITERION[turn.id].name} from ${turn.from} to ${turn.to} and it goes in front.` : row.score > rival.score ? 'No single priority puts it in front.' : ''} {y?.briefs[brief]?.function.text}</p></section>}
          <section><h2>Consider instead</h2><p>{b.alternative}</p></section>
          <section className="pi-wide"><h2>Still unresolved</h2><ul>{x.unknowns.slice(0, 5).map((u) => <li key={u.text}>{u.text} <span className="small">To settle it: {lower(u.settle)}</span></li>)}</ul></section>
        </div>
        <section className="pi-score"><Bar parts={row.parts} h={16} />
          <ul className="data">{CRITERIA.map((c) => <li key={c}><Swatch id={c} />{CRITERION[c].name} <b>{cells[c].points === null ? '?' : +cells[c].points!.toFixed(1)}</b><i>{cells[c].grade ?? '–'}, priority {settings.weights[c]}</i></li>)}</ul></section>
        <ol className="pi-src small">{Object.entries(x.sources).filter(([k]) => [b.use, b.function, b.stability, b.handling, b.objection, ...red].some((s) => s.claims.some((c) => x.claims[c]?.source === k))).map(([k, s]) => <li key={k}><b>{Object.keys(x.sources).indexOf(k) + 1}</b><a href={s.url} target="_blank" rel="noreferrer"><span className="scr">{[s.by, s.title, s.where, s.year].filter(Boolean).join('. ')}</span><span className="prn"><i>{inShort(s)[0]}</i><u>{inShort(s)[1]}</u></span></a></li>)}</ol>
        <p className="acts no-print"><button className="act solid" onClick={async () => say(await share(`${p.name} in ${A[brief]}`, `Pilot brief: ${b.pilot}`, href(`pilot/${brief}/${id}`, q)))}>Share this brief</button><button className="act" onClick={() => say(printPage())}>Print</button><button className="act" onClick={save}>Download CSV</button><a className="act" href={href(`plant/${id}`)}>Open the exhibit</a><span className="small" role="status">{said}</span></p>
        <p className="small pi-foot">Published evidence only. Nothing here has been tested in your recipe, priced by a supplier or cleared by a regulator for you.</p>
      </article>
    </Citations>
  )
}
