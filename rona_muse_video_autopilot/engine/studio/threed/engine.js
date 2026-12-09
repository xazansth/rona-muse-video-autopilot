// 3D shorts engine (three.js) - draws a scene description frame-exactly for the HyperFrames renderer.
// The page defines window.SCENE (see studio/threed/__init__.py for the format) and loads this module.
// Every frame is computed from the timeline time (a GSAP property setter, because the renderer SEEKS each frame and
// GSAP skips callbacks on seek), so renders are deterministic: same frame for the same time, any order.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RGBELoader } from "three/addons/loaders/RGBELoader.js";
import * as SkeletonUtils from "three/addons/utils/SkeletonUtils.js";
import { FontLoader } from "three/addons/loaders/FontLoader.js";
import { TextGeometry } from "three/addons/geometries/TextGeometry.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { OutlinePass } from "three/addons/postprocessing/OutlinePass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { BokehPass } from "three/addons/postprocessing/BokehPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { DecalGeometry } from "three/addons/geometries/DecalGeometry.js";
import * as BGU from "three/addons/utils/BufferGeometryUtils.js";

const LOADT = window.__load = [], mark = m => LOADT.push([m, Math.round(performance.now())]);   // load timings (preview prints them)
const S = window.SCENE, W = S.width || 1080, H = S.height || 1920, DUR = S.duration;
for (const k of ["actors", "acts", "cams", "fx", "captions", "sfx", "texts"]) if (!Array.isArray(S[k])) S[k] = [];   // optional lists
const canvas = document.getElementById("c");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H, false); renderer.setPixelRatio(1);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = S.world.exposure || 1.0;
renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.localClippingEnabled = true;   // section cuts
const scene = new THREE.Scene();
// overlay scene: titles, labels, arrows, brackets - drawn after the depth of field (sharp) and over the 3D world
const OVER = new THREE.Scene(); OVER.add(new THREE.AmbientLight(0xffffff, 1.2)); { const d = new THREE.DirectionalLight(0xffffff, 2); d.position.set(2, 4, 5); OVER.add(d); }
const cam = new THREE.PerspectiveCamera(S.fov || 42, W / H, 0.05, 2000);
// fill light that rides with the camera: faces are never lost against the sun (the bright, evenly lit explainer look). "fill": 0 to switch off
const fill = new THREE.DirectionalLight(0xffffff, S.world.fill ?? .9); fill.position.set(.4, .5, 0); fill.target.position.set(0, 0, -1); cam.add(fill, fill.target); scene.add(cam);
// rim: a soft light from behind the subjects back toward the lens - a bright edge that lifts dark fur / armour off the ground.
// "world": {"rim": 0} to switch off
const rim = new THREE.DirectionalLight(S.world.rimColor ?? 0xfff1dc, S.world.rim ?? .7); rim.position.set(-.3, .9, -1); rim.target.position.set(0, 0, 0); cam.add(rim, rim.target);
cam.near = .25;   // anything closer than 25 cm to the lens is clipped (no blurry wall of shoulder)
const lerp = (a, b, k) => a + (b - a) * k;
// eases: "in" | "out" | "linear" | "inout" (default) | "back" (overshoot, settles) | "drop" (k^2: gravity, accelerating)
const ease = (k, e) => e === "in" || e === "drop" ? k * k : e === "out" ? 1 - (1 - k) * (1 - k) : e === "linear" ? k
  : e === "back" ? 1 + 2.70158 * Math.pow(k - 1, 3) + 1.70158 * Math.pow(k - 1, 2) : k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;

// ------------------------------------------------------------------ world: real sky (HDRI) or the flat colour + grid stage
const Wd = S.world, STUDIO = Wd.preset === "studio";
if (STUDIO) {                                   // "grid studio": soft studio light, a room environment for reflections, no sky
  scene.background = new THREE.Color(Wd.deep || 0x14609f);
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromScene(new RoomEnvironment(), .04).texture;
  scene.environmentIntensity = Wd.envIntensity ?? .4;
  scene.add(new THREE.HemisphereLight(0xffffff, new THREE.Color(Wd.color || 0x1fa3dc).multiplyScalar(.6), Wd.hemi ?? .7));
  Wd.sun = Wd.sun ?? 1.5; Wd.sunDir = Wd.sunDir || [4, 12, 8];
} else if (typeof Wd.sky === "string" && Wd.sky.endsWith(".hdr")) {   // ("#rrggbb" arrives as a number: the flat colour below)
  const hdr = await new RGBELoader().loadAsync(Wd.sky); hdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.background = hdr; scene.environment = hdr; scene.backgroundBlurriness = Wd.skyBlur ?? 0.0; scene.environmentIntensity = Wd.envIntensity ?? 1.0;
} else {
  scene.background = new THREE.Color(Wd.sky || 0x8fd8f2);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x4f9cc0, 1.8));
}
mark("sky");
if (Wd.fog) scene.fog = new THREE.Fog(Wd.fog.color ?? 0xcfe3ee, Wd.fog.near ?? 30, Wd.fog.far ?? 160);
const sun = new THREE.DirectionalLight(Wd.sunColor ?? 0xffffff, Wd.sun ?? 2.4);
sun.position.set(...(Wd.sunDir || [6, 12, 7])); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -25, right: 25, top: 25, bottom: -25, far: 80 }); sun.shadow.bias = -0.0004; scene.add(sun, sun.target);
const texL = new THREE.TextureLoader();
async function groundMat(g) {
  if (!g.texture) return new THREE.MeshStandardMaterial({ color: g.color ?? 0x74cbea, roughness: .95 });
  const t = await texL.loadAsync(g.texture); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(g.repeat || 40, g.repeat || 40);
  t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  return new THREE.MeshStandardMaterial({ map: t, roughness: 1 });
}
// the grid studio: one seamless cyclorama (floor -> curved cove -> wall all round), cyan with white grid lines drawn in the
// shader (1 m cells on the floor, continuing up the cove and the wall), the wall darkening with height like a lit backdrop
function cyclorama(P = Wd) {      // P = the world (or a per-shot set) it is drawn for
  const R = P.radius || 22, C = P.cove || 6, Hh = 60, cell = P.cell || 1, prof = [], arc = [];
  for (const r of [0, R * .25, R * .5, R * .75, R]) { prof.push(new THREE.Vector2(r, 0)); arc.push(0); }
  for (let i = 1; i <= 16; i++) { const a = i / 16 * Math.PI / 2; prof.push(new THREE.Vector2(R + C * Math.sin(a), C * (1 - Math.cos(a)))); arc.push(C * a); }
  for (const h of [C + 4, C + 12, C + 25, Hh]) { prof.push(new THREE.Vector2(R + C, h)); arc.push(C * Math.PI / 2 + h - C); }
  const segs = 160, geo = new THREE.LatheGeometry(prof, segs), aS = new Float32Array((segs + 1) * prof.length);
  for (let i = 0; i <= segs; i++) for (let j = 0; j < prof.length; j++) aS[i * prof.length + j] = arc[j];
  geo.setAttribute("aS", new THREE.BufferAttribute(aS, 1));
  const mat = new THREE.MeshStandardMaterial({ color: P.color || 0x1fa3dc, roughness: .9, metalness: 0, side: THREE.DoubleSide });
  const deep = new THREE.Color(P.deep || 0x14609f), line = new THREE.Color(P.lines || 0xffffff);
  // "floor": "#3d5675" = a different floor colour (blending up the first 1.5 m of the cove); "shafts": {"n": 4, "alpha": .12,
  // "width": 2.5} = soft vertical light bands on the wall (a lit stage). Only when set: old studios compile the same shader
  const fc = P.floor ? new THREE.Color(P.floor) : null, sh_ = P.shafts ? Object.assign({ n: 4, alpha: .12, width: 2.5 }, P.shafts === true ? {} : P.shafts) : null;
  const FLOORGLSL = (fc ? `
        diffuseColor.rgb = mix(vec3(${fc.r.toFixed(4)}, ${fc.g.toFixed(4)}, ${fc.b.toFixed(4)}), diffuseColor.rgb, smoothstep(0., 1.5, vS));` : "")
    + (sh_ ? `
        { float an = atan(vWP.z, vWP.x) / 6.2832 * ${sh_.n.toFixed(1)}; float bd = 1. - smoothstep(0., ${(sh_.width / (2 * Math.PI * (R + C)) * sh_.n * .5).toFixed(4)}, abs(fract(an) - .5));
          diffuseColor.rgb += vec3(${sh_.alpha.toFixed(3)}) * bd * smoothstep(.5, 3., vS) * (1. - smoothstep(6., 30., vWP.y)); }` : "");
  mat.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, { uCell: { value: cell }, uR: { value: R }, uDeep: { value: deep }, uLine: { value: line }, uLA: { value: P.lineAlpha ?? .7 }, uEmi: { value: P.glow ?? .18 } });
    sh.vertexShader = "attribute float aS; varying float vS; varying vec3 vWP;\n" + sh.vertexShader.replace("#include <worldpos_vertex>",
      "#include <worldpos_vertex>\n vS = aS; vWP = (modelMatrix * vec4(transformed, 1.0)).xyz;");
    sh.fragmentShader = "uniform float uCell, uR, uLA, uEmi; uniform vec3 uDeep, uLine; varying float vS; varying vec3 vWP;\n" + sh.fragmentShader
      .replace("#include <color_fragment>", `#include <color_fragment>
        vec2 gc = vS < .001 ? vWP.xz : vec2(atan(vWP.z, vWP.x) * uR, vS);
        vec2 aa = fwidth(gc), d = abs(fract(gc / uCell - .5) - .5) * uCell, w = max(vec2(.018 * uCell), aa * .7);
        vec2 l2 = 1. - smoothstep(w, w + aa, d); float ln = max(l2.x, l2.y) * (1. - smoothstep(.25, .6, max(aa.x, aa.y) / uCell));
        diffuseColor.rgb = mix(diffuseColor.rgb, uDeep, smoothstep(1., 22., vWP.y) * .85);
        diffuseColor.rgb = mix(diffuseColor.rgb, uLine, ln * uLA);` + FLOORGLSL)
      .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\n totalEmissiveRadiance += diffuseColor.rgb * uEmi;");
  };
  mat.customProgramCacheKey = () => "cyclo" + FLOORGLSL;      // floor / shaft constants are baked in: one program per variant
  const m = new THREE.Mesh(geo, mat); m.receiveShadow = true; return m;
}
const ground = STUDIO ? cyclorama() : new THREE.Mesh(new THREE.PlaneGeometry(Wd.groundSize || 400, Wd.groundSize || 400), await groundMat(Wd.ground || {}));
if (!STUDIO) ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; ground.userData.world = true; scene.add(ground);
for (const st of Wd.strips || []) {           // e.g. a dirt race track: {texture, from:[x,z], to:[x,z], width, repeat}
  const len = Math.hypot(st.to[0] - st.from[0], st.to[1] - st.from[1]);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(st.width || 3, len), await groundMat({ texture: st.texture, repeat: 1 }));
  m.material.map.repeat.set(1, len / (st.width || 3)); m.rotation.x = -Math.PI / 2; m.receiveShadow = true;
  m.userData.world = true; m.position.set((st.from[0] + st.to[0]) / 2, .01, (st.from[1] + st.to[1]) / 2); m.rotation.z = -Math.atan2(st.to[0] - st.from[0], st.to[1] - st.from[1]);
  scene.add(m);
}
for (const mk of Wd.markings || []) {          // lane / road markings: {"from": [x, z], "to": [x, z], "width": .12, "dash": [1.2, .8], "color"}
  const len = Math.hypot(mk.to[0] - mk.from[0], mk.to[1] - mk.from[1]), d = mk.dash || null, cv = document.createElement("canvas"); cv.width = 4; cv.height = 256;
  const x = cv.getContext("2d"); x.fillStyle = "#fff"; if (!d) x.fillRect(0, 0, 4, 256); else x.fillRect(0, 0, 4, 256 * d[0] / (d[0] + d[1]));
  const tx = new THREE.CanvasTexture(cv); tx.wrapT = THREE.RepeatWrapping; tx.repeat.set(1, d ? len / (d[0] + d[1]) : 1);
  const m = new THREE.Mesh(new THREE.PlaneGeometry(mk.width || .12, len), new THREE.MeshStandardMaterial({ color: new THREE.Color(mk.color || 0xffffff), alphaMap: tx, transparent: true, roughness: .6, depthWrite: false }));
  m.rotation.x = -Math.PI / 2; m.rotation.z = -Math.atan2(mk.to[0] - mk.from[0], mk.to[1] - mk.from[1]); m.position.set((mk.from[0] + mk.to[0]) / 2, .004, (mk.from[1] + mk.to[1]) / 2);
  m.receiveShadow = true; m.userData.world = true; scene.add(m);
}
if (Wd.grid && !STUDIO) { const g = new THREE.GridHelper(400, 800, 0xffffff, 0xffffff); g.material.opacity = Wd.grid; g.material.transparent = true; g.position.y = .006; g.userData.world = true; scene.add(g); }
// ------------------------------------------------------------------ per-shot sets: "sets": {"lab": {"preset": "white"}, "cave": {"preset":
// "dark", "lights": [{"at": [x, y, z], "color", "intensity": 20}]}, ...} + a camera key "set": "lab" (holds until a key names another
// set); actor "set": "lab" | ["lab", "cave"] = only there. Presets: studio (the cyclorama, any "color" / "deep" / "lineAlpha"),
// white (high-key lab), night, dark (black, rim light: caves, inside a body), blueprint. Set keys: the studio keys + "exposure",
// "hemi", "sun", "sunColor", "fill", "rim", "envIntensity", "fog": {color, near, far}, "grade": {...} (overrides while on)
const SETPRE = { studio: {}, white: { color: 0xe6ebf0, deep: 0x9fd3ff, lineAlpha: 0, glow: .08, exposure: .85, hemi: .55, sun: 1.1, fill: .35 },
  night: { color: 0x1a2238, deep: 0x0b1020, lineAlpha: 0, glow: .05, exposure: .8, hemi: .25, sun: .45, sunColor: 0x9fb4ff, fog: { color: 0x0b1020, near: 18, far: 70 }, fill: .35, rim: .9 },
  dark: { color: 0x0a0a0c, deep: 0x020203, lineAlpha: 0, glow: 0, exposure: .95, hemi: .06, sun: .15, fill: .2, rim: 1.1 },
  blueprint: { color: 0x1d63b0, deep: 0x0f3d73, lineAlpha: .35, glow: .2, hemi: .7 } };
const SETS = {};
for (const [name, c0] of Object.entries(S.sets || {})) {
  const cfg = { ...SETPRE[c0.preset || "studio"], ...c0 }, m = cyclorama({ radius: Wd.radius, cove: Wd.cove, cell: Wd.cell, ...cfg });
  m.userData.world = true; m.visible = false; scene.add(m);
  const hemi = new THREE.HemisphereLight(0xffffff, new THREE.Color(cfg.color ?? 0x1fa3dc).multiplyScalar(.6), cfg.hemi ?? .7); hemi.visible = false; scene.add(hemi);
  const lights = (cfg.lights || []).map(l => { const L = new THREE.PointLight(new THREE.Color(l.color || 0xffffff), 0, l.distance ?? 12, 2); L.position.set(...(l.at || [0, 2, 0])); L.userData.i = l.intensity ?? 20; scene.add(L); return L; });
  SETS[name] = { cfg, m, hemi, lights, bg: new THREE.Color(cfg.deep ?? 0x14609f), fog: cfg.fog ? new THREE.Fog(cfg.fog.color ?? 0x0b1020, cfg.fog.near ?? 20, cfg.fog.far ?? 80) : null };
}
const BASEW = { bg: scene.background, env: scene.environment, fog: scene.fog, exposure: renderer.toneMappingExposure, envI: scene.environmentIntensity, sun: sun.intensity, sunC: sun.color.clone(),
  hemis: scene.children.filter(o => o.isHemisphereLight) };
let SETNOW = null;
function setAt(t) { if (!S.sets) return null; let s_ = null; for (const k of camKeys()) { if (k.t > t) break; if (k.set !== undefined) s_ = k.set; } return SETS[s_] ? s_ : null; }
function applySet(name) {
  if (name === SETNOW) return; SETNOW = name; const st = SETS[name];
  ground.visible = !st; for (const h of BASEW.hemis) h.visible = !st;
  for (const k in SETS) { const o = SETS[k], on = o === st; o.m.visible = on; o.hemi.visible = on; for (const L of o.lights) L.intensity = on ? L.userData.i : 0; }
  scene.background = st ? st.bg : BASEW.bg; scene.fog = st ? st.fog : BASEW.fog; scene.environment = st ? roomEnv() : BASEW.env;
  renderer.toneMappingExposure = st ? (st.cfg.exposure ?? 1) : BASEW.exposure; scene.environmentIntensity = st ? (st.cfg.envIntensity ?? .4) : BASEW.envI;
  sun.intensity = st ? (st.cfg.sun ?? 1.5) : BASEW.sun; sun.color.copy(st && st.cfg.sunColor !== undefined ? new THREE.Color(st.cfg.sunColor) : BASEW.sunC);
  fill.intensity = st ? (st.cfg.fill ?? .45) : (Wd.fill ?? .9); rim.intensity = st ? (st.cfg.rim ?? .5) : (Wd.rim ?? .7);
  if (GRADE) { const g = { ...G, ...(st && st.cfg.grade || {}) }; GRADE.uniforms.sat.value = g.sat; GRADE.uniforms.con.value = g.contrast; GRADE.uniforms.warm.value = g.warm; GRADE.uniforms.vig.value = g.vignette; }
  for (const o of WORLDX) o.visible = !st;            // the world's own lane markings / strips / grid belong to the world, not to a set
}
const WORLDX = scene.children.filter(o => o.userData.world && o !== ground && !Object.values(SETS).some(s => s.m === o));
// glows on a BRIGHT backdrop: additive light (jets, rings, glow discs, fire, emerge flashes) on the bright cyan / white void adds
// up to white (the round-3 showcase's fire read as steam). On a bright backdrop those effects draw "over" (normal blending, their
// own saturated colour, a crisper edge); on dark worlds / sets (night, dark, blueprint, dark skies) they stay additive and glow.
// Per effect "blend": "add" | "normal" forces one; scene "hotBlend": "add" | "normal" forces every one of them.
let HOTOVER = false; const BRIGHT = {};
const lumOf = c => { const k = new THREE.Color(c); return .2126 * k.r + .7152 * k.g + .0722 * k.b; };
function brightNow() {
  if (S.hotBlend === "add" || S.hotBlend === "normal") return S.hotBlend === "normal";
  const key = SETNOW || ""; if (BRIGHT[key] !== undefined) return BRIGHT[key];
  let b;
  if (SETNOW) { const c = SETS[SETNOW].cfg; b = (lumOf(c.color ?? 0x1fa3dc) + lumOf(c.deep ?? 0x14609f)) / 2 * (c.exposure ?? 1) > .1; }
  else if (STUDIO) b = (lumOf(Wd.color || 0x1fa3dc) + lumOf(Wd.deep || 0x14609f)) / 2 * (Wd.exposure || 1) > .1;
  else if (Wd.sky && String(Wd.sky).endsWith(".hdr")) b = !Wd.night && (Wd.exposure ?? 1) > .5;
  else b = lumOf(Wd.sky || 0x8fd8f2) > .1;
  return (BRIGHT[key] = b);
}
const overFx = f => f && f.blend ? f.blend === "normal" : HOTOVER;     // this effect draws "over" (normal blending) right now
const WARNED = new Set();
const warnOnce = (k, msg) => { if (!WARNED.has(k)) { WARNED.add(k); console.warn("[threed] " + msg); } };

// ------------------------------------------------------------------ actors: one model file (+ extra animation files on the same rig)
const L = new GLTFLoader(), CACHE = {}, CLIPS = {};
const TEXLUM = new Map();
function texLum(tex) {                                 // linear luminance of a texture's bright parts (16x16 sample), cached
  if (!tex || !tex.image) return 1; if (TEXLUM.has(tex)) return TEXLUM.get(tex);
  let v = .5;
  try { const c = document.createElement("canvas"); c.width = c.height = 16; const x = c.getContext("2d"); x.drawImage(tex.image, 0, 0, 16, 16);
    const d = x.getImageData(0, 0, 16, 16).data, L = u => Math.pow(u / 255, 2.2), ls = [];
    for (let i = 0; i < d.length; i += 4) if (d[i + 3] > 128) ls.push(.2126 * L(d[i]) + .7152 * L(d[i + 1]) + .0722 * L(d[i + 2]));
    ls.sort((p, q) => p - q); v = ls.length ? ls[Math.floor(ls.length * .9)] : .5; } catch (e) {}   // the bright parts (90th percentile), not the average
  TEXLUM.set(tex, v); return v;
}
function capAlbedo(mt) {
  if (!mt || !mt.color || mt.userData.capped) return; mt.userData.capped = true;
  const cap = Wd.albedoCap ?? .5, c = mt.color, lum = (.2126 * c.r + .7152 * c.g + .0722 * c.b) * texLum(mt.map);
  if (lum > cap) mt.color.multiplyScalar(cap / lum);
  if (lum > .35 && mt.roughness !== undefined && mt.roughness < .5) mt.roughness = .5;     // no white specular blow-out on pale shiny paint
  if (mt.envMapIntensity !== undefined && lum > .35) mt.envMapIntensity = Math.min(mt.envMapIntensity ?? 1, .75);
  // per-material highlight roll-off: lit radiance above the knee is compressed before tone mapping, so a white or gold plate
  // in full sun keeps its shading instead of clipping flat ("world": {"highlight": .7} = the knee, 0 = off)
  const knee = Wd.highlight ?? .42;
  if (knee > 0 && !mt.onBeforeCompile.__hl) {
    const prev = mt.onBeforeCompile;
    mt.onBeforeCompile = (sh, r) => { prev && prev.call(mt, sh, r);
      sh.fragmentShader = sh.fragmentShader.replace("#include <opaque_fragment>", `{ float lo = dot(outgoingLight, vec3(.2126, .7152, .0722));
        if (lo > ${knee.toFixed(3)}) outgoingLight *= (${knee.toFixed(3)} + (lo - ${knee.toFixed(3)}) / (1. + (lo - ${knee.toFixed(3)}) * 2.2)) / lo; }
        #include <opaque_fragment>`); };
    mt.onBeforeCompile.__hl = true; mt.customProgramCacheKey = () => "hl" + knee; mt.needsUpdate = true;
  }
}
async function load(url) {
  if (url.startsWith("proc:")) return CACHE[url] || (CACHE[url] = { scene: procModel(url.slice(5)), animations: [] });
  if (!CACHE[url]) CACHE[url] = await L.loadAsync(url); return CACHE[url];
}
// props drawn in code (no model file): "proc:bow" (longbow: curved yew limbs, leather grip, string), "proc:arrow",
// "proc:target" (straw archery boss on a stand). Sized / attached like any prop ("height", "attach" with "point": "up").
function bowString(g, nock) {                         // string halves from the limb tips to the nock point (bow-local)
  g.traverse(m => {
    const r = m.userData.role; if (r !== "strTop" && r !== "strBot") return;
    const tip = new THREE.Vector3(.02, r === "strTop" ? .75 : -.75, 0), d = nock.clone().sub(tip), L = d.length();
    m.position.copy(tip).addScaledVector(d, .5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.normalize()); m.scale.set(1, L, 1);
    if (r === "strTop") { const nk = g.children.find(c => c.userData.role === "nocked"); if (nk) nk.position.copy(nock); }
  });
}
function textCanvas(lines, w, h, bg) {                // a board face: big text + optional small line under it
  const c = document.createElement("canvas"); c.width = 1024; c.height = Math.round(1024 * h / w); const x = c.getContext("2d");
  if (bg) { x.fillStyle = bg; x.fillRect(0, 0, c.width, c.height); }
  x.textAlign = "center"; x.textBaseline = "middle"; x.fillStyle = "#ffffff";
  const [big, sub] = lines; let fs = c.height * (sub ? .46 : .6); x.font = `900 ${fs}px "Arial Black",Arial,sans-serif`;
  while (x.measureText(big).width > c.width * .9 && fs > 10) { fs *= .92; x.font = `900 ${fs}px "Arial Black",Arial,sans-serif`; }
  x.fillText(big, c.width / 2, c.height * (sub ? .4 : .5));
  if (sub) { x.globalAlpha = .9; x.font = `700 ${c.height * .17}px Arial,sans-serif`; x.fillText(sub, c.width / 2, c.height * .8); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
// ------------------------------------------------------------------ anatomy drawn in code (no meshes to licence)
// tissue textures: a height field of cross-striations (sarcomere bands across the fibre) + lengthwise grooves (myofibrils),
// turned into a normal map (wet, ribbed surface) and an albedo map (darker in the grooves). u = along the fibre, v = around it
const TISSUE = {};
function tissueTex() {
  if (TISSUE.n) return TISSUE;
  const w = 512, h = 128, Hf = new Float32Array(w * h);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const u = i / w, v = j / h;
    const cross = Math.pow(.5 + .5 * Math.sin(u * Math.PI * 2 * 64 + Math.sin(v * Math.PI * 2 * 2) * .9), 2.2);
    const groove = Math.pow(.5 + .5 * Math.sin(v * Math.PI * 2 * 7 + Math.sin(u * Math.PI * 2 * 3) * 1.4), .8);
    Hf[j * w + i] = cross * .45 + groove * .55 + (rnd(i * 131 + j, 5) - .5) * .06;
  }
  const mk = fn => { const c = document.createElement("canvas"); c.width = w; c.height = h; const x = c.getContext("2d"), im = x.createImageData(w, h);
    for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) fn(im.data, (j * w + i) * 4, i, j); x.putImageData(im, 0, 0);
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; return t; };
  TISSUE.n = mk((d, k, i, j) => { const hl = Hf[j * w + (i + w - 1) % w], hr = Hf[j * w + (i + 1) % w], hu = Hf[((j + h - 1) % h) * w + i], hd = Hf[((j + 1) % h) * w + i];
    let nx = (hl - hr) * 3, ny = (hu - hd) * 3; const l = Math.hypot(nx, ny, 1); d[k] = (nx / l * .5 + .5) * 255; d[k + 1] = (ny / l * .5 + .5) * 255; d[k + 2] = (1 / l * .5 + .5) * 255; d[k + 3] = 255; });
  TISSUE.c = mk((d, k, i, j) => { const v = 150 + 105 * Math.min(1, Hf[j * w + i] * 1.1); d[k] = d[k + 1] = d[k + 2] = v; d[k + 3] = 255; });
  TISSUE.c.colorSpace = THREE.SRGBColorSpace;
  return TISSUE;
}
// a tube along a curve whose radius varies (r(u), u = 0..1 along it): fibres taper into tendons and fray at a tear
function taperTube(curve, rFn, segs = 40, rad = 10, u0 = 0, u1 = 1) {
  const P = [], N = [], UV = [], I = [], fr = curve.computeFrenetFrames(segs, false);
  for (let s = 0; s <= segs; s++) {
    const u = u0 + (u1 - u0) * s / segs, c = curve.getPointAt(u), r = Math.max(1e-4, rFn(u));
    const fs = Math.min(segs, Math.round(s)), n = fr.normals[fs], b = fr.binormals[fs];
    for (let k = 0; k <= rad; k++) { const a = k / rad * Math.PI * 2, cs = Math.cos(a), sn = Math.sin(a);
      const nx = cs * n.x + sn * b.x, ny = cs * n.y + sn * b.y, nz = cs * n.z + sn * b.z;
      P.push(c.x + nx * r, c.y + ny * r, c.z + nz * r); N.push(nx, ny, nz); UV.push(u, k / rad); }
  }
  for (let s = 0; s < segs; s++) for (let k = 0; k < rad; k++) { const a = s * (rad + 1) + k, b = a + rad + 1; I.push(a, a + 1, b, b, a + 1, b + 1); }   // outward-facing
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(N, 3));
  g.setAttribute("uv", new THREE.Float32BufferAttribute(UV, 2)); g.setIndex(I); return g;
}
function tint(geo, c) {                                // a flat vertex colour on a geometry (merged fibres keep their own shade)
  const n = geo.attributes.position.count, C = new Float32Array(n * 3); for (let i = 0; i < n; i++) { C[i * 3] = c.r; C[i * 3 + 1] = c.g; C[i * 3 + 2] = c.b; }
  geo.setAttribute("color", new THREE.BufferAttribute(C, 3)); return geo;
}
// fascia / sheath look: a thin wet film that is clear where you look straight through it and milky at its edges (fresnel)
function filmMat(color, op = .55) {
  const m = new THREE.MeshPhysicalMaterial({ color, roughness: .18, metalness: 0, clearcoat: 1, clearcoatRoughness: .12, sheen: 1, sheenColor: new THREE.Color(0xffe4ea),
    sheenRoughness: .35, transparent: true, opacity: op, depthWrite: false, side: THREE.DoubleSide });
  m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace("#include <opaque_fragment>", `
      float fres = pow(1. - abs(dot(normalize(normal), normalize(vViewPosition))), 2.2);
      diffuseColor.a *= mix(.12, 1., fres);
      #include <opaque_fragment>`); };
  m.customProgramCacheKey = () => "film"; return m;
}
// the muscle: a fusiform belly of ~70 tapered fibres grouped in 7 fascicles (each its own shade, inner ones darker), dark
// endomysium core between them, white glossy tendons at both ends, a translucent fascia sheath with a few surface vessels.
// "tears": share of torn fibres - each torn fibre is two pieces whose ends taper and FRAY into fibrils, with blood beads;
// actor keys "tearAt": "@word" (the tears rip open on that word, else they are open), "swell": {"t", "to": 1.15, "dur", "glow"}
// (the belly swells + glows inflamed red), the "sheath" fades with {"type": "fade", "on": id, "part": "sheath"}.
function muscleModel(g, a) {
  const L = 1.2, R = .26, uA = .17, uB = .83, tears = a.tears ?? .35, T = tissueTex();
  const prof = u => u <= uA || u >= uB ? 0 : Math.pow(Math.sin(Math.PI * (u - uA) / (uB - uA)), .62);
  const Y = u => -L / 2 + u * L;
  const fibreMat = new THREE.MeshPhysicalMaterial({ color: 0xffffff, vertexColors: true, map: T.c, normalMap: T.n, normalScale: new THREE.Vector2(.9, .9),
    roughness: .38, clearcoat: .6, clearcoatRoughness: .25, sheen: .45, sheenColor: new THREE.Color(0xff7484), sheenRoughness: .45, emissive: new THREE.Color(0x000000) });
  for (const t of [T.c, T.n]) t.repeat.set(3, 1);
  fibreMat.userData.role = "fibreMat"; const tornMat = fibreMat.clone();   // torn pieces: their own material (they glow yellow when they rip)
  const coreMat = new THREE.MeshStandardMaterial({ color: 0x3a0610, roughness: .6, emissive: new THREE.Color(0x000000) });
  const tendonMat = new THREE.MeshPhysicalMaterial({ color: 0xe9e1d4, roughness: .28, clearcoat: 1, clearcoatRoughness: .15, sheen: .6, sheenColor: new THREE.Color(0xffffff),
    normalMap: T.n, normalScale: new THREE.Vector2(.35, .35) });
  const merge = geos => BGU.mergeGeometries(geos, false);
  // fascicles: one in the middle, six around; fibres inside each on a sunflower spiral
  const FAS = [[0, 0], ...Array.from({ length: 6 }, (_, k) => [Math.cos(k * 1.047 + .3) * .63, Math.sin(k * 1.047 + .3) * .63])], NF = a.fibres || 30;
  const keep = [], pieces = [], whole = [], lo = [];   // lo = the far LOD: every 5th fibre, thicker, coarse
  let fi = 0;
  FAS.forEach(([cx, cz], fa) => {
    const shade = new THREE.Color().setHSL(.985 + rnd(fa, 3) * .02, .78 + rnd(fa, 4) * .12, .24 + rnd(fa, 5) * .05);
    const depth = 1 - .5 * (1 - Math.hypot(cx, cz) / .63);        // inner fascicles darker
    for (let j = 0; j < NF; j++, fi++) {
      const ang = j * 2.39996, rr = Math.sqrt((j + .5) / NF) * .29, ox = cx + Math.cos(ang) * rr, oz = cz + Math.sin(ang) * rr, tw = .35 + rnd(fi, 7) * .2;
      const pts = []; for (let s = 0; s <= 14; s++) { const u = uA - .015 + (uB - uA + .03) * s / 14, p = prof(Math.min(uB - .001, Math.max(uA + .001, u))) * R * .9, a_ = (u - .5) * tw;
        const x = ox * Math.cos(a_) - oz * Math.sin(a_), z = ox * Math.sin(a_) + oz * Math.cos(a_); pts.push(new THREE.Vector3(x * p, Y(u), z * p)); }
      const cv = new THREE.CatmullRomCurve3(pts), rf = .0175 * Math.sqrt(30 / NF) * (.85 + rnd(fi, 8) * .3);
      const rFn = u => rf * (.28 + .72 * Math.pow(Math.max(0, Math.sin(Math.PI * u)), .55));
      const col = shade.clone().multiplyScalar(depth * (.85 + rnd(fi, 9) * .3));
      // "tearSide": [x, y, z] (the muscle's own axes, y = along it) = the tears gather on the side the camera sees
      const ts = a.tearSide, side_ = ts ? (ox * ts[0] + oz * ts[2]) / (Math.hypot(ox, oz) || 1) / (Math.hypot(ts[0], ts[2]) || 1) : 1;
      const pt_ = ts ? (side_ > .25 && Math.hypot(ox, oz) > .45 ? Math.min(.95, tears * 2.4) : 0) : tears;
      if (rnd(fi, 21) < pt_) {                          // torn: two pieces with frayed ends; they part on "tearAt"
        whole.push(tint(taperTube(cv, rFn, 30, 10), col));   // the same fibre intact (shown until the tear opens)
        const uc = ts ? .4 + rnd(fi, 22) * .2 : .3 + rnd(fi, 22) * .4, gp = ts ? .06 + rnd(fi, 23) * .06 : .035 + rnd(fi, 23) * .05;
        for (const side of [-1, 1]) {
          const geos = [tint(side < 0 ? taperTube(cv, u => rFn(u) * (u > uc - .06 ? .55 + .45 * (uc - u) / .06 : 1), 26, 10, 0, uc)
                                       : taperTube(cv, u => rFn(u) * (u < uc + .06 ? .55 + .45 * (u - uc) / .06 : 1), 26, 10, uc, 1), col)];
          const end = cv.getPointAt(uc), tg = cv.getTangentAt(uc).multiplyScalar(-side);   // pointing out of the torn end
          const sideA = new THREE.Vector3(0, 1, 0).cross(tg).normalize(), sideB = tg.clone().cross(sideA);
          for (let k = 0; k < 10; k++) {               // fraying: fine strands continuing out of the torn end, splaying a little
            const an = rnd(fi * 13 + k, 31) * 6.283, rr_ = Math.sqrt(rnd(fi * 13 + k, 32)) * rf * .75;
            const off = sideA.clone().multiplyScalar(Math.cos(an) * rr_).addScaledVector(sideB, Math.sin(an) * rr_), p0 = end.clone().addScaledVector(tg, -rf * .4).add(off);
            const sp_ = off.clone().normalize().multiplyScalar(.35 + rnd(fi * 13 + k, 33) * .3), ln = .012 + rnd(fi * 13 + k, 34) * .026;
            const c2 = new THREE.CatmullRomCurve3([p0, p0.clone().addScaledVector(tg, ln * .5).addScaledVector(sp_, ln * .15), p0.clone().addScaledVector(tg, ln).addScaledVector(sp_, ln * .5)]);
            geos.push(tint(taperTube(c2, u => .0036 * (1 - u * .85), 8, 5), col.clone().multiplyScalar(1.1 + rnd(fi * 13 + k, 35) * .2)));
          }
          const m = new THREE.Mesh(merge(geos), tornMat); m.userData = { role: "piece", dir: tg.toArray(), gap: gp }; g.add(m); pieces.push(m);
        }
      } else { keep.push(tint(taperTube(cv, rFn, 30, 8), col)); if (j % 5 === 0) lo.push(tint(taperTube(cv, u => rFn(u) * 2.1, 12, 6), col)); }
    }
  });
  const fib = new THREE.Mesh(merge(keep), fibreMat); fib.userData.role = "fibre"; g.add(fib);
  if (lo.length) { const lm = new THREE.Mesh(merge(lo), fibreMat); lm.userData.role = "fibreLo"; lm.visible = false; g.add(lm); }
  if (whole.length) { const wm = new THREE.Mesh(merge(whole), fibreMat); wm.userData.role = "whole"; wm.visible = false; g.add(wm); }
  const lath = (fn, n = 48) => { const p = []; for (let s = 0; s <= n; s++) { const u = s / n; p.push(new THREE.Vector2(Math.max(.002, fn(u)), Y(u))); } return p; };
  const core = new THREE.Mesh(new THREE.LatheGeometry(lath(u => prof(u) * R * .5), 32), coreMat); core.userData.role = "core"; g.add(core);
  for (const [a0, a1] of [[0, uA + .05], [uB - .05, 1]]) {          // tendons: flattened, tapering away from the belly
    const c = new THREE.CatmullRomCurve3([new THREE.Vector3(0, Y(a0), 0), new THREE.Vector3(0, Y(a1), 0)]);
    const tg = taperTube(c, u => { const near = a0 === 0 ? u : 1 - u; return .03 + .075 * Math.pow(near, 2.2); }, 24, 18); tg.scale(1.35, 1, .7);
    const m = new THREE.Mesh(tg, tendonMat); m.userData.role = "tendon"; g.add(m);
  }
  const sh = new THREE.Mesh(new THREE.LatheGeometry(lath(u => Math.max(prof(u) * R * 1.03, .045), 64), 64), filmMat(0xf6cfd6, .6));
  sh.userData.role = "sheath"; sh.renderOrder = 3; g.add(sh);
  const vm = new THREE.MeshPhysicalMaterial({ color: 0x8a0f22, roughness: .3, clearcoat: 1 }), vb = new THREE.MeshPhysicalMaterial({ color: 0x3b3f9a, roughness: .3, clearcoat: 1 });
  for (let v = 0; v < 3; v++) {                         // small surface vessels winding over the belly
    const pts = []; for (let s = 0; s <= 10; s++) { const u = uA + .05 + (uB - uA - .1) * s / 10, an = v * 2.1 + s * .25 + Math.sin(s * .9 + v) * .2, p = prof(u) * R * 1.035;
      pts.push(new THREE.Vector3(Math.cos(an) * p, Y(u), Math.sin(an) * p)); }
    const m = new THREE.Mesh(taperTube(new THREE.CatmullRomCurve3(pts), u => .0055 * (1 - .5 * u), 40, 6), v === 1 ? vb : vm); m.userData.role = "vessel"; g.add(m);
  }
  g.userData.muscle = true;
}
// a procedural brain: an ellipsoid whose surface is folded by ridged noise (gyri / sulci), a deep midline fissure, a cerebellum
function brainMesh(color) {
  const mat = new THREE.MeshPhysicalMaterial({ color: new THREE.Color(color || 0xeaa3ad), roughness: .42, clearcoat: .6, clearcoatRoughness: .3, sheen: 1,
    sheenColor: new THREE.Color(0xffd6de), sheenRoughness: .4, emissive: new THREE.Color(0x000000) });
  const dirs = Array.from({ length: 9 }, (_, i) => new THREE.Vector3(rnd(i, 51) - .5, rnd(i, 52) - .5, rnd(i, 53) - .5).normalize());
  const fold = p => { let n = 0; dirs.forEach((d, i) => { n += Math.sin(p.dot(d) * (9 + i * 1.7) + i * 1.3); }); n /= 3; return 1 - Math.abs(Math.sin(n * 2.2)); };
  const mk = (rx, ry, rz, deep, fiss) => {
    const geo = new THREE.SphereGeometry(1, 128, 96), P = geo.attributes.position, v = new THREE.Vector3();
    for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); const f = fold(v);
      let d = 1 - deep * (1 - f) * (1 - f);
      if (fiss) d -= .22 * Math.exp(-Math.pow(v.x / .07, 2)) * Math.max(0, v.y + .3);   // the gap between the hemispheres
      v.multiplyScalar(d); P.setXYZ(i, v.x * rx, v.y * ry, v.z * rz); }
    geo.computeVertexNormals(); return geo;
  };
  const g = new THREE.Group();
  const cer = mk(.07, .055, .085, .09, true); g.add(new THREE.Mesh(cer, mat));
  const cb = mk(.042, .025, .03, .05, false); cb.translate(0, -.04, -.06); g.add(new THREE.Mesh(cb, mat));
  g.userData.brainMat = true; g.children.forEach(m => m.userData.role = "brain");
  return g;
}
// a red blood cell (biconcave disc, Evans-Fung profile), diameter 1
let RBC = null;
function rbcGeo() {
  if (RBC) return RBC; const p = [];
  for (let i = 0; i <= 24; i++) { const r = i / 24, h = .5 * Math.sqrt(Math.max(0, 1 - r * r)) * (.207 + 2.003 * r * r - 1.123 * r ** 4); p.push(new THREE.Vector2(r * .5, h * .5 + .002)); }
  for (let i = 24; i >= 0; i--) { const r = i / 24, h = .5 * Math.sqrt(Math.max(0, 1 - r * r)) * (.207 + 2.003 * r * r - 1.123 * r ** 4); p.push(new THREE.Vector2(r * .5, -h * .5 - .002)); }
  RBC = new THREE.LatheGeometry(p.reverse(), 28); RBC.computeVertexNormals(); return RBC;
}
// the stunt track's centreline (metres, along +z): "straight" ("length": 12), "ramp" (rises "radius" m over "length"), "loop" (an
// entry straight, a vertical loop of "radius" whose exit is "drift" m to the side so it passes the entry, an exit straight)
const TRACKS = {};                                   // proc:track centrelines + frames by actor id (path acts ride them)
function trackCurve(a) {
  const L = a.length ?? 12, R = a.radius ?? 3, dr = a.drift ?? 2.6, sh = a.shape || "loop", P = [];
  if (sh === "straight") for (let i = 0; i <= 8; i++) P.push(new THREE.Vector3(0, 0, -L / 2 + L * i / 8));
  else if (sh === "ramp") for (let i = 0; i <= 16; i++) { const u = i / 16; P.push(new THREE.Vector3(0, R * Math.pow(Math.max(0, (u - .35) / .65), 2), -L / 2 + L * u)); }
  else { for (let i = 0; i <= 4; i++) P.push(new THREE.Vector3(0, 0, -L / 2 + (L / 2) * i / 4 * .9));
    for (let i = 1; i < 24; i++) { const th = i / 24 * Math.PI * 2; P.push(new THREE.Vector3(dr * (th - Math.sin(th)) / (2 * Math.PI), R - R * Math.cos(th), R * Math.sin(th))); }
    for (let i = 0; i <= 4; i++) P.push(new THREE.Vector3(dr, 0, (L / 2) * .1 + (L / 2) * .9 * i / 4)); }
  return new THREE.CatmullRomCurve3(P, false, "centripetal");
}
function procModel(kind, a = {}) {
  const g = new THREE.Group(), wood = new THREE.MeshStandardMaterial({ color: 0x7a4a24, roughness: .7 });
  if (kind === "bow") {
    const curve = new THREE.QuadraticBezierCurve3(new THREE.Vector3(.02, -.75, 0), new THREE.Vector3(-.26, 0, 0), new THREE.Vector3(.02, .75, 0));
    g.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 40, .016, 8), wood));
    const grip = new THREE.Mesh(new THREE.CylinderGeometry(.024, .024, .16, 10), new THREE.MeshStandardMaterial({ color: 0x2b1a10, roughness: .9 })); grip.position.x = -.12; g.add(grip);
    const sm = new THREE.MeshStandardMaterial({ color: 0xe8e2d0, roughness: .6 });
    for (const role of ["strTop", "strBot"]) { const m = new THREE.Mesh(new THREE.CylinderGeometry(.003, .003, 1, 4), sm); m.userData.role = role; g.add(m); }
    const nk = new THREE.Group(); nk.userData.role = "nocked"; nk.visible = false;          // the arrow on the string while drawing
    const ns = new THREE.Mesh(new THREE.CylinderGeometry(.007, .007, .78, 6), wood); ns.rotation.z = Math.PI / 2; ns.position.x = -.39;
    const nh = new THREE.Mesh(new THREE.ConeGeometry(.018, .08, 4), new THREE.MeshStandardMaterial({ color: 0xb8bec6, metalness: .7, roughness: .3 }));
    nh.rotation.z = Math.PI / 2; nh.position.x = -.8; nk.add(ns, nh); g.add(nk);
    bowString(g, new THREE.Vector3(.02, 0, 0));
  } else if (kind === "sign") {                     // a board with text ("text", "sub", "color", "size": [w, h]) - the member's own words
    const [w, h] = a.size || [1.1, .45], col = a.color || "#c8102e";
    const board = new THREE.Mesh(new THREE.BoxGeometry(w, h, .03), new THREE.MeshStandardMaterial({ color: col, roughness: .5 }));
    const face = new THREE.Mesh(new THREE.PlaneGeometry(w * .98, h * .96), new THREE.MeshStandardMaterial({ map: textCanvas([a.text || "SUBSCRIBE", a.sub], w, h, col), roughness: .5 }));
    face.position.z = .016; g.add(board, face);
  } else if (kind === "dumbbell") {
    const iron = new THREE.MeshStandardMaterial({ color: 0x2b2d31, metalness: .6, roughness: .35 });
    const bar = new THREE.Mesh(new THREE.CylinderGeometry(.016, .016, .42, 12), new THREE.MeshStandardMaterial({ color: 0xb8bcc4, metalness: .8, roughness: .25 }));
    bar.rotation.z = Math.PI / 2; g.add(bar);
    for (const x of [-.15, .15]) { const pl = new THREE.Mesh(new THREE.CylinderGeometry(.075, .075, .07, 24), iron); pl.rotation.z = Math.PI / 2; pl.position.x = x; g.add(pl); }
  } else if (kind === "muscle") {                    // anatomical muscle belly (medical-illustration look), see muscleModel()
    muscleModel(g, a);
  } else if (kind === "cavity") {                   // inside-the-body set: a dark-red dome around the action (seen from inside)
    const geo = new THREE.SphereGeometry(.5, 64, 48), P = geo.attributes.position, C = new Float32Array(P.count * 3), v = new THREE.Vector3();
    const top = new THREE.Color(a.color || 0x6a1020), bot = new THREE.Color(a.deep || 0x14020a);
    for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i);
      const n = .8 + .2 * Math.sin(v.x * 23 + v.z * 17) * Math.sin(v.y * 19 + v.x * 7) + .1 * Math.sin(v.z * 41 + v.y * 13);
      const c = bot.clone().lerp(top, Math.max(0, Math.min(1, .5 + v.y * 1.2))).multiplyScalar(n); C[i * 3] = c.r; C[i * 3 + 1] = c.g; C[i * 3 + 2] = c.b; }
    geo.setAttribute("color", new THREE.BufferAttribute(C, 3));
    const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide, fog: false }));
    m.userData.world = true; m.userData.noShadow = true; g.add(m);
  } else if (kind === "trachea") {                  // windpipe: a translucent pink tube with ivory C-shaped cartilage rings (y = along it)
    const L = 1, r = .15, tube = new THREE.Mesh(new THREE.CylinderGeometry(r, r, L, 32, 1, true), new THREE.MeshPhysicalMaterial({ color: 0xe88a96, roughness: .3,
      clearcoat: .8, transparent: true, opacity: .82, side: THREE.DoubleSide, depthWrite: false, sheen: .6, sheenColor: new THREE.Color(0xffd0d8) }));
    tube.position.y = L / 2; tube.renderOrder = 2; g.add(tube);
    const ring = new THREE.MeshPhysicalMaterial({ color: 0xf1e6d6, roughness: .35, clearcoat: .6 });
    for (let i = 0; i < 11; i++) { const m = new THREE.Mesh(new THREE.TorusGeometry(r * 1.03, r * .11, 8, 32, Math.PI * 1.6), ring); m.rotation.x = Math.PI / 2; m.rotation.z = Math.PI * .7;
      m.position.y = .06 + i * .085; g.add(m); }
  } else if (kind === "lump") {                     // a chunk of food: a lumpy beige ball (diameter 1, "color")
    const geo = new THREE.SphereGeometry(.5, 40, 30), P = geo.attributes.position, v = new THREE.Vector3();
    for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i); v.multiplyScalar(1 + .12 * Math.sin(v.x * 11 + 1) * Math.sin(v.y * 9) + .08 * Math.sin(v.z * 17)); P.setXYZ(i, v.x * 1.1, v.y * .85, v.z); }
    geo.computeVertexNormals(); g.add(new THREE.Mesh(geo, new THREE.MeshPhysicalMaterial({ color: new THREE.Color(a.color || 0xd9a35b), roughness: .55, clearcoat: .3 })));
  } else if (kind === "brain") {                     // a procedural brain (folded cortex, two hemispheres, cerebellum), ~16 cm long
    g.add(brainMesh(a.color));
  } else if (kind === "arrow") {
    const sh = new THREE.Mesh(new THREE.CylinderGeometry(.008, .008, .8, 8), wood); g.add(sh);
    const hd = new THREE.Mesh(new THREE.ConeGeometry(.02, .09, 4), new THREE.MeshStandardMaterial({ color: 0xb8bec6, metalness: .7, roughness: .3 })); hd.position.y = .44; g.add(hd);
  } else if (kind === "track") {                     // a stunt track: "shape": "loop" | "ramp" | "straight" (real metres, see trackCurve)
    const cv = trackCurve(a), w = a.width ?? 2.4, N = 260, fr = cv.computeFrenetFrames(N, false);
    const ribbon = (off0, off1, dn0, dn1) => {        // a strip between two lateral offsets / two depths below the surface
      const P = [], I = [];
      for (let i = 0; i <= N; i++) { const p = cv.getPointAt(i / N), n = fr.normals[i], b = fr.binormals[i];
        for (const [o, d] of [[off0, dn0], [off1, dn1]]) { const q = p.clone().addScaledVector(n, o).addScaledVector(b, -d); P.push(q.x, q.y, q.z); } }
      for (let i = 0; i < N; i++) { const k = i * 2; I.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); }
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); return g; };
    const deck = new THREE.MeshStandardMaterial({ color: new THREE.Color(a.color || 0x3b4350), roughness: .55, metalness: .3, side: THREE.DoubleSide });
    const top = new THREE.Mesh(ribbon(-w / 2, w / 2, 0, 0), deck); top.name = "deck";
    const under = new THREE.Mesh(ribbon(-w / 2, w / 2, .1, .1), deck); under.name = "deck";
    const sideL = new THREE.Mesh(ribbon(-w / 2, -w / 2, 0, .1), deck), sideR = new THREE.Mesh(ribbon(w / 2, w / 2, 0, .1), deck); g.add(top, under, sideL, sideR);
    const eg = new THREE.MeshBasicMaterial({ color: new THREE.Color(a.edge || 0xff4d6a).multiplyScalar(2.2), toneMapped: false, side: THREE.DoubleSide });
    for (const sd of [-1, 1]) { const e = new THREE.Mesh(ribbon(sd * (w / 2 - .14), sd * (w / 2 - .06), -.006, -.006), eg); e.name = "edge"; e.userData.noShadow = true; g.add(e); }
    if (a.truss !== false) {                          // two rails under the deck + zig-zag diagonals every .8 m
      const steel = new THREE.MeshStandardMaterial({ color: 0x8a929c, metalness: .8, roughness: .35 }), geos = [], L = cv.getLength(), D = .45;
      for (const sd of [-1, 1]) { const pts = []; for (let i = 0; i <= 120; i++) { const u = i / 120, k = Math.round(u * N); pts.push(cv.getPointAt(u).addScaledVector(fr.normals[k], sd * w * .42).addScaledVector(fr.binormals[k], -D)); }
        geos.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 240, .045, 6, false)); }
      for (let s = 0, j = 0; s < L; s += .8, j++) { const u = s / L, k = Math.round(u * N), p = cv.getPointAt(u), n = fr.normals[k], b = fr.binormals[k];
        for (const sd of [-1, 1]) { const A_ = p.clone().addScaledVector(n, sd * w * .42).addScaledVector(b, -D), B_ = p.clone().addScaledVector(n, sd * w * .42 * (j % 2 ? .2 : 1)).addScaledVector(b, -.1);
          const c = new THREE.CylinderGeometry(.022, .022, 1, 5); const d = B_.clone().sub(A_); c.scale(1, d.length(), 1);
          c.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize())); c.translate(...A_.clone().lerp(B_, .5).toArray()); geos.push(c); } }
      const tr = new THREE.Mesh(BGU.mergeGeometries(geos.map(x => { x.deleteAttribute("uv"); return x.index ? x.toNonIndexed() : x; })), steel); tr.name = "truss"; g.add(tr);
    }
    if (a.id) TRACKS[a.id] = { cv, fr, N };
  } else if (kind === "fan") {                       // a ducted fan (ring, hub, 9 twisted blades merged into ONE mesh "blades" so it
    const metal = new THREE.MeshStandardMaterial({ color: 0x9aa3ad, metalness: .85, roughness: .32 });   // spins about its centre)
    const ring = new THREE.Mesh(new THREE.TorusGeometry(.5, .055, 16, 64), metal); ring.rotation.x = Math.PI / 2; ring.name = "duct"; g.add(ring);
    const lip = new THREE.Mesh(new THREE.CylinderGeometry(.53, .53, .14, 64, 1, true), new THREE.MeshStandardMaterial({ color: 0x3a3f46, metalness: .6, roughness: .45, side: THREE.DoubleSide }));
    lip.name = "duct"; g.add(lip);
    const hub = new THREE.Mesh(new THREE.CylinderGeometry(.09, .11, .12, 24), new THREE.MeshStandardMaterial({ color: 0x2b2f35, metalness: .7, roughness: .35 })); hub.name = "hub"; g.add(hub);
    const bl = []; for (let i = 0; i < 9; i++) { const b_ = new THREE.BoxGeometry(.36, .012, .09, 6, 1, 1), P = b_.attributes.position;
      for (let k = 0; k < P.count; k++) { const x = P.getX(k), tw = (x / .36 + .5) * .5 + .25; const y = P.getY(k), z = P.getZ(k); P.setXYZ(k, x, y * Math.cos(tw) - z * Math.sin(tw), y * Math.sin(tw) + z * Math.cos(tw)); }
      b_.translate(.27, 0, 0); b_.rotateY(i / 9 * Math.PI * 2); b_.computeVertexNormals(); bl.push(b_); }
    const blades = new THREE.Mesh(BGU.mergeGeometries(bl), new THREE.MeshStandardMaterial({ color: 0xc9ced6, metalness: .9, roughness: .25 })); blades.name = "blades"; g.add(blades);
    const st = new THREE.Mesh(new THREE.BoxGeometry(1.0, .02, .03), metal); st.name = "strut"; g.add(st);
  } else if (kind === "heart") {                     // a heart that reads as a HEART (not a rock): rounded ventricles tapering to a
    // tilted apex, two atria bulging on top, the aortic arch + pulmonary trunk + vena cava, coronary vessels. ~1 m tall before
    // "height"; "beat": 1.2 (beats / s) pulses it; put a sweep look on it for a molten dragon's heart ({"look": "char", "veins"})
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(a.color || 0x7a1812), roughness: .42, metalness: .05, emissive: new THREE.Color(0) });
    mat.name = "heart";
    const geo = new THREE.SphereGeometry(.5, 96, 72), P = geo.attributes.position, v = new THREE.Vector3();
    const bump = (p, c, r, h) => h * Math.exp(-p.distanceToSquared(c) / (r * r));
    const atL = new THREE.Vector3(.2, .36, -.08), atR = new THREE.Vector3(-.24, .3, -.06), lv = new THREE.Vector3(.12, -.05, .18);
    for (let i = 0; i < P.count; i++) { v.fromBufferAttribute(P, i);
      const u = v.y / .5;                                                     // -1 bottom .. 1 top
      let k = u < 0 ? 1 - .72 * Math.pow(-u, 1.35) : 1 - .12 * u * u;          // ventricles taper into the apex
      const n = v.clone().normalize(); let r = 1 + bump(n.clone().multiplyScalar(.5), atL, .2, .16) + bump(n.clone().multiplyScalar(.5), atR, .22, .14) + bump(n.clone().multiplyScalar(.5), lv, .3, .08);
      r -= .045 * Math.exp(-Math.pow(n.x * .8 + n.z * .6 - .05, 2) / .004) * (u < .55 ? 1 : 0);   // the groove between the ventricles
      P.setXYZ(i, v.x * k * r * 1.02, v.y * 1.18 * r, v.z * k * r * .86); }
    geo.rotateZ(-.42); geo.rotateX(.12); geo.computeVertexNormals();
    const body = new THREE.Mesh(geo, mat); body.name = "heart"; g.add(body);
    const vessel = (pts, r0, r1) => new THREE.Mesh(taperTube(new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p))), u => lerp(r0, r1, u), 40, 16), mat);
    g.add(vessel([[.02, .4, -.02], [.06, .66, -.04], [-.06, .8, -.1], [-.22, .76, -.18]], .13, .1));                         // aortic arch (curving back)
    for (const [x0, z0, h] of [[.02, -.07, .2], [-.08, -.12, .17], [-.17, -.17, .14]]) g.add(vessel([[x0, .72, z0], [x0 + .02, .72 + h * .6, z0 - .02], [x0 + .03, .72 + h, z0 - .03]], .045, .035));   // its branches
    g.add(vessel([[.16, .36, .14], [.18, .62, .16], [.02, .78, .2]], .11, .085));                                            // pulmonary trunk
    g.add(vessel([[-.3, .3, -.14], [-.3, .58, -.18], [-.28, .82, -.2]], .085, .075));                                       // vena cava
    for (const [x0, z0, sd] of [[.04, .26, 1], [-.1, .24, -1]]) {                                                             // coronary vessels
      const pts = []; for (let s = 0; s <= 8; s++) { const y = .3 - s * .09; pts.push([x0 + sd * s * .018, y, z0 + .02 + Math.max(0, .5 - Math.abs(y)) * .12 - s * .004]); }
      g.add(vessel(pts, .022, .01)); }
    g.userData.heart = true;
  } else if (kind === "horns") {                     // a pair of curved, ridged horns (y up from their base, curling back): a dragon's
    // / demon's horns for a helmet or head. ~.3 m tall; "spread": .1 (half the gap between them), "color"
    const mat = new THREE.MeshStandardMaterial({ color: new THREE.Color(a.color || 0x2b2420), roughness: .55, metalness: .1, emissive: new THREE.Color(0) }); mat.name = "horn";
    const sp = a.spread ?? .1;
    for (const sd of [-1, 1]) {
      const cv = new THREE.CatmullRomCurve3([[0, 0, 0], [.02, .1, -.02], [.07, .19, -.09], [.14, .24, -.2], [.22, .22, -.31], [.27, .16, -.37]].map(([x, y, z]) => new THREE.Vector3(sd * (sp + x), y, z)));
      const m = new THREE.Mesh(taperTube(cv, u => (.052 * Math.pow(1 - u, .85) + .003) * (1 + .07 * Math.sin(u * 46)), 64, 14), mat); m.name = "horn"; g.add(m);
    }
  } else if (kind === "wings") {                     // a pair of membrane (bat / dragon) wings: arm bones, four fingers, scalloped skin.
    // Root at the origin (the upper back), spread sideways (x), "span": 3.4 (m, tip to tip), "color", "bone" (the bones' colour);
    // actor "flap": {"hz": .7, "amp": 16, "base": 8} flaps them (degrees). Attach with "frame": "body" + "keepOrigin": true
    const skin = new THREE.MeshStandardMaterial({ color: new THREE.Color(a.color || 0x4a140e), roughness: .75, side: THREE.DoubleSide, emissive: new THREE.Color(0) }); skin.name = "membrane";
    const bm = new THREE.MeshStandardMaterial({ color: new THREE.Color(a.bone || 0x231c18), roughness: .6, emissive: new THREE.Color(0) }); bm.name = "wingbone";
    const S_ = (a.span ?? 3.4) / 3.4;
    for (const sd of [-1, 1]) {
      const w = new THREE.Group(); w.userData.role = sd < 0 ? "wingR" : "wingL"; w.name = w.userData.role;
      const V = (x, y, z) => new THREE.Vector3(sd * x * S_, y * S_, z * S_);
      const root = V(.06, 0, 0), elbow = V(.48, .34, -.1), wrist = V(.92, .74, -.16);
      const tips = [V(1.7, .92, -.26), V(1.62, .3, -.3), V(1.36, -.2, -.3), V(.98, -.52, -.24)], back = V(.12, -.38, -.06);
      const tube = (pts, r0, r1) => new THREE.Mesh(taperTube(new THREE.CatmullRomCurve3(pts), u => lerp(r0, r1, u) * S_, 24, 8), bm);
      w.add(tube([root, root.clone().lerp(elbow, .5).add(V(0, .03, 0)), elbow], .045, .035), tube([elbow, elbow.clone().lerp(wrist, .5).add(V(0, .03, 0)), wrist], .035, .028));
      for (const tp of tips) w.add(tube([wrist, wrist.clone().lerp(tp, .5).add(V(0, .04, -.01)), tp], .022, .006));
      const claw = new THREE.Mesh(new THREE.ConeGeometry(.025 * S_, .12 * S_, 8), bm); claw.position.copy(wrist).add(V(.02, .06, 0)); claw.rotation.z = -sd * .5; w.add(claw);
      // the skin: a fan from the wrist over the scalloped trailing edge (each scallop sags toward the wrist), then the inner panel
      const edge = [tips[0]];
      for (let i = 0; i < tips.length; i++) { const p0 = tips[i], p1 = i + 1 < tips.length ? tips[i + 1] : back;
        for (let s = 1; s <= 10; s++) { const u = s / 10, q = p0.clone().lerp(p1, u); q.lerp(wrist, .22 * Math.sin(Math.PI * u)); q.z += -.05 * S_ * Math.sin(Math.PI * u); edge.push(q); } }
      const pos = [], push = (...ps) => ps.forEach(p => pos.push(p.x, p.y, p.z));
      for (let i = 0; i + 1 < edge.length; i++) push(wrist, edge[i], edge[i + 1]);
      push(wrist, back, elbow); push(elbow, back, root); push(wrist, tips[0], wrist.clone().lerp(tips[0], .5).add(V(0, .03, 0)));
      const mg = new THREE.BufferGeometry(); mg.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); mg.computeVertexNormals();
      const mem = new THREE.Mesh(mg, skin); mem.name = "membrane"; w.add(mem);
      g.add(w);
    }
    g.userData.wings = true;
  } else if (kind === "target") {
    const boss = new THREE.Mesh(new THREE.CylinderGeometry(.6, .6, .25, 40), new THREE.MeshStandardMaterial({ color: 0xd8c27a, roughness: 1 }));
    boss.rotation.x = Math.PI / 2; boss.position.y = 1.2; g.add(boss);
    for (const [r, c] of [[.5, 0xffffff], [.4, 0x111111], [.3, 0x2a6fd6], [.2, 0xd63a2a], [.1, 0xf2c230]]) {
      const ring = new THREE.Mesh(new THREE.CircleGeometry(r, 40), new THREE.MeshStandardMaterial({ color: c, roughness: .9 })); ring.position.set(0, 1.2, .126 + (.5 - r) * .001); g.add(ring); }
    for (const x of [-.4, .4]) { const leg = new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, 1.9, 6), wood); leg.position.set(x, .9, -.25); leg.rotation.x = .25; g.add(leg); }
  }
  g.traverse(m => { if (m.isMesh) { m.castShadow = !m.userData.noShadow; m.receiveShadow = !m.userData.noShadow; } });
  return g;
}
const A = {};
function headOnly(body) {               // keep the triangles skinned to the head / neck (the outfit is the rest of the body)
  body.traverse(m => {
    if (!m.isSkinnedMesh || !m.geometry.index) return;
    const keep = new Set(m.skeleton.bones.map((b, i) => /^(Head|neck_01)$/.test(b.name) ? i : -1).filter(i => i >= 0));
    const si = m.geometry.attributes.skinIndex, sw = m.geometry.attributes.skinWeight, idx = m.geometry.index.array;
    const onHead = v => { let w = 0; for (let k = 0; k < 4; k++) if (keep.has(si.getComponent(v, k))) w += sw.getComponent(v, k); return w > 0.5; };
    const out = [];
    for (let t = 0; t < idx.length; t += 3) if (onHead(idx[t]) || onHead(idx[t + 1]) || onHead(idx[t + 2])) out.push(idx[t], idx[t + 1], idx[t + 2]);
    m.geometry = m.geometry.clone(); m.geometry.setIndex(out);
  });
}
// models rigged for Unreal (Sketchfab "rigged for UE4/5"): same skeleton as our animations, but bone names carry export
// suffixes (spine_01_014, head_018). "retarget": true renames the bones and plays our clips on them (rotations only +
// hips height scaled to the model), so any UE-rigged character can run, punch, fall ...
function rigNames() { const n = {}; for (const k in CLIPS) for (const tr of CLIPS[k].tracks) { const b = tr.name.split(".")[0]; n[b.toLowerCase()] = b; } return n; }
// bone name -> our rig's name: Unreal (spine_01_014), Mixamo (mixamorig:LeftForeArm_010) and plain names (Shoulder_L, Shin_R)
const MIXAMO = { Hips: "pelvis", Spine: "spine_01", Spine1: "spine_02", Spine2: "spine_03", Neck: "neck_01", Head: "head" },
  MIXSIDE = { Shoulder: "clavicle", Arm: "upperarm", ForeArm: "lowerarm", Hand: "hand", UpLeg: "thigh", Leg: "calf", Foot: "foot", ToeBase: "ball" },
  ALIAS = { hip: "pelvis", hips: "pelvis", lowerspine: "spine_01", middlespine: "spine_02", chest: "spine_03", neck: "neck_01",
    shoulder_l: "upperarm_l", shoulder_r: "upperarm_r", forearm_l: "lowerarm_l", forearm_r: "lowerarm_r", shin_l: "calf_l", shin_r: "calf_r", toe_l: "ball_l", toe_r: "ball_r" };
function canonBone(raw) {
  const k = raw.replace(/_\d+$/, ""); if (ALIAS[k.toLowerCase()]) return ALIAS[k.toLowerCase()];
  const m = k.match(/(?:^|[:a-z0-9])(Hips|Spine2|Spine1|Spine|Neck|Head|(Left|Right)(Shoulder|ForeArm|Arm|Hand(?:Thumb|Index|Middle|Ring|Pinky)[1-3]|Hand|UpLeg|Leg|Foot|ToeBase))$/);
  if (m && (m[2] || k.length > m[1].length || k === "Hips")) {
    if (!m[2]) return MIXAMO[m[1]];
    const s = m[2] === "Left" ? "l" : "r", f = m[3].match(/^Hand(Thumb|Index|Middle|Ring|Pinky)(\d)$/);
    return f ? `${f[1].toLowerCase()}_0${f[2]}_${s}` : `${MIXSIDE[m[3]]}_${s}`;
  }
  const l = k.toLowerCase(); return ALIAS[l] || l;
}
function retarget(inner, srcScene, boneMap) {
  const names = rigNames();
  // "boneMap": {"Joint_00": "pelvis", ...} names generic joints (Joint_1_2 ...) after our skeleton; the rest are matched by name
  inner.traverse(n => { if (!n.isBone) return; const k = (boneMap && (boneMap[n.name] || boneMap[n.name.replace(/_\d+$/, "")])) || canonBone(n.name); if (names[k]) n.name = names[k]; });
  const src = SkeletonUtils.clone(srcScene), bonesOf = r => { const m = {}; r.traverse(n => { if (n.isBone) m[n.name] = n; }); return m; };
  const S_ = bonesOf(src), T_ = bonesOf(inner);
  src.updateMatrixWorld(true); inner.updateMatrixWorld(true);
  const wq = n => n.getWorldQuaternion(new THREE.Quaternion()), wp = n => n.getWorldPosition(new THREE.Vector3());
  const rest = {}; for (const k in T_) rest[k] = { tq: wq(T_[k]), tl: T_[k].quaternion.clone(), sq: S_[k] ? wq(S_[k]) : null };
  // T-pose vs A-pose: first turn each target bone so it points where ours points at rest (arms 45 deg apart otherwise)
  const align = {};
  inner.traverse(b => {
    if (!b.isBone) return;
    const pa = b.parent && align[b.parent.name] ? align[b.parent.name] : new THREE.Quaternion();
    const kids = b.children.filter(c => c.isBone && S_[c.name]);
    const c = kids.find(x => /^middle_01/.test(x.name)) || kids[0];
    if (!S_[b.name] || !c) { align[b.name] = pa; return; }
    const dt = wp(c).sub(wp(b)), ds = wp(S_[c.name]).sub(wp(S_[b.name]));
    if (dt.lengthSq() < 1e-10 || ds.lengthSq() < 1e-10) { align[b.name] = pa; return; }
    align[b.name] = new THREE.Quaternion().setFromUnitVectors(dt.normalize(), ds.normalize());
  });
  for (const k in rest) if (align[k]) rest[k].tq = align[k].clone().multiply(rest[k].tq);
  const hip = S_.pelvis && T_.pelvis ? { s: wp(S_.pelvis), t: wp(T_.pelvis), r: wp(T_.pelvis).y / Math.max(1e-6, wp(S_.pelvis).y),
    pinv: T_.pelvis.parent.matrixWorld.clone().invert() } : null;
  // order bones parent-first so each one's new world rotation is known before its children
  const order = []; inner.traverse(n => { if (n.isBone) order.push(n); });
  const top = {}; for (const b of order) if (!(b.parent && b.parent.isBone)) top[b.name] = b.parent ? wq(b.parent) : new THREE.Quaternion();   // frozen at load: the actor turning later must not leak in
  return { clips: {}, top, src, mixer: new THREE.AnimationMixer(src), S_, T_, rest, hip, order, wq, wp };
}
function rtClip(rt, name) {                 // bake the clip on our rig, then move each bone by the same WORLD rotation from its rest pose
  if (rt.clips[name]) return rt.clips[name];
  const clip = CLIPS[name], fps = 30, n = Math.max(2, Math.ceil(clip.duration * fps) + 1), times = [];
  const q = {}; for (const b of rt.order) q[b.name] = []; const hipPos = [];
  rt.mixer.stopAllAction(); const act = rt.mixer.clipAction(clip); act.reset().play();
  act.setLoop(THREE.LoopOnce); act.clampWhenFinished = true;   // the last sample is the clip END (looping wrapped it to the first frame: the dead stood up again)
  for (let i = 0; i < n; i++) {
    const t = Math.min(clip.duration, i / fps); times.push(t); rt.mixer.setTime(t); rt.src.updateMatrixWorld(true);
    const world = {};
    for (const b of rt.order) {
      const r = rt.rest[b.name], pw = b.parent && b.parent.isBone && world[b.parent.name] ? world[b.parent.name] : (rt.top[b.name] || new THREE.Quaternion());
      let w;
      if (r.sq && rt.S_[b.name]) w = rt.wq(rt.S_[b.name]).multiply(r.sq.clone().invert()).multiply(r.tq);   // delta from rest, applied to the target's rest
      else w = pw.clone().multiply(r.tl);                                                           // twist / ik bones: ride along
      world[b.name] = w;
      const l = pw.clone().invert().multiply(w); q[b.name].push(l.x, l.y, l.z, l.w);
    }
    if (rt.hip) { const d = rt.wp(rt.S_.pelvis).sub(rt.hip.s).multiplyScalar(rt.hip.r); const p = rt.hip.t.clone().add(d).applyMatrix4(rt.hip.pinv); hipPos.push(p.x, p.y, p.z); }
  }
  act.stop();
  const tracks = rt.order.map(b => new THREE.QuaternionKeyframeTrack(b.name + ".quaternion", times, q[b.name]));
  if (rt.hip) tracks.push(new THREE.VectorKeyframeTrack("pelvis.position", times, hipPos));
  return (rt.clips[name] = new THREE.AnimationClip(name, clip.duration, tracks));
}
for (const a of S.actors) {
  const g = /^proc:(sign|muscle|brain|cavity|trachea|lump|track|heart|horns|wings)/.test(String(a.model)) ? { scene: procModel(a.model.slice(5), a), animations: [] } : await load(a.model);
  for (const extra of [a.model, ...(a.anims || [])]) for (const c of (await load(extra)).animations) CLIPS[c.name] = CLIPS[c.name] || c;
  const base = g.scene;
  if (a.retarget) { base.updateMatrixWorld(true); base.traverse(m => { if (m.isSkinnedMesh) m.skeleton.update(); }); }
  let b = new THREE.Box3().setFromObject(base, !!a.retarget);   // rigged downloads: measure the skinned mesh as posed (units differ per export)
  if ((a.hideParts && a.center === "visible") || Array.isArray(a.center)) {   // "center": "visible" = size + centre the model without its
    // hidden parts (a sword across the back no longer pushes the body off its spot); ["Body", "Legs"] = measure only those parts
    const hp = (a.hideParts || []).map(h => h.toLowerCase()), only = Array.isArray(a.center) ? a.center.map(h => h.toLowerCase()) : null, bb = new THREE.Box3(); base.updateMatrixWorld(true);
    base.traverse(m => { if (!m.isMesh) return; const nm = [m.name, ...[].concat(m.material).map(x => x.name)].filter(Boolean).map(n => n.toLowerCase());
      if (only ? nm.some(n => only.some(o => n.includes(o))) : !nm.some(n => hp.includes(n))) bb.union(new THREE.Box3().setFromObject(m, !!a.retarget)); });
    if (!bb.isEmpty()) b = bb;
  }
  const dim = b.getSize(new THREE.Vector3());
  const ref = a.length ? Math.max(dim.x, dim.z) : dim.y;                  // "length": size lying props (logs, cars, boats) by their longest side
  const wearOn = a.wear && A[a.wear.on];                                  // hair / helmet / clothes modelled in the body's space
  const sc = wearOn ? wearOn.inner.scale.x : a.model === "proc:track" ? 1 : (a.length || a.height || 1.8) / ref;   // a track is built in metres
  const inner = SkeletonUtils.clone(base); inner.scale.setScalar(sc);
  // downloaded models put their origin anywhere (chest, centre, a corner): stand every model on the floor, centred on its spot
  const ctr = b.getCenter(new THREE.Vector3());
  if (wearOn) inner.position.copy(wearOn.inner.position);
  else if (!a.keepOrigin) inner.position.set(-ctr.x * sc, -b.min.y * sc, -ctr.z * sc);
  const rt = a.retarget && a.anims?.length ? retarget(inner, (await load(a.anims[0])).scene, a.boneMap) : null;
  const o = new THREE.Group(); o.add(inner);
  // "hide": ["Sword", "Shield"] on a downloaded model: drop its built-in parts by mesh or material name (keep one sword, not two)
  if (a.hideParts) inner.traverse(m => { if (m.isMesh && a.hideParts.some(h => [m.name, ...[].concat(m.material).map(x => x.name)].some(n => n && n.toLowerCase() === h.toLowerCase()))) m.visible = false; });
  inner.traverse(m => { if (m.isMesh) { m.castShadow = !m.userData.noShadow; m.receiveShadow = !m.userData.noShadow; m.frustumCulled = false;
    if (a.tint) { m.material = m.material.clone(); m.material.color.set(a.tint); }
    // animals: the low-poly fur is roughness .5 = a pale sky sheen over the whole body under any HDRI / studio light. Make it
    // matte, take most of the environment off it and deepen the colour a touch, so the animal keeps its colour ("natural": false = off)
    // highlight control: a white / pale-gold albedo under a bright sky + sun + fill clips to flat white (the knight's armour).
    // Cap the material's linear albedo (colour x texture average) at world "albedoCap" (.5) and keep shiny paint off pure
    // white specular, so bright metal keeps its shading. "natural": false on the actor = untouched
    if (!a.animal && a.natural !== false && !String(a.model).startsWith("proc:")) for (const mt of [].concat(m.material)) capAlbedo(mt);
    if (a.animal && a.natural !== false) { const ms = [].concat(m.material).map(mt => { const c = mt.clone(); c.roughness = 1; c.metalness = 0;
      c.envMapIntensity = .35; if (!a.tint) { const h = {}; c.color.getHSL(h); c.color.setHSL(h.h, Math.min(1, h.s * 1.12), h.l * .9); } return c; });
      m.material = Array.isArray(m.material) ? ms : ms[0]; }
    // downloaded characters often import fully metallic (black under any light): people are cloth and skin, not chrome
    if (a.retarget && a.matte !== false) for (const mt of [].concat(m.material)) if (mt.metalness > .25) { mt.metalness = .15; mt.metalnessMap = null; mt.needsUpdate = true; } } });
  o.position.set(a.x || 0, a.y || 0, a.z || 0); o.rotation.y = a.face || 0;
  if (a.rot) o.rotation.set(...a.rot.map(d => d * Math.PI / 180), "YXZ");    // props: full rotation in degrees
  if (wearOn) { o.position.set(0, 0, 0); o.rotation.set(0, 0, 0); o.matrixAutoUpdate = false; wearOn.o.add(o); } else scene.add(o);
  let skinned = false;
  if (wearOn) {                         // rigged clothes (outfits): drive their skin with the body's own bones, show only the body's head
    const bones = {}; wearOn.inner.traverse(n => { if (n.isBone) bones[n.name] = n; });
    inner.traverse(m => { if (!m.isSkinnedMesh) return; skinned = true;
      m.bind(new THREE.Skeleton(m.skeleton.bones.map(bn => bones[bn.name] || bn), m.skeleton.boneInverses), m.bindMatrix); });
    if (skinned && !wearOn.trimmed) { wearOn.trimmed = true; headOnly(wearOn.inner); }
  }
  // "spin": [{"part": "wheel" | "*", "axis": "x" | "y" | "z", "rps": 6 | "auto", "radius": .33, "t": .., "dir": 1}] - each matched
  // (non-skinned) mesh turns about its own centre; "auto" = rolls with the distance the actor travels (wheels never slide)
  const spins = [];
  for (const sp of [].concat(a.spin || [])) { const p = String(sp.part || "*").toLowerCase(), ms = [];
    inner.traverse(m => { if (m.isMesh && !m.isSkinnedMesh && (p === "*" || [m.name, ...[].concat(m.material).map(x => x.name)].some(n => (n || "").toLowerCase().includes(p)))) ms.push(m); });
    for (const m of ms) { if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); const c = m.geometry.boundingBox.getCenter(new THREE.Vector3()).applyMatrix4(m.matrix);
      const pv = new THREE.Group(); pv.position.copy(c); m.parent.add(pv); pv.add(m); m.position.sub(c); spins.push({ sp, pv, r0: pv.rotation.clone() }); } }
  mark(a.id);
  A[a.id] = { spins, def: a, inner, skinned, rt, o, mixer: new THREE.AnimationMixer(o), acts: [], home: [a.x || 0, a.z || 0], y: a.y || 0, rot: a.rot, face: a.face || 0, show: a.show ?? 0, hide: a.hide ?? 1e9, size: dim.clone().multiplyScalar((a.length || a.height || 1.8) / ref),
    freezes: [], bscale: [], sc0: inner.scale.clone(), ip0: inner.position.clone(), scl: 1 };
  if (a.model === "proc:track") A[a.id].size = dim.clone();
}
mark("actors");
// rewind (scene "rewind" = {T, N, D}, from a camera key): the story splits into phase 1 (up to T, played backwards over D
// seconds to T - N) and phase 2 (from T - N on, with the acts / cameras / effects written after the rewind). Python gives
// every element a story time + "ph" (0 = both phases). vt(): video time -> story time.
const REW = S.rewind || null; let PHASE = 1;
const live = x => !x.ph || x.ph === PHASE;
function vt(t) {
  if (!REW || t < REW.T) return t;
  if (t < REW.T + REW.D) { const u = (t - REW.T) / REW.D; return REW.T - REW.N * u * u * (3 - 2 * u); }
  return t - REW.D - REW.N;
}
const SLOWS = { 1: S.fx.filter(f => f.type === "slowmo" && f.ph !== 2).sort((p, q) => p.t - q.t), 2: S.fx.filter(f => f.type === "slowmo" && f.ph !== 1).sort((p, q) => p.t - q.t) };
function sceneTime(t) {                 // story time -> scene time: inside a slow-motion window the world runs at f.rate (e.g. 0.25)
  let st = 0, last = 0;
  for (const s of SLOWS[PHASE]) { if (t <= s.t) break; st += s.t - last; const inside = Math.min(t, s.until) - s.t; st += inside * s.rate; last = s.until; if (t < s.until) return st; }
  return st + (t - last);
}
for (const c of S.acts) {               // acts are written in video time (on the spoken words): convert to scene time
  PHASE = c.ph || 1;
  const t0 = c.t; c.t0 = t0; c.t = sceneTime(t0); if (c.dur) c.dur = sceneTime(t0 + c.dur) - c.t;
  if (c.until !== undefined) c.untilS = sceneTime(c.until);
  const ac = A[c.actor]; if (!ac) continue;
  // freezes and bone swells ride on top of the actor's acts (they never become its "current" animation)
  if (c.freeze) { c.untilS = c.untilS ?? c.t + (c.dur || 1); ac.freezes.push(c); }
  else if (c.bone && c.scale !== undefined) ac.bscale.push(c);
  else ac.acts.push(c);
}
PHASE = 1;                   // {actor, t, clip, to:[x,z] | [x,y,z]?, path?, rot?, turns?, scale?, ease?, once?, face?}
// per-actor freeze ("freeze": true ... "until"): the actor's own clock stops (pose, place, turn held exactly) and runs on from
// there after "until" - acts written after the freeze start where it left off. localT = scene time minus the frozen time so far
function localT(a, t) { let s = 0; for (const f of a.freezes) { if (REW && !live(f)) continue; if (t <= f.t) break; s += Math.min(t, f.untilS) - f.t; } return t - s; }
for (const id in A) { const a = A[id]; a.freezes.sort((p, q) => p.t - q.t); a.acts.sort((p, q) => p.t - q.t);
  if (a.freezes.length) for (const c of [...a.acts, ...a.bscale]) c.tl = localT(a, c.t); }
for (const id in A) { A[id].show = sceneTime(A[id].show); if (A[id].hide < 1e9) A[id].hide = sceneTime(A[id].hide); }   // show / hide are video times too
const _v1 = new THREE.Vector3(), _v2 = new THREE.Vector3(), _q1 = new THREE.Quaternion(), _e1 = new THREE.Euler();
const qYaw = y => new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), y);
const qEul = r => new THREE.Quaternion().setFromEuler(new THREE.Euler(...r.map(d => d * Math.PI / 180), "YXZ"));
function actPath(c, from) {                       // "path": [[x, y, z], ...] from where the actor is: a smooth curve (cached)
  const key = from.map(v => v.toFixed(4)).join(",");
  if (c._pk !== key) { c._pk = key; c._curve = new THREE.CatmullRomCurve3([new THREE.Vector3(...from), ...c.path.map(p => new THREE.Vector3(...p))], false, "centripetal");
    const ps = c._curve.points; c._ctr = ps.reduce((s, p) => s.add(p), new THREE.Vector3()).multiplyScalar(1 / ps.length); }
  return c._curve;
}
function orientQ(fwd, c, p, ctr) {               // facing along fwd (+z of our models), "up": "y" | "inside" (toward the curve's middle) | [x, y, z]
  const f = fwd.clone().normalize(), up = c.up === "inside" && ctr ? ctr.clone().sub(p) : Array.isArray(c.up) ? new THREE.Vector3(...c.up) : new THREE.Vector3(0, 1, 0);
  up.addScaledVector(f, -up.dot(f)); if (up.lengthSq() < 1e-8) up.set(0, 1, 0).addScaledVector(f, -f.y); up.normalize();
  const r = up.clone().cross(f).normalize(), q = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(r, up, f));
  if (c.bank) q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), THREE.MathUtils.degToRad(c.bank)));
  return q;
}
const AXIS = { fwd: [0, 0, 1], side: [1, 0, 0], up: [0, 1, 0] };
function poseActor(id, t) {
  const a = A[id]; a.o.visible = t >= a.show && t < a.hide && (!a.def.set || [].concat(a.def.set).includes(SETNOW)); if (!a.o.visible) return;
  const lt = a.freezes.length ? localT(a, t) : t; a.lt = lt;
  // walk the acts: each one moves from where the last ended. Old 2-number "to" = ground moves (unchanged); 3 numbers = y too;
  // "path" = a smooth curve; "rot" = turn to an orientation; "turns" = full flips; "arc" = a hop; "scale" = grow / shrink
  let px = a.home[0], py = a.y, pz = a.home[1], face = a.face, cur = null, anim = null, Q = null, sc = 1, hov = 0, dist = 0;
  const acts = REW ? a.acts.filter(live) : a.acts;
  const baseQ = () => a.rot ? qEul(a.rot) : qYaw(face);
  for (let i = 0; i < acts.length; i++) {
    const c = acts[i], nxt = acts[i + 1], ct = c.tl ?? c.t;
    if (lt < ct) break;
    const end = nxt ? (nxt.tl ?? nxt.t) : ct + (c.dur || 1), D = Math.max(.01, c.dur || end - ct);
    cur = c; if (c.clip) anim = c;
    const k = Math.min(1, (lt - ct) / D), done = lt >= ct + (c.dur || end - ct);
    const e = ease(k, c.ease || (/Sprint|Gallop|Jog|Run|Walk/.test(c.clip || "") ? "linear" : "out"));
    const from = [px, py, pz], spin = c.rot || c.orient || c.turns, f0 = face, ds = a.spins.length;
    if (c.to && c.to.length === 3) {                // a 3D move (y too) + "arc": a hop that peaks "arc" m above the straight line
      px = lerp(from[0], c.to[0], e); pz = lerp(from[2], c.to[2], e); py = lerp(from[1], c.to[1], e) + (c.arc ? 4 * c.arc * e * (1 - e) : 0);
      if (c.face !== undefined) face = c.face; else if (!spin && Math.hypot(c.to[0] - from[0], c.to[2] - from[2]) > 1e-4) face = Math.atan2(c.to[0] - from[0], c.to[2] - from[2]);
      if (done) { px = c.to[0]; py = c.to[1]; pz = c.to[2]; }
    } else if (c.to) {                              // today's ground move [x, z] (exactly as before)
      px = lerp(from[0], c.to[0], e); pz = lerp(from[2], c.to[1], e); if (c.arc) py = from[1] + 4 * c.arc * e * (1 - e);
      face = c.face ?? Math.atan2(c.to[0] - from[0], c.to[1] - from[2]);
      if (done) { px = c.to[0]; pz = c.to[1]; }
    } else if (c.path && c.path.on && TRACKS[c.path.on] && A[c.path.on]) {   // ride a proc:track: "path": {"on": id, "from": 0, "to": 1}
      const T_ = TRACKS[c.path.on], tk = A[c.path.on]; tk.o.updateMatrixWorld(true); const M = tk.inner.matrixWorld;
      const u = Math.min(.999, Math.max(.001, lerp(c.path.from ?? 0, c.path.to ?? 1, done ? 1 : e))), kf = Math.round(u * T_.N);
      const p = T_.cv.getPointAt(u).applyMatrix4(M), up = T_.fr.binormals[kf].clone().transformDirection(M), tg = T_.cv.getTangentAt(u).transformDirection(M);
      p.addScaledVector(up, .01); px = p.x; py = p.y; pz = p.z;
      if (c.orient !== false) Q = orientQ(tg, { up: c.up === "y" ? [0, 1, 0] : up.toArray(), bank: c.bank }, p, null);
    } else if (c.path) {                            // along a smooth curve through the points
      const cv = actPath(c, from), u = done ? 1 : e, p = cv.getPointAt(u); px = p.x; py = p.y; pz = p.z;
      const tg = cv.getTangentAt(Math.min(.999, Math.max(.001, u)));
      if (c.orient === "path") Q = orientQ(tg, c, p, c._ctr);
      else if (!spin && Math.hypot(tg.x, tg.z) > 1e-4) face = Math.atan2(tg.x, tg.z);
    } else if (c.face !== undefined) face = c.face;
    if (c.lookAt) face = Math.atan2(c.lookAt[0] - px, c.lookAt[1] - pz);
    if (c.rot) Q = (Q || baseQ()).clone().slerp(qEul(c.rot), done ? 1 : e);
    if (c.turns) { const tr = c.turns, ax = new THREE.Vector3(...(Array.isArray(tr.axis) ? tr.axis : AXIS[tr.axis || "side"] || AXIS.side)).normalize();
      Q = (Q || baseQ()).clone().multiply(new THREE.Quaternion().setFromAxisAngle(ax, Math.PI * 2 * (tr.n ?? 1) * (done ? 1 : e))); }
    if (Q && !spin && face !== f0) Q = qYaw(face - f0).multiply(Q);    // a tilted actor moving on: turn it about the vertical only
    if (c.scale !== undefined) sc = lerp(sc, c.scale, done ? 1 : e);
    if (ds) dist += Math.hypot(px - from[0], py - from[1], pz - from[2]);   // how far it rolled (spin "auto")
  }
  // the bob runs on the actor's own clock (one continuous phase across acts: no jump when a new act starts while hovering)
  if (cur && cur.hover) { const h = cur.hover; hov = (h.amp ?? .05) * Math.sin(Math.PI * 2 * (h.hz ?? .6) * lt); }
  a.hov = hov; a.o.position.set(px, py + hov, pz);
  if (Q) { a.o.quaternion.copy(Q); a.qd = true; }
  else if (a.qd) { a.qd = false; if (a.rot) a.o.rotation.set(...a.rot.map(d => d * Math.PI / 180), "YXZ"); else a.o.rotation.set(0, face, 0); }
  else if (!a.rot) a.o.rotation.y = face;
  for (const S_ of a.spins) { const sp = S_.sp, t0 = sp.t ?? 0, ax = sp.axis || "x";
    const ang = (sp.dir ?? 1) * (sp.rps === "auto" ? dist / Math.max(.01, sp.radius ?? .33) : Math.PI * 2 * (sp.rps ?? 4) * Math.max(0, lt - t0));
    S_.pv.rotation.copy(S_.r0); S_.pv.rotation[ax] += ang; }
  if (sc !== 1 || a.scl !== 1) { a.scl = sc; a.inner.scale.copy(a.sc0).multiplyScalar(sc); a.inner.position.copy(a.ip0).multiplyScalar(sc); }   // feet stay put
  cur = anim; a.cur = cur; a.bow = null;
  a.mixer.stopAllAction();
  const ctc = cur ? (cur.tl ?? cur.t) : 0;
  const bowAct = cur && BOWACTS[cur.clip], clipName = bowAct ? (cur.base || BOWBASE[cur.clip] || "Idle_Loop") : cur && cur.clip;
  if (cur && CLIPS[clipName]) {
    const act = a.mixer.clipAction(a.rt ? rtClip(a.rt, clipName) : CLIPS[clipName]); act.reset().play(); act.timeScale = (bowAct ? cur.baseSpeed : null) || cur.speed || 1;
    if (cur.once || !/Loop|Idle|Sprint|Gallop|Walk|Jog|Run/.test(clipName)) { act.setLoop(THREE.LoopOnce); act.clampWhenFinished = true; }
    a.mixer.setTime((lt - ctc) * act.timeScale);
  }
  if (bowAct) { a.bow = { kind: cur.clip, aim: face, w: cur.w, period: cur.period, both: cur.both, arm: cur.arm, reach: cur.reach, top: cur.top, act: cur, k: Math.min(1, (lt - ctc) / Math.max(.05, cur.dur || (cur.clip === "hold_sign" ? .35 : .9))), tr: lt - ctc + (cur.phase || 0) }; bowPose(a); }
  for (const b of a.bscale) boneScale(a, b, lt);
}
// a bone that swells for a gag ({"actor", "t", "bone": "head", "scale": 1.35, "dur": .25, "hold": 1.5, "ease": "back"}): grows over
// "dur", holds "hold" s, then shrinks back over "dur". Applied after the animation (bone scale is not animated by our clips)
function boneScale(a, c, lt) {
  if (!a.bones) { a.bones = {}; a.inner.traverse(n => { if (n.isBone) a.bones[n.name.toLowerCase()] = n; }); }
  const bn = a.bones[c.bone.toLowerCase()]; if (!bn) return;
  const ct = c.tl ?? c.t, d = Math.max(.02, c.dur || .25), h = c.hold ?? 1.5, u = lt - ct;
  const k = u < 0 ? 0 : u < d ? ease(u / d, c.ease || "back") : u < d + h ? 1 : u < 2 * d + h ? 1 - ease((u - d - h) / d, "inout") : 0;
  bn.scale.setScalar(1 + ((c.scale ?? 1.35) - 1) * k);
}
// procedural muscle over time: torn fibres rip apart on "tearAt", the belly swells + glows inflamed on "swell"
function procUpdate(id, t) {
  const ac = A[id], d = ac.def; if (!d || !ac.o.visible) return;
  if (d.beat && d.model === "proc:heart") {            // "beat": 1.2 = a lub-dub double pulse that many times a second ("beatAmp": .07)
    const ph = (t * d.beat) % 1, k = Math.exp(-Math.pow((ph - .08) / .05, 2)) + .6 * Math.exp(-Math.pow((ph - .3) / .05, 2));
    ac.inner.scale.copy(ac.sc0).multiplyScalar((ac.scl || 1) * (1 + (d.beatAmp ?? .07) * k)); }
  if (d.flap && d.model === "proc:wings") {            // "flap": {"hz": .7, "amp": 16, "base": 8} (degrees about the body's forward axis)
    if (!ac.wingG) { ac.wingG = []; ac.inner.traverse(m => { if (m.userData.role === "wingL" || m.userData.role === "wingR") ac.wingG.push(m); }); }
    const fl = d.flap === true ? {} : d.flap, an = THREE.MathUtils.degToRad((fl.base ?? 8) + (fl.amp ?? 16) * Math.sin(Math.PI * 2 * (fl.hz ?? .7) * t + (fl.phase ?? 0)));
    for (const w of ac.wingG) w.rotation.z = (w.userData.role === "wingL" ? 1 : -1) * an; }
  if (ac.musc === false) return;
  if (!ac.musc) { if (!String(d.model).startsWith("proc:muscle")) { ac.musc = false; return; }
    ac.musc = { pieces: [], whole: null, glow: [], sc: ac.inner.scale.y };
    ac.inner.traverse(m => { const r = m.userData.role;
      if (r === "piece") ac.musc.pieces.push({ m, p0: m.position.clone(), dir: new THREE.Vector3(...m.userData.dir), gap: m.userData.gap });
      if (r === "whole") ac.musc.whole = m;
      if (r === "fibre") ac.musc.hi = m; if (r === "fibreLo") ac.musc.lo = m;
      if (r === "piece" || r === "fibre" || r === "fibreLo" || r === "whole" || r === "core") ac.musc.glow.push(m); }); }
  const M = ac.musc, kt = d.tearAt == null ? 1 : ease(Math.max(0, Math.min(1, (t - d.tearAt) / (d.tearDur || .7))), "out");
  for (const p of M.pieces) { p.m.position.copy(p.p0).addScaledVector(p.dir, p.gap / 2 * kt); p.m.visible = kt > .02; }
  if (M.whole) M.whole.visible = kt <= .02;
  const sw = d.swell; let k = 0;
  if (sw && typeof sw.t === "number") { k = ease(Math.max(0, Math.min(1, (t - sw.t) / (sw.dur || 1.2))), "inout"); const s = 1 + ((sw.to || 1.15) - 1) * k;
    ac.inner.scale.x = ac.inner.scale.z = M.sc * s; }
  const gl = sw && sw.glow !== false ? (sw.glow ?? .45) * k * (.75 + .25 * Math.sin(t * 7)) : 0, gc = new THREE.Color(sw?.color || 0xff2a1e).multiplyScalar(gl);
  // the torn fibres glow yellow (the part that matters) for "tearGlowFor" s after they rip, then fade
  const tk = d.tearAt == null || d.tearGlow === 0 ? 0 : kt * Math.max(0, Math.min(1, 1 - (t - d.tearAt - (d.tearGlowFor ?? 2.2)) / .6)), tc = new THREE.Color(d.tearColor || 0xffb22e).multiplyScalar((d.tearGlow ?? .55) * tk * (.8 + .2 * Math.sin(t * 9)));
  for (const m of M.glow) for (const mt of [].concat(m.material)) if (mt.emissive) { mt.emissive.copy(gc); if (m.userData.role === "piece") mt.emissive.add(tc); }
}
// muscle LOD: a muscle under ~22 % of the frame height (in the arm behind a skin window, far in a wide shot) draws the coarse
// fibre mesh (1/5 of the fibres, 12 x 6 segments) instead of ~210 fine ones - same look at that size, a fraction of the triangles
function muscleLod() {
  for (const id in A) { const M = A[id].musc; if (!M || !M.lo || !A[id].o.visible) continue;
    const ac = A[id], c = ac.o.getWorldPosition(new THREE.Vector3()), d = Math.max(.01, c.distanceTo(cam.position));
    const share = Math.max(ac.size.x, ac.size.y, ac.size.z) / (2 * d * Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)));
    const far = share < (S.muscleLod ?? .22); M.hi.visible = !far; M.lo.visible = far; }
}
// ------------------------------------------------------------------ archery: "bow_draw" / "bow_release" acts on any human (UE skeleton)
// The body turns side-on (left shoulder to the target = the actor's "face"), two-bone IK puts the bow arm straight at the
// target and the draw hand from the string to the cheek ("dur": draw time, default .9 s); "bow_release" snaps the hand back.
// A "proc:bow" attached to the actor follows the bow hand upright and its string bends to the draw hand.
const BOWACTS = { bow_draw: 1, bow_release: 1, hold_sign: 1, curl: 1, touch: 1, agony: 1, hover: 1, guard: 1, point: 1, laugh: 1, press: 1 };
const BOWBASE = { hover: "Idle_Loop", laugh: "Idle_Talking_Loop", guard: "Idle_Loop" };   // the body animation under an IK pose ("base" overrides)
const _wp = b => b.getWorldPosition(new THREE.Vector3());
function boneTo(bone, from, to) {                      // turn a bone (world space) so direction "from" becomes "to"
  const q = new THREE.Quaternion().setFromUnitVectors(from, to).multiply(bone.getWorldQuaternion(new THREE.Quaternion()));
  bone.quaternion.copy(bone.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(q)); bone.updateMatrixWorld(true);
}
function ik2(up, lo, hand, T, pole) {                  // analytic two-bone IK, elbow toward "pole"
  const S_ = _wp(up), E = _wp(lo), Wr = _wp(hand), la = S_.distanceTo(E), lb = E.distanceTo(Wr);
  const dv = T.clone().sub(S_), d = Math.max(.05, Math.min(dv.length(), (la + lb) * .999)); dv.normalize();
  const ca = (la * la + d * d - lb * lb) / (2 * la * d), sa = Math.sqrt(Math.max(0, 1 - ca * ca));
  const pp = pole.clone().sub(dv.clone().multiplyScalar(pole.dot(dv))).normalize();
  const E2 = S_.clone().addScaledVector(dv, ca * la).addScaledVector(pp, sa * la);
  boneTo(up, E.clone().sub(S_).normalize(), E2.clone().sub(S_).normalize());
  const E3 = _wp(lo), W3 = _wp(hand); boneTo(lo, W3.clone().sub(E3).normalize(), S_.clone().addScaledVector(dv, d).sub(E3).normalize());
}
function rotW(bone, axis, ang) {                      // turn a bone about a WORLD axis (additive, after the animation)
  if (!bone || !ang) return; const pq = bone.parent.getWorldQuaternion(new THREE.Quaternion());
  bone.quaternion.premultiply(pq.clone().invert().multiply(new THREE.Quaternion().setFromAxisAngle(axis, ang)).multiply(pq)); bone.updateMatrixWorld(true);
}
// IK poses on any human (acts {"clip": "<pose>", "dur": .35 = how long it takes to get there, "base": "<clip>" under it}):
//   agony  both hands clutch the head, leaning back with a small shake      guard  fists at the chin, elbows in, a light bounce
//   hover  flying: arms out and back-down, a slight forward lean            point  "at": actor | [x, y, z], "arm": "r" | "l"
//   laugh  head back, the chest bobbing (2.5 Hz)
const IKPOSE = {
  agony(a, B) {
    const c = a.bow.act, f = new THREE.Vector3(Math.sin(a.bow.aim), 0, Math.cos(a.bow.aim)), up = new THREE.Vector3(0, 1, 0), lf = new THREE.Vector3(Math.cos(a.bow.aim), 0, -Math.sin(a.bow.aim));
    const sc = a.size.y / 1.8 * (a.scl || 1), e = ease(Math.min(1, a.bow.tr / Math.max(.05, c.dur || .35)), "out"), sh = Math.sin(a.bow.tr * 19) * .035 * e;
    rotW(B.spine_02, lf, -THREE.MathUtils.degToRad(c.lean ?? 10) * e + sh); rotW(B.neck_01, lf, THREE.MathUtils.degToRad(8) * e);
    const hd = _wp(B.head).addScaledVector(up, .03 * sc);
    for (const [sd, s_] of [["l", 1], ["r", -1]]) {
      const H0 = _wp(B["hand_" + sd]), T = hd.clone().addScaledVector(lf, s_ * .115 * sc).addScaledVector(f, .02 * sc);
      ik2(B["upperarm_" + sd], B["lowerarm_" + sd], B["hand_" + sd], H0.lerp(T, e), f.clone().multiplyScalar(.5).addScaledVector(lf, s_ * 1).addScaledVector(up, .15));
    }
  },
  guard(a, B) {
    const c = a.bow.act, f = new THREE.Vector3(Math.sin(a.bow.aim), 0, Math.cos(a.bow.aim)), up = new THREE.Vector3(0, 1, 0), lf = new THREE.Vector3(Math.cos(a.bow.aim), 0, -Math.sin(a.bow.aim));
    const sc = a.size.y / 1.8 * (a.scl || 1), e = ease(Math.min(1, a.bow.tr / Math.max(.05, c.dur || .3)), "out"), bob = Math.sin(a.bow.tr * 9) * .012 * sc;
    const chin = _wp(B.head).addScaledVector(up, -.1 * sc + bob).addScaledVector(f, .24 * sc);
    for (const [sd, s_] of [["l", 1], ["r", -1]]) {
      const H0 = _wp(B["hand_" + sd]), T = chin.clone().addScaledVector(lf, s_ * (sd === "l" ? .09 : .07) * sc).addScaledVector(f, (sd === "l" ? .06 : 0) * sc);
      ik2(B["upperarm_" + sd], B["lowerarm_" + sd], B["hand_" + sd], H0.lerp(T, e), up.clone().multiplyScalar(-1).addScaledVector(lf, s_ * .35));
    }
  },
  hover(a, B) {
    const c = a.bow.act, f = new THREE.Vector3(Math.sin(a.bow.aim), 0, Math.cos(a.bow.aim)), up = new THREE.Vector3(0, 1, 0), lf = new THREE.Vector3(Math.cos(a.bow.aim), 0, -Math.sin(a.bow.aim));
    const e = ease(Math.min(1, a.bow.tr / Math.max(.05, c.dur || .5)), "out"), sw = Math.sin(a.bow.tr * 2.2) * .03;
    rotW(B.spine_01 || B.spine_02, lf, THREE.MathUtils.degToRad(c.lean ?? 8) * e);
    for (const [sd, s_] of [["l", 1], ["r", -1]]) {
      const S_ = _wp(B["upperarm_" + sd]), L = S_.distanceTo(_wp(B["lowerarm_" + sd])) + _wp(B["lowerarm_" + sd]).distanceTo(_wp(B["hand_" + sd]));
      const out = THREE.MathUtils.degToRad(c.spread ?? 28), back = THREE.MathUtils.degToRad(c.back ?? 22) + sw;
      const d = up.clone().multiplyScalar(-Math.cos(out)).addScaledVector(lf, s_ * Math.sin(out)).addScaledVector(f, -Math.sin(back)).normalize();
      ik2(B["upperarm_" + sd], B["lowerarm_" + sd], B["hand_" + sd], _wp(B["hand_" + sd]).lerp(S_.clone().addScaledVector(d, L * .96), e), f.clone().multiplyScalar(-1).addScaledVector(lf, s_ * .3));
    }
    for (const sd of ["l", "r"]) rotW(B["foot_" + sd], lf, THREE.MathUtils.degToRad(35) * e);   // toes pointing down
  },
  point(a, B) {
    const c = a.bow.act, sd = c.arm || "r", f = new THREE.Vector3(Math.sin(a.bow.aim), 0, Math.cos(a.bow.aim)), up = new THREE.Vector3(0, 1, 0);
    const e = ease(Math.min(1, a.bow.tr / Math.max(.05, c.dur || .3)), "out"), S_ = _wp(B["upperarm_" + sd]);
    const L = S_.distanceTo(_wp(B["lowerarm_" + sd])) + _wp(B["lowerarm_" + sd]).distanceTo(_wp(B["hand_" + sd]));
    const tgt = c.at ? ptAt(c.at, a.bow.tr + (c.t0 ?? 0)) : S_.clone().addScaledVector(f, 3), d = tgt.clone().sub(S_).normalize();
    ik2(B["upperarm_" + sd], B["lowerarm_" + sd], B["hand_" + sd], _wp(B["hand_" + sd]).lerp(S_.clone().addScaledVector(d, L * .97), e), up.clone().multiplyScalar(-1));
  },
  press(a, B) {                                         // reach over a button ("at": prop | [x, y, z]) and slam it down at t + dur
    const c = a.bow.act, sd = c.arm || "r", s_ = sd === "l" ? 1 : -1, up = new THREE.Vector3(0, 1, 0), lf = new THREE.Vector3(Math.cos(a.bow.aim), 0, -Math.sin(a.bow.aim));
    const u = a.bow.tr / Math.max(.1, c.dur || .5), reach = ease(Math.min(1, u / .7), "out"), slam = u < .7 ? 0 : Math.min(1, (u - .7) / .1);
    const T = (c.at ? ptAt(c.at, 0) : _wp(B.spine_03 || B.head).add(new THREE.Vector3(Math.sin(a.bow.aim) * .5, -.4, Math.cos(a.bow.aim) * .5))).addScaledVector(up, .2 * (1 - slam) + .02);
    rotW(B.spine_02, lf, THREE.MathUtils.degToRad(12) * reach);
    ik2(B["upperarm_" + sd], B["lowerarm_" + sd], B["hand_" + sd], _wp(B["hand_" + sd]).lerp(T, reach), up.clone().multiplyScalar(-.3).addScaledVector(lf, s_ * 1));
  },
  laugh(a, B) {
    const c = a.bow.act, lf = new THREE.Vector3(Math.cos(a.bow.aim), 0, -Math.sin(a.bow.aim)), e = ease(Math.min(1, a.bow.tr / Math.max(.05, c.dur || .3)), "out");
    rotW(B.spine_03, lf, THREE.MathUtils.degToRad(6) * Math.sin(a.bow.tr * Math.PI * 2 * 2.5) * e);
    rotW(B.neck_01 || B.head, lf, -THREE.MathUtils.degToRad(12) * e);
  },
};
function bowPose(a) {
  if (!a.bones) { a.bones = {}; a.inner.traverse(n => { if (n.isBone) a.bones[n.name.toLowerCase()] = n; }); }
  const B = a.bones, need = ["upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r", "head"];
  if (!need.every(n => B[n])) return;
  if (IKPOSE[a.bow.kind]) { a.o.updateMatrixWorld(true); IKPOSE[a.bow.kind](a, B); return; }
  if (a.bow.kind === "curl") {                         // dumbbell curls: elbows at the sides, hands up to the shoulders and down (alternating)
    const f = new THREE.Vector3(Math.sin(a.bow.aim), 0, Math.cos(a.bow.aim)), up = new THREE.Vector3(0, 1, 0), per = a.bow.period || 1.5;
    a.o.updateMatrixWorld(true);
    for (const [sd, ph] of [["l", 0], ["r", .5]]) {
      if (a.bow.arm && a.bow.arm !== sd) continue;        // "arm": "r" = only that arm curls (the other keeps the base clip)
      const S_ = _wp(B["upperarm_" + sd]), u = .5 - .5 * Math.cos(((a.bow.tr / per) + (a.bow.both ? 0 : ph)) * Math.PI * 2);
      const rc = a.bow.reach || 0, elbow = S_.clone().add(new THREE.Vector3(0, -.27 + rc * .25, 0)).addScaledVector(f, .06 + rc), ang = .25 + u * ((a.bow.top ?? 2.35) - .25);   // "reach": elbow forward (POV curls)   // forearm angle from straight down
      const T = elbow.clone().addScaledVector(up, -Math.cos(ang) * .27).addScaledVector(f, Math.sin(ang) * .27);
      ik2(B["upperarm_" + sd], B["lowerarm_" + sd], B["hand_" + sd], T, f.clone().negate().addScaledVector(up, -.3));
    }
    return;
  }
  if (a.bow.kind === "touch") {                        // hands to a spot on the body: "at": throat | chest | belly | {bone, offset}
    const c = a.bow.act, f = new THREE.Vector3(Math.sin(a.bow.aim), 0, Math.cos(a.bow.aim)), up = new THREE.Vector3(0, 1, 0), lf = new THREE.Vector3(Math.cos(a.bow.aim), 0, -Math.sin(a.bow.aim));
    a.o.updateMatrixWorld(true); const sc = a.size.y / 1.8, at = c.at || "chest";
    // "thrust": {"every": .55, "amp": .07} = quick pushes IN and UP (abdominal thrusts), each one a fast jab and a slower return
    const th = c.thrust, ev = th && (th.every || .55), ph = th ? ((a.bow.tr % ev) / ev) : 0, jab = th ? (ph < .25 ? Math.sin(ph / .25 * Math.PI / 2) : Math.max(0, 1 - (ph - .25) / .5)) : 0;
    const e = ease(Math.min(1, a.bow.tr / Math.max(.05, c.in ?? .35)), "out"), gap = (c.gap ?? (at === "throat" ? .07 : .035)) * sc, hands = c.hands || "both";
    if (c.lean && B.spine_02) {                        // "lean": degrees = bend forward at the waist (more on each thrust)
      const pq = B.spine_02.parent.getWorldQuaternion(new THREE.Quaternion()), q = new THREE.Quaternion().setFromAxisAngle(lf, THREE.MathUtils.degToRad(c.lean) * e * (1 + .4 * jab));
      B.spine_02.quaternion.premultiply(pq.clone().invert().multiply(q).multiply(pq)); B.spine_02.updateMatrixWorld(true); }
    const T = typeof at === "object" ? _wp(B[(at.bone || "spine_03").toLowerCase()] || B.head).add(new THREE.Vector3(...(at.offset || [0, 0, 0])))
      : at === "throat" ? _wp(B.neck_01 || B.head).addScaledVector(f, .075 * sc).addScaledVector(up, -.045 * sc)
      : at === "belly" ? _wp(B.spine_01 || B.pelvis).addScaledVector(f, .2 * sc).addScaledVector(up, .04 * sc)
      : _wp(B.spine_03 || B.head).addScaledVector(f, .17 * sc);
    T.addScaledVector(f, -(th?.amp ?? .07) * sc * jab).addScaledVector(up, (th?.amp ?? .07) * .7 * sc * jab);
    // throat = the universal choking sign: both hands CLUTCH the neck - the wrists sit low in front of the collarbones, the
    // fingers wrap up round the sides of the neck (the wrist on the throat put the fingers on the chin)
    if (at === "throat" && B.neck_01 && c.chin !== 0) {  // chin up a little ("chin": degrees, default 14) so the hands on the neck show
      const pq = B.neck_01.parent.getWorldQuaternion(new THREE.Quaternion()), q = new THREE.Quaternion().setFromAxisAngle(lf, -THREE.MathUtils.degToRad(c.chin ?? 14) * e);
      B.neck_01.quaternion.premultiply(pq.clone().invert().multiply(q).multiply(pq)); B.neck_01.updateMatrixWorld(true); }
    const NK = at === "throat" && B.head ? _wp(B.neck_01 || B.head).lerp(_wp(B.head), .35) : null;
    for (const [sd, s_] of [["l", 1], ["r", -1]]) { if (hands !== "both" && hands !== sd) continue;
      const H = _wp(B["hand_" + sd]);
      const tgt = NK ? NK.clone().addScaledVector(f, .07 * sc).addScaledVector(up, -.13 * sc).addScaledVector(lf, s_ * .085 * sc)
        : T.clone().addScaledVector(lf, s_ * gap);
      ik2(B["upperarm_" + sd], B["lowerarm_" + sd], B["hand_" + sd], H.lerp(tgt, e),
        NK ? f.clone().multiplyScalar(-.2).addScaledVector(lf, s_ * 1).addScaledVector(up, -.35) : f.clone().multiplyScalar(-.5).addScaledVector(lf, s_ * .8).addScaledVector(up, -.6));
      const fb = B["middle_01_" + sd];
      if (NK && fb) {                                  // the fingers point up and back round that side of the neck
        const hp = _wp(B["hand_" + sd]), cur = _wp(fb).sub(hp).normalize();
        const want = NK.clone().addScaledVector(lf, s_ * .065 * sc).addScaledVector(f, -.01 * sc).addScaledVector(up, .0 * sc).sub(hp).normalize();
        boneTo(B["hand_" + sd], cur, cur.clone().lerp(want, e).normalize());
      }
    }
    return;
  }
  if (a.bow.kind === "hold_sign") {                    // both hands hold a board at chest height, out in front
    const f = new THREE.Vector3(Math.sin(a.bow.aim), 0, Math.cos(a.bow.aim)), up = new THREE.Vector3(0, 1, 0), lf = new THREE.Vector3(Math.cos(a.bow.aim), 0, -Math.sin(a.bow.aim));
    a.o.updateMatrixWorld(true); const ch = _wp(B.spine_03 || B.head).addScaledVector(f, .42).addScaledVector(up, -.17);
    const hw = (a.bow.w || 1.1) * .32, e = Math.min(1, a.bow.k * 1.6);
    ik2(B.upperarm_l, B.lowerarm_l, B.hand_l, ch.clone().addScaledVector(lf, hw * e + .1 * (1 - e)).addScaledVector(up, -.25 * (1 - e)), new THREE.Vector3(0, -1, 0).addScaledVector(lf, .4));
    ik2(B.upperarm_r, B.lowerarm_r, B.hand_r, ch.clone().addScaledVector(lf, -hw * e - .1 * (1 - e)).addScaledVector(up, -.25 * (1 - e)), new THREE.Vector3(0, -1, 0).addScaledVector(lf, -.4));
    a.bow.board = { p: _wp(B.hand_l).lerp(_wp(B.hand_r), .5).addScaledVector(up, .05).addScaledVector(f, .02), f };
    return;
  }
  const st = a.bow, aim = st.aim, f = new THREE.Vector3(Math.sin(aim), 0, Math.cos(aim)), up = new THREE.Vector3(0, 1, 0);
  const rf = new THREE.Vector3(-Math.cos(aim), 0, Math.sin(aim));            // the right side of a face looking along the aim
  a.o.rotation.y = aim - Math.PI / 2 * .88; a.o.updateMatrixWorld(true);     // side-on: the left shoulder leads
  for (const [nm, w] of [["neck_01", .4], ["head", .5]]) if (B[nm]) {        // the head turns to the target
    const q = new THREE.Quaternion().setFromAxisAngle(up, Math.PI / 2 * .88 * w).multiply(B[nm].getWorldQuaternion(new THREE.Quaternion()));
    B[nm].quaternion.copy(B[nm].parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(q)); B[nm].updateMatrixWorld(true); }
  const SL = _wp(B.upperarm_l), armL = SL.distanceTo(_wp(B.lowerarm_l)) + _wp(B.lowerarm_l).distanceTo(_wp(B.hand_l));
  const TL = SL.clone().addScaledVector(f, armL * .97).addScaledVector(up, .03);
  ik2(B.upperarm_l, B.lowerarm_l, B.hand_l, TL, new THREE.Vector3(0, -1, 0).addScaledVector(rf, -.3));
  const hd = _wp(B.head), anchor = hd.clone().addScaledVector(up, -.1).addScaledVector(f, .05).addScaledVector(rf, .06);
  const grip = _wp(B.hand_l).addScaledVector(f, -.1), e = st.k * st.k * (3 - 2 * st.k);
  let TR = st.kind === "bow_draw" ? grip.clone().lerp(anchor, e) : anchor.clone().addScaledVector(f, -.14 * Math.min(1, st.tr / .12)).addScaledVector(rf, .05 * Math.min(1, st.tr / .12));
  ik2(B.upperarm_r, B.lowerarm_r, B.hand_r, TR, f.clone().negate().addScaledVector(up, .25).addScaledVector(rf, .5));
  st.nock = st.kind === "bow_draw" ? _wp(B.hand_r) : null;                  // where the string is pulled to (world)
}

// ------------------------------------------------------------------ holes in an actor (skin window, first-person head): two spheres
// per actor; fragments inside are discarded, a soft rim glows, the body's inside faces show a flesh colour
const HOLE_ACTORS = new Set([...S.fx.filter(f => f.type === "window" || (f.type === "brain" && f.window !== false)).map(f => f.on), ...S.cams.filter(c => c.pos && c.pos.pov).map(c => c.pos.pov)]);
function patchHoles(id) {
  const ac = A[id]; if (!ac || ac.holes) return;
  ac.holes = { c: [new THREE.Vector4(0, -99, 0, 0), new THREE.Vector4(0, -99, 0, 0)], rim: new THREE.Color(0xff7a90), inside: new THREE.Color(0x6e1a26) };
  const ids = [id, ...S.actors.filter(x => x.wear && x.wear.on === id).map(x => x.id)];
  for (const i of ids) A[i] && A[i].o.traverse(m => { if (!m.isMesh || m.userData.holed) return; m.userData.holed = true;   // worn items sit inside the body's group: once each
    m.material = [].concat(m.material).map(mt => { const c = mt.clone(); c.side = THREE.DoubleSide; const prev = mt.onBeforeCompile;
      c.onBeforeCompile = (sh, r) => { prev && prev.call(c, sh, r);
        sh.uniforms.uHole = { value: ac.holes.c }; sh.uniforms.uRim = { value: ac.holes.rim }; sh.uniforms.uInside = { value: ac.holes.inside };
        sh.vertexShader = "varying vec3 vHoleW;\n" + sh.vertexShader.replace("#include <project_vertex>", "#include <project_vertex>\n vHoleW = (modelMatrix * vec4(transformed, 1.0)).xyz;");
        sh.fragmentShader = "uniform vec4 uHole[2]; uniform vec3 uRim, uInside; varying vec3 vHoleW;\n" + sh.fragmentShader
          .replace("#include <clipping_planes_fragment>", `#include <clipping_planes_fragment>
            float hd0 = distance(vHoleW, uHole[0].xyz), hd1 = distance(vHoleW, uHole[1].xyz);
            if (hd0 < uHole[0].w || hd1 < uHole[1].w) discard;
            if (!gl_FrontFacing && (uHole[0].w <= 0. || hd0 > uHole[0].w + .3)) discard;   // the inside only shows through the window
            float hRim = uHole[0].w > 0. ? 1. - smoothstep(uHole[0].w, uHole[0].w + .035, hd0) : 0.;`)
          .replace("#include <color_fragment>", "#include <color_fragment>\n if (!gl_FrontFacing) diffuseColor.rgb = uInside;")
          .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\n totalEmissiveRadiance += uRim * hRim * 1.4 + (gl_FrontFacing ? vec3(0.) : uInside * .35);"); };
      c.customProgramCacheKey = () => "holes" + (mt.customProgramCacheKey ? mt.customProgramCacheKey() : ""); return c; });
    if (m.material.length === 1) m.material = m.material[0]; });
}
// ------------------------------------------------------------------ looks that act ON an actor's surface (one shader patch per actor,
// chained with the holes / highlight patches): "sweep" (a front travelling over the body that repaints it: corruption, heal,
// freeze-over, a hood growing), "tint" (an emissive flash), a freeze wash, and "glow" on named parts. World-space front,
// bind-pose noise (the pattern rides the body, it never swims)
const LOOK_ACTORS = new Set([...S.fx.filter(f => (f.type === "sweep" || f.type === "tint") && f.on).map(f => f.on), ...S.actors.filter(a => a.crowd && a.crowd.look).map(a => a.id),
  ...S.acts.filter(c => c.freeze && c.tint).map(c => c.actor), ...S.actors.filter(a => a.glow).map(a => a.id)].filter(id => A[id]));
const LOOKGLSL = `
float lkH(vec3 p){ p = fract(p * .3183099 + .1); p *= 17.; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float lkN(vec3 x){ vec3 i = floor(x), f = fract(x); f = f * f * (3. - 2. * f);
  return mix(mix(mix(lkH(i), lkH(i + vec3(1., 0., 0.)), f.x), mix(lkH(i + vec3(0., 1., 0.)), lkH(i + vec3(1., 1., 0.)), f.x), f.y),
             mix(mix(lkH(i + vec3(0., 0., 1.)), lkH(i + vec3(1., 0., 1.)), f.x), mix(lkH(i + vec3(0., 1., 1.)), lkH(i + vec3(1., 1., 1.)), f.x), f.y), f.z); }
float lkF(vec3 p){ return .5 * lkN(p) + .25 * lkN(p * 2.03 + 3.1) + .125 * lkN(p * 4.01 + 7.7) + .0625 * lkN(p * 8.05 + 1.3); }`;
function lookOf(v) {                                   // a look: tint (rgb + amount), grime, metal / rough overrides, glowing veins
  const L = { t: new THREE.Vector4(0, 0, 0, 0), p: new THREE.Vector4(0, -1, -1, 0), v: new THREE.Vector4(0, 0, 0, 6), gc: new THREE.Color(.075, .05, .035) };
  if (!v || v === "clean") return L;
  const pre = { stone: { tint: "#8a857c", amount: .85, rough: .95, metal: 0, grime: .2 }, gold: { tint: "#e8b23e", amount: .85, metal: 1, rough: .26 },
    ice: { tint: "#c4ecff", amount: .75, rough: .1, metal: 0, veins: "#8fe3ff", veinScale: 3, glow: .35 }, char: { tint: "#2a2624", amount: .9, rough: .85, metal: .2 } }[v.look] || {};
  const o = { ...pre, ...v };
  if (o.tint) { const c = new THREE.Color(o.tint); L.t.set(c.r, c.g, c.b, o.amount ?? .9); }
  if (o.grimeColor) L.gc.set(o.grimeColor);
  L.p.set(o.grime || 0, o.metal ?? -1, o.rough ?? -1, o.veins ? (o.glow ?? 1) * 3 : 0);
  if (o.veins) { const c = new THREE.Color(o.veins); L.v.set(c.r, c.g, c.b, o.veinScale || 6); }
  return L;
}
function patchLook(id) {
  const ac = A[id]; if (!ac || ac.look) return;
  let maxH = 0; ac.o.traverse(m => { if (m.isMesh && m.geometry) { if (!m.geometry.boundingBox) m.geometry.computeBoundingBox(); const b = m.geometry.boundingBox; maxH = Math.max(maxH, b.max.y - b.min.y, b.max.x - b.min.x, b.max.z - b.min.z); } });
  // shared per actor: noise scale (bind-pose units -> metres), time, the emissive tint; per MATERIAL: the sweep state (a sweep may
  // be limited to a "part": the shield burns away while the body keeps its own sweeps)
  const U = ac.look = { sweeps: [], glows: [], tints: [], mats: [], K: { value: maxH > 0 ? ac.size.y / maxH : 1 }, time: { value: 0 }, tint: { value: new THREE.Vector3() } };
  const mkU = () => ({ uLkFront: { value: -1e3 }, uLkLen: { value: 1 }, uLkEdgeW: { value: .08 }, uLkMode: { value: 0 }, uLkEdgeOn: { value: 0 },
    uLkO: { value: new THREE.Vector3() }, uLkD: { value: new THREE.Vector3(0, -1, 0) }, uLkEdge: { value: new THREE.Color(0xff5a1f) }, uLkBone: { value: new THREE.Vector4(0, 0, 0, -1) },
    uLkT0: { value: new THREE.Vector4() }, uLkT1: { value: new THREE.Vector4() }, uLkP0: { value: new THREE.Vector4(0, -1, -1, 0) }, uLkP1: { value: new THREE.Vector4(0, -1, -1, 0) },
    uLkV0: { value: new THREE.Vector4(0, 0, 0, 6) }, uLkV1: { value: new THREE.Vector4(0, 0, 0, 6) }, uLkG0: { value: new THREE.Color() }, uLkG1: { value: new THREE.Color() },
    uLkK: U.K, uLkTime: U.time, uLkTint: U.tint });
  U.mkU = mkU;                                         // crowd copies get their own uniforms (lookClone)
  const ids = [id, ...S.actors.filter(x => x.wear && x.wear.on === id).map(x => x.id)], glows = [].concat(ac.def.glow || []).filter(g => g.part);   // "part": "*" = the whole actor glows
  for (const i of ids) A[i] && A[i].o.traverse(m => { if (!m.isMesh || m.userData.looked) return; m.userData.looked = true;
    m.material = [].concat(m.material).map((mt, mi) => { const c = mt.clone(), prev = mt.onBeforeCompile, MU = mkU(), names = [(m.name || "").toLowerCase(), (mt.name || "").toLowerCase()];
      U.mats.push({ m, names, MU, L: [] }); LOOKSRC.set(c, { E: U.mats[U.mats.length - 1], U });
      for (const g of glows) { const p = g.part.toLowerCase(); if (p === "*" || names.some(n => n.includes(p))) U.glows.push({ m, mi, g }); }
      c.onBeforeCompile = (sh, r) => { prev && prev.call(c, sh, r);
        for (const k in MU) sh.uniforms[k] = MU[k];
        sh.vertexShader = "varying vec3 vLkW; varying vec3 vLkP;\n" + sh.vertexShader.replace("#include <project_vertex>", "#include <project_vertex>\n vLkW = (modelMatrix * vec4(transformed, 1.0)).xyz; vLkP = position;");
        sh.fragmentShader = `uniform float uLkFront, uLkLen, uLkEdgeW, uLkMode, uLkK, uLkTime, uLkEdgeOn; uniform vec3 uLkO, uLkD, uLkEdge, uLkTint, uLkG0, uLkG1;
          uniform vec4 uLkBone, uLkT0, uLkT1, uLkP0, uLkP1, uLkV0, uLkV1; varying vec3 vLkW; varying vec3 vLkP;\n${LOOKGLSL}\n` + sh.fragmentShader
          .replace("#include <clipping_planes_fragment>", `#include <clipping_planes_fragment>
            vec3 lkQ = vLkP * uLkK; float lkS = (dot(uLkD, uLkD) < .25 ? length(vLkW - uLkO) : dot(vLkW - uLkO, uLkD)) + .12 * (lkF(lkQ * 4.) - .47), lkIn = 1.;   // D = 0: a radial front ("out")
            if (uLkBone.w > 0.) { float h_ = clamp(dot(vLkW - uLkO, uLkD) / max(.01, uLkLen), 0., 1.); lkIn = 1. - step(uLkBone.w, length(vLkW - uLkO - uLkD * uLkLen * h_)); }
            float lkSw = lkIn * step(lkS, uLkFront);
            if (uLkMode > .5 && uLkMode < 1.5 && lkIn > .5 && lkSw < .5) discard;
            if (uLkMode > 1.5 && lkSw > .5) discard;
            float lkE = lkIn * uLkEdgeOn * (1. - smoothstep(0., uLkEdgeW, abs(lkS - uLkFront)));
            vec4 lkT = mix(uLkT0, uLkT1, lkSw), lkPp = mix(uLkP0, uLkP1, lkSw), lkV = mix(uLkV0, uLkV1, lkSw); vec3 lkGc = mix(uLkG0, uLkG1, lkSw);
            lkT.a *= lkIn; lkPp.x *= lkIn; lkPp.w *= lkIn; float lkG = smoothstep(.36, .56, lkF(lkQ * 6.1 + 7.)), lkG2 = smoothstep(.5, .62, lkF(lkQ * 19. + 3.));`)
          .replace("#include <color_fragment>", `#include <color_fragment>
            { float l_ = dot(diffuseColor.rgb, vec3(.299, .587, .114));
              diffuseColor.rgb = mix(diffuseColor.rgb, lkT.rgb * (.45 + 1.1 * l_), lkT.a);
              diffuseColor.rgb = mix(diffuseColor.rgb, lkGc * (.6 + .8 * l_), lkPp.x * max(lkG, .7 * lkG2)) * (1. - .25 * lkPp.x); }`)
          .replace("#include <metalnessmap_fragment>", `#include <metalnessmap_fragment>
            if (lkPp.y >= 0. && lkIn > .5) metalnessFactor = lkPp.y; metalnessFactor *= 1. - .6 * lkPp.x * lkG;`)
          .replace("#include <roughnessmap_fragment>", `#include <roughnessmap_fragment>
            if (lkPp.z >= 0. && lkIn > .5) roughnessFactor = lkPp.z; roughnessFactor = mix(roughnessFactor, 1., .7 * lkPp.x * lkG);`)
          .replace("#include <emissivemap_fragment>", `#include <emissivemap_fragment>
            { float vn = 1. - smoothstep(0., .03, abs(lkF(lkQ * lkV.a) - .47));
              totalEmissiveRadiance += lkV.rgb * vn * lkPp.w * (.8 + .2 * sin(uLkTime * 5. + lkQ.y * 7.));
              float ed = abs(lkS - uLkFront) / max(.001, uLkEdgeW);
              totalEmissiveRadiance += mix(vec3(3., 2.6, 1.4), uLkEdge * 2.5, smoothstep(0., .45, ed)) * lkE;
              totalEmissiveRadiance += uLkTint; }`); };
      c.customProgramCacheKey = () => "look" + (mt.customProgramCacheKey ? mt.customProgramCacheKey() : ""); return c; });
    if (m.material.length === 1) m.material = m.material[0]; });
  // part glow with no named mesh: a glowing disc + halo riding a bone ("at": {"bone", "offset"} in the actor's own axes)
  for (const g of [].concat(ac.def.glow || []).filter(g => !g.part && g.at)) {
    const c = new THREE.Color(g.color || 0x39ff7a), mk = (o, s) => { const sp = new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTexture(), color: c.clone().multiplyScalar(s),
      transparent: true, opacity: o, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false })); sp.renderOrder = 6; scene.add(sp); return sp; };
    // its light: the same hue, paler (an orange light on silver under a cyan sky turned it salmon-pink), short reach
    const lc = g.lightColor ? new THREE.Color(g.lightColor) : (() => { const h = {}, q = c.clone(); q.getHSL(h); return q.setHSL(h.h < .17 ? Math.min(.15, h.h + .06) : h.h, Math.min(h.s, .85), Math.max(h.l, .6)); })();
    const core = mk(1, 3), halo = mk(.55, 1.6), light = g.light ? new THREE.PointLight(lc, 0, g.lightDist ?? 2, 2) : null; if (light) scene.add(light);
    U.glows.push({ g, core, halo, light, cAdd: [c.clone().multiplyScalar(3), c.clone().multiplyScalar(1.6)], cOver: [c.clone().lerp(new THREE.Color(1, .72, .18), .5), c.clone()] });
  }
}
const LOOKSRC = new Map();                            // patched material -> its look entry (crowd copies clone it with own uniforms)
for (const id of LOOK_ACTORS) patchLook(id);
// a crowd copy's material: the leader's look patch with ITS OWN uniforms (a sweep's front is in world space: on shared uniforms
// every copy was painted by the leader's front; a crowd "look" paints the copies only)
function lookClone(mt) {
  const src = LOOKSRC.get(mt); if (!src) return null;
  const c = mt.clone(), MU = src.U.mkU(); c.onBeforeCompile = (sh, r) => { mt.onBeforeCompile(sh, r); for (const k in MU) sh.uniforms[k] = MU[k]; };
  c.customProgramCacheKey = mt.customProgramCacheKey; return { c, MU, E: src.E };
}
const NOLOOK = lookOf(null);
function sweepGeo(ac, f) {                             // where a sweep's front starts, which way it runs, how far
  const s_ = ac.scl || 1, o = ac.o.position; let O = new THREE.Vector3(), D = new THREE.Vector3(0, -1, 0), len = ac.size.y * s_ + .1;
  if (f.dir && typeof f.dir === "object" && !Array.isArray(f.dir) && f.dir.bone) {
    if (!ac.bones) { ac.bones = {}; ac.inner.traverse(n => { if (n.isBone) ac.bones[n.name.toLowerCase()] = n; }); }
    const b0 = ac.bones[f.dir.bone.toLowerCase()], b1 = ac.bones[(f.dir.to || "").toLowerCase()];
    if (b0 && b1) { ac.o.updateMatrixWorld(true); O = _wp(b0); const v = _wp(b1).sub(O); len = v.length() * 1.18; D = v.normalize(); }
    return { O, D, len, R: (f.dir.radius ?? .14) * s_ };
  }
  if (f.dir === "out") {                              // radial: from the actor's origin (+ "from": [x, y, z] in its own axes) outwards -
    ac.o.updateMatrixWorld(true);                     // wings burning into existence from the shoulders to the tips
    const O_ = ac.o.localToWorld(new THREE.Vector3(...(f.from || [0, 0, 0])).divideScalar(Math.max(1e-3, ac.o.scale.x)));
    return { O: O_, D: new THREE.Vector3(0, 0, 0), len: .6 * Math.hypot(ac.size.x, ac.size.y, ac.size.z) * s_ * Math.max(1, ac.o.scale.x) + .1, R: -1 };
  }
  const lo = new THREE.Vector3(o.x, o.y, o.z), hi = new THREE.Vector3(o.x, o.y + ac.size.y * s_, o.z);
  if (f.part) {                                        // a part only: its own posed box, so the front crosses just that part
    const p = f.part.toLowerCase(), bx = new THREE.Box3(); ac.o.updateMatrixWorld(true);
    ac.o.traverse(m => { if (m.isMesh && [m.name, ...[].concat(m.material).map(x => x.name)].some(n => (n || "").toLowerCase().includes(p))) bx.union(new THREE.Box3().setFromObject(m, true)); });
    if (!bx.isEmpty()) { const c = bx.getCenter(new THREE.Vector3()); lo.set(c.x, bx.min.y, c.z); hi.set(c.x, bx.max.y, c.z); len = bx.max.y - bx.min.y + .1; }
  }
  if (f.dir === "up") { O.copy(lo); O.y -= .05; D.set(0, 1, 0); }
  else if (Array.isArray(f.dir)) { D.set(...f.dir).normalize(); len = Math.max(ac.size.x, ac.size.y, ac.size.z) * s_ + .1; O.copy(lo).lerp(hi, .5).addScaledVector(D, -len / 2); }
  else { O.copy(hi); O.y += .05; }
  return { O, D, len, R: -1 };
}
function drawLooks(t) {
  for (const id of LOOK_ACTORS) {
    const ac = A[id], U = ac.look; if (!U) continue;
    U.time.value = t; const vis = ac.o.visible, G = new Map();
    for (const E of U.mats) {                         // per material: the latest sweep started (a finished dissolve stays: gone)
      const MU = E.MU, list = REW ? E.L.filter(x => live(x.f)) : E.L;
      let cur = null; for (const x of list) { if (t < x.f.t) break; cur = x; if (x.f.mode === "dissolve" && t >= x.f.t + (x.f.dur ?? 1.1)) break; }
      const x = cur || list[0];
      if (!x || !vis) { MU.uLkFront.value = -1e3; MU.uLkMode.value = 0; MU.uLkEdgeOn.value = 0; MU.uLkBone.value.w = -1;
        for (const k of ["0", "1"]) { MU["uLkT" + k].value.copy(NOLOOK.t); MU["uLkP" + k].value.copy(NOLOOK.p); } continue; }
      const f = x.f, u = cur ? Math.min(1, (t - f.t) / Math.max(.05, f.dur ?? 1.1)) : 0, e = ease(u, f.ease || "inout");
      if (!G.has(f)) G.set(f, sweepGeo(ac, f)); const g = G.get(f);
      MU.uLkO.value.copy(g.O); MU.uLkD.value.copy(g.D); MU.uLkLen.value = g.len; MU.uLkBone.value.set(0, 0, 0, g.R);
      MU.uLkFront.value = cur ? -.15 + e * (g.len + .3) : -1e3; MU.uLkEdgeW.value = f.edgeWidth ?? .08;
      MU.uLkEdgeOn.value = cur && u < 1 ? Math.min(1, u * 12, (1 - u) * 8) * (f.edge === false ? 0 : 1) : 0; MU.uLkEdge.value.set(f.edge || 0xff5a1f);
      MU.uLkMode.value = { reveal: 1, dissolve: 2 }[f.mode] || 0;
      for (const [k, L] of [["0", x.L0], ["1", x.L1]]) { MU["uLkT" + k].value.copy(L.t); MU["uLkP" + k].value.copy(L.p); MU["uLkV" + k].value.copy(L.v); MU["uLkG" + k].value.copy(L.gc); }
    }
    for (const cr of CROWDS) if (cr.L === ac) for (const m of cr.M) {   // crowd copies: the leader's sweeps at their own place, or the crowd's own "look"
      if (!m.looks || !m.looks.length || !m.o.visible) continue;
      const d_ = m.o.position.clone().sub(ac.o.position), cl = cr.c.look ? (cr.lookL || (cr.lookL = lookOf(cr.c.look))) : null;
      for (const { E, MU } of m.looks) { const S0 = E.MU;
        for (const k of ["uLkFront", "uLkLen", "uLkEdgeW", "uLkMode", "uLkEdgeOn"]) MU[k].value = S0[k].value;
        for (const k of ["uLkO", "uLkD", "uLkEdge", "uLkBone", "uLkT0", "uLkT1", "uLkP0", "uLkP1", "uLkV0", "uLkV1", "uLkG0", "uLkG1"]) MU[k].value.copy(S0[k].value);
        MU.uLkO.value.add(d_);
        if (cl) { MU.uLkFront.value = -1e3; MU.uLkMode.value = 0; MU.uLkEdgeOn.value = 0; MU.uLkBone.value.w = -1;
          MU.uLkT0.value.copy(cl.t); MU.uLkP0.value.copy(cl.p); MU.uLkV0.value.copy(cl.v); MU.uLkG0.value.copy(cl.gc); } } }
    // emissive wash: "tint" flashes (in and out over "dur") + freeze tints (held while frozen)
    const w = new THREE.Vector3();
    for (const g of U.tints) { if (REW && !live(g)) continue; const d = Math.max(.05, g.until - g.t), u = (t - g.t) / d; if (u < 0 || u > 1) continue;
      const env = g.hold ? Math.min(1, u * d / .12, (1 - u) * d / .15) : 1 - Math.abs(2 * u - 1), c = col(g.color || 0xff3030); w.add(new THREE.Vector3(c.r, c.g, c.b).multiplyScalar((g.amount ?? .7) * env)); }
    U.tint.value.copy(w);
    for (const G_ of U.glows) {                       // part glow: the matched materials' emissive, pulsing; or the disc on a bone
      const g = G_.g, on = vis && t >= (g.t ?? 0) && t < (g.until ?? 1e9), pu = g.pulse ? .65 + .35 * Math.sin((t - (g.t ?? 0)) * Math.PI * 2 * g.pulse) : 1;
      const k = on ? Math.min(1, (t - (g.t ?? 0)) / .25) * pu * (g.intensity ?? 3) : 0;
      if (G_.m) { const mt = [].concat(G_.m.material)[G_.mi]; if (!mt || !mt.emissive) continue;
        if (mt.userData.em0 === undefined) { mt.userData.em0 = mt.emissive.clone(); mt.userData.ei0 = mt.emissiveIntensity; }
        if (k > 0) { mt.emissive.copy(col(g.color || 0x39ff7a)); mt.emissiveIntensity = k; } else { mt.emissive.copy(mt.userData.em0); mt.emissiveIntensity = mt.userData.ei0; } continue; }
      const vb = k > 0; G_.core.visible = G_.halo.visible = vb; if (G_.light) G_.light.intensity = 0; if (!vb) continue;
      if (!ac.bones) { ac.bones = {}; ac.inner.traverse(n => { if (n.isBone) ac.bones[n.name.toLowerCase()] = n; }); }
      const bn = ac.bones[(g.at.bone || "spine_03").toLowerCase()]; ac.o.updateMatrixWorld(true);
      const p = (bn ? _wp(bn) : ac.o.position.clone().setY(ac.o.position.y + ac.size.y * .7)).add(new THREE.Vector3(...(g.at.offset || [0, 0, 0])).multiplyScalar(ac.scl || 1).applyQuaternion(ac.o.quaternion));
      const r = (g.radius ?? .07) * (ac.scl || 1), kk = k / (g.intensity ?? 3);
      G_.core.position.copy(p); G_.core.scale.setScalar(r * 2.2 * (.85 + .15 * kk)); G_.halo.position.copy(p); G_.halo.scale.setScalar(r * (g.halo ?? 7) * (.8 + .2 * kk));
      const ov = overFx(g), bl = ov ? THREE.NormalBlending : THREE.AdditiveBlending;     // bright backdrop: its own colour, not added light
      G_.core.material.blending = G_.halo.material.blending = bl; G_.core.material.color.copy((ov ? G_.cOver : G_.cAdd)[0]); G_.halo.material.color.copy((ov ? G_.cOver : G_.cAdd)[1]);
      if (ov) G_.halo.scale.multiplyScalar(.6);
      G_.core.material.opacity = Math.min(1, kk); G_.halo.material.opacity = (ov ? .5 : .55) * Math.min(1, kk);
      if (G_.light) { G_.light.position.copy(p); G_.light.intensity = g.light * kk; }
    }
  }
}
// ------------------------------------------------------------------ "jet": thrust / air / fire cones fixed to an actor (boots, nozzles
// under a hover-car): {"type": "jet", "on": id, "at": [x, y, z] | [[..], ..] | {"ring": {"n": 10, "radius": .5, "y": .05}},
// "bone": "foot_l" | ["foot_l", "foot_r"], "dir": [0, -1, 0] (the actor's own axes), "len": .9, "width": .16, "style": "flame" |
// "air", "color", "core", "flicker": .25, "grow": .12, "light": 0, "t", "until"}. Additive, toneMapped off: it blooms
const JETV = `varying float vV; varying vec3 vN; varying vec3 vVd; varying float vA;
  void main(){ vV = -position.y; vA = atan(position.x, position.z); vec4 mv = modelViewMatrix * vec4(position, 1.);
    vN = normalize(normalMatrix * normal); vVd = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }`;
const JETF = `uniform vec3 uCore, uCol; uniform float uTime, uFlick, uAlpha, uSeed, uGain, uTongue, uOver; varying float vV; varying vec3 vN; varying vec3 vVd; varying float vA;
  float h2(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
  float n2(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h2(i), h2(i + vec2(1., 0.)), f.x), mix(h2(i + vec2(0., 1.)), h2(i + vec2(1., 1.)), f.x), f.y); }
  void main(){ float v = clamp(vV, 0., 1.);
    float n = n2(vec2(v * 5. - uTime * 11. + uSeed, vA * 2.5 + uSeed)) * .6 + n2(vec2(v * 11. - uTime * 19. + uSeed, vA * 4.)) * .4;
    float body = smoothstep(0., .08, v) * pow(1. - v, 1.3);
    float tongue = smoothstep(.12 + v * .5, .5 + v * .38, n);          // ragged tongues of flame that break up toward the tip
    bool crisp = uOver > .5 && uOver < 1.5;
    float a = body * mix(.55 + .6 * n, tongue, uTongue) * uFlick * pow(abs(dot(normalize(vN), normalize(vVd))), crisp ? .45 : 1.3);
    vec3 c = mix(uCore, uCol, smoothstep(0., .4, v)); c = mix(c, uCol * (crisp ? vec3(1., .62, .4) : vec3(.85, .4, .25)), uTongue * smoothstep(crisp ? .6 : .45, 1., v));
    // "over" (bright backdrop): the flame's own colour, normal blending, a crisp ragged silhouette (half-transparent orange over
    // cyan reads grey-pink); 2 = soft "over" (air); "add" (dark): light added to what is behind, bloom-bright
    if (crisp) gl_FragColor = vec4(min(c * 1.15, vec3(1.)), smoothstep(.05, .2, a) * clamp(uAlpha * 1.25, 0., 1.));
    else if (uOver > 1.5) gl_FragColor = vec4(min(c, vec3(1.)), clamp(a * uAlpha, 0., 1.));
    else gl_FragColor = vec4(c * uGain, clamp(a * uAlpha, 0., 1.)); }`;
function jetFx(f) {
  const ac = A[f.on]; if (!ac) return { ...f, until: f.until ?? f.t + 1 };
  const bones = f.bone ? [].concat(f.bone) : null;
  let at = f.at;
  if (at && at.ring) { const r = at.ring, n = r.n || 8; at = Array.from({ length: n }, (_, i) => { const an = (i + .5) / n * Math.PI * 2; return [Math.sin(an) * (r.radius ?? .5), r.y ?? 0, Math.cos(an) * (r.radius ?? .5)]; }); }
  else if (!at) at = [[0, 0, 0]]; else if (!Array.isArray(at[0])) at = [at];
  const n = bones ? Math.max(bones.length, at.length) : at.length, air = f.style === "air";
  const geo = new THREE.CylinderGeometry(air ? 1 : .1, air ? .18 : 1, 1, 24, 10, true); geo.translate(0, -.5, 0);   // nozzle at y 0, tip at y -1
  const mk = (cc, cg, gain, a) => new THREE.ShaderMaterial({ vertexShader: JETV, fragmentShader: JETF, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending, toneMapped: false, uniforms: { uCore: { value: col(cc) }, uCol: { value: col(cg) }, uTime: { value: 0 }, uFlick: { value: 1 },
      uAlpha: { value: a }, uSeed: { value: 0 }, uGain: { value: gain }, uTongue: { value: air ? 0 : (f.tongue ?? .8) }, uOver: { value: 0 } } });
  const g = new THREE.Group(), N = [];
  const cO = f.color || (air ? 0xcfe8ff : 0xff4a0a), cI = f.core || (air ? 0xffffff : 0xffc95a);
  for (let i = 0; i < n; i++) {
    const gn = f.gain ?? 1, outer = new THREE.Mesh(geo, mk(cI, cO, gn * (air ? 1.2 : 1.5), air ? .5 : .85)), inner = new THREE.Mesh(geo, mk(cI, cI, gn * (air ? 1.5 : 2.2), air ? .45 : .8));
    outer.material.uniforms.uSeed.value = i * 3.7; inner.material.uniforms.uSeed.value = i * 3.7 + 11;
    outer.frustumCulled = inner.frustumCulled = false; outer.renderOrder = 4; inner.renderOrder = 4.5; g.add(outer, inner); N.push({ outer, inner, at: at[i % at.length], bone: bones ? bones[i % bones.length] : null });
  }
  scene.add(g); g.visible = false;
  // the light takes the warm CORE colour (an orange light on silver armour under a cyan sky read salmon-pink), short reach:
  // it lights the body / floor next to the flame, not the whole set ("lightDist": 2.5 m; "light": 1 or below on bright worlds)
  const light = f.light ? new THREE.PointLight(col(f.lightColor || cI), 0, f.lightDist ?? 2.5, 2) : null; if (light) scene.add(light);
  if (bones) { const have = new Set(); ac.inner.traverse(x => { if (x.isBone) have.add(x.name.toLowerCase()); });
    for (const b of bones) if (!have.has(b.toLowerCase())) warnOnce("jet-bone-" + f.on + b, `jet on ${f.on}: no bone "${b}" (the flame sits at the actor's origin)`); }
  return { ...f, until: f.until ?? f.t + 1.5, obj: g, N, light, lightI: f.light || 0, air };
}
function drawJet(f, t) {
  const ac = A[f.on], on = !!ac && ac.o.visible && t >= f.t && t < f.until; f.obj.visible = on; if (f.light) f.light.intensity = 0; if (!on) return;
  if (!ac.bones) { ac.bones = {}; ac.inner.traverse(n => { if (n.isBone) ac.bones[n.name.toLowerCase()] = n; }); }
  // the bodies that carry the jets: the actor, and with "crowd": true every visible copy of its crowd (a squadron of fliers)
  const bodies = [{ o: ac.o, bones: ac.bones, sc: ac.scl || 1, N: f.N }];
  if (f.crowd) { let k = 0; f.pool = f.pool || [];
    for (const cr of CROWDS) if (cr.L === ac) for (const m of cr.M) { if (!m.o.visible) continue;
      if (!m.bmap) { m.bmap = {}; for (const b of m.bones) m.bmap[b.name.toLowerCase()] = b; }
      const N = f.N.map((q, i) => { const key = k * f.N.length + i; if (!f.pool[key]) { const o2 = q.outer.clone(), i2 = q.inner.clone(); o2.material = q.outer.material.clone(); i2.material = q.inner.material.clone();   // own uniforms:
          o2.material.uniforms.uSeed.value += 5.3 * (k + 1); i2.material.uniforms.uSeed.value += 7.1 * (k + 1);        // every copy's flame flickers on its own
          f.obj.add(o2, i2); f.pool[key] = { outer: o2, inner: i2 }; }
        return { ...q, ...f.pool[key] }; }); k++;
      bodies.push({ o: m.o, bones: m.bmap, sc: m.sc, N }); }
    for (let j = (bodies.length - 1) * f.N.length; j < f.pool.length; j++) { f.pool[j].outer.visible = f.pool[j].inner.visible = false; }
  }
  const grow = Math.min(1, (t - f.t) / Math.max(.01, f.grow ?? .12)), out = Math.min(1, (f.until - t) / .1), fl = f.flicker ?? .25, fr = Math.floor(t * 30);
  const mode = f.blend === "add" ? 0 : f.blend === "normal" ? (f.air ? 2 : 1) : (HOTOVER && !f.air ? 1 : 0), bl = mode ? THREE.NormalBlending : THREE.AdditiveBlending;
  const mid = new THREE.Vector3(); let dir0 = null;
  bodies.forEach((B, bi) => {
    B.o.updateMatrixWorld(true);
    const sc = B.sc, aq = B.o.getWorldQuaternion(new THREE.Quaternion()), dir = new THREE.Vector3(...(f.dir || [0, -1, 0])).normalize().applyQuaternion(aq); dir0 = dir0 || dir;
    const qd = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), dir);
    B.N.forEach((q, i) => {
      const off = new THREE.Vector3(...q.at).multiplyScalar(sc), bn = q.bone ? B.bones[q.bone.toLowerCase()] : null;
      const p = bn ? _wp(bn).add(off.applyQuaternion(aq)) : B.o.localToWorld(off.clone());
      const flick = 1 - fl * .5 + fl * rnd(fr + i * 7.3 + bi * 3.1, 3), L = (f.len ?? .9) * sc * grow * out * (1 + .1 * Math.sin(t * 37 + i * 1.7 + bi)) * (.9 + .2 * flick), w = (f.width ?? .16) * sc;
      for (const [m, s] of [[q.outer, 1], [q.inner, .45]]) { m.visible = true; m.position.copy(p); m.quaternion.copy(qd); m.scale.set(w * s, Math.max(.001, L * (s < 1 ? .62 : 1)), w * s);
        m.material.uniforms.uTime.value = t; m.material.uniforms.uFlick.value = flick; m.material.uniforms.uOver.value = mode; m.material.blending = bl; }
      if (bi === 0) mid.add(p);
    });
  });
  if (f.light) { f.light.position.copy(mid.multiplyScalar(1 / f.N.length)).addScaledVector(dir0, (f.len ?? .9) * .3 * (ac.scl || 1)); f.light.intensity = f.lightI * grow * out * (1 - fl * .5 + fl * rnd(fr, 9)); }
}
// ------------------------------------------------------------------ "gas": {"type": "gas", "from": "left" | "right" | [x, y, z], "at":
// [x, y, z] (where it gathers, default 0, 0, 0), "color": "#b9d23a", "density": .45, "height": 2.5, "spread": 4, "tint": .35,
// "count": 40, "t", "until"}: soft puffs drift in on fixed paths, grow and turn slowly; "tint" washes the frame in its colour
// (stronger on the side it comes from)
let GASWASH = null;
function drawGas(f, t) {
  const on = t >= f.t && t < f.until; f.obj.visible = on; if (!on) return;
  const age = sceneTime(t) - sceneTime(f.t), fade = Math.min(1, age / .8, (f.until - t) / .6), at = new THREE.Vector3(...(f.at || [0, 0, 0]));
  const src = Array.isArray(f.from) ? new THREE.Vector3(...f.from) : at.clone().add(new THREE.Vector3(f.from === "right" ? 6 : -6, 0, 0));
  const sp = f.spread ?? 4, Hh = f.height ?? 2.5;
  f.P.forEach((m, i) => {
    const d = rnd(i, 61) * .9, u = Math.max(0, Math.min(1, (age - d) / 2.2)), e = 1 - Math.pow(1 - u, 2);
    const dst = at.clone().add(new THREE.Vector3((rnd(i, 62) - .5) * sp, rnd(i, 63) * Hh * .8, (rnd(i, 64) - .5) * sp * .6));
    m.position.copy(src.clone().lerp(dst, e)).add(new THREE.Vector3(Math.sin(age * .7 + i) * .25, Math.sin(age * .5 + i * 1.7) * .12, Math.cos(age * .6 + i) * .2));
    const s = Hh * (.45 + .5 * rnd(i, 65)) * (.6 + .6 * e + age * .04); m.scale.set(s, s, 1); m.material.rotation = rnd(i, 66) * 6.28 + age * (rnd(i, 67) - .5) * .4;
    m.material.opacity = Math.min(.3, (f.density ?? .45) * .14) * fade * Math.min(1, u * 3);   // 40 overlapping puffs add up
  });
  if (GRADE && (f.tint ?? .35) > 0) { const c = col(f.color || 0xb9d23a), k = (f.tint ?? .35) * fade, sd = f.from === "right" ? 1 : f.from === "left" ? -1 : 0;
    if (!GASWASH || k > GASWASH.k) GASWASH = { c, k, sd }; }
}
// ------------------------------------------------------------------ "explosion": {"type": "explosion", "at": point, "t", "size": 3,
// "count": 36, "dir": [0, 1, 0] | "camera" (the fireball rolls at the lens and fills the frame), "smoke": true, "light": 80,
// "debris": 12}; "fire": {"type": "fire", "from": point, "to": point, "height": 1.4, "t", "until"} = a line of flames.
// Colour by age: white -> yellow -> orange -> dark red, then grey smoke; deterministic per sprite (seek-safe); blooms.
function flameTexture() {
  if (flameTexture.t) return flameTexture.t;
  const c = document.createElement("canvas"); c.width = c.height = 128; const x = c.getContext("2d");
  const gr = x.createRadialGradient(64, 64, 2, 64, 64, 62); gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(.35, "rgba(255,255,255,.75)"); gr.addColorStop(.7, "rgba(255,255,255,.22)"); gr.addColorStop(1, "rgba(255,255,255,0)");
  x.fillStyle = gr; x.fillRect(0, 0, 128, 128);
  x.globalCompositeOperation = "destination-out";                  // ragged licks: bites out of the edge
  for (let i = 0; i < 26; i++) { const a = rnd(i, 71) * 6.283, r = 34 + rnd(i, 72) * 26, s = 6 + rnd(i, 73) * 12; x.globalAlpha = .55;
    x.beginPath(); x.arc(64 + Math.cos(a) * r, 64 + Math.sin(a) * r, s, 0, 6.283); x.fill(); }
  flameTexture.t = new THREE.CanvasTexture(c); return flameTexture.t;
}
function flameTextureHard() {                        // the same ragged lick, solid with a 2 px edge: flames that read on a BRIGHT backdrop
  if (flameTextureHard.t) return flameTextureHard.t;
  const c = document.createElement("canvas"); c.width = c.height = 128; const x = c.getContext("2d");
  x.fillStyle = "#fff"; x.beginPath(); x.arc(64, 64, 52, 0, 6.283); x.fill();
  x.globalCompositeOperation = "destination-out";
  for (let i = 0; i < 26; i++) { const a = rnd(i, 71) * 6.283, r = 40 + rnd(i, 72) * 22, s_ = 6 + rnd(i, 73) * 12; x.beginPath(); x.arc(64 + Math.cos(a) * r, 64 + Math.sin(a) * r, s_, 0, 6.283); x.fill(); }
  flameTextureHard.t = new THREE.CanvasTexture(c); return flameTextureHard.t;
}
const FIRERAMP = [[0, [1, .93, .62]], [.12, [1, .78, .32]], [.35, [1, .48, .1]], [.65, [.75, .16, .04]], [1, [.18, .06, .03]]];
function fireCol(k, out) { let i = 0; while (i < FIRERAMP.length - 2 && k > FIRERAMP[i + 1][0]) i++;
  const [k0, c0] = FIRERAMP[i], [k1, c1] = FIRERAMP[i + 1], u = Math.max(0, Math.min(1, (k - k0) / (k1 - k0))); return out.setRGB(lerp(c0[0], c1[0], u), lerp(c0[1], c1[1], u), lerp(c0[2], c1[2], u)); }
function drawFire(f, t) {
  const on = t >= f.t && t < f.until; f.obj.visible = on; f.L.intensity = 0; if (f.deb) { f.deb.obj.visible = on; if (on) drawParticles(f.deb, t); } if (!on) return;
  const age = sceneTime(t) - sceneTime(f.t), C = new THREE.Color(), out = Math.min(1, (f.until - t) / .5), ov = overFx(f);
  // bright backdrop: solid flames with a crisp ragged edge (soft orange over cyan read as a pale fog), saturated colours, a weak light
  for (const m of f.F) { m.material.blending = m.userData.hot && !ov ? THREE.AdditiveBlending : THREE.NormalBlending;
    const mp = ov ? flameTextureHard() : flameTexture(); if (m.material.map !== mp) { m.material.map = mp; m.material.alphaTest = ov ? .5 : 0; m.material.needsUpdate = true; } }
  const lk = ov ? .12 : 1;
  if (f.type === "fire") {
    const a = ptAt(f.from || f.at || [0, 0, 0], t), b = f.to ? ptAt(f.to, t) : a.clone(), Hh = f.height ?? 1.4, grow = Math.min(1, age / .4);
    f.F.forEach((m, i) => { const ph = ((age * (1.1 + rnd(i, 81) * .6) + i * .618) % 1), p = a.clone().lerp(b, (i + .5) / f.F.length + (rnd(i, 82) - .5) * .06);
      m.position.copy(p).add(new THREE.Vector3((rnd(i, 83) - .5) * .25 + Math.sin(age * 5 + i) * .05, ph * Hh * grow, (rnd(i, 84) - .5) * .25));
      const o = Math.sin(Math.PI * Math.min(1, ph * 1.15)) * out, s = Hh * (.75 - .45 * ph) * (.7 + .5 * rnd(i, 85)) * grow * (ov ? Math.min(1, o * 1.6) : 1);
      m.scale.set(s, s * 1.4, 1); m.material.rotation = (rnd(i, 86) - .5) * .6;
      // bright backdrop: opaque solid licks that shrink away (a half-transparent orange over cyan reads pink); dark: glowing, fading
      m.material.color.copy(fireCol(ov ? .2 + ph * .6 : .12 + ph * .8, C)).multiplyScalar(ov ? 1 : 1.5); m.material.opacity = ov ? (o > .15 ? 1 : 0) : Math.min(1, o * .55); });
    f.Sm.forEach((m, i) => { const ph = ((age * .45 + i * .618) % 1), p = a.clone().lerp(b, (i + .5) / f.Sm.length);
      m.position.copy(p).add(new THREE.Vector3(Math.sin(i * 2.1) * .3 + ph * .4, Hh * (.8 + ph * 1.6) * grow, Math.cos(i * 1.3) * .3)); const s = Hh * (.6 + ph * 1.3); m.scale.set(s, s, 1);
      m.material.opacity = Math.sin(Math.PI * ph) * .28 * grow * out; });
    f.L.position.copy(a.clone().lerp(b, .5)).add(new THREE.Vector3(0, Hh * .5, 0)); f.L.intensity = (f.light ?? 25) * lk * grow * out * (.8 + .2 * Math.sin(age * 23));
    return;
  }
  const at = ptAt(f.at || [0, 1, 0], t), S = f.size ?? 3, toCam = f.dir === "camera";
  const up = new THREE.Vector3(...(Array.isArray(f.dir) ? f.dir : [0, 1, 0])).normalize(), side = Math.abs(up.y) > .9 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(0, 1, 0);
  const b1 = side.clone().cross(up).normalize(), b2 = up.clone().cross(b1);
  const ctr = at.clone(); if (toCam) { cam.updateMatrixWorld(); const k = 1 - Math.exp(-age * 2.2); ctr.lerp(cam.position, Math.min(.92, k * .95)); }   // rolls at the lens
  f.F.forEach((m, i) => {
    const life = .7 + rnd(i, 91) * .9, k = age / life; if (k >= 1) { m.material.opacity = 0; return; }
    const th = rnd(i, 92) * 6.283, ph = Math.acos(1 - rnd(i, 93) * 1.2), d = up.clone().multiplyScalar(Math.cos(ph)).addScaledVector(b1, Math.sin(ph) * Math.cos(th)).addScaledVector(b2, Math.sin(ph) * Math.sin(th));
    const sp = S * (.35 + rnd(i, 94) * .55), r = sp * (1 - Math.exp(-age * 4)) / 1.0;
    m.position.copy(ctr).addScaledVector(d, r).add(new THREE.Vector3(0, age * age * .6 * S * .3, 0));
    const o = Math.min(1, (1 - k) * 1.6) * Math.min(1, age * 20);
    const s = S * (.25 + .5 * rnd(i, 95)) * (.4 + 1.4 * Math.sqrt(k)) * (toCam ? 1 + age * 1.5 : 1) * (ov ? Math.min(1, o * 1.4) : 1); m.scale.set(s, s, 1); m.material.rotation = rnd(i, 96) * 6.283 + age * (rnd(i, 97) - .5);
    m.material.color.copy(fireCol(ov ? .15 + k * .85 : k, C)).multiplyScalar(m.userData.hot && !ov ? 1.1 : 1.0);
    m.material.opacity = ov ? (o > .1 ? 1 : 0) : Math.min(m.userData.hot ? .5 : .9, (1 - k) * 1.3) * Math.min(1, age * 20);
  });
  f.Sm.forEach((m, i) => {
    const k = Math.max(0, (age - .25 - rnd(i, 101) * .3) / 2.2); if (k <= 0 || k >= 1) { m.material.opacity = 0; return; }
    const th = rnd(i, 102) * 6.283; m.position.copy(ctr).add(new THREE.Vector3(Math.cos(th) * S * .45 * Math.sqrt(k), S * (.3 + k * .9), Math.sin(th) * S * .45 * Math.sqrt(k)));
    const s = S * (.6 + k * 1.4); m.scale.set(s, s, 1); m.material.opacity = Math.sin(Math.PI * k) * .45;
  });
  f.L.position.copy(ctr).addScaledVector(up, S * .3); f.L.intensity = (f.light ?? 30) * lk * Math.exp(-age * 2.5) * Math.min(1, age * 30);
}
// ------------------------------------------------------------------ "flock": {"type": "flock", "kind": "bat" | "bird" | "moth", "n": 14,
// "around": actor | [x, y, z], "radius": 1.6, "height": [1, 2.4], "speed": 1, "size": 1, "burst": {"from": point, "dur": .8},
// "atLens": 3, "color": "#16161c", "t", "until"}: drawn in code (a body + two wings, nothing to licence), one instanced mesh, wings
// flapping in the vertex shader; members circle the target on their own radius / height / speed, a "burst" pours them out of a
// point first, "atLens" members fly straight through the camera (motion blur smears them)
function flockGeo(kind) {
  const span = kind === "moth" ? .16 : kind === "bird" ? .55 : .62, body = new THREE.SphereGeometry(1, 10, 8); body.scale(.035, .03, kind === "bird" ? .12 : .08);
  const wing = sd => { const sh = new THREE.Shape(); sh.moveTo(0, .05);
    if (kind === "bat") { sh.lineTo(span * .5, .09); sh.lineTo(span * .5, -.02); sh.quadraticCurveTo(span * .42, -.05, span * .36, -.03); sh.quadraticCurveTo(span * .3, -.1, span * .22, -.06);
      sh.quadraticCurveTo(span * .14, -.12, .04, -.07); }
    else { sh.quadraticCurveTo(span * .3, .1, span * .5, .02); sh.quadraticCurveTo(span * .3, -.06, .03, -.07); }
    sh.lineTo(0, .05); const g = new THREE.ShapeGeometry(sh, 6); g.rotateX(-Math.PI / 2); if (sd < 0) g.scale(-1, 1, 1); return g; };
  const merged = BGU.mergeGeometries([body.toNonIndexed(), wing(1).toNonIndexed(), wing(-1).toNonIndexed()].map(g => { g.deleteAttribute("uv"); g.deleteAttribute("normal"); return g; }));
  return merged;
}
function flockFx(f) {
  const n = f.n || 14, mat = new THREE.MeshBasicMaterial({ color: col(f.color || (f.kind === "bird" ? 0x2a2a2e : 0x16161c)), side: THREE.DoubleSide });
  const U = { uT: { value: 0 } };
  mat.onBeforeCompile = sh => { sh.uniforms.uT = U.uT;
    sh.vertexShader = "uniform float uT; attribute float aPh;\n" + sh.vertexShader.replace("#include <begin_vertex>", `#include <begin_vertex>
      float wx = abs(position.x); if (wx > .03) { float fl = sin(uT * ${f.kind === "moth" ? "38." : f.kind === "bird" ? "14." : "22."} + aPh); transformed.y += fl * wx * 1.1; transformed.x *= 1. - .25 * max(0., fl); }`); };
  mat.customProgramCacheKey = () => "flock" + (f.kind || "bat");
  const geo = flockGeo(f.kind || "bat"), ph = new Float32Array(n); for (let i = 0; i < n; i++) ph[i] = rnd(i, 111) * 6.283;
  geo.setAttribute("aPh", new THREE.InstancedBufferAttribute(ph, 1));
  const im = new THREE.InstancedMesh(geo, mat, n); im.frustumCulled = false; scene.add(im); im.visible = false;
  return { ...f, until: f.until ?? f.t + 3, obj: im, n, U };
}
function drawFlock(f, t) {
  const on = t >= f.t && t < f.until; f.obj.visible = on; if (!on) return;
  const age = sceneTime(t) - sceneTime(f.t), fade = Math.min(1, (f.until - t) / .3), c = ptAt(f.around || [0, 1.5, 0], t), sz = (f.size ?? 1) * fade;
  f.U.uT.value = age; cam.updateMatrixWorld();
  const hgt = [].concat(f.height ?? [1, 2.4]), M_ = new THREE.Matrix4(), q = new THREE.Quaternion(), sv = new THREE.Vector3(sz, sz, sz), nl = f.atLens || 0;
  const src = f.burst ? ptAt(f.burst.from || c, t) : null, bd = f.burst ? (f.burst.dur ?? .8) : 0;
  const pos = (i, a) => {
    if (i < nl) {                                      // straight at the lens, one after another
      const k = ((a * .9 + i * .37) % 1.4) / 1.4, from = c.clone().add(new THREE.Vector3(Math.sin(i * 2.3) * .6, (rnd(i, 112) - .3) * .8, Math.cos(i * 1.7) * .6));
      return from.lerp(cam.position.clone().add(new THREE.Vector3(Math.sin(i) * .25, Math.cos(i) * .2, 0)), k * 1.15);
    }
    const r = (f.radius ?? 1.6) * (.6 + .7 * rnd(i, 113)), w = (f.speed ?? 1) * (1.2 + rnd(i, 114) * 1.4) * (rnd(i, 115) > .5 ? 1 : -1), an = rnd(i, 116) * 6.283 + a * w;
    const h = lerp(hgt[0], hgt[1] ?? hgt[0], rnd(i, 117)) + Math.sin(a * 2.1 + i) * .15;   // actor: height above its feet; point: around it
    const y = typeof f.around === "string" && A[f.around] ? A[f.around].o.position.y + h : c.y + h - (hgt[0] + (hgt[1] ?? hgt[0])) / 2;
    const p = new THREE.Vector3(c.x + Math.sin(an) * r, y, c.z + Math.cos(an) * r);
    if (src && a < bd + .4) { const u = Math.min(1, Math.max(0, (a - rnd(i, 118) * .3) / bd)); return src.clone().lerp(p, 1 - Math.pow(1 - u, 3)); }
    return p;
  };
  for (let i = 0; i < f.n; i++) {
    const p = pos(i, age), p2 = pos(i, age + .03), d = p2.clone().sub(p);
    if (i < nl && p.distanceTo(cam.position) < .7) { f.obj.setMatrixAt(i, M_.makeScale(0, 0, 0)); continue; }   // hidden as it reaches the lens
    if (d.lengthSq() < 1e-8) d.set(0, 0, 1);
    q.setFromRotationMatrix(new THREE.Matrix4().lookAt(new THREE.Vector3(), d.normalize(), new THREE.Vector3(0, 1, 0)));   // the model's head is -z
    f.obj.setMatrixAt(i, M_.compose(p, q, sv));
  }
  f.obj.instanceMatrix.needsUpdate = true;
}
// ------------------------------------------------------------------ "rings": spell rings riding a bone (spiralling down an arm):
// {"type": "rings", "on": id, "bone": "upperarm_r", "to": "hand_r", "count": 3, "spin": 2 (turns / s), "travel": "down" | "up" | 0,
//  "speed": .6 (trips / s), "r": [.22, .07] (radius at the start / end of the bone), "color", "t", "until"}
let RINGGEO = null;
function ringsFx(f) {
  const ringGeo = tb => BGU.mergeGeometries([0, 1, 2].map(i => { const g = new THREE.TorusGeometry(1, tb, 6, 40, Math.PI * 2 / 3 * .8); g.rotateZ(i * Math.PI * 2 / 3); return g; }));
  const geo = f.tube ? ringGeo(f.tube) : RINGGEO || (RINGGEO = ringGeo(.07));    // "tube": .12 = a thicker band (share of the radius)
  const g = new THREE.Group(), n = f.count || 3, ms = [];
  for (let i = 0; i < n; i++) { const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: col(f.color || 0x39ff7a).multiplyScalar(f.gain ?? 3), transparent: true,
    depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, side: THREE.DoubleSide })); m.frustumCulled = false; m.renderOrder = 5; g.add(m); ms.push(m); }
  scene.add(g); g.visible = false; return { ...f, until: f.until ?? f.t + 2, obj: g, ms, c0: col(f.color || 0x39ff7a) };
}
function drawRings(f, t) {
  const ac = A[f.on], on = !!ac && ac.o.visible && t >= f.t && t < f.until; f.obj.visible = on; if (!on) return;
  if (!ac.bones) { ac.bones = {}; ac.inner.traverse(n => { if (n.isBone) ac.bones[n.name.toLowerCase()] = n; }); }
  ac.o.updateMatrixWorld(true);
  const b0 = ac.bones[(f.bone || "upperarm_r").toLowerCase()], b1 = ac.bones[(f.to || "hand_r").toLowerCase()];
  if (!b0) { warnOnce("rings-" + f.on + f.bone, `rings on ${f.on}: no bone "${f.bone || "upperarm_r"}" - the rings are not drawn`); f.obj.visible = false; return; }
  if (f.to && !b1) warnOnce("rings-to-" + f.on + f.to, `rings on ${f.on}: no bone "${f.to}" - the rings hang 30 cm below "${f.bone}"`);
  const ov = overFx(f); for (const m of f.ms) { m.material.blending = ov ? THREE.NormalBlending : THREE.AdditiveBlending; m.material.color.copy(f.c0).multiplyScalar(ov ? 1 : (f.gain ?? 3)); }
  const A0 = _wp(b0), B0 = b1 ? _wp(b1) : A0.clone().add(new THREE.Vector3(0, -.3, 0)), ax = B0.clone().sub(A0), sc = ac.scl || 1;
  if (f.travel === "up") { const tmp = A0.clone(); A0.copy(B0); B0.copy(tmp); ax.negate(); }
  const age = t - f.t, fade = Math.min(1, age / .2, (f.until - t) / .2), r = f.r || [.22, .07], nz = ax.clone().normalize(), n = f.ms.length;
  f.ms.forEach((m, i) => {
    const u = f.travel === 0 ? (i + .5) / n : ((i / n + age * (f.speed ?? .6)) % 1 + 1) % 1, R = lerp(r[0], r[1], u) * sc;
    m.position.copy(A0).addScaledVector(ax, u); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), nz).multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), age * (f.spin ?? 2) * Math.PI * 2 + i * 2.1));
    m.scale.setScalar(R * (f.thick ?? 1)); m.material.opacity = fade * Math.pow(Math.sin(Math.PI * Math.min(1, Math.max(0, u))), .5);
  });
}
// ------------------------------------------------------------------ effects
const font = S.fx.some(f => f.type === "text3d") ? await new FontLoader().loadAsync(S.font || "assets/helvetiker_bold.typeface.json") : null;
// ------------------------------------------------------------------ in-world explainer graphics (replace floating titles):
// line (laser / trajectory), arrow (colour can change), bracket (measure + label), meter (bar filling + counting number),
// xray (actor turned translucent glowing), icon (emoji / text sprite). All sit IN the 3D scene; labels, line widths and icons
// keep a minimum size on the 9:16 frame so they stay readable at any distance.
const col = c => new THREE.Color(typeof c === "number" ? c : c || 0xffffff);
const basic = (c, o = {}) => new THREE.MeshBasicMaterial({ color: col(c), toneMapped: false, ...o });
const CYL = new THREE.CylinderGeometry(1, 1, 1, 12, 1), CONE = new THREE.ConeGeometry(1, 1, 16, 1);
function over(m, on) { m.traverse(x => { if (x.material) { x.material.depthTest = !on; x.material.depthWrite = !on; x.renderOrder = on ? 990 : 0; } }); }
function pxM(p) { return cam.position.distanceTo(p) * 2 * Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)) / H; }   // metres per pixel at p
function popK(f, t) {                                      // 0 -> 1 with a little overshoot on appear, fade on exit
  const a = Math.min(1, (t - f.t) / .25), e = 1 + 2.2 * Math.pow(a - 1, 3) + 1.2 * Math.pow(a - 1, 2);
  return Math.max(0, a >= 1 ? 1 : e) * Math.min(1, Math.max(0, (f.until - t) / .15));
}
function colorAt(f, t) {                                   // "colors": [{"t": "@word", "color": "#ff3b3b"}, ...] - eased .2 s change
  let c = col(f.color || DEFC[f.type]);
  for (const k of f.colors || []) { if (t < k.t) break; c = c.clone().lerp(col(k.color), Math.min(1, (t - k.t) / .2)); }
  return c;
}
const DEFC = { line: 0xff2e63, arrow: 0x39ff7a, bracket: 0x39ff7a, meter: 0xffd23f, xray: 0x39ff7a, icon: 0xffffff };
function bar(m, a, b, r) {                                 // stretch a unit cylinder from a to b, radius r
  const d = b.clone().sub(a), L = d.length(); m.visible = L > 1e-4; if (!m.visible) return;
  m.position.copy(a).addScaledVector(d, .5); m.quaternion.setFromUnitVectors(_Y, d.normalize()); m.scale.set(r, L, r);
}
function label(color, emoji) {                             // a camera-facing text card (canvas texture), redrawn when the text changes
  const cv = document.createElement("canvas"), tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthTest: false, depthWrite: false, toneMapped: false }));
  m.renderOrder = 999; let cur = null;
  m.userData.set = (txt, c) => {
    const key = txt + "|" + (c ? c.getHexString() : ""); if (key === cur) return; cur = key;
    const x = cv.getContext("2d"), fs = 150, font = emoji ? `${fs}px "Segoe UI Emoji","Apple Color Emoji","Noto Color Emoji",sans-serif` : `900 ${fs}px "Arial Black",Arial,sans-serif`;
    x.font = font; const w = Math.ceil(x.measureText(txt).width) + 60; cv.width = Math.min(2048, w); cv.height = 220;
    x.font = font; x.textAlign = "center"; x.textBaseline = "middle"; x.lineJoin = "round";
    if (!emoji) { x.lineWidth = 22; x.strokeStyle = "rgba(10,14,22,.82)"; x.strokeText(txt, cv.width / 2, 116); }
    x.fillStyle = c ? "#" + c.getHexString() : "#ffffff"; x.fillText(txt, cv.width / 2, 116);
    tex.dispose(); tex.image = cv; tex.needsUpdate = true; m.userData.aspect = cv.width / cv.height;
  };
  m.userData.place = (p, frac, k = 1, minM = 0) => {        // frac = card height as a share of the frame height
    const h = Math.max(minM, frac * H * pxM(p)) * k, w = h * (m.userData.aspect || 4);
    // keep the whole card inside the 9:16 frame (a label beside an actor near the edge slides in, never gets cut)
    const q = p.clone().project(cam), hw = w / (pxM(p) * W), hh = h / (pxM(p) * H);
    if (q.z < 1) { q.x = Math.max(-1 + hw + .04, Math.min(1 - hw - .04, q.x)); q.y = Math.max(-.85 + hh, Math.min(.9 - hh, q.y)); p = q.unproject(cam); }
    m.position.copy(p); m.quaternion.copy(cam.quaternion); m.scale.set(w, h, 1);
  };
  OVER.add(m); return m;
}
const GFX = {
  line(f) {                                                // {"from", "to", "color", "width", "grow": .3, "glow": true, "over": false}
    const g = new THREE.Group(), core = new THREE.Mesh(CYL, basic(0xffffff)), glow = new THREE.Mesh(CYL, basic(f.color || DEFC.line, { transparent: true, opacity: .5, blending: THREE.AdditiveBlending, depthWrite: false }));
    g.add(core, glow); scene.add(g); if (f.over) over(g, true);
    const multi = f.from && typeof f.from === "object" && !Array.isArray(f.from) && f.from.copies ? [] : null;   // one beam per crowd copy
    return { ...f, obj: g, core, glow, multi };
  },
  arrow(f) {                                               // {"from", "to", "color", "colors": [...], "width", "over": true}
    const g = new THREE.Group(), sh = new THREE.Mesh(CYL, basic(f.color || DEFC.arrow)), hd = new THREE.Mesh(CONE, sh.material);
    g.add(sh, hd); (f.over !== false ? OVER : scene).add(g); if (f.over !== false) over(g, true); return { ...f, obj: g, sh, hd };
  },
  bracket(f) {                                             // {"a", "b"} | {"actor"} (its height), "label": "180lb", "color", "colors"
    const g = new THREE.Group(), m = basic(f.color || DEFC.bracket), parts = [0, 1, 2].map(() => new THREE.Mesh(CYL, m));
    g.add(...parts); (f.over !== false ? OVER : scene).add(g); if (f.over !== false) over(g, true);
    return { ...f, obj: g, parts, lab: f.label ? label() : null };
  },
  meter(f) {                                               // {"at", "from": 0, "to": 38086, "format": "{n} ft", "height": 2.5, "fill": 1.5}
    const g = new THREE.Group(), w = f.width || .35, hgt = f.height || 2.5;
    const glass = new THREE.Mesh(new THREE.BoxGeometry(w, hgt, w), basic(0xffffff, { transparent: true, opacity: .1, depthWrite: false }));
    glass.position.y = hgt / 2;
    const edge = new THREE.LineSegments(new THREE.EdgesGeometry(glass.geometry), new THREE.LineBasicMaterial({ color: 0xffffff, toneMapped: false })); edge.position.y = hgt / 2;
    const fillM = new THREE.Mesh(new THREE.BoxGeometry(w * .82, 1, w * .82), basic(f.color || DEFC.meter));
    g.add(glass, edge, fillM); scene.add(g); return { ...f, obj: g, fillM, hgt, lab: label() };
  },
  xray(f) {                                                // {"actor", "color", "opacity": .35}: see-through glowing body, edges brightest
    const c = col(f.color || DEFC.xray), mat = new THREE.MeshStandardMaterial({ color: c.clone().multiplyScalar(.25), emissive: c, emissiveIntensity: .55,
      transparent: true, opacity: f.opacity ?? .35, depthWrite: false, side: THREE.DoubleSide });
    mat.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace("#include <emissivemap_fragment>",
      "#include <emissivemap_fragment>\n float fr = pow(1. - abs(dot(normalize(normal), normalize(vViewPosition))), 2.); totalEmissiveRadiance *= .45 + 2.2 * fr; diffuseColor.a = min(1., diffuseColor.a * (.6 + 1.8 * fr));"); };
    const meshes = []; const ids = [f.actor, ...S.actors.filter(x => x.wear && x.wear.on === f.actor).map(x => x.id)];
    for (const id of ids) A[id] && A[id].o.traverse(m => { if (m.isMesh) meshes.push([m, m.material]); });
    return { ...f, xm: mat, meshes, applied: false };
  },
  icon(f) {                                                // {"icon": "⚡" | "!?", "at": id | [x,y,z], "size": .07, "bob": true}
    return { ...f, lab: label(null, /\p{Extended_Pictographic}/u.test(f.icon || "")) };
  },
};
function fmtN(f, v) { const n = Number(v).toLocaleString("en-US", { minimumFractionDigits: f.dec || 0, maximumFractionDigits: f.dec || 0 }); return (f.format || "{n}").replace("{n}", n); }
function halfW(ac) {                                      // half the actor's width as the camera sees it (no T-pose arms)
  const r = camRight(), y = ac.o.rotation.y, sx = Math.min(ac.size.x, ac.size.y * .35);
  return (Math.abs(r.x * Math.cos(y) - r.z * Math.sin(y)) * sx + Math.abs(r.x * Math.sin(y) + r.z * Math.cos(y)) * ac.size.z) / 2;
}
function camRight() { return new THREE.Vector3().setFromMatrixColumn(cam.matrixWorld, 0); }
function drawGfx(f, t) {
  const on = t >= f.t && t < f.until;
  if (f.type === "xray") {
    if (on !== f.applied) { for (const [m, orig] of f.meshes) m.material = on ? f.xm : orig; f.applied = on; }
    if (on) f.xm.opacity = (f.opacity ?? .35) * Math.min(1, (t - f.t) / .2, (f.until - t) / .15);
    return;
  }
  if (f.obj) f.obj.visible = on; if (f.lab) f.lab.visible = on; if (!on) return;
  cam.updateMatrixWorld(); const k = popK(f, t), c = colorAt(f, t);
  if (f.type === "line") {                                // "blend": "normal" = a solid beam on a bright backdrop (additive glow -> white)
    const ov = f.blend === "normal"; f.glow.material.blending = ov ? THREE.NormalBlending : THREE.AdditiveBlending; f.glow.material.opacity = ov ? .6 : .5; }
  if (f.type === "line" && f.multi) {                     // "from": {"actor": id, "copies": true, "bone": "hand_r"}: the actor AND every
    const ps = fromCopies(f.from, t), b0 = ptAt(f.to, t), g = Math.min(1, (t - f.t) / (f.grow ?? .3));   // visible copy of its crowd fire
    while (f.multi.length < ps.length) { const cm = new THREE.Mesh(CYL, f.core.material), gm = new THREE.Mesh(CYL, f.glow.material);
      if (f.over) cm.renderOrder = gm.renderOrder = 990; f.obj.add(cm, gm); f.multi.push([cm, gm]); }
    f.core.visible = f.glow.visible = false;
    f.multi.forEach(([cm, gm], i) => { cm.visible = gm.visible = i < ps.length; if (i >= ps.length) return;
      const a = ps[i], b = a.clone().lerp(b0, g), mid = a.clone().lerp(b, .5), r = Math.max((f.width || .03) / 2, 5 * pxM(mid)) * Math.min(1, k + .3);
      bar(cm, a, b, r * .45); bar(gm, a, b, r * 2.2); });
    f.glow.material.color.copy(c); f.core.material.color.copy(c).lerp(new THREE.Color(1, 1, 1), f.blend === "normal" ? .35 : .6);
    return;
  }
  if (f.type === "line" || f.type === "arrow") {
    const a = ptAt(f.from, t), b0 = ptAt(f.to, t), g = Math.min(1, (t - f.t) / (f.grow ?? .3)), b = a.clone().lerp(b0, g);
    const mid = a.clone().lerp(b, .5), r = Math.max((f.width || (f.type === "line" ? .03 : .08)) / 2, (f.type === "line" ? 5 : 8) * pxM(mid)) * Math.min(1, k + .3);
    if (f.type === "line") { bar(f.core, a, b, r * .45); bar(f.glow, a, b, r * 2.2); f.glow.material.color.copy(c); f.core.material.color.copy(c).lerp(new THREE.Color(1, 1, 1), f.blend === "normal" ? .35 : .6); }
    else { const hl = Math.min(b.distanceTo(a) * .4, r * 7), d = b.clone().sub(a).normalize(), s0 = b.clone().addScaledVector(d, -hl);
      bar(f.sh, a, s0, r); f.hd.position.copy(s0).addScaledVector(d, hl / 2); f.hd.quaternion.setFromUnitVectors(_Y, d); f.hd.scale.set(r * 2.6, hl, r * 2.6); f.sh.material.color.copy(c); }
    return;
  }
  if (f.type === "bracket") {
    let a, b;
    if (f.actor) { const ac = A[f.actor], R = camRight().multiplyScalar(halfW(ac) + (f.gap ?? .2)), o = ac.o.position;
      a = o.clone().add(R); b = a.clone(); b.y += ac.size.y; }
    else { a = ptAt(f.a, t); b = ptAt(f.b, t); }
    const mid = a.clone().lerp(b, .5), view = cam.position.clone().sub(mid).normalize(), dir = b.clone().sub(a).normalize();
    let tk = dir.clone().cross(view); if (tk.lengthSq() < 1e-6) tk = camRight(); tk.normalize();
    const r = Math.max(.012, 3.5 * pxM(mid)), tl = Math.max(.1, 28 * pxM(mid)), g = Math.min(1, (t - f.t) / .3);
    const a1 = mid.clone().lerp(a, g), b1 = mid.clone().lerp(b, g);
    bar(f.parts[0], a1, b1, r); bar(f.parts[1], a1.clone().addScaledVector(tk, -tl / 2), a1.clone().addScaledVector(tk, tl / 2), r);
    bar(f.parts[2], b1.clone().addScaledVector(tk, -tl / 2), b1.clone().addScaledVector(tk, tl / 2), r);
    f.parts[0].material.color.copy(c);
    if (f.lab) { f.lab.userData.set(f.label, f.labelColor ? col(f.labelColor) : c);
      const sz = f.size || .07, top = a.y > b.y ? a1 : b1;   // vertical: label over its top end; flat: label above the middle
      const lp = Math.abs(dir.y) > .7 ? top.clone().add(new THREE.Vector3(0, sz * H * pxM(top) * .8, 0)) : mid.clone().add(new THREE.Vector3(0, sz * H * pxM(mid) * .9, 0));
      f.lab.userData.place(lp, sz, k); }
    return;
  }
  if (f.type === "meter") {
    let base;
    if (typeof f.at === "string" && A[f.at]) { const ac = A[f.at]; base = ac.o.position.clone().add(camRight().multiplyScalar(halfW(ac) + (f.gap ?? .45) + (f.width || .35) / 2)); base.y = 0; }
    else base = ptAt(f.at || [0, 0, 0], t);
    { const q = base.clone().project(cam), y0 = base.y;           // its spot on the frame: chosen once to stay clear of big actors,
      if (q.z < 1) {                                               // else slid into the narrow frame (beside a long animal it fell off)
        if (f.slotX !== undefined && f.at !== undefined && !Array.isArray(f.at)) q.x = f.slotX;
        else if (Math.abs(q.x) > (f.edge ?? .62)) q.x = Math.sign(q.x) * (f.edge ?? .62);
        base = q.unproject(cam); base.y = y0; } }
    f.obj.position.copy(base); f.obj.rotation.y = Math.atan2(cam.position.x - base.x, cam.position.z - base.z); f.obj.scale.setScalar(k);
    const dur = f.fill ?? Math.min(1.5, f.until - f.t - .2), u = Math.min(1, Math.max(0, (t - f.t - .15) / Math.max(.05, dur))), e = 1 - Math.pow(1 - u, 3);
    const frac = (f.max ? ((f.from || 0) + ((f.to ?? 100) - (f.from || 0)) * e) / f.max : e), hh = Math.max(.001, f.hgt * frac);
    f.fillM.scale.y = hh; f.fillM.position.y = hh / 2; f.fillM.material.color.copy(c);
    f.lab.userData.set(fmtN(f, (f.from || 0) + ((f.to ?? 100) - (f.from || 0)) * e), c);
    const top = base.clone(); top.y += hh * k; const sz = f.size || .065; top.y += sz * H * pxM(top) * .7;
    f.lab.userData.place(top, sz, k); f.lab.visible = u > .04;   // the number appears once the bar is rising (no lone "0 mph")
    return;
  }
  if (f.type === "icon") {
    f.lab.userData.set(f.icon || "!?", f.color ? col(f.color) : col(0xffffff));
    const p = typeof f.at === "string" && A[f.at] ? (() => { const ac = A[f.at], q = ac.o.position.clone(); q.y += ac.size.y + .3; return q; })() : ptAt(f.at, t);
    if (f.offset) p.add(new THREE.Vector3(...f.offset));
    if (f.bob !== false) p.y += Math.sin((t - f.t) * 5) * .04;
    f.lab.userData.place(p, f.size || .1, k);
  }
}
const FX = S.fx.map(f => {
  if (f.type === "text3d") {
    const g = new TextGeometry(f.text, { font, size: f.size || .6, depth: (f.size || .6) * .25, bevelEnabled: true, bevelSize: .015, bevelThickness: .025 }); g.center();
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: f.color || 0xffffff, roughness: .3, metalness: .1 }));
    m.renderOrder = 999;   // in the overlay pass: drawn last, over everything and never blurred by the depth of field
    OVER.add(m);
    return { ...f, obj: m };
  }
  if (f.type === "box") {
    const s = A[f.actor].size; const m = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(s.x + .2, s.y + .1, s.z + .2)),
      new THREE.LineBasicMaterial({ color: f.color || 0xff3355 })); scene.add(m); return { ...f, obj: m };
  }
  if (f.type === "ring") {                       // impact / spot marker on the ground, or "facing": a marker on a body (bullet hole)
    const m = new THREE.Mesh(new THREE.RingGeometry(.22, .3, 48), new THREE.MeshBasicMaterial({ color: f.color || 0x39ff7a, side: THREE.DoubleSide, transparent: true }));
    if (!f.facing) m.rotation.x = -Math.PI / 2; else { m.renderOrder = 5; m.material.depthTest = false; }
    scene.add(m); return { ...f, obj: m };
  }
  if (f.type === "projectile") {                 // a glowing ball / bullet / arrow (or a prop actor: "obj") flying from -> to
    const g = new THREE.Group(), R = f.radius || (f.shape === "bullet" ? .03 : .025);
    let ball, flyer = null;
    if (f.shape === "bullet") {                  // brass round, nose along +y (stylised big, like the references)
      const L = R * 3.9, prof = [[0, 0], [R * .78, 0], [R * .97, L * .12], [R, L * .16], [R, L * .36], [R * .93, L * .38], [R * .93, L * .42], [R, L * .44], [R, L * .5]];
      for (let i = 1; i <= 10; i++) { const u = i / 10, y = L * (.5 + .5 * u); prof.push([R * Math.sqrt(Math.max(0, 1 - Math.pow(u, 1.6))) * (1 - .06 * u), y]); }   // tangent ogive
      prof.push([0, L]);
      const pts = prof.map(([x, y]) => new THREE.Vector2(x, y - L / 2)).reverse();   // top-down: faces point outwards
      ball = new THREE.Mesh(new THREE.LatheGeometry(pts, 40), new THREE.MeshStandardMaterial({ color: f.color || 0xc8783f, metalness: .85, roughness: .24,
        envMap: scene.environment ? null : roomEnv(), envMapIntensity: 1.3 }));
      ball.castShadow = true;
    } else if (f.shape === "arrow") {            // shaft + steel head + 3 red/white fletches, nose along +y
      const L = f.length || .8; ball = new THREE.Group();
      const sh = new THREE.Mesh(new THREE.CylinderGeometry(.008, .008, L, 8), new THREE.MeshStandardMaterial({ color: 0x8a5a33, roughness: .8 }));
      const hd = new THREE.Mesh(new THREE.ConeGeometry(.022, .09, 4), new THREE.MeshStandardMaterial({ color: 0xc9ced6, metalness: .6, roughness: .3 })); hd.position.y = L / 2 + .04;
      ball.add(sh, hd);
      for (let i = 0; i < 3; i++) { const fl = new THREE.Mesh(new THREE.PlaneGeometry(.05, .14), new THREE.MeshStandardMaterial({ color: i ? 0xf2f2f2 : (f.color || 0xd8343a), side: THREE.DoubleSide }));
        fl.position.set(Math.sin(i * 2.094) * .025, -L / 2 + .09, Math.cos(i * 2.094) * .025); fl.rotation.y = i * 2.094; ball.add(fl); }
      ball.traverse(m => { if (m.isMesh) m.castShadow = true; });
    } else ball = new THREE.Mesh(new THREE.SphereGeometry(R, 16, 12), new THREE.MeshBasicMaterial({ color: f.color || 0xffd9a0 }));
    if (f.obj) flyer = A[f.obj].o;               // a prop actor (rock, spear, ball...) flies the path instead
    const trail = new THREE.Mesh(new THREE.CylinderGeometry(.004, R * .9, 1, 8, 1, true),
      new THREE.MeshBasicMaterial({ color: f.trail || 0xffc070, transparent: true, opacity: f.shape ? .3 : .55, blending: THREE.AdditiveBlending, depthWrite: false }));
    if (f.obj) ball.visible = false;
    g.add(ball); scene.add(g, trail); if (f.shape || f.obj) f.trail = f.trail || false;   // bullets / arrows / props: no glow trail unless asked
    return { ...f, obj: g, ball, trailM: trail, flyer, R };
  }
  if (f.type === "sparks" || f.type === "debris" || f.type === "dust") return particles(f);
  if (f.type === "stream" && f.style === "cells") {   // blood cells: biconcave red discs tumbling along the path (lit, in the scene)
    const n = f.count || 80, im = new THREE.InstancedMesh(rbcGeo(), new THREE.MeshPhysicalMaterial({ color: col(f.color || 0xb3101c), roughness: .32, clearcoat: .8,
      clearcoatRoughness: .2, sheen: .8, sheenColor: new THREE.Color(0xff7a88), sheenRoughness: .4 }), n);
    im.frustumCulled = false; scene.add(im); return { ...f, until: f.until ?? f.t + 3, obj: im, n, cells: true };
  }
  if (f.type === "stream") {                         // particles flowing along a path (mist, dashes, pulse = nerve signals)
    const n = f.style === "pulse" ? (f.streaks || 3) * 14 : (f.count || (f.style === "dashes" ? 40 : 260)), geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 3), 3)); geo.setAttribute("color", new THREE.BufferAttribute(new Float32Array(n * 3), 3));
    const pts = new THREE.Points(geo, new THREE.PointsMaterial({ size: f.width || (f.style === "pulse" ? .16 : f.style === "dashes" ? .1 : .13), map: puffTexture(), vertexColors: true,
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false, sizeAttenuation: true }));
    // overlay pass (drawn sharp): the depth of field would smear additive particles away
    pts.frustumCulled = false; (f.over === false ? scene : OVER).add(pts); return { ...f, until: f.until ?? f.t + 3, obj: pts, n, col: new THREE.Color(f.color || (f.style === "pulse" ? 0xfff2a8 : 0x8fe9ff)) };
  }
  if (f.type === "pulse") {                          // sonar / signal rings expanding from a point
    const g = new THREE.Group(), n = f.count || 4;
    for (let i = 0; i < n; i++) g.add(new THREE.Mesh(new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: f.color || 0x2fe0c8, transparent: true,
      side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false })));
    (f.over === false ? scene : OVER).add(g); return { ...f, until: f.until ?? f.t + 2, obj: g, n };
  }
  if (f.type === "section") {                        // cut an actor in half: clipping plane + flat-coloured cap (its inside faces)
    const ac = A[f.on]; if (!ac) return { ...f };
    const plane = new THREE.Plane(new THREE.Vector3(1, 0, 0), 1e6), caps = [];
    const ids = [f.on, ...S.actors.filter(x => x.wear && x.wear.on === f.on).map(x => x.id)];
    for (const i of ids) A[i] && A[i].o.traverse(m => { if (!m.isMesh || m.userData.cap || m.userData.cut === f) return; m.userData.cut = f;
      m.material = [].concat(m.material).map(mt => { const c = mt.clone(); c.clippingPlanes = [...(mt.clippingPlanes || []), plane]; c.side = THREE.FrontSide;
        if (mt.onBeforeCompile) { c.onBeforeCompile = mt.onBeforeCompile; c.customProgramCacheKey = mt.customProgramCacheKey; } return c; });
      if (m.material.length === 1) m.material = m.material[0];
      if (f.cap !== false) { const cm = new THREE.MeshBasicMaterial({ color: new THREE.Color(f.cap || "#c8323c"), side: THREE.BackSide, clippingPlanes: [plane], toneMapped: false });
        if (m.material.transparent && !m.material.depthWrite) return;   // see-through films (a fascia sheath) get no cap
        const cap = m.isSkinnedMesh ? new THREE.SkinnedMesh(m.geometry, cm) : new THREE.Mesh(m.geometry, cm);
        if (m.isSkinnedMesh) cap.bind(m.skeleton, m.bindMatrix);
        cap.userData.cap = true; cap.frustumCulled = false; cap.castShadow = false;
        if (m.isSkinnedMesh) { cap.position.copy(m.position); cap.quaternion.copy(m.quaternion); cap.scale.copy(m.scale); m.parent.add(cap); }
        else m.add(cap);                               // rides with its mesh: moving / hidden parts (torn fibres) take their cap along
        caps.push(cap); } });
    return { ...f, axis: f.plane, plane, caps, until: f.until ?? 1e9 };   // "plane" becomes the THREE.Plane: keep the axis
  }
  if (f.type === "window") { patchHoles(f.on); return { ...f, until: f.until ?? 1e9 }; }
  if (f.type === "fade") {                           // an actor (or its meshes with userData.role === "part") fades to "to"
    const ms = []; if (A[f.on]) A[f.on].o.traverse(m => { if (m.isMesh && (!f.part || m.userData.role === f.part)) ms.push(m); });
    return { ...f, ms, until: f.until ?? 1e9 };
  }
  if (f.type === "brain") {                          // a glowing brain inside the head, seen through a window that faces the lens
    const g = brainMesh(f.color); scene.add(g); g.visible = false;
    const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTexture(), color: col(f.glow || 0xff5fa0), transparent: true, depthTest: false, depthWrite: false,
      blending: THREE.AdditiveBlending, toneMapped: false })); halo.renderOrder = 50; halo.visible = false; scene.add(halo);
    const light = new THREE.PointLight(col(f.glow || 0xff5fa0), 0, .3, 2); scene.add(light);
    if (f.window !== false) patchHoles(f.on);
    return { ...f, obj: g, halo, light, until: f.until ?? 1e9 };
  }
  if (f.type === "print") return { ...f, until: f.until ?? 1e9 };
  if (f.type === "sweep" || f.type === "tint") { const r = { ...f, until: f.until ?? f.t + (f.dur ?? (f.type === "tint" ? .35 : 1.1)) };
    if (A[f.on] && A[f.on].look) A[f.on].look[f.type === "sweep" ? "sweeps" : "tints"].push(r); return r; }
  if (f.type === "jet") return jetFx(f);
  if (f.type === "explosion" || f.type === "fire") {   // fireball burst / a burning line (additive flames, then smoke)
    const g = new THREE.Group(), n = f.count || (f.type === "fire" ? 26 : 36), F = [], Sm = [];
    for (let i = 0; i < n; i++) { const hot = f.type === "fire" || i % 4 === 0;   // a few additive hot cores, the rest a solid orange-red mass
      const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: flameTexture(), transparent: true, depthWrite: false, blending: hot ? THREE.AdditiveBlending : THREE.NormalBlending, toneMapped: false, opacity: 0 }));
      m.userData.hot = hot;
      m.renderOrder = 7; g.add(m); F.push(m); }
    if (f.smoke !== false) for (let i = 0; i < (f.type === "fire" ? 10 : 18); i++) { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTexture(), color: 0x3a3634, transparent: true, depthWrite: false, opacity: 0 }));
      m.renderOrder = 6; g.add(m); Sm.push(m); }
    const L = new THREE.PointLight(0xff8a3a, 0, 14, 2); g.add(L); scene.add(g); g.visible = false;
    const deb = f.type === "explosion" && f.debris !== 0 ? particles({ type: "debris", t: f.t, at: f.at, count: f.debris || 12, dir: f.dir && Array.isArray(f.dir) ? f.dir : [0, 1, 0], color: f.debrisColor || 0x3b3430, size: (f.size || 3) / 3 }) : null;
    return { ...f, until: f.until ?? f.t + (f.type === "fire" ? 3 : 2.6), obj: g, F, Sm, L, deb };
  }
  if (f.type === "flock") return flockFx(f);
  if (f.type === "viewport") return { ...f, until: f.until ?? 1e9 };      // drawn by vpPass (a second render of the scene)
  if (f.type === "gas") {                        // a coloured cloud drifting in from one side; the frame itself takes its colour
    const g = new THREE.Group(), n = f.count || 40, P = [], c = col(f.color || 0xb9d23a);
    for (let i = 0; i < n; i++) { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTexture(), color: c, transparent: true, depthWrite: false, opacity: 0 }));
      m.renderOrder = 3; g.add(m); P.push(m); }
    scene.add(g); g.visible = false; return { ...f, until: f.until ?? f.t + 4, obj: g, P };
  }
  if (f.type === "rings") return ringsFx(f);
  if (GFX[f.type]) return GFX[f.type](Object.assign(f, { until: f.until ?? f.t + 2.5 }));
  if (f.type === "smoke" || f.type === "flash") {   // soft puffs (smoke / dust / muzzle smoke) or a bright muzzle flash + light
    const g = new THREE.Group(), n = f.type === "flash" ? 3 : (f.count || 14), rnd = (i, s) => (Math.sin(i * 12.9898 + s * 78.233) * 43758.5453) % 1;
    const tex = puffTexture();
    const puffs = [];
    for (let i = 0; i < n; i++) {
      const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: f.type === "flash" ? 0xffd27a : (f.color || 0xd8d4cc),
        transparent: true, depthWrite: false, blending: f.type === "flash" ? THREE.AdditiveBlending : THREE.NormalBlending }));
      m.userData = { dx: rnd(i, 1) - .5, dy: Math.abs(rnd(i, 2)) * .6 + .2, dz: rnd(i, 3) - .5, d: Math.abs(rnd(i, 4)) * .3 };
      g.add(m); puffs.push(m);
    }
    if (f.type === "flash") { const L = new THREE.PointLight(0xffb84d, 0, 8); g.add(L); g.userData.light = L; }
    scene.add(g); return { ...f, obj: g, puffs };
  }
  if (!["outline", "slowmo", "hole", "dent", "crack", "scorch"].includes(f.type)) warnOnce("fx-" + f.type, `unknown effect type "${f.type}" - it does nothing (typo?)`);
  return { ...f };
});
for (const id of LOOK_ACTORS) {                       // sweeps chain per material: one's "from" defaults to the look the last one left
  const U = A[id].look; if (!U) continue;
  U.sweeps.sort((p, q) => p.t - q.t);
  for (const E of U.mats) { let prev = null;
    for (const f of U.sweeps) { if (f.part && !E.names.some(n => n.includes(f.part.toLowerCase()))) continue;
      const L1 = lookOf(f.to), L0 = f.from !== undefined ? lookOf(f.from) : prev ? prev.L1 : lookOf(null); prev = { f, L0, L1 }; E.L.push(prev); } }
  for (const f of U.sweeps) if (f.part && !U.mats.some(E => E.names.some(n => n.includes(f.part.toLowerCase()))))
    warnOnce("sweep-part-" + id + f.part, `sweep on ${id}: no mesh / material named like "${f.part}" - it does nothing (names: ${[...new Set(U.mats.flatMap(E => E.names))].filter(Boolean).slice(0, 12).join(", ")})`);
  for (const c of A[id].freezes) if (c.tint) U.tints.push({ t: c.t0, until: c.until ?? c.t0 + (c.dur || 1), color: c.tint, amount: c.tintAmount ?? .35, hold: true, ph: c.ph });
}
// ------------------------------------------------------------------ contact particles: sparks / debris / dust (scene time: slow-mo slows them)
function rnd(i, s) { const x = Math.sin(i * 12.9898 + s * 78.233) * 43758.5453; return x - Math.floor(x); }
function particles(f) {
  const n = f.count || { sparks: 110, debris: 22, dust: 16 }[f.type], g = new THREE.Group(); scene.add(g);
  const sz = f.size || 1, up = new THREE.Vector3(...(f.dir || [0, 1, 0])).normalize(), P = [];
  const side = new THREE.Vector3(1, 0, 0); if (Math.abs(up.x) > .9) side.set(0, 0, 1);
  const b1 = side.clone().cross(up).normalize(), b2 = up.clone().cross(b1);
  for (let i = 0; i < n; i++) {
    const cone = f.cone ?? (f.type === "dust" ? 1.5 : 1.1), th = rnd(i, 1) * Math.PI * 2, ph = Math.acos(1 - rnd(i, 2) * (1 - Math.cos(cone)));
    const d = up.clone().multiplyScalar(Math.cos(ph)).addScaledVector(b1, Math.sin(ph) * Math.cos(th)).addScaledVector(b2, Math.sin(ph) * Math.sin(th));
    const sp = (f.speed || 1) * (f.type === "sparks" ? 2 + rnd(i, 3) * 6 : f.type === "debris" ? 1.2 + rnd(i, 3) * 3.8 : .6 + rnd(i, 3) * .8);
    P.push({ v: d.multiplyScalar(sp), life: f.type === "sparks" ? .25 + rnd(i, 4) * .55 : f.type === "dust" ? (f.life || 1.8) * (.7 + rnd(i, 4) * .3) : 9,
      s: f.type === "debris" ? (.012 + rnd(i, 5) * .038) * sz : sz, spin: new THREE.Vector3(rnd(i, 6) - .5, rnd(i, 7) - .5, rnd(i, 8) - .5).multiplyScalar(18), th });
  }
  let mesh;
  if (f.type === "sparks") {
    mesh = new THREE.InstancedMesh(new THREE.CylinderGeometry(.5, .5, 1, 5, 1), new THREE.MeshBasicMaterial({ color: f.color || 0xffc23a,
      transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false }), n);
    const glow = new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTexture(), color: f.color || 0xffb02e, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, toneMapped: false }));
    const L = new THREE.PointLight(0xffb84d, 0, 6); g.add(glow, L); g.userData = { glow, L };
  } else if (f.type === "debris") {
    mesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 0), new THREE.MeshStandardMaterial({ color: f.color || 0x7a6a58, roughness: .9, flatShading: true }), n);
    mesh.castShadow = true;
  } else {
    mesh = new THREE.Group();
    for (let i = 0; i < n; i++) mesh.add(new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTexture(), color: f.color || 0xcdb89a, transparent: true, depthWrite: false })));
  }
  mesh.frustumCulled = false; g.add(mesh);
  return { ...f, obj: g, parts: P, pmesh: mesh, until: f.until ?? f.t + (f.type === "debris" ? 3 : f.type === "dust" ? (f.life || 1.8) + .2 : 1.2) };
}
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _s = new THREE.Vector3(), _p = new THREE.Vector3(), _Y = new THREE.Vector3(0, 1, 0);
function drawParticles(f, t) {
  const age = sceneTime(t) - sceneTime(f.t), life = sceneTime(f.until) - sceneTime(f.t);
  f.obj.position.copy(f.p0 || ptAt(f.at, t));
  if (f.type === "sparks") {
    const G = -9.8 * (f.gravity ?? .5);
    f.parts.forEach((q, i) => {
      const a = age, k = a / q.life;
      if (k >= 1) { f.pmesh.setMatrixAt(i, _m.makeScale(0, 0, 0)); return; }
      _p.copy(q.v).multiplyScalar(a); _p.y += .5 * G * a * a;
      const vel = q.v.clone(); vel.y += G * a; const sp = vel.length();
      _q.setFromUnitVectors(_Y, vel.normalize()); const w = .006 * q.s * (1 - k * .6);
      _s.set(w, Math.max(.015, sp * .022) * q.s * (1 - k * .7), w); f.pmesh.setMatrixAt(i, _m.compose(_p, _q, _s));
    });
    f.pmesh.instanceMatrix.needsUpdate = true;
    const gk = Math.max(0, 1 - age / .18); f.obj.userData.glow.scale.setScalar(.6 * (f.size || 1) * (.5 + gk)); f.obj.userData.glow.material.opacity = gk;
    f.obj.userData.L.intensity = gk * 12;
  } else if (f.type === "debris") {
    const G = -9.8, dt = 1 / 120, fade = Math.min(1, Math.max(0, (life - age) / .4));
    f.parts.forEach((q, i) => {
      const p = new THREE.Vector3(), v = q.v.clone(); let y0 = f.obj.position.y, rest = false;
      for (let x = 0; x < age && !rest; x += dt) {        // fixed steps from the start: the same frame for the same time, any order
        v.y += G * dt; p.addScaledVector(v, dt);
        if (y0 + p.y < q.s) { p.y = q.s - y0; if (Math.abs(v.y) < .6) { v.set(0, 0, 0); rest = true; } else { v.y = -v.y * .35; v.x *= .6; v.z *= .6; } }
      }
      _q.setFromEuler(new THREE.Euler(q.spin.x * Math.min(age, .9), q.spin.y * Math.min(age, .9), q.spin.z * Math.min(age, .9)));
      _s.setScalar(q.s * fade); f.pmesh.setMatrixAt(i, _m.compose(p, _q, _s));
    });
    f.pmesh.instanceMatrix.needsUpdate = true;
  } else {
    const R = f.spread || 1.2;
    f.pmesh.children.forEach((m, i) => {
      const q = f.parts[i], k = Math.min(1, age / q.life), r = R * (1 - Math.exp(-age * 2.5)) * (.6 + rnd(i, 9) * .5);
      m.position.set(Math.cos(q.th) * r, .12 + age * .22 * (.5 + rnd(i, 10)), Math.sin(q.th) * r);
      const s2 = (.25 + age * .9) * (f.size || 1); m.scale.set(s2, s2, 1);
      m.material.opacity = (1 - k) * Math.min(1, age * 8) * (f.opacity || .45);
    });
  }
}
// a point in the world: [x, y, z] | "<actor id>" (its middle) | {"actor": id, "y": 1.2, "offset": [x, y, z]}
function ptAt(v, t) {
  if (!v) return new THREE.Vector3();
  if (Array.isArray(v)) return new THREE.Vector3(...v);
  const id = typeof v === "string" ? v : v.actor, a = A[id];
  if (!a) return new THREE.Vector3(...(v.pos || [0, 0, 0]));
  const o = (typeof v === "object" && v.offset) || [0, 0, 0], y = typeof v === "object" && v.y !== undefined ? v.y : a.size.y * .55 * (a.scl || 1);
  if (typeof v === "object" && v.bone) {             // {"actor", "bone": "lowerarm_l", "to": "hand_l", "k": .5, "offset"}: rides the pose
    if (!a.bones) { a.bones = {}; a.inner.traverse(n => { if (n.isBone) a.bones[n.name.toLowerCase()] = n; }); }
    const b0 = a.bones[v.bone.toLowerCase()], b1 = v.to ? a.bones[v.to.toLowerCase()] : null;
    if (b0) { a.o.updateMatrixWorld(true); const p = _wp(b0); if (b1) p.lerp(_wp(b1), v.k ?? .5); return p.add(new THREE.Vector3(...o)); }
  }
  return new THREE.Vector3(a.o.position.x + o[0], a.o.position.y + y + o[1], a.o.position.z + o[2]);
}
// the points a beam leaves from: the actor ("leader": false = not it) + every visible copy of its crowd, at "bone" or "y" (+ "offset")
function fromCopies(v, t) {
  const L = A[v.actor]; if (!L) return [];
  const out = [], bone = v.bone ? v.bone.toLowerCase() : null, off = new THREE.Vector3(...(v.offset || [0, 0, 0]));
  if (L.o.visible && v.leader !== false) out.push(ptAt({ ...v, copies: undefined }, t));
  for (const cr of CROWDS) if (cr.L === L) for (const m of cr.M) { if (!m.o.visible) continue;
    let p = null; if (bone) { if (!m.bmap) { m.bmap = {}; for (const b of m.bones) m.bmap[b.name.toLowerCase()] = b; } const bn = m.bmap[bone]; if (bn) { m.o.updateMatrixWorld(true); p = _wp(bn); } }
    if (!p) p = m.o.position.clone().setY(m.o.position.y + (v.y !== undefined ? v.y : L.size.y * .55) * m.sc);
    out.push(p.add(off)); }
  return out;
}
// where a projectile is at video time t: {p, dir, k} (k = 0..1 of the flight); "scene": true = it runs in scene time (slow-mo)
function projState(f, t, kMax = 1) {
  const st = f.scene ? sceneTime : (x => x), k = Math.max(0, Math.min(kMax, (st(t) - st(f.t)) / Math.max(1e-4, st(f.until) - st(f.t))));
  const a = f.a0 || ptAt(f.from, t), b = f.b0 || ptAt(f.to, t), h = f.arc || 0;
  const at = k2 => a.clone().lerp(b, k2).setY(lerp(a.y, b.y, k2) + 4 * h * k2 * (1 - k2));
  const p = at(k), q = at(Math.min(1, k + .01)), q0 = at(Math.max(0, k - .01));
  const dir = q.clone().sub(q0); if (dir.lengthSq() < 1e-10) dir.copy(b).sub(a); dir.normalize();
  return { p, dir, k, a, b };
}
const PROJ = id => FX.find(f => f.type === "projectile" && f.id === id);
function roomEnv() {                                  // reflections for metal in worlds without an HDRI (flat colour skies)
  if (!roomEnv.t) roomEnv.t = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), .04).texture; return roomEnv.t;
}
function puffTexture() {
  if (puffTexture.t) return puffTexture.t;
  const c = document.createElement("canvas"); c.width = c.height = 128; const x = c.getContext("2d");
  const gr = x.createRadialGradient(64, 64, 4, 64, 64, 62); gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(.45, "rgba(255,255,255,.55)"); gr.addColorStop(1, "rgba(255,255,255,0)");
  x.fillStyle = gr; x.fillRect(0, 0, 128, 128); puffTexture.t = new THREE.CanvasTexture(c); return puffTexture.t;
}
// props held in a hand: actor "attach": {"to": "<actor id>", "bone": "hand_r", "offset": [x,y,z], "rot": [deg x,y,z]}
for (const f of FX) {          // actor-anchored start points are taken once, where the actor stands when the effect starts
  PHASE = f.ph || 1;
  const fix = v => { const id = typeof v === "string" ? v : v && v.actor; if (!A[id]) return null; poseActor(id, sceneTime(f.t)); return ptAt(v, f.t); };
  if (f.parts && f.at && !Array.isArray(f.at)) f.p0 = fix(f.at);
  if (f.type === "projectile" && !f.track) { if (f.from && !Array.isArray(f.from)) f.a0 = fix(f.from);
    if (f.to && !Array.isArray(f.to)) { const id = typeof f.to === "string" ? f.to : f.to.actor; poseActor(id, sceneTime(f.until)); f.b0 = ptAt(f.to, f.until); } }
}
// ------------------------------------------------------------------ damage that stays: hole / dent / crack / scorch decals
// projected onto the hit actor's surface at the contact point (raycast from "from" - the shooter / projectile start - or
// from the camera of that moment), parented to the actor so they move with it. Textures are drawn in code.
const DECAL_TEX = {};
function decalTex(kind) {
  if (DECAL_TEX[kind]) return DECAL_TEX[kind];
  const c = document.createElement("canvas"); c.width = c.height = 256; const x = c.getContext("2d"), C = 128;
  const R = (i, k) => rnd(i * 7 + k, kind.length);
  if (kind === "hole") {
    let g = x.createRadialGradient(C, C, 10, C, C, 124); g.addColorStop(0, "rgba(20,14,10,.9)"); g.addColorStop(.35, "rgba(35,25,18,.55)"); g.addColorStop(1, "rgba(30,22,16,0)");
    x.fillStyle = g; x.fillRect(0, 0, 256, 256);                                       // soot ring
    x.fillStyle = "rgba(205,205,200,.95)"; x.beginPath();                              // torn bright metal lip, petals bent outwards
    for (let i = 0; i <= 14; i++) { const a = i / 14 * Math.PI * 2, r = 40 + R(i, 1) * 22; x.lineTo(C + Math.cos(a) * r, C + Math.sin(a) * r); } x.fill();
    x.fillStyle = "rgba(110,105,100,1)"; x.beginPath();
    for (let i = 0; i <= 14; i++) { const a = i / 14 * Math.PI * 2, r = 33 + R(i, 2) * 10; x.lineTo(C + Math.cos(a) * r, C + Math.sin(a) * r); } x.fill();
    g = x.createRadialGradient(C, C, 2, C, C, 30); g.addColorStop(0, "#000"); g.addColorStop(.8, "#050403"); g.addColorStop(1, "#2a2420");
    x.fillStyle = g; x.beginPath(); x.arc(C, C, 29, 0, Math.PI * 2); x.fill();
  } else if (kind === "dent:metal") {                                                 // a dent in plate armour: the hollow's upper rim in
    let g = x.createRadialGradient(C, C - 26, 6, C, C - 8, 104);                        // shadow, its lower rim catching the light, no outline
    g.addColorStop(0, "rgba(10,8,7,.9)"); g.addColorStop(.5, "rgba(10,8,7,.55)"); g.addColorStop(.85, "rgba(10,8,7,.15)"); g.addColorStop(1, "rgba(10,8,7,0)");
    x.fillStyle = g; x.beginPath(); x.ellipse(C, C, 112, 96, 0, 0, Math.PI * 2); x.fill();
    g = x.createRadialGradient(C + 6, C + 52, 3, C + 6, C + 50, 46); g.addColorStop(0, "rgba(255,250,240,.38)"); g.addColorStop(1, "rgba(255,250,240,0)");
    x.fillStyle = g; x.beginPath(); x.ellipse(C + 6, C + 50, 60, 24, 0, 0, Math.PI * 2); x.fill();
    x.strokeStyle = "rgba(10,8,7,.35)"; x.lineWidth = 3; x.lineCap = "round";
    for (let i = 0; i < 4; i++) { const a = -2.4 + i * .5 + R(i, 3) * .3, r0 = 34 + R(i, 4) * 10; x.beginPath(); x.arc(C, C, r0, a, a + .5 + R(i, 5) * .4); x.stroke(); }
  } else if (kind === "dent") {
    let g = x.createRadialGradient(C - 14, C - 14, 4, C, C, 118);                     // hollow: shadow on the light side, glint on the far rim
    g.addColorStop(0, "rgba(0,0,0,.7)"); g.addColorStop(.5, "rgba(0,0,0,.38)"); g.addColorStop(.78, "rgba(0,0,0,.08)"); g.addColorStop(.86, "rgba(255,255,255,.12)"); g.addColorStop(1, "rgba(255,255,255,0)");
    x.fillStyle = g; x.beginPath(); x.arc(C, C, 118, 0, Math.PI * 2); x.fill();
    x.strokeStyle = "rgba(0,0,0,.25)"; x.lineWidth = 2;
    for (let i = 0; i < 9; i++) { const a = R(i, 3) * Math.PI * 2, r0 = 30, r1 = 70 + R(i, 4) * 40; x.beginPath(); x.moveTo(C + Math.cos(a) * r0, C + Math.sin(a) * r0); x.lineTo(C + Math.cos(a) * r1, C + Math.sin(a) * r1); x.stroke(); }
  } else if (kind === "crack") {
    x.strokeStyle = "rgba(12,10,8,.95)"; x.lineCap = "round";
    const br = (px, py, a, len, w, d) => { if (d > 4 || len < 6) return; let qx = px, qy = py;
      for (let k = 0; k < 4; k++) { const nx = qx + Math.cos(a) * len / 4, ny = qy + Math.sin(a) * len / 4; x.lineWidth = w; x.beginPath(); x.moveTo(qx, qy); x.lineTo(nx, ny); x.stroke(); qx = nx; qy = ny; a += (R(d * 11 + k, 5) - .5) * .8; }
      br(qx, qy, a + .5, len * .6, w * .7, d + 1); if (R(d, 6) > .4) br(qx, qy, a - .6, len * .5, w * .6, d + 1); };
    for (let i = 0; i < 6; i++) br(C, C, i / 6 * Math.PI * 2 + R(i, 7), 70 + R(i, 8) * 40, 5, 0);
    x.fillStyle = "rgba(10,8,6,.9)"; x.beginPath(); x.arc(C, C, 9, 0, Math.PI * 2); x.fill();
  } else {                                                                              // scorch
    const g = x.createRadialGradient(C, C, 6, C, C, 124); g.addColorStop(0, "rgba(8,6,4,.92)"); g.addColorStop(.45, "rgba(30,18,10,.6)"); g.addColorStop(1, "rgba(40,25,15,0)");
    x.fillStyle = g; x.fillRect(0, 0, 256, 256);
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return (DECAL_TEX[kind] = t);
}
const DECAL_SIZE = { hole: .13, dent: .26, crack: .45, scorch: .5 };
async function printTex(f) {                           // the member's channel name (text) or logo (png) as a transparent texture
  if (f.img) { const t = await texL.loadAsync(f.img); t.colorSpace = THREE.SRGBColorSpace; f.aspect = t.image.width / t.image.height; return t; }
  const c = document.createElement("canvas"); c.width = 1024; c.height = 256; const x = c.getContext("2d");
  let fs = 170; x.font = `900 ${fs}px "Arial Black",Arial,sans-serif`; while (x.measureText(f.text).width > 980 && fs > 20) { fs *= .92; x.font = `900 ${fs}px "Arial Black",Arial,sans-serif`; }
  x.textAlign = "center"; x.textBaseline = "middle"; x.lineJoin = "round"; x.lineWidth = 18; x.strokeStyle = f.outline || "rgba(15,18,24,.85)";
  x.strokeText(f.text, 512, 132); x.fillStyle = f.color || "#ffffff"; x.fillText(f.text, 512, 132);
  f.aspect = 4; const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function buildPrint(f) {
  const ac = A[f.on]; if (!ac) return; poseActor(f.on, sceneTime(f.t)); ac.o.updateMatrixWorld(true);
  if (!ac.bones) { ac.bones = {}; ac.inner.traverse(n => { if (n.isBone) ac.bones[n.name.toLowerCase()] = n; }); }
  const fy = ac.o.rotation.y, fw = new THREE.Vector3(Math.sin(fy), 0, Math.cos(fy)), back = f.part === "back";
  const anchor = Array.isArray(f.part) ? new THREE.Vector3(...f.part) : ac.bones.spine_03 ? _wp(ac.bones.spine_03).add(new THREE.Vector3(0, -.04, 0))
    : ac.o.position.clone().add(new THREE.Vector3(0, ac.size.y * (f.part === "low" ? .3 : .55), 0));
  const dir = back ? fw.clone() : fw.clone().negate(), meshes = [];
  const ids = [f.on, ...S.actors.filter(x => x.wear && x.wear.on === f.on).map(x => x.id)];   // print on the shirt when it wears one
  for (const i of ids) A[i] && A[i].o.traverse(m => { if (m.isMesh && m.visible && !m.userData.cap) { if (m.isSkinnedMesh) { m.computeBoundingBox(); m.computeBoundingSphere(); } meshes.push(m); } });
  const rc = new THREE.Raycaster(anchor.clone().addScaledVector(dir, -1.5), dir), h = rc.intersectObjects(meshes, false)[0];
  const at = h ? h.point : anchor.clone().addScaledVector(dir, -Math.max(ac.size.z, .25) * .5), sz = f.size || .32;
  const mat = new THREE.MeshStandardMaterial({ transparent: true, depthWrite: false, roughness: .8, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
  printTex(f).then(t => { mat.map = t; mat.needsUpdate = true; const asp = f.aspect || 4; q.scale.set(1, 1 / asp, 1); });
  const q = new THREE.Mesh(new THREE.PlaneGeometry(sz, sz), mat); q.position.copy(at).addScaledVector(dir, -.012);
  q.lookAt(at.clone().addScaledVector(dir, -1)); q.renderOrder = 2; q.visible = false;
  let bone = ac.bones.spine_03 || null; if (!bone) { let bd = 1e9; ac.inner.traverse(x => { if (x.isBone) { const d = _wp(x).distanceTo(at); if (d < bd) { bd = d; bone = x; } } }); }
  const par = bone || ac.o; par.updateMatrixWorld(true); q.applyMatrix4(par.matrixWorld.clone().invert()); par.add(q); f.mesh = q;
}
function buildDecal(f) {
  const ac = A[f.on]; if (!ac) return;
  poseActor(f.on, sceneTime(f.t)); ac.o.updateMatrixWorld(true); ac.inner.traverse(m => { if (m.isSkinnedMesh) m.skeleton.update(); });
  const P = f.at ? ptAt(f.at, f.t) : ptAt(f.on, f.t);
  let src = f.from ? ptAt(f.from, f.t) : (drawCam(f.t), cam.position.clone());
  const dir = P.clone().sub(src); dir.y *= f.from ? 1 : .3; dir.normalize();
  const meshes = []; ac.inner.traverse(m => { if (m.isMesh && m.visible) meshes.push(m); });
  const rc = new THREE.Raycaster(), far = Math.max(ac.size.x, ac.size.y, ac.size.z) * 2 + 2;
  if (f.exit) rc.set(P.clone().addScaledVector(dir, far), dir.clone().negate()); else rc.set(P.clone().addScaledVector(dir, -far), dir);
  for (const m of meshes) { if (m.isSkinnedMesh) { m.computeBoundingBox(); m.computeBoundingSphere(); } }   // posed bounds, not the bind pose
  let h = rc.intersectObjects(meshes, false)[0];
  if (!h) {                                            // covered (a stuck arrow, a strap) or a thin gap: the nearest surface facing the shot
    let best = null; const v = new THREE.Vector3(), nv = new THREE.Vector3();
    for (const m of meshes) { const pa = m.geometry.attributes.position, na = m.geometry.attributes.normal; if (!pa) continue;
      const step = Math.max(1, Math.floor(pa.count / 6000));
      for (let i = 0; i < pa.count; i += step) { m.getVertexPosition(i, v); m.localToWorld(v);
        if (na) { nv.fromBufferAttribute(na, i).transformDirection(m.matrixWorld); if (nv.dot(rc.ray.direction) > -.2) continue; }
        const d = v.distanceTo(P); if (!best || d < best.d) best = { d, point: v.clone(), object: m, face: { normal: na ? nv.clone().transformDirection(m.matrixWorld.clone().invert()) : null } }; } }
    if (!best) { console.warn("[threed] decal: no surface of " + f.on + " near that spot"); return; }
    h = best; if (!h.face.normal) h.face = null;
  }
  const n = h.face ? h.face.normal.clone().transformDirection(h.object.matrixWorld) : dir.clone().negate();
  if (n.dot(rc.ray.direction) > 0) n.negate();
  const o = new THREE.Object3D(); o.position.copy(h.point); o.lookAt(h.point.clone().add(n)); o.rotateZ(rnd(f.t * 13, 3) * Math.PI * 2);
  const sz = (f.size || DECAL_SIZE[f.type]), geo = new DecalGeometry(h.object, h.point, o.rotation, new THREE.Vector3(sz, sz, Math.max(.08, sz * .8)));
  const mat = new THREE.MeshStandardMaterial({ map: decalTex(f.type + (f.style ? ":" + f.style : "")), transparent: true, depthWrite: false, roughness: .85,
    polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
  if (geo.attributes.position.count) { geo.applyMatrix4(ac.o.matrixWorld.clone().invert()); const m = new THREE.Mesh(geo, mat); m.renderOrder = 2; m.visible = false; ac.o.add(m);
    m.userData.ctr = ac.o.worldToLocal(h.point.clone()); f.mesh = m; return; }
  // skinned rigs whose bind pose differs from the posed body (retargeted characters) project to nothing: a small oriented quad
  // on the hit point instead, parented to the nearest bone so it rides with the body
  const q = new THREE.Mesh(new THREE.PlaneGeometry(sz, sz), mat); q.position.copy(h.point).addScaledVector(n, .004);
  q.quaternion.copy(o.quaternion); q.renderOrder = 2; q.visible = false;
  let bone = null, bd = 1e9; ac.inner.traverse(x => { if (x.isBone) { const d = x.getWorldPosition(new THREE.Vector3()).distanceTo(h.point); if (d < bd) { bd = d; bone = x; } } });
  const par = bone || ac.o; par.updateMatrixWorld(true); q.applyMatrix4(par.matrixWorld.clone().invert()); par.add(q); f.mesh = q;
}
// held props. "rot" (degrees, in the bone's own axes) or, simpler, "point": "aim" | "up" | "down" | "shield": the prop's longest
// side is turned to point forward / up / down (shield: flat side facing forward) in the character's FIRST animation pose, then
// it follows the hand. "flip": true turns it end for end; "grip": -0.5..0.5 = where along its length the hand holds it.
const POINT = { aim: [[0, 0, 1], [1, 0, 0]], up: [[0, 1, 0], [1, 0, 0]], down: [[0, -1, 0], [1, 0, 0]], shield: [[0, 1, 0], [0, 0, 1]] };
const ATT = S.actors.filter(a => a.attach).map(a => {
  const at = a.attach, body = A[at.to]; let bone = null, span = null, rigged = false, lo = null; const bn_ = (at.bone || "hand_r").toLowerCase();
  body.inner.traverse(n => { if (n.isBone) rigged = true; if (n.name === (at.bone || "hand_r")) bone = n; else if (n.isBone && n.name.toLowerCase() === bn_) lo = n; if (at.span && n.name === at.span) span = n; });
  bone = bone || lo;                                   // "head" finds "Head" (rigs differ in case)
  if (!bone && rigged) warnOnce("att-" + a.id, `attach ${a.id}: ${at.to} has no bone "${at.bone || "hand_r"}" - the prop stays where it is`);
  // "attach" onto a prop with no skeleton (a fan under a car, a rider on a cart): a rigid child that follows its place AND turn
  if (!bone && !rigged) return { rigid: true, id: a.id, o: A[a.id].o, body, off: new THREE.Vector3(...(at.offset || [0, 0, 0])),
    rot: new THREE.Quaternion().setFromEuler(new THREE.Euler(...(at.rot || [0, 0, 0]).map(d => d * Math.PI / 180), "YXZ")) };
  const r = { span, spanK: at.k ?? .5, fwd: at.fwd || 0, id: a.id, isBow: a.model === "proc:bow", isSign: String(a.model).startsWith("proc:sign"), o: A[a.id].o, bone, body, off: new THREE.Vector3(...(at.offset || [0, 0, 0])), grip: 0, long: new THREE.Vector3(),
    rot: new THREE.Quaternion().setFromEuler(new THREE.Euler(...(at.rot || [0, 0, 0]).map(d => d * Math.PI / 180))) };
  // "frame": "body" = "offset" (m) and "rot" (degrees, YXZ) are in the HOLDER's own axes (x = its left, y = up, z = forward) as it
  // stands in its first animation, then the prop rides the bone from there (wings on the upper back, horns on a helmet) - no
  // guessing a downloaded rig's bone axes
  if (at.frame === "body" && bone) {
    const first = at.pose ? { clip: at.pose } : body.acts[0];
    if (first && CLIPS[first.clip]) { const act = body.mixer.clipAction(body.rt ? rtClip(body.rt, first.clip) : CLIPS[first.clip]); act.reset().play(); body.mixer.setTime(0); }
    body.o.updateMatrixWorld(true);
    const rel0 = body.o.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(bone.getWorldQuaternion(new THREE.Quaternion())), inv = rel0.clone().invert();
    r.rot = inv.clone().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(...(at.rot || [0, 0, 0]).map(d => d * Math.PI / 180), "YXZ")));
    r.off.applyQuaternion(inv); body.mixer.stopAllAction();
  }
  if (at.point && POINT[at.point] && bone) {
    const sz = A[a.id].size.toArray(), li = sz.indexOf(Math.max(...sz)), ti = [0, 1, 2].filter(i => i !== li).reduce((x, y) => sz[x] < sz[y] ? x : y);
    const ax = i => new THREE.Vector3(...[0, 1, 2].map(k => +(k === i)));
    const Lv = ax(li), Tv = ax(ti), [Ld, Td] = POINT[at.point].map(v => new THREE.Vector3(...v));
    if (at.flip) Ld.negate();
    const basis = (x, y) => new THREE.Matrix4().makeBasis(x, y, x.clone().cross(y));
    const D = new THREE.Quaternion().setFromRotationMatrix(basis(Ld, Td).multiply(basis(Lv, Tv).transpose()));
    const first = at.pose ? { clip: at.pose } : body.acts[0];  // pose the holder like its first animation (or "pose": "<clip>")
    if (first && CLIPS[first.clip]) { const act = body.mixer.clipAction(body.rt ? rtClip(body.rt, first.clip) : CLIPS[first.clip]); act.reset().play(); body.mixer.setTime(0); }
    body.o.updateMatrixWorld(true);
    const rel0 = body.o.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(bone.getWorldQuaternion(new THREE.Quaternion()));
    r.rot = rel0.invert().multiply(D); body.mixer.stopAllAction();
    r.grip = at.grip || 0; r.long = Lv.multiplyScalar(sz[li]);
    A[a.id].inner.position.sub(new THREE.Box3().setFromObject(A[a.id].inner).getCenter(new THREE.Vector3()).sub(A[a.id].o.position));  // hold it by its middle
  }
  return r;
});
// worn items: follow a bone RELATIVE to its rest pose (the item is modelled around the body at rest), e.g. hair on "Head"
const WEAR = S.actors.filter(a => a.wear && !A[a.id].skinned).map(a => {
  const body = A[a.wear.on], bn = a.wear.bone || "Head"; let bone = null, lo = null, any = null;   // "Head" / "head" (UE rigs)
  body.inner.traverse(n => { if (n.isBone && n.name === bn) bone = n; else if (n.isBone && n.name.toLowerCase() === bn.toLowerCase()) lo = n; else if (n.name === bn) any = n; });
  bone = bone || lo || any;                          // a BONE first
  body.o.updateMatrixWorld(true);
  const rel = () => new THREE.Matrix4().copy(body.o.matrixWorld).invert().multiply(bone.matrixWorld);
  // hair / hats are modelled on the body's BIND pose (the skin's inverse bind matrices), which can differ from the node rest
  // pose and from any animation: measure where the bone sits in that bind pose (else the hair floated above a moving head)
  let restInv = null, sk = null; body.inner.traverse(m => { if (!sk && m.isSkinnedMesh && m.skeleton.bones.includes(bone)) sk = m; });
  if (bone && sk) { const k = sk.skeleton.bones.indexOf(bone);
    const bw = new THREE.Matrix4().copy(sk.matrixWorld).multiply(sk.bindMatrix.clone().invert()).multiply(sk.skeleton.boneInverses[k].clone().invert());
    restInv = new THREE.Matrix4().copy(body.o.matrixWorld).invert().multiply(bw).invert(); }
  else if (bone) restInv = rel().invert();
  return { o: A[a.id].o, body, bone, restInv, rel };
});
function drawAttach() {
  for (const w of WEAR) {
    if (!w.bone) continue;
    w.body.o.updateMatrixWorld(true);
    w.o.matrix.copy(w.rel().multiply(w.restInv)); w.o.matrixWorldNeedsUpdate = true;
  }
  for (const at of ATT) {
    if (at.rigid) { at.body.o.updateMatrixWorld(true); at.o.position.copy(at.off).multiplyScalar(at.body.scl || 1).applyMatrix4(at.body.o.matrixWorld);
      at.o.quaternion.copy(at.body.o.quaternion).multiply(at.rot); at.o.visible = at.o.visible && at.body.o.visible; continue; }
    if (!at.bone) continue;
    if (at.isSign && at.body.bow && at.body.bow.board) {   // a sign held up with both hands: facing forward, upright
      const bd = at.body.bow.board; at.o.position.copy(bd.p); at.o.rotation.set(0, Math.atan2(bd.f.x, bd.f.z), 0);
      at.o.position.y -= A[at.id].size.y / 2; continue; }
    const g = at.isBow ? A[at.id].inner : null;
    if (g && at.body.bow) {                            // bow: -x of the model toward the target, y up, at the bow hand
      const st = at.body.bow, f = new THREE.Vector3(Math.sin(st.aim), 0, Math.cos(st.aim)), y = new THREE.Vector3(0, 1, 0);
      const x = f.clone().negate(), z = x.clone().cross(y);
      at.o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, y, z)); at.o.position.copy(_wp(at.bone)); at.o.updateMatrixWorld(true);
      const nockW = st.nock, grp = g;
      const nock = nockW ? grp.worldToLocal(nockW.clone()) : new THREE.Vector3(.02, 0, 0);
      bowString(grp, nockW ? new THREE.Vector3(Math.max(.02, nock.x), 0, 0) : nock);
      const nk = grp.children.find(c => c.userData.role === "nocked"); if (nk) nk.visible = !!nockW && st.k > .05;
      continue;
    }
    if (at.span) {                                     // "span": "lowerarm_l" = lies along the bone to that bone, centred at "k"
      const p0 = _wp(at.bone), p1 = _wp(at.span), d = p1.clone().sub(p0), q = new THREE.Quaternion().setFromUnitVectors(_Y, d.clone().normalize());
      const fy = at.body.o.rotation.y; p0.addScaledVector(new THREE.Vector3(Math.sin(fy), 0, Math.cos(fy)), at.fwd * at.body.size.y / 1.8);
      at.o.quaternion.copy(q); at.o.position.copy(p0.addScaledVector(d, at.spanK)).sub(new THREE.Vector3(0, A[at.id].size.y / 2, 0).applyQuaternion(q)); continue; }
    if (g) { const grp = g; bowString(grp, new THREE.Vector3(.02, 0, 0)); const nk = grp.children.find(c => c.userData.role === "nocked"); if (nk) nk.visible = false; }
    if (at.body.def.set && !at.body.o.visible) at.o.visible = false;
    const hs = at.body.scl || 1; if (at.o.scale.x !== hs) at.o.scale.setScalar(hs);     // a growing holder: its props grow with it
    placeAtt(at, at.bone, at.body.o.quaternion, at.o, hs);
  }
}
function placeAtt(at, bone, bodyQ, o, sc) {           // a held prop on its bone (sc = the holder's size: crowd copies vary)
  bone.updateWorldMatrix(true, false);
  const p = new THREE.Vector3(), q = new THREE.Quaternion(), s = new THREE.Vector3(); bone.matrixWorld.decompose(p, q, s);
  const q0 = q.clone(); o.quaternion.copy(q.multiply(at.rot));
  o.position.copy(p.add(at.off.clone().multiplyScalar(sc).applyQuaternion(at.grip || at.long.lengthSq() ? bodyQ : q0)).sub(at.long.clone().multiplyScalar(at.grip * sc).applyQuaternion(o.quaternion)));
}
mark("fx+attach");
const composer = new EffectComposer(renderer);
const RP = new RenderPass(scene, cam); composer.addPass(RP);
const outline = new OutlinePass(new THREE.Vector2(W, H), scene, cam);
Object.assign(outline, { edgeStrength: 6, edgeGlow: 1, edgeThickness: 2.5, pulsePeriod: 0 });
outline.visibleEdgeColor.set(0x39ff7a); outline.hiddenEdgeColor.set(0x1d7a3d);
composer.addPass(outline);
// bloom: "grade": {"bloom": .6, "bloomThreshold": .9, "bloomRadius": .45} - only what is brighter than the threshold in the linear
// HDR picture glows (jets, rings, beams, sweep edges, part glow use toneMapped: false + colour x 2-4 to cross it; lit surfaces stay
// under it). 0 / absent = off (old scenes render the same). Runs once per frame on the averaged motion-blur picture.
const GB = S.grade && typeof S.grade === "object" ? S.grade : {};
const BLOOM = GB.bloom > 0 ? new UnrealBloomPass(new THREE.Vector2(W / 2, H / 2), GB.bloom, GB.bloomRadius ?? .45, GB.bloomThreshold ?? .9) : null;
if (BLOOM) composer.addPass(BLOOM);
// depth of field: "dof": {"actor": id | "distance": m, "aperture": .002-.01, "maxblur": .01} keeps the subject sharp, softens the rest
// depth of field ON by default (every reference has a soft background): focus on the shot's subject (the actor the camera
// looks at, or "focus" on the key), rack focus over .4 s when a key names a new "focus". "dof": false = sharp everywhere;
// {"aperture": .002, "maxblur": .0065, "actor": id (one fixed subject), "distance": m} tunes it. Soft enough for 9:16.
const DOF = S.dof === false ? null : Object.assign({ aperture: .002, maxblur: .0065 }, typeof S.dof === "object" ? S.dof : {});
const bokeh = DOF ? new BokehPass(scene, cam, { focus: 5, aperture: DOF.aperture, maxblur: DOF.maxblur }) : null;
if (bokeh) composer.addPass(bokeh);
{ const op = new RenderPass(OVER, cam); op.clear = false; op.clearDepth = true; composer.addPass(op); OVER.environment = scene.environment; }
composer.addPass(new OutputPass()); mark("passes");
// colour grade (the polished "animated explainer" look): richer colour, a touch of contrast, warm highlights, soft vignette.
// "grade": {"sat": 1.15, "contrast": 1.07, "warm": .03, "vignette": .3} - or "grade": false for the raw render
const G = S.grade === false ? null : Object.assign({ sat: 1.15, contrast: 1.07, warm: .03, vignette: .3 }, S.grade || {});
const GRADE = G ? new ShaderPass({
  uniforms: { tDiffuse: { value: null }, sat: { value: G.sat }, con: { value: G.contrast }, warm: { value: G.warm }, vig: { value: G.vignette }, dim: { value: 1 }, rew: { value: 0 }, tm: { value: 0 }, blink: { value: 0 },
    ca: { value: G.ca || 0 }, wash: { value: new THREE.Vector4(0, 0, 0, 0) }, washDir: { value: new THREE.Vector2(0, 0) },
    tVP: { value: null }, vp: { value: new THREE.Vector4(0, 0, 0, 1) }, vpEdge: { value: new THREE.Color(1, 1, 1) } },
  vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
  fragmentShader: `uniform sampler2D tDiffuse, tVP; uniform float sat, con, warm, vig, dim, rew, tm, blink, ca; uniform vec4 wash, vp; uniform vec2 washDir; uniform vec3 vpEdge; varying vec2 vUv;
    void main(){ vec2 uv = vUv; float band = 0.;
      if (rew > 0.) { band = smoothstep(.90, 1., fract(uv.y * 2.2 - tm * 3.1)); uv.x += (sin(uv.y * 90. + tm * 60.) * .0025 + band * .018) * rew; }
      vec4 c = texture2D(tDiffuse, uv);
      if (ca > 0.) { vec2 dc = (vUv - .5) * ca * 2.; c.r = texture2D(tDiffuse, uv + dc).r; c.b = texture2D(tDiffuse, uv - dc).b; }   // chromatic aberration, strongest at the corners
      if (wash.a > 0.) { float g = clamp(.5 + dot(vUv - .5, washDir), 0., 1.); c.rgb = mix(c.rgb, c.rgb * .55 + wash.rgb * .6, wash.a * mix(.35, 1., g)); }   // a coloured gas / mood wash over the frame
      if (rew > 0.) { float sh = .005 * rew; c.r = texture2D(tDiffuse, uv + vec2(sh, 0.)).r; c.b = texture2D(tDiffuse, uv - vec2(sh, 0.)).b; }
      float l = dot(c.rgb, vec3(.299, .587, .114));
      c.rgb = mix(vec3(l), c.rgb, sat); c.rgb = (c.rgb - .5) * con + .5; c.rgb += vec3(warm, warm * .4, -warm) * smoothstep(.4, 1., l);
      vec2 d = vUv - .5; d.x *= .5625; c.rgb *= 1. - vig * smoothstep(.25, .75, length(d) * 1.6); c.rgb *= dim;
      if (rew > 0.) { float g = dot(c.rgb, vec3(.3, .59, .11)); c.rgb = mix(c.rgb, vec3(g) * vec3(1.05, 1., 1.12), .35 * rew);
        c.rgb *= 1. - .14 * rew * step(.5, fract(uv.y * 270.)); c.rgb += band * .22 * rew + (fract(sin(dot(uv * (tm + 1.), vec2(12.9, 78.2))) * 43758.5) - .5) * .08 * rew; }
      if (blink > 0.) { vec2 e = (vUv - .5) * vec2(1., 1.); float ry = max(.0005, .62 * (1. - blink)), q = e.x * e.x / (.62 * .62) + e.y * e.y / (ry * ry);
        c.rgb *= 1. - smoothstep(.82, 1., q) * min(1., blink * 4.); }                                  // eyelids closing as an ellipse
      if (vp.x > 0.) { float co = vp.z > .5 ? vUv.x : vUv.y, sd = vp.w > 0. ? step(co, vp.y) : step(vp.y, co), px = vp.z > .5 ? 1. / 1080. : 1. / 1920.;   // the viewport wipe
        c.rgb = mix(c.rgb, pow(max(texture2D(tVP, vUv).rgb, 0.), vec3(1. / 2.2)), sd); c.rgb = mix(c.rgb, vpEdge, 1. - smoothstep(px, 2.5 * px, abs(co - vp.y))); }
      gl_FragColor = vec4(clamp(c.rgb, 0., 1.), c.a); }` }) : null;
if (GRADE) composer.addPass(GRADE);
function drawStream(f, t) {
  const on = t >= f.t && t < f.until; f.obj.visible = on; if (!on) return;
  const age = sceneTime(t) - sceneTime(f.t), fade = Math.min(1, age / .25, (f.until - t) / .25);
  const c = new THREE.CatmullRomCurve3(f.path.map(q => ptAt(q, t)), false, "centripetal"), len = Math.max(.05, c.getLength()), sp = (f.speed || 1.2) / len;
  if (f.cells) {
    const M_ = new THREE.Matrix4(), q_ = new THREE.Quaternion(), e_ = new THREE.Euler(), s_ = new THREE.Vector3(), P_ = new THREE.Vector3(), D = f.width || .07, spr = f.spread ?? .09;
    for (let i = 0; i < f.n; i++) {
      const u = (rnd(i, 31) + age * sp * (.8 + rnd(i, 32) * .4)) % 1, q0 = c.getPointAt(u), edge = Math.min(1, u / .08, (1 - u) / .08);
      P_.set(q0.x + (rnd(i, 33) - .5) * 2 * spr, q0.y + (rnd(i, 34) - .5) * 2 * spr, q0.z + (rnd(i, 35) - .5) * 2 * spr);
      e_.set(rnd(i, 36) * 6.28 + age * (rnd(i, 37) - .5) * 3, rnd(i, 38) * 6.28 + age * (rnd(i, 39) - .5) * 2, rnd(i, 40) * 6.28); q_.setFromEuler(e_);
      s_.setScalar(Math.max(1e-4, D * edge * fade * (.85 + rnd(i, 41) * .3))); M_.compose(P_, q_, s_); f.obj.setMatrixAt(i, M_);
    }
    f.obj.instanceMatrix.needsUpdate = true; return;
  }
  const P = f.obj.geometry.attributes.position.array, C = f.obj.geometry.attributes.color.array, w = (f.width || .06) * (f.style === "mist" || !f.style ? 1.6 : .3);
  for (let i = 0; i < f.n; i++) {
    let u, b = 1, jit = w;
    if (f.style === "pulse") { const s_ = Math.floor(i / 14), j = i % 14; u = ((s_ / (f.n / 14) + age * sp) % 1) - j * .012; b = Math.pow(1 - j / 14, 1.6); jit = 0; }
    else if (f.style === "dashes") { u = (i / f.n + age * sp) % 1; jit = 0; }
    else u = (rnd(i, 31) + age * sp * (.8 + rnd(i, 32) * .4)) % 1;
    if (u < 0) { b = 0; u = 0; }
    const q = c.getPointAt(Math.min(1, u)); const edge = Math.min(1, u / .06, (1 - u) / .06);
    P[i * 3] = q.x + (rnd(i, 33) - .5) * jit; P[i * 3 + 1] = q.y + (rnd(i, 34) - .5) * jit; P[i * 3 + 2] = q.z + (rnd(i, 35) - .5) * jit;
    const k = b * edge * fade; C[i * 3] = f.col.r * k; C[i * 3 + 1] = f.col.g * k; C[i * 3 + 2] = f.col.b * k;
  }
  f.obj.geometry.attributes.position.needsUpdate = true; f.obj.geometry.attributes.color.needsUpdate = true;
}
function drawPulse(f, t) {
  const on = t >= f.t && t < f.until; f.obj.visible = on; if (!on) return;
  const age = sceneTime(t) - sceneTime(f.t), ev = f.every || .45, cyc = ev * f.n, mx = f.max || 1.2, p = ptAt(f.at, t);
  f.obj.position.copy(p); if (f.face === "up") f.obj.rotation.set(-Math.PI / 2, 0, 0); else { cam.updateMatrixWorld(); f.obj.quaternion.copy(cam.quaternion); }
  const fade = Math.min(1, (f.until - t) / .2);
  f.obj.children.forEach((m, i) => { const a_ = age - i * ev; if (a_ < 0) { m.visible = false; return; } const u = (a_ % cyc) / cyc;
    m.visible = true; m.scale.setScalar(.04 + mx * u); m.material.opacity = (1 - u) * fade; });
}
function drawSection(f, t) {
  const ac = A[f.on]; if (!ac) return;
  const on = t >= f.t && t < f.until;
  const ax = f.axis, n = (Array.isArray(ax) ? new THREE.Vector3(...ax) : new THREE.Vector3(+(ax === "x" || !ax), +(ax === "y"), +(ax === "z"))).normalize();
  if (f.flip) n.negate();
  n.applyQuaternion(f.world ? new THREE.Quaternion() : ac.o.quaternion);   // "plane" in the actor's own axes (x = its left-right)
  const mid = ac.o.position.clone().add(new THREE.Vector3(0, ac.size.y * .5, 0)), R = Math.max(ac.size.x, ac.size.y, ac.size.z);
  const k = on ? ease(Math.min(1, (t - f.t) / Math.max(.01, f.slide ?? .6), f.out ? (f.until - t) / f.out : 1), "inout") : 0;   // "out": sweeps back out before "until"
  const off = on ? lerp(-R, f.offset || 0, k) : -1e5;                        // the plane sweeps in from outside the body
  f.plane.setFromNormalAndCoplanarPoint(n, mid.clone().addScaledVector(n, off));
  if (!on) f.plane.constant = 1e6;
}
function drawWindow(f, t) {
  const ac = A[f.on]; if (!ac || !ac.holes) return;
  const on = t >= f.t && t < f.until, k = on ? Math.min(1, (t - f.t) / Math.max(.01, f.grow ?? .4), (f.until - t) / .25) : 0;
  let c = ptAt(f.at || { actor: f.on, y: ac.size.y * .62 }, t);
  if (f.at && f.at.bone) {                          // on a bone, or part-way to the next one ("to": "lowerarm_l", "k": .5)
    const bn = nm => { let r = null; ac.inner.traverse(n => { if (n.isBone && n.name.toLowerCase() === nm.toLowerCase()) r = n; }); return r; };
    const b0 = bn(f.at.bone), b1 = f.at.to ? bn(f.at.to) : null;
    if (b0) { c = _wp(b0); if (b1) c.lerp(_wp(b1), f.at.k ?? .5); c.add(new THREE.Vector3(...(f.at.offset || [0, 0, 0])));
      if (f.at.toward === "camera") c.addScaledVector(cam.position.clone().sub(c).normalize(), f.at.depth ?? .1); } }
  if (k <= 0) return;
  ac.holes.c[0].set(c.x, c.y, c.z, (f.radius || .18) * ease(Math.max(0, k), "out"));
  if (f.rim) ac.holes.rim.set(f.rim); if (f.inside) ac.holes.inside.set(f.inside);
}
function drawFade(f, t) {
  const k = t < f.t ? 0 : t < f.until ? Math.min(1, (t - f.t) / Math.max(.01, f.over ?? .6)) : Math.max(0, 1 - (t - f.until) / .3);
  const op = lerp(f.from ?? 1, f.to ?? 0, ease(k, "inout"));
  for (const m of f.ms) { for (const mt of [].concat(m.material)) { if (mt.userData.op0 == null) { mt.userData.op0 = mt.opacity; mt.userData.tr0 = mt.transparent; }
      mt.opacity = mt.userData.op0 * op; mt.transparent = mt.userData.tr0 || op < .999; }
    if (m.userData.role !== "piece" && m.userData.role !== "whole") m.visible = op > .01; }
}
function drawBrain(f, t) {
  const ac = A[f.on], on = !!ac && t >= f.t && t < f.until && ac.o.visible; f.obj.visible = on; f.halo.visible = on; f.light.intensity = 0;
  if (!on) return;
  if (!ac.bones) { ac.bones = {}; ac.inner.traverse(n => { if (n.isBone) ac.bones[n.name.toLowerCase()] = n; }); }
  const hb = ac.bones.head; if (!hb) return; ac.o.updateMatrixWorld(true);
  const sc = ac.size.y / 1.8, hq = hb.getWorldQuaternion(new THREE.Quaternion());
  if (!f.rest) {                                     // where the brain sits in the head bone's frame (measured once, upright)
    const fy = ac.o.rotation.y, fw = new THREE.Vector3(Math.sin(fy), 0, Math.cos(fy));
    const c0 = _wp(hb).add(new THREE.Vector3(0, (f.up ?? .09) * sc, 0)).addScaledVector(fw, (f.fwd ?? .015) * sc);
    f.rest = { off: hb.worldToLocal(c0.clone()), q: hq.clone().invert().multiply(new THREE.Quaternion().setFromAxisAngle(_Y, fy)) };
  }
  const c = hb.localToWorld(f.rest.off.clone()), age = t - f.t, grow = ease(Math.min(1, age / .45), "out");
  f.obj.position.copy(c); f.obj.quaternion.copy(hq).multiply(f.rest.q); f.obj.scale.setScalar((f.size ?? .8) * sc);
  const pu = f.pulse === false ? 1 : .62 + .38 * Math.sin(age * Math.PI * 2 / (f.every || .55)), fade = Math.min(1, age / .3, (f.until - t) / .25);
  const gcol = col(f.glow || 0xff5fa0);
  f.obj.traverse(m => { if (m.isMesh) m.material.emissive.copy(gcol).multiplyScalar((f.intensity ?? .55) * pu * fade); });
  // the skull window faces the lens but sits HIGH on the skull ("lift", default .9 = toward the crown) so it never opens over
  // an eye; the halo is masked to it: centred on the window, only a little wider than it (it washed over the eye before)
  const toCam = cam.position.clone().sub(c).normalize(), hUp = new THREE.Vector3(0, 1, 0).applyQuaternion(hq.clone().multiply(f.rest.q));
  const wd = toCam.clone().addScaledVector(hUp, f.lift ?? .9).normalize(), w = c.clone().addScaledVector(wd, (f.depth ?? .09) * sc);
  const wr = (f.radius ?? .075) * sc * grow * Math.min(1, (f.until - t) / .25);
  if (f.window !== false && ac.holes) { f.halo.position.copy(w).addScaledVector(toCam, .01); f.halo.scale.setScalar(wr * (f.haloK ?? 2.6) * (1 + .1 * pu)); }
  else { f.halo.position.copy(c); f.halo.scale.setScalar((f.haloSize ?? .24) * sc * (1 + .12 * pu)); }
  f.halo.material.opacity = (f.haloOpacity ?? .3) * pu * fade;
  f.light.position.copy(c); f.light.intensity = .45 * pu * fade;
  if (f.window !== false && ac.holes) {              // the skull window
    ac.holes.c[0].set(w.x, w.y, w.z, wr);
    ac.holes.rim.set(f.rim || 0xff7aa8); ac.holes.inside.set(f.inside || 0x3a0d1c);
  }
}
function hideFx(f) {
  if (f.halo) f.halo.visible = false; if (f.light) f.light.intensity = 0;
  if (f.obj) f.obj.visible = false; if (f.lab) f.lab.visible = false; if (f.mesh) f.mesh.visible = false; if (f.trailM) f.trailM.visible = false;
  if (f.type === "xray" && f.applied) { for (const [m, orig] of f.meshes) m.material = orig; f.applied = false; }
}
function drawFx(t) {
  outline.selectedObjects = []; GASWASH = null;
  for (const id of HOLE_ACTORS) if (A[id] && A[id].holes) A[id].holes.c[0].w = 0;   // windows / brain re-open theirs below
  for (const f of FX) {
    if (REW && !live(f)) { hideFx(f); continue; }
    const on = t >= f.t && t < f.until, k = on ? Math.min(1, (t - f.t) / .2) : 0;
    if (f.type === "outline") { if (on) { outline.selectedObjects.push(A[f.actor].o); outline.visibleEdgeColor.set(f.color || 0x39ff7a); outline.hiddenEdgeColor.copy(outline.visibleEdgeColor).multiplyScalar(.55); } continue; }   // hidden edges in the same colour (were always green)
    if (f.type === "projectile") { drawProjectile(f, t); continue; }
    if (f.type === "jet") { if (f.obj) drawJet(f, t); continue; }
    if (f.type === "gas") { drawGas(f, t); continue; }
    if (f.type === "flock") { drawFlock(f, t); continue; }
    if (f.type === "viewport") continue;
    if (f.type === "explosion" || f.type === "fire") { drawFire(f, t); continue; }
    if (f.type === "rings") { if (f.obj) drawRings(f, t); continue; }
    if (f.type === "sweep" || f.type === "tint") continue;      // drawn by drawLooks (the actor's own shader)
    if (GFX[f.type]) { drawGfx(f, t); continue; }
    if (DECAL_SIZE[f.type] || f.type === "print") { if (f.mesh) { const hk = healK(f, t); f.mesh.visible = t >= f.t && (f.until == null || t < f.until) && hk > 0;
      if (DECAL_SIZE[f.type]) f.mesh.material.opacity = hk; } continue; }
    if (f.type === "stream") { drawStream(f, t); continue; }
    if (f.type === "pulse") { drawPulse(f, t); continue; }
    if (f.type === "section") { drawSection(f, t); continue; }
    if (f.type === "window") { drawWindow(f, t); continue; }
    if (f.type === "fade") { drawFade(f, t); continue; }
    if (f.type === "brain") continue;                  // after every window (it opens its own on the head)
    if (!f.obj) continue;
    f.obj.visible = on; if (!on) continue;
    const anchor = f.actor ? A[f.actor].o.position : new THREE.Vector3();
    if (f.type === "text3d") {
      // the title sits where it is anchored (above an actor), but always IN the frame: centred, 2.5-14 m in front of the lens
      // (an anchor behind / beside the camera used to put it off-frame), facing the lens, never wider than ~72% of the frame
      cam.updateMatrixWorld();                         // this frame's camera (the old matrix put titles off-centre on cuts)
      const p = f.pos || [0, 2.6, 0], w0 = new THREE.Vector3(anchor.x + p[0], p[1], anchor.z + p[2]);
      if (!f.w) { f.obj.geometry.computeBoundingBox(); const bb = f.obj.geometry.boundingBox; f.w = bb.max.x - bb.min.x; f.h = bb.max.y - bb.min.y; }
      const depth = -w0.clone().applyMatrix4(cam.matrixWorldInverse).z, D = Math.min(14, Math.max(2.5, depth));
      const ndc = w0.clone().project(cam), th = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2));
      const viewW = 2 * D * th * cam.aspect, fit = Math.min(1, (viewW * (f.maxWidth || .72)) / f.w);
      const half = f.h * fit / (2 * D * th);          // half the title's height on the frame (ndc)
      const ny = depth < .3 ? .45 : Math.max(-.2, Math.min(ndc.y, .8 - half)), nx = f.center === false && depth >= .3 ? Math.max(-.6, Math.min(.6, ndc.x)) : 0;
      f.obj.position.set(nx * D * th * cam.aspect, ny * D * th, -D).applyMatrix4(cam.matrixWorld);
      f.obj.scale.setScalar(k * fit); f.obj.quaternion.copy(cam.quaternion); }
    if (f.type === "box") { const s = A[f.actor].size; f.obj.position.set(anchor.x, s.y / 2 + .05, anchor.z); f.obj.scale.setScalar(k); f.obj.rotation.y = A[f.actor].o.rotation.y; }
    if (f.puffs) {                                     // smoke / flash: puffs drift out and fade over the effect's life
      const life = Math.max(.05, f.until - f.t), u = Math.min(1, (t - f.t) / life), p0 = f.pos || [0, 1, 0];
      f.obj.position.set(anchor.x + p0[0], p0[1], anchor.z + p0[2]);
      for (const m of f.puffs) {
        const d = m.userData, spread = (f.spread || .6) * (f.type === "flash" ? .3 : 1);
        m.position.set(d.dx * spread * u * 2, d.dy * spread * u, d.dz * spread * u * 2);
        const sz = (f.size || .5) * (f.type === "flash" ? (1 - u) * 1.2 : .4 + u * 1.6); m.scale.set(sz, sz, 1);
        m.material.opacity = (f.type === "flash" ? 1 - u : (1 - u) * (u < .1 ? u * 10 : 1)) * (f.opacity || .8);
      }
      if (f.obj.userData.light) f.obj.userData.light.intensity = (1 - u) * 30;
      continue;
    }
    if (f.parts) { drawParticles(f, t); continue; }
    if (f.type === "ring") { const p = f.pos || [0, .02, 0]; f.obj.position.set(anchor.x + p[0], p[1], anchor.z + p[2]);
      f.obj.scale.setScalar((f.size || 1) * (.6 + k * .6)); f.obj.material.opacity = f.stay ? 1 : 1 - Math.max(0, (t - f.t - .6));
      if (f.facing) f.obj.lookAt(cam.position); }
  }
  for (const f of FX) if (f.type === "brain") { if (REW && !live(f)) hideFx(f); else drawBrain(f, t); }
  if (LOOK_ACTORS.size) drawLooks(t);
}

// a dent / crack / scorch / hole fades as a "clean" sweep's front passes over it ("heal every dent"; a sweep with "heal": true too)
function healK(f, t) {
  const ac = DECAL_SIZE[f.type] && f.mesh ? A[f.on] : null; if (!ac || !ac.look) return 1;
  let k = 1;
  for (const sw of ac.look.sweeps) { if (t < sw.t || (REW && !live(sw)) || (sw.to !== "clean" && !sw.heal) || sw.part) continue;
    const g = sweepGeo(ac, sw), e = ease(Math.min(1, (t - sw.t) / Math.max(.05, sw.dur ?? 1.1)), sw.ease || "inout"), front = -.15 + e * (g.len + .3);
    const p = f.mesh.localToWorld((f.mesh.userData.ctr || new THREE.Vector3()).clone()), s_ = g.D.lengthSq() < .25 ? p.distanceTo(g.O) : p.sub(g.O).dot(g.D);
    k = Math.min(k, Math.max(0, Math.min(1, (s_ - front + .14) / .12))); }
  return k;
}
function drawProjectile(f, t) {
  // "dock": {"to": id, "bone": "spine_03", "offset": [x, y, z] (its own axes), "rot": [..]} = after arriving it rides that bone
  // until the prop's "hide" (an amulet set into a chest, a gem into a sword); "settle": true = its spin slows to 0 on the way in
  if (f.dock && t >= f.until && A[f.dock.to]) { dockProjectile(f); return; }
  const on = t >= f.t && t < f.until + (f.stay || 0);  // "stay": seconds it stays stuck in the target after arriving
  f.obj.visible = on; f.trailM.visible = on && t < f.until && f.trail !== false && f.shape !== "arrow";
  if (!on) return;
  const { p, dir, a } = projState(f, t);
  let fl = sceneTime(t) - sceneTime(f.t);
  if (f.settle) { const T_ = Math.max(1e-3, sceneTime(f.until) - sceneTime(f.t)), k = Math.min(1, fl / T_); fl = T_ * (k < .7 ? k : .7 + (k - .7) - (k - .7) * (k - .7) / .6); }
  const roll = (f.spin || 0) * Math.PI * 2 * fl;
  _q.setFromUnitVectors(_Y, dir); const qr = new THREE.Quaternion().setFromAxisAngle(dir, roll);
  if (f.flyer) {                                     // a prop actor: centred on the path, tumbling with "spin"
    const ac = Object.values(A).find(x => x.o === f.flyer); f.flyer.visible = true;
    f.flyer.position.set(p.x, p.y - ac.size.y / 2, p.z);
    if (f.spin) f.flyer.rotation.set(roll, roll * .6, 0); else f.flyer.rotation.y = Math.atan2(dir.x, dir.z);
  } else { f.ball.position.copy(p); f.ball.quaternion.copy(qr.multiply(_q)); }
  const len = Math.max(.001, Math.min(p.distanceTo(a), f.trailLen || (f.shape ? .8 : 1.2)));
  f.trailM.scale.set(1, len, 1); f.trailM.position.copy(p.clone().addScaledVector(dir, -len / 2));
  f.trailM.quaternion.setFromUnitVectors(_Y, dir.clone().negate());
}

function dockProjectile(f) {
  const body = A[f.dock.to], d = f.dock; f.trailM.visible = false;
  if (!body.bones) { body.bones = {}; body.inner.traverse(n => { if (n.isBone) body.bones[n.name.toLowerCase()] = n; }); }
  body.o.updateMatrixWorld(true); const bq = body.o.getWorldQuaternion(new THREE.Quaternion()), bn = d.bone ? body.bones[d.bone.toLowerCase()] : null;
  const p = (bn ? _wp(bn) : body.o.position.clone().setY(body.o.position.y + body.size.y * .6 * (body.scl || 1))).add(new THREE.Vector3(...(d.offset || [0, 0, 0])).multiplyScalar(body.scl || 1).applyQuaternion(bq));
  const q = bq.clone().multiply(qEul(d.rot || [0, 0, 0]));
  if (f.flyer) { const ac = Object.values(A).find(x => x.o === f.flyer); f.obj.visible = false; if (!ac.o.visible || !body.o.visible) { f.flyer.visible = false; return; }
    f.flyer.quaternion.copy(q); f.flyer.position.copy(p).addScaledVector(new THREE.Vector3(0, 1, 0).applyQuaternion(q), -ac.size.y / 2); }
  else { f.obj.visible = body.o.visible; f.ball.position.copy(p); f.ball.quaternion.copy(q); }
}
// ------------------------------------------------------------------ camera: keyframes; a position / target may follow an actor
function flyCurve(v, t) {                         // the fly path through its points (actors where they stand at t)
  const pts = v.path.map(q => ptAt(q, t)); if (pts.length === 1) pts.push(pts[0].clone().add(new THREE.Vector3(0, 0, -.01)));
  return new THREE.CatmullRomCurve3(pts, false, "centripetal");
}
function flyU(v, t) { return ease(Math.max(0, Math.min(1, (t - v.t0) / Math.max(.05, v.dur || 2))), v.ease || "inout"); }
const camPt = (v, t) => {
  if (!v) return new THREE.Vector3(0, 1.6, 6);       // an orbit key without "pos" (the orbit places the camera)
  if (Array.isArray(v)) return new THREE.Vector3(...v);
  if (v.pov) {                                       // first person: the lens at the actor's eyes, its head hidden, arms in view
    const ac = A[v.pov]; if (!ac.bones) { ac.bones = {}; ac.inner.traverse(n => { if (n.isBone) ac.bones[n.name.toLowerCase()] = n; }); }
    ac.o.updateMatrixWorld(true);
    const hd = ac.bones.head ? _wp(ac.bones.head) : ac.o.position.clone().add(new THREE.Vector3(0, ac.size.y * .93, 0));
    const fy = ac.o.rotation.y, f = new THREE.Vector3(Math.sin(fy), 0, Math.cos(fy)), eye = hd.clone().addScaledVector(f, v.fwd ?? .1).add(new THREE.Vector3(0, .07, 0));
    // the hidden head: a sphere a little BEHIND the head (head, collar, shoulders go; hands held out in front stay)
    POVHEAD = { id: v.pov, at: v.hole ? hd.clone().addScaledVector(f, -.12) : hd, r: v.hole ?? .29 };
    if (v.role !== "look") return eye;
    const lk = v.look || "ahead";
    if (v.pitch != null) { const pr = THREE.MathUtils.degToRad(v.pitch), fy2 = f.clone().applyAxisAngle(_Y, THREE.MathUtils.degToRad(v.yaw || 0));
      return eye.clone().addScaledVector(fy2, Math.cos(pr) * 2).add(new THREE.Vector3(0, -Math.sin(pr) * 2, 0)); }
    if (lk === "down") return eye.clone().addScaledVector(f, .9).add(new THREE.Vector3(0, -1.2, 0));
    if (lk === "hands") return eye.clone().addScaledVector(f, .55).add(new THREE.Vector3(0, -.9, 0));
    if (lk === "ahead") return eye.clone().addScaledVector(f, 3).add(new THREE.Vector3(0, -.35, 0));
    return ptAt(lk, t);
  }
  if (v.path) {                                      // "shot": "fly": along a smooth curve, looking ahead along it (or at "look")
    const c = flyCurve(v, t), u = flyU(v, t), p = c.getPointAt(u);
    if (v.role !== "ahead") return p;
    const q = c.getPointAt(Math.min(1, u + .04)), tg = c.getTangentAt(Math.min(1, u)).normalize();
    return u > .96 ? p.clone().addScaledVector(tg, 3) : p.clone().add(q.sub(p).normalize().multiplyScalar(3));
  }
  if (v.follow) {                                    // projectile-follow cam: behind + beside the projectile, looking ahead of it
    const f = PROJ(v.follow); if (!f) return new THREE.Vector3();
    // the camera brakes "stop" metres (1.5) before the target while the projectile flies on into it
    const s0 = projState(f, t), len = s0.a.distanceTo(s0.b), kc = Math.max(0, 1 - (v.stop ?? 1.5) / Math.max(.01, len));
    const { p: pc, dir, b } = projState(f, t, kc), p = s0.p, r = dir.clone().cross(_Y); if (r.lengthSq() < 1e-6) r.set(1, 0, 0); r.normalize();
    const u = r.clone().cross(dir).normalize();
    const C = pc.clone().addScaledVector(dir, -(v.back ?? .55)).addScaledVector(r, v.side ?? .4).addScaledVector(u, v.up ?? .12);
    if (v.role !== "look") return C;
    if (v.target) return p.clone().lerp(b, .5);
    // look through the projectile (a narrow 9:16 frame loses it otherwise), nudged so it sits a little left of centre ("frame")
    const ah = v.ahead ?? 3; return p.clone().addScaledVector(p.clone().sub(C).normalize(), ah).addScaledVector(r, ah * .09 * (v.frame ?? 1));
  }
  const a = v.actors ? v.actors.reduce((s, id) => s.add(A[id].o.position), new THREE.Vector3()).multiplyScalar(1 / v.actors.length)   // two-shot: their midpoint
    : A[v.actor].o.position, off = v.offset || [0, 0, 0];
  const r = v.behind ? (() => { const f = A[v.actor].o.rotation.y; return [-Math.sin(f) * v.behind, 0, -Math.cos(f) * v.behind]; })() : [0, 0, 0];
  // an actor lifted off its spot (flying, hovering, thrown: acts with y) takes the camera up with it; a static "y" does not
  // (without the hover bob: a follow camera that bobbed with the actor froze the picture - the actor must bob IN the frame)
  const ids = v.actors || [v.actor], rise = ids.reduce((s_, id) => s_ + (A[id].o.position.y - A[id].y - (A[id].hov || 0)), 0) / ids.length;
  return new THREE.Vector3(a.x + off[0] + r[0], (v.y ?? 0) + off[1] + rise, a.z + off[2] + r[2]);
};
let CURKEY = 0, DIM = 1, REWB = null;
if (REW) {                                             // the "rewind" badge (DOM, sharp like the captions)
  REWB = document.createElement("div"); REWB.textContent = "\u25C0\u25C0";
  Object.assign(REWB.style, { position: "absolute", left: "70px", top: "150px", font: "900 110px Arial,sans-serif", color: "#fff", opacity: 0,
    textShadow: "0 0 18px rgba(255,255,255,.6), 4px 4px 0 rgba(0,0,0,.5)", letterSpacing: "-12px", zIndex: 50 });
  (document.getElementById("root") || document.body).appendChild(REWB);
}
function pushAt(t, K) {
  for (const k of K) { if (!k.push) continue; const d = k.tdur || (k.pos && k.pos.path ? 0 : k.dur) || .55;
    if (t >= k.t - d * .6 && t < k.t) return { k, inside: true, u: (t - (k.t - d * .6)) / (d * .6) };
    if (t >= k.t && t < k.t + d * .4) return { k, inside: false, u: (t - k.t) / (d * .4) }; }
  return null;
}
const CAMK = { 1: S.cams.filter(c => c.ph !== 2), 2: S.cams.filter(c => c.ph !== 1) };
function camKeys() { return REW ? CAMK[PHASE] : S.cams; }
let POVHEAD = null, BLINK = 0;
function blinkAt(t, K) {                               // eye-blink transition: lids close .18 s before the key, black "hold", open .25 s
  for (const k of K) { if (!k.blink) continue; const h = k.hold ?? .3;
    if (t >= k.t - .18 && t < k.t) return (t - (k.t - .18)) / .18;
    if (t >= k.t && t < k.t + h) return 1;
    if (t >= k.t + h && t < k.t + h + .25) return 1 - (t - k.t - h) / .25; }
  return 0;
}
function drawCam(t) {
  const K = camKeys(); let i = 0; while (i < K.length - 1 && t >= K[i + 1].t) i++; CURKEY = i;
  POVHEAD = null; BLINK = blinkAt(t, K);
  const a = K[i], b = K[i + 1] || a, cut = b.cut;      // "cut": jump instead of moving
  LOOKED = new Set([a.look, b.look].flatMap(v => v && !Array.isArray(v) ? (v.actors || [v.actor]) : []).filter(Boolean));
  POVIDS = new Set([a.pos, b.pos].filter(v => v && v.pov).map(v => v.pov));   // first-person actors: never culled near the lens
  FOCUS = a.pos && a.pos.follow && PROJ(a.pos.follow) ? projState(PROJ(a.pos.follow), t).p : null;   // DOF: the projectile stays sharp
  const k = b === a || cut ? 0 : ease(Math.min(1, (t - a.t) / Math.max(.01, b.t - a.t)), b.ease || "inout");
  const pA = camPt(a.pos, t), lA = camPt(a.look, t), pvA = POVHEAD; POVHEAD = null; const pB = camPt(b.pos, t), lB = camPt(b.look, t), pvB = POVHEAD;
  POVHEAD = pvA || (k > .5 ? pvB : null);
  let p = pA.lerp(pB, k), l = lA.lerp(lB, k);
  if (a.orbit) { const ob = a.orbit, c = camPt(a.look, t);
    // tweening orbit: "from" / "to" = degrees around the look point (0 = +z, the front of an actor facing 0) across this key's
    // span, "radius" / "height" may be [start, end] pairs (push in / crane down while circling); else "speed" (rad / s) as before
    const span = b !== a ? Math.max(.05, b.t - a.t) : Math.max(.05, (ob.dur || 2)), u = ease(Math.min(1, Math.max(0, (t - a.t) / span)), ob.ease || "inout");
    const pr = v => Array.isArray(v) ? lerp(v[0], v[1], u) : v, lid = a.look && !Array.isArray(a.look) ? (a.look.actors || [a.look.actor])[0] : null;
    let ang = ob.from !== undefined ? THREE.MathUtils.degToRad(lerp(ob.from, ob.to ?? ob.from, u)) : (ob.start || 0) + (t - a.t) * ob.speed;
    if (ob.relative && A[lid]) ang += A[lid].o.rotation.y;            // "relative": true = degrees from the looked-at actor's front
    const rise = ob.from !== undefined && A[lid] ? A[lid].o.position.y - A[lid].y - (A[lid].hov || 0) : 0;   // a tweening orbit follows a flying subject up (not its bob)
    p = new THREE.Vector3(c.x + Math.sin(ang) * pr(ob.radius ?? 6), pr(ob.height ?? 2) + rise, c.z + Math.cos(ang) * pr(ob.radius ?? 6)); }
  if (a.shake && t - a.t < a.shake.dur) { const s = a.shake.amp * (1 - (t - a.t) / a.shake.dur); p.x += Math.sin(t * 91) * s; p.y += Math.cos(t * 77) * s; }
  cam.position.copy(p); cam.fov = lerp(a.fov || S.fov || 42, b.fov || S.fov || 42, k); cam.updateProjectionMatrix(); cam.lookAt(l);
  // push-through: "push": true on the NEW key = the old view dives into "into" (an actor / point; default what it looks at),
  // through its surface, the picture dips dark, and the new setup lands with a fast dolly-in
  DIM = 1; const pu = pushAt(t, K);
  if (pu && pu.inside) {
    const tgt = pu.k.into ? ptAt(pu.k.into, t) : l.clone(), dir = tgt.clone().sub(p).normalize(), end = tgt.clone().addScaledVector(dir, .5);
    p = p.clone().lerp(end, pu.u * pu.u * pu.u); l = end.clone().addScaledVector(dir, 3); DIM = 1 - .85 * Math.max(0, (pu.u - .75) / .25);
    cam.position.copy(p); cam.lookAt(l);
  } else if (pu) {
    const dir = l.clone().sub(p).normalize(); p = p.clone().addScaledVector(dir, -(pu.k.back ?? 2.5) * (1 - pu.u) * (1 - pu.u));
    DIM = .15 + .85 * Math.min(1, pu.u / .25); cam.position.copy(p); cam.lookAt(l);   // full brightness ~.06 s after the cut
  }
  // lens clearance: the camera inside the subject's box (a close-up of a wide body, long arms) shows the near plane slicing
  // it flat. Back the camera out along its line of sight until it clears the box by 20 cm.
  if (!K[CURKEY]?.pos?.follow && !K[CURKEY]?.pos?.pov && !pu) for (const id of LOOKED) {
    const ac = A[id]; if (!ac || !ac.o.visible || S.actors.find(x => x.id === id)?.length) continue;
    const s_ = ac.scl || 1, y = ac.o.rotation.y, cy = Math.cos(y), sy = Math.sin(y), hx = ac.size.x * s_ / 2 * .8 + .2, hz = ac.size.z * s_ / 2 + .2, top = ac.o.position.y + ac.size.y * s_ + .15;
    const inside = q => { const dx = q.x - ac.o.position.x, dz = q.z - ac.o.position.z;
      return Math.abs(cy * dx - sy * dz) < hx && Math.abs(sy * dx + cy * dz) < hz && q.y < top; };
    // ... and every bone (a punching / raised arm leaves the rest-pose box) stays .45 m from the lens
    if (!ac.boneList) { ac.boneList = []; ac.inner.traverse(n => { if (n.isBone) ac.boneList.push(n); }); }
    ac.o.updateMatrixWorld(true); const bp = ac.boneList.map(n => n.getWorldPosition(new THREE.Vector3()));
    const near = q => bp.some(v => v.distanceTo(q) < .45);
    if (inside(p) || near(p)) { const back = p.clone().sub(l).normalize(); let q = p.clone();
      for (let k = 0; k < 40 && (inside(q) || near(q)); k++) q.addScaledVector(back, .1);
      p = q; cam.position.copy(p); cam.lookAt(l); }
  }
  // a crowd copy right in front of the lens fills the frame: lift the camera over the heads (keeps the same look point)
  if (CROWDS.length && !MEASURE) {
    const fw = l.clone().sub(p).setY(0).normalize(); let lift = 0;
    for (const cr of CROWDS) for (const m of cr.M) { if (!m.o.visible) continue;
      const dx = m.o.position.x - p.x, dz = m.o.position.z - p.z, d = Math.hypot(dx, dz);
      if (d < 1.5 && d > .01 && (dx * fw.x + dz * fw.z) / d > .35) lift = Math.max(lift, (1.5 - d) * 1.3); }
    if (lift > 0) { p = p.clone(); p.y = Math.max(p.y, Math.min(p.y + lift, 3.4)); cam.position.copy(p); cam.lookAt(l); }
  }
  for (const id of HOLE_ACTORS) if (A[id].holes) A[id].holes.c[1].set(0, -99, 0, 0);
  if (POVHEAD && A[POVHEAD.id].holes) { const h = POVHEAD.at; A[POVHEAD.id].holes.c[1].set(h.x, h.y + .05, h.z, POVHEAD.r); }
  for (const w of WEAR) if (w.body.holes) w.o.visible = !(POVHEAD && w.body === A[POVHEAD.id]);   // hair / hat of the first-person actor
  LOOKD = p.distanceTo(l);
  // handheld drift ("handheld": .03 m on a key or the scene) + Dutch roll ("roll": degrees, eased between keys like fov):
  // smooth deterministic sines (seek-safe), never a shake
  const hh = lerp(a.handheld ?? S.handheld ?? 0, b.handheld ?? S.handheld ?? 0, k);
  if (hh > 0) { const n = s => Math.sin(.9 * t + s) + .5 * Math.sin(2.3 * t + 2 * s) + .25 * Math.sin(5.1 * t + 3 * s), off = new THREE.Vector3(n(1), n(2), n(3)).multiplyScalar(hh);
    cam.position.add(off); cam.lookAt(l.clone().add(off)); const r6 = THREE.MathUtils.degToRad(6) * hh;
    cam.rotateX(n(4) * r6 * .6); cam.rotateY(n(5) * r6 * .6); cam.rotateZ(n(6) * r6); }
  const roll = lerp(a.roll || 0, b.roll || 0, k);
  if (roll) cam.rotateZ(THREE.MathUtils.degToRad(roll));
  // whip pan: "whip": "left|right|up|down" on a key = the old setup swings away over dur/2 and the new one swings in from the
  // other side over dur/2 (one continuous turn, heavy motion blur), instead of a hard cut
  const w = whipAngle(t); WHIP = !!w;
  if (w) { if (w.axis === "y") cam.rotateOnWorldAxis(new THREE.Vector3(0, 1, 0), w.ang); else cam.rotateX(w.ang); }
  sun.position.set(l.x + (Wd.sunDir || [6, 12, 7])[0], (Wd.sunDir || [6, 12, 7])[1], l.z + (Wd.sunDir || [6, 12, 7])[2]); sun.target.position.copy(l);
}

// an actor the lens is inside of (or within 0.6 m of) is hidden for that frame, with what it wears / holds
let LOOKED = new Set(), POVIDS = new Set(); const HELD = {}; for (const a of S.actors) { const top = a.attach?.to || a.wear?.on; if (top) (HELD[top] = HELD[top] || []).push(a.id); }
function cullNear() {
  for (const cr of CROWDS) for (const m of cr.M) if (m.o.visible && Math.hypot(cam.position.x - m.o.position.x, cam.position.z - m.o.position.z) < .7 && cam.position.y < 2.2) m.o.visible = false;
  for (const id in A) {
    const a = A[id], def = S.actors.find(x => x.id === id); if (!a.o.visible || LOOKED.has(id) || POVIDS.has(id) || def.wear || def.attach || def.rot || def.length) continue;
    const p = a.o.position, r = Math.max(a.size.x, a.size.z) / 2 + .6, dx = cam.position.x - p.x, dz = cam.position.z - p.z;
    if (Math.hypot(dx, dz) < r && cam.position.y < p.y + a.size.y + .3) { a.o.visible = false; for (const h of HELD[id] || []) A[h].o.visible = false; }
  }
}
let LOOKD = 5, WHIP = false, MEASURE = false, FOCUS = null, REWK = 0, WARM = true;
// ------------------------------------------------------------------ crowds: "crowd": {"n": 50, ...} on an actor = N copies around it
// that play the leader's acts with small offsets. The copies are split into a few "phase" groups: one copy per group runs the
// animation (its own mixer + time offset + speed), the others copy its bones - 100 people cost about 6 animations, not 100.
mark("pre-crowds"); const CROWDS = [];
for (const a of S.actors.filter(x => x.crowd)) {
  const L = A[a.id], c = a.crowd, n = Math.max(1, Math.min(300, (c.n || 10) - 1)), vary = c.vary !== false, seed = c.seed || 1;
  const sp = Array.isArray(c.spread) ? c.spread : [c.spread || 8, c.spread || 8], P = Math.max(1, Math.min(n, c.phases ?? (vary ? 6 : 1)));
  const offs = [];
  if (c.layout === "v") for (let i = 0; i < n; i++) { const j = Math.floor(i / 2) + 1, m_ = Math.ceil(n / 2), sd = i % 2 ? 1 : -1;   // two arms of a V, the actor at its tip
    offs.push([sd * j / m_ * sp[0] / 2 + (vary ? (rnd(i, seed + 3) - .5) * .2 : 0), -j / m_ * sp[1] + (vary ? (rnd(i, seed + 4) - .5) * .2 : 0)]); }
  else if (c.layout === "line") for (let i = 0; i < n; i++) { const o_ = [(i < n / 2 ? i - n / 2 : i - n / 2 + 1) / n * sp[0] + (vary ? (rnd(i, seed + 3) - .5) * .25 : 0), vary ? (rnd(i, seed + 4) - .5) * .4 : 0]; offs.push(c.axis === "z" ? [o_[1], o_[0]] : o_); }   // a rank, the actor in the middle ("axis": "z" = along z)
  else if (c.layout === "ring") for (let i = 0; i < n; i++) { const an = (i + .5) / n * Math.PI * 2, r = sp[0] / 2 * (1 + (vary ? (rnd(i, seed) - .5) * .15 : 0)); offs.push([Math.sin(an) * r, Math.cos(an) * r]); }
  else {                                                   // jittered grid over spread [width, depth], the leader's own spot left free
    const cols = Math.max(1, Math.round(Math.sqrt((n + 1) * sp[0] / sp[1]))), rows = Math.ceil((n + 1) / cols), cw = sp[0] / cols, ch = sp[1] / rows, cells = [];
    for (let r = 0; r < rows; r++) for (let q = 0; q < cols; q++) cells.push([(q + .5) * cw - sp[0] / 2, (r + .5) * ch - sp[1] / 2]);
    cells.sort((u, v) => Math.hypot(...u) - Math.hypot(...v)); cells.shift();
    for (let i = 0; i < n; i++) { const [x, z] = cells[i % cells.length]; offs.push([x + (vary ? (rnd(i, seed) - .5) * cw * .6 : 0), z + (vary ? (rnd(i, seed + 1) - .5) * ch * .6 : 0)]); }
  }
  const mats = {}, groupMat = (g, m) => {                  // a slightly different skin / colour per phase group
    if (!vary || g === 0) return m; const k = g + ":" + m.uuid;
    if (!mats[k]) { mats[k] = m.clone(); if (mats[k].color) { const h = {}; mats[k].color.getHSL(h); mats[k].color.setHSL(h.h, h.s, Math.max(0, Math.min(1, h.l * (1 + (rnd(g, seed + 7) - .5) * .35)))); } }
    return mats[k];
  };
  const bonesOf = o => { const b = []; o.traverse(x => { if (x.isBone) b.push(x); }); return b; };
  const M = [], drivers = [];
  for (let i = 0; i < n; i++) {
    const o = SkeletonUtils.clone(L.o), g = i % P, looks = []; o.matrixAutoUpdate = true;
    const matOf = x => { const lc = lookClone(x); if (!lc) return groupMat(g, x); looks.push({ E: lc.E, MU: lc.MU });   // a look-patched material: own uniforms
      if (vary && g && lc.c.color) { const h = {}; lc.c.color.getHSL(h); lc.c.color.setHSL(h.h, h.s, Math.max(0, Math.min(1, h.l * (1 + (rnd(g, seed + 7) - .5) * .35)))); }
      return lc.c; };
    o.traverse(m => { if (m.isMesh) { m.material = Array.isArray(m.material) ? m.material.map(matOf) : matOf(m.material); m.frustumCulled = false; } });
    const sc = vary ? 1 + (rnd(i, seed + 5) - .5) * .14 : 1; o.scale.setScalar(sc); scene.add(o);
    const mem = { o, g, sc, off: offs[i], yaw: vary ? (rnd(i, seed + 6) - .5) * .35 : 0, bones: bonesOf(o), looks, idx: i };
    const map = new Map(), par = (x, y) => { map.set(x, y); x.children.forEach((ch, j) => y.children[j] && par(ch, y.children[j])); }; par(L.o, o);
    mem.wear = WEAR.filter(w => w.body === L && w.bone && map.get(w.o)).map(w => ({ o: map.get(w.o), bone: map.get(w.bone), restInv: w.restInv }));
    mem.att = ATT.filter(at => at.body === L && at.bone).map(at => { const po = SkeletonUtils.clone(at.o); po.scale.multiplyScalar(sc); scene.add(po);
      po.traverse(x => { if (x.isMesh) x.frustumCulled = false; }); return { at, o: po, bone: map.get(at.bone) }; });
    if (c.layout === "ring" && c.faceIn !== false) mem.yawAbs = Math.atan2(-offs[i][0], -offs[i][1]);
    if (!drivers[g]) drivers[g] = { mem, mixer: new THREE.AnimationMixer(o), phase: g / P, speed: vary ? 1 + (g / Math.max(1, P - 1) - .5) * .16 : 1 };
    M.push(mem);
  }
  for (const m of M) m.src = drivers[m.g].mem === m ? null : drivers[m.g].mem.bones;
  // "lift": [1.5, 3] = copies hang in the air at those heights (above the leader); "emerge": {"t", "dur": 1.2, "order": "nearest",
  // "trail": "#39ff7a"} = the copies split off the leader one by one and glide out to their places, each with a flash
  if (c.lift) M.forEach((m, i) => { const l = [].concat(c.lift); m.lift = l.length > 1 ? lerp(l[0], l[1], rnd(i, seed + 21)) : l[0]; });
  if (c.emerge) { const ord = M.map((m, i) => i).sort((p, q) => c.emerge.order === "random" ? rnd(p, seed + 22) - rnd(q, seed + 22) : Math.hypot(...M[p].off) - Math.hypot(...M[q].off));
    ord.forEach((i, r) => { M[i].appear = r / Math.max(1, M.length) * (c.emerge.dur ?? 1.2);
      const sp_ = new THREE.Sprite(new THREE.SpriteMaterial({ map: puffTexture(), color: col(c.emerge.trail || 0x9fe8ff).multiplyScalar(2.5), transparent: true, depthWrite: false,
        blending: THREE.AdditiveBlending, toneMapped: false })); sp_.visible = false; sp_.userData.c = col(c.emerge.trail || 0x9fe8ff); scene.add(sp_); M[i].flash = sp_; }); }
  if (c.pile) {                                        // heap slots: 3 layers, the bottom ring widest, upper bodies lying across
    const R = c.pile.radius ?? 1.5, ga = Math.PI * (3 - Math.sqrt(5));
    const gap = (c.pile.gap || 0) * Math.PI / 180, gc = (c.pile.gapDir || 0) * Math.PI / 180;   // "gap": degrees left open toward "gapDir" (yaw)
    M.forEach((m, i) => { const layer = m.g % 3, r = Math.max(.25, (R - layer * .45) * (.45 + .55 * rnd(i, seed + 11)));
      const a0 = (i * ga) % (Math.PI * 2), an = gap ? gc + gap / 2 + a0 * (Math.PI * 2 - gap) / (Math.PI * 2) : a0;
      m.layer = layer; m.slot = { a: an, r, y: layer === 0 ? 0 : layer * .5 + rnd(i, seed + 12) * .25 }; });
    drivers.forEach((d, g) => { d.pileClip = [["Push_Loop", "Punch_Cross"], ["Crouch_Idle_Loop", "Melee_Hook"], ["Death01", "Hit_Knockback"]][g % 3][Math.floor(g / 3) % 2]; });
  }
  L.id = a.id; CROWDS.push({ L, M, drivers, c, seed });
  mark(a.id + " crowd");
}
function poseCrowds(st) {
  for (const cr of CROWDS) {
    const L = cr.L, vis = L.o.visible, cur = L.cur, cn = cur && (BOWACTS[cur.clip] ? (cur.base || BOWBASE[cur.clip] || "Idle_Loop") : cur.clip);   // IK poses: the copies play the base clip
    const clip = cn && CLIPS[cn] ? (L.rt ? rtClip(L.rt, cn) : CLIPS[cn]) : null;
    const pl = cr.c.pile; let pu = 0, pst = 0;
    if (pl && pl.t !== undefined) { pst = st - sceneTime(pl.t); pu = Math.max(0, Math.min(1, pst / Math.max(.05, sceneTime(pl.t + (pl.dur || 1.6)) - sceneTime(pl.t)))); }
    for (const d of cr.drivers) {
      d.mixer.stopAllAction();
      if (vis && pu > 0 && d.pileClip && CLIPS[d.pileClip]) {         // piling: each layer its own action, hanging on at the end
        const act = d.mixer.clipAction(L.rt ? rtClip(L.rt, d.pileClip) : CLIPS[d.pileClip]); act.reset().play();
        if (!/Loop/.test(d.pileClip)) { act.setLoop(THREE.LoopOnce); act.clampWhenFinished = true; }
        d.mixer.setTime(Math.max(0, pst) * d.speed + d.phase * .6); continue;
      }
      if (!vis || !clip) continue;
      const act = d.mixer.clipAction(clip), sp = (cur.speed || 1) * d.speed, loop = !(cur.once || !/Loop|Idle|Sprint|Gallop|Walk|Jog|Run/.test(cn));
      act.reset().play(); if (!loop) { act.setLoop(THREE.LoopOnce); act.clampWhenFinished = true; }
      const el = (L.lt ?? st) - (cur.tl ?? cur.t);              // the leader's own clock (a frozen leader freezes its copies)
      d.mixer.setTime(loop ? el * sp + d.phase * clip.duration : Math.max(0, el - d.phase * (cr.c.stagger ?? .5)) * sp);
    }
    const cv = cr.c.converge; let sq = 1;                    // "converge": the copies close in on the centre (a pile, a ring tightening)
    if (cv) { const t0 = sceneTime(cv.t), u = Math.max(0, Math.min(1, (st - t0) / Math.max(.05, sceneTime(cv.t + (cv.dur || 1.5)) - t0))); sq = 1 + ((cv.to ?? .35) - 1) * ease(u, "inout"); }
    if (cr.c.leader === false) { L.o.visible = false; for (const h of HELD[cr.L.id] || []) A[h].o.visible = false; }   // only the copies show
    for (const m of cr.M) {
      m.o.visible = vis; if (m.flash) m.flash.visible = false; if (!vis) { for (const a of m.att) a.o.visible = false; continue; }
      let ek = 1;
      if (cr.c.until !== undefined && st >= sceneTime(cr.c.until)) { m.o.visible = false; for (const a of m.att) a.o.visible = false; continue; }   // "until": the copies vanish
      if (m.appear !== undefined) { const age = st - sceneTime(cr.c.emerge.t) - m.appear; if (age < 0) { m.o.visible = false; for (const a of m.att) a.o.visible = false; continue; }
        ek = ease(Math.min(1, age / .45), "out");
        if (age < .4) { m.flash.visible = true; m.flash.position.set(L.o.position.x + m.off[0] * sq * ek, L.o.position.y + (m.lift || 0) * ek + L.size.y * .55, L.o.position.z + m.off[1] * sq * ek);
          // bright void: a crisp ragged burst in its own colour (a soft orange puff over cyan reads pink); dark: an additive flash
          const ov = overFx(cr.c.emerge), fm = m.flash.material; fm.blending = ov ? THREE.NormalBlending : THREE.AdditiveBlending;
          if (fm.map !== (ov ? flameTextureHard() : puffTexture())) { fm.map = ov ? flameTextureHard() : puffTexture(); fm.alphaTest = ov ? .5 : 0; fm.needsUpdate = true; }
          fm.color.copy(m.flash.userData.c).multiplyScalar(ov ? 1 : 2.5); if (ov) fm.color.lerp(new THREE.Color(1, .82, .35), .35);
          m.flash.scale.setScalar(L.size.y * (ov ? .45 + age * 1.4 : .5 + age * 2.2)); fm.opacity = 1 - age / .4; } }
      m.o.position.set(L.o.position.x + m.off[0] * sq * ek, L.o.position.y + (m.lift || 0) * ek, L.o.position.z + m.off[1] * sq * ek);
      m.o.rotation.y = (m.yawAbs ?? L.o.rotation.y) + m.yaw;
      // "regroup": {"t", "dur": .8, "around": id | "at": [x, y, z], "radius": 3.5, "lift": [1, 3], "start": 0, "arc": 360, "faceIn": true}
      // = the copies glide from their formation into a ring around a target (a squadron surrounding the giant before they strike)
      const rg = cr.c.regroup;
      if (rg && rg.t !== undefined) { const r0 = sceneTime(rg.t), u = (st - r0) / Math.max(.05, sceneTime(rg.t + (rg.dur ?? .8)) - r0);
        if (u > 0) { const e = ease(Math.min(1, u), rg.ease || "inout"), N_ = cr.M.length;
          const c0 = rg.at ? new THREE.Vector3(...rg.at) : rg.around && A[rg.around] ? A[rg.around].o.position.clone().setY(A[rg.around].o.position.y - (A[rg.around].hov || 0)) : L.o.position.clone();
          const an = THREE.MathUtils.degToRad((rg.start ?? 0) + (m.idx + .5) / N_ * (rg.arc ?? 360)), R = (rg.radius ?? 3.5) * (1 + (rnd(m.idx, cr.seed + 31) - .5) * (rg.jitter ?? .15));
          const lf = [].concat(rg.lift ?? 0), hy = lf.length > 1 ? lerp(lf[0], lf[1], rnd(m.idx, cr.seed + 32)) : lf[0];
          const tx = c0.x + Math.sin(an) * R, tz = c0.z + Math.cos(an) * R, ty = c0.y + hy;
          m.o.position.set(lerp(m.o.position.x, tx, e), lerp(m.o.position.y, ty, e), lerp(m.o.position.z, tz, e));
          if (rg.faceIn !== false) { const y0 = m.o.rotation.y, dy = Math.atan2(Math.sin(Math.atan2(c0.x - tx, c0.z - tz) - y0), Math.cos(Math.atan2(c0.x - tx, c0.z - tz) - y0)); m.o.rotation.y = y0 + dy * e; } } }
      if (pu > 0 && m.slot) {                            // move into the heap around the target ("on") or the actor's spot
        const c0 = pl.on && A[pl.on] ? A[pl.on].o.position : L.o.position, e = pu * pu * (3 - 2 * pu);
        const tx = c0.x + Math.sin(m.slot.a) * m.slot.r, tz = c0.z + Math.cos(m.slot.a) * m.slot.r;
        m.o.position.set(lerp(m.o.position.x, tx, e), lerp(m.o.position.y, c0.y + m.slot.y, e), lerp(m.o.position.z, tz, e));
        m.o.rotation.y = Math.atan2(c0.x - tx, c0.z - tz) + m.yaw + (m.layer === 2 ? Math.PI : 0) * e;
      }
      if (m.src) for (let i = 0; i < m.bones.length; i++) { m.bones[i].position.copy(m.src[i].position); m.bones[i].quaternion.copy(m.src[i].quaternion); }
      if (m.wear.length || m.att.length) {
        m.o.updateMatrixWorld(true); const inv = m.o.matrixWorld.clone().invert();
        for (const w of m.wear) { w.o.matrix.copy(inv.clone().multiply(w.bone.matrixWorld).multiply(w.restInv)); w.o.matrixWorldNeedsUpdate = true; }
        for (const a of m.att) { a.o.visible = a.at.o.visible; if (a.bone) placeAtt(a.at, a.bone, m.o.quaternion, a.o, m.sc); }
      }
    }
  }
}
const WHIPS = S.cams.map((c, i) => c.whip ? { i, ph: c.ph, t: c.t, d: c.tdur || (c.pos && c.pos.path ? 0 : c.dur) || .22, A: THREE.MathUtils.degToRad(c.angle || 80),
  axis: /up|down/.test(c.whip) ? "x" : "y", sgn: c.whip === "right" || c.whip === "down" ? -1 : 1 } : null).filter(Boolean);
function whipAngle(t) {
  for (const w of WHIPS) {
    if (!live(w)) continue;
    const h = w.d / 2;
    if (t >= w.t - h && t < w.t) { const u = (t - (w.t - h)) / h; return { axis: w.axis, ang: w.sgn * w.A * u * u }; }
    if (t >= w.t && t < w.t + h) { const u = (t - w.t) / h; return { axis: w.axis, ang: -w.sgn * w.A * (1 - u) * (1 - u) }; }
  }
  return null;
}
// ---- focus: depth (along the lens axis) of the shot's subject, eased between subjects ("rack": seconds, default .4)
function depthOf(p) { cam.updateMatrixWorld(); return Math.max(.3, -p.clone().applyMatrix4(cam.matrixWorldInverse).z); }
function keyFocus(k, t) {                              // the point a camera key is focused on, or null (= its look distance)
  if (!k) return null;
  const v = k.focus ?? (k.look && !Array.isArray(k.look) ? (k.look.actors || (k.look.actor ? [k.look.actor] : null)) : null);
  if (!v) return null;
  if (Array.isArray(v) && typeof v[0] === "number") return new THREE.Vector3(...v);
  const ids = [].concat(v).filter(id => A[id] && A[id].o.visible); if (!ids.length) return null;
  return ids.reduce((s_, id) => s_.add(ptAt({ actor: id, y: A[id].size.y * .62 }, t)), new THREE.Vector3()).multiplyScalar(1 / ids.length);
}
function focusDepth(t) {
  if (FOCUS) return depthOf(FOCUS);
  if (DOF.actor && A[DOF.actor]) return depthOf(ptAt({ actor: DOF.actor, y: DOF.y ?? A[DOF.actor].size.y * .62 }, t));
  if (DOF.distance) return DOF.distance;
  const K = camKeys(), k = K[CURKEY], p = keyFocus(k, t), d = p ? depthOf(p) : LOOKD;
  const rack = k && k.rack !== undefined ? k.rack : .4, prev = K[CURKEY - 1];
  if (k && CURKEY > 0 && (k.focus || !k.cut) && t - k.t < rack) {      // rack from the last subject (not on a plain hard cut)
    const p0 = keyFocus(prev, t), d0 = p0 ? depthOf(p0) : LOOKD, u = ease((t - k.t) / rack, "inout");
    return d0 + (d - d0) * u;
  }
  return d;
}
// the ending ("end"): {"type": "lunge", "actor": id, "by": "camera" | "actor", "dur": .4, "black": .12} = in the last "dur" s the
// camera dives at the actor (or the actor rushes the lens) and the picture goes black over the last "black" s;
// {"type": "black", "fade": .15} = only the cut to black. Video time (the end of the short), after any rewind.
const END = S.end && typeof S.end === "object" ? S.end : null;
function endFx(tv) {
  if (!END) return;
  const d = END.type === "black" ? (END.fade ?? .15) : (END.dur ?? .4), u = (tv - (DUR - d)) / d;
  if (END.type === "lunge" && u > 0 && A[END.actor] && A[END.actor].o.visible) {
    const ac = A[END.actor], e = Math.min(1, u) * Math.min(1, u);
    if (END.by === "actor") {
      const to = new THREE.Vector3(cam.position.x, ac.o.position.y, cam.position.z); ac.o.position.lerp(to, .78 * e); ac.o.updateMatrixWorld(true); drawAttach();
    } else { const tgt = ptAt({ actor: END.actor, y: ac.size.y * (ac.scl || 1) * .8 }, tv); cam.position.addScaledVector(tgt.sub(cam.position), .82 * Math.pow(e, .75)); }
  }
  const bl = END.type === "black" ? (END.fade ?? .15) : (END.black ?? .12);
  if (tv > DUR - bl) DIM = Math.min(DIM, Math.max(0, (DUR - tv) / bl));
}
function drawState(tv) {                               // pose the whole world at video time tv (no rendering)
  PHASE = REW && tv >= REW.T + REW.D ? 2 : 1; const t = vt(tv);
  REWK = REW && tv >= REW.T && tv < REW.T + REW.D ? Math.min(1, (tv - REW.T) / .08, (REW.T + REW.D - tv) / .08) : 0;
  const st = sceneTime(t);
  if (S.sets) applySet(setAt(t));
  HOTOVER = brightNow();                               // glows draw "over" on a bright backdrop, additive on a dark one
  for (const id in A) { poseActor(id, st); procUpdate(id, st); }
  if (!MEASURE) poseCrowds(st);
  drawAttach();
  drawCam(t); endFx(tv); cullNear(); muscleLod(); drawFx(t);
  if (bokeh) {                                         // focus on the subject (or a fixed distance)
    bokeh.uniforms.focus.value = focusDepth(t);
  }
  if (GRADE) { GRADE.uniforms.dim.value = DIM; GRADE.uniforms.rew.value = REWK; GRADE.uniforms.tm.value = tv; GRADE.uniforms.blink.value = BLINK;
    if (GASWASH) { GRADE.uniforms.wash.value.set(GASWASH.c.r, GASWASH.c.g, GASWASH.c.b, GASWASH.k); GRADE.uniforms.washDir.value.set(GASWASH.sd * .9, 0); }
    else GRADE.uniforms.wash.value.w = 0;
    if (REWB) REWB.style.opacity = REWK > 0 ? 1 : 0;
  }
}
// ------------------------------------------------------------------ motion blur: sub-frame averaging, only where things move fast
// Each output frame measures how far the picture moves during the shutter (camera turn / travel + every visible actor and
// projectile, in pixels). Slow frames render once; fast ones render N sub-frames across the shutter (N = blur length / px,
// max 12, whips up to 40 with a full-frame shutter) and average them; the sun's shadow map is drawn once per frame, not per
// sub-frame. "motionBlur": false switches it off; {"shutter": .5, "px": 8, "max": 12, "whipMax": 40, "min": 10} tunes it
// (min = pixels of motion before any blur; THREED_BLUR=0 in the environment = off for a quick test render).
const MB = S.motionBlur === false ? null : Object.assign({ shutter: .5, px: 12, max: 8, whipMax: 32, min: 12 }, typeof S.motionBlur === "object" ? S.motionBlur : {});
for (let i = 0; i < S.cams.length; i++) { const k = S.cams[i]; if (k.pos && k.pos.path) {
  const nx = S.cams.slice(i + 1).find(x => (x.ph || 0) === 0 || !k.ph || x.ph === k.ph), dur = k.dur || (nx ? nx.t - k.t : DUR - k.t);
  for (const v of [k.pos, k.look]) if (v && v.path) Object.assign(v, { t0: k.t, dur, ease: k.ease }); } }
const FPS = S.fps || 30, CUTS = S.cams.filter((c, i) => i && (c.cut || c.whip || c.push)).map(c => c.tv ?? c.t);
if (REW) CUTS.push(REW.T + REW.D);
mark("pre-blur"); window.__blur = { frames: 0, samples: 0, ms: 0, n: 0 };
function probes() {                                    // world points whose screen motion = the blur: actors, projectiles, the view
  const pts = [];
  for (const id in A) { const a = A[id], d = S.actors.find(x => x.id === id); if (!a.o.visible || d.wear) continue;
    pts.push(a.o.position.clone().setY(a.o.position.y + a.size.y * .55 * (a.scl || 1))); }
  for (const f of FX) if (f.ball && f.obj.visible) pts.push(f.ball.getWorldPosition(new THREE.Vector3()));
  for (const f of FX) if (f.flyer && f.flyer.visible) pts.push(f.flyer.position.clone());
  return pts;
}
function viewProbes() {                                // fixed points of the world in front of the lens (camera turning / travelling)
  const pts = [], fw = new THREE.Vector3(), r = new THREE.Vector3(), u = new THREE.Vector3();
  cam.updateMatrixWorld(); cam.getWorldDirection(fw); r.setFromMatrixColumn(cam.matrixWorld, 0); u.setFromMatrixColumn(cam.matrixWorld, 1);
  const D = Math.max(1, Math.min(LOOKD, 40)), th = Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)) * D;
  for (const [x, y] of [[0, 0], [-.6, -.6], [.6, -.6], [-.6, .6], [.6, .6]]) pts.push(cam.position.clone().addScaledVector(fw, D).addScaledVector(r, x * th * cam.aspect).addScaledVector(u, y * th));
  return pts;
}
const scr = (p, vp) => { const v = new THREE.Vector4(p.x, p.y, p.z, 1).applyMatrix4(vp); return v.w < .05 ? null : [v.x / v.w * W / 2, v.y / v.w * H / 2]; };
const vpNow = () => { cam.updateMatrixWorld(); return cam.projectionMatrix.clone().multiply(cam.matrixWorldInverse); };
function motionPx(lo, hi) {                            // how many pixels the picture moves between lo and hi
  MEASURE = true;
  drawState(hi); const vp1 = vpNow(), P1 = probes(), V = viewProbes();
  drawState(lo); const vp0 = vpNow(), P0 = probes(); MEASURE = false;
  let m = 0;
  const mv = (a, b) => { if (a && b) m = Math.max(m, Math.hypot(a[0] - b[0], a[1] - b[1])); };
  for (const q of V) mv(scr(q, vp0), scr(q, vp1));
  if (P0.length === P1.length) for (let i = 0; i < P0.length; i++) mv(scr(P0[i], vp0), scr(P1[i], vp1));
  return Math.min(m, W * 3);
}
let accRT = null, subRT = null, qCam, accQ, copyQ;
function initAcc() {
  accRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, depthBuffer: false });
  qCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const vs = "varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }";
  const mk = (fs, blend) => { const m = new THREE.ShaderMaterial({ uniforms: { tex: { value: null }, w: { value: 1 } }, vertexShader: vs, fragmentShader: fs,
    depthTest: false, depthWrite: false, transparent: !!blend, toneMapped: false });
    if (blend) Object.assign(m, { blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneFactor });
    const sc = new THREE.Scene(); sc.add(new THREE.Mesh(new THREE.PlaneGeometry(2, 2), m)); return { sc, m }; };
  accQ = mk("uniform sampler2D tex; uniform float w; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tex, vUv).rgb * w, w); }", true);
  copyQ = mk("uniform sampler2D tex; varying vec2 vUv; void main(){ gl_FragColor = vec4(texture2D(tex, vUv).rgb, 1.); }", false);
}
// ------------------------------------------------------------------ "viewport" wipe ("it's all CG"): {"type": "viewport", "t", "dur": 1.7,
// "dir": "up" | "down" | "left" | "right", "look": "random" (pastel per actor) | "clay" | "wire" | "normal", "floor": "#5b8482", "bg":
// "#3d3d3d", "seed": 3, "edge": "#ffffff"}: the scene drawn again as a 3D app's viewport (flat materials, no effects, grey backdrop)
// is wiped over the picture; put "end_pad" so the short cuts mid-wipe. No app chrome, no branding.
const VPF = FX.filter(f => f.type === "viewport"); let VPRT = null, VPFLOOR = null;
function vpAt(t) { for (const f of VPF) if ((!REW || live(f)) && t >= f.t && t < f.until) return f; return null; }
function renderVP(f) {
  if (!VPRT) { VPRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType }); VPFLOOR = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.MeshLambertMaterial({ color: col(f.floor || 0x5b8482) }));
    VPFLOOR.rotation.x = -Math.PI / 2; VPFLOOR.visible = false; scene.add(VPFLOOR); }
  const mine = new Set([cam, VPFLOOR, ...Object.values(A).map(a => a.o), ...CROWDS.flatMap(cr => cr.M.flatMap(m => [m.o, ...m.att.map(x => x.o)]))]);
  if (!f.mats) { f.mats = []; const hue = s_ => { let h = 0; for (const ch of s_) h = (h * 31 + ch.charCodeAt(0)) % 997; return h / 997; };
    const look = f.look || "random";
    for (const o of mine) { if (o === cam || o === VPFLOOR) continue; const id = Object.keys(A).find(k => A[k].o === o) || "copy";
      const base = look === "clay" ? new THREE.MeshLambertMaterial({ color: 0xd9d4cc }) : look === "wire" ? new THREE.MeshBasicMaterial({ color: col(f.wire || 0xe8e8e8), wireframe: true })
        : look === "normal" ? new THREE.MeshNormalMaterial() : new THREE.MeshLambertMaterial({ color: new THREE.Color().setHSL(hue(id + (f.seed ?? 3)), .35, .62) });
      o.traverse(m => { if (m.isMesh && !m.userData.cap) f.mats.push([m, base]); }); } }
  const saved = f.mats.map(([m]) => m.material); f.mats.forEach(([m, alt]) => { m.material = alt; });
  const hid = []; for (const o of scene.children) if (o.visible && !o.isLight && !mine.has(o)) { hid.push(o); o.visible = false; }
  VPFLOOR.material.color.copy(col(f.floor || 0x5b8482)); VPFLOOR.visible = true; const bg = scene.background, fog = scene.fog; scene.background = col(f.bg || 0x3d3d3d); scene.fog = null;
  renderer.setRenderTarget(VPRT); renderer.clear(); renderer.render(scene, cam); renderer.setRenderTarget(null);
  f.mats.forEach(([m], i) => { m.material = saved[i]; }); for (const o of hid) o.visible = true; VPFLOOR.visible = false; scene.background = bg; scene.fog = fog;
  const u = ease(Math.min(1, (vt(T_VP) - f.t) / Math.max(.05, f.dur ?? 1.7)), "inout"), d = f.dir || "up";
  GRADE.uniforms.tVP.value = VPRT.texture; GRADE.uniforms.vpEdge.value.copy(col(f.edge || 0xffffff));
  GRADE.uniforms.vp.value.set(1, d === "up" || d === "right" ? u : 1 - u, d === "left" || d === "right" ? 1 : 0, d === "up" || d === "right" ? 1 : -1);
}
let T_VP = 0;
function vpPass(t) { if (!GRADE || !VPF.length) return; T_VP = t; const f = vpAt(vt(t)); if (f) renderVP(f); else GRADE.uniforms.vp.value.x = 0; }
function draw(t) {
  if (!MB || WARM) { drawState(t); vpPass(t); composer.render(); return; }   // warm-up only compiles shaders: no blur sub-frames
  drawState(t); const whip = WHIP, sh = (whip ? 1 : MB.shutter) / FPS;
  let lo = Math.max(0, t - sh / 2), hi = Math.min(DUR, t + sh / 2);
  for (const c of CUTS) { if (c <= t && c > lo) lo = c; if (c > t && c <= hi) hi = c - 1e-4; }   // never blend across a cut
  const px = hi - lo > 1e-4 ? motionPx(lo, hi) : 0;
  const n = px < MB.min ? 1 : Math.min(whip ? MB.whipMax : MB.max, Math.max(2, Math.ceil(px / MB.px)));
  if (n === 1) { drawState(t); vpPass(t); composer.render(); return; }
  if (!accRT) initAcc();
  if (!subRT) subRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType });
  window.__blur.frames++; window.__blur.samples += n;
  // the sub-frames draw ONLY the 3D scene (linear HDR) and are averaged; outline, depth of field, the overlay, tone mapping
  // and the grade then run ONCE on the average, posed at the frame's own time (each sub-frame ran every pass before: the
  // DOF depth render + bokeh per sub-frame was most of a blurred frame's cost)
  renderer.setRenderTarget(accRT); renderer.setClearColor(0x000000, 0); renderer.clear();
  for (let i = 0; i < n; i++) {
    drawState(lo + (hi - lo) * (i + .5) / n);
    renderer.shadowMap.autoUpdate = i === 0; renderer.shadowMap.needsUpdate = i === 0;
    renderer.setRenderTarget(subRT); renderer.clear(); renderer.render(scene, cam);
    accQ.m.uniforms.tex.value = subRT.texture; accQ.m.uniforms.w.value = 1 / n;
    const ac = renderer.autoClear; renderer.autoClear = false; renderer.setRenderTarget(accRT); renderer.render(accQ.sc, qCam); renderer.autoClear = ac;
  }
  drawState(t); renderer.shadowMap.autoUpdate = false; vpPass(t);
  copyQ.m.uniforms.tex.value = accRT.texture; renderer.setRenderTarget(composer.readBuffer); renderer.render(copyQ.sc, qCam);
  RP.enabled = false; composer.render(); RP.enabled = true; renderer.shadowMap.autoUpdate = true;
}
window.__timelines = window.__timelines || {};
const tl = gsap.timeline({ paused: true });
let T = -1;
const clock = { get t() { return T; }, set t(v) { if (v !== T) { T = v; const t0 = performance.now(); draw(v); window.__blur.ms += performance.now() - t0; window.__blur.n++; } } };
tl.fromTo(clock, { t: 0 }, { t: DUR, duration: DUR, ease: "none" }, 0);
for (const c of S.captions || []) {
  // pop in, then a hard hide: a fade tween overlapping a very short caption's pop left it half-visible for the rest of the video
  if (S.captionAnim === "cut") tl.set(c.id, { opacity: 1 }, c.t);    // subtitle / story captions: a hard swap, no pop
  else tl.fromTo(c.id, { opacity: 0, scale: .85 }, { opacity: 1, scale: 1, duration: Math.min(.1, Math.max(.02, (c.until - c.t) * .5)), ease: "back.out(3)", immediateRender: false }, c.t);
  tl.set(c.id, { opacity: 0 }, c.until);
}
mark("pre-decals"); for (const id of HOLE_ACTORS) patchHoles(id);
for (const f of FX) if (f.type === "print") { PHASE = f.ph || 1; buildPrint(f); }
for (const f of FX) if (DECAL_SIZE[f.type]) { PHASE = f.ph || 1; buildDecal(f); } mark("decals");   // after every helper exists (poses the actor + camera at the hit)
PHASE = 1;
mark("x");
// meters beside an actor: pick the frame column (screen x) where the bar overlaps the fewest actors, at the meter's start
function screenRect(ac) {
  const b = new THREE.Box3().setFromObject(ac.o), xs = [], ys = [];
  for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) { const q = new THREE.Vector3(x, y, z).project(cam); if (q.z < 1) { xs.push(q.x); ys.push(q.y); } }
  return xs.length ? [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)] : null;
}
for (const f of FX) if (f.type === "meter" && typeof f.at === "string" && A[f.at]) {
  drawState((f.tv ?? f.t) + .3); cam.updateMatrixWorld();
  const ac = A[f.at], base = ac.o.position.clone().add(camRight().multiplyScalar(halfW(ac) + (f.gap ?? .45) + (f.width || .35) / 2)); base.y = 0;
  const q0 = base.clone().project(cam), top = base.clone(); top.y += f.hgt; const qt = top.clone().project(cam);
  const hw = Math.max(.06, (f.width || .35) / (pxM(base) * W)), rects = Object.entries(A).filter(([id, a]) => a.o.visible && !S.actors.find(x => x.id === id).wear && !S.actors.find(x => x.id === id).attach).map(([, a]) => screenRect(a)).filter(Boolean);
  const cost = x => rects.reduce((c_, r) => c_ + Math.max(0, Math.min(x + hw, r[1]) - Math.max(x - hw, r[0])) * Math.max(0, Math.min(Math.max(q0.y, qt.y), r[3]) - Math.max(Math.min(q0.y, qt.y), r[2])), 0);
  const cands = [q0.x, -q0.x, .6, -.6, .5, -.5, .4, -.4, .3, -.3].map(x => Math.max(-.6, Math.min(.6, x)));
  f.slotX = cands.reduce((b_, x) => cost(x) < cost(b_) - 1e-4 ? x : b_, cands[0]);
}
PHASE = 1;
mark("setup");
// warm-up: draw once at every moment something new starts (each clip baked, each shader / text / outline compiled) so the
// first real frames are as fast as the rest - the renderer measures the first frames to pick how many workers it runs
WARM = true;
for (const t of [...new Set([...S.acts.map(c => c.t0 ?? c.t), ...S.fx.map(f => f.t + .25), ...S.cams.map(c => c.t + .05)])].filter(t => t >= 0 && t < DUR)) draw(t);
WARM = false;
try { await Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 8000))]); } catch (e) {}   // caption font loaded before frame 0
draw(0); mark("first frame"); Object.assign(window.__blur, { frames: 0, samples: 0, ms: 0, n: 0 });
window.__gpuSync = () => { const g = renderer.getContext(), p = new Uint8Array(4); g.readPixels(0, 0, 1, 1, g.RGBA, g.UNSIGNED_BYTE, p); };
window.__threed = { renderer, A, CLIPS, scene, cam, FX, projState, sceneTime, camKeys, vt, get PHASE() { return PHASE; } };   // for debugging in a browser console
// check: how much of the frame is the world (floor / backdrop / sky) vs actors, props and effects ("EMPTY FRAME")
// check: where each visible character's eyes are on the 1080 x 1920 frame (CAPTION ON FACE uses the real pose: a lean, a crouch)
window.__heads = tv => {
  drawState(tv); cam.updateMatrixWorld(); const out = {};
  for (const id in A) { const a = A[id]; if (!a.o.visible || a.def.wear || a.def.attach) continue;
    if (!a.bones) { a.bones = {}; a.inner.traverse(n => { if (n.isBone) a.bones[n.name.toLowerCase()] = n; }); }
    const hb = a.bones.head; if (!hb) continue; a.o.updateMatrixWorld(true);
    const k = a.size.y / 1.8 * (a.scl || 1), p = _wp(hb), e = p.clone().add(new THREE.Vector3(0, .08 * k, 0)).project(cam);
    if (e.z > 1 || e.z < -1) continue;
    out[id] = [Math.round((e.x + 1) / 2 * W), Math.round((1 - e.y) / 2 * H), Math.round(.12 * k / pxM(p))]; }
  return out;
};
window.__coverage = tv => {
  drawState(tv); const w = 135, h = 240, rt = new THREE.WebGLRenderTarget(w, h), bg = scene.background, fog = scene.fog;
  const hid = []; scene.traverse(o => { if (o.userData.world && o.visible) hid.push(o); }); hid.forEach(o => { o.visible = false; });
  scene.background = null; scene.fog = null; const cc = renderer.getClearColor(new THREE.Color()), ca = renderer.getClearAlpha(), ac = renderer.autoClear;
  renderer.setRenderTarget(rt); renderer.setClearColor(0x000000, 1); renderer.clear(); renderer.render(scene, cam);
  renderer.autoClear = false; renderer.clearDepth(); renderer.render(OVER, cam); renderer.autoClear = ac;
  const px = new Uint8Array(w * h * 4); renderer.readRenderTargetPixels(rt, 0, 0, w, h, px);
  renderer.setRenderTarget(null); renderer.setClearColor(cc, ca); scene.background = bg; scene.fog = fog; hid.forEach(o => { o.visible = true; }); rt.dispose();
  let n = 0; for (let i = 0; i < px.length; i += 4) if (Math.max(px[i], px[i + 1], px[i + 2]) > 1) n++;
  return n / (w * h);
};
window.__timelines["main"] = tl;
