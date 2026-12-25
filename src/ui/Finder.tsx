import { useEffect, useState } from 'react'
import { reducedMotion } from './useSize'

export type Stop = { id: string; name: string }

/** Names the room you are in and takes you to another. The phone gets its own picker; a desk gets the whole list. */
export function Finder({ name, stops }: { name: string; stops: Stop[] }) {
  const [at, setAt] = useState(stops[0]?.id ?? '')
  useEffect(() => {
    let raf = 0
    const look = () => { raf = 0; let now = stops[0].id, y = -Infinity
      // Two parts can share a row on a desk. The first one names it.
      for (const s of stops) { const top = document.getElementById(s.id)?.getBoundingClientRect().top ?? Infinity; if (top < innerHeight * 0.28 && top > y + 4) { now = s.id; y = top } }
      setAt(now)
    }
    const on = () => { raf ||= requestAnimationFrame(look) }
    look(); addEventListener('scroll', on, { passive: true }); addEventListener('resize', on)
    return () => { cancelAnimationFrame(raf); removeEventListener('scroll', on); removeEventListener('resize', on) }
  }, [stops])
  const to = (id: string) => {
    const e = document.getElementById(id); if (!e) return
    const far = Math.abs(e.getBoundingClientRect().top) > innerHeight * 2.5
    e.scrollIntoView({ block: 'start', behavior: far || reducedMotion() ? 'instant' : 'smooth' }); e.tabIndex = -1; e.focus({ preventScroll: true })
  }
  return (
    <nav className="finder" aria-label={`Parts of the ${name} exhibit`}><div className="wrap">
      <a href="#/" className="finder-name" onClick={(e) => { e.preventDefault(); scrollTo({ top: 0, behavior: scrollY > innerHeight * 3 || reducedMotion() ? 'instant' : 'smooth' }) }}>{name}</a>
      <label className="finder-pick data"><span aria-hidden="true">{stops.find((s) => s.id === at)?.name}</span>
        <select aria-label="Go to a part of this exhibit" value={at} onChange={(e) => to(e.target.value)}>{stops.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
      <ul className="finder-all data">{stops.map((s) => <li key={s.id}><button aria-current={s.id === at ? 'true' : undefined} onClick={() => to(s.id)}>{s.name}</button></li>)}</ul>
    </div></nav>
  )
}
