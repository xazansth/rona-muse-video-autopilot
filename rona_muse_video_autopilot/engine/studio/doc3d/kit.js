// doc3d CASE FILE kit: realistic lamp-lit props for night interiors / exteriors + PBR materials (Poly Haven CC0 textures, copied
// into assets/tex/<id>/ by the build) + Poly Haven CC0 models ("kind": "ph"). Every hero object (contract + wax seal, documents,
// poker chips, ID badge, phone, handcuffs, briefcase, cash, ticket...) is drawn here in code; the texts on them are the script's.
// makeKit(spec, ctx) -> THREE.Object3D | undefined (an unknown kind: props.js tries its own kinds).
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { cash, moneybag } from "./money.js";
import { airliner } from "./airliner.js";                           // a generic rear-engined tri-jet (no livery), aft airstair
import { car } from "./cars.js";                                    // generic 1960s-70s sedans / wagons / taxis
import { pineTree } from "./trees.js";                              // needle-card conifers with real bark
import { CLUTTER } from "./clutter.js";

const L1 = 1;                                                       // layer 1: light cones / rain (out of the DOF depth pass)

// ------------------------------------------------------------------ materials
const TEXP = new Map();
function loadTex(url, srgb) {
  const k = url + (srgb ? "|s" : "");
  if (!TEXP.has(k)) TEXP.set(k, new THREE.TextureLoader().loadAsync(url).then(t => {
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t;
  }).catch(() => null));
  return TEXP.get(k);
}
// planar UVs in metres (by face normal) from the geometry's own coordinates: a texture tiles the same on every box / wall
// piece, so walls built from segments around a window stay continuous
export function boxUV(geo, size = 1, off = [0, 0, 0]) {
  const P = geo.attributes.position, N = geo.attributes.normal, uv = new Float32Array(P.count * 2);
  for (let i = 0; i < P.count; i++) {
    const x = P.getX(i) + off[0], y = P.getY(i) + off[1], z = P.getZ(i) + off[2], nx = Math.abs(N.getX(i)), ny = Math.abs(N.getY(i)), nz = Math.abs(N.getZ(i));
    let u, v; if (ny >= nx && ny >= nz) { u = x; v = z; } else if (nx >= nz) { u = z; v = y; } else { u = x; v = y; }
    uv[i * 2] = u / size; uv[i * 2 + 1] = v / size;
  }
  geo.setAttribute("uv", new THREE.BufferAttribute(uv, 2)); return geo;
}
// a material from a doc.json value: "#hex" | "<texture id>" | {"tex": "<id>", "size": metres per tile (boxUV) | "repeat": n | [u, v],
//   "color": tint, "rough": 1, "normal": 1, "metal": 0, "rot": deg, "env": .6}
export async function pbr(ctx, spec, dflt = {}) {
  if (spec === undefined || spec === null) spec = {};
  if (typeof spec === "string") spec = spec.startsWith("#") ? { color: spec } : { tex: spec };
  const o = Object.assign({}, dflt, spec), id = o.tex || o.id;
  const maps = (ctx.DOC.assets?.tex || {})[id];
  const m = new THREE.MeshStandardMaterial({ color: o.color || (maps ? "#ffffff" : dflt.color || "#8a8580"), roughness: o.rough ?? .8, metalness: o.metal ?? 0,
    envMapIntensity: o.env ?? .6, side: o.side || THREE.FrontSide });
  if (!id || !maps) return m;
  const rep = Array.isArray(o.repeat) ? o.repeat : o.repeat !== undefined ? [o.repeat, o.repeat] : [1 / (o.size ?? 1.5), 1 / (o.size ?? 1.5)];
  const one = async (name, srgb) => { const b = await loadTex(`assets/tex/${id}/${name}.jpg`, srgb); if (!b) return null; const t = b.clone();
    t.repeat.set(rep[0], rep[1]); t.rotation = THREE.MathUtils.degToRad(o.rot || 0); if (o.offset) t.offset.set(o.offset[0], o.offset[1]); t.needsUpdate = true; return t; };
  m.map = await one("diff", true);
  if (maps.includes("nor")) { m.normalMap = await one("nor"); const n = o.normal ?? 1; m.normalScale.set(n, n); }
  if (maps.includes("rough")) { m.roughnessMap = await one("rough"); m.roughness = o.rough ?? 1; }
  return m;
}
export const std = (color, o = {}) => new THREE.MeshStandardMaterial(Object.assign({ color, roughness: .6, metalness: 0, envMapIntensity: .6 }, o));
export const metal = (color = "#c9c4b8", rough = .28) => std(color, { metalness: 1, roughness: rough, envMapIntensity: 1.1 });
const brass = () => metal("#b08a4a", .32);
const glowMat = (color, k = 3) => new THREE.MeshStandardMaterial({ color: "#000000", emissive: color, emissiveIntensity: k, roughness: 1 });
export function canvasTex(w, h, draw, srgb = true) {
  const c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d"); draw(g, w, h);
  const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const rbox = (w, h, d, r, mat) => new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, Math.max(1e-4, Math.min(r, w / 2 - 1e-4, h / 2 - 1e-4, d / 2 - 1e-4))), mat);
const bx = (w, h, d, mat) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat);
const cyl = (r0, r1, h, mat, seg = 24) => new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, h, seg), mat);
const put = (o, x = 0, y = 0, z = 0) => { o.position.set(x, y, z); return o; };
const noCast = o => { o.traverse(m => { m.userData.noCast = true; }); return o; };
function rnd(seed) { let a = (seed >>> 0) || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function paperNoise(g, w, h, a = .035, seed = 3) { const R = rnd(seed); for (let i = 0; i < w * h / 90; i++) { g.fillStyle = `rgba(70,55,30,${R() * a})`; g.fillRect(R() * w, R() * h, 1 + R() * 2, 1 + R() * 2); } }
function wrapText(g, text, maxW) { const out = []; let cur = ""; for (const w of String(text).split(/\s+/)) { const t = cur ? cur + " " + w : w; if (g.measureText(t).width > maxW && cur) { out.push(cur); cur = w; } else cur = t; } if (cur) out.push(cur); return out; }

// ------------------------------------------------------------------ lights you can see: a lamp = a light + its fixture + its cone in the haze
export function cone(from, to, o = {}) {                                // the soft volumetric cone (same look as sets.js beam)
  const len = o.len ?? Math.max(.5, new THREE.Vector3(...from).distanceTo(new THREE.Vector3(...to)) * 1.15), r = o.radius ?? len * Math.tan(THREE.MathUtils.degToRad(o.angle ?? 30)) * .9;
  const g = new THREE.CylinderGeometry(o.radius0 ?? .03, r, len, 48, 1, true); g.translate(0, -len / 2, 0); g.rotateX(-Math.PI / 2);
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    uniforms: { color: { value: new THREE.Color(o.color || "#ffd9a0") }, alpha: { value: o.alpha ?? .1 }, len: { value: len } },
    vertexShader: "varying float vD;varying vec3 vN;varying vec3 vV;uniform float len;void main(){vD=clamp(-position.z/len,0.,1.);vec4 mv=modelViewMatrix*vec4(position,1.);vN=normalize(normalMatrix*normal);vV=normalize(-mv.xyz);gl_Position=projectionMatrix*mv;}",
    fragmentShader: "uniform vec3 color;uniform float alpha;varying float vD;varying vec3 vN;varying vec3 vV;void main(){float edge=pow(abs(dot(vN,vV)),1.3);float a=alpha*edge*pow(1.-vD,1.2)*smoothstep(0.,.05,vD);gl_FragColor=vec4(color*a,a);}" });
  const mesh = new THREE.Mesh(g, m); mesh.layers.set(L1); mesh.userData.noCast = true;
  mesh.position.set(...from); mesh.lookAt(new THREE.Vector3(...to)); mesh.rotateY(Math.PI);
  return mesh;
}
// a spot light pointing from p (local) along dir; shadow + optional cone
function spot(g, o, p, aim, dflt) {
  const s = new THREE.SpotLight(o.color || dflt.color, o.int ?? dflt.int, o.dist ?? dflt.dist ?? 0, THREE.MathUtils.degToRad(o.angle ?? dflt.angle), o.pen ?? dflt.pen ?? .55, 2);
  s.position.set(...p); s.target.position.set(...aim); g.add(s); g.add(s.target);
  if (o.shadow ?? dflt.shadow ?? true) { s.castShadow = true; s.shadow.mapSize.set(o.shadowRes ?? 1024, o.shadowRes ?? 1024); s.shadow.bias = -.0002; s.shadow.normalBias = .015; s.shadow.radius = o.soft ?? 5; s.shadow.blurSamples = 10; s.shadow.camera.near = .02; }
  const ca = o.cone ?? dflt.cone ?? 0;
  if (ca > 0) g.add(cone(p, aim, { angle: o.angle ?? dflt.angle, alpha: ca, color: o.color || dflt.color, len: o.coneLen }));
  return s;
}

// banker's lamp: brass base + stem, the green glass shade (opal inside), a warm pool on the desk
function banker(s) {
  const g = new THREE.Group(), k = s.size ?? 1;
  const b = brass();
  g.add(put(cyl(.085 * k, .095 * k, .02 * k, b, 40), 0, .01 * k, 0));
  g.add(put(cyl(.012 * k, .014 * k, .30 * k, b), 0, .17 * k, -.02 * k));
  const arm = put(bx(.012 * k, .012 * k, .07 * k, b), 0, .31 * k, .0); g.add(arm);
  const sg = new THREE.Group(); sg.position.set(0, .335 * k, .02 * k); sg.rotation.x = .12; g.add(sg);
  const L = .30 * k, R = .068 * k;
  const shell = new THREE.CylinderGeometry(R, R, L, 40, 1, true, 0, Math.PI); shell.rotateZ(Math.PI / 2);   // the top half, axis along x
  const green = new THREE.MeshPhysicalMaterial({ color: s.shade || "#0f4a2a", roughness: .12, clearcoat: 1, clearcoatRoughness: .05, envMapIntensity: 1.2,
    emissive: s.shade || "#0f4a2a", emissiveIntensity: s.on === false ? 0 : (s.glowShade ?? .55), side: THREE.FrontSide });
  const inner = new THREE.MeshStandardMaterial({ color: "#f3ead6", emissive: "#ffe7bd", emissiveIntensity: s.on === false ? 0 : 1.0, roughness: .5, side: THREE.BackSide });
  sg.add(noCast(new THREE.Mesh(shell, green))); sg.add(noCast(new THREE.Mesh(shell.clone(), inner)));
  for (const x of [-L / 2, L / 2]) { const cap = new THREE.Mesh(new THREE.CircleGeometry(R, 32, 0, Math.PI), green); cap.rotation.y = x < 0 ? -Math.PI / 2 : Math.PI / 2; cap.rotation.z = 0; cap.position.x = x; sg.add(noCast(cap)); }
  sg.add(noCast(put(new THREE.Mesh(new THREE.SphereGeometry(.022 * k, 16, 12), glowMat("#ffe2b0", s.on === false ? 0 : 6)), 0, .02 * k, 0)));
  const chain = put(cyl(.0015 * k, .0015 * k, .09 * k, b, 6), .07 * k, -.05 * k, .05 * k); sg.add(chain);
  sg.add(put(new THREE.Mesh(new THREE.SphereGeometry(.006 * k, 10, 8), b), .07 * k, -.095 * k, .05 * k));
  if (s.on !== false) {
    spot(g, s, [0, .33 * k, .03 * k], [0, -1, .12 * k], { color: "#ffd9a3", int: .9, angle: 62, pen: .7, dist: 6, cone: 0 });
    const pl = new THREE.PointLight(s.color || "#ffd6a0", s.fill ?? .18, 3, 2); pl.position.set(0, .3 * k, .05 * k); g.add(pl);
  }
  return g;
}
// a pendant: cord + a conical shade + a bulb, light straight down, its cone in the haze (interrogation rooms, offices, lobbies)
function pendant(s) {
  const g = new THREE.Group(), drop = s.drop ?? .8;
  g.add(put(cyl(.004, .004, drop, std("#111"), 6), 0, drop / 2 + .12, 0));
  const shM = new THREE.MeshStandardMaterial({ color: s.shadeColor || "#2a2c2e", roughness: .45, metalness: .6, side: THREE.DoubleSide });
  const shade = new THREE.Mesh(new THREE.CylinderGeometry(.035, (s.r ?? .22), .17, 40, 1, true), shM); shade.position.y = .05; g.add(noCast(shade));
  const inn = new THREE.Mesh(new THREE.CylinderGeometry(.034, (s.r ?? .22) - .004, .165, 40, 1, true), new THREE.MeshStandardMaterial({ color: "#efe6d6", emissive: s.color || "#ffd59c", emissiveIntensity: s.on === false ? 0 : .8, side: THREE.BackSide }));
  inn.position.y = .05; g.add(noCast(inn));
  g.add(put(cyl(.04, .04, .05, std("#222", { metalness: .5 }), 16), 0, .14, 0));
  g.add(noCast(put(new THREE.Mesh(new THREE.SphereGeometry(.045, 16, 12), glowMat(s.color || "#ffe0aa", s.on === false ? 0 : 8)), 0, .0, 0)));
  if (s.on !== false) spot(g, s, [0, -.02, 0], [0, -3, 0], { color: "#ffd8a0", int: 14, angle: 38, pen: .6, dist: 12, cone: .1 });
  return g;
}
// a street lamp (procedural): pole, arm, head; a warm pool on the ground and a cone in the fog
function streetlamp(s) {
  const g = new THREE.Group(), h = s.h ?? 4.6, arm = s.arm ?? .9, mt = std("#1d1f21", { roughness: .45, metalness: .7 });
  g.add(put(cyl(.06, .09, h, mt, 16), 0, h / 2, 0)); g.add(put(cyl(.14, .16, .35, mt, 16), 0, .175, 0));
  const a = put(cyl(.03, .03, arm, mt, 10), arm / 2, h - .05, 0); a.rotation.z = Math.PI / 2; g.add(a);
  const head = put(new THREE.Mesh(new THREE.CylinderGeometry(.08, .26, .2, 24, 1), mt), arm, h - .1, 0); g.add(head);
  g.add(noCast(put(new THREE.Mesh(new THREE.CylinderGeometry(.23, .23, .02, 24), glowMat(s.color || "#ffcf8a", s.on === false ? 0 : 7)), arm, h - .205, 0)));
  if (s.on !== false) {
    spot(g, s, [arm, h - .24, 0], [arm, 0, 0], { color: "#ffc982", int: 260, angle: 46, pen: .55, dist: 30, cone: .085 });
    const pl = new THREE.PointLight(s.color || "#ffc982", s.halo ?? 3, 4, 2); pl.position.set(arm, h - .35, 0); g.add(pl);
  }
  return g;
}
// a floodlight on a mast (an airport apron at night)
function floodlight(s) {
  const g = new THREE.Group(), h = s.h ?? 9, mt = std("#2a2c2e", { roughness: .5, metalness: .6 });
  g.add(put(cyl(.1, .14, h, mt, 12), 0, h / 2, 0));
  const hd = put(bx(1.0, .35, .25, mt), 0, h + .15, 0); g.add(hd);
  for (const x of [-.3, 0, .3]) g.add(noCast(put(bx(.26, .22, .02, glowMat(s.color || "#fff1d6", s.on === false ? 0 : 6)), x, h + .15, .13)));
  if (s.on !== false) spot(g, s, [0, h + .1, .2], s.aim || [0, 0, 8], { color: "#f3ecdf", int: 900, angle: 40, pen: .5, dist: 60, cone: .07 });
  return g;
}

// ------------------------------------------------------------------ furniture
async function desk(s, ctx) {
  const g = new THREE.Group(), w = s.w ?? 1.5, d = s.d ?? .75, h = s.h ?? .76;
  const wood = await pbr(ctx, s.tex ?? s.color ?? "#4a2e1c", { size: .9, rough: .9 });
  const dark = std(s.trim || "#1d130c", { roughness: .7 });
  const top = bx(w, .04, d, wood); boxUV(top.geometry, 1, [0, h, 0]); top.position.y = h - .02; g.add(top);
  const ped = (x) => { const p = bx(.42, h - .04, d - .04, wood); boxUV(p.geometry, 1); p.position.set(x, (h - .04) / 2, 0); g.add(p);
    for (let i = 0; i < 3; i++) { const dr = bx(.38, (h - .1) / 3 - .02, .012, wood); boxUV(dr.geometry, 1, [x, i, 0]); dr.position.set(x, .05 + (i + .5) * ((h - .1) / 3), (d - .04) / 2 + .004); g.add(dr);
      const hd = put(bx(.08, .012, .014, brass()), x, .05 + (i + .5) * ((h - .1) / 3), (d - .04) / 2 + .016); g.add(hd); } };
  if (s.pedestals !== 1) ped(-w / 2 + .21); ped(w / 2 - .21);
  const mp = bx(w - .84, .42, .02, wood); boxUV(mp.geometry, 1); mp.position.set(0, h - .25, -d / 2 + .06); g.add(mp); g.userData.top = h + (s.blotter !== false ? .004 : 0);
  g.add(put(bx(w - .02, .012, d - .02, dark), 0, h - .046, 0));
  if (s.blotter !== false) { const bl = put(bx(.62, .004, .44, std(s.blotter || "#2a2a22", { roughness: .95 })), 0, h + .002, .06); g.add(bl); }
  return g;
}
// a long counter (a ticket counter, a bank teller line): panelled front, a top, a sign above it
async function counter(s, ctx) {
  const g = new THREE.Group(), w = s.w ?? 4, d = s.d ?? .7, h = s.h ?? 1.05;
  const front = await pbr(ctx, s.tex ?? s.color ?? "#5b3a24", { size: 1.2 }), top = await pbr(ctx, s.top ?? "#cfc6b4", { size: 1.2, rough: .35 });
  const body = bx(w, h - .04, d, front); boxUV(body.geometry, 1); body.position.y = (h - .04) / 2; g.add(body);
  const t = bx(w + .08, .04, d + .1, top); boxUV(t.geometry, 1); t.position.y = h - .02; g.add(t); g.userData.top = h;
  g.add(put(bx(w + .02, .06, d + .02, std("#151210")), 0, .03, 0));
  for (let x = -w / 2 + .6; x < w / 2 - .3; x += 1.2) g.add(put(bx(.02, h - .2, .01, std("#2a1d13")), x, h / 2, d / 2 + .005));
  // round 3: the front is no longer one panel texture repeated - ticket positions every ~1.8 m with a lighter inset panel, a brass
  // position number, a fascia band under the top, a dark kick plate and a brass foot rail on stand-offs
  if (s.stations !== false) {
    const inset = std(s.inset || "#5e4430", { roughness: .5 }), brass = metal("#b8955a", .35), fas = std(s.fascia || "#1e1712", { roughness: .5 });
    g.add(put(bx(w + .01, .09, .012, fas), 0, h - .1, d / 2 + .008));
    g.add(put(bx(w + .01, .12, .012, std("#121010", { roughness: .7 })), 0, .1, d / 2 + .008));
    const ns = Math.max(1, Math.round(w / 1.8)), sw = w / ns;
    for (let i = 0; i < ns; i++) {
      const x = -w / 2 + sw * (i + .5);
      g.add(put(bx(sw * .62, h * .42, .012, inset), x, h * .5, d / 2 + .01));
      const num = sign3d({ text: String(i + 1), w: .09, h: .09, bg: "#b8955a", fg: "#1a120a", glow: 0 }); num.position.set(x, h * .79, d / 2 + .02); g.add(num);
    }
    const rail = cyl(.016, .016, w - .2, brass, 16); rail.rotation.z = Math.PI / 2; rail.position.set(0, .16, d / 2 + .12); g.add(rail);
    const nb = Math.max(1, Math.round((w - .6) / 1.5));
    for (let k = 0; k <= nb; k++) { const b = cyl(.01, .01, .13, brass, 10); b.rotation.x = Math.PI / 2; b.position.set(-w / 2 + .3 + k * (w - .6) / nb, .16, d / 2 + .06); g.add(b); }
  }
  if (s.sign) { const sg = sign3d({ text: s.sign, w: s.signW ?? Math.min(2.4, w * .6), h: .34, bg: s.signBg || "#101418", fg: s.signFg || "#e9e4d8", glow: s.signGlow ?? 1.2 });
    sg.position.set(0, s.signY ?? 2.3, -d / 2 + .02); g.add(sg); }
  return g;
}
// an airliner seat row (3 seats): cushions, backs, white headrest covers, armrests, metal legs
function seats(s) {
  const g = new THREE.Group(), n = s.n ?? 3, sw = .5, fab = new THREE.MeshPhysicalMaterial({ color: s.color || "#7a2f22", roughness: .9, sheen: .6, sheenRoughness: .7, sheenColor: new THREE.Color("#ffffff") });
  const cover = std(s.cover || "#e9e3d6", { roughness: .9 }), arm = std("#3a3632", { roughness: .5, metalness: .2 }), leg = metal("#8d8a85", .4);
  for (let i = 0; i < n; i++) {
    const x = (i - (n - 1) / 2) * sw;
    g.add(put(rbox(sw - .04, .12, .5, .04, fab), x, .44, 0));
    const back = rbox(sw - .04, .72, .12, .05, fab); back.position.set(x, .82, -.24); back.rotation.x = -(s.recline ?? .2); g.add(back);
    const hr = rbox(sw - .1, .2, .125, .03, cover); hr.position.set(x, 1.1, -.29); hr.rotation.x = -(s.recline ?? .2); g.add(hr);
  }
  for (let i = 0; i <= n; i++) { const x = (i - n / 2) * sw; g.add(put(bx(.05, .06, .42, arm), x, .62, -.02)); g.add(put(bx(.03, .2, .03, arm), x, .52, .14)); }
  for (const x of [-(n * sw) / 2 + .1, (n * sw) / 2 - .1]) for (const z of [-.18, .16]) g.add(put(cyl(.02, .02, .38, leg, 8), x, .19, z));
  return g;
}

// ------------------------------------------------------------------ hero objects
// paper texture with typed / handwritten text (the member's own words) - shared by note / ticket / contract / docs
function sheetTex(o) {
  const W = 1024, H = Math.round(1024 * o.h / o.w);
  return canvasTex(W, H, (g) => {
    g.fillStyle = o.paper || "#ece5d3"; g.fillRect(0, 0, W, H); paperNoise(g, W, H, .04, o.seed || 3);
    const vg = g.createRadialGradient(W / 2, H / 2, W * .2, W / 2, H / 2, W * .8); vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(90,70,40,.12)"); g.fillStyle = vg; g.fillRect(0, 0, W, H);
    if (o.lined) { g.strokeStyle = "rgba(70,110,170,.35)"; g.lineWidth = 2; for (let y = 170; y < H; y += 62) { g.beginPath(); g.moveTo(0, y); g.lineTo(W, y); g.stroke(); } g.strokeStyle = "rgba(190,60,60,.35)"; g.beginPath(); g.moveTo(120, 0); g.lineTo(120, H); g.stroke(); }
    const ink = o.ink || (o.hand ? "#1d2a4a" : "#26221d"), font = o.font || (o.hand ? "Caveat" : "Special Elite");
    let y = o.top ?? 120;
    if (o.header) { g.fillStyle = o.headerBg || "#1e2a24"; g.fillRect(0, 0, W, 110); g.fillStyle = o.headerFg || "#e8e2d2"; g.font = `600 40px 'Inter Tight SemiBold'`; g.fillText(o.header, 60, 70); y = Math.max(y, 190); }
    if (o.title) { g.fillStyle = ink; g.font = `${o.titleSize ?? (o.hand ? 92 : 58)}px '${o.titleFont || font}'`; for (const l of wrapText(g, o.title, W - 160)) { g.fillText(l, 80, y); y += (o.titleSize ?? 70) * 1.2; } y += 20; }
    const fs = o.size ?? (o.hand ? 78 : 34);
    g.fillStyle = ink; g.font = `${fs}px '${font}'`;
    for (const line of o.lines || []) {
      if (line === "---") { g.fillStyle = "rgba(40,35,30,.25)"; g.fillRect(80, y - fs * .3, W - 160, 3); g.fillStyle = ink; y += fs * .8; continue; }
      if (line === "~") { for (let k = 0; k < 6; k++) { g.fillStyle = "rgba(40,35,30,.22)"; g.fillRect(80, y - fs * .55, (W - 160) * (k === 5 ? .55 : .9 + Math.sin(k * 7) * .08), fs * .42); y += fs * 1.05; } g.fillStyle = ink; continue; }
      for (const l of wrapText(g, line, W - 170)) { g.save(); if (o.hand) { g.translate(80, y); g.rotate(-.02); g.fillText(l, 0, 0); } else g.fillText(l, 80, y); g.restore(); y += fs * 1.35; }
      y += fs * .3;
    }
    if (o.sign) { g.strokeStyle = o.signInk || "#1c2c5a"; g.lineWidth = 5; g.beginPath(); const sx = W * .55, sy = H * .82; g.moveTo(sx, sy);
      for (let i = 0; i < 9; i++) g.bezierCurveTo(sx + i * 34 + 10, sy - 50 + (i % 2) * 70, sx + i * 34 + 24, sy + 30 - (i % 3) * 20, sx + (i + 1) * 34, sy - (i % 2) * 18); g.stroke();
      g.fillStyle = "rgba(40,35,30,.4)"; g.fillRect(W * .5, H * .85, W * .42, 3); }
    if (o.stamp) { g.save(); g.translate(W * (o.stampX ?? .66), H * (o.stampY ?? .3)); g.rotate(-.16); g.globalAlpha = .82; g.strokeStyle = o.stampColor || "#a8302a"; g.lineWidth = 9;
      g.font = `bold 72px 'Special Elite'`; const tw = g.measureText(o.stamp).width; g.strokeRect(-tw / 2 - 30, -62, tw + 60, 96); g.fillStyle = o.stampColor || "#a8302a"; g.textAlign = "center"; g.fillText(o.stamp, 0, 14); g.restore(); }
  });
}
function sheet(o, thick = .0004) {                                   // a lying sheet of paper (curl kept tiny: it sits flat)
  const m = new THREE.Mesh(new THREE.PlaneGeometry(o.w, o.h, 6, 6), new THREE.MeshStandardMaterial({ map: sheetTex(o), roughness: .85, side: THREE.DoubleSide }));
  const P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) P.setZ(i, (o.curl ?? .004) * Math.sin(P.getX(i) / o.w * 3.1 + 1) * Math.cos(P.getY(i) / o.h * 2));
  m.geometry.computeVertexNormals(); m.rotation.x = -Math.PI / 2; m.position.y = thick + .0015; m.receiveShadow = true; return m;
}
function note(s) { const g = new THREE.Group(); g.add(sheet(Object.assign({ w: .14, h: .1, hand: true, lined: false, paper: "#efe9d8" }, s))); return g; }
function ticket(s) {
  const g = new THREE.Group(), w = s.w ?? .2, h = s.h ?? .085;
  const t = canvasTex(1024, Math.round(1024 * h / w), (c, W, H) => {
    c.fillStyle = s.paper || "#ebe4d2"; c.fillRect(0, 0, W, H); paperNoise(c, W, H, .04, 9);
    c.fillStyle = s.band || "#9d2b23"; c.fillRect(0, 0, W, H * .2); c.fillStyle = "#f3ece0"; c.font = `600 ${H * .1}px 'Inter Tight SemiBold'`; c.fillText(s.header || "PASSENGER TICKET AND BAGGAGE CHECK", W * .04, H * .135);
    c.fillStyle = "#3a332b"; c.font = `${H * .065}px 'JetBrains Mono'`;
    const F = s.fields || [["FROM", "PORTLAND"], ["TO", "SEATTLE"], ["FLIGHT", "305"], ["DATE", "24 NOV"]];
    F.forEach(([k, v], i) => { const x = W * (.04 + i * .24); c.fillStyle = "#7a6f60"; c.fillText(k, x, H * .33); c.fillStyle = "#26221d"; c.font = `${H * .085}px 'Special Elite'`; c.fillText(v, x, H * .45); c.font = `${H * .065}px 'JetBrains Mono'`; });
    c.fillStyle = "#7a6f60"; c.fillText(s.nameLabel || "NAME OF PASSENGER", W * .04, H * .63);
    c.fillStyle = s.ink || "#1d2a4a"; c.font = `${H * .2}px 'Caveat'`; c.save(); c.translate(W * .06, H * .86); c.rotate(-.03); c.fillText(s.name || "", 0, 0); c.restore();
    c.strokeStyle = "rgba(60,50,40,.4)"; c.setLineDash([10, 10]); c.lineWidth = 3; c.beginPath(); c.moveTo(W * .78, H * .22); c.lineTo(W * .78, H); c.stroke();
  });
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, .0006, h), [std("#e8e0cc"), std("#e8e0cc"), new THREE.MeshStandardMaterial({ map: t, roughness: .8 }), std("#e8e0cc"), std("#e8e0cc"), std("#e8e0cc")]);
  m.position.y = .0004; g.add(m); return g;
}
// a stack of documents (+ an optional manila folder with a typed tab label and a stamp on top)
function docs(s) {
  const g = new THREE.Group(), w = s.w ?? .216, d = s.d ?? .279, n = s.n ?? 14, R = rnd(s.seed ?? 5);
  const side = std("#ddd5c3", { roughness: .9 }), sideB = std("#cfc6b2", { roughness: .9 });
  let y = 0;
  for (let i = 0; i < n; i++) { const th = .0035 + R() * .003, p = bx(w, th, d, i % 3 ? side : sideB); p.position.set((R() - .5) * .012, y + th / 2, (R() - .5) * .012); p.rotation.y = (R() - .5) * .05; g.add(p); y += th; }
  const top = s.top || { title: "REPORT", lines: ["~"] };
  const sh = sheet(Object.assign({ w, h: d, seed: 11, curl: s.folder && s.folder.closed !== false ? 0 : .002 }, top)); sh.position.y = y + .0005; sh.rotation.z = (R() - .5) * .04; g.add(sh); y += .001;
  if (s.folder) {
    const f = s.folder, fw = w + .02, fd = d + .012, manila = std(f.color || "#cfa962", { roughness: .85 });
    const back = bx(fw, .0012, fd, manila); back.position.set(.004, -.001, 0); g.add(back);
    if (f.closed !== false) {
      const lab = canvasTex(1024, Math.round(1024 * fd / fw), (c, W, H) => {
        c.fillStyle = f.color || "#cfa962"; c.fillRect(0, 0, W, H); paperNoise(c, W, H, .06, 21);
        c.fillStyle = "#f2ecdc"; c.fillRect(W * .08, H * .08, W * .5, H * .12); c.strokeStyle = "rgba(60,40,20,.5)"; c.lineWidth = 3; c.strokeRect(W * .08, H * .08, W * .5, H * .12);
        c.fillStyle = "#26221d"; c.font = `${H * .06}px 'Special Elite'`; c.fillText(f.label || "CASE FILE", W * .1, H * .155);
        if (f.sub) { c.font = `${H * .035}px 'JetBrains Mono'`; c.fillStyle = "#4a3f30"; c.fillText(f.sub, W * .1, H * .25); }
        if (f.stamp) { c.save(); c.translate(W * .52, H * .62); c.rotate(-.2); c.globalAlpha = .85; c.strokeStyle = f.stampColor || "#a8302a"; c.lineWidth = 10; c.font = `bold ${H * .085}px 'Special Elite'`;
          const tw = c.measureText(f.stamp).width; c.strokeRect(-tw / 2 - 30, -H * .075, tw + 60, H * .11); c.fillStyle = f.stampColor || "#a8302a"; c.textAlign = "center"; c.fillText(f.stamp, 0, H * .01); c.restore(); }
      });
      const front = new THREE.Mesh(new THREE.BoxGeometry(fw, .0012, fd), [manila, manila, new THREE.MeshStandardMaterial({ map: lab, roughness: .85 }), manila, manila, manila]);
      front.position.set(.004, y + .003, 0); front.rotation.y = (R() - .5) * .03; g.add(front);
      const tab = bx(.08, .0012, .025, manila); tab.position.set(fw / 2 - .07, y + .0015, -fd / 2 - .011); g.add(tab);
    }
  }
  return g;
}
// a contract: paper with typed clauses, a signature, a red wax seal (+ ribbon) - "seal": false for none
function contract(s) {
  const g = new THREE.Group(), w = s.w ?? .216, h = s.h ?? .3;
  g.add(sheet(Object.assign({ w, h, title: "AGREEMENT", lines: ["~", "~"], sign: true, seed: 17, curl: .002 }, s)));
  if (s.seal !== false) {
    const sx = w * (s.sealX ?? -.28), sz = h * (s.sealZ ?? .33);
    const rib = canvasTex(64, 256, (c, W, H) => { c.fillStyle = s.ribbon || "#7a1c1c"; c.fillRect(0, 0, W, H); c.fillStyle = "rgba(255,255,255,.08)"; for (let x = 0; x < W; x += 6) c.fillRect(x, 0, 2, H); });
    for (const a of [-.35, .3]) { const r = new THREE.Mesh(new THREE.PlaneGeometry(.018, .09), new THREE.MeshStandardMaterial({ map: rib, roughness: .6, side: THREE.DoubleSide }));
      r.rotation.x = -Math.PI / 2; r.rotation.z = a; r.position.set(sx + Math.sin(a) * .035, .0025, sz + .04); g.add(r); }
    const seg = 64, sh = new THREE.Shape(), R = rnd(31);
    for (let i = 0; i <= seg; i++) { const a = i / seg * Math.PI * 2, r = .03 * (1 + (Math.sin(a * 5 + 1) * .05 + Math.sin(a * 11) * .03 + (R() - .5) * .03)); i ? sh.lineTo(Math.cos(a) * r, Math.sin(a) * r) : sh.moveTo(Math.cos(a) * r, Math.sin(a) * r); }
    const geo = new THREE.ExtrudeGeometry(sh, { depth: .004, bevelEnabled: true, bevelThickness: .0025, bevelSize: .003, bevelSegments: 4, curveSegments: 32 }); geo.rotateX(-Math.PI / 2);
    const nm = canvasTex(512, 512, (c, W, H) => { c.fillStyle = "rgb(128,128,255)"; c.fillRect(0, 0, W, H); c.translate(W / 2, H / 2); c.lineWidth = 14;
      for (const [r, a] of [[150, .55], [128, .35]]) { c.strokeStyle = `rgba(90,90,255,${a})`; c.beginPath(); c.arc(0, 0, r, 0, Math.PI * 2); c.stroke(); }
      c.fillStyle = "rgba(170,170,255,.7)"; c.font = "bold 150px 'Newsreader'"; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(s.sealText || "S", 0, 10); }, false);
    const wax = new THREE.MeshPhysicalMaterial({ color: s.sealColor || "#8f1414", roughness: .28, clearcoat: .8, clearcoatRoughness: .2, normalMap: nm, normalScale: new THREE.Vector2(.9, .9), envMapIntensity: 1 });
    const uv = geo.attributes.position; const uvs = new Float32Array(uv.count * 2); for (let i = 0; i < uv.count; i++) { uvs[i * 2] = uv.getX(i) / .07 + .5; uvs[i * 2 + 1] = -uv.getZ(i) / .07 + .5; } geo.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
    const seal = new THREE.Mesh(geo, wax); seal.position.set(sx, .002, sz); g.add(seal);
  }
  return g;
}
// poker chips: stacks [{n, color, value}] + loose chips
function chips(s) {
  const g = new THREE.Group(), r = .0195, th = .0034, R = rnd(s.seed ?? 7);
  const mats = {};
  const matFor = (color, value) => { const k = color + value; if (mats[k]) return mats[k];
    const side = canvasTex(512, 32, (c, W, H) => { c.fillStyle = color; c.fillRect(0, 0, W, H); c.fillStyle = "#f2efe8"; for (let i = 0; i < 8; i++) c.fillRect(i * W / 8 + W / 32, 0, W / 16, H); });
    const top = canvasTex(256, 256, (c, W, H) => { c.fillStyle = color; c.fillRect(0, 0, W, H); c.translate(W / 2, H / 2);
      c.fillStyle = "#f2efe8"; for (let i = 0; i < 8; i++) { c.save(); c.rotate(i / 8 * Math.PI * 2); c.fillRect(-14, -W / 2, 28, 34); c.restore(); }
      c.strokeStyle = "rgba(255,255,255,.7)"; c.lineWidth = 4; c.beginPath(); c.arc(0, 0, W * .3, 0, Math.PI * 2); c.stroke();
      c.fillStyle = "#f2efe8"; c.font = `bold ${value.length > 3 ? 44 : 56}px 'Inter Tight SemiBold'`; c.textAlign = "center"; c.textBaseline = "middle"; c.fillText(value, 0, 4); });
    const sm = new THREE.MeshPhysicalMaterial({ map: side, roughness: .35, clearcoat: .5 }), tm = new THREE.MeshPhysicalMaterial({ map: top, roughness: .35, clearcoat: .5 });
    return (mats[k] = [sm, tm, tm]); };
  const geo = new THREE.CylinderGeometry(r, r, th, 40);
  for (const st of s.stacks || [{ n: 12, color: "#1f3f8f", value: "$100" }, { n: 9, color: "#a31d1d", value: "$5" }, { n: 15, color: "#141414", value: "$100" }]) {
    const ox = st.at ? st.at[0] : (R() - .5) * .12, oz = st.at ? st.at[1] : (R() - .5) * .12;
    for (let i = 0; i < st.n; i++) { const c = new THREE.Mesh(geo, matFor(st.color, st.value || "")); c.position.set(ox + (R() - .5) * .0015, th / 2 + i * th, oz + (R() - .5) * .0015); c.rotation.y = R() * 6.28; g.add(c); }
  }
  for (let i = 0; i < (s.loose ?? 3); i++) { const st = (s.stacks || [{ color: "#1f3f8f", value: "$100" }])[i % (s.stacks || [1]).length];
    const c = new THREE.Mesh(geo, matFor(st.color || "#1f3f8f", st.value || "$100")); c.position.set(.06 + R() * .05, th * .6, .03 - R() * .07); c.rotation.set((R() - .5) * .2, R() * 6, (R() - .5) * .25); g.add(c); }
  return g;
}
// an ID badge on a lanyard: the card (header band, a faceless photo silhouette, name, number, barcode), a clip, the cord
function badge(s) {
  const g = new THREE.Group(), w = .054, h = .086;
  const t = canvasTex(540, 860, (c, W, H) => {
    c.fillStyle = "#f4f2ec"; c.fillRect(0, 0, W, H);
    c.fillStyle = s.band || "#1e3d2f"; c.fillRect(0, 0, W, H * .18); c.fillStyle = "#f4f2ec"; c.font = `600 ${H * .05}px 'Inter Tight SemiBold'`; c.textAlign = "center"; c.fillText(s.org || "BUREAU", W / 2, H * .115);
    c.fillStyle = "#cfd3d6"; c.fillRect(W * .25, H * .23, W * .5, H * .3);
    c.fillStyle = "#8d949a"; c.beginPath(); c.ellipse(W / 2, H * .34, W * .09, H * .065, 0, 0, Math.PI * 2); c.fill(); c.beginPath(); c.ellipse(W / 2, H * .53, W * .2, H * .11, 0, Math.PI, 0); c.fill();
    c.fillStyle = "#1d1d1d"; c.font = `600 ${H * .045}px 'Inter Tight SemiBold'`; c.fillText(s.name || "SPECIAL AGENT", W / 2, H * .62);
    c.fillStyle = "#555"; c.font = `${H * .032}px 'JetBrains Mono'`; c.fillText(s.number || "ID 0000", W / 2, H * .68);
    c.fillStyle = "#111"; const R = rnd(4); for (let x = W * .18; x < W * .82;) { const bw = 2 + Math.floor(R() * 5); c.fillRect(x, H * .76, bw, H * .1); x += bw + 2 + Math.floor(R() * 4); }
    c.fillStyle = "#c7cbcf"; c.beginPath(); c.roundRect(W * .42, H * .025, W * .16, H * .03, 8); c.fill();
  });
  const card = new THREE.Mesh(new RoundedBoxGeometry(w, .0012, h, 2, .0005), new THREE.MeshPhysicalMaterial({ map: t, roughness: .3, clearcoat: .6 }));
  card.geometry.attributes.uv && boxTopUV(card.geometry, w, h); card.position.y = .0008; g.add(card);
  g.add(put(bx(.012, .003, .02, metal("#bfc3c6", .3)), 0, .002, -h / 2 - .006));
  const pts = (s.cord || [[0, -h / 2 - .015], [-.01, -.09], [-.06, -.16], [-.14, -.17], [-.2, -.12], [-.19, -.04], [-.15, .02]]).map(([x, z]) => new THREE.Vector3(x, .003, z));
  const cord = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 80, .0035, 8), std(s.cordColor || "#1c2a44", { roughness: .8 })); cord.scale.y = .5; g.add(cord);
  return g;
}
function boxTopUV(geo, w, d) { const P = geo.attributes.position, uv = geo.attributes.uv; for (let i = 0; i < P.count; i++) uv.setXY(i, P.getX(i) / w + .5, -P.getZ(i) / d + .5); uv.needsUpdate = true; }
// a rotary desk phone (1970s): body, the dial, the handset on its cradle, a coiled cord
function phone(s) {
  const g = new THREE.Group(), c = s.color || "#141414", body = new THREE.MeshPhysicalMaterial({ color: c, roughness: .25, clearcoat: .9, clearcoatRoughness: .15, envMapIntensity: 1 });
  const base = rbox(.2, .085, .23, .03, body); base.position.y = .0425; g.add(base);
  const slope = rbox(.19, .05, .12, .025, body); slope.position.set(0, .085, .045); slope.rotation.x = .38; g.add(slope);
  const dialT = canvasTex(512, 512, (x, W, H) => { x.fillStyle = s.dialColor || "#e9e4d8"; x.fillRect(0, 0, W, H); x.translate(W / 2, H / 2);
    x.fillStyle = "#1c1c1c"; for (let i = 0; i < 10; i++) { const a = -Math.PI * .95 + i * .5; x.beginPath(); x.arc(Math.cos(a) * 170, Math.sin(a) * 170, 34, 0, Math.PI * 2); x.fill();
      x.fillStyle = "#e9e4d8"; x.font = "bold 30px 'Inter Tight SemiBold'"; x.textAlign = "center"; x.textBaseline = "middle"; x.fillText(String((i + 1) % 10), Math.cos(a) * 170, Math.sin(a) * 170); x.fillStyle = "#1c1c1c"; }
    x.fillStyle = "#f6f2ea"; x.beginPath(); x.arc(0, 0, 80, 0, Math.PI * 2); x.fill(); });
  const dial = new THREE.Mesh(new THREE.CylinderGeometry(.052, .052, .008, 48), [body, new THREE.MeshPhysicalMaterial({ map: dialT, roughness: .3, clearcoat: .7 }), body]);
  dial.position.set(0, .112, .058); dial.rotation.x = .38; g.add(dial);
  const hs = new THREE.Group(); hs.position.set(0, .125, -.035);
  hs.add(put(rbox(.21, .028, .04, .013, body), 0, .012, 0));
  for (const x of [-.09, .09]) { const cup = rbox(.06, .045, .062, .022, body); cup.position.set(x, -.005, 0); hs.add(cup); }
  g.add(hs); if (s.offhook) hs.visible = false;                      // "offhook": the handset is in someone's hand
  for (const x of [-.075, .075]) g.add(put(rbox(.03, .03, .05, .01, body), x, .1, -.035));
  const pts = []; for (let i = 0; i <= 160; i++) { const k = i / 160, a = k * Math.PI * 2 * 26; pts.push(new THREE.Vector3(-.11 - k * .12 + Math.cos(a) * .006, .02 + Math.sin(a) * .006, -.03 + k * .08 + Math.sin(k * 3) * .03)); }
  g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 600, .0022, 6), body));
  return g;
}
// handcuffs (chrome): two cuffs (C ring + the lock housing) joined by a short chain
function handcuffs(s) {
  // round 3: they read as a flat white squiggle - now steel cuffs lying on their side: flat bands (an oval section ~3 x 9 mm), a
  // toothed inner jaw, a lock box with a keyhole, swivels + a 3-link chain; darker, less mirror-like steel
  const g = new THREE.Group(), m = metal(s.color || "#8e9398", s.rough ?? .3), dk = std("#1a1a1c", { roughness: .6 });
  const cuff = (x, rot, open) => {
    const c = new THREE.Group(); c.position.set(x, .0045, 0); c.rotation.y = rot;
    const ring = new THREE.Mesh(new THREE.TorusGeometry(.036, .0045, 10, 64, Math.PI * 1.7), m); ring.rotation.x = Math.PI / 2; ring.rotation.z = Math.PI * .64; ring.scale.z = 1.9; c.add(ring);
    const jaw = new THREE.Mesh(new THREE.TorusGeometry(.03, .0032, 8, 48, Math.PI * (1.05 - open)), m); jaw.rotation.x = Math.PI / 2; jaw.rotation.z = Math.PI * 1.1; jaw.scale.z = 2.2; c.add(jaw);
    for (let k = 0; k < 9; k++) { const a = Math.PI * 1.1 + k / 9 * Math.PI * (1.05 - open); const tt = bx(.003, .007, .003, m); tt.position.set(Math.cos(a) * .0265, 0, -Math.sin(a) * .0265); c.add(tt); }
    const lock = rbox(.034, .016, .026, .004, m); lock.position.set(.042, 0, -.006); c.add(lock);
    const kh = new THREE.Mesh(new THREE.CylinderGeometry(.0022, .0022, .002, 10), dk); kh.position.set(.046, .0085, -.006); c.add(kh);
    const sw = new THREE.Mesh(new THREE.TorusGeometry(.005, .0016, 6, 14), m); sw.position.set(.06, 0, -.006); sw.rotation.y = Math.PI / 2; c.add(sw);
    g.add(c); return c;
  };
  cuff(-.07, .25, 0); cuff(.085, Math.PI - .15, .25);
  for (let i = 0; i < 3; i++) { const l = new THREE.Mesh(new THREE.TorusGeometry(.0075, .002, 8, 20), m); l.scale.set(1.3, 1, 1); l.position.set(-.012 + i * .013, .0035 + (i % 2) * .002, -.004); l.rotation.set(i % 2 ? Math.PI / 2 : 0, 0, i % 2 ? 0 : Math.PI / 2.3); g.add(l); }
  g.traverse(o => { if (o.isMesh) o.castShadow = true; });
  return g;
}
// cash + the bank bag: money.js (stacks of single invented notes, a dyed canvas bag with a cord)
// a briefcase (leather): the case, a hinged lid ("open": degrees), handle, brass latches; "content": "bomb" | "cash" | "papers"
async function briefcase(s, ctx) {
  const g = new THREE.Group(), w = s.w ?? .46, d = s.d ?? .34, h = s.h ?? .1, t = .012;
  const leather = await pbr(ctx, s.tex ?? "brown_leather", { size: .5, rough: .7, color: s.color || "#3a2416" });
  const lining = std(s.lining || "#2a2420", { roughness: 1 });
  const shell = (H, flip) => { const sg = new THREE.Group();
    const parts = [[w, t, d, 0, t / 2, 0], [w, H, t, 0, H / 2, d / 2 - t / 2], [w, H, t, 0, H / 2, -d / 2 + t / 2], [t, H, d, w / 2 - t / 2, H / 2, 0], [t, H, d, -w / 2 + t / 2, H / 2, 0]];
    for (const [a, b, c, x, y, z] of parts) { const m = rbox(a, b, c, .004, leather); m.position.set(x, flip ? -y : y, z); sg.add(m); }
    const lin = bx(w - 2 * t, .002, d - 2 * t, lining); lin.position.y = flip ? -t - .001 : t + .001; sg.add(lin); return sg; };
  g.add(shell(h * .55, false));
  const hinge = new THREE.Group(); hinge.position.set(0, h * .55, -d / 2); g.add(hinge);       // the lid swings up and back about the rear edge
  const lid = shell(h * .45, false); lid.scale.y = -1; lid.position.set(0, h * .45, d / 2); hinge.add(lid);
  hinge.rotation.x = -THREE.MathUtils.degToRad(s.open ?? 0);
  const b = brass();
  for (const x of [-w * .32, w * .32]) g.add(put(rbox(.035, .022, .012, .003, b), x, h * .55, d / 2 + .003));
  const hd = new THREE.Mesh(new THREE.TorusGeometry(.05, .009, 10, 32, Math.PI), leather); hd.scale.set(1, .6, 1); hd.rotation.x = Math.PI / 2; hd.position.set(0, h * .55, d / 2 + .004);
  g.add(hd);
  const inner = new THREE.Group(); inner.position.y = t + .002; g.add(inner);
  if (s.content === "bomb") {
    const red = std("#a3241c", { roughness: .55 }), tape = std("#151515", { roughness: .6 });
    for (let l = 0; l < 2; l++) for (let i = 0; i < 4; i++) { const c = cyl(.019, .019, .2, red, 20); c.rotation.z = Math.PI / 2; c.position.set(-.07, .02 + l * .036, -.11 + i * .041); inner.add(c); }
    for (const x of [-.13, -.01]) inner.add(put(bx(.025, .085, .17, tape), x, .04, -.05));
    const bat = cyl(.032, .032, .13, std("#2b2b2b", { roughness: .4, metalness: .3 }), 24); bat.rotation.x = Math.PI / 2; bat.position.set(.12, .033, -.05); inner.add(bat);
    inner.add(put(cyl(.033, .033, .02, metal("#b9b9b9", .3), 24), .12, .033, .02).rotateX(Math.PI / 2));
    const R = rnd(8);
    for (const [col, a, b] of [["#b3261e", [-.06, .06, .06], [.12, .06, -.0]], ["#d8b02a", [.0, .07, -.12], [.13, .065, -.09]], ["#111111", [-.12, .075, .07], [.1, .05, .05]], ["#b3261e", [.12, .07, -.11], [.17, .04, .08]]]) {
      const p0 = new THREE.Vector3(...a), p1 = new THREE.Vector3(...b), mid = p0.clone().lerp(p1, .5); mid.y += .03 + R() * .03; mid.x += (R() - .5) * .05;
      inner.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([p0, mid, p1]), 30, .0025, 6), std(col, { roughness: .4 })));
    }
  } else if (s.content === "cash") {
    const c = cash({ rows: 4, cols: 2, layers: 4, seed: 9, band: s.band || "$2000" }); c.scale.set(.82, .85, .9); inner.add(c);
  } else if (s.content === "papers") {
    const p = docs({ n: 8, top: { title: "", lines: ["~"] } }); p.position.x = -.05; inner.add(p);
  }
  return g;
}
// an archive box with a typed label
function filebox(s) {
  const g = new THREE.Group(), w = s.w ?? .4, h = s.h ?? .26, d = s.d ?? .31, card = std(s.color || "#b49a72", { roughness: .9 });
  g.add(put(bx(w, h, d, card), 0, h / 2, 0)); g.add(put(bx(w + .012, .05, d + .012, std(s.lid || "#a68c64", { roughness: .9 })), 0, h - .02, 0));
  const lab = canvasTex(512, 256, (c, W, H) => { c.fillStyle = "#efe8d6"; c.fillRect(0, 0, W, H); c.strokeStyle = "#555"; c.lineWidth = 4; c.strokeRect(6, 6, W - 12, H - 12);
    c.fillStyle = "#222"; c.font = "54px 'Special Elite'"; c.fillText(s.label || "CASE FILE", 30, 100); c.font = "34px 'JetBrains Mono'"; c.fillStyle = "#444"; c.fillText(s.sub || "", 30, 170); });
  g.add(put(new THREE.Mesh(new THREE.PlaneGeometry(.2, .1), new THREE.MeshStandardMaterial({ map: lab, roughness: .8 })), 0, h * .5, d / 2 + .002));
  return g;
}
// a wall emblem: a GENERIC seal (rings, stars, a word) - never a real agency's seal
function seal(s) {
  const g = new THREE.Group(), r = s.r ?? .45;
  const t = canvasTex(1024, 1024, (c, W, H) => { c.translate(W / 2, H / 2); c.fillStyle = s.bg || "#1c2a3c"; c.beginPath(); c.arc(0, 0, W / 2 - 4, 0, Math.PI * 2); c.fill();
    c.strokeStyle = s.gold || "#c8a456"; c.lineWidth = 16; c.beginPath(); c.arc(0, 0, W / 2 - 20, 0, Math.PI * 2); c.stroke(); c.lineWidth = 5; c.beginPath(); c.arc(0, 0, W * .34, 0, Math.PI * 2); c.stroke();
    c.fillStyle = s.gold || "#c8a456"; c.font = "600 58px 'Newsreader'"; c.textAlign = "center"; c.textBaseline = "middle";
    const txt = (s.ring || "BUREAU OF INVESTIGATION · FIELD OFFICE ·").split(""); txt.forEach((ch, i) => { c.save(); c.rotate(i / txt.length * Math.PI * 2); c.fillText(ch, 0, -W * .41); c.restore(); });
    for (let i = 0; i < 12; i++) { c.save(); c.rotate(i / 12 * Math.PI * 2); c.translate(0, -W * .27); star(c, 18); c.restore(); }
    c.font = "bold 92px 'Newsreader'"; c.fillText(s.text || "BUREAU", 0, 10); });
  const disc = new THREE.Mesh(new THREE.CylinderGeometry(r, r, .03, 64), [std("#7a6236", { metalness: .7, roughness: .4 }), new THREE.MeshPhysicalMaterial({ map: t, roughness: .45, metalness: .2, clearcoat: .6 }), std("#333")]);
  disc.rotation.x = Math.PI / 2; g.add(disc); return g;
}
function star(c, r) { c.beginPath(); for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 - Math.PI / 2, rr = i % 2 ? r * .45 : r; c.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); } c.closePath(); c.fill(); }
// a sign (lit letters on a panel): ticket counters, a shop front, a door plate
export function sign3d(s) {
  const g = new THREE.Group(), w = s.w ?? 2, h = s.h ?? .4;
  const t = canvasTex(1024, Math.max(64, Math.round(1024 * h / w)), (c, W, H) => { c.fillStyle = s.bg || "#101418"; c.fillRect(0, 0, W, H);
    c.fillStyle = s.fg || "#efe8d8"; c.font = `${s.weight || 600} ${Math.round(H * (s.k ?? .56))}px '${s.font || "Inter Tight SemiBold"}'`; c.textAlign = "center"; c.textBaseline = "middle";
    if (s.spacing) c.letterSpacing = s.spacing + "px"; c.fillText(s.text || "", W / 2, H / 2 + H * .03); });
  const m = new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: "#ffffff", emissiveIntensity: s.glow ?? .8, roughness: .5 });
  g.add(new THREE.Mesh(new THREE.BoxGeometry(w, h, .04), [std("#111"), std("#111"), std("#111"), std("#111"), m, std("#111")])); return g;
}
// a Poly Haven model (CC0) by id: "h" = scale to this height (m), else its real size; "color" tints every material
const GL = new Map();
async function ph(s, ctx) {
  const url = (ctx.DOC.assets?.ph || {})[s.id];
  if (!url) { console.warn(`[threed] doc3d: Poly Haven model "${s.id}" was not downloaded (build fetches it)`); return null; }
  if (!GL.has(url)) GL.set(url, new GLTFLoader().loadAsync(url));
  const gl = await GL.get(url), o = gl.scene.clone(true);
  if (s.color || s.rough !== undefined) o.traverse(m => { if (m.isMesh) { m.material = m.material.clone(); if (s.color) m.material.color.multiply(new THREE.Color(s.color)); if (s.rough !== undefined) m.material.roughness = s.rough; } });
  if (s.h || s.w) { const b = new THREE.Box3().setFromObject(o), sz = b.getSize(new THREE.Vector3()); o.scale.multiplyScalar(s.h ? s.h / sz.y : s.w / sz.x); }
  const g = new THREE.Group(); g.add(o); return g;
}
async function box(s, ctx) {                                          // any box: a colour or a PBR texture ("tex"), metric UVs
  const g = new THREE.Group(), w = s.w ?? .3, h = s.h ?? .3, d = s.d ?? .3;
  const m = s.tex ? await pbr(ctx, { tex: s.tex, size: s.size ?? 1, color: s.color, rough: s.rough }) : std(s.color || "#d8cfc0", { roughness: s.rough ?? .82, metalness: s.metal ?? 0 });
  const b = bx(w, h, d, m); if (s.tex) boxUV(b.geometry, 1); b.position.y = h / 2; g.add(b);
  if (s.glow) b.material.emissive = new THREE.Color(s.glow), b.material.emissiveIntensity = s.glowInt ?? 1;
  return g;
}

// a black clip-on tie with its tie clip, lying flat
function tie(s) {
  const g = new THREE.Group(), L = s.l ?? .36;
  const sh = new THREE.Shape([[-.012, 0], [.012, 0], [.024, -L * .55], [.04, -L * .9], [0, -L], [-.04, -L * .9], [-.024, -L * .55]].map(([x, y]) => new THREE.Vector2(x, y)));
  const geo = new THREE.ExtrudeGeometry(sh, { depth: .004, bevelEnabled: true, bevelThickness: .0015, bevelSize: .002, bevelSegments: 2 }); geo.rotateX(-Math.PI / 2);
  const satin = new THREE.MeshPhysicalMaterial({ color: s.color || "#0e0e10", roughness: .32, sheen: .8, sheenRoughness: .35, sheenColor: new THREE.Color("#5a5a66"), clearcoat: .2 });
  const body = new THREE.Mesh(geo, satin); body.position.y = .002; g.add(body);
  const knot = rbox(.034, .014, .03, .006, satin); knot.position.set(0, .008, .012); g.add(knot);
  const clip = new THREE.Group(); clip.position.set(0, .009, -L * .45); clip.rotation.y = .12; g.add(clip);
  clip.add(put(bx(.07, .003, .007, metal("#cfd2d4", .25)), 0, 0, 0)); clip.add(put(bx(.016, .004, .0055, std("#f1ece2", { roughness: .2, metalness: .1 })), .012, .002, 0));
  return g;
}
// a police lineup height chart (a wall panel): lines every 6 in, feet labelled
function heightchart(s) {
  const g = new THREE.Group(), w = s.w ?? 4, h = s.h ?? 2.3;
  const t = canvasTex(2048, Math.round(2048 * h / w), (c, W, H) => { c.fillStyle = s.bg || "#2e3238"; c.fillRect(0, 0, W, H); paperNoise(c, W, H, .05, 6);
    const px = H / h; c.font = `600 ${Math.round(px * .07)}px 'Inter Tight SemiBold'`; c.fillStyle = "#e7e3da";
    for (let inch = 48; inch <= 84; inch += 6) { const y = H - inch * .0254 * px; c.fillStyle = inch % 12 ? "rgba(231,227,218,.45)" : "#e7e3da"; c.fillRect(0, y - (inch % 12 ? 2 : 4), W, inch % 12 ? 4 : 8);
      if (!(inch % 12) || inch % 12 === 6) { c.fillText(`${Math.floor(inch / 12)}'${inch % 12 ? "6" : "0"}`, 20, y - 14); c.fillText(`${Math.floor(inch / 12)}'${inch % 12 ? "6" : "0"}`, W - 140, y - 14); } } });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: .8 })); m.position.y = h / 2; g.add(m); return g;
}
// a plain table: a top and four legs (an interrogation room, a bank's counting table)
async function table(s, ctx) {
  const g = new THREE.Group(), w = s.w ?? 1.4, d = s.d ?? .8, h = s.h ?? .74;
  const top = await pbr(ctx, s.tex ?? s.color ?? "#5d5a55", { size: 1, rough: s.rough ?? .6 }), leg = s.legs === "wood" ? top : metal(s.legColor || "#3a3a3a", .45);
  const t = bx(w, .035, d, top); boxUV(t.geometry, 1, [0, h, 0]); t.position.y = h - .0175; g.add(t); g.userData.top = h;
  for (const x of [-w / 2 + .05, w / 2 - .05]) for (const z of [-d / 2 + .05, d / 2 - .05]) g.add(put(cyl(.018, .018, h - .035, leg, 10), x, (h - .035) / 2, z));
  return g;
}
// a conifer: trees.js (needle cards + bark); "style": "cone" = the first version (faceted layered cones)
function pine(s, ctx) {
  if (s.style !== "cone") return pineTree(s, ctx);
  const g = new THREE.Group(), h = s.h ?? (8 + rnd(s._seed || 1)() * 6), R = rnd(s._seed || 3), m = std(s.color || "#18231b", { roughness: .95, flatShading: true });
  g.add(put(cyl(h * .012, h * .02, h * .4, std("#1d1712"), 6), 0, h * .2, 0));
  for (let i = 0; i < 6; i++) { const r = h * (.2 - i * .028) * (.9 + R() * .2), c = new THREE.Mesh(new THREE.ConeGeometry(r, h * .3, 7, 1), m); c.position.y = h * (.25 + i * .12); c.rotation.y = R() * 3; g.add(c); }
  return g;
}

// a bare light you place yourself: a torch beam, a window spill, a rim light ("at" [x, y, z] -> "to" [x, y, z], both in the set)
function spotlight(s) {
  const g = new THREE.Group(), a = s.at || [0, 2, 0], t = s.to || [a[0], 0, a[2]];
  spot(g, s, [0, 0, 0], [t[0] - a[0], t[1] - a[1], t[2] - a[2]], { color: "#ffe2bd", int: 20, angle: 25, pen: .5, dist: 0, cone: .08, shadow: true });
  if (s.point) { const p = new THREE.PointLight(s.color || "#ffe2bd", s.point, s.pointDist ?? 4, 2); g.add(p); }
  return g;
}

export const KIT = { spot: spotlight, banker, pendant, streetlamp, floodlight, desk, counter, seats, note, ticket, docs, contract, chips, badge, phone, handcuffs,
  cash, briefcase, filebox, seal, ph, box, moneybag, tie, heightchart, table, pine, airliner, car, sign: s => sign3d(s) };
export async function makeKit(spec, ctx) {
  const f = KIT[spec.kind] || CLUTTER[spec.kind];                    // + the clutter kit (clutter.js: cups, papers, shelves, signs ...)
  if (!f) return undefined;
  if (spec.kind === "box" && !spec.tex && !spec.glow && spec.rough === undefined && spec.metal === undefined) return undefined;   // the old matte box (props.js) unless a texture / glow / finish is asked
  if (spec.kind === "sign" && !spec.lit) return undefined;
  const o = await f(spec, ctx);
  if (o) o.traverse(m => { if (m.isMesh && m.userData.noCast) m.castShadow = false; });
  return o;
}
