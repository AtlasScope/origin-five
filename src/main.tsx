import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import { rank, briefs } from './engine'
import './style.css'
function App() {
  const [brief, set] = useState(0),
    [weight, adjust] = useState(80)
  const results = rank(brief, weight)
  return (
    <main>
      <header>
        <b>✳　Origin Five</b>
        <small>Botanical studies / 01</small>
      </header>
      <section>
        <small>Concept study · illustrative data</small>
        <h1>Which five make the cut?</h1>
        <p>
          Change the product or the priorities. These invented scores
          demonstrate the ranking method. They are not food research or
          recommendations.
        </p>
      </section>
      <nav>
        {briefs.map((name, i) => (
          <button aria-pressed={brief === i} key={name} onClick={() => set(i)}>
            {name}
          </button>
        ))}
      </nav>
      <article>
        <div className="flex justify-between">
          <b>Product fit {weight}%</b>
          <b>Supply {100 - weight}%</b>
        </div>
        <input
          aria-label="Product fit weight"
          type="range"
          value={weight}
          onChange={(e) => adjust(+e.target.value)}
        />
        {results.map((p, i) => (
          <details key={p.name}>
            <summary>
              <small>{i === 5 ? 'OUT' : '0' + (i + 1)}</small>
              <b>{p.name}</b>
              <span>{p.score.toFixed(1)}　+</span>
            </summary>
            <p>
              {p.part} · Product fit {p.fit[brief]} × {weight}% + supply{' '}
              {p.supply} × {100 - weight}% = {p.score.toFixed(1)}.
            </p>
          </details>
        ))}
      </article>
    </main>
  )
}
createRoot(document.getElementById('root')!).render(<App />)
