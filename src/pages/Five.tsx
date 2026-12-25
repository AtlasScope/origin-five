import { BRIEF, FIVE, SUMMARY, type Finalist } from '../data/index.ts'
import { BY_ID } from '../data/roster.ts'
import { href } from '../router'
import { Drink } from '../press/Drink'
import { Plate } from '../press/Plate'
import { lower, num } from '../ui/num'
import './five.css'

const IN = { sparkling: 'in a sparkling drink', smoothie: 'in a smoothie', snack: 'in a dry snack' }

/** The result of the whole exercise: five plants, each beside the product it earned its place in. */
export function Five() {
  if (!FIVE.length) return null
  return (
    <section className="origin" aria-labelledby="origin">
      <header className="wrap"><h2 id="origin">The Origin Five</h2>
        <p>The rule was fixed before the first plant record was written. We drew 10,000 sets of priorities and counted which plants kept reaching the top five. Each product gets its steadiest plant first. <a href={href('method')}>How it works</a></p></header>
      <ol className="origin-list">{FIVE.map((f) => <One key={f.id} f={f} />)}</ol>
    </section>
  )
}

function One({ f }: { f: Finalist }) {
  const p = BY_ID[f.id], u = SUMMARY[f.id].use[f.brief]!, name = p.name
  return (
    <li className="origin-one">
      <a className="origin-see" href={href(`plant/${f.id}`)} aria-label={`Open the exhibit for ${name}`}>
        <span className="origin-plant"><Plate id={f.id} alt={`Engraving of ${name}`} /></span>
        <span className="origin-made"><Drink brief={f.brief} hex={f.look?.hex ?? p.tint} depth={0.82} alt={`${BRIEF[f.brief].name}${f.look ? `, ${f.look.word.toLowerCase()}` : ''}`} /></span>
      </a>
      <div className="origin-say">
        <h3>{name}</h3>
        <p className="origin-in">{IN[f.brief]}, for {lower(u.job)}</p>
        <p className="origin-top"><span className="origin-bar" aria-hidden="true"><i style={{ width: `${f.top * 100}%` }} /></span><span className="data">Top five under {Math.round(f.top * 100)}% of all priorities{u.amount !== null ? `, at ${num(u.amount)} g a serving` : ''}</span></p>
        <p className="origin-but"><b>The case against.</b> {f.objection}</p>
        <a className="data origin-go" href={href(`pilot/${f.brief}/${f.id}`)}>Read the pilot brief</a>
      </div>
    </li>
  )
}
