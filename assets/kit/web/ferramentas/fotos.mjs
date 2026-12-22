// Fotografa o site por nome, para conferir de uma vez. uso: node ferramentas/fotos.mjs <pasta> [hora=dia|tarde|noite] [--movel] [--ui] [L=1000x600] nomes...
// nomes: ext, aerea, corte-<pavimento>, <ambiente>; sem nomes = todos. "tour" fotografa cada parada do tour.
import { mkdirSync } from 'node:fs'
import { abre, assenta, pronto, semUI } from './navegador.mjs'
const a = process.argv.slice(2), op = (k, d) => a.find((x) => x.startsWith(k + '='))?.slice(k.length + 1) ?? d, [w, h] = op('L', '1000x600').split('x').map(Number), [dir = '/tmp/fotos', ...nomes] = a.filter((x) => !x.startsWith('--') && !/^(hora|L)=/.test(x)), hora = op('hora', 'dia'), ui = a.includes('--ui'), movel = a.includes('--movel'); mkdirSync(dir, { recursive: true })
const { nav, pg, erros } = await abre({ movel, w, h, url: `?direto${nomes[0] === 'tour' ? '&rapido' : ''}${movel ? '&leve' : '&dpr'}#h=${hora}` }); await pronto(pg)
if (nomes[0] === 'tour') {
  const total = await pg.evaluate(() => { __casa.voz.ligada = false; __casa.acoes.modo('tour'); return __casa.cena.tour.length }); let ant = '', n = 0; const t0 = Date.now()
  while (n < total && Date.now() - t0 < total * 14000) { const t = await pg.evaluate(() => { const l = document.querySelector('#legenda'); return l.classList.contains('on') ? l.children[0].textContent + l.children[1].textContent : '' }); if (t && t !== ant) { ant = t; await pg.waitForTimeout(1200); await pg.screenshot({ path: `${dir}/tour_${String(n).padStart(2, '0')}.png` }); n++ } await pg.waitForTimeout(100) }
  console.log(n, 'de', total, 'paradas')
} else {
  if (!ui) await semUI(pg); const todos = await pg.evaluate(() => [...(__casa.cena.apto ? [] : ['ext']), 'aerea', ...__casa.cena.pavs.map((p) => 'corte-' + p.id), ...__casa.cena.ambientes.filter((q) => q.vista).map((q) => q.id)])
  for (const id of nomes.length ? nomes : todos) { if (!todos.includes(id)) { console.log('nome desconhecido:', id, '| existem:', todos.join(' ')); continue } await pg.evaluate((id) => id === 'ext' || id === 'aerea' ? __casa.acoes.modo(id) : id.startsWith('corte-') ? __casa.acoes.nivel(id.slice(6)) : __casa.ir(id), id); await pg.waitForTimeout(/^(ext|aerea|corte)/.test(id) ? 3000 : 1900); await assenta(pg); await pg.waitForTimeout(500); await pg.screenshot({ path: `${dir}/${hora}_${id}.png` }) }
}
console.log(erros.length ? 'ERROS: ' + erros.slice(0, 5).join(' | ') : 'sem erros'); await nav.close()
