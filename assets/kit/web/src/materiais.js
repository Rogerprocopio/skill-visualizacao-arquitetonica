import * as THREE from 'three'

const preto = new THREE.DataTexture(new Uint16Array([0, 0, 0, 15360]), 1, 1, THREE.RGBAFormat, THREE.HalfFloatType); preto.needsUpdate = true
const branco = new THREE.DataTexture(new Uint8Array([255, 255, 255, 255]), 1, 1); branco.needsUpdate = true
/** Uniforms compartilhados por toda a cena. peso = (dia, tarde, artificial, luar) */
export const U = {
  peso: { value: new THREE.Vector4(1, 0, 0, 0) }, lua: { value: new THREE.Color(.60, .76, 1) }, expo: { value: 1 }, expoExt: { value: 1 }, tempo: { value: 0 }, vento: { value: 1 }, semEnv: { value: 1 }, sol: { value: new THREE.Vector3(0, 1, 0) },
  solCor: { value: new THREE.Color(1, 1, 1) }, neblina: { value: new THREE.Color(.6, .7, .8) }, neblinaD: { value: .0011 }, envForca: { value: 1 }, agua: { value: -4.36 },
}
export const LM = {}; for (const a of ['A0', 'A1', 'A2', 'A3', 'A4']) LM[a] = { dia: { value: preto }, tarde: { value: preto }, art: { value: preto } }

const LUZ = /* glsl */`
uniform vec4 peso; uniform vec3 lua;
vec3 mistura(vec3 d, vec3 t, vec3 a){ return d*(peso.x+peso.w*lua)+t*peso.y+a*peso.z; }
vec3 rgbe(vec4 c){ return c.rgb*exp2(c.a*255.-128.); }`
const VERT = /* glsl */`
#ifdef LMAP
in vec2 uv1; centroid out vec2 vLm;
#endif
#ifdef VLUZ
in vec4 eDia; in vec4 eTarde; in vec4 eArt; centroid out vec3 vE;
#endif
${LUZ}
uniform float tempo; uniform float balanco; uniform float vento;
out vec3 vPos; centroid out vec3 vN; out vec2 vUv; out vec3 vTom;
void main(){
  vUv = uv; vec4 p = vec4(position, 1.);
  #ifdef USE_INSTANCING
    p = instanceMatrix*p; vN = mat3(instanceMatrix)*normal; vTom = vec3(.82, .86, .8)+vec3(.42, .30, .12)*fract(sin(dot(instanceMatrix[3].xz, vec2(12.99, 78.23)))*43758.5);
  #else
    vN = normal; vTom = vec3(1.);
  #endif
  p = modelMatrix*p; vN = mat3(modelMatrix)*vN;
  #ifdef BALANCA
    float f = tempo*1.3+p.x*.9+p.z*.7; p.xyz += vento*balanco*vec3(sin(f)+.5*sin(f*2.3+p.y*2.), .25*sin(f*1.7), cos(f*.9+p.y)); 
  #endif
  #ifdef LMAP
    vLm = uv1;
  #endif
  #ifdef VLUZ
    vE = mistura(rgbe(eDia), rgbe(eTarde), rgbe(eArt));
  #endif
  vPos = p.xyz; gl_Position = projectionMatrix*viewMatrix*p;
}`
export const REFLEXO = /* glsl */`
uniform samplerCube env; uniform vec3 sonda; uniform vec3 caixaA; uniform vec3 caixaB; uniform float comCaixa; uniform float maxLod; uniform float semEnv; uniform float envForca;
vec3 ambiente(vec3 P, vec3 R, float rug){
  if (comCaixa > .5) { vec3 r = R+vec3(1e-5); vec3 f = max((caixaB-P)/r, (caixaA-P)/r); float d = min(min(f.x, f.y), f.z); R = P+R*max(d, 0.)-sonda; }
  float q = clamp(rug, 0., 1.); return textureLod(env, R, maxLod*q*(2.-q)).rgb*envForca;
}
vec3 brdfEnv(vec3 F0, float rug, float nv){ vec4 c0 = vec4(-1., -.0275, -.572, .022), c1 = vec4(1., .0425, 1.04, -.04); vec4 r = rug*c0+c1; float a = min(r.x*r.x, exp2(-9.28*nv))*r.x+r.y; vec2 ab = vec2(-1.04, 1.04)*a+r.zw; return F0*ab.x+ab.y; }`
const NEB = /* glsl */`
uniform vec3 neblina; uniform float neblinaD;
vec3 comNeblina(vec3 c, float d, float g){ return mix(neblina*g, c, exp(-max(d-25., 0.)*neblinaD)); }`
const FRAG = /* glsl */`
precision highp float; in vec3 vTom;
in vec3 vPos; centroid in vec3 vN; in vec2 vUv;
uniform vec3 cor; uniform float rug; uniform float met; uniform float fn; uniform float expo; uniform float ganho; uniform float refE; uniform vec3 sol; uniform vec4 pesoS; uniform float tempo; uniform float nivelAgua; uniform float some; uniform float translucido;
#ifdef TEX
uniform sampler2D tex;
#endif
#ifdef NOR
uniform sampler2D nor;
#endif
#ifdef ARM
uniform sampler2D arm;
#endif
#ifdef LMAP
centroid in vec2 vLm; uniform sampler2D lmDia; uniform sampler2D lmTarde; uniform sampler2D lmArt;
#endif
#ifdef VLUZ
centroid in vec3 vE;
#endif
${LUZ}
${REFLEXO}
${NEB}
layout(location = 0) out vec4 saida;
#ifdef CAUSTICA
float caus(vec2 p){ vec2 i = p; float c = 1.; for (int n = 0; n < 4; n++){ float t = tempo*.55*(1.-3.5/float(n+1)); i = p+vec2(cos(t-i.x)+sin(t+i.y), sin(t-i.y)+cos(t+i.x)); c += 1./length(vec2(p.x/(sin(i.x+t)/.005), p.y/(cos(i.y+t)/.005))); } c /= 4.; c = 1.17-pow(c, 1.4); return pow(abs(c), 8.); }
#endif
void main(){
  vec3 alb = cor*vTom; float a = 1.;
  #ifdef TEX
    vec4 t = texture(tex, vUv); alb *= t.rgb;
    #ifdef ALFA
      a = clamp((t.a-.45)/max(fwidth(t.a), 1e-4)+.5, 0., 1.); if (a < .02) discard;
    #endif
  #endif
  #ifdef FINO
    a = FINO;
  #endif
  #ifdef SOME
    if (some > 0. && fract(52.9829189*fract(dot(floor(gl_FragCoord.xy), vec2(.06711056, .00583715)))) < some) discard;
  #endif
  vec3 N = normalize(vN);
  #ifdef DUPLO
    if (!gl_FrontFacing) N = -N;
  #endif
  vec3 E;
  #ifdef LMAP
    vec3 z0 = vec3(0.); E = mistura(peso.x+peso.w > 0. ? textureLod(lmDia, vLm, 0.).rgb : z0, peso.y > 0. ? textureLod(lmTarde, vLm, 0.).rgb : z0, peso.z > 0. ? textureLod(lmArt, vLm, 0.).rgb : z0);
  #elif defined(VLUZ)
    E = max(vE, vec3(0.));
  #else
    E = vec3(refE);
  #endif
  vec3 Dv = cameraPosition-vPos; float dist = length(Dv); vec3 V = Dv/dist; float r = rug, m = met, ao = 1.; vec3 Ng = N;
  #ifdef ARM
    vec3 q = texture(arm, vUv).rgb; r *= q.g; m *= q.b; ao = mix(1., q.r, .6);
  #endif
  #ifdef NOR
    vec3 q0 = dFdx(vPos), q1 = dFdy(vPos); vec2 s0 = dFdx(vUv), s1 = dFdy(vUv); vec3 T = q0*s1.y-q1*s0.y, B = q1*s0.x-q0*s1.x; float det = max(dot(T, T), dot(B, B));
    if (det > 0.) { vec3 mn = texture(nor, vUv).xyz*2.-1.; mn.xy *= fn; float k = inversesqrt(det); N = normalize(T*k*mn.x-B*k*mn.y+N*mn.z); vec3 L = normalize(mix(vec3(.25, .8, .35), sol, clamp(peso.x+peso.y, 0., 1.)*comCaixaI)); E *= clamp(1.+1.15*(dot(N, L)-dot(Ng, L)), .35, 1.7); }
  #endif
  #ifdef CAUSTICA
    float dentro = smoothstep(0., .05, nivelAgua-vPos.y); if (dentro > 0.) { float c = caus(vPos.xz*5.2+vPos.y*1.3); E *= 1.+dentro*(min(c, 1.6)*.75-.14)*(peso.x*.9+peso.y*.5+peso.z*.7); E *= mix(vec3(1.), vec3(.55, .88, .95), dentro*clamp((nivelAgua-vPos.y)/1.5+.25, 0., 1.)); }
  #endif
  E *= ganho; float nv = clamp(dot(N, V), .001, 1.); vec3 F0 = mix(vec3(.04), alb, m); vec3 S = brdfEnv(F0, r, nv);
  vec3 R = reflect(-V, N); R = normalize(mix(R, N, r*r*r*r)); if (dot(R, Ng) < 0.) R = normalize(R-Ng*dot(R, Ng)*1.02);
  float le = dot(E, vec3(.3, .6, .1)); vec3 pre = semEnv > .5 ? E : ambiente(vPos, R, r)*ganho; float oc = mix(.18, 1., smoothstep(0., .75, le/max(refE*ganho, 1e-5))); oc = mix(oc, 1., clamp(1.-r*2.2, 0., .75));
  vec3 c = alb*(1.-m)*E*ao*(1.-max(max(S.r, S.g), S.b)*.8)+pre*S*oc*ao;
  #ifdef FOLHA
    c += alb*E*translucido*pow(clamp(dot(-V, sol)*.5+.5, 0., 1.), 3.)*(peso.x+peso.y);
  #endif
  saida = vec4(clamp(comNeblina(c, dist, ganho)*expo, vec3(0.), vec3(60.)), a);
}`
const FRAG_EMI = /* glsl */`
precision highp float; in vec3 vPos; centroid in vec3 vN; in vec2 vUv; uniform vec3 cor; uniform float forca; uniform float apagado; uniform float refE; uniform vec4 peso; uniform float expo; uniform float ganho; out vec4 saida;
void main(){ vec3 c = cor*forca*smoothstep(0., .25, peso.z)*max(peso.z, .35)+vec3(apagado)*refE*ganho; saida = vec4(min(c*expo, vec3(9.)), 1.); }`
const FRAG_CORTE = /* glsl */`
precision highp float; in vec3 vPos; centroid in vec3 vN; in vec2 vUv; uniform vec3 cor; out vec4 saida; void main(){ saida = vec4(cor, 1.); }`
const FRAG_TINTA = /* glsl */`
precision highp float; in vec3 vPos; centroid in vec3 vN; in vec2 vUv; uniform vec3 cor; out vec4 saida; void main(){ saida = vec4(cor, 1.); }`
/** transmissao dos vidros coloridos (iguais ao bake) */
const TINTAS = { vidro_bronze: [.60, .49, .38], vidro_carro: [.22, .25, .27] }
const FRAG_VIDRO = /* glsl */`
precision highp float; in vec3 vPos; centroid in vec3 vN; in vec2 vUv; uniform float expo; uniform float ganho; uniform vec3 tinta;
${REFLEXO}
out vec4 saida;
void main(){ vec3 V = normalize(cameraPosition-vPos), N = normalize(vN); if (dot(N, V) < 0.) N = -N; float nv = dot(N, V); float F = .04+.96*pow(1.-nv, 5.); F = min(F*1.9, 1.); vec3 e = semEnv > .5 ? vec3(0.) : ambiente(vPos, reflect(-V, N), .02); saida = vec4(min(e*F*expo, vec3(30.)), F*.9+tinta.r); }`
const FRAG_AGUA = /* glsl */`
precision highp float; in vec3 vPos; centroid in vec3 vN; in vec2 vUv; uniform float expo; uniform float tempo; uniform vec3 sol; uniform vec3 solCor; uniform vec4 peso;
${REFLEXO}
out vec4 saida;
float h(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float n(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*f*(f*(f*6.-15.)+10.); return mix(mix(h(i), h(i+vec2(1, 0)), f.x), mix(h(i+vec2(0, 1)), h(i+vec2(1, 1)), f.x), f.y); }
float o(vec2 p){ return n(p*1.6+tempo*vec2(.22, .13))*.55+n(p*3.7-tempo*vec2(.18, .31))*.28+n(p*8.5+tempo*vec2(-.4, .25))*.12; }
void main(){ vec3 V = normalize(cameraPosition-vPos); vec2 p = vPos.xz; float e = .012, a = o(p); vec3 N = normalize(vec3(-(o(p+vec2(e, 0.))-a)/e*.055, 1., -(o(p+vec2(0., e))-a)/e*.055));
  float nv = clamp(dot(N, V), 0., 1.), F = .02+.98*pow(1.-nv, 5.); vec3 R = reflect(-V, N); R.y = abs(R.y); vec3 c = semEnv > .5 ? vec3(0.) : ambiente(vPos, R, .03); c = c*F+solCor*pow(max(dot(R, sol), 0.), 900.)*22.*(peso.x+peso.y);
  saida = vec4(min(c*expo, vec3(40.)), F*.92+.06); }`

const vazio = new THREE.WebGLCubeRenderTarget(4, { type: THREE.HalfFloatType })
/** Uniforms por zona (sonda de reflexo, ganho do modo maquete, referencia de irradiancia) */
export function zonaU(s) {
  const c = s?.c ?? [6, 10, 2], b = s?.b
  return { env: { value: vazio.texture }, sonda: { value: new THREE.Vector3(c[0], c[2], -c[1]) }, caixaA: { value: b ? new THREE.Vector3(b[0], b[2], -b[4]) : new THREE.Vector3() }, caixaB: { value: b ? new THREE.Vector3(b[3], b[5], -b[1]) : new THREE.Vector3() }, comCaixa: { value: b ? 1 : 0 }, maxLod: { value: 0 }, ganho: { value: 1 }, refE: { value: .1 } }
}
const base = (Z) => ({ peso: U.peso, lua: U.lua, expo: U.expo, tempo: U.tempo, vento: U.vento, semEnv: U.semEnv, envForca: U.envForca, sol: U.sol, solCor: U.solCor, neblina: U.neblina, neblinaD: U.neblinaD, nivelAgua: U.agua, ...Z })
const FOLHAS = /leaves|fern|calathea|anthurium|shrub/

export function criaMaterial(m, mt, d, Z, tx, camadas) {
  const g = { glslVersion: THREE.GLSL3, vertexShader: VERT }, tipo = m.tipo
  if (tipo === 'X') return new THREE.ShaderMaterial({ ...g, fragmentShader: FRAG_CORTE, uniforms: { ...base(Z), balanco: { value: 0 }, cor: { value: new THREE.Color(.012, .012, .014) } } })
  if (tipo === 'E') { const k = { led_quente: 9, led_neutro: 8, globo: 5, led_agua: 5, bronze_brasa: 7, led_tela: .4, janela_acesa: .11 }[mt] ?? 6; return new THREE.ShaderMaterial({ ...g, fragmentShader: FRAG_EMI, uniforms: { ...base(Z), balanco: { value: 0 }, cor: { value: new THREE.Color(...d.media) }, forca: { value: k }, apagado: { value: mt === 'janela_acesa' ? .07 : .55 } }, side: THREE.DoubleSide }) }
  if (tipo === 'G') { const cor = TINTAS[mt], M = new THREE.ShaderMaterial({ ...g, fragmentShader: FRAG_VIDRO, uniforms: { ...base(Z), balanco: { value: 0 }, tinta: { value: new THREE.Vector3(cor ? 0 : mt === 'vidro' ? .05 : .03, 0, 0) } }, side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor }); if (cor) M.userData.tinta = new THREE.ShaderMaterial({ ...g, fragmentShader: FRAG_TINTA, uniforms: { ...base(Z), balanco: { value: 0 }, cor: { value: new THREE.Color(...cor) } }, side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor }); return M }
  if (tipo === 'A') return new THREE.ShaderMaterial({ ...g, fragmentShader: FRAG_AGUA, uniforms: { ...base(Z), balanco: { value: 0 } }, side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor })
  const D = {}, u = { ...base(Z), balanco: { value: 0 }, cor: { value: new THREE.Color(...d.cor) }, rug: { value: d.rug ?? .7 }, met: { value: d.met ?? 0 }, fn: { value: d.fn ?? 1 }, some: camadas[m.camada] ?? { value: 0 }, translucido: { value: .55 }, tex: { value: branco }, nor: { value: null }, arm: { value: null } }
  if (tipo === 'L') { D.LMAP = 1; const L = LM[m.atlas]; u.lmDia = L.dia; u.lmTarde = L.tarde; u.lmArt = L.art } else D.VLUZ = 1
  D.comCaixaI = '(1.-comCaixa)'
  if (d.duplo) D.DUPLO = 1; if (mt === 'pastilha') D.CAUSTICA = 1
  if (d.folha || FOLHAS.test(mt)) { D.FOLHA = 1; if (m.zona.startsWith('ext')) { D.BALANCA = 1; u.balanco.value = tipo === 'I' ? .028 : .006 } }
  if (d.tex) { D.TEX = 1; if (d.alfa) D.ALFA = 1 }
  if (d.fino) D.FINO = d.fino.toFixed(2)
  if (d.nor) D.NOR = 1; if (d.arm) D.ARM = 1
  const M = new THREE.ShaderMaterial({ ...g, fragmentShader: FRAG, uniforms: u, defines: D, side: d.duplo ? THREE.DoubleSide : THREE.FrontSide, alphaToCoverage: !!(d.tex && d.alfa || d.fino) })
  const poe = (k, n, s) => tx.cor(n, s).then((t) => { u[k].value = t }).catch((e) => console.warn('textura', n, e.message))
  M.userData.carga = Promise.all([d.tex && poe('tex', d.tex, true), d.nor && poe('nor', d.nor, false), d.arm && poe('arm', d.arm, false)]); return M
}
/** Variante com dissolucao (usada so enquanto uma camada aparece ou some). */
export function comDissolucao(M) { if (!M.userData.dis) { const c = new THREE.ShaderMaterial({ glslVersion: M.glslVersion, vertexShader: M.vertexShader, fragmentShader: M.fragmentShader, uniforms: M.uniforms, defines: { ...M.defines, SOME: 1 }, side: M.side, alphaToCoverage: M.alphaToCoverage }); M.userData.dis = c; c.userData = {} } return M.userData.dis }
