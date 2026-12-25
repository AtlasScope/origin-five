import { project, type Regions, type View } from './globe'

const RAD = Math.PI / 180, W = 1440, H = 720
let land: Promise<Uint8Array> | undefined
/** 1 where there is land, on a quarter-degree grid. */
export const loadLand = () => (land ??= (async () => {
  const b = await createImageBitmap(await (await fetch('/geo/coast.webp')).blob()), c = Object.assign(document.createElement('canvas'), { width: W, height: H }), x = c.getContext('2d', { willReadFrequently: true })!
  x.drawImage(b, 0, 0, W, H); const d = x.getImageData(0, 0, W, H).data, out = new Uint8Array(W * H); for (let i = 0; i < out.length; i++) out[i] = d[i * 4] > 127 ? 1 : 0
  return out
})())

/** The globe for browsers without WebGL: the sea is ruled lines and the land is bare paper. */
export function woodcut(c: CanvasRenderingContext2D, d: number, v: View, map: Uint8Array, range?: { regions: Regions; native: string[]; introduced: string[]; tint: string }) {
  const s = Math.sin(v.lat * RAD), k = Math.cos(v.lat * RAD)
  c.setTransform(d, 0, 0, d, 0, 0); c.clearRect(0, 0, c.canvas.width / d, c.canvas.height / d); c.save(); c.beginPath(); c.arc(v.x, v.y, v.r, 0, 7); c.clip()
  if (range) for (const [codes, alpha] of [[range.introduced, 0.22], [range.native, 0.62]] as const) {
    c.beginPath()
    for (const code of codes) for (const ring of range.regions[code]?.p ?? []) {
      let lon = 0, lat = 0, on = false
      for (let i = 0; i < ring.length; i += 2) { lon += ring[i]; lat += ring[i + 1]; const q = project(lat / 20, lon / 20, v); if (q.z < 0) continue; if (on) c.lineTo(q.x, q.y); else { c.moveTo(q.x, q.y); on = true } }
      if (on) c.closePath()
    }
    c.fillStyle = range.tint; c.globalAlpha = alpha; c.fill(); c.globalAlpha = 1
  }
  c.beginPath()
  for (let y = 1.5 - v.r; y < v.r; y += 3) {
    const half = Math.sqrt(v.r * v.r - y * y); let on = false
    for (let x = -half; x <= half; x += 1.25) {
      const X = x / v.r, Y = -y / v.r, Z = Math.sqrt(Math.max(0, 1 - X * X - Y * Y)), up = Y * k + Z * s, lat = Math.asin(Math.max(-1, Math.min(1, up))) / RAD, lon = v.lon + Math.atan2(X, Z * k - Y * s) / RAD
      const sea = !map[Math.min(H - 1, Math.floor((90 - lat) * 4)) * W + ((Math.floor((lon + 180) * 4) % W) + W) % W]
      if (sea !== on) { if (sea) c.moveTo(v.x + x, v.y + y); else c.lineTo(v.x + x, v.y + y); on = sea }
    }
    if (on) c.lineTo(v.x + half, v.y + y)
  }
  c.strokeStyle = '#211d1a'; c.lineWidth = 0.8; c.stroke(); c.restore(); c.beginPath(); c.arc(v.x, v.y, v.r, 0, 7); c.lineWidth = 1.5; c.stroke()
}
