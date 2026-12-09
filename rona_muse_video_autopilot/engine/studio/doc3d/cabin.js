// doc3d CASE FILE kit: a real narrow-body airliner cabin at night (replaces the "tube" of interior.js cabin()).
// Cross-section = a real profile, not a circle: floor -> dado with air-return grilles -> curved sidewall panels (one per window
// bay, the window cut INTO the panel with a deep rounded reveal, the pane at its end, a half-drawn shade) -> passenger service
// strip (reading lights, gaspers, call button, lit no-smoking sign) -> closed overhead bins with latches and seams -> cove light
// washing a curved ceiling (light baked as a gradient) with lens strips -> aisle carpet runner + seat tracks; 1970s triple seats
// (shaped fabric backs, antimacassar headrest covers, plastic back shells with stowed tray tables + seat pockets, padded
// armrests with ashtrays, tube legs) instanced per material (a whole cabin = ~20 draw calls).
// Same doc.json keys as the old cabin ("rows", "lamps", "aft", "hull", "tail", "cabinLight", "coveGlow", "windowGlow", items...)
// + new: "rows.fabric" (texture / colour of the seat cloth), "rows.cover", "shades" (0..1 share drawn), "bins": "closed" | false,
// "panel" (sidewall colour), "carpet" (aisle runner colours), "bulkhead": {"curtain": true}.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { pbr, std, metal, canvasTex, cone } from "./kit.js";
import { rain } from "./interior.js";

const DEG = THREE.MathUtils.degToRad;
function rng(seed) { let a = (seed >>> 0) || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const glow = (c, k) => new THREE.MeshStandardMaterial({ color: "#000", emissive: c, emissiveIntensity: k, roughness: 1 });

// ------------------------------------------------------------------ the cross-section (right half; the left side mirrors it)
export const PROFILE = {
  floorX: 1.66,
  dado: [[1.66, 0], [1.705, .16], [1.72, .3]],
  side: [[1.72, .3], [1.752, .55], [1.772, .85], [1.768, 1.12], [1.735, 1.33], [1.66, 1.5]],
  psu: [[1.66, 1.5], [1.13, 1.57]],
  bin: [[1.13, 1.57], [1.085, 1.655], [1.063, 1.775], [1.076, 1.88], [1.112, 1.95], [1.7, 1.95], [1.7, 1.57]],
  ceil: [[1.03, 1.985], [.82, 2.035], [.55, 2.08], [.28, 2.105], [0, 2.115]],
};
const sideCurve = new THREE.SplineCurve(PROFILE.side.map(p => new THREE.Vector2(...p)));
const SIDE_LEN = sideCurve.getLength();
function sideAt(s) {                                                // arc length s along the sidewall -> point + inward normal
  const u = Math.min(1, Math.max(0, s / SIDE_LEN)), p = sideCurve.getPointAt(u), t = sideCurve.getTangentAt(u);
  return { x: p.x, y: p.y, nx: -t.y, ny: t.x };
}
const sForY = (y) => { let a = 0, b = SIDE_LEN; for (let i = 0; i < 30; i++) { const m = (a + b) / 2; if (sideAt(m).y < y) a = m; else b = m; } return (a + b) / 2; };

// a rounded rectangle with independent extents (left / right along z, bottom / top along s) and corner radius r, sampled with a
// FIXED structure (4 edges + 4 arcs) so rings of different sizes line up point for point (r = 0: the arcs collapse to corners)
function rrRing(zl, zr, sb, st, r, nE = 5, nA = 7) {
  const P = [], arc = (cz, cs, a0) => { for (let i = 0; i < nA; i++) { const a = a0 + (i / (nA - 1)) * Math.PI / 2; P.push([cz + Math.cos(a) * r, cs + Math.sin(a) * r]); } };
  const edge = (z0, s0, z1, s1) => { for (let i = 1; i < nE; i++) { const k = i / nE; P.push([z0 + (z1 - z0) * k, s0 + (s1 - s0) * k]); } };
  arc(zr - r, sb + r, -Math.PI / 2); edge(zr, sb + r, zr, st - r);
  arc(zr - r, st - r, 0); edge(zr - r, st, zl + r, st);
  arc(zl + r, st - r, Math.PI / 2); edge(zl, st - r, zl, sb + r);
  arc(zl + r, sb + r, Math.PI); edge(zl + r, sb, zr - r, sb);
  return P;
}
// the sidewall: one panel per window bay with the window cut in and its reveal; -> { panel, reveal, panes: [{pos, quat, w, h}] }
function sidewall(z0, z1, pitch, o, sx) {
  const W = { hw: o.winW / 2, hs: o.winH / 2, r: o.winR }, sc = sForY(o.winY), depth = o.reveal;
  const pos = [], uv = [], idx = [], rp = [], ruv = [], ridx = [], panes = [];
  const to3 = (z, s, d = 0) => { const p = sideAt(s); return [sx * (p.x - p.nx * d), p.y - p.ny * d, z]; };
  const RINGS = [0, .04, .12, .26, .45, .7, 1];
  for (let zb = z0; zb + pitch <= z1 + 1e-6; zb += pitch) {
    const zc = zb + pitch / 2, base = pos.length / 3;
    let ringLen = 0;
    RINGS.forEach((t, k) => {
      const e = t * t * (3 - 2 * t) * .3 + t * .7;
      const ring = rrRing(zc - (W.hw + (zc - zb - W.hw) * e), zc + (W.hw + (zb + pitch - zc - W.hw) * e), sc - (W.hs + (sc - W.hs) * e), sc + (W.hs + (SIDE_LEN - sc - W.hs) * e), W.r * (1 - e));
      ringLen = ring.length;
      for (const [z, s] of ring) { pos.push(...to3(z, s)); uv.push((z - zb) / pitch, s / SIDE_LEN); }
      void k;
    });
    for (let k = 0; k < RINGS.length - 1; k++) for (let i = 0; i < ringLen; i++) {
      const a = base + k * ringLen + i, b = base + k * ringLen + (i + 1) % ringLen, c = a + ringLen, d = b + ringLen;
      if (sx > 0) idx.push(a, c, b, b, c, d); else idx.push(a, b, c, b, d, c);
    }
    // the reveal: a tunnel from the hole back to the pane, narrowing and rounding (bevelled lip at the front)
    const rb = rp.length / 3, steps = [[0, 1, 0], [.012, .985, .4], [.035, .93, .7], [.6, .86, 1], [1, .84, 1]];
    for (const [dk, sk, rk] of steps) {
      const ring = rrRing(zc - W.hw * sk, zc + W.hw * sk, sc - W.hs * sk, sc + W.hs * sk, W.r * sk * (1 - .1 * rk));
      ring.forEach(([z, s], i) => { rp.push(...to3(zc + (z - zc), sc + (s - sc), depth * dk)); ruv.push(i / ring.length, dk); });
    }
    for (let k = 0; k < steps.length - 1; k++) for (let i = 0; i < ringLen; i++) {
      const a = rb + k * ringLen + i, b = rb + k * ringLen + (i + 1) % ringLen, c = a + ringLen, d = b + ringLen;
      if (sx > 0) ridx.push(a, b, c, b, d, c); else ridx.push(a, c, b, b, c, d);
    }
    const p = sideAt(sc), n = new THREE.Vector3(sx * p.nx, p.ny, 0);
    const at = new THREE.Vector3(sx * (p.x - p.nx * depth * .985), p.y - p.ny * depth * .985, zc);
    const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), n);
    // keep the pane's "up" along the wall (s), not rolled
    const m = new THREE.Matrix4().lookAt(new THREE.Vector3(0, 0, 0), n.clone().negate(), new THREE.Vector3(0, 1, 0)); q.setFromRotationMatrix(m);
    panes.push({ at, q, n, w: W.hw * 2 * .84, h: W.hs * 2 * .84, r: W.r * .84 * .9, zc });
  }
  const mk = (P, U, I) => { const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(U, 2)); g.setIndex(I); g.computeVertexNormals(); return g; };
  return { panel: mk(pos, uv, idx), reveal: mk(rp, ruv, ridx), panes };
}
// a strip along z through a 2D polyline (dado, PSU, ceiling): UV u = across (0..1), v = metres along z
function strip(pts, z0, z1, sx, nz = 1) {
  const pos = [], uv = [], idx = [], L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  for (let j = 0; j <= nz; j++) { const z = z0 + (z1 - z0) * j / nz; pts.forEach(([x, y], i) => { pos.push(sx * x, y, z); uv.push(L[i] / L[L.length - 1], z); }); }
  const n = pts.length;
  for (let j = 0; j < nz; j++) for (let i = 0; i < n - 1; i++) { const a = j * n + i, b = a + 1, c = a + n, d = c + 1; if (sx > 0) idx.push(a, c, b, b, c, d); else idx.push(a, b, c, b, d, c); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals(); return g;
}
const smoothPts = (pts, n = 24) => { const c = new THREE.SplineCurve(pts.map(p => new THREE.Vector2(...p))); return c.getSpacedPoints(n).map(v => [v.x, v.y]); };

// ------------------------------------------------------------------ textures drawn in code
function panelTex(color) {                                              // textured plastic, a seam at each bay edge
  return canvasTex(256, 512, (g, W, H) => { g.fillStyle = color; g.fillRect(0, 0, W, H); const R = rng(4);
    for (let i = 0; i < 5000; i++) { g.fillStyle = `rgba(${R() < .5 ? "0,0,0" : "255,255,255"},${R() * .04})`; g.fillRect(R() * W, R() * H, 1.5, 1.5); }
    const e = g.createLinearGradient(0, 0, W, 0); e.addColorStop(0, "rgba(40,32,22,.55)"); e.addColorStop(.025, "rgba(40,32,22,.12)"); e.addColorStop(.06, "rgba(0,0,0,0)"); e.addColorStop(.94, "rgba(0,0,0,0)"); e.addColorStop(.975, "rgba(40,32,22,.12)"); e.addColorStop(1, "rgba(40,32,22,.55)");
    g.fillStyle = e; g.fillRect(0, 0, W, H);
    const v = g.createLinearGradient(0, H, 0, 0); v.addColorStop(0, "rgba(30,24,18,.25)"); v.addColorStop(.3, "rgba(0,0,0,0)"); g.fillStyle = v; g.fillRect(0, 0, W, H); });
}
function grilleTex() {
  const t = canvasTex(512, 64, (g, W, H) => { g.fillStyle = "#a9a090"; g.fillRect(0, 0, W, H); g.fillStyle = "#3a352d"; for (let x = 6; x < W; x += 12) g.fillRect(x, H * .45, 7, H * .35); });
  t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}
function psuTex(pitch, lit) {                                           // one seat row's service unit: 3 reading lights, 3 gaspers, call button
  const draw = (emis) => canvasTex(512, 256, (g, W, H) => {
    g.fillStyle = emis ? "#000" : "#c9c1af"; g.fillRect(0, 0, W, H);
    if (!emis) { g.fillStyle = "rgba(0,0,0,.25)"; g.fillRect(0, 0, 6, H); g.fillRect(0, H - 6, W, 6); }
    for (let i = 0; i < 3; i++) { const x = W * (.2 + i * .14), y = H * .45;
      if (!emis) { g.fillStyle = "#77705f"; g.beginPath(); g.arc(x, y, 26, 0, 7); g.fill(); g.fillStyle = "#e9e2cf"; g.beginPath(); g.arc(x, y, 18, 0, 7); g.fill(); }
      else if (lit && i === 0) { const rg = g.createRadialGradient(x, y, 2, x, y, 22); rg.addColorStop(0, "#fff2d0"); rg.addColorStop(1, "#000"); g.fillStyle = rg; g.beginPath(); g.arc(x, y, 22, 0, 7); g.fill(); }
      if (!emis) { const gx = W * (.66 + i * .09); g.fillStyle = "#4b463c"; g.beginPath(); g.arc(gx, H * .45, 17, 0, 7); g.fill(); g.fillStyle = "#8d8676"; g.beginPath(); g.arc(gx, H * .45, 9, 0, 7); g.fill(); } }
    if (!emis) { g.fillStyle = "#2e3a5c"; g.fillRect(W * .9, H * .36, 30, 30); }
  }, !emis);
  return { map: draw(false), emissiveMap: draw(true) };
}
function signTex() {
  return canvasTex(512, 128, (g, W, H) => { g.fillStyle = "#151515"; g.fillRect(0, 0, W, H); g.fillStyle = "#f3e7c4"; g.font = "600 44px 'Inter Tight SemiBold'"; g.textAlign = "center"; g.textBaseline = "middle";
    g.fillText("NO SMOKING", W * .28, H / 2); g.fillText("FASTEN BELT", W * .74, H / 2); g.fillRect(W * .5 - 1, 18, 2, H - 36); });
}
function ceilingTex(k) {                                                // cove light baked as a gradient across the ceiling (u = across)
  return canvasTex(512, 8, (g, W) => { const gr = g.createLinearGradient(0, 0, W, 0);
    gr.addColorStop(0, `rgba(255,226,180,${k})`); gr.addColorStop(.18, `rgba(255,226,180,${k * .45})`); gr.addColorStop(.5, `rgba(255,226,180,${k * .18})`); gr.addColorStop(.82, `rgba(255,226,180,${k * .45})`); gr.addColorStop(1, `rgba(255,226,180,${k})`);
    g.fillStyle = "#000"; g.fillRect(0, 0, W, 8); g.fillStyle = gr; g.fillRect(0, 0, W, 8); });
}
function runnerTex(o = {}) {                                            // a 1970s aisle runner: a border band + a small repeating motif
  const t = canvasTex(256, 512, (g, W, H) => { const R = rng(9); g.fillStyle = o.base || "#5a3a2a"; g.fillRect(0, 0, W, H);
    g.fillStyle = o.band || "#8a6038"; g.fillRect(0, 0, 22, H); g.fillRect(W - 22, 0, 22, H); g.fillStyle = o.line || "#2c1d14"; g.fillRect(26, 0, 6, H); g.fillRect(W - 32, 0, 6, H);
    g.strokeStyle = o.motif || "rgba(150,100,55,.55)"; g.lineWidth = 5; for (let y = 0; y < H; y += 64) for (let x = 64; x < W - 40; x += 64) { g.beginPath(); g.moveTo(x, y + 8); g.lineTo(x + 22, y + 32); g.lineTo(x, y + 56); g.lineTo(x - 22, y + 32); g.closePath(); g.stroke(); }
    for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(${R() < .5 ? "0,0,0" : "255,230,200"},${R() * .07})`; g.fillRect(R() * W, R() * H, 2, 2); } });
  t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}
function nightPane(o = {}) {                                             // dark sky at altitude: a faint cloud deck, no city
  return canvasTex(256, 384, (g, W, H) => { const gr = g.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, o.top || "#04070c"); gr.addColorStop(.55, "#0a1120"); gr.addColorStop(1, o.bottom || "#141d2c");
    g.fillStyle = gr; g.fillRect(0, 0, W, H); const R = rng(o.seed ?? 3);
    for (let i = 0; i < 26; i++) { const x = R() * W, y = H * (.55 + R() * .45), r = 30 + R() * 70; const rg = g.createRadialGradient(x, y, 0, x, y, r); rg.addColorStop(0, `rgba(90,105,130,${.12 + R() * .12})`); rg.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = rg; g.fillRect(x - r, y - r, r * 2, r * 2); } });
}

// a texture's average colour -> material.color = target / average: a photo fabric keeps its weave / pattern, in the colour asked
export function tintTo(m, target) {
  const t = new THREE.Color(target); if (!m.map || !m.map.image) { m.color = t; return; }
  const c = document.createElement("canvas"); c.width = c.height = 16; const g = c.getContext("2d"); g.drawImage(m.map.image, 0, 0, 16, 16);
  const px = g.getImageData(0, 0, 16, 16).data; let r = 0, gg = 0, b = 0; for (let i = 0; i < px.length; i += 4) { r += px[i]; gg += px[i + 1]; b += px[i + 2]; }
  const n = px.length / 4, lin = v => Math.pow(v / n / 255, 2.2), avg = (lin(r) + lin(gg) + lin(b)) / 3;
  m.color = t.multiplyScalar(1 / Math.max(.08, avg)); if (Math.max(m.color.r, m.color.g, m.color.b) > 4) m.color.multiplyScalar(4 / Math.max(m.color.r, m.color.g, m.color.b));
}
// ------------------------------------------------------------------ the 1970s triple seat (one block = 3 seats), built once, instanced
async function seatBlock(ctx, rows) {
  const n = 3, sw = .46, R = rng(7), parts = {};
  const add = (key, geo, m4) => { (parts[key] = parts[key] || []).push(m4 ? geo.applyMatrix4(m4) : geo); };
  const M = (x, y, z, rx = 0, ry = 0, rz = 0, s = [1, 1, 1]) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), new THREE.Vector3(...s));
  const rec = rows.recline ?? .16, bz = -.14;
  // the seat back's side profile (local z = forward, y = up), leaning back by "recline": a lumbar bulge, a rounded top
  const prof = [[.0, .0], [.045, .1], [.06, .2], [.04, .34], [.015, .48], [.01, .6], [-.01, .66], [-.06, .69], [-.1, .66], [-.105, .5], [-.095, .25], [-.085, .05], [-.06, -.02]];
  const backShape = new THREE.Shape(prof.map(([z, y]) => new THREE.Vector2(z, y)));
  const backGeo = () => { const g = new THREE.ExtrudeGeometry(backShape, { depth: sw - .075, bevelEnabled: true, bevelThickness: .018, bevelSize: .016, bevelSegments: 3, curveSegments: 6, steps: 1 });
    g.rotateY(-Math.PI / 2); g.translate((sw - .075) / 2, 0, 0); return g; };      // shape x -> local z, extrude -> local -x (centred)
  const shellShape = new THREE.Shape([[-.088, .04], [-.098, .26], [-.106, .5], [-.1, .6], [-.112, .6], [-.118, .5], [-.11, .26], [-.1, .02]].map(([z, y]) => new THREE.Vector2(z, y)));
  const shellGeo = () => { const g = new THREE.ExtrudeGeometry(shellShape, { depth: sw - .06, bevelEnabled: true, bevelThickness: .008, bevelSize: .008, bevelSegments: 2, curveSegments: 4 }); g.rotateY(-Math.PI / 2); g.translate((sw - .06) / 2, 0, 0); return g; };
  // the antimacassar: a cloth folded over the top of the back (front flap + back flap), a little wavy
  const coverGeo = () => { const pts = []; const w = sw - .1;
    const path = [[.03, .5], [.02, .6], [.012, .65], [-.01, .695], [-.06, .715], [-.105, .69], [-.12, .64], [-.122, .54]];
    const curve = new THREE.CatmullRomCurve3(path.map(([z, y]) => new THREE.Vector3(0, y, z)));
    const g = new THREE.PlaneGeometry(w, 1, 8, 24), P = g.attributes.position;
    for (let i = 0; i < P.count; i++) { const x = P.getX(i), v = P.getY(i) + .5, p = curve.getPoint(v), t = curve.getTangent(v), nrm = new THREE.Vector3(0, -t.z, t.y).normalize();
      const off = .009 + .003 * Math.sin(x * 40 + v * 6) * (Math.abs(v - .45) * 2); P.setXYZ(i, x, p.y + nrm.y * off, p.z + nrm.z * off); void pts; }
    g.computeVertexNormals(); return g; };
  for (let i = 0; i < n; i++) {
    const x = (i - (n - 1) / 2) * sw;
    add("fabric", new RoundedBoxGeometry(sw - .05, .13, .48, 3, .045), M(x, .435, .03));
    add("fabric", new RoundedBoxGeometry(sw - .07, .05, .1, 2, .02), M(x, .5, .25, -.25));            // the rounded front roll
    const tilt = -rec;
    add("fabric", backGeo(), M(x, .47, bz, tilt));
    add("shell", shellGeo(), M(x, .47, bz, tilt));
    add("cover", coverGeo(), M(x, .47, bz, tilt));
    // tray table (stowed) + its latch + the seat pocket with a card, on the back shell
    const shellN = new THREE.Vector3(0, Math.sin(tilt), -Math.cos(tilt));
    add("tray", new RoundedBoxGeometry(sw - .12, .26, .014, 2, .006), M(x, .47 + .42 * Math.cos(rec), bz - .105 - .42 * Math.sin(rec), tilt));
    add("dark", new THREE.BoxGeometry(.04, .012, .012), M(x, .47 + .565 * Math.cos(rec), bz - .117 - .565 * Math.sin(rec), tilt));
    add("pocket", new RoundedBoxGeometry(sw - .1, .16, .02, 2, .008), M(x, .47 + .17 * Math.cos(rec), bz - .112 - .17 * Math.sin(rec), tilt + .06));
    add("card", new THREE.BoxGeometry(.14, .05, .003), M(x - .08, .47 + .26 * Math.cos(rec), bz - .114 - .26 * Math.sin(rec), tilt + .06, 0, .05));
    void shellN; void R;
  }
  for (let i = 0; i <= n; i++) {                                         // armrests: padded top on a frame, an ashtray in the aisle one
    const x = (i - n / 2) * sw;
    add("pad", new RoundedBoxGeometry(.05, .05, .4, 2, .018), M(x, .645, .02));
    add("frame", new THREE.BoxGeometry(.03, .14, .05), M(x, .555, .17));
    add("frame", new THREE.BoxGeometry(.03, .1, .36), M(x, .55, -.02));
    if (i === n || i === 0) add("chrome", new THREE.BoxGeometry(.03, .006, .045), M(x, .671, .12));
  }
  for (const x of [-(n * sw) / 2 + .14, (n * sw) / 2 - .14]) {          // legs: front + rear tubes to the floor track, a cross tube
    add("metal", new THREE.CylinderGeometry(.016, .016, .38, 10), M(x, .19, .17, .18));
    add("metal", new THREE.CylinderGeometry(.016, .016, .38, 10), M(x, .19, -.17, -.12));
    add("metal", new THREE.BoxGeometry(.05, .02, .1), M(x, .012, .21)); add("metal", new THREE.BoxGeometry(.05, .02, .1), M(x, .012, -.21));
  }
  add("metal", new THREE.CylinderGeometry(.018, .018, n * sw - .1, 10), M(0, .34, .14, 0, 0, Math.PI / 2));
  add("metal", new THREE.CylinderGeometry(.018, .018, n * sw - .1, 10), M(0, .34, -.15, 0, 0, Math.PI / 2));
  // materials
  const fabric = await pbr(ctx, rows.fabric ?? { tex: "poly_wool_herringbone" }, { size: .3, rough: .95, color: rows.color || "#7a2f22" });
  tintTo(fabric, rows.color || "#7a2f22");
  const fab = new THREE.MeshPhysicalMaterial({ color: fabric.color, map: fabric.map, normalMap: fabric.normalMap, roughnessMap: fabric.roughnessMap, roughness: .95, sheen: .5, sheenRoughness: .7, sheenColor: new THREE.Color("#e8d8c0"), envMapIntensity: .3 });
  if (fab.normalMap) fab.normalScale = new THREE.Vector2(.8, .8);
  const coverM = await pbr(ctx, rows.coverTex ?? { tex: "rough_linen" }, { size: .2, rough: .95, color: rows.cover || "#ebe4d4" });
  coverM.map = null; coverM.color = new THREE.Color(rows.cover || "#ebe4d4"); coverM.side = THREE.FrontSide;   // outside only: a camera tucked into a seat back sees through it (as before)      // the weave's relief only (the photo is dyed blue)
  const mats = { fabric: fab, cover: coverM, shell: std(rows.shell || "#b5ab96", { roughness: .45 }), tray: std(rows.shell || "#b5ab96", { roughness: .4 }), dark: std("#2a2722", { roughness: .5 }),
    pocket: std(rows.pocket || "#4a3a30", { roughness: .9 }), card: std("#e6dfcc", { roughness: .7 }), pad: std(rows.arm || "#2b2420", { roughness: .55 }), frame: std("#3b3833", { roughness: .45, metalness: .3 }),
    chrome: metal("#8e8c86", .3), metal: metal("#9a978f", .35) };
  // UVs: boxes and extrusions get metric planar UVs so the fabric weave keeps its real size
  const metric = g => { g = g.index ? g.toNonIndexed() : g; const P = g.attributes.position, N = g.attributes.normal || (g.computeVertexNormals(), g.attributes.normal), uv = new Float32Array(P.count * 2);
    for (let i = 0; i < P.count; i++) { const nx = Math.abs(N.getX(i)), ny = Math.abs(N.getY(i)), nz = Math.abs(N.getZ(i)); let u, v; if (ny >= nx && ny >= nz) { u = P.getX(i); v = P.getZ(i); } else if (nx >= nz) { u = P.getZ(i); v = P.getY(i); } else { u = P.getX(i); v = P.getY(i); } uv[i * 2] = u; uv[i * 2 + 1] = v; }
    g.setAttribute("uv", new THREE.BufferAttribute(uv, 2)); return g; };
  const out = {};
  for (const [k, list] of Object.entries(parts)) {
    const norm = list.map(g => { g = g.index ? g.toNonIndexed() : g; for (const a of Object.keys(g.attributes)) if (!["position", "normal", "uv"].includes(a)) g.deleteAttribute(a); if (!g.attributes.uv) g.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(g.attributes.position.count * 2), 2)); return k === "fabric" || k === "pocket" ? metric(g) : g; });
    out[k] = { geo: mergeGeometries(norm, false), mat: mats[k] };
  }
  return out;
}

// ------------------------------------------------------------------ the set
export async function cabin2(id, spec, ctx, H) {
  const scene = new THREE.Scene(), set = { id, scene, items: {}, acts: [], fx: [], anchors: Object.assign({}, spec.anchors || {}) };
  const d = (spec.size || [3.5, 14, 2.1])[1], R = spec.radius ?? 1.95, cy = (spec.height ?? 2.12) - R;
  scene.background = new THREE.Color(spec.bg || "#020304"); scene.environment = ctx.ENV; set.env = spec.env ?? .12;
  scene.fog = new THREE.FogExp2(spec.fogColor || "#0d0e10", spec.haze ?? .025);
  const zA = -d / 2 + .5, zB = d / 2 - .55, pitch = spec.windowPitch ?? .51, nb = Math.floor((zB - zA) / pitch), z0 = (zA + zB) / 2 - nb * pitch / 2, z1 = z0 + nb * pitch;
  const panelM = new THREE.MeshStandardMaterial({ map: panelTex(spec.panel || "#d6cdb9"), roughness: .55, envMapIntensity: .5 });
  const revealM = std(spec.revealColor || "#cfc6b2", { roughness: .45, side: THREE.DoubleSide });
  const paneM = new THREE.MeshBasicMaterial({ map: nightPane({ seed: 2 }), color: new THREE.Color("#ffffff").multiplyScalar(spec.windowGlow ?? .7), fog: false });
  const scratchM = new THREE.MeshPhysicalMaterial({ color: "#0a0d12", roughness: .08, transparent: true, opacity: .22, envMapIntensity: 1.2, depthWrite: false });
  const shadeM = std(spec.shadeColor || "#e4dccb", { roughness: .6, side: THREE.DoubleSide });
  const Rr = rng(spec.seed ?? 11), shadeK = spec.shades ?? .45;
  const wo = { winY: spec.windowY ?? 1.0, winW: spec.winW ?? .27, winH: spec.winH ?? .37, winR: spec.winR ?? .085, reveal: .095 };
  for (const sx of [1, -1]) {
    const S = sidewall(z0, z1, pitch, wo, sx);
    const pm = new THREE.Mesh(S.panel, panelM); pm.receiveShadow = true; pm.castShadow = true; scene.add(pm);
    const rm = new THREE.Mesh(S.reveal, revealM); rm.receiveShadow = true; scene.add(rm);
    const paneShape = (w, h, r) => { const s = new THREE.Shape(); s.moveTo(-w / 2 + r, -h / 2); s.lineTo(w / 2 - r, -h / 2); s.quadraticCurveTo(w / 2, -h / 2, w / 2, -h / 2 + r); s.lineTo(w / 2, h / 2 - r); s.quadraticCurveTo(w / 2, h / 2, w / 2 - r, h / 2); s.lineTo(-w / 2 + r, h / 2); s.quadraticCurveTo(-w / 2, h / 2, -w / 2, h / 2 - r); s.lineTo(-w / 2, -h / 2 + r); s.quadraticCurveTo(-w / 2, -h / 2, -w / 2 + r, -h / 2); return s; };
    const pg = new THREE.ShapeGeometry(paneShape(S.panes[0].w, S.panes[0].h, S.panes[0].r), 6);
    { const P = pg.attributes.position, uv = pg.attributes.uv; for (let i = 0; i < P.count; i++) uv.setXY(i, P.getX(i) / S.panes[0].w + .5, P.getY(i) / S.panes[0].h + .5); }
    const panes = new THREE.InstancedMesh(pg, paneM, S.panes.length), scr = new THREE.InstancedMesh(pg, scratchM, S.panes.length);
    const shades = [];
    S.panes.forEach((p, i) => {
      const m = new THREE.Matrix4().compose(p.at, p.q, new THREE.Vector3(1, 1, 1)); panes.setMatrixAt(i, m);
      const m2 = new THREE.Matrix4().compose(p.at.clone().addScaledVector(p.n, .05), p.q, new THREE.Vector3(1.04, 1.04, 1)); scr.setMatrixAt(i, m2);
      const f = Rr() < shadeK ? .25 + Rr() * .75 : 0;                 // the shade pulled down by f (0 = open)
      if (f > 0) { const up = new THREE.Vector3(0, 1, 0).applyQuaternion(p.q), sh = p.h * 1.02 * f;
        const c = p.at.clone().addScaledVector(p.n, .012).addScaledVector(up, p.h * .51 - sh / 2); shades.push(new THREE.Matrix4().compose(c, p.q, new THREE.Vector3(p.w * 1.02, sh, 1))); }
    });
    scene.add(panes, scr);
    if (shades.length) { const sm = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), shadeM, shades.length); shades.forEach((m, i) => sm.setMatrixAt(i, m)); sm.castShadow = true; scene.add(sm); }
    // dado (air-return grilles), PSU strip, bins, cove light
    const gt = grilleTex();
    const dado = new THREE.Mesh(strip(PROFILE.dado, z0, z1, sx), new THREE.MeshStandardMaterial({ map: gt, roughness: .6 })); dado.receiveShadow = true; scene.add(dado);
    { const g = dado.geometry, uv = g.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getY(i) / .5, uv.getX(i)); }
    const rows = spec.rows || { n: 10, from: -d / 2 + 1.6, pitch: .86 }, rp = rows.pitch ?? .86, rfrom = rows.from ?? -d / 2 + 1.6;
    const lit = (spec.lamps || []).length > 0;
    const pt = psuTex(rp, lit);                                         // canvas x = along z (one seat row), y = across the strip
    for (const t of [pt.map, pt.emissiveMap]) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1 / rp, 1); t.offset.set(-(rfrom - .25) / rp, 0); }
    const psuG = strip(PROFILE.psu, z0, z1, sx); { const uv = psuG.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getY(i), uv.getX(i)); }
    const psu = new THREE.Mesh(psuG, new THREE.MeshStandardMaterial({ map: pt.map, emissiveMap: pt.emissiveMap, emissive: "#ffe6b8", emissiveIntensity: 2.2, roughness: .5 }));
    psu.receiveShadow = true; scene.add(psu);
    if (spec.bins !== false) {
      const binM = new THREE.MeshStandardMaterial({ color: spec.binColor || "#dcd4c2", roughness: .42, envMapIntensity: .6 }), lat = std("#3d382f", { roughness: .5 });
      const pts = sx > 0 ? PROFILE.bin : PROFILE.bin.map(([x, y]) => [-x, y]).reverse();
      const shp = new THREE.Shape(pts.map(([x, y]) => new THREE.Vector2(x, y)));
      const bl = spec.binLen ?? 1.42, nbin = Math.max(1, Math.round((z1 - z0) / bl)), L = (z1 - z0) / nbin, geos = [], latches = [];
      for (let i = 0; i < nbin; i++) { const g = new THREE.ExtrudeGeometry(shp, { depth: L - .008, bevelEnabled: true, bevelThickness: .004, bevelSize: .004, bevelSegments: 2, curveSegments: 8 });
        g.translate(0, 0, z0 + i * L + .004); geos.push(g);
        latches.push(new THREE.BoxGeometry(.012, .028, .14).translate(sx * 1.074, 1.66, z0 + (i + .5) * L)); }
      const bins = new THREE.Mesh(mergeGeometries(geos), binM); bins.castShadow = bins.receiveShadow = true; scene.add(bins);
      scene.add(new THREE.Mesh(mergeGeometries(latches), lat));
      const cove = new THREE.Mesh(new THREE.BoxGeometry(.035, .012, z1 - z0 - .3), glow(spec.cove || "#ffe4bd", spec.coveGlow ?? 1.4)); cove.position.set(sx * 1.09, 1.958, (z0 + z1) / 2); scene.add(cove);
    }
    // the no-smoking signs every 3 rows (lit)
    const sg = new THREE.MeshStandardMaterial({ map: signTex(), emissiveMap: signTex(), emissive: "#ffffff", emissiveIntensity: .9, roughness: .4 });
    for (let i = 1; i < (rows.n ?? 10); i += 4) { const z = rfrom + i * rp + .2; const s = new THREE.Mesh(new THREE.PlaneGeometry(.2, .05), sg); s.position.set(sx * 1.3, 1.53, z); s.lookAt(sx * 1.0, 0, z); scene.add(s); }
  }
  // ceiling: the curved centre panels, cove light baked in, lens strips every ~2 m
  const ceilPts = smoothPts([...PROFILE.ceil, ...PROFILE.ceil.slice(0, -1).reverse().map(([x, y]) => [-x, y])], 32);
  const cg = strip(ceilPts, z0, z1, 1, 1);
  const ceilM = new THREE.MeshStandardMaterial({ color: spec.ceilColor || "#d9d1c0", roughness: .7, emissiveMap: ceilingTex(1), emissive: new THREE.Color(spec.cove || "#ffe4bd"), emissiveIntensity: (spec.coveGlow ?? 1.4) * .16 });
  const ceil = new THREE.Mesh(cg, ceilM); ceil.receiveShadow = true; scene.add(ceil);
  for (let z = z0 + 1.1; z < z1 - .2; z += 1.1) { const sp = strip(ceilPts, z - .004, z + .004, 1); const m = new THREE.Mesh(sp, std("#8f8778", { roughness: .8, side: THREE.DoubleSide })); m.position.y = -.002; scene.add(m); }
  // the floor: carpet under the seats, the aisle runner, seat tracks
  const carpet = await pbr(ctx, spec.floor ?? { tex: "dirty_carpet", color: "#5c4c3e" }, { size: 1.2, rough: 1 });
  const fl = new THREE.Mesh(new THREE.PlaneGeometry(PROFILE.floorX * 2, d).rotateX(-Math.PI / 2), carpet); fl.receiveShadow = true; scene.add(fl);
  { const uv = fl.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * PROFILE.floorX * 2, uv.getY(i) * d); }
  const aisle = spec.aisle ?? .52, rt = runnerTex(spec.carpet || {}); rt.repeat.set(1, d / .9);
  const run = new THREE.Mesh(new THREE.PlaneGeometry(aisle + .06, d).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ map: rt, roughness: 1 })); run.position.y = .003; run.receiveShadow = true; scene.add(run);
  const trackM = metal("#8c8a84", .4);
  for (const sx of [1, -1]) for (const dx of [-.55, .55]) { const t = new THREE.Mesh(new THREE.BoxGeometry(.035, .008, d - 1), trackM); t.position.set(sx * (aisle / 2 + .69) + dx * .98, .004, 0); scene.add(t); }
  // the exterior hull (aft / outside shots) - kept as before, a little wider than the new sidewall + reveals
  if (spec.hull !== false) {
    const hm = std(spec.hullColor || "#2b2e33", { roughness: .38, metalness: .55 });
    const hull = new THREE.Mesh(new THREE.CylinderGeometry(R + .14, R + .14, d, 72, 1, true), hm); hull.rotation.x = Math.PI / 2; hull.position.y = cy; hull.castShadow = true; scene.add(hull);
  }
  scene.add(new THREE.HemisphereLight("#9fb0c6", "#2b2118", spec.fill ?? .05));
  for (let z = -d / 2 + 1.5; z < d / 2 - 1; z += 2.6) { const p = new THREE.PointLight(spec.cove || "#ffe0b4", spec.cabinLight ?? .9, 4.5, 2); p.position.set(0, 1.85, z); scene.add(p); }
  // seat rows: instanced per material (each block = 3 seats), two blocks a row, facing the nose (-z)
  const rows = spec.rows || { n: 10, from: -d / 2 + 1.6, pitch: .86 };
  const blk = await seatBlock(ctx, rows), places = [];
  for (let i = 0; i < (rows.n ?? 10); i++) { if ((rows.skip || []).includes(i)) continue; const z = (rows.from ?? -d / 2 + 1.6) + i * (rows.pitch ?? .86);
    for (const sx of [-1, 1]) places.push(new THREE.Matrix4().compose(new THREE.Vector3(sx * (aisle / 2 + .76), 0, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(0, Math.PI, 0)), new THREE.Vector3(1, 1, 1))); }
  for (const { geo, mat } of Object.values(blk)) { const im = new THREE.InstancedMesh(geo, mat, places.length); places.forEach((m, i) => im.setMatrixAt(i, m)); im.castShadow = im.receiveShadow = true; scene.add(im); }
  // the ends: the forward bulkhead with a curtained doorway (a dim galley beyond), the aft wall (+ the open door + airstair)
  const endPts = [[PROFILE.floorX, 0], ...PROFILE.dado.slice(1), ...PROFILE.side.slice(1), ...PROFILE.psu.slice(1), [1.112, 1.95], ...PROFILE.ceil];
  // the last half metre before each end wall (no window bay fits there): plain wall + bin fronts + ceiling, so no gap shows the black
  // void between the last bin / panel and the end wall
  { const fillM = std(spec.panel || "#d6cdb9", { roughness: .55, side: THREE.DoubleSide }), prof = [[PROFILE.floorX, 0], ...PROFILE.dado.slice(1), ...sideCurve.getSpacedPoints(20).slice(1).map(v => [v.x, v.y]), ...PROFILE.psu.slice(1), [1.112, 1.95], ...smoothPts(PROFILE.ceil, 12)];
    for (const sx of [1, -1]) for (const [za, zb] of [[-d / 2, z0 + .002], [z1 - .002, d / 2]]) {
      const m = new THREE.Mesh(strip(prof, za, zb, sx), fillM); m.receiveShadow = true; scene.add(m); } }
  // the hull below the floor: a belly plane under the floor and the end caps closed down to the hull, so an exterior shot through the
  // tail cone's stair opening sees the dark hull, never the lit cabin through the underside of a one-sided floor
  if (spec.hull !== false) {
    const hullM = std(spec.hullColor || "#2b2e33", { roughness: .38, metalness: .55, side: THREE.DoubleSide }), R2 = R + .14;
    const belly = new THREE.Mesh(new THREE.PlaneGeometry(PROFILE.floorX * 2 + .02, d).rotateX(Math.PI / 2), hullM); belly.position.y = -.006; scene.add(belly);
    for (const [ze, hole] of [[-d / 2 - .012, (spec.bulkhead || {}).curtain !== false ? { w: .62, h: 1.9 } : null], [d / 2 + .012, (spec.aft || {}).open ? { w: (spec.aft || {}).w ?? .9, h: (spec.aft || {}).h ?? 1.85 } : null]]) {
      const cap = new THREE.Shape(); cap.absarc(0, cy, R2, 0, Math.PI * 2, false);
      if (hole) { const hp = new THREE.Path(); hp.moveTo(-hole.w / 2, .002); hp.lineTo(hole.w / 2, .002); hp.lineTo(hole.w / 2, hole.h); hp.lineTo(-hole.w / 2, hole.h); hp.lineTo(-hole.w / 2, .002); cap.holes.push(hp); }
      const m = new THREE.Mesh(new THREE.ShapeGeometry(cap, 48), hullM); m.position.z = ze; scene.add(m);
    }
  }
  const full = [...endPts, ...endPts.slice(0, -1).reverse().map(([x, y]) => [-x, y])];
  const endWall = (zEnd, door, inward) => {
    const s = new THREE.Shape(full.map(([x, y]) => new THREE.Vector2(x, y)));
    if (door) { const hp = new THREE.Path(); hp.moveTo(-door.w / 2, .002); hp.lineTo(door.w / 2, .002); hp.lineTo(door.w / 2, door.h); hp.lineTo(-door.w / 2, door.h); hp.lineTo(-door.w / 2, .002); s.holes.push(hp); }
    const g = new THREE.ShapeGeometry(s, 16);
    const inner = new THREE.Mesh(g, std(spec.endWall || "#c9bfab", { roughness: .6, side: inward ? THREE.FrontSide : THREE.BackSide }));
    const outer = new THREE.Mesh(g, std(spec.hullColor || "#2b2e33", { roughness: .38, metalness: .55, side: inward ? THREE.BackSide : THREE.FrontSide }));
    for (const m of [inner, outer]) { m.position.z = zEnd; m.receiveShadow = true; scene.add(m); }
  };
  const fwd = spec.bulkhead || {};
  endWall(-d / 2, fwd.curtain !== false ? { w: .62, h: 1.9 } : null, true);
  if (fwd.curtain !== false) {                                          // the curtain, gathered to one side, folds as a sine sheet
    const cw = .62 * (fwd.drawn ?? .7), g = new THREE.PlaneGeometry(cw, 1.88, 40, 1), P = g.attributes.position;
    for (let i = 0; i < P.count; i++) P.setZ(i, .025 * Math.sin(P.getX(i) / cw * Math.PI * 9));
    g.computeVertexNormals(); const c = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: fwd.color || "#5a3428", roughness: .95, side: THREE.DoubleSide }));
    c.position.set(-.31 + cw / 2, .95, -d / 2 + .03); c.castShadow = true; scene.add(c);
    const gl = new THREE.Mesh(new THREE.PlaneGeometry(.7, 1.9), new THREE.MeshBasicMaterial({ color: new THREE.Color(fwd.glow || "#c99a63").multiplyScalar(fwd.glowInt ?? .25) })); gl.position.set(0, .95, -d / 2 - .8); scene.add(gl);
  }
  const aft = spec.aft || {}, door = aft.open ? { w: aft.w ?? .9, h: aft.h ?? 1.85 } : null;
  endWall(d / 2, door ?? { w: .62, h: 1.9 }, false);
  if (!door) { const lav = new THREE.Mesh(new THREE.PlaneGeometry(.62, 1.9), std("#b9ae97", { roughness: .5 })); lav.position.set(0, .95, d / 2 - .01); lav.rotation.y = Math.PI; scene.add(lav);
    const h = new THREE.Mesh(new THREE.BoxGeometry(.03, .1, .03), metal("#cfcfc8", .2)); h.position.set(.22, 1.0, d / 2 - .03); scene.add(h); }
  if (door && spec.tail !== false) {                                    // the tail cone + airstair (as before), for compatibility
    const L = spec.tailLen ?? 5.5, N = 18, S2 = 72, R2 = R + .14, pos = [], idx = [], open = DEG(spec.tailOpen ?? 30);
    for (let k = 0; k <= N; k++) { const u = k / N, r = R2 * (1 - .8 * Math.pow(u, 1.1)), yc = cy + (R2 - r) * .92;
      for (let j = 0; j <= S2; j++) { const a = j / S2 * Math.PI * 2; pos.push(Math.cos(a) * r, yc + Math.sin(a) * r, d / 2 + u * L); } }
    for (let k = 0; k < N; k++) for (let j = 0; j < S2; j++) { const a = (j + .5) / S2 * Math.PI * 2; if (Math.abs(a - Math.PI * 1.5) < open && k / N < .6) continue;
      const p = k * (S2 + 1) + j, q = p + S2 + 1; idx.push(p, q, p + 1, p + 1, q, q + 1); }
    const tg = new THREE.BufferGeometry(); tg.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); tg.setIndex(idx); tg.computeVertexNormals();
    const tail = new THREE.Mesh(tg, std(spec.hullColor || "#2b2e33", { roughness: .38, metalness: .55, side: THREE.DoubleSide })); tail.castShadow = tail.receiveShadow = true; scene.add(tail);
  }
  const lampPos = [];
  if (door) {
    const st = new THREE.Group(); st.position.set(0, 0, d / 2); scene.add(st); set.items.stairs = st; st.rotation.x = DEG(aft.stairs ?? 0);
    const stM = metal("#5b5d60", .45);
    for (let i = 0; i < 10; i++) { const tr = new THREE.Mesh(new THREE.BoxGeometry(door.w - .06, .04, .3), stM); tr.position.set(0, -i * .2 - .02, .15 + i * .26); tr.castShadow = tr.receiveShadow = true; st.add(tr); }
    for (const x of [-door.w / 2 + .02, door.w / 2 - .02]) { const rail = new THREE.Mesh(new THREE.CylinderGeometry(.02, .02, 3.2, 8), stM); rail.position.set(x, .5, 1.3); rail.rotation.x = DEG(52); st.add(rail); }
    const cold = new THREE.SpotLight(aft.light || "#9fb6d6", aft.int ?? 25, 12, DEG(40), .6, 2); cold.position.set(0, 2.6, d / 2 + 2.2); cold.target.position.set(0, -.5, d / 2 + 1); scene.add(cold, cold.target);
    if (aft.rain !== false) scene.add(rain(Object.assign({ area: [-2.5, -3, d / 2 + .3, 2.5, 3.2, d / 2 + 5], n: 2500, alpha: .22 }, aft.rain || {}), [[0, 1.5, d / 2 + .6]]));
    set.anchors.door = set.anchors.door || [0, 1.1, d / 2];
  }
  for (const lp of spec.lamps || []) {                                  // reading lights (from the PSU) / spots on chosen seats
    const o = Object.assign({ angle: 26, int: 6, color: "#ffe2b4", cone: .1 }, lp), at = o.at.length === 3 ? o.at : [Math.sign(o.at[0] || 1) * Math.min(1.45, Math.max(1.15, Math.abs(o.at[0]) + .45)), 1.54, o.at[1]], to = o.to || [o.at.length === 3 ? at[0] : o.at[0], .45, at[2]];
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(.024, .024, .01, 16), glow(o.color, 9)); disc.position.set(at[0], at[1] - .002, at[2]); scene.add(disc);
    const s = new THREE.SpotLight(o.color, o.int, 6, DEG(o.angle), .65, 2); s.position.set(at[0], at[1] - .02, at[2]); s.target.position.set(...to);
    if (o.shadow !== false) { s.castShadow = true; s.shadow.mapSize.set(1024, 1024); s.shadow.bias = -.0002; s.shadow.normalBias = .015; s.shadow.radius = 4; }
    scene.add(s, s.target); if (o.cone > 0) scene.add(cone([at[0], at[1] - .02, at[2]], to, { angle: o.angle, alpha: o.cone, color: o.color })); lampPos.push(at);
  }
  await H.addItems(set, spec, ctx, null);
  if (spec.dust !== false) scene.add(H.dust(Object.assign({ area: [-1.6, 0, -d / 2, 1.6, 2.1, d / 2], n: 600, size: 6, alpha: .25, color: "#ffe6c2" }, spec.dust || {}), ctx));
  H.addEffects(set, spec, ctx);
  set.acts = spec.acts || [];
  set.anchor = n => set.anchors[n] || (set.items[n] ? (() => { const b = new THREE.Box3().setFromObject(set.items[n]); const c = b.getCenter(new THREE.Vector3()); return [c.x, b.max.y * .9, c.z]; })() : null);
  set.update = (t) => { H.applyActs(set, t, ctx); scene.traverse(o => { if (o.userData.dust) o.userData.dust.uniforms.t.value = t; if (o.userData.rain) o.userData.rain.uniforms.t.value = t; }); };
  set.dof = spec.dof || { aperture: 1.6, maxblur: 10 };
  return set;
}
