// Gera a narracao do tour a partir de projeto/apresentacao.json (campo "fala" de cada parada). So refaz o que mudou: cada caractere novo pode custar credito.
// uso: node ferramentas/narra.mjs [--ver] [--provedor elevenlabs|composio|say|arquivos] [--locucao]
//   --ver        mostra o que seria gerado e quantos caracteres, sem gastar nada
//   --locucao    grava tambem o texto "locucao" numa fala separada (gasta de novo). Sem isso, a versao completa e montada emendando as falas do tour, de graca
// Provedores:  elevenlabs = API direta (variavel ELEVENLABS_API_KEY)   composio = conta conectada no Composio (composio link elevenlabs)
//              say = voz do macOS, so para rascunho                    arquivos = audios feitos em qualquer outro lugar, em web/narracao/<id>.mp3|wav
// Voz: apresentacao.json > "voz": {"provedor", "id", "nome", "modelo", "ajustes", "plano": "gratuito"|"pago", "credito"}
import { execFileSync } from 'node:child_process'
import { createHash } from 'node:crypto'
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, rmSync, unlinkSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
process.chdir(fileURLToPath(new URL('..', import.meta.url)))
const arg = process.argv.slice(2), AP = JSON.parse(readFileSync('../projeto/apresentacao.json')), VZ = { provedor: 'elevenlabs', id: 'nPczCjzI2devNBz1zQrb', nome: 'Brian', modelo: 'eleven_v4', ajustes: { stability: .55, similarity_boost: .8, style: 0, use_speaker_boost: true }, plano: 'gratuito', ...AP.voz }
const prov = arg.includes('--provedor') ? arg[arg.indexOf('--provedor') + 1] : VZ.provedor, DIR = 'public/voz', MAN = 'src/narracao.json', velho = existsSync(MAN) ? JSON.parse(readFileSync(MAN)) : { falas: {} }; mkdirSync(DIR, { recursive: true })
if (prov === 'say') { VZ.id = AP.voz?.voz_mac ?? 'Luciana'; VZ.nome = VZ.id }

/** duracao em segundos, lida do proprio arquivo (MP3, WAV ou M4A) */
export function duracao(b) {
  if (b.toString('latin1', 0, 4) === 'RIFF') { let p = 12, bps = 0; while (p + 8 <= b.length) { const id = b.toString('latin1', p, p + 4), n = b.readUInt32LE(p + 4); if (id === 'fmt ') bps = b.readUInt32LE(p + 16); if (id === 'data') return Math.min(n, b.length - p - 8) / bps; p += 8 + n + (n & 1) } }
  const mv = b.indexOf('mvhd'); if (b.toString('latin1', 4, 8) === 'ftyp' && mv > 0) return b[mv + 4] ? Number(b.readBigUInt64BE(mv + 28)) / b.readUInt32BE(mv + 24) : b.readUInt32BE(mv + 20) / b.readUInt32BE(mv + 16)
  return quadros(b).reduce((s, q) => s + 1152 / q.sr, 0)
}
function quadros(b) {
  const BR = [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320], SR = [44100, 48000, 32000], out = []; let p = b.toString('latin1', 0, 3) === 'ID3' ? 10 + ((b[6] << 21) | (b[7] << 14) | (b[8] << 7) | b[9]) : 0
  while (p + 4 < b.length) { if (b[p] !== 0xff || (b[p + 1] & 0xfe) !== 0xfa) { p++; continue } const br = BR[b[p + 2] >> 4], sr = SR[(b[p + 2] >> 2) & 3]; if (!br || !sr) { p++; continue } const n = Math.floor(144000 * br / sr) + ((b[p + 2] >> 1) & 1); if (p + n <= b.length) out.push({ p, n, sr, h: b.subarray(p, p + 4) }); p += n }
  return out.filter((q, i) => i || !/Xing|Info|LAME/.test(b.toString('latin1', q.p, q.p + Math.min(q.n, 200))))
}
/** emenda as falas com uma pausa, sem recodificar */
function emenda(L, pausa = .9) {
  if (L[0].toString('latin1', 0, 4) === 'RIFF') { const d = L.map((b) => { let p = 12; while (b.toString('latin1', p, p + 4) !== 'data') p += 8 + b.readUInt32LE(p + 4); return [b.subarray(0, p + 8), b.subarray(p + 8)] }), bps = L[0].readUInt32LE(L[0].indexOf('fmt ') + 16), sil = Buffer.alloc(Math.round(bps * pausa / 4) * 4), c = Buffer.concat(d.flatMap(([, x], i) => i ? [sil, x] : [x])), h = Buffer.from(d[0][0]); h.writeUInt32LE(c.length, h.length - 4); h.writeUInt32LE(h.length + c.length - 8, 4); return Buffer.concat([h, c]) }
  return Buffer.concat(L.flatMap((b, i) => { const Q = quadros(b), q = Q[0], n = Q.find((x) => !((x.h[2] >> 1) & 1)) ?? q, mudo = Buffer.alloc(n.n); n.h.copy(mudo, 0); mudo[1] |= 1; mudo[2] &= 0xfd; const s = Buffer.concat(Array(Math.round(pausa * q.sr / 1152)).fill(mudo)), c = Buffer.concat(Q.map((x) => b.subarray(x.p, x.p + x.n))); return i ? [s, c] : [c] }))
}
const FAZ = {
  async elevenlabs(f) {
    const k = process.env.ELEVENLABS_API_KEY; if (!k) throw new Error('defina a variavel ELEVENLABS_API_KEY (ou use --provedor composio, say ou arquivos)')
    const r = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${VZ.id}?output_format=mp3_44100_128`, { method: 'POST', headers: { 'xi-api-key': k, 'content-type': 'application/json' }, body: JSON.stringify({ text: f.texto, model_id: VZ.modelo, voice_settings: VZ.ajustes, seed: 11 + (f.tentativa ?? 0) }) }); if (!r.ok) throw new Error(`${f.id}: ElevenLabs ${r.status} ${(await r.text()).slice(0, 300)}${r.status === 402 ? ' (no plano gratuito so funcionam as vozes prontas, nao as da biblioteca)' : ''}`); return Buffer.from(await r.arrayBuffer())
  },
  async composio(f) {
    const d = { voice_id: VZ.id, model_id: VZ.modelo, text: f.texto, output_format: 'mp3_44100_128', voice_settings: VZ.ajustes, seed: 11 + (f.tentativa ?? 0) }; let j = JSON.parse(execFileSync('composio', ['execute', 'ELEVENLABS_TEXT_TO_SPEECH', '-d', JSON.stringify(d)], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], maxBuffer: 1 << 26 })); if (j.outputFilePath) j = JSON.parse(readFileSync(j.outputFilePath)); if (!j.successful) throw new Error(`${f.id}: ${JSON.stringify(j.error)}`)
    const r = await fetch(j.data.file.s3url ?? j.data.file.uri ?? j.data.file); if (!r.ok) throw new Error(`${f.id}: download ${r.status}`); return Buffer.from(await r.arrayBuffer())
  },
  async say(f) { const t = `${DIR}/_tmp.wav`; execFileSync('say', ['-v', VZ.id, '-o', t, '--data-format=LEI16@22050', f.texto]); const b = readFileSync(t); unlinkSync(t); return b },
  async arquivos(f) { const a = readdirSync('narracao').find((x) => x.replace(/\.\w+$/, '') === f.id && /\.(mp3|wav|m4a)$/i.test(x)); if (!a) throw new Error(`falta web/narracao/${f.id}.mp3 (ou .wav)`); return readFileSync('narracao/' + a) },
}
if (!FAZ[prov]) throw new Error('provedor desconhecido: ' + prov)
const ext = (b) => b.toString('latin1', 0, 4) === 'RIFF' ? 'wav' : b.toString('latin1', 4, 8) === 'ftyp' ? 'm4a' : 'mp3'
const falas = (AP.tour ?? []).filter((t) => t.fala).map((t) => ({ id: t.id, texto: t.fala, tentativa: t.tentativa })); if (arg.includes('--locucao') && AP.locucao) falas.push({ id: '_locucao', texto: AP.locucao }); if (!falas.length) throw new Error('nenhuma parada do tour tem "fala" em projeto/apresentacao.json')
const cred = VZ.credito ?? (prov === 'say' ? 'Narração provisória' : prov !== 'arquivos' && VZ.plano !== 'pago' ? 'Narração: elevenlabs.io' : ''), novo = { provedor: prov, voz: VZ.nome, rascunho: prov === 'say', ...(cred ? { credito: cred, creditos: [cred + '.'], credito_no_titulo: /elevenlabs/.test(cred) } : {}), falas: {} }; let car = 0, n = 0
for (const f of falas) {
  const orig = prov === 'arquivos' ? createHash('sha1').update(existsSync('narracao') ? await FAZ.arquivos(f).catch((e) => e.message) : 'nada').digest('hex') : [VZ.id, VZ.modelo, VZ.ajustes], h = createHash('sha1').update(JSON.stringify([prov === 'composio' ? 'elevenlabs' : prov, orig, f.texto, f.tentativa ?? 0])).digest('hex').slice(0, 8), v = velho.falas[f.id]
  if (v?.h === h && existsSync(`${DIR}/${v.a}`)) { novo.falas[f.id] = v; continue }
  car += f.texto.length; n++; if (arg.includes('--ver')) { console.log('falta', f.id.padEnd(16), f.texto.length, 'caracteres'); continue }
  const b = await FAZ[prov](f), a = `${f.id.replace(/^_/, '')}-${h}.${ext(b)}`, s = duracao(b); if (!(s > .5)) throw new Error(`${f.id}: audio vazio ou em formato desconhecido`); writeFileSync(`${DIR}/${a}`, b); novo.falas[f.id] = { a, s: +s.toFixed(2), h }; console.log(f.id.padEnd(16), s.toFixed(1), 's'); const pal = f.texto.split(/\s+/).length / s; if (pal > 4.2 || pal < 1.2) console.log('   aviso: ritmo estranho, ouca esta fala')
  writeFileSync(MAN, JSON.stringify({ ...novo, falas: { ...velho.falas, ...novo.falas } }, null, 1))      // grava a cada fala: uma queda no meio nao perde o que ja foi pago
}
if (arg.includes('--ver')) { console.log(`${car} caracteres a gerar em ${prov}, voz ${VZ.nome}`); process.exit() }
const uso = new Set(Object.values(novo.falas).map((f) => f.a)); for (const a of readdirSync(DIR)) if (!uso.has(a)) unlinkSync(`${DIR}/${a}`)
// versao completa para baixar e transcricao com tempos
const L = falas.filter((f) => f.id !== '_locucao'), bs = L.map((f) => readFileSync(`${DIR}/${novo.falas[f.id].a}`)), tipos = new Set(bs.map(ext)), OUT = '../narracao'; rmSync(OUT, { recursive: true, force: true }); mkdirSync(OUT)
if (novo.falas._locucao) { const q = novo.falas._locucao; copyFileSync(`${DIR}/${q.a}`, `${OUT}/narracao-completa.${q.a.split('.').pop()}`); unlinkSync(`${DIR}/${q.a}`); delete novo.falas._locucao }
else if (tipos.size === 1 && !tipos.has('m4a')) { const c = emenda(bs), e = [...tipos][0]; writeFileSync(`${OUT}/narracao-completa.${e}`, c); const hms = (s) => new Date(s * 1e3).toISOString().slice(11, 23).replace('.', ','); let t = 0; writeFileSync(`${OUT}/narracao-completa.srt`, L.map((f, i) => { const s = novo.falas[f.id].s, r = `${i + 1}\n${hms(t)} --> ${hms(t + s)}\n${f.texto}\n`; t += s + .9; return r }).join('\n')) }
else console.log('formatos misturados ou M4A: a versao completa nao foi emendada; use --locucao ou MP3')
L.forEach((f, i) => copyFileSync(`${DIR}/${novo.falas[f.id].a}`, `${OUT}/${String(i + 1).padStart(2, '0')}-${f.id}.${ext(bs[i])}`)); writeFileSync(`${OUT}/roteiro.txt`, L.map((f) => `[${f.id}]\n${f.texto}\n`).join('\n')); writeFileSync(MAN, JSON.stringify(novo, null, 1) + '\n')
console.log(`${L.length} falas, ${Object.values(novo.falas).reduce((s, f) => s + f.s, 0).toFixed(0)} s; ${n} geradas agora (${car} caracteres) em ${prov}${novo.rascunho ? '. RASCUNHO: a voz do macOS nao serve para publicar' : ''}`)
