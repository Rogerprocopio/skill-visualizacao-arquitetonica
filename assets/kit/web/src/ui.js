const P = {
  casa: 'M4 11l8-6.5L20 11M6 9.6V19h12V9.6M10 19v-5h4v5', aerea: 'M12 3.5l8.5 4.6L12 12.7 3.5 8.1zM3.5 12.2l8.5 4.6 8.5-4.6M3.5 16l8.5 4.5 8.5-4.5', corte: 'M4 5h16v14H4zM4 12h7M11 5v5M11 14v5M15 12h5', andar: 'M12 4.6a1.6 1.6 0 1 0 0 .01M9 21l2-6-1.5-3V9.2L12 8l2.5 1.2L17 11.5M14 14.5l1.5 2.5.8 4M9.5 12.2 7 13.5', som: 'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 9a4.2 4.2 0 0 1 0 6M18 6.5a7.8 7.8 0 0 1 0 11', semsom: 'M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM16 9.8l4.5 4.4M20.5 9.8 16 14.2', tour: 'M5 4.5v15M5 5h11l-2 3.7 2 3.8H5',
  dia: 'M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8M12 2.8v2M12 19.2v2M2.8 12h2M19.2 12h2M5.5 5.5l1.4 1.4M17.1 17.1l1.4 1.4M5.5 18.5l1.4-1.4M17.1 6.9l1.4-1.4', tarde: 'M3 18h18M6.5 14.5a5.5 5.5 0 0 1 11 0M12 4v2.5M4.5 8.5l1.7 1.4M19.5 8.5l-1.7 1.4M7 21.3h10', noite: 'M19.5 14.2A8 8 0 0 1 9.8 4.5a8 8 0 1 0 9.7 9.7z',
  luz: 'M9 18h6M10 21h4M8.7 15.2A6 6 0 1 1 15.3 15.2c-.5.5-.8 1-.8 1.8h-5c0-.8-.3-1.300-.8-1.800z', muro: 'M3 7h18v11H3zM3 12.500h18M9 7v5.500M15 7v5.500M6 12.500V18M12 12.500V18M18 12.500V18', medir: 'M3 15.500 15.500 3 21 8.500 8.500 21zM7 11.500l2 2M10 8.500l3 3M13 5.500l2 2', foto: 'M4 8h3.500l1.500-2.500h6L16.500 8H20v11H4zM12 10.200a3.200 3.200 0 1 0 0 6.400 3.200 3.200 0 0 0 0-6.400', tela: 'M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5', info: 'M12 3.500a8.500 8.500 0 1 0 0 17 8.500 8.500 0 0 0 0-17M12 11v5M12 7.800v.1', olho: 'M2.500 12S6 5.800 12 5.800 21.500 12 21.500 12 18 18.200 12 18.200 2.500 12 2.500 12zM12 9.300a2.700 2.700 0 1 0 0 5.400 2.700 2.700 0 0 0 0-5.400', planta: 'M4 4h16v16H4zM4 11h6V4M14 20v-6h6M10 14v6', x: 'M6 6l12 12M18 6 6 18', amplia: 'M14 4h6v6M20 4l-7 7M10 20H4v-6M4 20l7-7', pausa: 'M8 5v14M16 5v14', segue: 'M7 5l12 7-12 7z',
}
export const ic = (n) => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="${P[n]}"/></svg>`
import N from './narracao.json'
const m2 = (a) => a == null ? '' : a.toLocaleString('pt-BR', { minimumFractionDigits: 2 }) + ' m²', SVG = 'http://www.w3.org/2000/svg'
const el = (h) => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstElementChild }

export class UI {
  constructor(raiz, cena, ac) {
    this.r = raiz; this.cena = cena; this.ac = ac; this.amb = new Map(cena.ambientes.map((a) => [a.id, a])); this.pavs = [...cena.pavs].reverse(); this.aba = null; const nome = cena.apres.nome
    const bt = (id, i, t) => `<button data-ac="${id}" aria-label="${t}">${ic(i)}</button>`
    raiz.innerHTML = `
    <div id="marca"><h2>${nome}</h2><p aria-live="polite"></p></div>
    <div id="direita">
      <div class="grupo painel" role="group" aria-label="Horário">${[['dia', 'Dia'], ['tarde', 'Entardecer'], ['noite', 'Noite']].map(([h, t]) => `<button data-hora="${h}" aria-label="${t}" aria-pressed="false">${ic(h)}<span class="txt">${t}</span></button>`).join('')}</div>
      <div class="grupo painel" id="camadas" role="group" aria-label="Pavimento" hidden>${this.pavs.map((p) => `<button data-nivel="${p.id}" aria-pressed="false">${p.nome}</button>`).join('')}</div>
      <div class="grupo col painel" role="toolbar" aria-label="Ferramentas">${bt('luzes', 'luz', 'Acender ou apagar as luzes')}${bt('planta', 'planta', 'Planta e ambientes')}${cena.muro ? bt('muro', 'muro', 'Mostrar ou ocultar o muro') : ''}${bt('medir', 'medir', 'Medir distâncias')}${bt('foto', 'foto', 'Salvar imagem')}${bt('info', 'info', 'Sobre o projeto')}${bt('limpa', 'olho', 'Ocultar os controles')}${bt('tela', 'tela', 'Tela cheia')}</div>
    </div>
    <nav id="modos" class="painel" aria-label="Modos de visita">${[['ext', 'casa', 'Exterior'], ['aerea', 'aerea', 'Aérea'], ['corte', 'corte', 'Sem telhado'], ['int', 'andar', 'Interior'], ['tour', 'tour', 'Tour guiado']].map(([m, i, t]) => `<button data-modo="${m}" aria-label="${t}" aria-pressed="false">${ic(i)}<span>${t}</span></button>`).join('')}</nav>
    <section id="planta" class="painel" aria-label="Planta interativa"><header><div class="abas" role="tablist">${this.pavs.map((p) => `<button role="tab" data-aba="${p.id}">${p.nome}</button>`).join('')}<button role="tab" data-aba="lista">Ambientes</button></div><button class="fecha" data-ac="amplia" aria-label="Ampliar a planta">${ic('amplia')}</button></header><div class="corpo"></div></section>
    <div id="legenda" aria-live="polite"><b></b><span></span></div><div id="dica" class="painel" role="status"></div><div id="medida"></div><div id="etiquetas"></div><div id="joy" aria-hidden="true"><i></i></div>
    <button id="som" class="painel" data-ac="voz" aria-pressed="true">${ic('som')}<span>Narração</span></button><small id="voz-credito">${N.credito ?? ''}</small>
    <button id="olho" class="painel" data-ac="limpa" aria-label="Mostrar os controles">${ic('olho')}</button>`
    this.q = (s) => raiz.querySelector(s); this.corpo = this.q('#planta .corpo'); this.planos = { ...Object.fromEntries(cena.pavs.map((p) => [p.id, this.fazPlanta(p)])), lista: this.fazLista() }; this.mostraAba(cena.terreo)
    if (cena.apto) this.q('[data-modo=ext]').remove(); if (cena.pavs.length < 2) this.q('#camadas').classList.add('unico')
    raiz.addEventListener('click', (e) => { const b = e.target.closest('button,[data-ir]'); if (!b) return; const d = b.dataset; if (d.hora) ac.hora(d.hora); else if (d.nivel) ac.nivel(d.nivel); else if (d.modo) ac.modo(d.modo); else if (d.aba) { this.mostraAba(d.aba); this.abaManual = performance.now() } else if (d.ir) ac.ir(d.ir); else if (d.ac === 'amplia') { if (this.estreito()) this.q('#planta').classList.remove('aberta'); else this.q('#planta').classList.toggle('grande') } else if (d.ac === 'planta') this.alternaPlanta(); else if (d.ac === 'info') this.info(); else if (d.ac === 'limpa') raiz.classList.toggle('limpa'); else if (d.ac) ac[d.ac](); if (e.detail) b.blur?.() })
    this.joystick(); this.etiq = new Map(); if (matchMedia('(pointer: coarse)').matches) document.body.classList.add('toque')
    if (!document.documentElement.requestFullscreen) this.q('[data-ac=tela]').remove()
    if (!Object.keys(N.falas).length) for (const e of raiz.querySelectorAll('#som, #voz-credito')) e.style.display = 'none'
  }
  som(on) { const b = this.q('#som'); b.innerHTML = ic(on ? 'som' : 'semsom') + '<span>Narração</span>'; b.setAttribute('aria-pressed', on); b.title = on ? 'Desligar a narração (N)' : 'Ligar a narração (N)'; this.q('#legenda').setAttribute('aria-live', on ? 'off' : 'polite') }
  estreito() { return innerWidth <= 760 }
  alternaPlanta(v) { const p = this.q('#planta'); if (this.estreito()) p.classList.toggle('aberta', v); else p.hidden = v === undefined ? !p.hidden : !v }
  // ---------------------------------------------------------------- planta
  fazPlanta(pav) {
    const C = this.cena, an = pav.id, pl = C.planta[an], B = pl.caixa, s = document.createElementNS(SVG, 'svg'), R = (q, c, x = '') => `<rect class="${c}" x="${q[0]}" y="${-q[3]}" width="${q[2] - q[0]}" height="${q[3] - q[1]}" ${x}/>`, pol = (p) => p.map((c) => `${c[0]},${-c[1]}`).join(' '), lin = (q, c) => `<line class="${c}" x1="${q[0]}" y1="${-q[1]}" x2="${q[2]}" y2="${-q[3]}"/>`
    s.setAttribute('viewBox', `${B[0]} ${-B[3]} ${B[2] - B[0]} ${B[3] - B[1]}`); s.setAttribute('class', 'mapa'); s.setAttribute('role', 'group'); s.setAttribute('aria-label', `Planta: ${pav.nome}`); let h = ''
    const amb = C.ambientes.filter((a) => a.andar === an && a.rects.length)
    for (const e of pl.ext) h += `<polygon class="${e.c}" points="${pol(e.p)}" ${e.ir && this.amb.has(e.ir) ? `data-ir="${e.ir}"` : ''}/>`
    for (const a of amb) for (const q of a.rects) h += R(q, 'piso')
    for (const q of pl.degraus) h += lin(q, 'deg')
    for (const q of pl.paredes) h += `<path class="par" fill-rule="evenodd" d="${q.map((an) => 'M' + pol(an).replaceAll(' ', 'L') + 'Z').join('')}"/>`
    for (const v of pl.vaos) if (v.t === 'J') h += lin(v.s, 'jan')
    for (const f of pl.folhas) { const [hx, hy] = f.h, A = [hx + f.a[0] * f.l, hy + f.a[1] * f.l], F = [hx + f.f[0] * f.l, hy + f.f[1] * f.l], cr = f.a[0] * f.f[1] - f.a[1] * f.f[0]; h += `<path class="porta" d="M${hx} ${-hy}L${A[0]} ${-A[1]}A${f.l} ${f.l} 0 0 ${cr > 0 ? 0 : 1} ${F[0]} ${-F[1]}"/>` }
    for (const a of amb) { const g = a.vista ? a.rects.map((q) => R(q, 'amb', `data-ir="${a.id}" data-amb="${a.id}" tabindex="0" role="button" aria-label="Ir para ${a.nome}"`).replace('/>', `><title>${a.nome}${a.area ? ' — ' + m2(a.area) : ''}</title></rect>`)).join('') : ''; h += g; const q = a.rects.reduce((m, r) => ((r[2] - r[0]) * (r[3] - r[1]) > (m[2] - m[0]) * (m[3] - m[1]) ? r : m)), cx = (q[0] + q[2]) / 2, cy = -(q[1] + q[3]) / 2, n = a.curto; if (n) h += `<text x="${cx}" y="${cy + .1}" style="font-size:${Math.min(.54, Math.max(q[2] - q[0], 1) / (n.length * .6)).toFixed(2)}px">${n}</text>` + (a.area > 4 && q[3] - q[1] > 1.5 ? `<text class="m2" x="${cx}" y="${cy + .62}">${a.area.toLocaleString('pt-BR')} m²</text>` : '') }
    h += '<g class="pos" style="display:none"><path class="cone" d="M0 0L-1.150 -2.100A2.400 2.400 0 0 1 1.150 -2.100Z"/><circle class="eu" r=".3"/></g>'; s.innerHTML = h
    s.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { const d = e.target.dataset?.ir; if (d) { e.preventDefault(); this.ac.ir(d) } } }); s.B = B; return s
  }
  fazLista() { const g = (t, f) => `<h3>${t}</h3>` + this.cena.ambientes.filter((a) => f(a) && a.vista).map((a) => `<button data-ir="${a.id}">${a.nome}<span>${m2(a.area)}</span></button>`).join(''); return el(`<div class="lista">${this.cena.ambientes.some((a) => a.andar === 'ext') ? g('Áreas externas', (a) => a.andar === 'ext') : ''}${this.pavs.map((p) => g(p.nome, (a) => a.andar === p.id)).join('')}</div>`) }
  mostraAba(k) { if (this.aba === k && this.corpo.firstChild) return; this.aba = k; this.corpo.replaceChildren(this.planos[k]); for (const b of this.r.querySelectorAll('[data-aba]')) b.setAttribute('aria-selected', b.dataset.aba === k) }
  posicao(p, yaw) {
    let at = null; if (p) { at = this.cena.pavs[0].id; for (const q of this.cena.pavs) if (p.z > q.z - .9) at = q.id }
    if (p && this.aba !== 'lista' && !(performance.now() - this.abaManual < 12000)) this.mostraAba(at)
    for (const { id: k } of this.cena.pavs) { const s = this.planos[k], g = s.querySelector('.pos'), on = k === at; g.style.display = on ? '' : 'none'; if (on) { const x = Math.min(Math.max(p.x, s.B[0] + .4), s.B[2] - .4), y = Math.min(Math.max(p.y, s.B[1] + .4), s.B[3] - .4); g.setAttribute('transform', `translate(${x.toFixed(2)} ${(-y).toFixed(2)}) rotate(${(-yaw * 180 / Math.PI).toFixed(1)})`) } }
  }
  ambiente(id) { for (const n of Object.values(this.planos)) for (const e of n.querySelectorAll('[data-ir]')) { e.classList.toggle('aqui', e.dataset.ir === id && !!e.dataset.amb); if (e.tagName === 'BUTTON') e.setAttribute('aria-current', e.dataset.ir === id) } }
  // ---------------------------------------------------------------- estado
  estado(s) {
    const pr = (sel, k, v) => { for (const b of this.r.querySelectorAll(sel)) b.setAttribute('aria-pressed', b.dataset[k] === v) }; pr('[data-modo]', 'modo', s.tour ? 'tour' : s.modo); pr('[data-hora]', 'hora', s.hora); pr('[data-nivel]', 'nivel', s.nivel); this.q('#camadas').hidden = s.modo !== 'corte' || this.cena.pavs.length < 2
    for (const [k, v] of [['luzes', s.luzes], ['medir', s.medir], ['muro', s.muro]]) this.q(`[data-ac=${k}]`)?.setAttribute('aria-pressed', !!v); const mu = this.q('[data-ac=muro]'); if (mu) mu.hidden = s.modo === 'int'; document.body.classList.toggle('andando', s.modo === 'int' && !s.tour); this.q('#planta').classList.toggle('some', !!s.tour); this.r.classList.toggle('tour', !!s.tour)
  }
  onde(t) { const p = this.q('#marca p'); if (p.textContent !== t) p.textContent = t }
  legenda(t, s, ms = 3800) { const l = this.q('#legenda'); clearTimeout(this.tl); if (!t) { l.classList.remove('on'); return } l.children[0].textContent = t; l.children[1].textContent = s ?? ''; l.classList.add('on'); if (ms) this.tl = setTimeout(() => l.classList.remove('on'), ms) }
  dica(t, ms = 5200) { const d = this.q('#dica'); clearTimeout(this.td); if (!t) { d.classList.remove('on'); return } d.textContent = t; d.classList.add('on'); if (ms) this.td = setTimeout(() => d.classList.remove('on'), ms) }
  medida(p, t) { const m = this.q('#medida'); if (!p) { m.style.display = 'none'; return } m.style.display = 'block'; m.style.left = p.x + 'px'; m.style.top = p.y + 'px'; m.textContent = t }
  /** Etiquetas flutuantes: lista de {id, nome, x, y, on} em pixels */
  etiquetas(L) {
    const c = this.q('#etiquetas'), vivos = new Set(); for (const e of L) { vivos.add(e.id); let n = this.etiq.get(e.id); if (!n) { n = el(`<button class="etq" data-ir="${e.id}">${e.nome}</button>`); c.append(n); this.etiq.set(e.id, n) } n.style.transform = `translate(-50%,-50%) translate(${e.x.toFixed(1)}px,${e.y.toFixed(1)}px)`; n.classList.toggle('on', e.on) }
    for (const [k, n] of this.etiq) if (!vivos.has(k)) { n.remove(); this.etiq.delete(k) }
  }
  joystick() { const j = this.q('#joy'), b = j.firstElementChild; let id = null; const mv = (e) => { const r = j.getBoundingClientRect(); let x = (e.clientX - r.left) / r.width * 2 - 1, y = (e.clientY - r.top) / r.height * 2 - 1; const n = Math.hypot(x, y); if (n > 1) { x /= n; y /= n } b.style.transform = `translate(${x * 38}px,${y * 38}px)`; this.ac.joy(x, y) }, fim = (e) => { if (e.pointerId !== id) return; id = null; b.style.transform = ''; this.ac.joy(0, 0) }
    j.addEventListener('pointerdown', (e) => { id = e.pointerId; j.setPointerCapture(id); mv(e) }); j.addEventListener('pointermove', (e) => { if (e.pointerId === id) mv(e) }); j.addEventListener('pointerup', fim); j.addEventListener('pointercancel', fim) }
  // ---------------------------------------------------------------- ficha do projeto
  info() {
    if (!this.dlg) {
      const A = this.cena.apres, cred = [...A.creditos, ...(N.creditos ?? [])], tab = (p) => { const l = this.cena.ambientes.filter((a) => a.andar === p.id && a.area).map((a) => `<tr><td>${a.nome}</td><td>${m2(a.area)}</td></tr>`).join(''); return l ? `<h3>Ambientes: ${p.nome}</h3><table>${l}</table>` : '' }
      this.dlg = el(`<dialog aria-labelledby="dlg-t"><button class="x" aria-label="Fechar">${ic('x')}</button><h2 id="dlg-t">${A.nome}</h2>${(A.texto || A.resumo).split('\n').filter(Boolean).map((t) => `<p>${t}</p>`).join('')}
      <dl>${A.ficha.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl>${this.pavs.map(tab).join('')}
      <h3>O que é do projeto e o que é proposta</h3><p>${A.nota}</p>
      <h3>Como navegar</h3><p>Arraste para olhar em volta. No interior, clique no piso para caminhar ou use <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd>; <kbd>Shift</kbd> acelera e a roda do mouse aproxima. No celular, use o controle circular. Outros atalhos: <kbd>1</kbd> a <kbd>5</kbd> trocam o modo, <kbd>L</kbd> luzes, <kbd>P</kbd> planta, <kbd>M</kbd> medir, <kbd>H</kbd> ocultar controles, <kbd>F</kbd> tela cheia, <kbd>N</kbd> narração do tour.</p>
      <h3>Créditos</h3><p>${cred.join(' ')}</p></dialog>`)
      document.body.append(this.dlg); this.dlg.addEventListener('click', (e) => { if (e.target === this.dlg || e.target.closest('.x')) this.dlg.close() })
    } this.dlg.showModal(); this.dlg.scrollTop = 0
  }
}
