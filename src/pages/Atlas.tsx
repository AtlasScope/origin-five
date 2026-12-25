import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Globe, type Pin } from '../globe/Globe'
import { Plate } from '../press/Plate'
import { BRIEF, ENTRIES, PLATES, SUMMARY } from '../data/index.ts'
import { BY_ID } from '../data/roster.ts'
import { rank } from '../engine/rank.ts'
import { DEFAULTS } from '../engine/types.ts'
import { go, href } from '../router'
import { set, useStore } from '../store'
import { Switch } from '../ui/Switch'
import { words } from '../ui/num'
import { useFlip } from '../ui/useFlip'
import { Five } from './Five'

export function Atlas() {
  const { brief, settings } = useStore()
  const rows = useMemo(() => rank(ENTRIES, brief, settings), [brief, settings])
  const order = useMemo(() => [...rows.filter((r) => r.open), ...rows.filter((r) => !r.open)], [rows])
  const pins: (Pin & { tag: string })[] = useMemo(() => {
    const at = new Map(order.map((r, i) => [r.id, { r, i }]))
    return [...PLATES].sort((a, b) => (at.get(a.id)?.i ?? 99) - (at.get(b.id)?.i ?? 99)).map((p) => ({ id: p.id, name: p.name, home: p.home, tint: p.tint, rank: at.get(p.id)?.r.open ? at.get(p.id)!.r.rank : null, held: !at.get(p.id)?.r.open, tag: !at.has(p.id) ? 'No use' : at.get(p.id)!.r.open ? String(at.get(p.id)!.r.rank) : 'Held' }))
  }, [order])
  const [focus, setFocus] = useState(pins[0].id), by = useRef<'globe' | 'strip' | 'key'>('key')
  useEffect(() => { by.current = 'key'; setFocus(pins[0].id) }, [brief]) // eslint-disable-line
  const frame = useCallback((w: number, h: number) => { const wide = w > 620, flat = !wide && w > h, r = wide ? Math.min(w * 0.47, h * 0.47) : Math.min(w * (flat ? 0.48 : 0.5), 230); return { x: w / 2, y: wide ? h / 2 : flat ? r + 8 : Math.min(r + 12, h / 2 + 40), r } }, [])
  const custom = settings !== DEFAULTS

  // The strip and the globe turn each other. `by` remembers which one the hand is on.
  const strip = useRef<HTMLOListElement>(null), quiet = useRef(0)
  useEffect(() => {
    if (by.current === 'strip') return
    const el = strip.current, card = el?.querySelector<HTMLElement>(`[data-id="${focus}"]`); if (!el || !card) return
    quiet.current = performance.now() + 700; el.scrollTo({ left: card.offsetLeft - (el.clientWidth - card.offsetWidth) / 2, behavior: by.current === 'globe' ? 'instant' : 'smooth' })
  }, [focus, pins])
  const onScroll = () => {
    if (performance.now() < quiet.current) return
    const el = strip.current!, mid = el.scrollLeft + el.clientWidth / 2; let best = '', d = 1e9
    for (const c of el.children as HTMLCollectionOf<HTMLElement>) { const k = Math.abs(c.offsetLeft + c.offsetWidth / 2 - mid); if (k < d) { d = k; best = c.dataset.id! } }
    if (best && best !== focus) { by.current = 'strip'; setFocus(best) }
  }
  const cabinet = useFlip(pins.map((p) => p.id).join())
  return (
    <>
      <section className="atlas">
        <div className="atlas-say wrap">
          <h1>Which plant deserves the first sample?</h1>
          <p>{words(pins.length)} edible plants, ranked on published evidence for one product:</p>
          <Switch value={brief} onChange={(b) => set({ brief: b })} />
        </div>
        <ol className="five" aria-label={`The first five for ${BRIEF[brief].long}`}>
          {pins.slice(0, 5).map((p) => (
            <li key={p.id} className={p.id === focus ? 'on' : ''}>
              <button onClick={() => { by.current = 'key'; setFocus(p.id) }} onDoubleClick={() => go(href(`plant/${p.id}`))} aria-pressed={p.id === focus}>
                <span className="data">{p.tag}</span><b>{p.name}</b><span className="small">{BY_ID[p.id].part}</span>
                <span className="five-job">{SUMMARY[p.id].use[brief]?.job}</span>
              </button>
            </li>
          ))}
        </ol>
        <Globe pins={pins} focus={focus} start={[8, BY_ID[focus].home[1] - 70]} frame={frame} label={`Globe with ${pins.length} plants, ranked for ${BRIEF[brief].long}`}
          onFocus={(id, how) => { by.current = how; setFocus(id) }} onOpen={(id) => go(href(`plant/${id}`))} />
        <ol className="strip" ref={strip} onScroll={onScroll} onPointerDown={() => { quiet.current = 0; by.current = 'strip' }} onWheel={() => { quiet.current = 0 }}>
          {pins.map((p) => (
            <li key={p.id} data-id={p.id} className={p.id === focus ? 'on' : ''}>
              <a href={href(`plant/${p.id}`)} className="card" onFocus={() => { by.current = 'key'; setFocus(p.id) }}>
                <span className="card-plate"><Plate id={p.id} alt="" /></span>
                <span className="card-no data">{p.tag}</span>
                <span className="card-name">{p.name}</span>
                <span className="card-hook">{SUMMARY[p.id].tease}</span>
              </a>
            </li>
          ))}
        </ol>
      </section>
      <Five />
      <section className="cabinet wrap" aria-labelledby="cab">
        <h2 id="cab">The cabinet</h2>
        <p>Every plate, best first for {BRIEF[brief].long}{custom ? ', using your priorities' : ''}.</p>
        <ul ref={cabinet as never} className="shelf">
          {pins.map((p) => (
            <li key={p.id} data-flip={p.id}>
              <a href={href(`plant/${p.id}`)}>
                <Plate id={p.id} alt={`Engraving of ${p.name}`} />
                <span className="data cab-rank">{p.tag}</span>
                <span className="cab-name"><h3>{p.name}</h3><span className="latin">{BY_ID[p.id].latin}</span></span>
              </a>
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}
