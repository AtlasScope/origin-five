import { useSyncExternalStore } from 'react'
import { BRIEFS, DEFAULTS, type BriefId, type Settings } from './engine/types.ts'
import { decodeSettings, encodeSettings } from './engine/share.ts'

/** The two choices that follow a reader through the museum: the product, and their priorities. */
type State = { brief: BriefId; settings: Settings }
const KEY = 'origin-five'

function start(): State {
  const s: State = { brief: 'sparkling', settings: DEFAULTS }
  try {
    const q = new URLSearchParams(sessionStorage.getItem(KEY) ?? '')
    if (BRIEFS.includes(q.get('b') as BriefId)) s.brief = q.get('b') as BriefId
    s.settings = decodeSettings(q)
  } catch { /* private mode: start fresh */ }
  return s
}
let state = start()
const subs = new Set<() => void>()
export function set(next: Partial<State>) {
  state = { ...state, ...next }
  try { sessionStorage.setItem(KEY, new URLSearchParams({ b: state.brief, ...encodeSettings(state.settings) }).toString()) } catch { /* fine */ }
  subs.forEach((f) => f())
}
export const get = () => state
export const useStore = () => useSyncExternalStore((f) => { subs.add(f); return () => subs.delete(f) }, get)
export const shareQuery = (s = state) => ({ b: s.brief, ...encodeSettings(s.settings) })
