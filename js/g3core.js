// 3D core: asset loading, the one PBR "wardrobe" material every figure and prop shares, and the skeletal Actor.
import * as T from '../vendor/three.min.js';
import { LOOK } from './config.js';
export const S = 1 / 48;            // world pixels -> metres
export const V_ASSETS = '9';        // bump when anything in assets/3d changes
const URL3 = f => new URL('../assets/3d/' + f + '?v=' + V_ASSETS, import.meta.url).href.replace(/\/js\/\.\.\//, '/');
export const [SKIN, CLOTH, CLOTH2, ARMOR, GOLD, LEATHER, HAIR, WHITE, IRIS, GEM, SCALE, WOOD, STEEL] = Array(13).keys();
const lin = h => new T.Color(h);

// ---------- wardrobe: which body, which parts, what in the hands
const base = 'body eyes dhoti sash belt armlets anklets sandals';
export const DRESS = {
  abhimanyu: { body: 'youth', parts: 'body torso eyes dhoti sash belt armlets anklets baldric bracers neck_bare kundal hair_long headband scarf', tilak: 1, stub: 0, cape: 'scarf', w: 'sword' },
  lakshmana: { body: 'youth', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under mukut_prince mous_thin', stub: .25, cape: 1, w: 'bow' },
  satyaki: { body: 'warrior', parts: base + ' torso breastplate pauldron_l bracers greaves neck_armor kundal hair_tied mous_full beard_trim', tilak: 1, stub: .8, cape: 1, w: 'sword' },
  karna: { body: 'warrior', parts: base + ' torso breastplate pauldron_l pauldron_r bracers greaves neck_armor hair_shaggy moustache beard_short', stub: .8, cape: 1, w: 'bow' },
  arjuna: { body: 'warrior', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under mukut_king mous_thin', stub: .4, tilak: 1, cape: 1, w: 'bow' },
  yudhishthira: { body: 'warrior', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under mukut_king moustache beard_trim', stub: .8, tilak: 1, cape: 1, w: 'spear' },
  krishna: { body: 'warrior', parts: base + ' torso bracers neck_bare kundal hair_under mukut_king', stub: 0, tilak: 1, cape: 1, w: 'none' },
  jayadratha: { body: 'warrior', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under mukut_king moustache beard_short', stub: .9, cape: 1, w: 'sword' },
  brihadbala: { body: 'warrior', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under mukut_king mous_full beard_short', stub: .8, cape: 1, w: 'bow' },
  ashwatthama: { body: 'warrior', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_shaggy mukut_prince mani beard_trim mous_full', stub: .8, cape: 1, gem: '#7a5cff', gemE: 5, w: 'sword' },
  kritavarma: { body: 'warrior', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under helm_crest moustache', stub: .7, cape: 1, w: 'sword' },
  duryodhana: { body: 'heavy', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under mukut_king moustache', stub: .7, cape: 1, w: 'gada' },
  dushasana: { body: 'heavy', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under mukut_king moustache beard_short', stub: .9, cape: 1, w: 'sword' },
  shalya: { body: 'heavy', parts: base + ' torso breastplate pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under mukut_king mous_full beard_short', stub: .9, cape: 1, w: 'gada' },
  durmasena: { body: 'heavy', parts: base + ' torso pauldron_l bracers greaves neck_bare kundal hair_shaggy mukut_prince moustache beard_short', stub: .9, cape: 1, w: 'gada' },
  bhima: { body: 'heavy', parts: base + ' torso bracers greaves neck_bare kundal hair_under mukut_king moustache', stub: .8, tilak: 1, cape: 1, w: 'gada' },
  drona: { body: 'elder', parts: 'body torso eyes dhoti_long sash belt breastplate pauldron_l pauldron_r bracers armlets sandals neck_armor hair_jata mous_full beard_long', white: 1, stub: .5, tilak: 1, cape: 1, w: 'bow' },
  kripa: { body: 'elder', parts: 'body eyes dhoti_long sash belt cuirass pauldron_l pauldron_r bracers armlets sandals neck_armor hair_jata mous_full beard_long', white: 1, stub: .5, tilak: 1, cape: 1, w: 'bow' },
  agastya: { body: 'elder', parts: 'body torso eyes dhoti_long sash armlets sandals neck_bare hair_jata mous_full beard_long', white: 1, stub: .5, tilak: 1, w: 'none' },
  vrishasena: { body: 'youth', parts: base + ' cuirass pauldron_l pauldron_r bracers greaves neck_armor kundal hair_under mukut_prince mous_thin', stub: .4, cape: 1, w: 'bow' },
  soldier: { body: 'soldier', lod: 'soldier', stub: .8, w: 'sword' }, archer: { body: 'soldier', lod: 'archer', stub: .8, w: 'bow' }, shield: { body: 'soldier', lod: 'shield', stub: .9, w: 'spear', shieldOn: 1 }
};
//            tex layer, uv scale, roughness x, metalness x
const LAYER = [[0, 1, 1, 0], [1, 3.4, 1, 1], [0, 2.6, .95, 0], [2, 4.6, 1, .92], [3, 6, .9, 1], [4, 5, 1, 0], [5, 9, 1, 0], [3, 1, .5, 0], [3, 1, .25, 0], [3, 2, .25, .1], [6, 4.2, 1, .75], [8, 2.2, 1, 0], [7, 3, 1.15, 1]];

export function palette(key, o = {}) {
  const L = LOOK[key] || LOOK.soldier, D = DRESS[key] || {}; const c2 = L.scarf || L.cape || (key === 'archer' ? '#4a3566' : '#7a1f1a');
  const p = [L.skin, L.cloth, c2, L.armor, L.accent, '#5a3520', D.white ? '#cfc6b6' : (L.hairColor || '#15100c'), '#e8e2d6', '#2a130a', D.gem || '#b01022', L.armor, '#6b4426', '#c9ced6'].map(lin);
  const rough = (c, k) => { const m = Math.max(c.r, c.g, c.b); if (m < k) c.multiplyScalar(k / Math.max(.02, m)); return c; };
  p[SKIN].multiplyScalar(.92); rough(p[CLOTH], .10); rough(p[CLOTH2], .16);
  // gilded bronze reads as metal; coloured armour stays lacquer over metal
  if (!D.lod) { p[ARMOR].lerp(lin('#d79b45'), key === 'abhimanyu' || key === 'karna' || key === 'drona' ? .75 : .38); rough(p[ARMOR], .42); } else { p[SCALE].lerp(lin('#8a7358'), .45); p[ARMOR].lerp(lin('#a8854f'), .6); }
  p[GOLD].lerp(lin('#ffb84a'), key === 'satyaki' ? .15 : .55); p[WOOD].multiplyScalar(1.1);
  return { p, tilak: D.tilak || 0, stub: D.stub === undefined ? .5 : D.stub, gemE: D.gemE || .6, ...o };
}

const VERT_PARS = `
attribute vec4 aEx; varying vec2 vW; varying float vAoW; flat varying int vMt; varying vec3 vObj; uniform float uTime; uniform vec3 uLag; uniform float uSwayK;
#ifdef USE_INSTANCING
attribute vec4 aInst; varying vec4 vInst;
#endif
`;
const FRAG_PARS = `
precision highp sampler2DArray;
varying vec2 vW; varying float vAoW; flat varying int vMt; varying vec3 vObj; uniform highp sampler2DArray uArm, uNrm; uniform sampler2D uSkA, uSkM, uSkN; uniform vec3 uPal[13]; uniform vec4 uLay[13]; uniform vec4 uFx; uniform vec3 uRim; uniform float uGem; uniform float uWound; uniform vec3 uFrost; uniform float uAlpha; uniform float uTime;
#ifdef USE_INSTANCING
varying vec4 vInst;
#endif
float h21(vec2 p){ p = fract(p*vec2(123.34, 456.21)); p += dot(p, p+45.32); return fract(p.x*p.y); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(h21(i), h21(i+vec2(1,0)), f.x), mix(h21(i+vec2(0,1)), h21(i+vec2(1,1)), f.x), f.y); }
vec3 bumpUV(vec3 P, vec3 N, vec2 uv, vec3 m){ vec3 q0 = dFdx(P), q1 = dFdy(P); vec2 s0 = dFdx(uv), s1 = dFdy(uv); vec3 a = cross(q1, N), b = cross(N, q0); vec3 t = a*s0.x+b*s1.x, bt = a*s0.y+b*s1.y; float d = max(dot(t,t), dot(bt,bt)); float k = d == 0. ? 0. : inversesqrt(d); return normalize(t*k*m.x+bt*k*m.y+N*m.z); }
vec3 gN; float gR, gM, gAO; vec3 gE;
`;
const FRAG_MAP = `
{ int m = vMt; vec4 L = uLay[m]; vec3 pal = uPal[m]; gE = vec3(0.); gAO = vAoW;
#ifdef USE_INSTANCING
  if (m == ${CLOTH} || m == ${CLOTH2} || m == ${SCALE} || m == ${LEATHER}) pal *= vInst.rgb; if (m == ${SKIN}) pal *= .78+.4*vInst.w;
#endif
  if (m == ${SKIN}) { vec3 a = texture2D(uSkA, vW).rgb, k = texture2D(uSkM, vW).rgb, n = texture2D(uSkN, vW).rgb; a *= a; diffuseColor.rgb = pal*a*1.32; vec3 hc = uPal[${HAIR}]; diffuseColor.rgb = mix(diffuseColor.rgb, hc*.9, clamp(k.r*.94,0.,1.)); diffuseColor.rgb = mix(diffuseColor.rgb, mix(hc, diffuseColor.rgb, .12), clamp(k.g*1.15,0.,1.)*uFx.y*.80); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.62,.03,.02), k.b*uFx.x);
    gR = clamp(n.b+.02, .28, .9); gM = 0.; gN = vec3((n.rg*2.-1.)*vec2(1.,1.), 1.);
    if (uWound > .02) { float w = vn(vW*34.)*.6+vn(vW*92.)*.4, c = smoothstep(1.02-uWound*.42, 1.08-uWound*.40, w+.12*vn(vW*9.)+.12); float cut = smoothstep(.035, .0, abs(vn(vW*vec2(22.,31.)+7.)-.5))*step(.62, vn(vW*7.+3.))*uWound; float b = clamp(c+cut*1.4, 0., 1.); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.19,.006,.006), b*.9); gR = mix(gR, .22, b); } }
  else { vec3 uvw = vec3(vW*L.y, L.x); vec3 a = texture(uArm, uvw).rgb, n = texture(uNrm, uvw).rgb; diffuseColor.rgb = pal*(a.r*a.r*1.25+.12); gR = clamp(a.g*L.z, .06, 1.); gM = a.b*L.w; gN = vec3((n.rg*2.-1.), 1.); if (m == ${CLOTH}) { diffuseColor.rgb = mix(diffuseColor.rgb, uPal[${GOLD}]*.95, a.b); }
    if (m == ${IRIS}) { float r = vW.x; diffuseColor.rgb = r < .42 ? vec3(.004) : mix(pal*1.6, vec3(.01), smoothstep(.78,1.,r)); gR = .06; gM = 0.; gN = vec3(0,0,1); gE = vec3(0.); } if (m == ${WHITE}) { gR = .12; gN = vec3(0,0,1); }
    if (m == ${GEM}) gE += pal*uGem; if (m == ${HAIR}) { gR = mix(.52, .36, a.r); }
    if (uWound > .3 && m != ${WHITE} && m != ${IRIS} && m != ${GEM}) { float b = smoothstep(1.18-uWound*.35, 1.24-uWound*.35, vn(vObj.xy*21.)*.6+vn(vObj.zy*47.)*.4+.25); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.12,.004,.004), b*.8); gM *= 1.-b*.8; gR = mix(gR,.3,b); } }
  float dust = smoothstep(.55, .0, vObj.y)*.38; diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.30,.215,.135), dust); gR = mix(gR, .95, dust); gM *= 1.-dust*.8;
  if (uFrost.x > 0.) { float f = smoothstep(1.-uFrost.x, 1.15-uFrost.x, vn(vObj.xy*13.)*.5+vn(vObj.zy*31.)*.5+.2); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.62,.82,.95), f); gR = mix(gR, .18, f); gE += vec3(.05,.14,.2)*f; }
}`;
// patch a MeshStandardMaterial so palette + texture-array + per-vertex material id drive it
export function wardrobeMaterial(core, pal, o = {}) {
  const m = new T.MeshStandardMaterial({ roughness: 1, metalness: 1, side: o.side || T.FrontSide }); const u = m.userData.u = { uArm: core.tex.arm, uNrm: core.tex.nrm, uSkA: core.tex.skA, uSkM: core.tex.skM, uSkN: core.tex.skN, uTime: core.time, uPal: { value: pal.p }, uLay: core.lay, uFx: { value: new T.Vector4(pal.tilak, pal.stub, 0, 0) }, uRim: { value: new T.Vector3(0, 0, 0) }, uGem: { value: pal.gemE }, uWound: { value: 0 }, uFrost: { value: new T.Vector3() }, uAlpha: { value: 1 }, uLag: { value: new T.Vector3() }, uSwayK: { value: o.sway === undefined ? 1 : o.sway } };
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, u);
    sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\n' + VERT_PARS).replace('#include <begin_vertex>', `#include <begin_vertex>
      vW = uv*${o.uvs || '4.0'}; vAoW = aEx.y/255.; vMt = int(aEx.x+.5); vObj = position; float fx = aEx.z/255.;
      transformed += uLag*fx*fx; transformed.xz += vec2(sin(uTime*3.1+position.y*7.+position.x*5.), cos(uTime*2.6+position.y*6.))*fx*.018*uSwayK;
      #ifdef USE_INSTANCING
      vInst = aInst; float ph = aInst.w*40.; transformed.x += sin(uTime*(.9+aInst.w*.5)+ph)*.014*position.y*uSwayK; transformed.z += cos(uTime*.8+ph*1.3)*.012*position.y*uSwayK;
      #endif`);
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG_PARS).replace('#include <map_fragment>', FRAG_MAP).replace('#include <roughnessmap_fragment>', 'float roughnessFactor = gR;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = gM;')
      .replace('#include <normal_fragment_maps>', 'normal = bumpUV(-vViewPosition, normal, vW*uLay[vMt].y, normalize(gN));')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance += gE + uFx.z*uFx.z*vec3(.85,.50,.32); { float fr = pow(1.-saturate(dot(normal, normalize(vViewPosition))), 3.2); totalEmissiveRadiance += uRim*fr; }')
      .replace('#include <aomap_fragment>', `float aoS = mix(1., gAO, .92); reflectedLight.indirectDiffuse *= aoS; reflectedLight.indirectSpecular *= aoS*aoS; reflectedLight.directDiffuse *= mix(1., aoS, .45); reflectedLight.directSpecular *= mix(1., aoS, .55);
        if (vMt == ${SKIN}) { float g = dot(reflectedLight.directDiffuse, vec3(.33))/max(.001, dot(diffuseColor.rgb, vec3(.33))); reflectedLight.directDiffuse += diffuseColor.rgb*vec3(.17,.045,.02)*smoothstep(0.,.5,g)*(1.-smoothstep(.5,1.6,g)); }`)
      .replace('#include <opaque_fragment>', `outgoingLight = min(outgoingLight, vec3(vMt == ${STEEL} ? 1.6 : 5.) + totalEmissiveRadiance);\n` + '#include <opaque_fragment>\nif (uAlpha < 1.) { vec2 sp = mod(gl_FragCoord.xy, 4.); float th = fract(dot(floor(sp), vec2(.3711,.6180))+.13*sp.x*sp.y); if (th > uAlpha) discard; }'); };
  m.customProgramCacheKey = () => 'wardrobe' + (o.uvs || ''); return m;
}

// ---------- binary loader
async function bin(name) { const r = await fetch(URL3(name + '.bin')); if (!r.ok) throw new Error('asset ' + name + ' ' + r.status); const b = await r.arrayBuffer(); const n = new Uint32Array(b, 0, 1)[0]; return [JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, n))), b, 4 + n]; }
function parseMesh([h, b, o]) {
  const n = h.n; const qp = new Uint16Array(b, o, n * 4); o += n * 8; const nr = new Int8Array(b, o, n * 4); o += n * 4; const uv = new Int16Array(b, o, n * 2); o += n * 4; const ex = new Uint8Array(b, o, n * 4); o += n * 4; const si = new Uint8Array(b, o, n * 4); o += n * 4; const sw = new Uint8Array(b, o, n * 4); o += n * 4; const ix = h.i32 ? new Uint32Array(b, o, h.ni) : new Uint16Array(b, o, h.ni);
  const p = new Float32Array(n * 3); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) p[i * 3 + k] = h.lo[k] + qp[i * 4 + k] / 65535 * h.sz[k];
  const A = { position: new T.BufferAttribute(p, 3), normal: new T.BufferAttribute(nr, 4, true), uv: new T.BufferAttribute(uv, 2, true), aEx: new T.BufferAttribute(ex, 4, false), skinIndex: new T.BufferAttribute(si, 4, false), skinWeight: new T.BufferAttribute(sw, 4, true) };
  return { h, A, ix };
}
const image = f => new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => rej(new Error('texture ' + f)); i.src = URL3(f + '.webp'); });

export class Core {
  constructor(gl) { this.gl = gl; this.time = { value: 0 }; this.lay = { value: LAYER.map(l => new T.Vector4(...l)) }; this.bodies = {}; this.pending = {}; this.geos = new Map(); }
  async load() {
    const tex = (i, srgb, rep) => { const t = new T.Texture(i); t.colorSpace = T.NoColorSpace; t.wrapS = t.wrapT = rep ? T.RepeatWrapping : T.ClampToEdgeWrapping; t.flipY = false; t.anisotropy = 4; t.generateMipmaps = true; t.minFilter = T.LinearMipmapLinearFilter; t.needsUpdate = true; return { value: t }; };
    const arr = i => { const n = i.width, d = Math.round(i.height / n); const c = document.createElement('canvas'); c.width = n; c.height = i.height; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(i, 0, 0); const t = new T.DataArrayTexture(new Uint8Array(x.getImageData(0, 0, n, i.height).data.buffer), n, n, d); t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return { value: t }; };
    const [arm, nrm, sa, sm, sn, ga, gn, an, pr] = await Promise.all([image('mat_arm'), image('mat_nrm'), image('skin_alb'), image('skin_msk'), image('skin_nrm'), image('ground_alb'), image('ground_nrh'), bin('anims'), bin('props')]);
    this.tex = { arm: arr(arm), nrm: arr(nrm), skA: tex(sa), skM: tex(sm), skN: tex(sn), grA: tex(ga, 0, 1), grN: tex(gn, 0, 1) };
    { const [h, b, o] = an; const d = new Int16Array(b, o); this.anim = {}; for (const [k, [off, n, loop, stride, hit]] of Object.entries(h.clips)) { const w = 3 + h.bones * 4; const f = new Float32Array(n * w); for (let i = 0; i < n * w; i++) f[i] = d[off + i] / (i % w < 3 ? 8000 : 32767); this.anim[k] = { f, n, loop, stride, hit, w, dur: (n - 1) / h.fps }; } }
    this.props = parseMesh(pr); return this;
  }
  need(b) { return this.pending[b] || (this.pending[b] = bin(b).then(r => { this.bodies[b] = parseMesh(r); return this.bodies[b]; })); }
  geo(m, runs, key) { if (this.geos.has(key)) return this.geos.get(key); let n = 0; for (const [, c] of runs) n += c; const I = new (m.ix.constructor)(n); let o = 0; for (const [s, c] of runs) { I.set(m.ix.subarray(s, s + c), o); o += c; } const g = new T.BufferGeometry(); for (const k in m.A) g.setAttribute(k, m.A[k]); g.setIndex(new T.BufferAttribute(I, 1)); this.geos.set(key, g); return g; }
  prop(name) { return this.geo(this.props, [this.props.h.parts[name]], 'prop:' + name); }
  propMesh(name, pal, o) { const m = new T.Mesh(this.prop(name), pal.isMaterial ? pal : wardrobeMaterial(this, pal, o)); m.castShadow = true; m.receiveShadow = true; return m; }
}

// ---------- pose maths (flat arrays, no allocation)
const qmul = (o, i, a, j, b, k) => { const ax = a[j], ay = a[j + 1], az = a[j + 2], aw = a[j + 3], bx = b[k], by = b[k + 1], bz = b[k + 2], bw = b[k + 3]; o[i] = ax * bw + aw * bx + ay * bz - az * by; o[i + 1] = ay * bw + aw * by + az * bx - ax * bz; o[i + 2] = az * bw + aw * bz + ax * by - ay * bx; o[i + 3] = aw * bw - ax * bx - ay * by - az * bz; };
const TQ = new Float32Array(8);
const LOWER = b => /thigh|calf|foot|ball|pelvis/.test(b);
export class Pose { constructor(nb) { this.p = new Float32Array(3); this.q = new Float32Array(nb * 4); }
  sample(c, t, nb) { const x = c.loop ? ((t / c.dur) % 1 + 1) % 1 * (c.n - 1) : Math.max(0, Math.min(1, t / c.dur)) * (c.n - 1); const i = Math.min(c.n - 1, Math.floor(x)), j = Math.min(c.n - 1, i + 1), f = x - i, a = i * c.w, b = j * c.w; for (let k = 0; k < 3; k++) this.p[k] = c.f[a + k] * (1 - f) + c.f[b + k] * f; for (let k = 0; k < nb * 4; k++) this.q[k] = c.f[a + 3 + k] * (1 - f) + c.f[b + 3 + k] * f; return this; }
  mix(o, w, mask) { if (w <= 0) return this; const wp = mask ? w * mask.pel : w; for (let k = 0; k < 3; k++) this.p[k] += (o.p[k] - this.p[k]) * wp; const n = this.q.length / 4; for (let i = 0; i < n; i++) { const ww = mask ? w * mask.w[i] : w; if (ww <= 0) continue; const k = i * 4; const s = this.q[k] * o.q[k] + this.q[k + 1] * o.q[k + 1] + this.q[k + 2] * o.q[k + 2] + this.q[k + 3] * o.q[k + 3] < 0 ? -1 : 1; for (let e = 0; e < 4; e++) this.q[k + e] = this.q[k + e] * (1 - ww) + o.q[k + e] * ww * s; } return this; }
}
export class Actor {
  constructor(core, key, o = {}) {
    this.core = core; this.key = key; const D = this.D = DRESS[key] || DRESS.soldier; const B = this.B = core.bodies[D.body], h = B.h; this.nb = h.bones.length; const nb = this.nb; this.parent = h.parent; this.rest = h.rest; this.names = h.bones; this.bi = n => h.bones.indexOf(n); this.H = h.top;
    const geo = D.lod ? core.geo(B, [h.lods[D.lod][o.lod || 0]], D.body + ':' + D.lod + (o.lod || 0)) : core.geo(B, D.parts.split(' ').filter(p => h.parts[p]).map(p => h.parts[p]), D.body + ':' + key);
    this.pal = palette(key, o.pal); this.mat = wardrobeMaterial(core, this.pal); this.u = this.mat.userData.u; this.mesh = new T.SkinnedMesh(geo, this.mat); this.mesh.frustumCulled = false; this.mesh.castShadow = this.mesh.receiveShadow = true;
    const bones = h.bones.map(() => new T.Bone()); this.sk = new T.Skeleton(bones, bones.map(() => new T.Matrix4())); this.sk.update = () => { }; this.sk.computeBoneTexture(); this.mesh.bind(this.sk, new T.Matrix4()); this.mesh.bindMode = 'detached';
    this.root = new T.Group(); this.root.add(this.mesh); this.pose = new Pose(nb); this.tmp = new Pose(nb); this.prev = new Pose(nb); this.gq = new Float32Array(nb * 4); this.gp = new Float32Array(nb * 3);
    this.up = { pel: 0, w: Float32Array.from(h.bones, b => LOWER(b) ? 0 : b === 'spine_01' ? .5 : b === 'spine_02' ? .8 : 1) };
    this.yaw = 0; this.phase = Math.random(); this.idleT = Math.random() * 3; this.spd = 0; this.act = null; this.actW = 0; this.hold = {}; this.lag = new T.Vector3(); this.last = null; this.px = 0; this.pz = 0; this.flash = 0; this.blend = 1; this.sockets = {}; this.trail = [];
    this.matP = o.weaponMat || this.mat; this.hips = 0;
    if (D.cape && !o.noCape) this.cloth = new Cloth(this, D.cape === 'scarf');
    if (D.body === 'soldier' && key === 'archer') { }
  }
  weapon(slot, name) { const w = this.sockets[slot]; if (w && w.name === name) return; if (w) w.mesh.visible = false; if (!name) { this.sockets[slot] = null; return; } const id = slot + name; let m = this.hold[id]; if (!m) { m = this.hold[id] = new T.Mesh(this.core.prop(name), this.matP); m.castShadow = true; m.receiveShadow = true; m.matrixAutoUpdate = false; m.frustumCulled = false; this.root.add(m); if (name === 'dhanush') this.bowString(m); } m.visible = true; this.sockets[slot] = { name, mesh: m }; }
  bowString(m) { const g = new T.CylinderGeometry(.0035, .0035, 1, 5, 1); g.translate(0, .5, 0); const mt = this.core.strMat || (this.core.strMat = new T.MeshBasicMaterial({ color: 0xd8cbb0 })); this.str = [new T.Mesh(g, mt), new T.Mesh(g, mt)]; this.str.forEach(s => { s.frustumCulled = false; m.add(s); }); this.nock = new T.Mesh(this.core.prop('arrow'), this.matP); this.nock.frustumCulled = false; m.add(this.nock); }
  play(name, o = {}) { const c = this.core.anim[name]; if (!c) return; this.act = { c, name, t: o.at || 0, rate: o.rate || 1, upper: !!o.upper, hold: !!o.hold, fade: o.fade || .08, out: o.out || .14 }; }
  stop(name) { if (this.act && (!name || this.act.name === name)) this.act.ending = true; }
  // o: {x,z,y, dir (world radians, 0=+x), idle:'idle', loco:'run', fixed:{clip,t}}
  update(dt, o) {
    if (!(Number.isFinite(o.x) && Number.isFinite(o.z) && Number.isFinite(o.dir))) return; // a bad state frame never reaches the GPU
    const A = this.core.anim, nb = this.nb; const vx = dt > 0 && this.last ? (o.x - this.last.x) / dt : 0, vz = dt > 0 && this.last ? (o.z - this.last.z) / dt : 0; const jump = Math.hypot(vx, vz) > 26; if (!this.last || jump) this.last = { x: o.x, z: o.z }; else { this.last.x = o.x; this.last.z = o.z; }
    const sp = jump ? 0 : Math.hypot(vx, vz); this.spd += (sp - this.spd) * Math.min(1, dt * 12); const want = Math.PI / 2 - o.dir; if (o.snap) this.yaw = want; let dy = ((want - this.yaw + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI; this.yaw += dy * Math.min(1, dt * (o.turn || 14));
    // locomotion: idle <-> run by real ground speed, hips turn into the direction of travel
    const run = A.run, idle = A[o.idle || 'idle']; let w = o.still ? 0 : Math.min(1, Math.max(0, (this.spd - .25) / 1.6)); if (o.fixed && !o.fixed.upper) w = 0; let rel = 0, back = 1; if (w > .01) { rel = Math.atan2(vx, vz) - this.yaw; rel = ((rel + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI; if (Math.abs(rel) > 1.75) { back = -1; rel += rel > 0 ? -Math.PI : Math.PI; } }
    this.hips += (Math.max(-1.2, Math.min(1.2, rel)) * w - this.hips) * Math.min(1, dt * 12); this.idleT += dt; const walk = A.walk, wr = Math.min(1, Math.max(0, (this.spd - 1.3) / 1.6)); const st = (walk.stride * (1 - wr) + run.stride * wr) * (this.H / 1.86); this.phase += back * this.spd * dt / st * (w > .01 ? 1 : 0); this.phase = (this.phase % 1 + 1) % 1;
    const P = this.pose, Q = this.tmp; P.sample(idle, this.idleT, nb);
    if (w > 0) { Q.sample(walk, this.phase * walk.dur, nb); const R2 = this._r2 || (this._r2 = new Pose(nb)); R2.sample(run, this.phase * run.dur, nb); Q.mix(R2, wr); P.mix(Q, w); if (!o.freeArms) { Q.sample(idle, this.idleT, nb); P.mix(Q, w * .62, this.armMask()); } }
    if (o.fixed) { Q.sample(A[o.fixed.clip], o.fixed.t, nb); P.mix(Q, o.fixed.w === undefined ? 1 : o.fixed.w, o.fixed.upper && w > .15 ? this.up : null); }
    if (this.act) { const a = this.act; a.t += dt * a.rate; const end = a.c.loop ? 1e9 : a.c.dur; if (a.t >= end && !a.hold) a.ending = true; a.w = Math.min(1, (a.w || 0) + dt / a.fade); if (a.ending) { a.o = (a.o === undefined ? 1 : a.o) - dt / a.out; } const ww = a.w * (a.o === undefined ? 1 : Math.max(0, a.o)); Q.sample(a.c, Math.min(a.t, end), nb); P.mix(Q, ww, a.upper || w > .35 ? this.up : null); if (a.o !== undefined && a.o <= 0) this.act = null; }
    // smooth over any state pop
    if (this._has) { const k = Math.min(1, dt * (o.stiff || 26)); this.prev.mix(P, k); const n = this.prev.q; for (let i = 0; i < nb; i++) { const j = i * 4, l = Math.hypot(n[j], n[j + 1], n[j + 2], n[j + 3]) || 1; n[j] /= l; n[j + 1] /= l; n[j + 2] /= l; n[j + 3] /= l; } } else { this.prev.p.set(P.p); this.prev.q.set(P.q); this._has = true; }
    this.flinch = Math.max(0, (this.flinch || 0) - dt * 4);
    this.root.position.set(o.x, o.y || 0, o.z); this.root.rotation.y = this.yaw; if (o.lean) this.root.rotation.x = o.lean; else this.root.rotation.x = 0; this.solve();
    // cloth, hair lag, weapon
    const c = Math.cos(this.yaw), s = Math.sin(this.yaw), lx = vx * c - vz * s, lz = vx * s + vz * c; this.lag.x += (-Math.max(-7, Math.min(7, lx)) * .035 - this.lag.x) * Math.min(1, dt * 8); this.lag.z += (-Math.max(-7, Math.min(7, lz)) * .035 - this.lag.z) * Math.min(1, dt * 8); this.u.uLag.value.set(this.lag.x, Math.abs(this.lag.z) * .4 + Math.abs(this.lag.x) * .3, this.lag.z);
    this.flash = Math.max(0, this.flash - dt * 7); this.u.uFx.value.z = this.flash; this.vx = vx; this.vz = vz; if (this.cloth) this.cloth.step(dt); }
  armMask() { return this._am || (this._am = { pel: 0, w: Float32Array.from(this.names, b => /upperarm|lowerarm|hand|clavicle/.test(b) ? 1 : 0) }); }
  solve() {
    const q = this.prev.q, G = this.gq, P = this.gp, R = this.rest, par = this.parent, bm = this.sk.boneMatrices, sc = this.H / 1.86; const hy = this.hips * .5, fl = this.flinch || 0;
    for (let i = 0; i < this.nb; i++) { const j = i * 4, k = par[i];
      if (i === 0) { TQ[0] = 0; TQ[1] = Math.sin(hy); TQ[2] = 0; TQ[3] = Math.cos(hy); qmul(G, 0, TQ, 0, q, 0); P[0] = R[0][0] + this.prev.p[0] * sc; P[1] = R[0][1] + this.prev.p[1] * sc; P[2] = R[0][2] + this.prev.p[2] * sc; }
      else { qmul(G, j, G, k * 4, q, j); if (this.names[i] === 'spine_02') { if (hy) { TQ[0] = 0; TQ[1] = -Math.sin(hy); TQ[2] = 0; TQ[3] = Math.cos(hy); qmul(TQ, 4, TQ, 0, G, j); G.set(TQ.subarray(4, 8), j); } if (fl) { const a = -.22 * fl * Math.sin(fl * 3.1); TQ[0] = Math.sin(a); TQ[1] = 0; TQ[2] = Math.sin(a) * .4; TQ[3] = Math.cos(a); qmul(TQ, 4, G, j, TQ, 0); G.set(TQ.subarray(4, 8), j); } }
        const a = R[i][0] - R[k][0], b = R[i][1] - R[k][1], c = R[i][2] - R[k][2], x = G[k * 4], y = G[k * 4 + 1], z = G[k * 4 + 2], w = G[k * 4 + 3]; const tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a); P[i * 3] = P[k * 3] + a + w * tx + y * tz - z * ty; P[i * 3 + 1] = P[k * 3 + 1] + b + w * ty + z * tx - x * tz; P[i * 3 + 2] = P[k * 3 + 2] + c + w * tz + x * ty - y * tx; }
      const x = G[j], y = G[j + 1], z = G[j + 2], w = G[j + 3], o = i * 16; const m0 = 1 - 2 * (y * y + z * z), m1 = 2 * (x * y + z * w), m2 = 2 * (x * z - y * w), m4 = 2 * (x * y - z * w), m5 = 1 - 2 * (x * x + z * z), m6 = 2 * (y * z + x * w), m8 = 2 * (x * z + y * w), m9 = 2 * (y * z - x * w), m10 = 1 - 2 * (x * x + y * y); const r = R[i]; bm[o] = m0; bm[o + 1] = m1; bm[o + 2] = m2; bm[o + 3] = 0; bm[o + 4] = m4; bm[o + 5] = m5; bm[o + 6] = m6; bm[o + 7] = 0; bm[o + 8] = m8; bm[o + 9] = m9; bm[o + 10] = m10; bm[o + 11] = 0; bm[o + 12] = P[i * 3] - (m0 * r[0] + m4 * r[1] + m8 * r[2]); bm[o + 13] = P[i * 3 + 1] - (m1 * r[0] + m5 * r[1] + m9 * r[2]); bm[o + 14] = P[i * 3 + 2] - (m2 * r[0] + m6 * r[1] + m10 * r[2]); bm[o + 15] = 1; }
    this.sk.boneTexture.needsUpdate = true;
    for (const sl of ['r', 'l']) { const w = this.sockets[sl]; if (w) this.socket(sl, w.mesh.matrix, w.name); }
    if (this.str && this.sockets.l && this.sockets.l.name === 'dhanush') this.drawString();
  }
  boneMat(i, m) { return m.fromArray(this.sk.boneMatrices, i * 16); }
  socket(sl, out, name) { const g = this.B.h.grip[sl], i = this.bi('hand_' + sl); const Y = g[1], Z = g[2], X = [Y[1] * Z[2] - Y[2] * Z[1], Y[2] * Z[0] - Y[0] * Z[2], Y[0] * Z[1] - Y[1] * Z[0]]; const off = name === 'dhaal' ? .055 : 0; M1.set(X[0], Y[0], Z[0], g[0][0] + Z[0] * off, X[1], Y[1], Z[1], g[0][1] + Z[1] * off, X[2], Y[2], Z[2], g[0][2] + Z[2] * off, 0, 0, 0, 1); this.boneMat(i, out).multiply(M1); return out; }
  drawString() { const m = this.sockets.l.mesh, [ty, tz] = this.core.props.h.bow; let nz = tz - .0, ny = 0, nx = 0; if (this.drawK > .02) { this.socket('r', M2, ''); M2.premultiply(M3.copy(m.matrix).invert()); nx = M2.elements[12]; ny = M2.elements[13]; nz = M2.elements[14]; const k = Math.min(1, this.drawK * 6); nx *= k; ny *= k; nz = tz + (nz - tz) * k; } [[ty], [-ty]].forEach(([y], i) => { const s = this.str[i]; V1.set(nx, ny - y, nz - tz); const L = V1.length(); s.position.set(0, y, tz); s.scale.set(1, L, 1); s.quaternion.setFromUnitVectors(UP, V1.divideScalar(L)); }); this.nock.visible = !!this.nocked; if (this.nocked) { V1.set(-nx, .02 - ny, .06 - nz).normalize(); this.nock.position.set(nx + V1.x * .40, ny + V1.y * .40, nz + V1.z * .40); this.nock.quaternion.setFromUnitVectors(UP, V1); } }
  // world-space point on a weapon (for blade trails and muzzle positions)
  point(sl, y, v, z = 0) { const w = this.sockets[sl]; v.set(0, y, z); if (w) v.applyMatrix4(w.mesh.matrix); else v.set(0, 1.2, 0); return v.applyMatrix4(this.root.matrixWorld); }
  bonePos(n, v) { const i = this.bi(n) * 3; return v.set(this.gp[i], this.gp[i + 1], this.gp[i + 2]); }
  dispose() { this.root.removeFromParent(); this.mat.dispose(); this.sk.dispose(); if (this.cloth) this.cloth.dispose(); }
}
const M1 = new T.Matrix4(), M2 = new T.Matrix4(), M3 = new T.Matrix4(), V1 = new T.Vector3(), V2 = new T.Vector3(), UP = new T.Vector3(0, 1, 0);

// ---------- verlet cape / uttariya, pinned to the shoulders
class Cloth {
  constructor(a, scarf) {
    this.a = a; this.scarf = scarf; const NX = this.nx = scarf ? 5 : 8, NY = this.ny = scarf ? 13 : 11, n = NX * NY; this.p = new Float32Array(n * 3); this.o = new Float32Array(n * 3); this.len = scarf ? 1.30 : 1.12 * a.H / 1.86; this.w0 = scarf ? .13 : .30 * a.H / 1.86; this.w1 = scarf ? .34 : .74 * a.H / 1.86; this.init = false;
    const g = this.g = new T.BufferGeometry(); this.pos = new T.BufferAttribute(new Float32Array(n * 3), 3).setUsage(T.DynamicDrawUsage); this.nor = new T.BufferAttribute(new Float32Array(n * 3), 3).setUsage(T.DynamicDrawUsage); g.setAttribute('position', this.pos); g.setAttribute('normal', this.nor); const uv = [], ex = [], ix = []; for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) { uv.push((i / (NX - 1) - .5) * this.w1 / 4, j / (NY - 1) * this.len / 4); const hem = j >= NY - 1; ex.push(CLOTH2, 235, 0, 0); if (j < NY - 1 && i < NX - 1) { const k = j * NX + i; ix.push(k, k + NX, k + 1, k + 1, k + NX, k + NX + 1); } }
    // gold border: last row duplicated as its own strip
    this.hem = n; g.setAttribute('uv', new T.BufferAttribute(new Float32Array(uv), 2)); g.setAttribute('aEx', new T.BufferAttribute(new Uint8Array(ex), 4, false)); g.setIndex(ix); this.mat = wardrobeMaterial(a.core, a.pal, { side: T.DoubleSide }); this.mesh = new T.Mesh(g, this.mat); this.mesh.frustumCulled = false; this.mesh.castShadow = this.mesh.receiveShadow = true; this.mat.shadowSide = T.DoubleSide;
  }
  anchor(i, v) { const a = this.a, b = a.bi('spine_03'); const L = a.rest[a.bi('upperarm_l')], N = a.rest[a.bi('neck_01')], u = i / (this.nx - 1); if (this.scarf) v.set(L[0] * (.18 + u * .62), N[1] - .045 - u * .04, -.095 - .02 * Math.sin(u * 3.1)); else v.set((u - .5) * 2 * this.w0 * .92, N[1] - .085 - .03 * Math.pow(Math.abs(u - .5) * 2, 2), -.135 * a.H / 1.86 + .025 * Math.pow(Math.abs(u - .5) * 2, 2)); return v.applyMatrix4(a.boneMat(b, M1)).applyMatrix4(a.root.matrixWorld); }
  step(dt) {
    const a = this.a, { nx, ny, p, o } = this; a.root.updateMatrixWorld(); if (!this.mesh.parent && a.root.parent) a.root.parent.add(this.mesh); this.mesh.visible = a.root.visible; dt = Math.min(dt, .033); if (dt <= 0) { if (this.init) return; dt = .016; } const seg = this.len / (ny - 1), t = a.core.time.value; const cx = a.root.position.x, cz = a.root.position.z, sy = Math.sin(a.yaw), cy = Math.cos(a.yaw);
    const reset = !this.init || Math.hypot(p[0] - cx, p[2] - cz) > 3; if (reset) { for (let i = 0; i < nx; i++) { this.anchor(i, V1); for (let j = 0; j < ny; j++) { const k = (j * nx + i) * 3; p[k] = o[k] = V1.x - sy * j * .02; p[k + 1] = o[k + 1] = V1.y - j * seg; p[k + 2] = o[k + 2] = V1.z - cy * j * .02; } } this.init = true; }
    const wind = 1.6 + Math.sin(t * .9) * .9, gx = (.9 * wind + Math.sin(t * 2.3) * .5) - a.vx * .55 || 0, gz = (-.35 * wind) - a.vz * .55 || 0; const dd = Math.pow(.985, dt * 60);
    for (let j = 1; j < ny; j++) for (let i = 0; i < nx; i++) { const k = (j * nx + i) * 3; const fl = Math.sin(t * 5.2 + i * .9 + j * .8) * (this.scarf ? 2.6 : 1.5); for (let e = 0; e < 3; e++) { const v = (p[k + e] - o[k + e]) * dd; o[k + e] = p[k + e]; p[k + e] += v; } p[k] += (gx + fl * cy) * dt * dt; p[k + 1] -= 9.2 * dt * dt; p[k + 2] += (gz - fl * sy) * dt * dt; }
    for (let it = 0; it < 4; it++) {
      for (let i = 0; i < nx; i++) { this.anchor(i, V1); const k = i * 3; p[k] = V1.x; p[k + 1] = V1.y; p[k + 2] = V1.z; }
      for (let j = 0; j < ny; j++) for (let i = 0; i < nx; i++) { const k = (j * nx + i) * 3; if (j > 0) this.link(k - nx * 3, k, seg, j === 1); if (i > 0) { const w = (this.w0 * 2 * .92 + (this.w1 - this.w0 * 2 * .92) * Math.min(1, j / ny * 1.4)) / (nx - 1); this.link(k - 3, k, this.scarf ? (this.w0 + (this.w1 - this.w0) * j / ny) / (nx - 1) : w, j === 0); } }
      for (let k = nx * 3; k < p.length; k += 3) { const dx = p[k] - cx, dz = p[k + 2] - cz; const f = dx * sy + dz * cy, r = dx * cy - dz * sy; const lim = -.135 - .05 * Math.max(0, 1.2 - p[k + 1]); if (Math.abs(r) < .30 && f > lim) { const d = lim - f; p[k] += sy * d; p[k + 2] += cy * d; } if (p[k + 1] < .03) { p[k + 1] = .03; o[k] += (p[k] - o[k]) * .5; o[k + 2] += (p[k + 2] - o[k + 2]) * .5; } } }
    this.pos.array.set(p); this.pos.needsUpdate = true; this.g.computeVertexNormals(); this.g.attributes.normal.needsUpdate = true; }
  link(a, b, L, fix) { const p = this.p; const x = p[b] - p[a], y = p[b + 1] - p[a + 1], z = p[b + 2] - p[a + 2], d = Math.hypot(x, y, z) || 1e-6, k = (d - L) / d; if (fix) { p[b] -= x * k; p[b + 1] -= y * k; p[b + 2] -= z * k; } else { const h = k * .5; p[a] += x * h; p[a + 1] += y * h; p[a + 2] += z * h; p[b] -= x * h; p[b + 1] -= y * h; p[b + 2] -= z * h; } }
  dispose() { this.mesh.removeFromParent(); this.g.dispose(); this.mat.dispose(); }
}
export { T };
