import type { ReactNode } from 'react'
import { MAX_WEIGHT } from '../engine/types.ts'

/** One priority from 0 to 10. A native range input, so touch, keyboard and screen readers all work. The input speaks its own value. */
export function Slider({ label, hint, value, onChange, swatch, was }: { label: string; hint: string; value: number; onChange: (v: number) => void; swatch?: ReactNode; was: number }) {
  return (
    <label className="slider">
      <span className="slider-name">{swatch}{label}</span>
      <b className="data" aria-hidden="true">{value}</b>
      <span className="slider-track" style={{ '--v': value / MAX_WEIGHT, '--was': was / MAX_WEIGHT } as React.CSSProperties}>
        <input type="range" min={0} max={MAX_WEIGHT} step={1} value={value} onChange={(e) => onChange(+e.target.value)} aria-label={`${label}. ${hint}`} />
      </span>
    </label>
  )
}

export function Choice<T extends string>({ legend, value, options, onChange }: { legend: string; value: T; options: [T, string][]; onChange: (v: T) => void }) {
  return (
    <fieldset className="choice"><legend className="small">{legend}</legend>
      <div>{options.map(([v, name]) => <label key={v}><input type="radio" name={legend} checked={v === value} onChange={() => onChange(v)} /><span>{name}</span></label>)}</div>
    </fieldset>
  )
}
