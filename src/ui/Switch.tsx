import { useId } from 'react'
import { BRIEFS, type BriefId } from '../engine/types.ts'
import { BRIEF } from '../data/index.ts'

/** The product switch. Three radio buttons, so arrow keys and screen readers work as expected. */
export function Switch({ value, onChange, label = 'Product', className = '' }: { value: BriefId; onChange: (b: BriefId) => void; label?: string; className?: string }) {
  const name = useId()
  return (
    <fieldset className={`switchset ${className}`}>
      <legend className="vh">{label}</legend>
      <div className="switch">
        {BRIEFS.map((b) => (
          <label key={b}><input type="radio" name={name} checked={value === b} onChange={() => onChange(b)} />{BRIEF[b].name}</label>
        ))}
      </div>
    </fieldset>
  )
}
