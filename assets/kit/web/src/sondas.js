import * as THREE from 'three'

/** Sondas de reflexo por ambiente: capturadas no proprio navegador e refeitas quando a luz muda. */
export class Sondas {
  constructor(renderer, scene, zonas, cena, tam) {
    this.r = renderer; this.s = scene; this.pm = new THREE.PMREMGenerator(renderer); this.pm.compileCubemapShader(); this.tam = tam; this.z = new Map(); this.fila = []
    this.rt = new THREE.WebGLCubeRenderTarget(tam, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); this.cam = new THREE.CubeCamera(.05, 900, this.rt); this.ocultar = []
    for (const [k, u] of Object.entries(zonas)) if (cena.sondas[k]) this.z.set(k, { u, alvo: null, pos: u.sonda.value })
  }
  pede(ordem) { this.fila = ordem.filter((k) => this.z.has(k)) }
  /** `antes(k)` prepara a cena para a captura e devolve a funcao que a restaura. Atualiza uma sonda; devolve false quando a fila acaba. */
  passo() {
    const k = this.fila.shift(); if (!k) return false; const z = this.z.get(k), vis = this.ocultar.map((o) => o.visible); for (const o of this.ocultar) o.visible = false; const volta = this.antes(k)
    this.cam.position.copy(z.pos); this.cam.updateMatrixWorld(); this.cam.update(this.r, this.s); volta(); this.ocultar.forEach((o, i) => { o.visible = vis[i] })
    z.alvo = this.pm.fromCubemap(this.rt.texture, z.alvo); z.novo = true; z.u.maxLod.value = z.alvo.texture.mipmaps.length - 1; z.u.env.value = z.alvo.texture; return true
  }
}
