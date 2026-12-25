import { useEffect, useLayoutEffect, useRef, type ReactNode } from 'react'
import { BY_ID } from '../data/roster.ts'
import { href, useRoute } from '../router'
import { arrive } from './place'

const NAV = [['', 'Atlas'], ['ranking', 'Ranking'], ['draft', 'Blind draft'], ['method', 'Method']] as const

/** The title names the tab, the history entry and the file when someone saves a brief as a PDF. */
function titleOf([room, a, b]: string[]) {
  const plant = BY_ID[room === 'pilot' ? b : a]?.name, name = room === 'plant' ? plant : room === 'pilot' ? plant && `${plant} pilot brief` : NAV.find(([to]) => to && to === room)?.[1]
  return name ? `${name} | Origin Five` : 'Origin Five'
}

export function Shell({ children }: { children: ReactNode }) {
  const { path, key } = useRoute(), at = path[0] ?? '', main = useRef<HTMLElement>(null), was = useRef(key)
  useLayoutEffect(() => {
    if (was.current === key) return
    was.current = key; main.current?.focus({ preventScroll: true }); arrive()
  }, [key])
  useEffect(() => { document.title = titleOf(path) }, [key]) // eslint-disable-line
  const here = (to: string) => to === at || (to === '' && at === 'plant') || (to === 'ranking' && at === 'pilot')
  return (
    <>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); main.current?.focus() }}>Skip to content</a>
      <header className="top wrap"><a className="mark" href="#/">Origin Five</a></header>
      <nav className="nav" aria-label="Main">{NAV.map(([to, name]) => <a key={to} href={href(to)} aria-current={here(to) ? 'page' : undefined}>{name}</a>)}</nav>
      <main id="main" ref={main} tabIndex={-1}>{children}</main>
    </>
  )
}
