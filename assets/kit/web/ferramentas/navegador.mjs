// Abre o site num navegador real, com placa de video, para os testes e as fotos. Usado pelas outras ferramentas desta pasta.
// URL_BASE: endereco a testar (padrao: npm run dev). NAVEGADOR=webkit|firefox: outro motor (instale com PLAYWRIGHT_BROWSERS_PATH=$PWD/.navegadores npx playwright install webkit)
import { chromium, webkit, firefox, devices } from 'playwright'
import { platform } from 'node:os'
export const BASE = process.env.URL_BASE ?? 'http://localhost:5173/'
const GPU = platform() === 'darwin' ? ['--use-angle=metal'] : platform() === 'win32' ? ['--use-angle=d3d11'] : ['--use-angle=vulkan', '--enable-features=Vulkan']
/** @returns {{nav, pg, erros}} */
export async function abre({ movel = false, w = 1280, h = 760, url = '', escala = 1 } = {}) {
  const m = process.env.NAVEGADOR || 'chromium', nav = await (m === 'webkit' ? webkit.launch() : m === 'firefox' ? firefox.launch() : chromium.launch({ channel: 'chromium', args: [...GPU, '--enable-gpu', '--ignore-gpu-blocklist'] }))
  const ctx = await nav.newContext(movel ? { ...devices['iPhone 14'], defaultBrowserType: undefined } : { viewport: { width: w, height: h }, deviceScaleFactor: escala, acceptDownloads: true }), pg = await ctx.newPage(), erros = []
  pg.on('console', (q) => { if (q.type() === 'error') erros.push(q.text().slice(0, 700)) }); pg.on('pageerror', (e) => erros.push('exceção: ' + e.message + ' ' + (e.stack?.split('\n')[1] ?? ''))); pg.on('requestfailed', (r) => { if (!/ERR_ABORTED/.test(r.failure()?.errorText ?? '')) erros.push('falhou: ' + r.url()) })
  await pg.goto(BASE + url, { waitUntil: 'commit' }); return { nav, pg, erros }
}
/** espera o modelo carregar; com tudo = true, tambem todas as luzes e os reflexos */
export async function pronto(pg, tudo = true) {
  await pg.waitForFunction(() => window.__casa || (document.querySelector('#carga-erro') && !document.querySelector('#carga-erro').hidden), null, { timeout: 60000 }); if (!await pg.evaluate(() => !!window.__casa)) throw new Error('o site não abriu: ' + await pg.textContent('#carga-erro'))
  if (tudo) await assenta(pg)
}
export async function assenta(pg) { await pg.waitForFunction(() => __casa.pronto() && ['A0', 'A1', 'A2', 'A3', 'A4'].every((a) => __casa.luzes().includes('art' + a)), null, { timeout: 60000 }).catch(() => console.log('  aviso: reflexos ou luzes ainda carregando')) }
export const semUI = (pg) => pg.evaluate(() => { document.querySelector('#ui').classList.add('limpa'); document.querySelector('#legenda').style.display = 'none' })
