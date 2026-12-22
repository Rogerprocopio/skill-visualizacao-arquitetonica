import M from './narracao.json'

/** Narração do tour. Um só elemento de áudio, liberado no clique (exigência do iPhone); as falas são baixadas uma parada antes. */
export class Voz {
  constructor(versao) {
    this.v = versao; this.a = new Audio(); this.a.preload = 'auto'; this.url = {}; this.n = 0; this.rolando = false; this.erro = null
    try { this.ligada = localStorage.getItem('narracao') !== '0' } catch { this.ligada = true }
    this.a.muted = !this.ligada; this.a.addEventListener('ended', () => { this.rolando = false }); this.a.addEventListener('error', () => { this.rolando = false })
    document.addEventListener('visibilitychange', () => { if (!this.rolando) return; if (document.hidden) this.a.pause(); else { this.pos = -1; this.a.play().catch(() => { this.rolando = false }) } })
  }
  /** chamar dentro do clique, antes de qualquer espera */
  libera() {
    if (!this.mudo) { const b = new Uint8Array(844), d = new DataView(b.buffer), t = (o, s) => { for (let i = 0; i < 4; i++) b[o + i] = s.charCodeAt(i) }; t(0, 'RIFF'); d.setUint32(4, 836, true); t(8, 'WAVE'); t(12, 'fmt '); d.setUint32(16, 16, true); d.setUint16(20, 1, true); d.setUint16(22, 1, true); d.setUint32(24, 8000, true); d.setUint32(28, 8000, true); d.setUint16(32, 1, true); d.setUint16(34, 8, true); t(36, 'data'); d.setUint32(40, 800, true); b.fill(128, 44); this.mudo = URL.createObjectURL(new Blob([b], { type: 'audio/wav' })) }
    this.n++; this.rolando = false; this.a.src = this.mudo; this.a.play().catch(() => {})
  }
  prepara(id) { const f = M.falas[id]; if (!f) return Promise.resolve(null); return this.url[id] ??= fetch(`${import.meta.env.BASE_URL}voz/${f.a}?v=${this.v}`).then((r) => { if (!r.ok) throw new Error(r.status); return r.blob() }).then((b) => URL.createObjectURL(b)).catch(() => { delete this.url[id]; return null }) }
  duracao(id) { return this.ligada ? M.falas[id]?.s ?? 0 : 0 }
  async toca(id) {
    const n = ++this.n; this.erro = null; this.rolando = !!M.falas[id]; const u = await this.prepara(id); if (n !== this.n) return; if (!u) { this.rolando = false; return }
    this.a.src = u; this.a.muted = !this.ligada; try { await this.a.play() } catch (e) { if (n === this.n) { this.rolando = false; this.erro = e.name } }
  }
  /** a parada espera por ela enquanto houver fala audível; áudio emperrado por 2 s (saída de som caiu, aparelho ocupado) deixa de contar */
  falando() { if (!this.ligada || !this.rolando) return false; const c = this.a.currentTime, n = performance.now(); if (c !== this.pos) { this.pos = c; this.posT = n } return n - this.posT < 2000 }
  para() { this.n++; this.rolando = false; this.a.pause() }
  alterna() { this.ligada = !this.ligada; this.a.muted = !this.ligada; try { localStorage.setItem('narracao', this.ligada ? '1' : '0') } catch { /* navegação privada */ } return this.ligada }
}
