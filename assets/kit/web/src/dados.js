import * as THREE from 'three'
import { KTX2Loader } from 'three/addons/loaders/KTX2Loader.js'
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js'

/** Modelo (x, y para o fundo, z para cima) -> three (x, z, -y) */
export const v3 = (x, y, z) => new THREE.Vector3(x, z, -y)
const BASE = import.meta.env.BASE_URL, V = '?v=' + __V__

async function gz(url) {
  const r = await fetch(url); if (!r.ok) throw new Error(`${url}: ${r.status}`)
  let b = await r.arrayBuffer(); const u = new Uint8Array(b)
  if (u[0] !== 0x1f || u[1] !== 0x8b) return b
  if (typeof DecompressionStream !== 'undefined') return new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer()
  const { gunzipSync } = await import('three/addons/libs/fflate.module.js'); const o = gunzipSync(u); return o.buffer.slice(o.byteOffset, o.byteOffset + o.byteLength)
}

export async function carregaCena() {
  const [cena, bin, gr] = await Promise.all([fetch(BASE + 'dados/cena.json' + V).then((r) => r.json()), gz(BASE + 'dados/malhas.bin' + V), gz(BASE + 'dados/grama.bin' + V), MeshoptDecoder.ready])
  const D = MeshoptDecoder, le = (q, n, st) => { const o = new Uint8Array(n * st); D.decodeVertexBuffer(o, n, st, new Uint8Array(bin, q[0], q[1])); return o }
  for (const m of cena.malhas) {
    const g = new THREE.BufferGeometry(), nv = m.nv, p16 = new Uint16Array(le(m.p, nv, 8).buffer), P = new Float32Array(nv * 3), u16 = new Uint16Array(le(m.uv, nv, 4).buffer), T = new Float32Array(nv * 2)
    for (let i = 0; i < nv; i++) { for (let c = 0; c < 3; c++) P[i * 3 + c] = m.lp[0][c] + p16[i * 4 + c] / 65535 * m.lp[1][c]; for (let c = 0; c < 2; c++) T[i * 2 + c] = m.lu[0][c] + u16[i * 2 + c] / 65535 * m.lu[1][c] }
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(le(m.n, nv, 4).buffer), 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(T, 2))
    if (m.uv1) g.setAttribute('uv1', new THREE.BufferAttribute(new Uint16Array(le(m.uv1, nv, 4).buffer), 2, true))
    for (const [k, a] of [['e_dia', 'eDia'], ['e_tarde', 'eTarde'], ['e_art', 'eArt']]) if (m[k]) g.setAttribute(a, new THREE.BufferAttribute(le(m[k], nv, 4), 4, true))
    const n = m.nt * 3, ib = new Uint8Array(n * 4); D.decodeIndexBuffer(ib, n, 4, new Uint8Array(bin, m.i[0], m.i[1])); const i32 = new Uint32Array(ib.buffer)
    g.setIndex(new THREE.BufferAttribute(nv < 65536 ? new Uint16Array(i32) : i32, 1)); g.computeBoundingSphere(); g.computeBoundingBox(); m.geo = g
  }
  cena.gramaDados = new Uint16Array(gr); return cena
}

export class Texturas {
  constructor(renderer, leve) {
    this.gl = renderer; this.leve = leve; this.ktx = new KTX2Loader().detectSupport(renderer).setWorkerLimit(leve ? 2 : 3); this.cache = new Map(); this.aniso = Math.min(leve ? 4 : 8, renderer.capabilities.getMaxAnisotropy())
    const gl = renderer.getContext(), astc = renderer.extensions.get('WEBGL_compressed_texture_astc')
    if (renderer.extensions.has('EXT_texture_compression_bptc')) this.hdr = [22, THREE.RGB_BPTC_UNSIGNED_Format, THREE.HalfFloatType]
    else if (astc && astc.getSupportedProfiles && astc.getSupportedProfiles().includes('hdr')) this.hdr = [27, THREE.RGBA_ASTC_6x6_Format, THREE.HalfFloatType]
    else this.hdr = [26, THREE.RGBFormat, THREE.UnsignedInt5999Type]
    this.w = new Worker(BASE + 'basis/hdr-worker.js' + V); this.pend = new Map(); this.id = 0
    this.w.onmessage = ({ data: d }) => { const p = this.pend.get(d.id); this.pend.delete(d.id); d.erro ? p[1](new Error(d.erro)) : p[0](d) }
    this.w.onerror = (e) => { for (const p of this.pend.values()) p[1](new Error('worker hdr: ' + e.message)); this.pend.clear() }
  }
  cor(n, srgb = true) {
    if (!this.cache.has(n)) this.cache.set(n, this.ktx.loadAsync(`${BASE}tex/${n}.ktx2${V}`).then((t) => { t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = this.aniso; t.needsUpdate = true; return t }))
    return this.cache.get(n)
  }
  async luz(url, repete = false) {
    const d = await new Promise((ok, ko) => { const id = ++this.id; this.pend.set(id, [ok, ko]); this.w.postMessage({ id, url: new URL(BASE + url + V, location.href).href, fmt: this.hdr[0] }) })
    const [, f, tp] = this.hdr; let t
    if (tp === THREE.UnsignedInt5999Type) { t = new THREE.DataTexture(new Uint32Array(d.niveis[0].data.buffer), d.w, d.h, f, tp); t.internalFormat = 'RGB9_E5' } else t = new THREE.CompressedTexture(d.niveis, d.w, d.h, f, tp)
    t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.colorSpace = THREE.NoColorSpace; t.flipY = false; if (repete) t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true; return t
  }
}
