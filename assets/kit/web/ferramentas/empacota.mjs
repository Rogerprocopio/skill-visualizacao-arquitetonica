// Comprime web/bruto (saida de modelo/exportar.py) em public/dados: malhas.bin (meshopt + gzip), grama.bin e cena.json
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { gzipSync } from 'node:zlib'
import { MeshoptEncoder as ME } from 'meshoptimizer'
await ME.ready
const R = new URL('../bruto/', import.meta.url), S = new URL('../public/dados/', import.meta.url); mkdirSync(S, { recursive: true })
const cena = JSON.parse(readFileSync(new URL('cena.json', R))), raw = readFileSync(new URL('malhas.bin', R)), ab = raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.length)
const saida = []; let pos = 0
const poe = (b) => { const o = pos; saida.push(b); pos += b.length; const f = (4 - pos % 4) % 4; if (f) { saida.push(new Uint8Array(f)); pos += f } return [o, b.length] }
const out = []
// posicoes numa grade comum (0,25 mm a 1 cm): vertices que coincidem no modelo continuam coincidindo, sem frestas entre malhas
const grade = ([lo, d]) => { const L = lo.map((v) => Math.floor(v / .01 + 1e-6) * .01); return [L, d.map((e, c) => { const x = lo[c] + e - L[c], st = [.00025, .0005, .001, .0025, .005, .01].find((q) => x <= q * 65535) ?? x / 65535; return st * 65535 })] }
for (const m of cena.malhas) {
  const nv = m.nv, F = (o, n) => new Float32Array(ab, o, nv * n), p = F(m.p, 3), n = F(m.n, 3), uv = F(m.uv, 2), uv1 = m.uv1 !== undefined ? F(m.uv1, 2) : null, idx = new Uint32Array(ab.slice(m.i, m.i + m.nt * 12))
  const [remap, unicos] = ME.reorderMesh(idx, true, true)
  const lim = (a, k) => { const lo = Array(k).fill(Infinity), hi = Array(k).fill(-Infinity); for (let i = 0; i < nv; i++) for (let c = 0; c < k; c++) { const v = a[i * k + c]; if (v < lo[c]) lo[c] = v; if (v > hi[c]) hi[c] = v } return [lo, lo.map((l, c) => Math.max(hi[c] - l, 1e-6))] }
  const q16 = (a, k, [lo, d]) => { const st = k === 3 ? 4 : k, r = new Uint16Array(unicos * st); for (let i = 0; i < nv; i++) { const j = remap[i]; if (j === 0xffffffff) continue; for (let c = 0; c < k; c++) r[j * st + c] = Math.round((a[i * k + c] - lo[c]) / d[c] * 65535) } return new Uint8Array(r.buffer) }
  const lp = grade(lim(p, 3)), lu = lim(uv, 2), nn = new Int8Array(unicos * 4)
  for (let i = 0; i < nv; i++) { const j = remap[i]; if (j === 0xffffffff) continue; for (let c = 0; c < 3; c++) nn[j * 4 + c] = Math.round(n[i * 3 + c] * 127) }
  const enc = (b, st) => poe(ME.encodeVertexBuffer(b, unicos, st))
  const d = { ...m, nv: unicos, lp, lu, p: enc(q16(p, 3, lp), 8), n: enc(new Uint8Array(nn.buffer), 4), uv: enc(q16(uv, 2, lu), 4), i: poe(ME.encodeIndexBuffer(new Uint8Array(idx.buffer), idx.length, 4)) }
  if (uv1) d.uv1 = enc(q16(uv1, 2, [[0, 0], [1, 1]]), 4)
  for (const k of ['e_dia', 'e_tarde', 'e_art']) if (m[k] !== undefined) { const a = new Uint8Array(ab, m[k], nv * 4), r = new Uint8Array(unicos * 4); for (let i = 0; i < nv; i++) { const j = remap[i]; if (j !== 0xffffffff) r.set(a.subarray(i * 4, i * 4 + 4), j * 4) } d[k] = enc(r, 4) }
  const arr = (x) => x.map((v) => +v.toFixed(5)); d.lp = lp.map(arr); d.lu = lu.map(arr); delete d.nome; out.push(d)
}
const bin = Buffer.concat(saida.map((b) => Buffer.from(b.buffer, b.byteOffset, b.byteLength))), gz = gzipSync(bin, { level: 9 })
writeFileSync(new URL('malhas.bin', S), gz)
// grama: 5 floats -> uint16 (posicao relativa) ; ordem ja embaralhada, permite usar so um prefixo em aparelhos modestos
const g = readFileSync(new URL('grama.f32', R)), gf = new Float32Array(g.buffer.slice(g.byteOffset, g.byteOffset + g.length)), N = gf.length / 5, lo = N ? [1e9, 1e9, 1e9] : [0, 0, 0], hi = N ? [-1e9, -1e9, -1e9] : [1, 1, 1]   // sem jardim: N = 0
for (let i = 0; i < N; i++) for (let c = 0; c < 3; c++) { lo[c] = Math.min(lo[c], gf[i * 5 + c]); hi[c] = Math.max(hi[c], gf[i * 5 + c]) }
const gq = new Uint16Array(N * 5); for (let i = 0; i < N; i++) { for (let c = 0; c < 3; c++) gq[i * 5 + c] = (gf[i * 5 + c] - lo[c]) / Math.max(hi[c] - lo[c], 1e-6) * 65535; for (let c = 3; c < 5; c++) gq[i * 5 + c] = gf[i * 5 + c] * 65535 }
const gg = gzipSync(Buffer.from(gq.buffer), { level: 9 }); writeFileSync(new URL('grama.bin', S), gg)
for (const k in cena.materiais) delete cena.materiais[k].src
const js = JSON.stringify({ ...cena, malhas: out, grama: { n: N, lo, hi } }); writeFileSync(new URL('cena.json', S), js)
console.log(`malhas ${(raw.length / 1e6).toFixed(1)} -> ${(bin.length / 1e6).toFixed(1)} -> ${(gz.length / 1e6).toFixed(2)} MB; grama ${(gg.length / 1e3).toFixed(0)} kB; json ${(js.length / 1e3).toFixed(0)} kB`)
