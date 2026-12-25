import { useEffect, useRef, type ReactNode } from 'react'
import { href, useRoute } from '../router'

const NAV = [['', 'Atlas'], ['ranking', 'Ranking'], ['draft', 'Blind draft'], ['method', 'Method']] as const

export function Shell({ children }: { children: ReactNode }) {
  const { path, key } = useRoute(), at = path[0] ?? '', main = useRef<HTMLElement>(null), was = useRef(key)
  useEffect(() => {
    if (was.current === key) return
    was.current = key
    scrollTo(0, 0); main.current?.focus({ preventScroll: true })
  }, [key])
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
