// Confere o recorte de visibilidade: mesma camera com e sem recorte, em posicoes sorteadas de cada ambiente, tem de dar a mesma imagem.
// uso: node ferramentas/visao.mjs [posicoes=12] [pasta para salvar as diferencas]
import { mkdirSync, writeFileSync } from 'node:fs'
import { abre, pronto } from './navegador.mjs'
const [N = 12, sai] = process.argv.slice(2), { nav, pg, erros } = await abre({ w: 640, h: 400, url: '?direto' }); await pronto(pg); if (sai) mkdirSync(sai, { recursive: true })
if (!await pg.evaluate(() => !!__casa.cena.visao)) { console.log('sem recorte de visibilidade neste projeto: nada a conferir'); await nav.close(); process.exit() }
const ids = await pg.evaluate(() => __casa.cena.ambientes.filter((a) => a.rects.length && a.vista && __casa.cena.visao.ve[a.id]).map((a) => a.id)); let tot = 0, ruins = 0
for (const id of ids) {
  await pg.evaluate((id) => __casa.ir(id), id); await pg.waitForTimeout(1200)
  const r = await pg.evaluate(async ([id, N, sai]) => {
    const c = __casa, a = c.cena.ambientes.find((q) => q.id === id), g = c.gl.getContext(), w = g.drawingBufferWidth, h = g.drawingBufferHeight, A = new Uint8Array(w * h * 4), B = new Uint8Array(w * h * 4), R = []; let s = 7 + id.length * 31; const al = () => (s = (s * 16807) % 2147483647) / 2147483647
    const f = (m, P) => { c.cam.layers.mask = m; c.gl.info.reset(); c.pos.desenha(0); g.readPixels(0, 0, w, h, g.RGBA, g.UNSIGNED_BYTE, P); return c.gl.info.render.triangles }
    for (let k = 0, t = 0; k < N && t < 400; t++) {
      const q = a.rects[al() * a.rects.length | 0], x = q[0] + al() * (q[2] - q[0]), y = q[1] + al() * (q[3] - q[1]); if (!c.nav.livre(x, y, a.z)) continue
      const an = al() * 6.283; c.nav.pousa([x, y, a.z + 1.6, x + Math.cos(an), y + Math.sin(an), a.z + 1.6 + al() * .8 - .5]); await new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))); const m = c.cam.layers.mask, t1 = f(m, A), t0 = f(-1, B); let d = 0; for (let i = 0; i < A.length; i += 4) if (Math.abs(A[i] - B[i]) + Math.abs(A[i + 1] - B[i + 1]) + Math.abs(A[i + 2] - B[i + 2]) > 30) d++
      R.push({ d, t1, t0, p: [x, y, an].map((v) => +v.toFixed(2)), img: sai && d > 40 ? c.gl.domElement.toDataURL('image/jpeg') : 0 }); k++
    } return R }, [id, +N, !!sai])
  tot += r.length; const m = r.filter((q) => q.d > 40); ruins += m.length; const M = (k) => (r.reduce((s, q) => s + q[k], 0) / r.length / 1e3 | 0)
  console.log(id.padEnd(16), String(r.length).padStart(3), 'posições', String(M('t0')).padStart(5), '->', String(M('t1')).padStart(4), 'mil tri', m.length ? 'DIFERENTE ' + m.map((q) => q.d + '@' + q.p).join(' ') : 'igual'); m.forEach((q, i) => sai && q.img && writeFileSync(`${sai}/${id}_${i}.jpg`, Buffer.from(q.img.split(',')[1], 'base64')))
}
console.log(ruins ? `${ruins} de ${tot} posições com diferença` : `${tot} posições iguais`); if (erros.length) console.log('ERROS', erros.slice(0, 3).join(' | ')); await nav.close(); process.exit(ruins ? 1 : 0)
