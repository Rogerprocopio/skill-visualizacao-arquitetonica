import { readFileSync } from 'node:fs'
import { defineConfig } from 'vite'
const le = (f) => { try { return JSON.parse(readFileSync(new URL(f, import.meta.url))) } catch { return {} } }
const esc = (t) => String(t ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
/** troca {{nome}}, {{resumo}}... do index.html pelos textos de src/apresentacao.json (gerado por modelo/exportar.py) */
const textos = { name: 'textos', transformIndexHtml: { order: 'pre', handler(html) { const a = le('src/apresentacao.json'), n = le('src/narracao.json'), T = { ...a, titulo: `${a.nome} — ${a.sobre}${n.credito_no_titulo ? ` (${n.credito})` : ''}` }; return html.replace(/\{\{(\w+)\}\}/g, (_, k) => esc(T[k])) } } }
export default defineConfig({
  plugins: [textos],
  define: { __V__: JSON.stringify(Date.now().toString(36)) },   // muda a cada publicacao: os dados podem ficar em cache por muito tempo
  build: { chunkSizeWarningLimit: 900, target: 'es2022' },
})
