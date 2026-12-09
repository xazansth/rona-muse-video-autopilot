// doc3d - the 3D documentary engine (16:9, three.js): sets (dioramas, maps, studio voids, rooms) + slow cameras + depth of
// field + volumetric light / fog + a film grade + clean HTML text, every frame a pure function of the time t (seekable, exact).
// The page is built by studio/doc3d/__init__.py: hf/index.html + hf/doc.json (times already resolved from words.json) + assets.
// Capture contract (studio/threed/capture.js): window.__timelines.main.seek(t) draws frame t; window.__load = load marks.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { GTAOPass } from "three/addons/postprocessing/GTAOPass.js";
import { Pass, FullScreenQuad } from "three/addons/postprocessing/Pass.js";
import { FXAAShader } from "three/addons/shaders/FXAAShader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { buildSet } from "./sets.js";
import { DOF } from "./dof.js";

const mark = (k) => { (window.__load = window.__load || []).push([k, performance.now()]); };
const DOC = await (await fetch("doc.json")).json();
mark("doc");
const [W, H] = DOC.size || [1920, 1080];
const LOOK = DOC.look || {};

// ------------------------------------------------------------------ small maths
export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const EASE = {
  none: k => k, linear: k => k,
  in: k => k * k * k, out: k => 1 - Math.pow(1 - k, 3),
  inOut: k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2,
  sine: k => .5 - .5 * Math.cos(Math.PI * k),                      // the slow documentary move: no start / stop jolt
  soft: k => k * k * (3 - 2 * k),
};
export const ease = (name, k) => (EASE[name] || EASE.sine)(clamp(k));
export function rng(seed) {                                         // mulberry32: the same scatter on every frame and every PC
  let a = (seed >>> 0) || 1;
  return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}
export function noise2(x, y, seed = 0) {                            // smooth value noise (terrain, wobble), deterministic
  const h = (i, j) => { const s = Math.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453; return s - Math.floor(s); };
  const xi = Math.floor(x), yi = Math.floor(y), xf = x - xi, yf = y - yi, u = xf * xf * (3 - 2 * xf), v = yf * yf * (3 - 2 * yf);
  return lerp(lerp(h(xi, yi), h(xi + 1, yi), u), lerp(h(xi, yi + 1), h(xi + 1, yi + 1), u), v);
}
export const fbm = (x, y, seed = 0, oct = 4) => { let s = 0, a = .5, f = 1; for (let i = 0; i < oct; i++) { s += a * noise2(x * f, y * f, seed + i * 17); f *= 2; a *= .5; } return s; };
export const col = c => new THREE.Color(c);
export const v3 = a => new THREE.Vector3(a[0], a[1], a[2]);

// ------------------------------------------------------------------ renderer + world
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: "high-performance" });
renderer.setPixelRatio(1); renderer.setSize(W, H);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.VSMShadowMap;      // soft, wide penumbras: the miniature look
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = LOOK.exposure ?? 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace;
document.getElementById("stage").appendChild(renderer.domElement);
const pmrem = new THREE.PMREMGenerator(renderer);
const ENV = pmrem.fromScene(new RoomEnvironment(), .04).texture;    // soft studio reflections (no HDRI needed)

const ctx = { THREE, DOC, LOOK, renderer, ENV, W, H, assets: DOC.assets || {}, loaders: {}, clamp, lerp, ease, rng, noise2, fbm, col, v3 };
const SETS = {};
for (const [id, spec] of Object.entries(DOC.sets || {})) { SETS[id] = await buildSet(id, spec, ctx); mark("set " + id); }
for (const S of Object.values(SETS)) S.scene.environmentIntensity = S.env ?? LOOK.env ?? .5;    // image-based fill kept low: the key light shapes, shadows stay deep

// ------------------------------------------------------------------ relight (practicals, fill, env, a one-bounce fill per spot)
// LOOK.relight (+ a set's own "relight" on top): {"practical": 1.4 (spot / point lights x), "glow": 1.3 (emissive x), "fill": 2 (hemisphere x),
// "fillAdd": .05, "moon": 1, "env": 1.5 (image-based light x), "bounce": 1 (a soft warm point light where each spot's pool lands: albedo x
// intensity x tan^2(angle) / 2 = the light the pool sends back up; pools on the floor only: "bounceTop": .3 m), "bounceMax": 12 (the
// strongest N spots), "cam": {"int": .4, "color"}}
const _lin = c => c <= .04045 ? c / 12.92 : Math.pow((c + .055) / 1.055, 2.4);
const _texMean = new Map();
function texMean(tex) {                                              // a texture's mean colour (linear), measured once on an 8 x 8 copy
  if (_texMean.has(tex)) return _texMean.get(tex);
  let out = null;
  try { const c = document.createElement("canvas"); c.width = c.height = 8; const g = c.getContext("2d"); g.drawImage(tex.image, 0, 0, 8, 8);
    const d = g.getImageData(0, 0, 8, 8).data; let r = 0, gg = 0, b = 0; for (let i = 0; i < d.length; i += 4) { r += d[i]; gg += d[i + 1]; b += d[i + 2]; }
    const n = d.length / 4; out = new THREE.Color(_lin(r / n / 255), _lin(gg / n / 255), _lin(b / n / 255)); } catch (e) { out = null; }
  _texMean.set(tex, out); return out;
}
function albedo(m) { const c = (m.color || new THREE.Color(1, 1, 1)).clone(); if (m.map && m.map.image) { const a = texMean(m.map); if (a) c.multiply(a); } return c; }
function relight(S, o) {
  const sc = S.scene, mats = new Set(), spots = [];
  sc.updateMatrixWorld(true);
  sc.traverse(x => {
    if (x.isSpotLight || x.isPointLight) { x.intensity *= o.practical ?? 1; if (x.isSpotLight && x.intensity > 0) spots.push(x); }
    else if (x.isHemisphereLight) x.intensity = x.intensity * (o.fill ?? 1) + (o.fillAdd ?? 0);
    else if (x.isDirectionalLight) x.intensity *= o.moon ?? 1;
    if (x.isMesh) for (const m of [].concat(x.material)) mats.add(m);
  });
  for (const m of mats) if (m.emissive && m.emissiveIntensity > 0 && m.emissive.r + m.emissive.g + m.emissive.b > 0) m.emissiveIntensity *= o.glow ?? 1;
  sc.environmentIntensity *= o.env ?? 1;
  if (o.bounce) {
    const rc = new THREE.Raycaster(); rc.layers.set(0);
    const solid = []; sc.traverse(x => { if (x.isMesh && x.visible && !x.isInstancedMesh && !x.isSkinnedMesh && !(x.material.transparent) && x.layers.test(rc.layers)) solid.push(x); });
    spots.sort((a, b) => b.intensity - a.intensity);
    let n = 0;
    for (const s of spots) {
      if (n >= (o.bounceMax ?? 12)) break;
      const p = s.getWorldPosition(new THREE.Vector3()), tg = s.target.getWorldPosition(new THREE.Vector3()), dir = tg.clone().sub(p).normalize();
      rc.set(p, dir); rc.far = s.distance || 60;
      const h = rc.intersectObjects(solid, false).find(h => h.distance > .2);
      if (!h || h.point.y > (o.bounceTop ?? .3)) continue;          // only pools on the floor / ground: under a desk / counter top the light sat
                                                                    // in front of the furniture and burnt spots on its panels
      const nrm = h.face ? h.face.normal.clone().transformDirection(h.object.matrixWorld) : new THREE.Vector3(0, 1, 0); if (nrm.dot(dir) > 0) nrm.negate();
      const a = albedo([].concat(h.object.material)[0]), lum = a.r * .2126 + a.g * .7152 + a.b * .0722;
      const ang = Math.min(s.angle, 1.15), pool = h.distance * Math.tan(ang);
      // the pool as a Lambert emitter facing away from its surface: flux = albedo x I x solid angle (~ pi tan^2) -> I0 = flux / pi.
      // An upward spot (83 deg, soft edge) placed UNDER the pool: it lights what stands above / around it, never the pool's own surface
      // (no shadow map: the floor does not block it), and sitting half a pool radius down keeps it from burning objects on the pool.
      const I = o.bounce * s.intensity * lum * Math.tan(ang) ** 2;
      const c = s.color.clone().multiply(a), mx = Math.max(c.r, c.g, c.b, 1e-4); c.multiplyScalar(1 / mx);
      const b = new THREE.SpotLight(c, I, Math.max(5, pool * 8), 1.45, 1, 2);
      b.position.copy(h.point).addScaledVector(nrm, -Math.min(1.2, Math.max(.25, pool * .5))); b.target.position.copy(h.point).addScaledVector(nrm, 2);
      sc.add(b, b.target); n++;
    }
    S.bounces = n;
  }
  if (o.cam) { const L = new THREE.PointLight(o.cam.color || "#ffe7cc", o.cam.int ?? .4, o.cam.dist ?? 0, 2); sc.add(L); S.camFill = L; }
}
if (LOOK.relight) for (const [id, S] of Object.entries(SETS)) { const sp = (DOC.sets || {})[id] || {}; if (sp.relight !== false) relight(S, Object.assign({}, LOOK.relight, sp.relight || {})); }

// ------------------------------------------------------------------ planar mirrors (wet asphalt, polished floors)
// A set's floor / ground meshes tagged userData.mirror (interior.js) get a reflection: the scene drawn once more per frame from the camera
// mirrored in the floor plane (oblique near plane = nothing under the floor, three.js Reflector maths), at "res" x the frame size, +
// a blurred copy stretched along the screen vertical (wet streaks). The floor's own material adds it with Fresnel, its roughness map
// (rough = the blurred copy), its normal map (ripples bend it) and optional puddles (noise: dry patches = weaker + blurrier).
// LOOK.mirror / set "mirror": true | {"strength": 1, "f0": .02 | .04, "blur": 1, "distort": .04, "puddles": .5, "puddleScale": .35,
//   "wetDark": .25, "res": .5, "stretch": 2.5, "spread": 1.4, "env": .5 (the floor's env sheen kept)}; set "mirror": false = off
const BLUR = new THREE.ShaderMaterial({ uniforms: { tDiffuse: { value: null }, dir: { value: new THREE.Vector2() } },
  vertexShader: "varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}",
  fragmentShader: `uniform sampler2D tDiffuse; uniform vec2 dir; varying vec2 vUv;
    void main(){ vec3 c = texture2D(tDiffuse, vUv).rgb * .2270270270;
      c += (texture2D(tDiffuse, vUv + dir * 1.3846153846).rgb + texture2D(tDiffuse, vUv - dir * 1.3846153846).rgb) * .3162162162;
      c += (texture2D(tDiffuse, vUv + dir * 3.2307692308).rgb + texture2D(tDiffuse, vUv - dir * 3.2307692308).rgb) * .0702702703;
      gl_FragColor = vec4(c, 1.); }`, depthTest: false, depthWrite: false });
const blurQuad = new FullScreenQuad(BLUR);
const MIRROR_PARS = `uniform sampler2D tMirror, tMirrorBlur; uniform float mStrength, mBlur, mDistort, mPuddle, mPuddleScale, mF0, mWetDark, mDiffLoss, mBlurMax; varying vec4 vMirrorUv; varying vec3 vMirrorW, vMirrorN;
  float mHash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float mNoise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(mHash(i), mHash(i + vec2(1., 0.)), f.x), mix(mHash(i + vec2(0., 1.)), mHash(i + vec2(1., 1.)), f.x), f.y); }
  float mFbm(vec2 p){ float s = 0., a = .5; for (int i = 0; i < 4; i++) { s += a * mNoise(p); p *= 2.03; a *= .5; } return s; }`;
const MIRROR_FRAG = `{
    float wet = 1.;
    if (mPuddle > 0.) wet = mix(1., smoothstep(.40, .58, mFbm(vMirrorW.xz * mPuddleScale)), mPuddle);
    vec2 dn = (normal - nonPerturbedNormal).xy;
    vec2 muv = vMirrorUv.xy / vMirrorUv.w + dn * mDistort * (1.15 - .6 * wet);
    float rr = clamp(roughnessFactor * mBlur * (1.3 - .8 * wet), 0., 1.);
    vec3 refl = mix(texture2D(tMirror, muv).rgb, texture2D(tMirrorBlur, muv).rgb, mBlurMax * smoothstep(.06, .5, rr));   // a sharp core stays (the water film)
    float NoV = clamp(dot(nonPerturbedNormal, normalize(vViewPosition)), 0., 1.);
    float Fr = mF0 + (1. - mF0) * pow(1. - NoV, 5.);
    float k = clamp(mStrength * Fr * mix(.3, 1., wet) * (1. - .55 * rr), 0., 1.) * smoothstep(.9, .99, normalize(vMirrorN).y);   // only the faces looking up (a curb's side, a desk's edge: none)
    outgoingLight = outgoingLight * (1. - k * mDiffLoss) * (1. - mWetDark * wet) + refl * k;
  }`;
class Mirror {
  constructor(meshes, y, o) {
    this.meshes = meshes; this.y = y; this.o = o;
    const s = o.res ?? .5, w = Math.round(W * s), h = Math.round(H * s);
    this.rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType });
    this.b1 = new THREE.WebGLRenderTarget(Math.round(w / 2), Math.round(h / 2), { type: THREE.HalfFloatType, depthBuffer: false }); this.b2 = this.b1.clone();
    this.cam = new THREE.PerspectiveCamera(); this.tm = new THREE.Matrix4();
    for (const m of meshes) { m.material = m.material.clone(); this.patch(m.material); }
    this.casts = meshes.some(m => m.castShadow);                   // a hidden caster would be missing from the shadow maps drawn in the mirror pass
  }
  patch(mat) {
    const o = this.o, U = { tMirror: { value: this.rt.texture }, tMirrorBlur: { value: this.b2.texture }, mirrorMatrix: { value: this.tm },
      mStrength: { value: o.strength ?? 1 }, mBlur: { value: o.blur ?? 1 }, mDistort: { value: o.distort ?? .04 }, mPuddle: { value: o.puddles ?? 0 },
      mPuddleScale: { value: o.puddleScale ?? .35 }, mF0: { value: o.f0 ?? .02 }, mWetDark: { value: o.wetDark ?? 0 }, mDiffLoss: { value: o.diffLoss ?? 1 }, mBlurMax: { value: o.blurMax ?? 1 } };
    (this.Us = this.Us || []).push(U);
    mat.envMapIntensity *= o.env ?? .5;
    mat.onBeforeCompile = sh => {
      Object.assign(sh.uniforms, U);
      sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nuniform mat4 mirrorMatrix; varying vec4 vMirrorUv; varying vec3 vMirrorW, vMirrorN;")
        .replace("#include <project_vertex>", "#include <project_vertex>\n  vec4 mW_ = modelMatrix * vec4(transformed, 1.0); vMirrorUv = mirrorMatrix * mW_; vMirrorW = mW_.xyz; vMirrorN = normalize(mat3(modelMatrix) * objectNormal);");
      sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\n" + MIRROR_PARS).replace("#include <opaque_fragment>", MIRROR_FRAG + "\n#include <opaque_fragment>");
    };
    mat.customProgramCacheKey = () => "doc3d-mirror"; mat.needsUpdate = true;
  }
  on(v) { for (const U of this.Us || []) U.mStrength.value = v ? (this.o.strength ?? 1) : 0; }   // off: the floor ignores its (stale) mirror image
  render(camera, scene) {
    const n = new THREE.Vector3(0, 1, 0), P0 = new THREE.Vector3(camera.position.x, this.y, camera.position.z);
    camera.updateMatrixWorld();
    const cp = new THREE.Vector3().setFromMatrixPosition(camera.matrixWorld);
    if (cp.y <= this.y + .005) return false;                          // under the floor: nothing to reflect
    if (!this.box) { this.box = new THREE.Box3(); for (const m of this.meshes) this.box.expandByObject(m); }
    const fr = new THREE.Frustum().setFromProjectionMatrix(new THREE.Matrix4().multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    if (!fr.intersectsBox(this.box)) { this.skipped = (this.skipped || 0) + 1; return false; }   // not in frame: no extra render
    const rot = new THREE.Matrix4().extractRotation(camera.matrixWorld);
    const look = new THREE.Vector3(0, 0, -1).applyMatrix4(rot).add(cp);
    const view = P0.clone().sub(cp).reflect(n).negate().add(P0);
    const tgt = P0.clone().sub(look).reflect(n).negate().add(P0);
    const vc = this.cam; vc.position.copy(view); vc.up.set(0, 1, 0).applyMatrix4(rot).reflect(n); vc.lookAt(tgt);
    vc.far = camera.far; vc.near = camera.near; vc.layers.mask = camera.layers.mask; vc.updateMatrixWorld(); vc.projectionMatrix.copy(camera.projectionMatrix);
    vc.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
    this.tm.set(.5, 0, 0, .5, 0, .5, 0, .5, 0, 0, .5, .5, 0, 0, 0, 1).multiply(vc.projectionMatrix).multiply(vc.matrixWorldInverse);
    const pl = new THREE.Plane().setFromNormalAndCoplanarPoint(n, P0).applyMatrix4(vc.matrixWorldInverse);
    const clip = new THREE.Vector4(pl.normal.x, pl.normal.y, pl.normal.z, pl.constant), pm = vc.projectionMatrix, e = pm.elements;
    const q = new THREE.Vector4((Math.sign(clip.x) + e[8]) / e[0], (Math.sign(clip.y) + e[9]) / e[5], -1, (1 + e[10]) / e[14]);
    clip.multiplyScalar(2 / clip.dot(q)); e[2] = clip.x; e[6] = clip.y; e[10] = clip.z + 1 - .003; e[14] = clip.w;
    for (const m of this.meshes) m.visible = false;
    renderer.setRenderTarget(this.rt); renderer.state.buffers.depth.setMask(true); renderer.clear(); renderer.render(scene, vc);
    for (const m of this.meshes) m.visible = true;
    const sp = this.o.spread ?? 1.4, st = this.o.stretch ?? 2.5, bw = this.b1.width, bh = this.b1.height;
    const pass = (src, dst, dx, dy) => { BLUR.uniforms.tDiffuse.value = src.texture; BLUR.uniforms.dir.value.set(dx, dy); renderer.setRenderTarget(dst); blurQuad.render(renderer); };
    for (let i = 0; i < (this.o.passes ?? 2); i++) { pass(i ? this.b2 : this.rt, this.b1, sp * (i + 1) / bw, 0); pass(this.b1, this.b2, 0, sp * st * (i + 1) / bh); }
    renderer.setRenderTarget(null);
    return true;
  }
}
for (const [id, S] of Object.entries(SETS)) {
  const sp = (DOC.sets || {})[id] || {};
  if (sp.mirror === false || !(sp.mirror || LOOK.mirror)) continue;
  for (const it of sp.items || []) if (it.mirror && it.id && S.items[it.id]) {      // a desk / table / counter "mirror": true = its top reflects
    let best = null, area = 0; S.items[it.id].traverse(x => { if (!x.isMesh) return; const b = new THREE.Box3().setFromObject(x), sz = b.getSize(new THREE.Vector3());
      if (sz.y < .08 && sz.x * sz.z > area) { area = sz.x * sz.z; best = x; } });
    if (best) best.userData.mirror = Object.assign({ kind: "desk" }, it.mirror === true ? {} : it.mirror); }
  const groups = new Map();
  // one mirror per height; floors within "merge" metres of each other (a 3 cm road strip, a 15 cm curb) share one (the higher plane's)
  const tagged = []; S.scene.traverse(x => { if (x.isMesh && x.userData.mirror) tagged.push([+(new THREE.Box3().setFromObject(x).max.y).toFixed(3), x]); });
  tagged.sort((a, b) => b[0] - a[0]);
  const mg = (sp.mirror && sp.mirror.merge) ?? LOOK.mirror?.merge ?? .2;
  for (const [y, x] of tagged) { let g = [...groups.values()].find(g => g.y - y <= mg); if (!g) { g = { y, meshes: [], kind: x.userData.mirror.kind }; groups.set(y, g); } g.meshes.push(x); }
  const dflt = { desk: { f0: .04, strength: 1.6, blur: 1, distort: .01, puddles: 0, spread: 1, stretch: 1.3, diffLoss: .5, blurMax: .9 }, floor: { f0: .04, strength: 2.2, blur: 1, distort: .02, puddles: 0, spread: 1, stretch: 1.5, diffLoss: .5, blurMax: .9 },
    street: { f0: .02, strength: .85, blur: 1.6, distort: .12, puddles: .7, puddleScale: .3, wetDark: .1, diffLoss: .45, spread: .5, stretch: 8, blurMax: .8 } };
  S.mirrors = [...groups.values()].filter(g => !(sp.mirror?.planes) || sp.mirror.planes.includes(g.y))
    .map(g => new Mirror(g.meshes, g.y, Object.assign({}, dflt[g.kind] || dflt.floor, LOOK.mirror === true ? {} : LOOK.mirror || {}, sp.mirror === true ? {} : sp.mirror || {})));
}
let MIRRORS_ON = true;

// ------------------------------------------------------------------ the post chain (one composer, run once per view)
const camera = new THREE.PerspectiveCamera(30, W / H, .02, 2000);
camera.layers.enable(1);                                            // light cones, dust, rain, fire (layer 1: kept out of the DOF depth pass only)
// software WebGL (a PC without a GPU, the cloud): MSAA costs ~30 % of a frame there -> no MSAA + an FXAA pass; a real GPU keeps 4x MSAA
const glName = (() => { const gl = renderer.getContext(), x = gl.getExtension("WEBGL_debug_renderer_info"); return x ? gl.getParameter(x.UNMASKED_RENDERER_WEBGL) : ""; })();
const SOFT = /swiftshader|llvmpipe|software/i.test(glName), MSAA = LOOK.msaa ?? (SOFT ? 0 : 4);
const composer = new EffectComposer(renderer, new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, samples: MSAA }));
composer.renderToScreen = false;
const rpass = new RenderPass(new THREE.Scene(), camera); composer.addPass(rpass);
// the shadow maps are drawn once per view (by the main render): the AO / depth passes re-render the scene and three.js would
// redraw every shadow map for each of them (2-3x the shadow cost per frame)
composer.addPass(new (class extends Pass { constructor() { super(); this.needsSwap = false; } render(r) { r.shadowMap.autoUpdate = false; } })());
const ao = LOOK.ao === false ? null : new GTAOPass(rpass.scene, camera, W, H);
if (ao) { const aoSize = ao.setSize.bind(ao), k = LOOK.ao?.scale ?? .5;     // AO is soft: half resolution looks the same, costs a quarter
  ao.setSize = (w, h) => aoSize(Math.round(w * k), Math.round(h * k)); ao.setSize(W, H);
  ao.output = GTAOPass.OUTPUT.Default; ao.blendIntensity = LOOK.ao?.strength ?? 1.0; ao.updateGtaoMaterial({ radius: LOOK.ao?.radius ?? .6, distanceExponent: 1, thickness: 1, scale: 1 }); composer.addPass(ao);
  const aoRender = ao.render.bind(ao);                              // AO reads depth / normals of solid things only: no light cones / rain / dust in it
  ao.render = (...a) => { const m = camera.layers.mask; camera.layers.set(0); try { aoRender(...a); } finally { camera.layers.mask = m; } }; }
// one NaN / Inf pixel (a prop with a broken vertex) becomes a black box once the DOF and bloom spread it: zeroed here first
// + a ceiling ("nanGuard": {"max": 1000}): no lit surface comes near it (an explosion's flash ~150), but one runaway specular pixel no
// longer becomes a glowing square (the ceiling was 6e4)
if (LOOK.nanGuard !== false) composer.addPass(new ShaderPass({ uniforms: { tDiffuse: { value: null }, cap: { value: LOOK.nanGuard?.max ?? 1000 } }, vertexShader: "varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}",
  fragmentShader: "uniform sampler2D tDiffuse;uniform float cap;varying vec2 vUv;void main(){vec4 c=texture2D(tDiffuse,vUv);if(any(isnan(c))||any(isinf(c)))c=vec4(0.,0.,0.,1.);gl_FragColor=vec4(min(c.rgb,vec3(cap)),c.a);}" }));
const dof = new DOF(rpass.scene, camera, W, H); composer.addPass(dof.pass);
const bloom = new UnrealBloomPass(new THREE.Vector2(W, H), LOOK.bloom?.strength ?? .22, LOOK.bloom?.radius ?? .55, LOOK.bloom?.threshold ?? .82);
composer.addPass(bloom);
if (!MSAA) { const fx = new ShaderPass(FXAAShader); fx.material.uniforms.resolution.value.set(1 / W, 1 / H); composer.addPass(fx); }
const rtA = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType }), rtB = rtA.clone();
const copy = new ShaderPass({ uniforms: { tDiffuse: { value: null } }, vertexShader: "varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}",
  fragmentShader: "uniform sampler2D tDiffuse;varying vec2 vUv;void main(){gl_FragColor=texture2D(tDiffuse,vUv);}" });

// the grade: dissolve / dip mix, lift-gamma-gain, contrast, saturation, split-tone, vignette, grain, chromatic aberration, letterbox
const G = LOOK.grade || {};
const gradeMat = new THREE.ShaderMaterial({
  uniforms: {
    tA: { value: null }, tB: { value: null }, mixB: { value: 0 }, expA: { value: 1 }, expB: { value: 1 }, fade: { value: 0 }, fadeCol: { value: col("#000") }, flash: { value: 0 },
    lift: { value: v3(G.lift || [0, 0, 0]) }, gamma: { value: v3(G.gamma || [1, 1, 1]) }, gain: { value: v3(G.gain || [1, 1, 1]) },
    contrast: { value: G.contrast ?? 1.06 }, sat: { value: G.sat ?? .88 }, shadowTint: { value: col(G.shadows || "#1d2a33") }, highTint: { value: col(G.highlights || "#ffe9cf") },
    split: { value: G.split ?? .18 }, vignette: { value: G.vignette ?? .38 }, grain: { value: G.grain ?? .045 }, ca: { value: G.ca ?? .0012 },
    frame: { value: 0 }, bars: { value: G.bars ?? 0 }, res: { value: new THREE.Vector2(W, H) }, exposure: { value: LOOK.exposure ?? 1.0 },
    // "tonemap": "aces" (default) | "agx" | "neutral" (Khronos PBR Neutral); grade "curve": "film" = an S-curve around "pivot"
    // (power toe + shoulder: contrast never clips the shadows to 0 like (c - .5) * k did) + luminance-kept split toning
    tm: { value: { aces: 0, agx: 1, neutral: 2 }[LOOK.tonemap || "aces"] ?? 0 }, curve: { value: G.curve === "film" ? 1 : 0 }, pivot: { value: G.pivot ?? .2 },
    vigEdge: { value: new THREE.Vector2(...(G.vigEdge || [.35, 1.05])) },
  },
  vertexShader: "varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}",
  fragmentShader: `
    uniform sampler2D tA,tB; uniform float mixB,fade,flash,contrast,sat,split,vignette,grain,ca,frame,bars,exposure; uniform vec3 lift,gamma,gain,fadeCol,shadowTint,highTint; uniform vec2 res;
    uniform int tm; uniform float curve, pivot, expA, expB; uniform vec2 vigEdge;
    varying vec2 vUv;
    const vec3 LW = vec3(.2126,.7152,.0722);
    vec3 agxCurve(vec3 x){ vec3 x2 = x*x, x4 = x2*x2; return 15.5*x4*x2 - 40.14*x4*x + 31.96*x4 - 6.868*x2*x + .4298*x2 + .1191*x - .00232; }
    vec3 gradeAgx(vec3 c){   // three.js r170 AgX (Filament)
      const mat3 toR = mat3(vec3(.6274,.0691,.0164),vec3(.3293,.9195,.0880),vec3(.0433,.0113,.8956));
      const mat3 fromR = mat3(vec3(1.6605,-.1246,-.0182),vec3(-.5876,1.1329,-.1006),vec3(-.0728,-.0083,1.1187));
      const mat3 ins = mat3(vec3(.856627153315983,.137318972929847,.11189821299995),vec3(.0951212405381588,.761241990602591,.0767994186031903),vec3(.0482516061458583,.101439036467562,.811302368396859));
      const mat3 outs = mat3(vec3(1.1271005818144368,-.1413297634984383,-.14132976349843826),vec3(-.11060664309660323,1.157823702216272,-.11060664309660294),vec3(-.016493938717834573,-.016493938717834257,1.2519364065950405));
      c *= exposure; c = ins * (toR * c); c = max(c, 1e-10); c = clamp((log2(c) + 12.47393) / 16.5, 0., 1.); c = agxCurve(c); c = outs * c; c = pow(max(c, 0.), vec3(2.2)); c = fromR * c; return clamp(c, 0., 1.); }
    vec3 gradeNeutral(vec3 c){ c *= exposure; float x = min(c.r, min(c.g, c.b)); float off = x < .08 ? x - 6.25*x*x : .04; c -= off;
      float pk = max(c.r, max(c.g, c.b)); if (pk < .76) return c; float d = .24, np = 1. - d*d/(pk + d - .76); c *= np/pk; float g = 1. - 1./(.15*(pk - np) + 1.); return mix(c, vec3(np), g); }
    vec3 sCurve(vec3 x, float p, float k){ x = clamp(x, 0., 1.); vec3 lo = p * pow(x/p, vec3(k)), hi = 1. - (1.-p) * pow((1.-x)/(1.-p), vec3(k)); return mix(lo, hi, step(vec3(p), x)); }
    // the views are linear HDR (render targets get no tone mapping): ACES filmic (three.js's fit) + sRGB here, then the grade
    vec3 gradeRRT(vec3 v){ vec3 a = v*(v+0.0245786)-0.000090537; vec3 b = v*(0.983729*v+0.4329510)+0.238081; return a/b; }
    vec3 gradeAces(vec3 c){ const mat3 I = mat3(vec3(0.59719,0.07600,0.02840),vec3(0.35458,0.90834,0.13383),vec3(0.04823,0.01566,0.83777));
      const mat3 O = mat3(vec3(1.60475,-0.10208,-0.00327),vec3(-0.53108,1.10813,-0.07276),vec3(-0.07367,-0.00605,1.07602));
      c *= exposure/0.6; c = I*c; c = gradeRRT(c); c = O*c; return clamp(c,0.,1.); }
    vec3 gradeSrgb(vec3 c){ return mix(c*12.92, 1.055*pow(c, vec3(1./2.4))-0.055, step(vec3(0.0031308), c)); }
    vec3 look(sampler2D t, vec2 uv){ vec2 d=(uv-.5)*ca; return vec3(texture2D(t,uv+d).r, texture2D(t,uv).g, texture2D(t,uv-d).b); }
    float hash(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32+frame*.618); return fract(p.x*p.y); }
    void main(){
      vec3 c = look(tA, vUv) * expA; if (mixB > 0.0) c = mix(c, look(tB, vUv) * expB, mixB);
      c = max(c, 0.);
      c = gradeSrgb(tm == 1 ? gradeAgx(c) : tm == 2 ? gradeNeutral(c) : gradeAces(c));
      c = pow(max(c*gain + lift*(1.-c), 0.), 1./gamma);
      float l = dot(c, LW);
      c = mix(vec3(l), c, sat);
      if (curve > .5) {
        c = sCurve(c, pivot, contrast);
        float l2 = dot(c, LW);
        vec3 st = shadowTint / max(dot(shadowTint, LW), 1e-4), ht = highTint / max(dot(highTint, LW), 1e-4);
        c = mix(c, c*st, split*(1.-smoothstep(.0,.45,l2)));                 // cool shadows, same brightness
        c = mix(c, c*ht, split*smoothstep(.55,1.,l2));                      // warm highlights, same brightness
      } else {
        c = (c-.5)*contrast+.5;
        c = mix(c, c*shadowTint*2.2, split*(1.-smoothstep(.0,.45,l)));      // cool shadows
        c = mix(c, c*highTint*1.15, split*smoothstep(.55,1.,l));             // warm highlights
      }
      vec2 q = vUv-.5; q.x *= res.x/res.y; c *= 1. - vignette*smoothstep(vigEdge.x, vigEdge.y, length(q));
      c += (hash(vUv*res) - .5) * grain;
      c = mix(c, vec3(1.), flash);
      c = mix(c, fadeCol, fade);
      if (bars > 0. && (vUv.y < bars || vUv.y > 1.-bars)) c = vec3(0.);
      gl_FragColor = vec4(clamp(c,0.,1.), 1.);
    }`,
  depthTest: false, depthWrite: false,
});
const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), gradeMat), qScene = new THREE.Scene(), qCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
qScene.add(quad);

// ------------------------------------------------------------------ cameras
// a key: {"pos": [x,y,z], "look": [x,y,z]} or orbital {"target": [x,y,z], "dist": 12, "elev": 25, "az": 30} (+ "fov", "roll")
function keyPose(k, set) {
  const tgt = k.target ? (typeof k.target === "string" ? (set.anchor(k.target) || [0, 0, 0]) : k.target) : null;
  if (k.pos) return { pos: v3(k.pos), look: v3(k.look || tgt || [0, 0, 0]), fov: k.fov ?? 30, roll: k.roll || 0 };
  const t = tgt || [0, 0, 0], d = k.dist ?? 12, el = THREE.MathUtils.degToRad(k.elev ?? 25), az = THREE.MathUtils.degToRad(k.az ?? 0);
  return { pos: new THREE.Vector3(t[0] + d * Math.cos(el) * Math.sin(az), t[1] + d * Math.sin(el), t[2] + d * Math.cos(el) * Math.cos(az)),
           look: v3(t), fov: k.fov ?? 30, roll: k.roll || 0, orbital: { t, d, el, az } };
}
function camAt(shot, t) {
  const cam = shot.cam || {}, set = SETS[shot.set];
  const a = cam.from || cam, b = cam.to || a;
  const k = ease(cam.ease || "sine", (t - shot.t0) / Math.max(.001, shot.t1 - shot.t0 + (shot.overrun || 0)));
  const A = keyPose(a, set), B = keyPose(b, set);
  let pos, look;
  if (A.orbital && B.orbital) {                                     // orbit between two orbital keys: an arc, never a straight cut through
    const o = { t: A.orbital.t.map((x, i) => lerp(x, B.orbital.t[i], k)), d: lerp(A.orbital.d, B.orbital.d, k), el: lerp(A.orbital.el, B.orbital.el, k), az: lerp(A.orbital.az, B.orbital.az, k) };
    pos = new THREE.Vector3(o.t[0] + o.d * Math.cos(o.el) * Math.sin(o.az), o.t[1] + o.d * Math.sin(o.el), o.t[2] + o.d * Math.cos(o.el) * Math.cos(o.az));
    look = v3(o.t);
  } else { pos = A.pos.clone().lerp(B.pos, k); look = A.look.clone().lerp(B.look, k); }
  const drift = cam.drift ?? LOOK.drift ?? .012;                     // a breathing camera: never a dead still frame
  if (drift) { const s = t * .35; pos.x += drift * (fbm(s, 1.3, 7) - .5) * 4; pos.y += drift * (fbm(s, 4.1, 9) - .5) * 4; look.x += drift * (fbm(s, 8.7, 3) - .5) * 2; }
  return { pos, look, fov: lerp(A.fov, B.fov, k), roll: lerp(A.roll, B.roll, k) };
}

// ------------------------------------------------------------------ one view = one shot at time t -> a render target
function renderView(shot, t, target) {
  const set = SETS[shot.set];
  if (!set) { renderer.setRenderTarget(target); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.setRenderTarget(null); return; }   // "set": "black" (a full-screen graphic over black)
  rpass.scene = set.scene; if (ao) ao.scene = set.scene; dof.scene = set.scene;
  set.update(t, shot);
  const c = camAt(shot, t);
  camera.position.copy(c.pos); camera.up.set(0, 1, 0); camera.lookAt(c.look); if (c.roll) camera.rotateZ(THREE.MathUtils.degToRad(c.roll));
  camera.fov = c.fov; camera.updateProjectionMatrix();
  // depth of field: focus on the shot's subject (an anchor, a point, or the look point); "tilt" = the miniature band
  const f = shot.focus ?? (shot.cam || {}).focus ?? "look";
  const fp = f === "look" ? c.look : typeof f === "string" ? v3(set.anchor(f) || [c.look.x, c.look.y, c.look.z]) : Array.isArray(f) ? v3(f) : c.look;
  const D = Object.assign({}, LOOK.dof || {}, set.dof || {}, shot.dof || {});
  dof.set({ focus: camera.position.distanceTo(fp), aperture: D.aperture ?? 1.2, maxblur: D.maxblur ?? 9, tilt: D.tilt ?? 0, tiltCenter: D.tiltCenter ?? .55 });
  bloom.strength = D.bloom ?? (LOOK.bloom?.strength ?? .22);
  if (set.camFill) set.camFill.position.copy(c.pos).add(new THREE.Vector3(.3, .25, 0));
  // mirrors first: their render draws this frame's shadow maps, the main view reuses them (a mirror hides only non-casting floors)
  let shadowsDone = false;
  const mOn = !!(set.mirrors && MIRRORS_ON && shot.mirror !== false);   // a shot without mirrors: the floor must not show the image left
  if (set.mirrors) for (const M of set.mirrors) M.on(mOn);              // in the target by an earlier shot of the same set
  if (mOn) { renderer.shadowMap.autoUpdate = true; let ok = true; for (const M of set.mirrors) { const r = M.render(camera, set.scene); ok = ok && !(r && M.casts); shadowsDone = shadowsDone || r; } shadowsDone = shadowsDone && ok; }
  renderer.shadowMap.autoUpdate = !shadowsDone; composer.render(); renderer.shadowMap.autoUpdate = true;
  renderer.setRenderTarget(target); copy.material.uniforms.tDiffuse.value = composer.readBuffer.texture; copy.render(renderer, target, composer.readBuffer);
  renderer.setRenderTarget(null);
}
copy.render = function (r, target, src) { this.fsQuad.material = this.material; this.uniforms.tDiffuse.value = src.texture; r.setRenderTarget(target); this.fsQuad.render(r); };

// ------------------------------------------------------------------ per-shot metering (a camera's exposure, decided once per shot)
// LOOK.meter = {"key": .1, "strength": .5, "min": .8, "max": 2}: the shot's middle frame is metered once (centre-weighted log-average of
// the linear frame); its exposure x = (key / that average) ^ strength, clamped - dark shots come up more than bright ones, a night stays
// a night (strength < 1). A shot's own "expose": 1.2 multiplies on top (or replaces the meter when "meter": false on the shot).
const MET = LOOK.meter || null, meterRT = new THREE.WebGLRenderTarget(64, 36), meterBuf = new Uint8Array(64 * 36 * 4);
const meterQuad = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { tDiffuse: { value: null } },
  vertexShader: "varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}",
  fragmentShader: `uniform sampler2D tDiffuse; varying vec2 vUv; void main(){ float L = 0.;
    for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) { vec2 o = (vec2(float(i), float(j)) - 1.5) / vec2(256., 144.); L += log2(dot(max(texture2D(tDiffuse, vUv + o).rgb, 0.), vec3(.2126,.7152,.0722)) + 1e-4); }
    gl_FragColor = vec4(clamp((L / 16. + 14.) / 20., 0., 1.), 0., 0., 1.); }`, depthTest: false, depthWrite: false }));
const meterRT0 = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType });
function meterShot(shot) {
  if (shot._exp !== undefined) return shot._exp;
  let e = 1;
  if (MET && shot.meter !== false && SETS[shot.set]) {
    const tm = (shot.t0 + shot.t1) / 2; renderView(shot, tm, meterRT0);
    meterQuad.material.uniforms.tDiffuse.value = meterRT0.texture; renderer.setRenderTarget(meterRT); meterQuad.render(renderer);
    renderer.readRenderTargetPixels(meterRT, 0, 0, 64, 36, meterBuf); renderer.setRenderTarget(null);
    let sw = 0, sl = 0; const all = [];
    for (let y = 0; y < 36; y++) for (let x = 0; x < 64; x++) { const dx = (x + .5) / 64 - .5, dy = (y + .5) / 36 - .5, w = 1 - 1.2 * (dx * dx + dy * dy), v = meterBuf[(y * 64 + x) * 4] / 255 * 20 - 14; sw += w; sl += w * v; all.push(v); }
    shot._lavg = sl / sw;
    all.sort((a, b) => a - b); shot._l95 = all[Math.floor(all.length * .95)];
    e = Math.min(MET.max ?? 2, Math.max(MET.min ?? .8, Math.pow(2, (MET.strength ?? .5) * (Math.log2(MET.key ?? .1) - shot._lavg))));
    // "hi": the brightest 5 % of the frame (a lamp-lit page, a phone under the lamp) never pushed past this level - a close-up under a
    // hot lamp comes DOWN (to "hiMin" at most), a dark shot with a few lamps keeps its lift
    if (MET.hi) e = Math.min(e, Math.max(MET.hiMin ?? .55, MET.hi / Math.pow(2, shot._l95)));
  }
  shot._exp = e * (shot.expose ?? 1); return shot._exp;
}

// ------------------------------------------------------------------ the timeline
const SHOTS = (DOC.shots || []).map((s, i, a) => Object.assign({}, s, { i, t0: s.t, t1: (a[i + 1] || { t: DOC.duration }).t }));
let expA = 1, expB = 1;
const DUR = DOC.duration;
function shotAt(t) { let i = 0; for (let k = 0; k < SHOTS.length; k++) if (SHOTS[k].t0 <= t) i = k; return i; }

const overlay = document.getElementById("overlay");
const TEXTS = (DOC.texts || []).map((x, i) => Object.assign({ i }, x));
const textEls = TEXTS.map(x => { const el = document.createElement("div"); el.className = "tx tx-" + (x.type || "lower") + (x.cls ? " " + x.cls : ""); el.innerHTML = x.html; overlay.appendChild(el); return el; });
// the CASE FILE layer: parts of a text animate on their own times. [data-at] = seconds, data-anim = pop | fade | rise | grow | sweep |
// slide | type (typewriter, data-cps; data-keep: the letters still to come hold their place, hidden - a typed tag's box keeps its size)
// | count (data-to) | draw (an SVG stroke drawing itself), data-dur; the CSS reads --k (0..1, eased)
const PARTS = textEls.map((el, i) => ({
  parts: [...el.querySelectorAll("[data-at]")].map(p => {
    const o = { el: p, at: +p.dataset.at, dur: +(p.dataset.dur || .55), kind: p.dataset.anim || "pop", ease: p.dataset.ease || "out" };
    if (o.kind === "type") { o.full = p.textContent; p.textContent = ""; o.cps = +(p.dataset.cps || 38); o.keep = p.dataset.keep === "1"; }
    if (o.kind === "count") { o.to = +p.dataset.to; o.pre = p.dataset.pre || ""; o.suf = p.dataset.suf || ""; }
    if (o.kind === "draw") { p.setAttribute("pathLength", "1"); p.style.strokeDasharray = "1 1"; p.style.strokeDashoffset = "1"; }
    return o; }),
  push: el.querySelector(".push"), x: TEXTS[i] }));
// hand-drawn circles go round their word (measured once, before anything moves)
for (const el of textEls) for (const c of el.querySelectorAll("[data-circle]")) {
  const tg = el.querySelector("#" + c.dataset.circle), host = c.offsetParent; if (!tg || !host) continue;
  let x = 0, y = 0, e = tg; while (e && e !== host) { x += e.offsetLeft; y += e.offsetTop; e = e.offsetParent; }   // layout offsets: the paper's tilt does not count
  const pad = +(c.dataset.pad || 14);
  Object.assign(c.style, { left: (x - pad * 1.6) + "px", top: (y - pad) + "px", width: (tg.offsetWidth + pad * 3.2) + "px", height: (tg.offsetHeight + pad * 2) + "px" });
}
// film grain for the full-screen graphics (the 3D frames get theirs in the grade): one noise tile, moved every frame
{ const c = document.createElement("canvas"); c.width = c.height = 256; const g = c.getContext("2d"), id = g.createImageData(256, 256), R = rng(77);
  for (let i = 0; i < id.data.length; i += 4) { const v = R() * 255; id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; } g.putImageData(id, 0, 0);
  overlay.style.setProperty("--grain", `url(${c.toDataURL("image/png")})`); }
const fmtN = (v, to) => (Math.abs(to) % 1 ? v.toFixed(1) : Math.round(v).toLocaleString("en-US"));
function drawParts(P, t) {
  for (const o of P.parts) {
    const u = clamp((t - o.at) / o.dur), k = ease(o.ease, u);
    if (o.kind === "type") { const n = t < o.at ? 0 : Math.floor((t - o.at) * o.cps), s = o.full.slice(0, n); if (o.el._s !== s) { o.el.textContent = s; o.el._s = s;
        if (o.keep && s.length < o.full.length) { const r = document.createElement("span"); r.style.visibility = "hidden"; r.textContent = o.full.slice(s.length); o.el.appendChild(r); } }
      o.el.classList.toggle("typing", t >= o.at && n <= o.full.length + 10); o.el.style.opacity = t >= o.at ? 1 : 0; continue; }
    if (o.kind === "count") { o.el.textContent = o.pre + fmtN(o.to * ease("out", u), o.to) + o.suf; }
    if (o.kind === "draw") { o.el.style.strokeDashoffset = (1 - k).toFixed(4); o.el.style.opacity = t >= o.at ? 1 : 0; continue; }
    o.el.style.setProperty("--k", k.toFixed(4)); o.el.style.setProperty("--u", u.toFixed(4));
  }
  if (P.push) { const x = P.x, t1 = x.until ?? x.t + 4, u = clamp((t - x.t) / Math.max(.1, t1 - x.t)), pan = x.pan || [0, 0];
    P.push.style.transform = `translate(${(pan[0] * u).toFixed(2)}px, ${(pan[1] * u).toFixed(2)}px) scale(${(1 + (x.push ?? .045) * ease("soft", u)).toFixed(4)})`; }
}

function drawTexts(t, cur) {
  overlay.style.setProperty("--gx", Math.round(rng(Math.round(t * 24) + 1)() * 256) + "px");
  overlay.style.setProperty("--gy", Math.round(rng(Math.round(t * 24) + 9)() * 256) + "px");
  TEXTS.forEach((x, i) => {
    const el = textEls[i], fi = x.fadeIn ?? .6, fo = x.fadeOut ?? .5;
    const on = t >= x.t && t < (x.until ?? x.t + 4);
    if (!on) { el.style.opacity = 0; return; }
    drawParts(PARTS[i], t);
    const k = Math.min(clamp((t - x.t) / fi), clamp(((x.until ?? x.t + 4) - t) / fo));
    el.style.opacity = ease("sine", k).toFixed(3);
    const rise = (1 - ease("out", clamp((t - x.t) / (fi * 1.6)))) * (x.rise ?? 10);
    if (x.type === "label" && x.at) {                                // pinned to a 3D point of the shot's set: projected every frame
      const shot = SHOTS[cur], set = SETS[shot.set];
      const p = typeof x.at === "string" ? set.anchor(x.at) : x.at;
      if (!p) { el.style.opacity = 0; return; }
      const v = v3(p).project(camera);
      if (v.z > 1) { el.style.opacity = 0; return; }
      const sx = (v.x * .5 + .5) * W, sy = (-v.y * .5 + .5) * H;
      el.style.transform = `translate(${sx.toFixed(1)}px, ${(sy + rise).toFixed(1)}px)`;
      el.classList.toggle("left", x.side === "left");
    } else {
      el.style.transform = `translateY(${rise.toFixed(1)}px)`;
    }
    const wipe = el.querySelector(".rule"); if (wipe) wipe.style.transform = `scaleX(${ease("out", clamp((t - x.t) / (fi * 2))).toFixed(3)})`;
    const cnt = el.querySelector("[data-count]");                   // a number counting up to its value
    if (cnt) { const to = +cnt.dataset.count, k2 = ease("out", clamp((t - x.t) / (x.countDur ?? 1.6))); cnt.textContent = Math.round(to * k2).toLocaleString("en-US") + (cnt.dataset.suffix || ""); }
  });
}

let lastT = -1;
function draw(t) {
  t = clamp(t, 0, DUR - 1e-4);
  const i = shotAt(t), shot = SHOTS[i];
  const tr = shot.in || {}, trDur = tr.dur ?? (tr.type === "dissolve" ? 1.0 : tr.type === "dip" ? .8 : 0);
  let mixB = 0, fade = 0, flash = 0;
  if (tr.type === "dissolve" && i > 0 && t - shot.t0 < trDur) {
    const prev = Object.assign({}, SHOTS[i - 1], { overrun: trDur });
    expA = meterShot(SHOTS[i - 1]); expB = meterShot(shot); renderView(prev, t, rtA); renderView(shot, t, rtB); mixB = ease("sine", (t - shot.t0) / trDur);
  } else {
    expA = meterShot(shot); renderView(shot, t, rtA);
    if (tr.type === "dip" && t - shot.t0 < trDur / 2 + .001) fade = 1 - ease("sine", (t - shot.t0) / (trDur / 2));
    if (tr.type === "flash" && t - shot.t0 < (tr.dur ?? .35)) flash = 1 - ease("out", (t - shot.t0) / (tr.dur ?? .35));
  }
  const nx = SHOTS[i + 1];                                           // a dip OUT of this shot into the next one
  if (nx && (nx.in || {}).type === "dip") { const d = ((nx.in.dur ?? .8) / 2); if (nx.t0 - t < d) fade = Math.max(fade, ease("sine", 1 - (nx.t0 - t) / d)); }
  if (t < (DOC.fadeIn ?? .8)) fade = Math.max(fade, 1 - ease("sine", t / (DOC.fadeIn ?? .8)));
  if (DUR - t < (DOC.fadeOut ?? 1.2)) fade = Math.max(fade, ease("sine", 1 - (DUR - t) / (DOC.fadeOut ?? 1.2)));
  for (const e of (DOC.flashes || [])) if (t >= e.t && t < e.t + (e.dur ?? .5)) flash = Math.max(flash, (e.amount ?? .85) * (1 - ease("out", (t - e.t) / (e.dur ?? .5))));
  const U = gradeMat.uniforms;
  U.tA.value = rtA.texture; U.tB.value = rtB.texture; U.mixB.value = mixB; U.expA.value = expA; U.expB.value = expB; U.fade.value = fade; U.flash.value = flash; U.frame.value = Math.round(t * (DOC.fps || 24));
  renderer.setRenderTarget(null); renderer.render(qScene, qCam);
  drawTexts(t, i);
  lastT = t;
}

// profiling (node capture.js <hf> <out> eval <t> "window.__doc3d.prof(<t>)"): ms per frame, and per pass with the others off
function prof(t, n = 3) {
  const gl = renderer.getContext(), px = new Uint8Array(4);
  const ms = () => { renderer.setRenderTarget(null); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); return performance.now(); };   // a read-back waits for the GPU (finish() does not in software GL)
  const time = f => { f(); let a = ms(); for (let k = 0; k < n; k++) f(); return Math.round((ms() - a) / n); };
  const sh = SHOTS[shotAt(t)], out = { frame: time(() => draw(t)) };
  const en = { ao: ao ? ao.enabled : null, dof: dof.pass.enabled, bloom: bloom.enabled };
  for (const [k, p] of [["ao", ao], ["dof", dof.pass], ["bloom", bloom]]) if (p) { p.enabled = false; out["without_" + k] = time(() => renderView(sh, t, rtA)); p.enabled = true; }
  { const all = [ao, dof.pass, bloom].filter(Boolean); all.forEach(p => p.enabled = false); out.bare_scene = time(() => renderView(sh, t, rtA)); all.forEach(p => p.enabled = true); }
  out.view = time(() => renderView(sh, t, rtA));
  if (SETS[sh.set]?.mirrors?.length) { MIRRORS_ON = false; out.view_without_mirror = time(() => renderView(sh, t, rtA)); out.frame_without_mirror = time(() => draw(t)); MIRRORS_ON = true; }
  out.bounces = SETS[sh.set]?.bounces ?? 0; out.mirrors = SETS[sh.set]?.mirrors?.length ?? 0;
  const sm = renderer.shadowMap.autoUpdate; renderer.shadowMap.autoUpdate = false; out.without_shadows = time(() => renderView(sh, t, rtA)); renderer.shadowMap.autoUpdate = sm;
  let calls = 0; SETS[sh.set].scene.traverse(o => { if (o.isMesh && o.visible) calls++; }); out.meshes = calls; out.set = sh.set;
  return out;
}
// photos pinned on a corkboard / clipped to a file = stills of the video's own sets, rendered once at load through the same lens + grade
// (a text item {"photo": {"snap": {"set": "<id>", "cam": {...}, "t": 0, "aspect": 1.25}}})
const snapRT = new THREE.WebGLRenderTarget(W, H);
for (const [i, x] of TEXTS.entries()) for (const [j, sp] of (x.snaps || []).entries()) {
  const img = textEls[i].querySelector(`img[data-snap="${j}"]`); if (!img || !SETS[sp.set]) continue;
  const U = gradeMat.uniforms, buf = new Uint8Array(W * H * 4);
  renderView({ set: sp.set, cam: sp.cam || {}, t0: 0, t1: 1, focus: sp.focus, dof: sp.dof }, sp.t ?? 0, rtA);
  U.tA.value = rtA.texture; U.mixB.value = 0; U.expA.value = 1; U.fade.value = 0; U.flash.value = 0; U.frame.value = 3;
  renderer.setRenderTarget(snapRT); renderer.render(qScene, qCam); renderer.readRenderTargetPixels(snapRT, 0, 0, W, H, buf); renderer.setRenderTarget(null);
  const c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d"), id = g.createImageData(W, H);
  for (let y = 0; y < H; y++) id.data.set(buf.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
  g.putImageData(id, 0, 0);
  const a = sp.aspect ?? 1.25, cw = Math.min(W, H * a), ch = cw / a, o = document.createElement("canvas"); o.width = 900; o.height = Math.round(900 / a);
  o.getContext("2d").drawImage(c, (W - cw) / 2 + (sp.dx || 0) * W, (H - ch) / 2 + (sp.dy || 0) * H, cw, ch, 0, 0, o.width, o.height);
  img.src = o.toDataURL("image/jpeg", .9); await img.decode().catch(() => {});
}
mark("snapshots");

window.__doc3d = { SETS, SHOTS, camera, draw, camAt, prof, t: () => lastT, composer, renderer, ao, dof, bloom, mirrors: v => (MIRRORS_ON = v), meter: () => SHOTS.map(s => ({ i: s.i, set: s.set, lavg: s._lavg === undefined ? null : +s._lavg.toFixed(3), l95: s._l95 === undefined ? null : +s._l95.toFixed(3), exp: s._exp === undefined ? null : +s._exp.toFixed(3) })) };
window.__timelines = { main: { seek(t) { draw(+t); return this; }, duration: () => DUR } };
draw(0);
mark("ready");
