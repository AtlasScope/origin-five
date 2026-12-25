import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import type { Claim, Level, Source } from '../data/plant.ts'

const LEVEL: Record<Level, string> = { composition: 'Measured composition', process: 'Processing test', 'in vitro': 'Test tube only, not people', animal: 'Animal study, not people', human: 'Study in people', regulatory: 'Rule or agency letter', market: 'Trade or production data', history: 'Historical record', sensory: 'Taste or color test' }
type Book = { claims: Record<string, Claim>; sources: Record<string, Source>; no: Map<string, number>; open: (claims: string[]) => void }
const Ctx = createContext<Book | null>(null)

/** Every statement on a page can show the sentence it rests on. */
export function Citations({ claims, sources, children }: { claims: Record<string, Claim>; sources: Record<string, Source>; children: ReactNode }) {
  const [shown, setShown] = useState<string[]>([]), dlg = useRef<HTMLDialogElement>(null)
  const no = useMemo(() => new Map(Object.keys(sources).map((s, i) => [s, i + 1])), [sources])
  const book = useMemo(() => ({ claims, sources, no, open: setShown }), [claims, sources, no])
  useEffect(() => { if (shown.length && !dlg.current!.open) dlg.current!.showModal() }, [shown])
  return (
    <Ctx.Provider value={book}>{children}
      <dialog ref={dlg} className="sheet" aria-label="Where this comes from" onClose={() => setShown([])} onClick={(e) => { if (e.target === dlg.current) dlg.current!.close() }}>
        <div className="sheet-in">
          <div className="sheet-head"><h2>Where this comes from</h2><button className="data" onClick={() => dlg.current!.close()}>Close</button></div>
          {shown.map((c) => { const q = claims[c], s = q && sources[q.source]; return s && (
            <figure key={c}>
              <blockquote>{q.quote}</blockquote>{q.note && <p className="small">{q.note}</p>}
              <figcaption className="data"><b>{s.title}</b>{[s.by, s.where, s.year].filter(Boolean).join(', ')}
                <span className="small">{LEVEL[q.level]}. {q.at}. {s.read === 'full text' ? 'We read the full paper.' : s.read === 'abstract' ? 'We could only read the abstract.' : s.type === 'journal' || s.type === 'review' ? 'We read the section quoted here.' : 'We read this page.'}{s.type === 'patent' ? ' A patent reports the maker’s own tests.' : ''}{s.retracted ? ' This paper has been retracted.' : ''}</span>
                <a href={s.url} target="_blank" rel="noreferrer">Open source {no.get(q.source)}</a></figcaption>
            </figure>) })}
        </div>
      </dialog>
    </Ctx.Provider>
  )
}

export function Cite({ of }: { of: string[] | undefined }) {
  const book = useContext(Ctx); if (!book || !of?.length) return null
  const n = [...new Set(of.map((c) => book.no.get(book.claims[c]?.source)).filter((x): x is number => !!x))].sort((a, b) => a - b); if (!n.length) return null
  return <button className="cite" aria-label={`Show source ${n.join(' and ')}`} onClick={() => book.open(of)}>{n.join(',')}</button>
}
