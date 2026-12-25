/** Color math for pigments. Hue comes from published photographs and meter readings; depth is chosen for the screen. */
export type Lab = [L: number, a: number, b: number]
export const hue = ([, a, b]: Lab) => ((Math.atan2(b, a) * 180) / Math.PI + 360) % 360
export const chroma = ([, a, b]: Lab) => Math.hypot(a, b)

const f = (t: number) => (t > 6 / 29 ? t ** 3 : 3 * (6 / 29) ** 2 * (t - 4 / 29))
function linear(L: number, C: number, h: number) {
  const a = C * Math.cos((h * Math.PI) / 180), b = C * Math.sin((h * Math.PI) / 180), fy = (L + 16) / 116
  const X = 0.95047 * f(fy + a / 500), Y = f(fy), Z = 1.08883 * f(fy - b / 200)
  return [3.2404542 * X - 1.5371385 * Y - 0.4985314 * Z, -0.969266 * X + 1.8760108 * Y + 0.041556 * Z, 0.0556434 * X - 0.2040259 * Y + 1.0572252 * Z]
}
/** CIELAB lightness, chroma and hue to sRGB (D65). Chroma is reduced, never hue, when a screen cannot show the color. */
export function lch(L: number, C: number, h: number): string {
  let c = C, v = linear(L, c, h)
  while (c > 0 && v.some((x) => x < -0.0005 || x > 1.0005)) { c -= 0.5; v = linear(L, c, h) }
  return '#' + v.map((x) => { const y = Math.max(0, Math.min(1, x)); return Math.round(255 * (y <= 0.0031308 ? 12.92 * y : 1.055 * y ** (1 / 2.4) - 0.055)).toString(16).padStart(2, '0') }).join('')
}

/** An sRGB hex color back to CIELAB (D65). */
export function toLab(hex: string): Lab {
  const [r, g, b] = [1, 3, 5].map((i) => { const v = parseInt(hex.slice(i, i + 2), 16) / 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4 })
  const k = (v: number) => (v > (6 / 29) ** 3 ? Math.cbrt(v) : v / (3 * (6 / 29) ** 2) + 4 / 29)
  const x = k((0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047), y = k(0.2126729 * r + 0.7151522 * g + 0.072175 * b), z = k((0.0193339 * r + 0.119192 * g + 0.9503041 * b) / 1.08883)
  return [116 * y - 16, 500 * (x - y), 200 * (y - z)]
}

/** One real sample: the acidity it was made at and the color it had. */
export type Reading = { pH: number; hex: string }
export type At<T> = { hue: number; measured: T | null; from: T; to: T; outside: boolean }
/** The hue at a pH. `measured` is set only on a real sample; everything else is a straight line drawn between two of them. */
export function hueAt<T extends Reading>(points: T[], pH: number, near = 0.004): At<T> {
  const of = (x: T) => hue(toLab(x.hex)), p = [...points].sort((x, y) => x.pH - y.pH), hit = p.reduce<T | null>((m, x) => (Math.abs(x.pH - pH) <= near && (!m || Math.abs(x.pH - pH) < Math.abs(m.pH - pH)) ? x : m), null)
  if (hit) return { hue: of(hit), measured: hit, from: hit, to: hit, outside: false }
  const first = p[0], last = p[p.length - 1]
  if (pH < first.pH) return { hue: of(first), measured: null, from: first, to: first, outside: true }
  if (pH > last.pH) return { hue: of(last), measured: null, from: last, to: last, outside: true }
  const i = p.findIndex((x) => x.pH > pH), a = p[i - 1], b = p[i], h = of(a), turn = ((of(b) - h + 540) % 360) - 180
  return { hue: (h + turn * ((pH - a.pH) / (b.pH - a.pH)) + 360) % 360, measured: null, from: a, to: b, outside: false }
}
/** Everyday names for the hues this pigment passes through. The names are ours. */
export function hueWord(h: number) {
  const names: [number, string][] = [[45, 'Red'], [105, 'Yellow'], [210, 'Green'], [225, 'Teal'], [299, 'Blue'], [316, 'Violet'], [328, 'Purple'], [352, 'Pink'], [361, 'Red']]
  return names.find(([top]) => h < top)![1]
}
