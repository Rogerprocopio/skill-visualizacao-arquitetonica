import * as THREE from 'three'
const FINAL = {
  uniforms: { tDiffuse: { value: null }, tBrilho: { value: null }, brilho: { value: .06 }, wb: { value: new THREE.Vector3(1, 1, 1) }, sat: { value: 1.14 }, contraste: { value: 1.12 }, vinheta: { value: .12 }, tempo: { value: 0 }, veu: { value: 0 } },
  vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
  fragmentShader: /* glsl */`varying vec2 vUv; uniform sampler2D tDiffuse; uniform sampler2D tBrilho; uniform float brilho; uniform vec3 wb; uniform float sat, contraste, vinheta, tempo, veu;
  vec3 curva(vec3 x){ vec3 x2 = x*x, x4 = x2*x2; return 15.5*x4*x2-40.14*x4*x+31.96*x4-6.868*x2*x+.4298*x2+.1191*x-.00232; }
  vec3 agx(vec3 c){ const mat3 A = mat3(.856627153315983, .137318972929847, .11189821299995, .0951212405381588, .761241990602591, .0767994186031903, .0482516061458583, .101439036467562, .811302368396859), Z = mat3(1.1271005818144368, -.1413297634984383, -.14132976349843826, -.11060664309660323, 1.157823702216272, -.11060664309660294, -.016493938717834573, -.016493938717834257, 1.2519364065950405);
    const mat3 P = mat3(.6274, .0691, .0164, .3293, .9195, .0880, .0433, .0113, .8956), Q = mat3(1.6605, -.1246, -.0182, -.5876, 1.1329, -.1006, -.0728, -.0083, 1.1187);
    c = A*(P*c); c = clamp((log2(max(c, 1e-10))+12.47393)/(4.026069+12.47393), 0., 1.); c = curva(c); float l = dot(c, vec3(.2126, .7152, .0722)); c = l+sat*(c-l); c = Z*c; c = pow(max(vec3(0.), c), vec3(2.2)); return clamp(Q*c, 0., 1.); }
  void main(){ vec3 c = agx((texture2D(tDiffuse, vUv).rgb+texture2D(tBrilho, vUv).rgb*brilho)*wb); c = mix(c*12.92, 1.055*pow(c, vec3(1./2.4))-.055, step(.0031308, c)); c = clamp((c-.5)*contraste+.5+.004, 0., 1.);
    vec2 q = vUv-.5; c *= 1.-vinheta*smoothstep(.25, .95, dot(q, q)*2.2); c += (fract(sin(dot(gl_FragCoord.xy+fract(tempo)*61., vec2(12.9898, 78.233)))*43758.5453)-.5)/255.*1.6; gl_FragColor = vec4(mix(c, vec3(.035, .036, .038), veu), 1.); }`,
}
const QUAD = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }'
const DESCE = 'varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float corte; void main(){ vec3 c = vec3(0.); for (int i = 0; i < 4; i++) { vec2 d = vec2(i % 2 == 0 ? -1. : 1., i < 2 ? -1. : 1.); vec3 s = min(texture2D(t, vUv+d*px).rgb, vec3(12.)); if (corte > 0.) { float l = max(s.r, max(s.g, s.b)); s *= smoothstep(corte, corte*1.6, l)/(1.+l*.12); } c += s; } gl_FragColor = vec4(c*.25, 1.); }'
const SOBE = 'varying vec2 vUv; uniform sampler2D t; uniform vec2 px; uniform float k; void main(){ vec3 c = texture2D(t, vUv).rgb*4.; for (int i = -1; i <= 1; i += 2) { c += texture2D(t, vUv+vec2(px.x*float(i), 0.)).rgb*2.+texture2D(t, vUv+vec2(0., px.y*float(i))).rgb*2.; for (int j = -1; j <= 1; j += 2) c += texture2D(t, vUv+px*vec2(float(i), float(j))).rgb; } gl_FragColor = vec4(c/16.*k, 1.); }'
/** Cena em HDR com MSAA (so nela) -> brilho em piramide -> tom AgX e acabamento, direto na tela. */
export class Pos {
  constructor(renderer, scene, camera) {
    this.r = renderer; this.s = scene; this.c = camera; this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 4 }); this.n = []; for (let i = 0; i < 6; i++) this.n.push(new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false }))
    const sh = (f, u, x = {}) => new THREE.ShaderMaterial({ vertexShader: QUAD, fragmentShader: f, uniforms: u, depthTest: false, depthWrite: false, ...x }); this.desce = sh(DESCE, { t: { value: null }, px: { value: new THREE.Vector2() }, corte: { value: 0 } }); this.sobe = sh(SOBE, { t: { value: null }, px: { value: new THREE.Vector2() }, k: { value: 1 } }, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, transparent: true }); this.fim = sh(FINAL.fragmentShader, FINAL.uniforms); this.u = FINAL.uniforms
    this.q = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)).setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2)), this.fim); this.q.frustumCulled = false; this.sq = new THREE.Scene(); this.sq.matrixWorldAutoUpdate = false; this.sq.add(this.q); this.cq = new THREE.Camera()
  }
  tamanho(w, h, dpr) { let a = Math.max(8, Math.floor(w * dpr)), b = Math.max(8, Math.floor(h * dpr)); this.rt.setSize(a, b); for (const n of this.n) { a = Math.max(2, a >> 1); b = Math.max(2, b >> 1); n.setSize(a, b) } }
  passa(m, alvo) { this.q.material = m; this.r.setRenderTarget(alvo); this.r.render(this.sq, this.cq) }
  desenha(t) {
    const r = this.r, ac = r.autoClear; r.setRenderTarget(this.rt); r.clear(); r.render(this.s, this.c); r.autoClear = false; let e = this.rt; const d = this.desce.uniforms, s = this.sobe.uniforms
    for (const [i, n] of this.n.entries()) { d.t.value = e.texture; d.px.value.set(.5 / n.width, .5 / n.height); d.corte.value = i ? 0 : 1.25; this.passa(this.desce, n); e = n }
    for (let i = this.n.length - 2; i >= 0; i--) { const m = this.n[i + 1]; s.t.value = m.texture; s.px.value.set(1 / m.width, 1 / m.height); s.k.value = .85; this.passa(this.sobe, this.n[i]) }
    this.u.tDiffuse.value = this.rt.texture; this.u.tBrilho.value = this.n[0].texture; this.u.tempo.value = t; this.passa(this.fim, null); r.autoClear = ac
  }
}
