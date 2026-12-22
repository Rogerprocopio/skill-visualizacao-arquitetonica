import '@fontsource-variable/manrope'
import '@fontsource/cormorant-garamond/latin-500.css'
import './estilo.css'
import * as THREE from 'three'
import { Reflector } from 'three/addons/objects/Reflector.js'
import { carregaCena, Texturas, v3 } from './dados.js'
import { U, LM, zonaU, criaMaterial, comDissolucao, REFLEXO } from './materiais.js'
import { Ceu } from './ceu.js'
import { criaGrama, criaHorizonte } from './vegetacao.js'
import { Sondas } from './sondas.js'
import { Pos } from './pos.js'
import { Navegacao } from './camera.js'
import { UI } from './ui.js'
import { PARADAS } from './tour.js'
import { Voz } from './voz.js'

const $ = (s) => document.querySelector(s), par = new URLSearchParams(location.hash.slice(1)), qs = new URLSearchParams(location.search)
const leve = qs.has('leve') || (matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 1100) || (navigator.deviceMemory ?? 8) < 4
const lerp = THREE.MathUtils.lerp, clamp = THREE.MathUtils.clamp, espera = (ms) => new Promise((r) => setTimeout(r, ms)), rad = Math.PI / 180
THREE.ColorManagement.enabled = true

// ------------------------------------------------------------------ renderizador
let gl
try { gl = new THREE.WebGLRenderer({ canvas: $('#tela'), antialias: false, powerPreference: 'high-performance', stencil: false, alpha: false }) } catch { falha('Este navegador não conseguiu iniciar gráficos 3D (WebGL 2). Tente atualizar o navegador ou ativar a aceleração gráfica.'); throw new Error('sem webgl2') }
gl.outputColorSpace = THREE.LinearSRGBColorSpace; gl.toneMapping = THREE.NoToneMapping; gl.info.autoReset = false
const cenaT = new THREE.Scene(), cam = new THREE.PerspectiveCamera(42, 1, .1, 1100); cam.rotation.order = 'YXZ'
const pos = new Pos(gl, cenaT, cam), tx = new Texturas(gl, leve)
function falha(t) { const e = $('#carga-erro'); e.textContent = t; e.hidden = false; $('#entrar').hidden = true }

// ------------------------------------------------------------------ estado
const E = { modo: 'ext', nivel: null, hora: ['dia', 'tarde', 'noite'].includes(par.get('h')) ? par.get('h') : 'dia', luzes: true, muro: false, medir: false, tour: false, zona: 'ext_f', amb: null }
const PESOS = { dia: (l) => [1, 0, l ? .6 : 0, 0], tarde: (l) => [0, 1, l ? .8 : 0, 0], noite: (l) => [0, 0, l ? 1 : 0, .012] }
const NEB = { dia: [.60, .72, .86], tarde: [.31, .225, .215], noite: [.0045, .0065, .0125] }
const ALVO = { dia: { int: .47, ext: .67 }, tarde: { int: .43, ext: .55 }, noite: { int: .40, ext: .26 } }
let cena, Z = {}, camadas = {}, sondas, ceu, nav, ui, grama, anel, pronta = false, tr = null, saltaExpo = true
const portas = {}, reflexos = [], cortes = {}, GRUPO = {}, EXTERNAS = new Set(), COBERTAS = new Set(), PAVS = []
/** pavimento em que uma cota z (pes de quem anda) esta */
const pavDe = (z) => { let p = PAVS[0]; for (const q of PAVS) if (z > q.z - .9) p = q; return p }

// ------------------------------------------------------------------ carga
const passos = { n: 0, t: 1 }; const anda = (k = 1) => { passos.n += k; $('#carga-barra').style.width = Math.min(100, passos.n / passos.t * 100) + '%' }
const conta = (p) => { passos.t++; return p.then((v) => { anda(); return v }) }
const cargas = {}   // luz por horario/atlas
function luz(modo, a) { const k = modo + a; return cargas[k] ??= tx.luz(`lm/${modo}_${a}${leve ? '_m' : ''}.ktx2`).then((t) => { LM[a][modo].value = t }) }
function ceuDe(modo) { return modo === 'noite' ? Promise.resolve() : cargas['ceu' + modo] ??= tx.luz(`lm/ceu_${modo}${leve ? '_m' : ''}.ktx2`, true).then((t) => ceu.textura(modo, t)) }
const horaPronta = (h, at = ['A0', 'A1', 'A2', 'A3', 'A4']) => Promise.all([...(h === 'noite' ? ['art', 'dia'] : [h, 'art']).flatMap((m) => at.map((a) => luz(m, a))), ceuDe(h)])

async function inicia() {
  passos.t = 6; cena = await carregaCena(); anda(4)
  PAVS.push(...cena.pavs); E.nivel = PAVS.at(-1).id; for (const k of cena.externas) EXTERNAS.add(k); for (const k of cena.cobertas) COBERTAS.add(k)
  for (const k of [...PAVS.map((p) => p.id), 'cob', 'ext', 'muro']) { camadas[k] = { some: { value: 0 }, alvo: 0, itens: [] }; cortes[k] = [] }
  for (const [k, s] of Object.entries(cena.sondas)) Z[k] = zonaU(s)
  for (const g of cena.grupos) for (const k of g) GRUPO[k] = g
  U.agua.value = cena.agua; const cm = Object.fromEntries(Object.entries(camadas).map(([k, c]) => [k, c.some])), mats = new Map(), protos = {}
  for (const [k, q] of Object.entries(cena.portas)) { const g = new THREE.Group(), p = q.tipo === 'giro' ? v3(q.h[0], q.h[1], 0) : v3(0, 0, 0); g.position.copy(p); g.userData = { p0: p.clone(), v: 0, q, c: q.camada ?? null }; cenaT.add(g); portas[k] = g }
  const cria = (lista) => { for (const m of lista) {
    if (m.tipo === 'R') { espelho(m); continue }
    const z = Z[m.zona] ?? Z.ext_t, ch = [m.tipo, m.mat, m.zona, m.atlas, m.camada].join('|'); let M = mats.get(ch); if (!M) { M = criaMaterial(m, m.mat, cena.materiais[m.mat], z, tx, cm); mats.set(ch, M) }
    if (m.tipo === 'I') { (protos[m.anim] ??= []).push([m.geo, M]); continue }
    const o = new THREE.Mesh(m.geo, M); o.name = m.mat; o.userData = { tipo: m.tipo, zona: m.zona, mat: M, camada: m.camada }; o.layers.set(NIVEL[m.zona] ?? 0); const g = portas[m.anim]; if (g) { m.geo.translate(-g.userData.p0.x, -g.userData.p0.y, -g.userData.p0.z); m.geo.computeBoundingSphere(); g.add(o) } else { o.matrixAutoUpdate = false; cenaT.add(o) }
    if (m.tipo === 'X') { o.visible = false; cortes[m.camada].push(o) } else camadas[m.camada].itens.push(o)
    if (M.userData.tinta) { const t = new THREE.Mesh(m.geo, M.userData.tinta); t.userData = { ...o.userData, mat: M.userData.tinta }; t.layers.mask = o.layers.mask; t.renderOrder = -1; t.matrixAutoUpdate = false; cenaT.add(t); camadas[m.camada].itens.push(t) }
  } return Promise.all([...mats.values()].map((M) => M.userData.carga).filter(Boolean)) }
  const fora = (m) => EXTERNAS.has(m.zona), ext = cena.malhas.filter(fora), dentro = cena.malhas.filter((m) => !fora(m))
  ceu = new Ceu(cena); cenaT.add(ceu.obj); const inter = ['int', 'corte'].includes(vistaInicial().modo)
  preparaVisao(); const base = conta(cria(ext)), [hz, extras] = criaHorizonte(cena.horizonte); cenaT.add(hz)
  const inst = [...cena.instancias, ...extras], [cx0, cy0] = centro(); for (const [n, L] of Object.entries(protos)) { for (let st = 0; st < 6; st++) { const q = inst.filter((i) => i.p === n && Math.floor((Math.atan2(i.pos[1] - cy0, i.pos[0] - cx0) / 6.2832 + .5) * 5.999) === st); if (q.length) for (const [g, M] of L) { const o = new THREE.InstancedMesh(g, M, q.length), mt = new THREE.Matrix4(); q.forEach((i, k) => { const s = i.e; mt.makeRotationY(k * 2.4 + 1).scale(new THREE.Vector3(s, s, s)).setPosition(v3(...i.pos)); o.setMatrixAt(k, mt) }); o.userData = { tipo: 'I' }; o.name = n; o.computeBoundingSphere(); if (cena.visao) o.layers.set(30); cenaT.add(o) } } }
  grama = criaGrama(cena, leve ? .45 : 1); cenaT.add(grama); if (cena.visao) grama.traverse((o) => o.layers.set(29))
  const atl = inter ? ['A0', 'A1', 'A2', 'A3', 'A4'] : ['A2', 'A3', 'A0'], ess = [conta(base), ...(E.hora === 'noite' ? ['art', 'dia'] : [E.hora, 'art']).flatMap((m) => atl.map((a) => conta(luz(m, a)))), conta(ceuDe(E.hora))]
  const int = cria(dentro); if (inter) ess.push(conta(int)); cargas.int = int; luzAtras()
  nav = new Navegacao(cam, gl.domElement, cena); sondas = new Sondas(gl, cenaT, Z, cena, leve ? 64 : 128); sondas.antes = preparaSonda; sondas.cam.layers.enableAll(); for (const c of sondas.cam.children) c.layers.enableAll(); anel = criaAnel(); sondas.ocultar = [grama, anel, ...reflexos.map((r) => r.vivo)]
  ui = new UI($('#ui'), cena, acoes); ligaEventos(); W.set(...PESOS[E.hora](true)); ceu.u.noite.value = E.hora === 'noite' ? 1 : 0; tamanho(); await Promise.all(ess)
  const v = vistaInicial(); preparaPesos(); await poe(v, true); aplicaPesos(1); exposicao(1)
  gl.setRenderTarget(pos.rt); await gl.compileAsync(cenaT, cam); gl.setRenderTarget(null); anda()
  U.semEnv.value = 1; sondas.pede(['ext_f', 'ext_t', E.zona]); while (sondas.passo()); U.semEnv.value = 0; sondas.pede(ordemSondas())
  $('#carga-txt').textContent = 'Entrar'; $('#entrar').disabled = false; $('#entrar-tour').hidden = false; pronta = true; relogio = performance.now(); requestAnimationFrame(quadro)
  window.__casa = { raio, voz, filme: () => filme, fixaFov: (f) => { fov = f; tamanho.fixo = 1 }, E, U, Z, nav, cam, sondas, cena, pos, gl, cenaT, camadas, ir, acoes, foto, pronto: () => sondas.fila.length === 0, luzes: () => Object.keys(cargas) }
  if (qs.has('direto')) entra()
  try { await horaPronta(E.hora); await int; await gl.compileAsync(cenaT, cam); sondas.pede(ordemSondas()); for (const h of ['tarde', 'noite', 'dia']) await horaPronta(h) } catch (e) { console.warn(e); for (const k of Object.keys(cargas)) if (k !== 'int') cargas[k].catch(() => delete cargas[k]); ui.dica('Parte do imóvel não terminou de carregar. Verifique a conexão.') }
}
const centro = () => [(cena.lote[0] + cena.lote[2]) / 2, (cena.lote[1] + cena.lote[3]) / 2]
function vistaInicial() { const v = par.get('v'); if (v === 'aerea') return { modo: 'aerea' }; if (v?.startsWith('corte-') && camadas[v.slice(6)]) return { modo: 'corte', nivel: v.slice(6) }; const a = v && cena.ambientes.find((q) => q.id === v && q.vista); return a ? { modo: 'int', amb: a } : { modo: 'ext' } }

// ------------------------------------------------------------------ o que cada ambiente enxerga (modelo/visivel.py)
const NIVEL = {}, VE = {}
function preparaVisao() { const V = cena.visao; if (!V) return; V.zonas.forEach((z, i) => { NIVEL[z] = i + 1 }); for (const [k, v] of Object.entries(V.ve)) VE[k] = (v.z.reduce((m, z) => m | 1 << NIVEL[z], 1) | (v.arvores ? 1 << 30 : 0) | (v.grama ? 1 << 29 : 0)) >>> 0 }
/** Desenha so o que se enxerga dos ambientes ao alcance de um passo; fora da casa, em voo ou na duvida, desenha tudo. */
function olhaVisao() {
  let m = 0; const x = cam.position.x, y = -cam.position.z, z = cam.position.y
  if (cena.visao && E.modo === 'int' && !nav.voo) for (const a of cena.ambientes) if (z > a.z + .3 && z < Math.max(a.forro ?? 0, a.z + 2.4) + .3 && a.rects.some((q) => x > q[0] - .5 && x < q[2] + .5 && y > q[1] - .5 && y < q[3] + .5)) m |= VE[a.id] ?? -1
  cam.layers.mask = (m || -1) | 0; grama.userData.perto(cam.position)
}
// ------------------------------------------------------------------ espelhos
function espelho(m) {
  const g = m.geo, p = new THREE.Vector3(), n = new THREE.Vector3().fromBufferAttribute(g.attributes.normal, 0).normalize(); g.boundingBox.getCenter(p); const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), n), inv = new THREE.Matrix4().compose(p, q, new THREE.Vector3(1, 1, 1)).invert(), geo = new THREE.BufferGeometry().setAttribute('position', g.attributes.position.clone()).setIndex(g.index); geo.applyMatrix4(inv); geo.computeBoundingSphere(); geo.computeBoundingBox()
  const vivo = new Reflector(geo, { textureWidth: leve ? 512 : 1024, textureHeight: leve ? 512 : 1024, clipBias: .002, multisample: leve ? 0 : 4, shader: { name: 'espelho', uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null } }, vertexShader: 'uniform mat4 textureMatrix; varying vec4 vU; void main(){ vU = textureMatrix*vec4(position, 1.); gl_Position = projectionMatrix*modelViewMatrix*vec4(position, 1.); }', fragmentShader: 'uniform sampler2D tDiffuse; varying vec4 vU; void main(){ gl_FragColor = vec4(texture2DProj(tDiffuse, vU).rgb*vec3(.90, .93, .92), 1.); }' } }); vivo.position.copy(p); vivo.quaternion.copy(q)
  const z = Z[m.zona], par = new THREE.Mesh(g, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: { ...z, semEnv: U.semEnv, envForca: U.envForca, expo: U.expo }, vertexShader: 'out vec3 vP; out vec3 vN; void main(){ vP = position; vN = normal; gl_Position = projectionMatrix*viewMatrix*vec4(position, 1.); }', fragmentShader: `precision highp float; in vec3 vP; in vec3 vN; uniform float expo; uniform float ganho; out vec4 saida;\n${REFLEXO}\nvoid main(){ saida = vec4(semEnv > .5 ? vec3(.02) : min(ambiente(vP, reflect(normalize(vP-cameraPosition), normalize(vN)), 0.)*expo*ganho*.9, vec3(40.)), 1.); }` }))
  vivo.visible = false; cenaT.add(vivo, par); reflexos.push({ vivo, par, zona: m.zona, camada: m.camada, p, n })
}
/** separa a luz que fica logo atras de cada espelho, para ela nao aparecer dentro do proprio reflexo */
function luzAtras() { for (const r of reflexos) { const novos = []; for (const o of camadas[r.camada].itens) if (o.userData.tipo === 'E' && o.userData.zona === r.zona) { const P = o.geometry.attributes.position, I = o.geometry.index.array, a = [], b = [], c = new THREE.Vector3(); for (let i = 0; i < I.length; i += 3) { c.set(0, 0, 0); for (let k = 0; k < 3; k++) c.add(new THREE.Vector3().fromBufferAttribute(P, I[i + k])); const h = c.divideScalar(3).sub(r.p).dot(r.n); (h < .004 && h > -.09 ? a : b).push(I[i], I[i + 1], I[i + 2]) } if (!a.length) continue; const g = o.geometry.clone(); g.setIndex(a); o.geometry = o.geometry.clone(); o.geometry.setIndex(b); const n = new THREE.Mesh(g, o.material); n.userData = { ...o.userData }; n.matrixAutoUpdate = false; cenaT.add(n); novos.push(n) }
  camadas[r.camada].itens.push(...novos); const orig = r.vivo.onBeforeRender; r.vivo.onBeforeRender = (...q) => { r.vivo.getReflectionCamera(q[2]).layers.mask = q[2].layers.mask & ~(1 << 29); const v = novos.map((n) => n.visible); for (const n of novos) n.visible = false; orig.apply(r.vivo, q); novos.forEach((n, i) => { n.visible = v[i] }) } } }
function atualizaEspelhos() { for (const r of reflexos) { const on = E.modo === 'int' && !camadas[r.camada].oculta && cam.position.distanceTo(r.p) < 4.2 && cam.position.clone().sub(r.p).dot(r.n) > 0 && Math.abs(cam.position.y - r.p.y) < 1.8; r.vivo.visible = on; r.par.visible = !on && !camadas[r.camada].oculta } }

// ------------------------------------------------------------------ luz, exposicao e tom
const W = U.peso.value, W0 = new THREE.Vector4(), W1 = new THREE.Vector4(), neb0 = new THREE.Color(), neb1 = new THREE.Color(), ALV = { int: .8, ext: .6 }, ALV0 = {}, ALV1 = {}, wb = new THREE.Vector3(1, 1, 1)
const eref1 = (z) => { const e = cena.expo[z] ?? { dia: .5, tarde: .3, art: .02 }; return (e.dia ?? 0) * (W.x + W.w * .62) + (e.tarde ?? 0) * W.y + (e.art ?? 0) * W.z }
const eref = (z) => { const g = GRUPO[z]; if (!g) return eref1(z); let s = 0; for (const k of g) s += eref1(k); return s / g.length }
const eExt = () => .55 * eref1('ext_f') + .45 * eref1('ext_t')
let lnE = 0, lnX = 0, hAnt = null
function aplicaPesos(k) { W.lerpVectors(W0, W1, k); U.neblina.value.lerpColors(neb0, neb1, k); for (const c of ['int', 'ext']) ALV[c] = lerp(ALV0[c], ALV1[c], k); ceu.u.noite.value = lerp(tr?.n0 ?? 0, tr?.n1 ?? (E.hora === 'noite' ? 1 : 0), k) }
function preparaPesos() { W0.copy(W); W1.set(...PESOS[E.hora](E.luzes)); neb0.copy(U.neblina.value); neb1.setRGB(...NEB[E.hora], THREE.LinearSRGBColorSpace); for (const c of ['int', 'ext']) { ALV0[c] = ALV[c]; ALV1[c] = ALVO[E.hora][c] } const s = cena.sol[E.hora === 'tarde' ? 'tarde' : 'dia'], c = Math.cos(s.el * rad); solAlvo.copy(v3(c * Math.cos(s.az * rad), c * Math.sin(s.az * rad), Math.sin(s.el * rad))); solCor1.set(...(E.hora === 'tarde' ? [1, .55, .28] : [1, .95, .86])) }
const solAlvo = new THREE.Vector3(0, 1, 0), solCor1 = new THREE.Color(1, 1, 1)
function transicao(dur = 2.4) { tr = { t: 0, dur, n0: ceu.u.noite.value, n1: E.hora === 'noite' ? 1 : 0, u: 0 }; preparaPesos() }
/** ganho de cada zona para um contexto: dentro de `z`, fora, ou maquete (telhado oculto) */
function contexto(z, maquete) {
  const cob = COBERTAS.has(z), dentro = z !== 'fora' && !EXTERNAS.has(z), a = dentro ? ALV.int : ALV.ext, ref = dentro ? eref(z) : z === 'fora' ? eExt() : cob ? Math.pow(eref1(z), .62) * Math.pow(eExt(), .38) : .7 * eref1(z) + .3 * eExt(), ex = a / Math.max(ref, dentro ? .012 : .0025), gx = dentro ? Math.min(1, lerp(1.9, 1.25, W.y) * a / Math.max(ex * eExt(), 1e-5)) : 1
  return { ex, gx, g: (k) => EXTERNAS.has(k) ? null : dentro ? 1 : clamp(maquete ? .72 * a / Math.max(ex * eref(k), 1e-4) : Math.pow(Math.max(ex * eref(k) / a, 1e-3), -.35), 1, maquete ? 90 : 2.6) }
}
function exposicao(dt) {
  const maq = E.modo === 'corte', c = contexto(E.modo !== 'int' ? 'fora' : E.zona, maq), k = saltaExpo ? 1 : 1 - Math.exp(-dt * 2.6); lnE = lerp(lnE, Math.log(c.ex), k); lnX = lerp(lnX, Math.log(c.gx), k); U.expo.value = Math.exp(lnE); const gx = Math.exp(lnX); U.expoExt.value = U.expo.value * gx
  for (const [z, u] of Object.entries(Z)) { const g = c.g(z); u.refE.value = Math.max(eref(z), 1e-4); u.ganho.value = lerp(u.ganho.value, g ?? gx, g === null ? 1 : k) }
  const dentro = E.modo === 'int' && !EXTERNAS.has(E.zona), e = cena.expo[dentro ? E.zona : 'ext_f'] ?? {}, art = (e.art ?? 0) * W.z / Math.max(dentro ? eref1(E.zona) : eExt(), 1e-5), q = clamp(art, 0, 1) * (dentro ? .72 : .38); wb.set(lerp(1, .86, q), lerp(1, 1.0, q), lerp(1, 1.42, q)); pos.u.wb.value.lerp(wb, k)
  U.sol.value.lerp(solAlvo, saltaExpo ? 1 : 1 - Math.exp(-dt * 2)).normalize(); U.solCor.value.lerp(solCor1, k); U.vento.value = E.modo === 'int' && dentro ? .5 : 1; saltaExpo = false
}
function preparaSonda(k) {
  const s = { ex: U.expo.value, xx: U.expoExt.value, g: Object.entries(Z).map(([z, u]) => [u, u.ganho.value]), cam: Object.values(camadas).map((c) => c.itens.map((o) => o.visible)), x: Object.values(cortes).flat().filter((o) => o.visible) }, c = contexto(k, false); U.expo.value = 1; U.expoExt.value = c.gx; for (const [z, u] of Object.entries(Z)) u.ganho.value = EXTERNAS.has(z) ? c.gx : 1
  for (const c of Object.values(camadas)) for (const o of c.itens) o.visible = true; for (const o of s.x) o.visible = false
  return () => { U.expo.value = s.ex; U.expoExt.value = s.xx; for (const [u, g] of s.g) u.ganho.value = g; Object.values(camadas).forEach((c, i) => c.itens.forEach((o, j) => { o.visible = s.cam[i][j] })); for (const o of s.x) o.visible = true }
}
function ordemSondas() { const p = cam.position, d = (k) => { const c = cena.sondas[k].c; return k === E.zona ? -1 : Math.hypot(p.x - c[0], (p.y - c[2]) * 2, p.z + c[1]) }; return Object.keys(cena.sondas).filter((k) => k.startsWith('ext') || !EXTERNAS.has(k)).sort((a, b) => d(a) - d(b)) }

// ------------------------------------------------------------------ camadas (telhado, terreo, muro)
function alvoCamadas() { const c = E.modo === 'corte', n = PAVS.findIndex((p) => p.id === E.nivel); return { cob: c ? 1 : 0, muro: c || !E.muro ? 1 : 0, ext: 0, ...Object.fromEntries(PAVS.map((p, i) => [p.id, c && i > n ? 1 : 0])) } }
function mudaCamadas(ja) { const a = alvoCamadas(); cena.obst = cena.obstaculos.filter((o) => !o[6] || E.muro); for (const [k, c] of Object.entries(camadas)) { if (c.alvo === a[k] && !ja) continue; c.alvo = a[k]; c.anda = true; if (ja) c.some.value = a[k] } passoCamadas(ja ? 1 : 0); for (const [k, L] of Object.entries(cortes)) for (const o of L) o.visible = E.modo === 'corte' && k === E.nivel }
function passoCamadas(dt) { for (const c of Object.values(camadas)) { if (!c.anda) continue; const s = c.some; s.value = c.alvo > s.value ? Math.min(c.alvo, s.value + dt / .75) : Math.max(c.alvo, s.value - dt / .75); const fim = s.value === c.alvo, f = s.value >= 1; c.oculta = f; for (const o of c.itens) { const so = o.userData.tipo !== 'L' && o.userData.tipo !== 'V'; o.visible = so ? s.value < .5 : !f; if (!so) o.material = !fim ? comDissolucao(o.userData.mat) : o.userData.mat } if (fim) c.anda = false } }

// ------------------------------------------------------------------ modos e navegacao
const retrato = () => cam.aspect < 1, FOV = () => { const a = cam.aspect, h = (E.modo === 'int' ? (a < 1 ? 58 : 92) : 58) * rad, v = 2 * Math.atan(Math.tan(h / 2) / a) / rad; return E.modo === 'int' ? clamp(v, 50, 78) : clamp(v, 34, a < 1 ? 72 : 60) }
let fov = 42
/** camera externa que enquadra a caixa [x0, y0, z0, x1, y1, z1] vista do azimute az e elevacao el (graus, no referencial do projeto) */
function enquadra(b, az, el, alvo, folga = 1, dmax = 90) {
  const h = (E.modo === 'int' ? 58 : FOV()) * rad / 2, th = Math.tan(h), tw = th * cam.aspect, ca = Math.cos(az * rad), sa = Math.sin(az * rad), ce = Math.cos(el * rad), se = Math.sin(el * rad), n = [ca * ce, sa * ce, se], u = [-sa, ca, 0], w = [-ca * se, -sa * se, ce], t = alvo ?? [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2]; let d = 4
  for (let i = 0; i < 8; i++) { const q = [b[i & 1 ? 3 : 0] - t[0], b[i & 2 ? 4 : 1] - t[1], b[i & 4 ? 5 : 2] - t[2]], f = (k) => q[0] * k[0] + q[1] * k[1] + q[2] * k[2]; d = Math.max(d, f(n) + Math.abs(f(u)) / tw * folga, f(n) + Math.abs(f(w)) / th * folga * 1.12) }
  d = Math.min(d, dmax); return [n.map((v, i) => t[i] + v * d), t]
}
const VISTAS = {
  ext: () => { const c = cena.casa, o = c.slice(); o[4] = Math.min(c[4], c[1] + (c[4] - c[1]) * .35); const t = [(c[0] + c[3]) / 2, c[1], lerp(c[2], c[5], .42)], [p] = enquadra(o, -98, retrato() ? 9 : 5, t, .98); if (cena.horizonte.rua) p[1] = Math.max(p[1], cena.horizonte.rua[0] - cena.horizonte.rua[1] - 1.2); return [p, t] },
  aerea: () => { const c = cena.casa, l = cena.lote, m = cena.apto ? 1 : .55, b = [lerp(c[0], l[0], m), lerp(c[1], l[1], m), c[2], lerp(c[3], l[2], m), lerp(c[4], l[3], m), c[5]]; return enquadra(b, -125, 37, null, 1.02) },
  corte: () => { const p = PAVS.find((q) => q.id === E.nivel), c = p.caixa; return enquadra([c[0], c[1], p.z, c[2], c[3], p.z + 2.2], -99, retrato() ? 66 : 57, null, 1.1) },
}
const OPS = { ext: { modo: 'ext', min: 6, max: 60, polar: 1.545 }, aerea: { modo: 'ext', min: 10, max: 120, polar: 1.38 }, corte: { modo: 'ext', min: 6, max: 70, polar: 1.32 } }
let veuT = null, viagem = 0
const veu = (v, dur = .32) => new Promise((ok) => { veuT = { a: pos.u.veu.value, b: v, t: 0, dur, ok } })
async function poe(v, ja) {   // vai para um modo de camera externa ou para um ambiente
  const id = ++viagem, antes = E.modo; saiMedir(); E.modo = v.modo; if (v.nivel) E.nivel = v.nivel; ui.etiquetas([]); ui.legenda()
  if (v.modo === 'int') {
    E.amb = v.amb.id; const alvo = v.amb.vista
    if (!ja) { if (antes !== 'int') { const p = v3(alvo[0], alvo[1], alvo[2]), c = cam.position, m = c.clone().lerp(p, .55); m.y = Math.max(m.y, c.y * .45 + p.y * .55); nav.voa(m, p, { dur: .9 }) ; await espera(520) } await veu(1, .34); if (id !== viagem) return; await cargas.int; if (id !== viagem) return }
    mudaCamadas(true); nav.pousa(alvo); fov = FOV(); saltaExpo = true; zonaAtual(true); if (!ja) veu(0, .5); ui.legenda(v.amb.nome, v.amb.desc ?? '')
  } else {
    const k = v.modo, [p, a] = VISTAS[k]().map((q) => v3(...q)), op = OPS[v.modo]; E.amb = null; E.zona = 'ext_f'
    if (ja) { mudaCamadas(true); nav.orbita(p, a, op); fov = FOV(); saltaExpo = true }
    else if (antes === 'int') { await veu(1, .3); if (id !== viagem) return; mudaCamadas(true); const f = p.clone().lerp(a, .22); nav.orbita(f, a, op); fov = FOV(); saltaExpo = true; veu(0, .5); nav.voa(p, a, { ...op, dur: 1.7 }) }
    else { mudaCamadas(); nav.voa(p, a, { ...op, arco: v.modo === antes ? 0 : 1.5 }) }
  }
  ui.estado(E); ui.ambiente(E.amb); onde(); grava(); if (v.modo === 'int' && !ja && !dicasVistas.int) { dicasVistas.int = 1; ui.dica(leve ? 'Arraste para olhar e use o controle para caminhar' : 'Clique no piso para caminhar ou use W A S D. Arraste para olhar.', 6500) } else if (v.modo === 'corte' && !ja && !dicasVistas.corte) { dicasVistas.corte = 1; ui.dica('Clique em um ambiente para entrar nele') }
}
const dicasVistas = {}
function ir(id) { const a = cena.ambientes.find((q) => q.id === id); if (!a?.vista) return; if (E.tour) paraTour(true); if (ui.estreito()) ui.alternaPlanta(false); return poe({ modo: 'int', amb: a }) }
function onde() { const a = E.amb && cena.ambientes.find((q) => q.id === E.amb); ui.onde(E.modo === 'int' ? (a ? a.nome + (a.area ? ` · ${a.area.toLocaleString('pt-BR', { minimumFractionDigits: 2 })} m²` : '') : 'Área externa') : E.modo === 'corte' ? (E.nivel === PAVS.at(-1).id ? `${PAVS.at(-1).nome}, sem telhado` : `${PAVS.find((p) => p.id === E.nivel).nome}, sem os andares de cima`) : E.modo === 'aerea' ? 'Vista aérea' : 'Vista externa') }
function grava() { if (E.tour) return; const v = E.modo === 'int' ? E.amb : E.modo === 'corte' ? 'corte-' + E.nivel : E.modo; const q = new URLSearchParams(); if (v && v !== 'ext') q.set('v', v); if (E.hora !== 'dia') q.set('h', E.hora); history.replaceState(null, '', location.pathname + location.search + (q.size ? '#' + q : '')) }
let zonaPend = null, zonaT = 0
function zonaAtual(ja) {
  if (E.modo !== 'int') return; const p = nav.p; let z = null; for (const a of cena.ambientes) if (a.rects.length && p.z > a.z - .5 && p.z < (a.forro ?? a.z + 2.4) - 1 && (!z || a.z > z.z) && a.rects.some((q) => p.x >= q[0] && p.x <= q[2] && p.y >= q[1] && p.y <= q[3])) z = a
  const k = z ? z.id : p.y < cena.ymeio ? 'ext_f' : 'ext_t'; if (k === E.zona && !ja) { zonaPend = null; return } if (!ja) { if (zonaPend !== k) { zonaPend = k; zonaT = performance.now(); return } if (performance.now() - zonaT < 160) return }
  const muda = k !== E.zona; E.zona = cena.sondas[k] ? k : E.zona; const amb = z ?? (ja ? cena.ambientes.find((a) => a.id === E.amb) : perto(p)); if (amb && amb.id !== E.amb || ja) { E.amb = amb?.id ?? null; if (!ja && !E.tour && z && z.vista) ui.legenda(z.nome, z.area ? z.area.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) + ' m²' : '', 2600); onde(); ui.ambiente(E.amb); if (!ja) grava() } if (muda && sondas) sondas.fila.sort((a, b) => (a === k ? -1 : b === k ? 1 : 0))
}
function perto(p) { let m = 14, r = null; for (const a of cena.ambientes) { if (a.andar !== 'ext') continue; const d = Math.hypot(p.x - a.pos[0], p.y - a.pos[1]); if (d < m) { m = d; r = a } } return r }

const acoes = {
  voz() { ui.som(voz.alterna()) },
  modo(m) { if (m === 'tour') return E.tour ? paraTour() : tour(); if (E.tour) paraTour(true); if (m === 'int') return ir(E.amb && E.modo === 'int' ? E.amb : cena.inicio); return poe({ modo: m }) },
  nivel(n) { return poe({ modo: 'corte', nivel: n }) },
  async hora(h) { if (h === E.hora) return; const id = ++pedidoHora; let t = setTimeout(() => ui.dica('Preparando a luz deste horário…', 0), 250); try { await horaPronta(h) } catch { clearTimeout(t); ui.dica('Não foi possível carregar este horário. Verifique a conexão e tente de novo.'); for (const k of Object.keys(cargas)) if (k !== 'int') cargas[k].catch(() => delete cargas[k]); return } clearTimeout(t); ui.dica(); if (id !== pedidoHora) return; E.hora = h; transicao(); ui.estado(E); grava() },
  luzes() { E.luzes = !E.luzes; transicao(1.1); ui.estado(E) },
  muro() { E.muro = !E.muro; mudaCamadas(); ui.estado(E) },
  medir() { if (E.medir) saiMedir(); else { E.medir = true; gl.domElement.classList.add('medir'); ui.dica('Clique em dois pontos para medir a distância', 0); ui.estado(E) } },
  foto() { foto() }, tela() { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen().catch(() => ui.dica('Este navegador não permitiu a tela cheia')) },
  ir, joy(x, y) { nav.joy.set(x, y) },
}
let pedidoHora = 0

// ------------------------------------------------------------------ raio analitico (caminhar com clique) e medicao
const raio = new THREE.Raycaster(); raio.layers.enableAll(); const ndc = new THREE.Vector2()
function lanca(e) { const r = gl.domElement.getBoundingClientRect(); ndc.set((e.clientX - r.left) / r.width * 2 - 1, 1 - (e.clientY - r.top) / r.height * 2); raio.setFromCamera(ndc, cam); const o = raio.ray.origin, d = raio.ray.direction; return { o: [o.x, -o.z, o.y], d: [d.x, -d.z, d.y] } }
function noPiso(R, comObst = true) {
  let tb = 60, hit = null
  if (R.d[2] < -.01) for (const s of cena.superficies) { let z = (s[4] + s[5] + s[6] + s[7]) / 4, t, x, y; for (let i = 0; i < 4; i++) { t = (z - R.o[2]) / R.d[2]; x = R.o[0] + R.d[0] * t; y = R.o[1] + R.d[1] * t; const u = clamp((x - s[0]) / (s[2] - s[0]), 0, 1), v = clamp((y - s[1]) / (s[3] - s[1]), 0, 1); z = (s[4] * (1 - u) + s[5] * u) * (1 - v) + (s[7] * (1 - u) + s[6] * u) * v } if (t > .2 && t < tb && x >= s[0] && x <= s[2] && y >= s[1] && y <= s[3]) { tb = t; hit = { x, y, z } } }
  if (hit && comObst) for (const b of cena.obst) { let a = .05, c = tb - .02; for (let i = 0; i < 3 && a <= c; i++) { const k = 1 / (R.d[i] || 1e-9); let p = (b[i] - R.o[i]) * k, q = (b[i + 3] - R.o[i]) * k; if (p > q) [p, q] = [q, p]; a = Math.max(a, p); c = Math.min(c, q) } if (a <= c) return null }
  return hit
}
function criaAnel() { const o = new THREE.Mesh(new THREE.RingGeometry(.17, .205, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .75, depthWrite: false })); o.visible = false; o.renderOrder = 60; cenaT.add(o); return o }
let med = null
const linha = new THREE.Group(); { const m = new THREE.MeshBasicMaterial({ color: new THREE.Color(3.2, 1.6, .5), depthTest: false, transparent: true }); linha.add(new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), m), new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), m), new THREE.Mesh(new THREE.CylinderGeometry(1, 1, 1, 8).rotateX(Math.PI / 2), m)); linha.traverse((o) => { o.renderOrder = 70 }); linha.visible = false; cenaT.add(linha) }
function pega(e) { lanca(e); const L = []; for (const c of Object.values(camadas)) if (!c.oculta) for (const o of c.itens) if (o.visible && ['L', 'V', 'G'].includes(o.userData.tipo)) L.push(o); return raio.intersectObjects(L, false)[0]?.point }
function clicaMedida(e) { const p = pega(e); if (!p) return; if (!med || med.b) { med = { a: p, b: null }; linha.visible = true; ui.medida(); ui.dica('Agora clique no segundo ponto', 0) } else { const d = p.clone().sub(med.a), c = ['x', 'y', 'z'].find((k) => Math.abs(d[k]) > .985 * d.length()); if (c) for (const k of ['x', 'y', 'z']) if (k !== c) p[k] = med.a[k]; med.b = p; ui.dica('Clique para medir de novo ou aperte Esc para sair', 4000) } }
function saiMedir() { if (!E.medir) return; E.medir = false; med = null; linha.visible = false; gl.domElement.classList.remove('medir'); ui.medida(); ui.dica(); ui.estado(E) }
function desenhaMedida() { if (!med) return; const [a, b, l] = linha.children, e = (p) => cam.position.distanceTo(p) * .0042; a.position.copy(med.a); a.scale.setScalar(e(med.a)); b.visible = l.visible = !!med.b; if (!med.b) return; b.position.copy(med.b); b.scale.setScalar(e(med.b)); const m = med.a.clone().add(med.b).multiplyScalar(.5), w = e(m) * .42; l.position.copy(m); l.lookAt(med.b); l.scale.set(w, w, med.a.distanceTo(med.b)); const s = m.clone().project(cam); if (s.z > 1) return ui.medida(); ui.medida({ x: (s.x * .5 + .5) * innerWidth, y: (.5 - s.y * .5) * innerHeight }, med.a.distanceTo(med.b).toLocaleString('pt-BR', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' m') }
async function foto(baixar = true) {
  const w = innerWidth, h = innerHeight, k = Math.min(3, (leve ? 2560 : 3840) / Math.max(w, h)); gl.setPixelRatio(k); gl.setSize(w, h, false); pos.tamanho(w, h, k); for (const r of reflexos) r.vivo.getRenderTarget?.().setSize(1024, 1024); pos.desenha(0); const b = await new Promise((r) => gl.domElement.toBlob(r, 'image/jpeg', .94)); tamanho(); pos.desenha(0); if (!baixar) return b
  const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `${cena.apres.arquivo}-${E.modo === 'int' ? E.amb ?? 'interior' : E.modo}-${E.hora}.jpg`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 8000); ui.dica('Imagem salva nos seus downloads', 2600)
}

// ------------------------------------------------------------------ etiquetas dos ambientes na maquete
function etiquetas() {
  if (E.tour || nav.voo || !['corte', 'aerea'].includes(E.modo)) { if (ui.etiq.size) ui.etiquetas([]); return }
  const L = []; const p = new THREE.Vector3(); for (const a of cena.ambientes) { if (!a.vista) continue; let c; if (E.modo === 'corte') { if (a.andar !== E.nivel || !a.rects.length) continue; const q = a.rects.reduce((m, r) => ((r[2] - r[0]) * (r[3] - r[1]) > (m[2] - m[0]) * (m[3] - m[1]) ? r : m)); c = [(q[0] + q[2]) / 2, (q[1] + q[3]) / 2, a.z + .4] } else { c = a.pos; if (!c) continue } p.copy(v3(...c)).project(cam); L.push({ id: a.id, nome: (ui.estreito() && a.curto) || a.nome, x: (p.x * .5 + .5) * innerWidth, y: (.5 - p.y * .5) * innerHeight, on: p.z < 1 && p.y > -.78 && p.y < .82 }) }
  // evita sobreposicao: a etiqueta que colide com outra ja posta fica oculta
  const postos = []; for (const e of L) { const w = e.nome.length * 3.6 + 14; if (e.on && postos.some((q) => Math.abs(q.x - e.x) < q.w + w && Math.abs(q.y - e.y) < 27)) e.on = false; if (e.on) postos.push({ x: e.x, y: e.y, w }) } ui.etiquetas(L)
}

// ------------------------------------------------------------------ tour guiado
let tourN = 0
const voz = new Voz(__V__)
async function tour() {
  voz.libera(); const id = ++tourN, volta = E.hora, P = PARADAS(cena, retrato()), rapido = qs.has('rapido'); if (!rapido) { voz.prepara(P[0].voz); voz.prepara(P[1].voz) } ui.som(voz.ligada); if (!E.tour) E.volta = { hora: volta }; E.tour = true; saiMedir(); ui.estado(E); ui.dica('Toque ou clique para sair do tour', 3500)
  for (const [i, q] of P.entries()) {
    await veu(1, .45); if (id !== tourN) return; if (q.int) await cargas.int; await horaPronta(q.h); if (id !== tourN) return
    if (q.h !== E.hora) { E.hora = q.h; transicao(.01); for (const b of [1]) aplicaPesos(b); tr = null; sondas.pede(ordemSondas()) }
    E.modo = q.int ? 'int' : 'ext'; mudaCamadas(true); nav.o.enabled = false; nav.voo = null; nav.modo = 'tour'; saltaExpo = true; const a = q.p.map((v) => v3(...v)), b = q.a.map((v) => v3(...v)); E.zona = q.zona ?? 'ext_f'; E.amb = q.id ?? null; filme = { a, b, t: 0, dur: rapido ? 3 : Math.max(q.s ?? 6.5, voz.duracao(q.voz) && voz.duracao(q.voz) + 1.5), id: q.id }; fov = q.fov ?? FOV(); passoFilme(0); if (q.zona) { sondas.pede([q.zona, ...sondas.fila.filter((k) => k !== q.zona)]) }
    ui.estado(E); onde(); await espera(120); if (id !== tourN) return; veu(0, .7); ui.legenda(q.t, q.d, 0); if (!rapido) { voz.toca(q.voz); if (P[i + 1]) voz.prepara(P[i + 1].voz) } await new Promise((ok) => { filme.ok = ok }); if (id !== tourN) return; ui.legenda()
  }
  paraTour()
}
let filme = null
function passoFilme(dt) { const f = filme; f.s = (f.s ?? 0) + dt; if (f.ok && f.s >= f.dur - .55 && (!voz.falando() || f.s > f.dur + 8)) { f.ok(); f.ok = null } f.t = Math.min(1, f.t + dt / f.dur); const k = f.t, p = f.a[0].clone().lerp(f.a[1], k), a = f.b[0].clone().lerp(f.b[1], k); cam.position.copy(p); cam.up.set(0, 1, 0); cam.lookAt(a) }
async function paraTour(semVoltar) { if (!E.tour) return; tourN++; E.tour = false; voz.para(); filme?.ok?.(); filme = null; ui.legenda(); ui.dica(); const h = E.volta?.hora ?? 'dia'; if (h !== E.hora) { E.hora = h; transicao(1.2) } if (semVoltar) { pos.u.veu.value = 0; veuT = null; nav.modo = 'ext'; ui.estado(E); return } E.modo = 'int'; await poe({ modo: 'ext' }) }

// ------------------------------------------------------------------ eventos
let dprMax = 1, dpr = 1
function tamanho() { const w = innerWidth, h = innerHeight; dprMax = Math.min(devicePixelRatio || 1, leve ? 1.6 : 2); if (!tamanho.ok) { dpr = Math.min(dprMax, leve ? 1.3 : 1.5); tamanho.ok = 1 } dpr = Math.min(dpr, dprMax); cam.aspect = w / h; gl.setPixelRatio(dpr); gl.setSize(w, h, false); pos.tamanho(w, h, dpr); if (nav && !tamanho.fixo) fov = FOV() }
function ligaEventos() {
  addEventListener('resize', tamanho); nav.aoMexer = () => { ui.dica() }
  nav.aoClicar = (e) => { if (E.tour) return paraTour(); if (E.medir) return clicaMedida(e); const R = lanca(e); if (E.modo === 'int') { const h = noPiso(R); if (h) { nav.destino = new THREE.Vector2(h.x, h.y); nav.preso = 0 } } else if (E.modo === 'corte') { const z = PAVS.find((q) => q.id === E.nivel).z, t = (z + .6 - R.o[2]) / R.d[2], x = R.o[0] + R.d[0] * t, y = R.o[1] + R.d[1] * t, a = cena.ambientes.find((q) => q.andar === E.nivel && q.vista && q.rects.some((r) => x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3])); if (a) ir(a.id) } }
  gl.domElement.addEventListener('pointermove', (e) => { mouse = e.pointerType === 'mouse' && !e.buttons ? e : null }); gl.domElement.addEventListener('pointerleave', () => { mouse = null })
  addEventListener('keydown', (e) => { if (e.metaKey || e.ctrlKey || e.altKey || document.querySelector('dialog[open]') || !document.querySelector('#ui.pronta')) return; const k = e.key.toLowerCase(), m = { 1: 'ext', 2: 'aerea', 3: 'corte', 4: 'int', 5: 'tour' }[k]; if (m) acoes.modo(m); else if (k === 'l') acoes.luzes(); else if (k === 'p') ui.alternaPlanta(); else if (k === 'm') acoes.medir(); else if (k === 'h') $('#ui').classList.toggle('limpa'); else if (k === 'f') acoes.tela(); else if (k === 'n' && E.tour) acoes.voz(); else if (k === 'escape') { if (E.medir) saiMedir(); else if (E.tour) paraTour(); else $('#ui').classList.remove('limpa') } })
  $('#entrar').addEventListener('click', () => entra()); $('#entrar-tour').addEventListener('click', () => { entra(true); acoes.modo('tour') })
  gl.domElement.addEventListener('webglcontextlost', (e) => { e.preventDefault(); ui.dica('O navegador pausou os gráficos. Recarregue a página para continuar.', 0) })
  addEventListener('hashchange', () => { const q = new URLSearchParams(location.hash.slice(1)), h = q.get('h') ?? 'dia'; for (const k of ['v', 'h']) q.has(k) ? par.set(k, q.get(k)) : par.delete(k); if (['dia', 'tarde', 'noite'].includes(h)) acoes.hora(h); poe(vistaInicial()) })
}
let mouse = null
function entra(tourJa) { $('#abertura').classList.add('sai'); $('#ui').classList.add('pronta'); gl.domElement.focus({ preventScroll: true }); if (tourJa) return; if (E.modo === 'ext' && !qs.has('direto')) { const [p, a] = VISTAS.ext().map((q) => v3(...q)), d = p.clone().sub(a).applyAxisAngle(new THREE.Vector3(0, 1, 0), .32).multiplyScalar(1.28).add(a); d.y += 2.2; nav.sobe(d); nav.orbita(d, a, OPS.ext); nav.voa(p, a, { ...OPS.ext, dur: 3.2 }); setTimeout(() => { if (E.modo === 'ext' && !E.tour) ui.dica('Arraste para girar e use a roda ou dois dedos para aproximar') }, 3300) } }

// ------------------------------------------------------------------ quadro
let ativo = 0, par30 = false; for (const k of ['pointermove', 'pointerdown', 'keydown', 'wheel', 'touchmove']) addEventListener(k, () => { ativo = performance.now() }, { passive: true })
let relogio = 0, tetoFalho = 0, tFalho = 0, nQ = 0
/** ajusta a resolucao ao aparelho: usa a mediana dos quadros estaveis e so reduz se a lentidao persistir */
const amostras = []; let lentos = 0
function qualidade(agora, dt) {
  if (agora - ativo > 14000 || sondas.fila.length || tr || veuT || nav.voo || Object.values(camadas).some((c) => c.anda) || document.hidden || qs.has('dpr') || dt > .12) return
  amostras.push(dt * 1000); if (amostras.length < 50) return; const m = amostras.sort((a, b) => a - b)[25]; amostras.length = 0; let n = dpr
  if (m > 24) { if (++lentos < 2) return; lentos = 0; tetoFalho = dpr; tFalho = agora; n = Math.max(leve ? .8 : Math.min(1, dprMax * .5), dpr * (m > 36 ? .78 : .88)) } else { lentos = 0; if (m < 18.5 && dpr < dprMax && (!tetoFalho || dpr * 1.12 < tetoFalho * .98 || agora - tFalho > 45000)) n = Math.min(dprMax, dpr * 1.12) }
  if (Math.abs(n - dpr) > .01) { dpr = n; gl.setPixelRatio(dpr); gl.setSize(innerWidth, innerHeight, false); pos.tamanho(innerWidth, innerHeight, dpr) }
}
function portasPasso(dt) {   // portas e portoes abrem quando a pessoa chega perto
  const p = nav.p, int = E.modo === 'int' && !E.tour; for (const g of Object.values(portas)) { const u = g.userData, q = u.q, a = int && Math.abs(p.z - q.c[2]) < 1.3 && Math.hypot(p.x - q.c[0], p.y - q.c[1]) < q.larg / 2 + 1.7 ? 1 : 0; if (u.v === a) continue; const T = q.larg > 2 ? 2.4 : 1.1; u.v = a > u.v ? Math.min(1, u.v + dt / T) : Math.max(0, u.v - dt / T); const s = u.v * u.v * (3 - 2 * u.v); if (q.tipo === 'giro') g.rotation.y = q.ang * rad * s; else g.position.copy(u.p0).add(v3(...q.d).multiplyScalar(s)) }
}
function quadro(t) {
  requestAnimationFrame(quadro); if (document.hidden) { relogio = t; return } if (t - ativo > 15000 && !tr && !filme && !nav.voo && !sondas.fila.length && (par30 = !par30)) return; const dt0 = Math.max(0, (t - relogio) / 1000), dt = Math.min(.06, dt0); relogio = t; nQ++; U.tempo.value += dt; gl.info.reset()
  if (tr) { tr.t = Math.min(1, tr.t + dt / tr.dur); aplicaPesos(tr.t * tr.t * (3 - 2 * tr.t)); if (tr.t - tr.u > .24) { tr.u = tr.t; sondas.pede([E.zona, 'ext_f', 'ext_t']) } if (tr.t >= 1) { tr = null; sondas.pede(ordemSondas()) } }
  if (veuT) { const v = veuT; v.t = Math.min(1, v.t + dt / v.dur); pos.u.veu.value = lerp(v.a, v.b, v.t * v.t * (3 - 2 * v.t)); if (v.t >= 1) { veuT = null; v.ok() } }
  if (filme && E.tour) passoFilme(dt); else nav.passo(dt); passoCamadas(dt); portasPasso(dt); if (!E.tour) zonaAtual()
  const f = fov / (E.modo === 'int' && !E.tour ? nav.zoom ?? 1 : 1); cam.fov = lerp(cam.fov, f, saltaExpo ? 1 : 1 - Math.exp(-dt * 7)); cam.near = E.modo === 'int' ? .06 : .3; cam.updateProjectionMatrix(); cam.updateMatrixWorld()
  exposicao(dt); atualizaEspelhos(); olhaVisao(); if (sondas.fila.length && (nQ % 2 === 0 || tr)) sondas.passo()
  if (mouse && E.modo === 'int' && !E.tour && !E.medir && !nav.destino) { const h = noPiso(lanca(mouse)); anel.visible = !!h; if (h) { anel.position.copy(v3(h.x, h.y, h.z + .012)); const s = clamp(cam.position.distanceTo(anel.position) * .28, .7, 1.7); anel.scale.setScalar(s) } } else anel.visible = !!nav.destino && E.modo === 'int' && anel.visible
  pos.desenha(U.tempo.value); desenhaMedida(); etiquetas(); if (nQ % 4 === 0) { const c = new THREE.Vector3(); cam.getWorldDirection(c); ui.posicao(E.modo === 'int' ? { x: cam.position.x, y: -cam.position.z, z: cam.position.y - 1.6 } : null, Math.atan2(-c.x, -c.z)) } qualidade(t, dt0)
}
inicia().catch((e) => { console.error(e); falha(navigator.onLine === false ? 'Sem conexão com a internet. Verifique a rede e recarregue a página.' : 'Não foi possível carregar a visita. Recarregue a página para tentar de novo.') })
