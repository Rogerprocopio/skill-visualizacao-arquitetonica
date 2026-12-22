import * as THREE from 'three'
import { U } from './materiais.js'

const FRAG = /* glsl */`
precision highp float; in vec3 vD; uniform sampler2D dia; uniform sampler2D tarde; uniform vec4 peso; uniform float expo; uniform vec2 giro; uniform vec3 neblina; uniform float tempo; uniform float noite; uniform float semSol; out vec4 saida;
const float PI = 3.14159265;
float h1(float p){ return fract(sin(p*127.1)*43758.5453); }
float n1(float x){ float i = floor(x), f = fract(x); f = f*f*(3.-2.*f); return mix(h1(i), h1(i+1.), f); }
float serra(float a, float s, float k){ float x = a*k+s; return n1(x)*.55+n1(x*2.13+7.)*.27+n1(x*4.7+3.)*.12+n1(x*11.3)*.045+n1(x*27.)*.018; }
float h2(vec2 p){ p = fract(p*vec2(.10313, .11369)+vec2(.31, .77)); p += dot(p, p.yx+19.19); return fract((p.x+p.y)*p.x); }
float n2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h2(i), h2(i+vec2(1., 0.)), f.x), mix(h2(i+vec2(0., 1.)), h2(i+vec2(1., 1.)), f.x), f.y); }
float f2(vec2 p){ return n2(p)*.6+n2(p*2.3+5.)*.4; }
float f3(vec2 p){ return n2(p)*.5+n2(p*2.1+3.)*.3+n2(p*4.7+8.)*.2; }
vec3 amostra(sampler2D t, float az, float el, float g){ float u = .5-(az+g)/(2.*PI); return texture(t, vec2(u, clamp(1.-el/(PI*.5), .002, .996))).rgb; }
void main(){
  vec3 d = normalize(vD); float az = atan(-d.z, d.x), el = asin(clamp(d.y, -1., 1.)); vec3 c = vec3(0.); float e = max(el, .004);
  if (peso.x > .001) c += amostra(dia, az, e, giro.x)*peso.x; if (peso.y > .001) c += amostra(tarde, az, e, giro.y)*peso.y;
  if (noite > .001) {
    vec3 z = mix(vec3(.0085, .0135, .030), vec3(.0020, .0036, .0105), smoothstep(0., .9, e)); z += vec3(.016, .011, .008)*exp(-e*7.);
    vec2 g = vec2(az*cos(e)*70., e*70.); vec2 i = floor(g); float s = h2(i); vec2 q = vec2(h2(i+3.1), h2(i+7.7))*.7+.15; float m = smoothstep(.13, .0, length(fract(g)-q))*step(.86, s); z += vec3(.75, .85, 1.)*m*(.02+.13*pow(h2(i+1.3), 6.))*smoothstep(.02, .25, e)*(.8+.2*sin(tempo*2.+s*90.));
    c += z*noite; }
  // serras em tres planos: mata em relevo, com bruma crescente
  vec3 verde = vec3(.055, .082, .040)*(peso.x+peso.w*.02)+vec3(.060, .046, .034)*peso.y+vec3(.0006, .0010, .0016)*noite; vec2 q = vec2(az, el);
  if (el < .34) for (int k = 2; k >= 0; k--) { float f = float(k), H = (.014+.027*f)+.0; if (el > H+.11+.027*f) continue; H += serra(az, 11.+f*17., 2.4-f*.5)*(.080+.020*f); H += (f2(vec2(az*(210.-f*50.), f*9.))-.5)*(.0042-.0011*f); if (el > H+.001) continue; float m = smoothstep(-.0007, .0007, H-el);
    float rel = f3(q*vec2(9., 24.)+f*13.), copa = f2(q*vec2(190., 330.)/(1.+f*.7)+f*5.), lum = .55+.85*rel; lum *= mix(1., .62+.8*copa, .85-.3*f); float base = 1.-clamp(el/H, 0., 1.); vec3 t = mix(verde*lum*1.25, neblina, clamp(.10+.17*f+.15*base*base, 0., 1.)); c = mix(c, t, m); }
  if (el < -.01) { vec3 t = mix(verde*1.15, neblina, .40); c = mix(c, t, smoothstep(-.01, -.06, el)); }
  saida = vec4(min(c*expo, vec3(4.5)), 1.);
}`
/** Abobada celeste: HDRIs do dia e do entardecer, noite procedural com estrelas, e as serras no horizonte. */
export class Ceu {
  constructor(cena) {
    const p = new THREE.DataTexture(new Uint8Array([150, 180, 215, 255]), 1, 1); p.needsUpdate = true; const rad = Math.PI / 180
    // azimute do sol no HDRI = 180 - u(graus); gira para coincidir com o sol usado no bake
    this.u = { dia: { value: p }, tarde: { value: p }, peso: U.peso, expo: U.expoExt, giro: { value: new THREE.Vector2((180 - 214.1 - cena.sol.dia.az) * rad, (180 - 217.6 - cena.sol.tarde.az) * rad) }, neblina: U.neblina, tempo: U.tempo, noite: { value: 0 } }
    this.obj = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, uniforms: this.u, side: THREE.BackSide, depthWrite: false, depthTest: true, fragmentShader: FRAG, vertexShader: 'out vec3 vD; void main(){ vD = position; vec4 p = projectionMatrix*mat4(mat3(viewMatrix))*vec4(position*10., 1.); gl_Position = p.xyww; }' })); this.obj.frustumCulled = false; this.obj.renderOrder = 50; this.obj.name = 'ceu'
  }
  textura(k, t) { t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true; this.u[k].value = t }
}
