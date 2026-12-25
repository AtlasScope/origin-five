import plates from '../data/plates.json'
import { MOL_F, MOL_PRINT, MOL_V, PLATE, VERT } from './shader'

/** One hidden WebGL canvas prints every plate and molecule, then copies the result to an ordinary 2D canvas. */

type GL = WebGL2RenderingContext
type Program = { p: WebGLProgram; u: (n: string) => WebGLUniformLocation | null }
export type Maps = { name: string; w: number; h: number; wash: WebGLTexture; relief: WebGLTexture; line: WebGLTexture; cover: WebGLTexture; mask: WebGLTexture | null; bytes: number; used: number; /** Drawings that redraw from this plate. It stays in memory until they let go. */ holds: number }
export type PlateInfo = { w: number; h: number; tiles: number }
export const plateInfo = (name: string): PlateInfo => (plates as Record<string, PlateInfo>)[name] ?? { w: 1000, h: 1100, tiles: 4 }
export type Atom = { x: number; y: number; z: number; r: number; color: number }
export type Ball = { atoms: Atom[]; bonds: [number, number, number][]; radius: number }

export const LIGHT: [number, number] = [-0.58, 0.58]
const BUDGET = 96e6

function program(gl: GL, v: string, f: string): Program {
  const p = gl.createProgram()!
  for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]] as const) {
    const h = gl.createShader(t)!
    gl.shaderSource(h, s); gl.compileShader(h)
    if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(h) ?? 'shader failed')
    gl.attachShader(p, h)
  }
  gl.bindAttribLocation(p, 0, 'a'); gl.linkProgram(p)
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) ?? 'link failed')
  const at = new Map<string, WebGLUniformLocation | null>()
  return { p, u: (n) => { if (!at.has(n)) at.set(n, gl.getUniformLocation(p, n)); return at.get(n)! } }
}

export type PrintOptions = {
  /** Size on screen in CSS pixels. */
  w: number; h: number; dpr: number
  a: Maps; b?: Maps | null
  /** Where the blade stands (CSS px) and the direction that has been lifted away. */
  knife?: [x: number, y: number, nx: number, ny: number]
  light?: [number, number]; cell?: number; progress?: number
  tint?: [number, number, number, number]; ink?: number
}

export class Press {
  private static one: Press | null | undefined
  static get(): Press | null {
    if (Press.one === undefined) { try { Press.one = new Press() } catch { Press.one = null } }
    return Press.one
  }

  private canvas: OffscreenCanvas | HTMLCanvasElement
  private gl: GL
  private plate: Program; private mol: Program; private molPrint: Program
  private tri: WebGLVertexArrayObject; private quad: WebGLVertexArrayObject; private inst: WebGLBuffer
  private blank: WebGLTexture
  private store = new Map<string, Maps>(); private pending = new Map<string, Promise<Maps>>()
  private fbo: { f: WebGLFramebuffer; w: WebGLTexture; r: WebGLTexture; d: WebGLRenderbuffer; W: number; H: number } | null = null
  private tick = 0

  private constructor() {
    this.canvas = typeof OffscreenCanvas === 'undefined' ? document.createElement('canvas') : new OffscreenCanvas(16, 16)
    const gl = this.canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false }) as GL | null
    if (!gl) throw new Error('WebGL2 is not available')
    this.gl = gl
    this.canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); Press.one = undefined; dispatchEvent(new Event('press-restart')) })
    this.plate = program(gl, VERT, PLATE); this.mol = program(gl, MOL_V, MOL_F); this.molPrint = program(gl, VERT, MOL_PRINT)
    this.tri = gl.createVertexArray()!; gl.bindVertexArray(this.tri); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0)
    this.quad = gl.createVertexArray()!; gl.bindVertexArray(this.quad); gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer())
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0)
    this.inst = gl.createBuffer()!; gl.bindBuffer(gl.ARRAY_BUFFER, this.inst)
    for (const [i, n] of ['i0', 'i1', 'i2'].entries()) { const l = gl.getAttribLocation(this.mol.p, n); if (l < 0) continue; gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 4, gl.FLOAT, false, 48, i * 16); gl.vertexAttribDivisor(l, 1) }
    this.blank = this.tex(); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4))
  }

  private tex(mip = false) {
    const gl = this.gl, t = gl.createTexture()!
    gl.bindTexture(gl.TEXTURE_2D, t)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mip ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
    return t
  }

  private size(w: number, h: number) {
    if (this.canvas.width < w || this.canvas.height < h) { this.canvas.width = Math.max(this.canvas.width, w); this.canvas.height = Math.max(this.canvas.height, h) }
  }

  /** Load one packed plate. Small versions serve thumbnails. */
  maps(name: string, small = false): Promise<Maps> {
    const key = name + (small ? '.s' : ''), hit = this.store.get(key)
    if (hit) { hit.used = ++this.tick; return Promise.resolve(hit) }
    let p = this.pending.get(key)
    if (!p) { p = this.fetchMaps(key, name, small).finally(() => this.pending.delete(key)); this.pending.set(key, p) }
    return p
  }

  /** Load a plate and keep it until `drop` is called. Anything that redraws from saved maps must hold them, or it would print freed memory. */
  hold(name: string, small = false): { ready: Promise<Maps>; drop: () => void } {
    let held: Maps | null = null, gone = false
    return { ready: this.maps(name, small).then((m) => { if (!gone) { m.holds++; held = m } return m }), drop: () => { gone = true; if (held) { held.holds--; held = null } } }
  }

  private async fetchMaps(key: string, name: string, small: boolean): Promise<Maps> {
    const opt: ImageBitmapOptions = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' }
    const res = await fetch(`/plates/${key}.webp`)
    if (!res.ok) throw new Error(`plate ${key}: ${res.status}`)
    const sheet = await createImageBitmap(await res.blob(), opt), i = plateInfo(name)
    const w = small ? 380 : i.w, h = small ? Math.round((i.h * 380) / i.w) : i.h, H = sheet.height / i.tiles
    const tiles = await Promise.all(Array.from({ length: i.tiles }, (_, k) => createImageBitmap(sheet, 0, k * H, w, h, opt)))
    sheet.close(); const gl = this.gl
    const up = (b: ImageBitmap, gray: boolean) => {
      const t = this.tex(true)
      if (gray) gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, b); else gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, b)
      gl.generateMipmap(gl.TEXTURE_2D); b.close(); return t
    }
    const m: Maps = { name: key, w, h, wash: up(tiles[0], false), relief: up(tiles[1], false), line: up(tiles[2], true), cover: up(tiles[3], true), mask: tiles[4] ? up(tiles[4], true) : null, bytes: w * h * 13.4, used: ++this.tick, holds: 0 }
    this.store.set(key, m); this.evict(key); return m
  }

  private evict(keep: string) {
    let total = 0; for (const m of this.store.values()) total += m.bytes
    for (const m of [...this.store.values()].sort((a, b) => a.used - b.used)) {
      if (total <= BUDGET) break
      if (m.name === keep || m.holds > 0 || this.tick - m.used < 3) continue
      for (const t of [m.wash, m.relief, m.line, m.cover, m.mask]) if (t) this.gl.deleteTexture(t)
      this.store.delete(m.name); total -= m.bytes
    }
  }

  private bind(p: Program, list: [string, WebGLTexture][]) {
    const gl = this.gl
    list.forEach(([n, t], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1i(p.u(n), i) })
  }

  private copy(to: CanvasRenderingContext2D, W: number, H: number) {
    to.clearRect(0, 0, to.canvas.width, to.canvas.height); to.drawImage(this.canvas as CanvasImageSource, 0, this.canvas.height - H, W, H, 0, 0, W, H)
  }

  print(to: CanvasRenderingContext2D, o: PrintOptions) {
    const gl = this.gl, W = Math.round(o.w * o.dpr), H = Math.round(o.h * o.dpr), P = this.plate, b = o.b ?? o.a
    this.size(W, H); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.viewport(0, 0, W, H); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.useProgram(P.p)
    this.bind(P, [['aW', o.a.wash], ['aR', o.a.relief], ['aL', o.a.line], ['aA', o.a.cover], ['bW', b.wash], ['bR', b.relief], ['bL', b.line], ['bA', b.cover], ['uM', o.a.mask ?? this.blank]])
    gl.uniform2f(P.u('uS'), o.w, o.h); gl.uniform1f(P.u('uC'), o.cell ?? 1.75); gl.uniform1f(P.u('uD'), o.dpr); gl.uniform1f(P.u('uP'), o.progress ?? 1)
    gl.uniform1f(P.u('uTwo'), o.b && o.knife ? 1 : 0); gl.uniform4fv(P.u('uKnife'), o.knife ?? [0, 0, 1, 0]); gl.uniform2fv(P.u('uLight'), o.light ?? LIGHT)
    gl.uniform4fv(P.u('uTint'), o.tint ?? [0, 0, 0, 0]); gl.uniform1f(P.u('uInkK'), o.ink ?? 1)
    gl.bindVertexArray(this.tri); gl.drawArrays(gl.TRIANGLES, 0, 3); this.copy(to, W, H)
  }

  /** Engrave a molecule. `m` is a 3x3 rotation in column order; `zoom` is CSS px per angstrom. */
  molecule(to: CanvasRenderingContext2D, o: { w: number; h: number; dpr: number; ball: Ball; m: Float32Array; zoom: number; cell?: number; progress?: number }) {
    const gl = this.gl, W = Math.round(o.w * o.dpr), H = Math.round(o.h * o.dpr); this.size(W, H)
    if (!this.fbo || this.fbo.W !== W || this.fbo.H !== H) {
      if (this.fbo) { gl.deleteFramebuffer(this.fbo.f); gl.deleteTexture(this.fbo.w); gl.deleteTexture(this.fbo.r); gl.deleteRenderbuffer(this.fbo.d) }
      const mk = () => { const t = this.tex(); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, W, H, 0, gl.RGBA, gl.UNSIGNED_BYTE, null); return t }
      const f = gl.createFramebuffer()!, w = mk(), r = mk(), d = gl.createRenderbuffer()!
      gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, w, 0); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT1, gl.TEXTURE_2D, r, 0)
      gl.bindRenderbuffer(gl.RENDERBUFFER, d); gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, W, H); gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, d)
      this.fbo = { f, w, r, d, W, H }
    }
    const { atoms, bonds, radius } = o.ball, n = atoms.length + bonds.reduce((s, b) => s + Math.max(1, b[2]), 0), a = new Float32Array(n * 12); let k = 0
    const put = (p: Atom, q: Atom, rp: number, rq: number, dx = 0, dy = 0, dz = 0) => { a.set([p.x + dx, p.y + dy, p.z + dz, rp, q.x + dx, q.y + dy, q.z + dz, rq, p.color, q.color, 0, 0], k * 12); k++ }
    for (const p of atoms) put(p, p, p.r, p.r)
    for (const [i, j, order] of bonds) {
      const p = atoms[i], q = atoms[j]
      if (order < 2) { put(p, q, 0.105, 0.105); continue }
      // Double bonds: two rods set apart in the plane of a neighbor.
      const nb = bonds.find((b) => (b[0] === i || b[1] === i) && b[0] !== j && b[1] !== j) ?? bonds.find((b) => (b[0] === j || b[1] === j) && b[0] !== i && b[1] !== i)
      const c = nb ? atoms[nb[0] === i || nb[0] === j ? nb[1] : nb[0]] : { x: p.x + 0.3, y: p.y + 1, z: p.z + 0.2 }
      const ax = [q.x - p.x, q.y - p.y, q.z - p.z], L = Math.hypot(...ax), e = ax.map((t) => t / L), v = [c.x - p.x, c.y - p.y, c.z - p.z], d = v[0] * e[0] + v[1] * e[1] + v[2] * e[2]
      const s = v.map((t, m) => t - d * e[m]), sl = Math.hypot(...s) || 1, off = order === 2 ? 0.13 : 0.18
      for (let m = 0; m < order; m++) { const g = order === 2 ? (m ? off : -off) : (m - 1) * off; put(p, q, 0.075, 0.075, (s[0] / sl) * g, (s[1] / sl) * g, (s[2] / sl) * g) }
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo.f); gl.drawBuffers([gl.COLOR_ATTACHMENT0, gl.COLOR_ATTACHMENT1]); gl.viewport(0, 0, W, H); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST); gl.disable(gl.BLEND)
    gl.useProgram(this.mol.p); gl.uniformMatrix3fv(this.mol.u('uM'), false, o.m); gl.uniform2f(this.mol.u('uE'), o.w / 2, o.h / 2); gl.uniform1f(this.mol.u('uZ'), o.zoom); gl.uniform1f(this.mol.u('uFar'), radius * o.zoom * 1.15)
    gl.bindVertexArray(this.quad); gl.bindBuffer(gl.ARRAY_BUFFER, this.inst); gl.bufferData(gl.ARRAY_BUFFER, a, gl.DYNAMIC_DRAW); gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, k)
    const P = this.molPrint; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.DEPTH_TEST); gl.viewport(0, 0, W, H); gl.useProgram(P.p); this.bind(P, [['uW', this.fbo.w], ['uR', this.fbo.r]])
    gl.uniform2f(P.u('uS'), o.w, o.h); gl.uniform1f(P.u('uC'), o.cell ?? 1.6); gl.uniform1f(P.u('uD'), o.dpr); gl.uniform1f(P.u('uP'), o.progress ?? 1); gl.uniform1f(P.u('uN'), Math.max(0.5, Math.min(1, o.zoom / 22)))
    gl.bindVertexArray(this.tri); gl.drawArrays(gl.TRIANGLES, 0, 3); this.copy(to, W, H)
  }
}
