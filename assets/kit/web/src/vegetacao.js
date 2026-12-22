import * as THREE from 'three'
import { U, LM } from './materiais.js'

/** Gramado: tufos instanciados; cada tufo le a luz do proprio solo no lightmap (sombras identicas as do terreno). */
export function criaGrama(cena, fracao, cor = [.107, .171, .037]) {
  const { n, lo, hi } = cena.grama, N = Math.floor(n * fracao), q = cena.gramaDados, pos = new Float32Array(N * 3), luz = new Float32Array(N * 2)
  for (let i = 0; i < N; i++) { for (let c = 0; c < 3; c++) pos[i * 3 + c] = lo[c] + q[i * 5 + c] / 65535 * (hi[c] - lo[c]); luz[i * 2] = q[i * 5 + 3] / 65535; luz[i * 2 + 1] = q[i * 5 + 4] / 65535 }
  const P = [], A = [], I = [], L = 6; let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647
  for (let k = 0; k < L; k++) { const a = r() * 6.283, d = r() * .035, h = .6 + r() * .5, w = .0048, inc = .25 + r() * .5, ca = Math.cos(a), sa = Math.sin(a), b = P.length / 3; for (const [t, ww] of [[0, 1], [.5, .85], [1, 0]]) { const o = d + inc * t * t * .045; for (const sg of ww ? [-1, 1] : [0]) { P.push(ca * o - sa * w * ww * sg, h * t * (1 - .12 * t), sa * o + ca * w * ww * sg); A.push(t) } } I.push(b, b + 1, b + 2, b + 1, b + 3, b + 2, b + 2, b + 3, b + 4) }
  const aP = new THREE.Float32BufferAttribute(P, 3), aT = new THREE.Float32BufferAttribute(A, 1), aI = new THREE.Uint16BufferAttribute(I, 1), trechos = new Map()
  for (let i = 0; i < N; i++) { const k = Math.floor(pos[i * 3] / 4) + ',' + Math.floor(pos[i * 3 + 2] / 4); let T = trechos.get(k); if (!T) trechos.set(k, T = []); T.push(i) }   // trechos de 4 m: so se desenham os que estao a vista
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { lmDia: LM.A3.dia, lmTarde: LM.A3.tarde, lmArt: LM.A3.art, peso: U.peso, lua: U.lua, tempo: U.tempo, vento: U.vento, expo: U.expoExt, cor: { value: new THREE.Vector3(...cor) } },
    vertexShader: /* glsl */`in float t; in vec3 ip; in vec2 iu; uniform sampler2D lmDia; uniform sampler2D lmTarde; uniform sampler2D lmArt; uniform vec4 peso; uniform vec3 lua; uniform float tempo; uniform float vento; out vec3 vC; uniform vec3 cor;
    float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)))*43758.5453); }
    void main(){ float a = h(ip.xz)*6.283, k = .75+.6*h(ip.zx+3.); float d = distance(cameraPosition, ip); float dentro = 1.-smoothstep(16., 26., d); vec3 p = position; p.xz = mat2(cos(a), sin(a), -sin(a), cos(a))*p.xz; p.y *= .062*k; p *= dentro; p.xz *= 1.+smoothstep(4., 16., d)*1.6; p.x += t*t*vento*.006*sin(tempo*1.8+ip.x*2.+ip.z*1.3); 
      vec3 D = textureLod(lmDia, iu, 0.).rgb, T = textureLod(lmTarde, iu, 0.).rgb, A = textureLod(lmArt, iu, 0.).rgb; vec3 E = D*(peso.x+peso.w*lua)+T*peso.y+A*peso.z; float v = h(ip.xz+9.); vC = cor*mix(vec3(.85, .92, .8), vec3(1.55, 1.25, .95), v*v)*E*mix(.42, 1.35, t); gl_Position = projectionMatrix*viewMatrix*vec4(ip+p, 1.); }`,
    fragmentShader: `precision highp float; in vec3 vC; uniform float expo; out vec4 saida; void main(){ saida = vec4(vC*expo, 1.); }` })
  const o = new THREE.Group(); o.name = 'grama'
  for (const T of trechos.values()) {
    const p = new Float32Array(T.length * 3), u = new Float32Array(T.length * 2), cx = new THREE.Box3(), v = new THREE.Vector3(); T.forEach((i, j) => { p.set(pos.subarray(i * 3, i * 3 + 3), j * 3); u.set(luz.subarray(i * 2, i * 2 + 2), j * 2); cx.expandByPoint(v.fromArray(pos, i * 3)) })
    const g = new THREE.InstancedBufferGeometry(); g.setAttribute('position', aP); g.setAttribute('t', aT); g.setIndex(aI); g.setAttribute('ip', new THREE.InstancedBufferAttribute(p, 3)); g.setAttribute('iu', new THREE.InstancedBufferAttribute(u, 2)); g.instanceCount = T.length; g.boundingSphere = cx.getBoundingSphere(new THREE.Sphere()); g.boundingSphere.radius += .2; g.boundingBox = cx; o.add(new THREE.Mesh(g, m))
  }
  o.userData.perto = (c) => { for (const t of o.children) t.visible = t.geometry.boundingSphere.center.distanceTo(c) < 26.5 + t.geometry.boundingSphere.radius }   // o shader ja apaga a grama alem de 26 m
  return o
}

/** Entorno distante: encosta que continua o terreno natural ate as serras + arvores instanciadas. */
export function criaHorizonte(H) {
  const [X0, Y0, X1, Y1] = H.lim, B = H.borda, cx0 = (X0 + X1) / 2, cy0 = (Y0 + Y1) / 2, corCampo = H.cor.map((c) => c * .9), [ry, rh] = H.rua ?? [0, -1]
  /** cota da borda do terreno no ponto (x, y) do perimetro */
  const base = (x, y) => { const d = [Math.abs(y - Y0), Math.abs(x - X1), Math.abs(y - Y1), Math.abs(x - X0)], s = d.indexOf(Math.min(...d)), f = [(x - X0) / (X1 - X0), (y - Y0) / (Y1 - Y0), (X1 - x) / (X1 - X0), (Y1 - y) / (Y1 - Y0)][s], t = (s + Math.min(Math.max(f, 0), 1)) * 32, i = Math.floor(t), k = t - i; return B[i % 128] * (1 - k) + B[(i + 1) % 128] * k }
  const n1 = (x, y) => Math.sin(x * .021 + 1.3) * Math.cos(y * .017 - .4) + .5 * Math.sin(x * .047 - y * .039) + .25 * Math.sin(x * .11 + y * .083), alt = (x, y) => { const cx = Math.min(Math.max(x, X0), X1), cy = Math.min(Math.max(y, Y0), Y1), d = Math.hypot(x - cx, y - cy), k = 1 - Math.exp(-d / 45); return base(cx, cy) + n1(x, y) * 5 * k * Math.min(d / 60, 1) - 3 * k - d * .015 }
  const A = 128, R = 26, P = [], C = [], I = []; const per = []
  for (let i = 0; i < A; i++) { const t = i / A * 4, s = Math.floor(t), f = t - s; per.push(s === 0 ? [X0 + (X1 - X0) * f, Y0] : s === 1 ? [X1, Y0 + (Y1 - Y0) * f] : s === 2 ? [X1 - (X1 - X0) * f, Y1] : [X0, Y1 - (Y1 - Y0) * f]) }
  for (let j = 0; j <= R; j++) for (let i = 0; i < A; i++) { const [px, py] = per[i], cx = cx0, cy = cy0, k = j === 0 ? .985 : 1 + Math.pow(j / R, 2.4) * 13, x = cx + (px - cx) * k, y = cy + (py - cy) * k, z = j === 0 ? base(px, py) - .25 : alt(x, y); P.push(x, z, -y); const v = .9 + .13 * n1(x * 2.3, y * 2.1), rua = Math.abs(y - ry) < rh; C.push(...(rua ? [.075, .075, .077] : [corCampo[0] * v, corCampo[1] * v, corCampo[2] * v])) }
  for (let j = 0; j < R; j++) for (let i = 0; i < A; i++) { const a = j * A + i, b = j * A + (i + 1) % A, c = a + A, d = b + A; I.push(a, b, d, a, d, c) }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('cor', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); g.computeVertexNormals(); if (g.attributes.normal.getY(A * 8) < 0) { g.index.array.reverse(); g.computeVertexNormals() }
  const m = new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, side: THREE.DoubleSide, uniforms: { peso: U.peso, sol: U.sol, expo: U.expoExt, neblina: U.neblina, neblinaD: U.neblinaD }, vertexShader: 'in vec3 cor; out vec3 vC; out vec3 vP; out vec3 vN; void main(){ vC = cor; vP = position; vN = normal; gl_Position = projectionMatrix*viewMatrix*vec4(position, 1.); }',
    fragmentShader: `precision highp float; in vec3 vC; in vec3 vP; in vec3 vN; uniform vec4 peso; uniform vec3 sol; uniform float expo; uniform vec3 neblina; uniform float neblinaD; out vec4 saida; float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)))*43758.5453); } float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h(i), h(i+vec2(1, 0)), f.x), mix(h(i+vec2(0, 1)), h(i+vec2(1, 1)), f.x), f.y); }
    void main(){ vec3 N = normalize(vN); if (N.y < 0.) N = -N; float s = max(dot(N, sol), 0.); vec3 E = peso.x*(vec3(1.24, 1.16, 1.05)*s+vec3(.80, .92, 1.08))+peso.y*(vec3(.76, .43, .21)*s+vec3(.42, .38, .42))+peso.w*vec3(.5, .7, 1.)+peso.z*.004; float v = .80+.25*n(vP.xz*.35)+.2*n(vP.xz*1.7); float d = distance(cameraPosition, vP); vec3 c = mix(neblina, vC*E*v, exp(-max(d-25., 0.)*neblinaD)); saida = vec4(c*expo, 1.); }` })
  const o = new THREE.Mesh(g, m); o.name = 'horizonte'
  const extras = []; let s = 11; const r = () => (s = (s * 48271) % 2147483647) / 2147483647
  if (H.arvores) for (let i = 0; i < 90 && extras.length < 60; i++) { const a = r() * 6.283, d = 62 + Math.pow(r(), 1.3) * 190, x = cx0 + Math.cos(a) * d, y = cy0 + Math.sin(a) * d; if (Math.abs(y - ry) < rh + 7 || (x > X0 && x < X1 && y > Y0 && y < Y1)) continue; extras.push({ p: ['arvore_a', 'arvore_b', 'arvore_c'][Math.floor(r() * 3)], pos: [x, y, alt(x, y) - .2], e: 1 + r() * .7 }) }
  return [o, extras]
}
