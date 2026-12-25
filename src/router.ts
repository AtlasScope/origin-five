import { useSyncExternalStore } from 'react'

/** Hash routing keeps the app static: any host can serve it and every state has a link. */
export type Route = { path: string[]; query: URLSearchParams; key: string }

function read(): Route {
  const raw = location.hash.replace(/^#\/?/, ''), [p, q = ''] = raw.split('?')
  return { path: p.split('/').filter(Boolean).map(decodeURIComponent), query: new URLSearchParams(q), key: p }
}
let now = read()
const subs = new Set<() => void>()
addEventListener('hashchange', () => { now = read(); subs.forEach((f) => f()) })
export const useRoute = () => useSyncExternalStore((f) => { subs.add(f); return () => subs.delete(f) }, () => now)

export function href(path: string, query: Record<string, string> = {}) {
  const q = new URLSearchParams(query).toString()
  return `#/${path}${q ? '?' + q : ''}`
}
export const go = (to: string) => { location.hash = to.replace(/^#/, '') }
/** Update the address without adding a history entry or re-rendering the page. */
export function mark(path: string, query: Record<string, string>) {
  const to = href(path, query)
  if (location.hash !== to) { history.replaceState(history.state, '', to); now = read() }
}
