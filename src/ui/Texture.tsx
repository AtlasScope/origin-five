import { CRITERIA, type CriterionId } from '../engine/types.ts'

/**
 * Seven engraver's tones instead of seven colors. Solid and ruled lines belong to the product,
 * dots to the body, slanted lines to the business. Darker always means first in its group.
 */
export function Textures() {
  const line = (id: string, gap: number, w: number, rot = 0) => <pattern id={`tx-${id}`} width={gap} height={gap} patternUnits="userSpaceOnUse" patternTransform={`rotate(${rot})`}><rect width={gap} height={gap} className="tx-bg" /><rect width={gap} height={w} className="tx-ink" /></pattern>
  const dots = (id: string, gap: number, r: number) => <pattern id={`tx-${id}`} width={gap} height={gap} patternUnits="userSpaceOnUse"><rect width={gap} height={gap} className="tx-bg" /><circle cx={gap / 4} cy={gap / 4} r={r} className="tx-ink" /><circle cx={(3 * gap) / 4} cy={(3 * gap) / 4} r={r} className="tx-ink" /></pattern>
  return (
    <svg width="0" height="0" className="textures" aria-hidden="true"><defs>
      <pattern id="tx-function" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" className="tx-ink" /></pattern>
      {line('stability', 2.5, 1.45)}{line('handling', 3.5, 0.8)}
      {dots('delivery', 3.6, 0.86)}{dots('human', 4.6, 0.62)}
      {line('supply', 3, 1.35, -45)}{line('open', 4.4, 0.7, -45)}
    </defs></svg>
  )
}
export const Swatch = ({ id, w = 22, h = 14 }: { id: CriterionId; w?: number; h?: number }) => <svg className="swatch" width={w} height={h} aria-hidden="true"><rect x="0.5" y="0.5" width={w - 1} height={h - 1} fill={`url(#tx-${id})`} className="tx-edge" /></svg>

/** A score as a printed bar out of 100. Each stretch is one criterion's share of the points. */
export function Bar({ parts, h = 14 }: { parts: { id: CriterionId; share: number }[]; h?: number }) {
  let x = 0
  return (
    <svg className="bar" width="100%" height={h} aria-hidden="true">
      {CRITERIA.map((id) => { const s = parts.find((q) => q.id === id)!.share, at = x; x += s; return s > 0 && <rect key={id} x={`${at}%`} y="0.5" width={`${s}%`} height={h - 1} fill={`url(#tx-${id})`} className="tx-edge" /> })}
    </svg>
  )
}
