import { DOT_F, DOT_V, GLOBE, RELIEF, VERT } from './shader'

export type View = { lon: number; lat: number; r: number; x: number; y: number }
export type Region = { n: string; c: [number, number]; a: number; p: number[][] }
export type Regions = Record<string, Region>
export type Cell = [lat: number, lon: number, count: number, year: number]

const RAD = Math.PI / 180

/** Where a place falls on screen, and how far round the globe it is (z > 0 faces us). */
export function project(lat: number, lon: number, v: View) {
  const p = lat * RAD, d = (lon - v.lon) * RAD, c = Math.cos(v.lat * RAD), s = Math.sin(v.lat * RAD)
  const x = Math.cos(p) * Math.sin(d), y1 = Math.sin(p), z1 = Math.cos(p) * Math.cos(d)
  return { x: v.x + v.r * x, y: v.y - v.r * (y1 * c - z1 * s), z: y1 * s + z1 * c }
}

function program(gl: WebGL2RenderingContext, v: string, f: string) {
  const p = gl.createProgram()!
  for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]] as const) {
    const h = gl.createShader(t)!
    gl.shaderSource(h, s); gl.compileShader(h)
    if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(h) ?? 'shader')
    gl.attachShader(p, h)
  }
  gl.linkProgram(p)
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) ?? 'link')
  const cache = new Map<string, WebGLUniformLocation | null>()
  return { p, u: (n: string) => { if (!cache.has(n)) cache.set(n, gl.getUniformLocation(p, n)); return cache.get(n)! } }
}

const bitmap = async (url: string) =>
  createImageBitmap(await (await fetch(url)).blob(), { premultiplyAlpha: 'none', colorSpaceConversion: 'none' })

export class GlobeGL {
  readonly gl: WebGL2RenderingContext
  private globe; private dots
  private tri: WebGLVertexArrayObject; private dotVao: WebGLVertexArrayObject; private dotBuf: WebGLBuffer; private dotN = 0
  private rel: WebGLTexture | null = null; private coast: WebGLTexture | null = null; private range: WebGLTexture
  private sheet: OffscreenCanvas | HTMLCanvasElement
  tint: [number, number, number] = [0.3, 0.3, 0.3]
  ready = false

  constructor(readonly canvas: HTMLCanvasElement) {
    const gl = canvas.getContext('webgl2', { alpha: true, premultipliedAlpha: true, antialias: false, powerPreference: 'high-performance' })
    if (!gl) throw new Error('WebGL2 is not available')
    this.gl = gl
    this.globe = program(gl, VERT, GLOBE); this.dots = program(gl, DOT_V, DOT_F)
    this.tri = gl.createVertexArray()!; gl.bindVertexArray(this.tri)
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW)
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0)
    this.dotVao = gl.createVertexArray()!; gl.bindVertexArray(this.dotVao)
    this.dotBuf = gl.createBuffer()!; gl.bindBuffer(gl.ARRAY_BUFFER, this.dotBuf)
    gl.enableVertexAttribArray(0); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0)
    this.range = this.texture(true)
    this.sheet = typeof OffscreenCanvas === 'undefined' ? Object.assign(document.createElement('canvas'), { width: 2048, height: 1024 }) : new OffscreenCanvas(2048, 1024)
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(4))
  }

  private texture(wrap: boolean) {
    const gl = this.gl, t = gl.createTexture()!
    gl.bindTexture(gl.TEXTURE_2D, t)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR)
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap ? gl.REPEAT : gl.CLAMP_TO_EDGE); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
    return t
  }

  async load(base = '/geo/') {
    const gl = this.gl
    const [coast, height] = await Promise.all([bitmap(base + 'coast.webp'), bitmap(base + 'height.webp')])
    this.coast = this.texture(true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, coast)
    gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR)
    const h = this.texture(true); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, gl.RED, gl.UNSIGNED_BYTE, height)
    this.rel = this.texture(true); const [w, hh] = [2048, 1024]
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, w, hh, 0, gl.RGBA, gl.UNSIGNED_BYTE, null)
    const fb = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.rel, 0)
    const p = program(gl, VERT, RELIEF); gl.useProgram(p.p); gl.disable(gl.BLEND); gl.viewport(0, 0, w, hh)
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, h); gl.uniform1i(p.u('uH'), 0); gl.uniform2f(p.u('uT'), 1 / w, 1 / hh)
    gl.bindVertexArray(this.tri); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(fb); gl.deleteTexture(h); gl.deleteProgram(p.p)
    // The framebuffer is bottom-up and image textures are top-down, so the pass wrote rows flipped to match.
    gl.bindTexture(gl.TEXTURE_2D, this.rel); gl.generateMipmap(gl.TEXTURE_2D); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR)
    coast.close(); height.close(); this.ready = true
  }

  /** Paint native regions into red and introduced regions into green. */
  setRange(regions: Regions, native: string[], introduced: string[]) {
    const s = this.sheet, c = s.getContext('2d') as CanvasRenderingContext2D
    c.globalCompositeOperation = 'source-over'; c.fillStyle = '#000'; c.fillRect(0, 0, s.width, s.height); c.globalCompositeOperation = 'lighter'
    const kx = s.width / 360, ky = s.height / 180
    const paint = (codes: string[], fill: string) => {
      c.beginPath()
      for (const k of codes) for (const ring of regions[k]?.p ?? []) {
        let x = 0, y = 0
        for (let i = 0; i < ring.length; i += 2) {
          x += ring[i]; y += ring[i + 1]
          const X = (x / 20 + 180) * kx, Y = (90 - y / 20) * ky
          i ? c.lineTo(X, Y) : c.moveTo(X, Y)
        }
        c.closePath()
      }
      c.fillStyle = fill; c.fill('nonzero'); c.strokeStyle = fill; c.lineWidth = 2.4; c.lineJoin = 'round'; c.stroke()
    }
    paint(introduced, '#0f0'); paint(native, '#f00')
    const gl = this.gl; gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, this.range)
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, s as TexImageSource)
  }

  setDots(cells: Cell[]) {
    const a = new Float32Array(cells.length * 3)
    cells.forEach(([lat, lon, n], i) => { a[i * 3] = lat; a[i * 3 + 1] = lon; a[i * 3 + 2] = Math.min(3, Math.log2(n + 1) / 2) })
    const gl = this.gl; gl.bindBuffer(gl.ARRAY_BUFFER, this.dotBuf); gl.bufferData(gl.ARRAY_BUFFER, a, gl.STATIC_DRAW); this.dotN = cells.length
  }

  draw(v: View, o: { dpr: number; range: number; dots: number; cell?: number }) {
    if (!this.ready) return
    const gl = this.gl, { width: W, height: H } = this.canvas
    gl.viewport(0, 0, W, H); gl.disable(gl.BLEND); gl.useProgram(this.globe.p); const u = this.globe.u
    gl.uniform2f(u('uRes'), W, H); gl.uniform2f(u('uC'), v.x, v.y); gl.uniform2f(u('uLL'), v.lon * RAD, v.lat * RAD)
    gl.uniform1f(u('uDpr'), o.dpr); gl.uniform1f(u('uR'), v.r); gl.uniform1f(u('uOn'), o.range)
    gl.uniform1f(u('uCell'), o.cell ?? Math.max(0.16, Math.round((2.05 * 57.3 / v.r) * 20) / 20))
    gl.uniform3fv(u('uTint'), this.tint); gl.uniform3f(u('uInk'), 0.13, 0.115, 0.1)
    ;[[this.coast, 'uCoast'], [this.rel, 'uRel'], [this.range, 'uRange']].forEach(([t, name], i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, t as WebGLTexture); gl.uniform1i(u(name as string), i) })
    gl.bindVertexArray(this.tri); gl.drawArrays(gl.TRIANGLES, 0, 3)
    if (o.dots > 0 && this.dotN) {
      gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA); gl.useProgram(this.dots.p); const d = this.dots.u
      gl.uniform2f(d('uRes'), W, H); gl.uniform2f(d('uC'), v.x, v.y); gl.uniform2f(d('uLL'), v.lon * RAD, v.lat * RAD); gl.uniform1f(d('uDpr'), o.dpr); gl.uniform1f(d('uR'), v.r)
      gl.uniform1f(d('uSize'), Math.min(2.3, 1 + v.r / 420)); gl.uniform1f(d('uOn'), o.dots); gl.uniform3f(d('uInk'), 0.13, 0.115, 0.1)
      gl.bindVertexArray(this.dotVao); gl.drawArrays(gl.POINTS, 0, this.dotN)
    }
  }
}
