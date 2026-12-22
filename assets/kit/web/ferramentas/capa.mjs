// Gera public/capa.jpg (tela de abertura e miniatura do link). uso: node ferramentas/capa.mjs [vista=fachada_34] [hora=tarde] | node ferramentas/capa.mjs px,py,pz,ax,ay,az [hora] [fov] | node ferramentas/capa.mjs foto.png
// A abertura faz uma passagem suave da capa para o 3D: por isso ela sai do proprio modelo, e nao da imagem de IA (que promete um acabamento que o 3D nao tem).
import { execFileSync } from 'node:child_process'
import { copyFileSync, existsSync, readFileSync } from 'node:fs'
import { abre, pronto } from './navegador.mjs'
const [v = 'fachada_34', hora = 'tarde', f] = process.argv.slice(2), sai = 'public/capa.jpg', L = existsSync('../projeto/vistas.json') ? JSON.parse(readFileSync('../projeto/vistas.json')).vistas : []
const q = v.includes(',') ? { pos: v.split(',').slice(0, 3).map(Number), alvo: v.split(',').slice(3).map(Number), fov: +(f ?? 40) } : L.find((x) => x.id === v) ?? L[0]; if (!q) throw new Error('vista desconhecida: ' + v)
const { nav, pg, erros } = await abre({ w: 1920, h: 1080, url: `?direto&dpr#h=${hora}` }); await pronto(pg)
if (q.amb) { await pg.evaluate((id) => __casa.ir(id), q.amb); await pg.waitForTimeout(2000) }
await pg.evaluate(([q, f]) => { const k = __casa; document.querySelector('#ui').style.display = 'none'; k.nav.voo = null; k.nav.passo = () => { k.cam.position.set(q.pos[0], q.pos[2], -q.pos[1]); k.cam.lookAt(q.alvo[0], q.alvo[2], -q.alvo[1]) }; k.fixaFov(2 * Math.atan(Math.tan(f * Math.PI / 360) * 9 / 16) * 180 / Math.PI) }, [q, +(f ?? q.fov)])   // fov das vistas e horizontal
await pg.waitForTimeout(2500); await pg.screenshot({ path: sai, type: 'jpeg', quality: 84 }); await nav.close(); if (existsSync('dist')) copyFileSync(sai, 'dist/capa.jpg'); console.log('capa em', sai, erros.join(' '))
