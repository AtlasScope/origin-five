import { useMemo, useRef, useState } from 'react'
import { BRIEF, ENTRIES, SUMMARY } from '../data/index.ts'
import { CRITERION } from '../data/criteria.ts'
import { BY_ID, IDS } from '../data/roster.ts'
import { rank } from '../engine/rank.ts'
import { decodeChallenge, encodeChallenge, type Challenge } from '../engine/share.ts'
import { BRIEFS, CRITERIA, type BriefId, type Cell } from '../engine/types.ts'
import { Plate } from '../press/Plate'
import { href, mark, useRoute } from '../router'
import { get } from '../store'
import { share } from '../ui/share'

const LETTERS = ['A', 'B', 'C', 'D', 'E'], A: Record<BriefId, string> = { sparkling: 'a sparkling drink', smoothie: 'a smoothie', snack: 'a dry snack' }
const nth = (n: number) => ['first', 'second', 'third', 'fourth', 'fifth'][n - 1]

/** Deal five plants that make sense in both products: two strong, two middling, one long shot, shuffled. */
function deal(): Challenge {
  const { settings, brief } = get(), others = BRIEFS.filter((b) => b !== brief), second = others[Math.floor(Math.random() * others.length)]
  const pool = rank(ENTRIES, brief, settings).filter((r) => SUMMARY[r.id].cells[second]), third = Math.max(2, Math.floor(pool.length / 3))
  const take = (from: typeof pool, n: number) => { const c = [...from]; return Array.from({ length: Math.min(n, c.length) }, () => c.splice(Math.floor(Math.random() * c.length), 1)[0].id) }
  const cards = [...take(pool.slice(0, third), 2), ...take(pool.slice(third, third * 2), 2), ...take(pool.slice(third * 2), 1)]
  for (let i = cards.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [cards[i], cards[j]] = [cards[j], cards[i]] }
  return { brief, cards, settings, pick: null, second: { brief: second, pick: cards[0] } }
}

function Pips({ cell }: { cell: Cell }) {
  if (cell.points === null) return <span className="pips none" aria-hidden="true">?</span>
  return <span className="pips" aria-hidden="true">{[0, 1, 2, 3].map((i) => <i key={i}><b style={{ transform: `scaleX(${Math.max(0, Math.min(1, cell.points! - i))})` }} /></i>)}</span>
}

export function Draft() {
  const { query } = useRoute(), sent = useRef(decodeChallenge(query.get('c'), IDS))
  const [game, setGame] = useState<Challenge>(() => sent.current ?? deal()), friend = sent.current && sent.current.pick !== null ? sent.current : null
  const second = game.second?.brief ?? BRIEFS[(BRIEFS.indexOf(game.brief) + 1) % 3]
  const [round, setRound] = useState<1 | 2 | 3>(1), [hold, setHold] = useState<string | null>(null), [picks, setPicks] = useState<[string | null, string | null]>([null, null]), [said, say] = useState('')
  const brief = round === 1 ? game.brief : second, top = useRef<HTMLHeadingElement>(null)
  const place = useMemo(() => {
    const at = (b: BriefId) => { const r = rank(ENTRIES, b, game.settings).filter((x) => game.cards.includes(x.id)); return new Map(r.map((x, i) => [x.id, { n: i + 1, score: x.score, open: x.open }])) }
    return { one: at(game.brief), two: at(second) }
  }, [game, second])
  const step = (next: 1 | 2 | 3) => { setRound(next); requestAnimationFrame(() => { scrollTo({ top: 0 }); top.current?.focus({ preventScroll: true }) }) }
  const back = () => {
    if (round === 1) { setPicks([hold, null]); step(2) } else { const p: [string, string] = [picks[0]!, hold!]; setPicks(p); mark('draft', { c: encodeChallenge({ ...game, pick: p[0], second: { brief: second, pick: p[1] } }, IDS) }); step(3) }
  }
  const again = () => { sent.current = null; mark('draft', {}); setGame(deal()); setPicks([null, null]); setHold(null); say(''); step(1) }
  const h = hold && LETTERS[game.cards.indexOf(hold)]
  if (round === 3) return <Reveal {...{ game, second, picks: picks as [string, string], place, friend, again, said, top }} onShare={async () => say(await share('Origin Five blind draft', `Five plants, no names. Which would you back for ${A[game.brief]}?`, href('draft', { c: encodeChallenge({ ...game, pick: picks[0], second: { brief: second, pick: picks[1]! } }, IDS) })))} />
  return (
    <div className="draft wrap">
      <header>
        <h1 ref={top} tabIndex={-1}>{round === 1 ? `Which would you back for ${A[game.brief]}?` : `Now make it ${A[second]}`}</h1>
        <p>{round === 1 ? (friend ? 'A friend dealt you these five. Names and countries are hidden until you choose.' : 'Five plants with the names taken off. Every card shows the same evidence on the same scale.') : 'Same five plants, new product. Watch what moves, then keep your pick or change it.'}</p>
      </header>
      <fieldset className="board" key={game.cards.join()}>
        <legend className="vh">Five evidence cards for {A[brief]}</legend>
        <div className="cards">
          {game.cards.map((id, i) => {
            const cells = SUMMARY[id].cells[brief]!, open = SUMMARY[id].gate[brief].state === 'open', use = SUMMARY[id].use[brief]
            return (
              <label key={id} className={hold === id ? 'on' : ''} style={{ gridColumn: i + 1 }}>
                <input type="radio" name="draft" value={id} checked={hold === id} onChange={() => setHold(id)} className="vh"
                  aria-label={`Plant ${LETTERS[i]}. ${CRITERIA.map((c) => `${CRITERION[c].name} ${cells[c].points === null ? 'unknown' : `${+cells[c].points!.toFixed(1)} of 4`}`).join(', ')}. ${open ? 'Cleared for this use' : 'Not cleared for this use'}. ${use?.job ?? ''}`} />
                <span className="card-letter" aria-hidden="true">{LETTERS[i]}</span>
                {CRITERIA.map((c) => <Pips key={c} cell={cells[c]} />)}
                <span className={`pips basis data${open ? '' : ' no'}`} aria-hidden="true">{open ? 'Yes' : 'Held'}</span>
              </label>
            )
          })}
          <div className="board-rows small" aria-hidden="true"><span />{CRITERIA.map((c) => <span key={c}>{CRITERION[c].name}</span>)}<span>US food-use basis</span></div>
        </div>
      </fieldset>
      <p className="draft-key small">Four squares is the best score. A question mark means nobody has measured it.</p>
      <div className="draft-act">
        <p className="data" role="status">{hold ? <>Plant {h}: {SUMMARY[hold].use[brief]?.job ?? 'no defined job'}{SUMMARY[hold].labels > 0 ? `. ${SUMMARY[hold].labels.toLocaleString('en-US')} US foods name it` : '. No US food names it'}</> : 'Tap a card to look closer'}</p>
        <button className="act solid" disabled={!hold} onClick={back}>{round === 1 ? (h ? `Back plant ${h}` : 'Back a plant') : hold === picks[0] ? `Stay with ${h}` : `Switch to ${h}`}</button>
      </div>
    </div>
  )
}

type Place = Map<string, { n: number; score: number; open: boolean }>
function Reveal({ game, second, picks, place, friend, again, onShare, said, top }: { game: Challenge; second: BriefId; picks: [string, string]; place: { one: Place; two: Place }; friend: Challenge | null; again: () => void; onShare: () => void; said: string; top: React.RefObject<HTMLHeadingElement | null> }) {
  const [a, b] = picks, name = (id: string) => BY_ID[id].name, best1 = [...place.one].find(([, v]) => v.n === 1)![0], best2 = [...place.two].find(([, v]) => v.n === 1)![0]
  const c1 = SUMMARY[a].cells[game.brief]!, c2 = SUMMARY[a].cells[second]!, moved = CRITERIA.filter((c) => c1[c].points !== c2[c].points)
  const show = (x: Cell) => (x.points === null ? 'unknown' : String(+x.points.toFixed(1)))
  return (
    <div className="draft reveal wrap">
      <header><h1 ref={top} tabIndex={-1}>{a === b ? `You backed ${name(a)}, twice` : `You backed ${name(a)}, then ${name(b)}`}</h1>
        <p>Of these five, the evidence puts it {nth(place.one.get(a)!.n)} for {A[game.brief]}. {b === a ? `For ${A[second]} it comes ${nth(place.two.get(b)!.n)}.` : `${name(b)} comes ${nth(place.two.get(b)!.n)} for ${A[second]}.`} {best1 === best2 ? `${name(best1)} leads both.` : `${name(best1)} leads the first, ${name(best2)} the second.`}</p></header>
      <ul className="shown">{game.cards.map((id, i) => (
        <li key={id} className={picks.includes(id) ? 'mine' : ''} style={{ '--i': i } as React.CSSProperties}><a href={href(`plant/${id}`)}>
          <span className="card-letter" aria-hidden="true">{LETTERS[i]}</span><Plate id={id} alt="" eager /><b>{name(id)}</b>
          <span className="small">{BRIEF[game.brief].short} {place.one.get(id)!.n}, {BRIEF[second].short.toLowerCase()} {place.two.get(id)!.n}{place.one.get(id)!.open && place.two.get(id)!.open ? '' : ', held at the gate'}</span>
        </a></li>))}</ul>
      <section className="shift"><h2>What moved for {name(a)}</h2>
        {moved.length ? <table className="data"><thead><tr><th scope="col">Criterion</th><th scope="col">{BRIEF[game.brief].short}</th><th scope="col">{BRIEF[second].short}</th></tr></thead><tbody>{moved.map((c) => <tr key={c}><th scope="row">{CRITERION[c].name}</th><td>{show(c1[c])}</td><td>{show(c2[c])}</td></tr>)}</tbody></table> : <p>Nothing. It earns the same points in both products.</p>}
      </section>
      {friend && <p className="friend">Your friend backed {name(friend.pick!)}{friend.second ? (friend.second.pick === friend.pick ? ' and stayed with it.' : `, then switched to ${name(friend.second.pick)}.`) : '.'}{friend.pick === a ? ' You agreed on the first round.' : ''}</p>}
      <p className="acts"><button className="act solid" onClick={onShare}>Send these five to a friend</button><button className="act" onClick={again}>Deal again</button><span className="small" role="status">{said}</span></p>
    </div>
  )
}
