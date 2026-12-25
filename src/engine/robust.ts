import { CRITERIA, type BriefId, type Entry, type Settings, type Weights } from './types.ts'
import { visible } from './rank.ts'

/** Small seeded generator, so the published numbers can be reproduced exactly. */
export function mulberry32(seed: number) {
  let a = seed >>> 0
  return () => { a = (a + 0x6d2b79f5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296 }
}

export type Robust = {
  id: string
  /** Share of all weightings that put this plant in the top five, and at the top. */
  top: number; first: number
  /** The average priorities of the weightings that put it in the top five: what you would have to believe. */
  central: Weights | null
}

/**
 * Count top-five finishes over many sets of priorities.
 * 'any' draws evenly from every possible mix of the seven weights.
 * 'near' moves each current weight up or down by as much as half.
 */
export function robustness(entries: Entry[], brief: BriefId, s: Settings, how: 'any' | 'near' = 'any', draws = 10000, seed = 5, places = 5): Robust[] {
  const list = entries.filter((e) => e.cells[brief] && e.gate[brief].state === 'open'), n = list.length, k = CRITERIA.length
  const P = new Float64Array(n * k), known = new Uint8Array(n * k)
  list.forEach((e, i) => visible(e.cells[brief]!, s.floor).forEach((c, j) => { P[i * k + j] = c.points ?? 0; known[i * k + j] = c.points === null ? 0 : 1 }))
  const rnd = mulberry32(seed), w = new Float64Array(k), score = new Float64Array(n), top = new Uint32Array(n), first = new Uint32Array(n), sum = new Float64Array(n * k)
  const best = new Int32Array(Math.min(places, n))
  for (let d = 0; d < draws; d++) {
    let t = 0
    for (let j = 0; j < k; j++) { w[j] = how === 'any' ? -Math.log(1 - rnd()) : s.weights[CRITERIA[j]] * (0.5 + rnd()); t += w[j] }
    if (t <= 0) { w.fill(1 / k); t = 1 } else for (let j = 0; j < k; j++) w[j] /= t
    for (let i = 0; i < n; i++) {
      let a = 0, b = 0
      for (let j = 0; j < k; j++) { a += w[j] * P[i * k + j]; b += known[i * k + j] ? w[j] : 0 }
      score[i] = s.unknown === 'aside' ? (b > 0 ? a / b : 0) : a
    }
    let m = 0
    for (let i = 0; i < n; i++) {
      let q = m
      while (q > 0 && score[i] > score[best[q - 1]] + 1e-12) q--
      if (q < best.length) { if (m < best.length) m++; for (let r = m - 1; r > q; r--) best[r] = best[r - 1]; best[q] = i }
    }
    for (let q = 0; q < m; q++) { const i = best[q]; top[i]++; for (let j = 0; j < k; j++) sum[i * k + j] += w[j] }
    if (m) first[best[0]]++
  }
  return list.map((e, i) => ({
    id: e.id, top: top[i] / draws, first: first[i] / draws,
    central: top[i] ? (Object.fromEntries(CRITERIA.map((c, j) => [c, sum[i * k + j] / top[i]])) as Weights) : null,
  }))
}

export type Pick = { id: string; brief: BriefId; top: number }

/** The Origin Five: best robust plant for each brief, then the next two pairs, one place per plant, no benchmarks. */
export function originFive(entries: Entry[], s: Settings, briefs: readonly BriefId[], places = 5): Pick[] {
  const bench = new Set(entries.filter((e) => e.benchmark).map((e) => e.id))
  const all = briefs.flatMap((brief) => robustness(entries, brief, s).filter((r) => !bench.has(r.id)).map((r) => ({ id: r.id, brief, top: r.top })))
    .sort((a, b) => b.top - a.top || a.id.localeCompare(b.id, 'en'))
  const out: Pick[] = [], used = new Set<string>(), need = new Set(briefs)
  for (const p of all) if (need.has(p.brief) && !used.has(p.id)) { out.push(p); used.add(p.id); need.delete(p.brief) }
  for (const p of all) if (out.length < places && !used.has(p.id)) { out.push(p); used.add(p.id) }
  return out.sort((a, b) => b.top - a.top || a.id.localeCompare(b.id, 'en'))
}
