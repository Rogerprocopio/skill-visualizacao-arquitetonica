import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { v3 } from './dados.js'

const suave = (t) => t * t * t * (t * (6 * t - 15) + 10), OLHO = 1.6, RAIO = .24
export class Navegacao {
  constructor(camera, dom, cena) {
    this.cam = camera; this.dom = dom; this.cena = cena; this.modo = 'ext'; this.yaw = 0; this.pitch = 0; this.p = new THREE.Vector3(); this.vel = new THREE.Vector2(); this.teclas = new Set(); this.joy = new THREE.Vector2(); this.alvoY = 0; this.alvoP = 0; this.destino = null; this.voo = null; this.interagiu = 0
    this.o = new OrbitControls(camera, dom); Object.assign(this.o, { enableDamping: true, dampingFactor: .055, rotateSpeed: .55, zoomSpeed: .8, panSpeed: .7, minDistance: 5, maxDistance: 62, maxPolarAngle: 1.535, screenSpacePanning: false, zoomToCursor: false }); this.o.addEventListener('start', () => { this.interagiu = performance.now(); this.o.autoRotate = false; this.aoMexer?.() })
    this.ligaTeclado(); this.ligaPonteiro()
  }
  ligaTeclado() {
    const m = { KeyW: 'f', ArrowUp: 'f', KeyS: 't', ArrowDown: 't', KeyA: 'e', KeyD: 'd', ArrowLeft: 'ge', ArrowRight: 'gd', KeyQ: 'ge', KeyE: 'gd', ShiftLeft: 'c', ShiftRight: 'c' }
    addEventListener('keydown', (e) => { if (e.target.closest?.('input,textarea') || e.metaKey || e.ctrlKey) return; const k = m[e.code]; if (k && this.modo === 'int') { this.teclas.add(k); this.destino = null; if (k !== 'c') { e.preventDefault(); this.aoMexer?.() } } })
    addEventListener('keyup', (e) => { const k = m[e.code]; if (k) this.teclas.delete(k) }); addEventListener('blur', () => this.teclas.clear())
  }
  ligaPonteiro() {
    let id = null, x = 0, y = 0, x0 = 0, y0 = 0, t0 = 0; const d = this.dom
    d.addEventListener('pointerdown', (e) => { x0 = x = e.clientX; y0 = y = e.clientY; t0 = performance.now(); if (this.modo !== 'int' || id !== null) return; id = e.pointerId; d.setPointerCapture(id); this.aoMexer?.() })
    d.addEventListener('pointermove', (e) => { if (e.pointerId !== id) return; const k = (e.pointerType === 'touch' ? .0042 : .0029) * (this.cam.fov / 65); this.alvoY += (e.clientX - x) * k; this.alvoP = THREE.MathUtils.clamp(this.alvoP + (e.clientY - y) * k, -1.35, 1.35); x = e.clientX; y = e.clientY })
    const fim = (e) => { if (e.pointerId === id) id = null; if (e.type === 'pointerup' && Math.hypot(e.clientX - x0, e.clientY - y0) < 6 && performance.now() - t0 < 350) this.aoClicar?.(e) }; d.addEventListener('pointerup', fim); d.addEventListener('pointercancel', fim)
    d.addEventListener('wheel', (e) => { if (this.modo !== 'int') return; e.preventDefault(); this.zoom = THREE.MathUtils.clamp((this.zoom ?? 1) * Math.exp(-e.deltaY * .0012), .75, 2.6) }, { passive: false })
  }
  // ---------------------------------------------------------------- piso e colisao (coordenadas do modelo)
  piso(x, y, z, sobe = .5) {
    let m = -Infinity
    for (const s of this.cena.superficies) { if (x < s[0] || x > s[2] || y < s[1] || y > s[3]) continue; const u = (x - s[0]) / (s[2] - s[0]), v = (y - s[1]) / (s[3] - s[1]), h = (s[4] * (1 - u) + s[5] * u) * (1 - v) + (s[7] * (1 - u) + s[6] * u) * v; if (h <= z + sobe && h > m) m = h }
    return m
  }
  resolve(q, z) {
    for (let it = 0; it < 3; it++) for (const b of this.cena.obst ?? this.cena.obstaculos) {
      if (b[5] < z + .36 || b[2] > z + 1.75) continue; const cx = Math.min(Math.max(q.x, b[0]), b[3]), cy = Math.min(Math.max(q.y, b[1]), b[4]); let dx = q.x - cx, dy = q.y - cy; const d2 = dx * dx + dy * dy
      if (d2 >= RAIO * RAIO) continue
      if (d2 > 1e-9) { const d = Math.sqrt(d2); q.x = cx + dx / d * RAIO; q.y = cy + dy / d * RAIO } else { const f = [q.x - b[0], b[3] - q.x, q.y - b[1], b[4] - q.y], i = f.indexOf(Math.min(...f)); if (i === 0) q.x = b[0] - RAIO; else if (i === 1) q.x = b[3] + RAIO; else if (i === 2) q.y = b[1] - RAIO; else q.y = b[4] + RAIO }
    }
    return q
  }
  livre(x, y, z) { const q = this.resolve(new THREE.Vector2(x, y), z); return Math.hypot(q.x - x, q.y - y) < .02 }
  /** cota do terreno (grade grossa vinda do projeto) */
  solo(x, y) {
    const S = this.cena.solo, [nx, ny] = S.n, u = Math.min(Math.max((x - S.x[0]) / (S.x[1] - S.x[0]), 0), 1) * (nx - 1), v = Math.min(Math.max((y - S.y[0]) / (S.y[1] - S.y[0]), 0), 1) * (ny - 1), i = Math.min(Math.floor(u), nx - 2), j = Math.min(Math.floor(v), ny - 2), a = u - i, b = v - j, z = (p, q) => S.z[q * nx + p]
    return (z(i, j) * (1 - a) + z(i + 1, j) * a) * (1 - b) + (z(i, j + 1) * (1 - a) + z(i + 1, j + 1) * a) * b
  }
  /** Camera externa: mantem acima do terreno e por cima das casas vizinhas. Devolve true se precisou subir. */
  sobe(p) {
    const x = p.x, y = -p.z; let m = this.solo(x, y) + .9
    for (const [x0, y0, x1, y1, t] of this.cena.vizinhas ?? []) { const d = Math.hypot(Math.max(x0 - x, x - x1, 0), Math.max(y0 - y, y - y1, 0)); m = Math.max(m, t + 1 - d * 1.8) }
    if (p.y >= m) return false; p.y = m; return true
  }
  // ---------------------------------------------------------------- modos
  olha(pos, alvo) { const d = alvo.clone().sub(pos).normalize(); this.alvoY = this.yaw = Math.atan2(-d.x, -d.z); this.alvoP = this.pitch = Math.asin(THREE.MathUtils.clamp(d.y, -1, 1)) }
  /** vista = [x, y, z do olho, x, y, z do alvo] em coordenadas do modelo */
  pousa(v) { this.modo = 'int'; this.o.enabled = false; this.voo = null; this.destino = null; this.zoom = 1; this.vel.set(0, 0); const z = this.piso(v[0], v[1], v[2] - OLHO, .6); this.p.set(v[0], v[1], z > -99 ? z : v[2] - OLHO); this.zs = this.p.z; this.olha(v3(v[0], v[1], this.p.z + OLHO), v3(v[3], v[4], v[5])); this.aplica() }
  orbita(pos, alvo, op = {}) { this.modo = op.modo ?? 'ext'; this.voo = null; Object.assign(this.o, { enabled: true, minDistance: op.min ?? 5, maxDistance: op.max ?? 62, maxPolarAngle: op.polar ?? 1.535 }); this.cam.position.copy(pos); this.o.target.copy(alvo); this.o.update() }
  voa(pos, alvo, op = {}) {
    return new Promise((ok) => { const a = this.cam.position.clone(), qa = this.cam.quaternion.clone(), m = new THREE.Matrix4().lookAt(pos, alvo, new THREE.Vector3(0, 1, 0)), qb = new THREE.Quaternion().setFromRotationMatrix(m), d = a.distanceTo(pos); this.o.enabled = false; this.voo = { a, b: pos.clone(), qa, qb, alvo: alvo.clone(), t: 0, dur: op.dur ?? THREE.MathUtils.clamp(.8 + d * .055, 1.1, 2.6), arco: op.arco ?? 0, op, ok } })
  }
  aplica() { this.cam.position.set(this.p.x, this.zs + OLHO, -this.p.y); this.cam.rotation.set(this.pitch, this.yaw, 0, 'YXZ') }
  passo(dt) {
    if (this.voo) {
      const v = this.voo; v.t = Math.min(1, v.t + dt / v.dur); const k = suave(v.t); this.cam.position.lerpVectors(v.a, v.b, k); this.cam.position.y += Math.sin(Math.PI * k) * v.arco; if (!v.op.int) this.sobe(this.cam.position); this.cam.quaternion.slerpQuaternions(v.qa, v.qb, k)
      if (v.t >= 1) { this.voo = null; if (v.op.int) this.pousa(v.op.int); else this.orbita(v.b, v.alvo, v.op); v.ok() } return
    }
    if (this.modo !== 'int') { this.o.update(dt); if (this.sobe(this.cam.position)) this.cam.lookAt(this.o.target); return }
    const T = this.teclas, g = ((T.has('ge') ? 1 : 0) - (T.has('gd') ? 1 : 0)) * 1.7 * dt; this.alvoY += g; const s = 1 - Math.exp(-dt * 16); this.yaw += (this.alvoY - this.yaw) * s; this.pitch += (this.alvoP - this.pitch) * s
    let f = (T.has('f') ? 1 : 0) - (T.has('t') ? 1 : 0) - this.joy.y, l = (T.has('d') ? 1 : 0) - (T.has('e') ? 1 : 0) + this.joy.x; const c = Math.cos(this.yaw), sn = Math.sin(this.yaw); let vx = -sn * f + c * l, vy = c * f + sn * l; const n = Math.hypot(vx, vy)
    if (n > .02) this.destino = null; let max = T.has('c') ? 3.6 : 1.95
    if (this.destino) { const dx = this.destino.x - this.p.x, dy = this.destino.y - this.p.y, d = Math.hypot(dx, dy); if (d < .08 || this.preso > .45) { this.destino = null; this.preso = 0; vx = vy = 0 } else { max = Math.min(2.7, .5 + d * 2.2); vx = dx / d; vy = dy / d } } else if (n > 1) { vx /= n; vy /= n }
    const a = 1 - Math.exp(-dt * 9); this.vel.x += (vx * max - this.vel.x) * a; this.vel.y += (vy * max - this.vel.y) * a
    const q = new THREE.Vector2(this.p.x + this.vel.x * dt, this.p.y + this.vel.y * dt); this.resolve(q, this.p.z); const z = this.piso(q.x, q.y, this.p.z)
    if (this.destino) this.preso = Math.hypot(q.x - this.p.x, q.y - this.p.y) < .25 * dt ? (this.preso ?? 0) + dt : 0
    if (z > -99 && this.p.z - z < 1.3) this.p.set(q.x, q.y, z); this.zs += (this.p.z - this.zs) * (1 - Math.exp(-dt * 11)); this.aplica()
  }
}
