import { lazy, StrictMode, Suspense } from 'react'
import { createRoot } from 'react-dom/client'
import './app.css'
import './pages/atlas.css'
import './pages/ranking.css'
import './pages/exhibit.css'
import './pages/draft.css'
import './pages/pilot.css'
import './pages/method.css'
import { Catch, Plain } from './ui/Catch'
import { Shell } from './ui/Shell'
import { Atlas } from './pages/Atlas'
import type { BriefId } from './engine/types.ts'
import { useRoute } from './router'
import { remember } from './ui/place'

const load = { plant: () => import('./pages/Exhibit'), ranking: () => import('./pages/Ranking'), draft: () => import('./pages/Draft'), pilot: () => import('./pages/Pilot'), method: () => import('./pages/Method') }
const ExhibitPage = lazy(() => load.plant().then((m) => ({ default: m.ExhibitPage }))), Ranking = lazy(() => load.ranking().then((m) => ({ default: m.Ranking })))
const Draft = lazy(() => load.draft().then((m) => ({ default: m.Draft }))), Pilot = lazy(() => load.pilot().then((m) => ({ default: m.Pilot }))), Method = lazy(() => load.method().then((m) => ({ default: m.Method })))
// The other rooms are small. Fetch them once the first one has settled, so moving between rooms never waits.
addEventListener('load', () => setTimeout(() => Object.values(load).forEach((f) => void f().catch(() => {})), 2500))

function Page() {
  const { path } = useRoute()
  switch (path[0]) {
    case undefined: return <Atlas />
    case 'plant': return <ExhibitPage key={path[1]} id={path[1] ?? ''} />
    case 'ranking': return <Ranking />
    case 'draft': return <Draft />
    case 'pilot': return <Pilot key={path.join()} brief={path[1] as BriefId} id={path[2] ?? ''} />
    case 'method': return <Method />
    default: return <Plain title="Nothing hangs here"><p><a href="#/">Back to the atlas</a></p></Plain>
  }
}
/** One room at a time. A room that breaks leaves the rest of the museum open. */
function Room() {
  const { key } = useRoute()
  return <Catch at={key}><Suspense fallback={<div className="wait" />}><Page /></Suspense></Catch>
}
remember()
createRoot(document.getElementById('root')!).render(<StrictMode><Shell><Room /></Shell></StrictMode>)
