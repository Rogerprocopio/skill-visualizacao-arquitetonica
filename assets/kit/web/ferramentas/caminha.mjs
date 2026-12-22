// Confere a circulacao: simula o visitante (raio de 24 cm) saindo do ponto inicial e ve se chega a pe em cada ambiente, por portas e escadas.
// uso: node ferramentas/caminha.mjs   (depois de modelo/exportar.py, com ou sem luz). Falha = movel bloqueando passagem, vao estreito, escada sem piso ou degrau alto demais.
import { readFileSync } from 'node:fs'
const C = JSON.parse(readFileSync(new URL('../bruto/cena.json', import.meta.url))), OB = C.obstaculos.filter((o) => !o[6]), SU = C.superficies, R = .24, P = .12
const cel = (L, f) => { const m = new Map(); for (const q of L) { const [x0, y0, x1, y1] = f(q); for (let i = Math.floor(x0 - .3); i <= Math.floor(x1 + .3); i++) for (let j = Math.floor(y0 - .3); j <= Math.floor(y1 + .3); j++) { const k = i * 4096 + j; m.has(k) ? m.get(k).push(q) : m.set(k, [q]) } } return (x, y) => m.get(Math.floor(x) * 4096 + Math.floor(y)) ?? [] }
const obs = cel(OB, (b) => [b[0], b[1], b[3], b[4]]), sup = cel(SU, (s) => s)
const livre = (x, y, z) => { for (const b of obs(x, y)) { if (b[5] < z + .36 || b[2] > z + 1.75) continue; const dx = x - Math.min(Math.max(x, b[0]), b[3]), dy = y - Math.min(Math.max(y, b[1]), b[4]); if (dx * dx + dy * dy < (R - .012) ** 2) return false } return true }
const piso = (x, y, z) => { let m = -1e9; for (const s of sup(x, y)) { if (x < s[0] || x > s[2] || y < s[1] || y > s[3]) continue; const u = (x - s[0]) / (s[2] - s[0]), v = (y - s[1]) / (s[3] - s[1]), h = (s[4] * (1 - u) + s[5] * u) * (1 - v) + (s[7] * (1 - u) + s[6] * u) * v; if (h <= z + .5 && h > m) m = h } return m }
const ini = C.ambientes.find((a) => a.id === C.inicio), v0 = ini.vista, z0 = piso(v0[0], v0[1], ini.z + .1), visto = new Set(), fila = [[Math.round(v0[0] / P), Math.round(v0[1] / P), z0]], K = (i, j, z) => `${i},${j},${Math.round(z / .5)}`
const pend = new Map(C.ambientes.filter((a) => a.rects.length && a.vista).map((a) => [a.id, a])), fora = new Map(C.ambientes.filter((a) => a.pos).map((a) => [a.id, a])); visto.add(K(...fila[0])); let n = 0, longe = 1e6
while (fila.length && n < 9e5) {
  const [i, j, z] = fila[n++] ?? []; if (i === undefined) break; const x = i * P, y = j * P
  for (const [id, a] of pend) if (Math.abs(z - a.z) < .4 && a.rects.some((q) => x > q[0] && x < q[2] && y > q[1] && y < q[3])) { pend.delete(id); break }
  for (const [id, a] of fora) if (Math.hypot(x - a.pos[0], y - a.pos[1]) < 1.6 && Math.abs(z - a.pos[2]) < 2) fora.delete(id)
  if (!pend.size && !fora.size) break
  for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) { const X = (i + di) * P, Y = (j + dj) * P, h = piso(X, Y, z); if (h < -900 || z - h > 1.3 || !livre(X, Y, z) || !livre(X, Y, h)) continue; const k = K(i + di, j + dj, h); if (!visto.has(k)) { visto.add(k); fila.push([i + di, j + dj, h]) } }
}
console.log(`circulacao a partir de "${ini.nome}": ${visto.size} posicoes`)
for (const a of pend.values()) console.log('  FALHA nao se chega a pe em', a.id, `(${a.nome})`)
for (const a of fora.values()) console.log('  aviso: area externa fora do alcance a pe:', a.id)
console.log(pend.size ? pend.size + ' ambiente(s) sem acesso' : '  ok   todos os ambientes sao alcancaveis'); process.exit(pend.size ? 1 : 0)
