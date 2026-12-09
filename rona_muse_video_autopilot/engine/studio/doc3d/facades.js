// doc3d CASE FILE kit: building facades with DEPTH (replaces interior.js facade() = a box with painted windows).
// The front wall is a real slab with the openings cut through it (deep reveals that catch light and shadow); every window has a
// frame + meeting rail, a sill and a head (a keystone on brick), dark reflective glass or a LIT ROOM behind it (a real box: lit back
// wall with furniture / people silhouettes, a ceiling pool, blinds on some) so the windows have parallax when the camera moves;
// string courses, a moulded cornice with dentils, a parapet with coping, rooftop units; per style:
//   "brick"     (street buildings): rusticated base or STOREFRONTS (lit display windows, stall risers, recessed doors, painted sign
//               boards with generic text, striped awnings), fire-escape-free 1920s-60s brick
//   "modern"    (the 1960s airport terminal): precast panels with vertical fins, a ribbon window band, a glazed hall at ground level
//               with a real lit interior (ceiling light grid, counters, seat rows), a deep canopy with downlights, roof letters
//   "classical" (a federal building / bank): ashlar stone, tall bronze windows, a colonnade of FLUTED columns with bases and
//               capitals, a full entablature, a pediment with raking cornices + inscription, bronze doors, steps, uplights
// Same keys as the old facade + "style", "reveal", "storefronts", "awning", "cornice", "roofUnits", "interiors", "fins".
// Everything repeated is merged per material (a building = ~15-25 draw calls).
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { pbr, boxUV, std, canvasTex, sign3d } from "./kit.js";

const DEG = THREE.MathUtils.degToRad;
function rng(seed) { let a = (seed >>> 0) || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const M4 = (x, y, z, ry = 0, sx = 1, sy = 1, sz = 1, rx = 0, rz = 0) => new THREE.Matrix4().compose(new THREE.Vector3(x, y, z), new THREE.Quaternion().setFromEuler(new THREE.Euler(rx, ry, rz)), new THREE.Vector3(sx, sy, sz));

class Batch {                                                           // geometry per material, merged into one mesh each
  constructor() { this.m = new Map(); }
  add(mat, geo, m4, metric) {
    let g = geo.index ? geo.toNonIndexed() : geo.clone(); if (m4) g.applyMatrix4(m4);
    for (const a of Object.keys(g.attributes)) if (!["position", "normal", "uv"].includes(a)) g.deleteAttribute(a);
    if (!g.attributes.normal) g.computeVertexNormals();
    if (metric || !g.attributes.uv) boxUV(g, metric || 1);
    if (!this.m.has(mat)) this.m.set(mat, []); this.m.get(mat).push(g);
  }
  build(group, shadow = true) {
    for (const [mat, list] of this.m) { if (!list.length) continue; const mesh = new THREE.Mesh(mergeGeometries(list, false), mat); mesh.castShadow = shadow && !mat.userData.noCast; mesh.receiveShadow = true; group.add(mesh); }
  }
}
// the front slab: a w x h rectangle with rectangular (optionally arched) holes, extruded `thick` back from z = 0
function slab(w, h, holes, thick, x0 = -w / 2, y0 = 0) {
  const s = new THREE.Shape(); s.moveTo(x0, y0); s.lineTo(x0 + w, y0); s.lineTo(x0 + w, y0 + h); s.lineTo(x0, y0 + h); s.lineTo(x0, y0);
  for (const o of holes) { const p = new THREE.Path(); p.moveTo(o.x0, o.y0); p.lineTo(o.x1, o.y0);
    if (o.arch) { p.lineTo(o.x1, o.y1 - (o.x1 - o.x0) / 2); p.absarc((o.x0 + o.x1) / 2, o.y1 - (o.x1 - o.x0) / 2, (o.x1 - o.x0) / 2, 0, Math.PI, false); } else { p.lineTo(o.x1, o.y1); p.lineTo(o.x0, o.y1); }
    p.lineTo(o.x0, o.y0); s.holes.push(p); }
  const g = new THREE.ExtrudeGeometry(s, { depth: thick, bevelEnabled: false, curveSegments: 10 }); g.translate(0, 0, -thick); return g;
}
// a moulding profile (y, z offsets from the wall) swept along x from xa to xb -> a cornice / string course
function moulding(prof, xa, xb, y, z = 0) {
  const pos = [], idx = [], n = prof.length;
  for (const x of [xa, xb]) for (const [dy, dz] of prof) pos.push(x, y + dy, z + dz);
  for (let i = 0; i < n - 1; i++) { const a = i, b = i + 1, c = n + i, d = n + i + 1; idx.push(a, c, b, b, c, d); }
  // end caps (fan) so it reads solid at the corners
  for (const [base, flip] of [[0, true], [n, false]]) for (let i = 1; i < n - 1; i++) flip ? idx.push(base, base + i + 1, base + i) : idx.push(base, base + i, base + i + 1);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); const gg = g.toNonIndexed(); gg.computeVertexNormals(); return gg;
}
const CORNICE = [[0, 0], [0, .12], [.06, .14], [.1, .2], [.16, .3], [.24, .42], [.3, .5], [.42, .52], [.46, .55], [.5, .55], [.5, 0]].map(([y, z]) => [y, z]);
const BAND = [[0, 0], [0, .05], [.05, .08], [.2, .08], [.24, .04], [.26, 0]];

// ------------------------------------------------------------------ lit rooms behind windows (baked light, parallax)
const ROOMS = new Map();
function roomMats(lit, kind) {
  const key = lit + kind; if (ROOMS.has(key)) return ROOMS.get(key);
  const R = rng(kind * 31 + 7), col = new THREE.Color(lit);
  const back = canvasTex(256, 256, (g, W, H) => {
    const wall = ["#c99b62", "#b98e64", "#a98a6a", "#cfae7c"][kind % 4]; g.fillStyle = wall; g.fillRect(0, 0, W, H);
    const lx = W * (.2 + R() * .6), rg = g.createRadialGradient(lx, H * .25, 5, lx, H * .4, W * .8); rg.addColorStop(0, "rgba(255,235,200,.9)"); rg.addColorStop(1, "rgba(40,25,15,.75)"); g.fillStyle = rg; g.fillRect(0, 0, W, H);
    g.fillStyle = "rgba(30,20,12,.75)";
    if (kind % 3 === 0) { g.fillRect(W * .1, H * .55, W * .5, H * .45); g.fillRect(W * .65, H * .35, W * .25, H * .65); }       // a cabinet + a shelf
    if (kind % 3 === 1) { g.fillRect(W * .15, H * .2, W * .3, H * .22); g.fillStyle = "rgba(60,40,25,.6)"; g.fillRect(W * .55, H * .6, W * .4, H * .4); }   // a framed picture + a sofa
    if (kind % 3 === 2) { g.fillRect(W * .05, H * .62, W * .9, H * .06); g.fillRect(W * .1, H * .68, W * .05, H * .32); g.fillRect(W * .8, H * .68, W * .05, H * .32); }   // a desk
    if (kind % 4 === 1) { g.fillStyle = "rgba(15,10,8,.85)"; g.beginPath(); g.ellipse(W * .62, H * .45, 16, 20, 0, 0, 7); g.fill(); g.fillRect(W * .62 - 26, H * .52, 52, H * .5); }   // someone
  });
  const ceil = canvasTex(64, 64, (g, W, H) => { const rg = g.createRadialGradient(W / 2, H * .6, 2, W / 2, H * .6, W * .7); rg.addColorStop(0, "#fff0d6"); rg.addColorStop(1, "#3a2a1c"); g.fillStyle = rg; g.fillRect(0, 0, W, H); });
  const mk = (map, k) => new THREE.MeshBasicMaterial({ map, color: col.clone().multiplyScalar(k), fog: true });
  const side = new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(.28) });
  const floor = new THREE.MeshBasicMaterial({ color: col.clone().multiplyScalar(.16) });
  const r = [side, side, mk(ceil, .9), floor, new THREE.MeshBasicMaterial({ visible: false }), mk(back, 1)];
  for (const m of r) { m.side = THREE.BackSide; m.userData.noCast = true; }
  ROOMS.set(key, r); return r;
}
const BLINDS = new Map();
function blindsMat(lit) {
  if (BLINDS.has(lit)) return BLINDS.get(lit);
  const m = new THREE.MeshBasicMaterial({ map: canvasTex(64, 256, (g, W, H) => { for (let y = 0; y < H; y += 10) { g.fillStyle = "rgba(255,228,190,1)"; g.fillRect(0, y, W, 6); g.fillStyle = "rgba(90,60,35,1)"; g.fillRect(0, y + 6, W, 4); } }),
    color: new THREE.Color(lit).multiplyScalar(.75), transparent: true, opacity: .9 });
  BLINDS.set(lit, m); return m;
}

// ------------------------------------------------------------------ the facade
export async function facade2(b, ctx) {
  const g = new THREE.Group(), w = b.w ?? 12, h = b.h ?? 12, d = b.d ?? 8, R = rng(b.seed ?? 7);
  const style = b.style || (b.columns ? "classical" : (b.ground === "terminal" || b.ground === "glass" || b.ground === "lobby") ? "modern" : "brick");
  const wallM = await pbr(ctx, b.tex ?? b.color ?? (style === "classical" ? "sandstone_blocks_08" : style === "modern" ? "concrete_tile_facade" : "large_red_bricks"), { size: b.size ?? (style === "brick" ? 1.6 : 2.4), color: b.tint });
  const stoneM = await pbr(ctx, b.stone ?? (style === "brick" ? "#a39b8b" : "#b9b2a4"), { size: 2, rough: .75 });
  const trimM = std(b.trim || (style === "modern" ? "#2a2c2f" : style === "classical" ? "#4a3a24" : "#e8e2d4"), { roughness: style === "classical" ? .35 : .55, metalness: style === "classical" ? .6 : style === "modern" ? .5 : 0 });
  const glassM = new THREE.MeshPhysicalMaterial({ color: "#0b0f15", roughness: .05, metalness: .4, envMapIntensity: .7, clearcoat: 1 });
  const glassLit = new THREE.MeshPhysicalMaterial({ color: "#ffffff", roughness: .04, transparent: true, opacity: .1, envMapIntensity: .8, depthWrite: false }); glassLit.userData.noCast = true;
  const litCol = b.litColor || "#ffd7a3", litInt = b.litInt ?? 1.2, reveal = b.reveal ?? (style === "brick" ? .28 : style === "classical" ? .45 : .32);
  const B = new Batch();
  const gh = b.groundH ?? Math.min(4.2, h * .32), floors = b.floors ?? Math.max(0, Math.floor((h - gh) / 3.3)), bays = b.bays ?? Math.max(1, Math.round(w / 2.6));
  const bw = b.winW ?? (style === "classical" ? 1.5 : 1.15), bh = b.winH ?? (style === "classical" ? 2.6 : 1.7);
  const holes = [], wins = [];
  const fh = floors ? (h - gh - .9) / floors : 0;
  for (let f = 0; f < floors; f++) for (let i = 0; i < bays; i++) {
    const x = -w / 2 + (i + .5) * w / bays, y = gh + f * fh + (fh - bh) * .45 + .3;
    if (style === "modern") continue;                                   // modern: one ribbon band per floor (below)
    holes.push({ x0: x - bw / 2, x1: x + bw / 2, y0: y, y1: y + bh, arch: style === "brick" && b.arches && f === floors - 1 });
    wins.push({ x, y, w: bw, h: bh, lit: R() < (b.lit ?? .25), kind: Math.floor(R() * 12), blinds: R() < .45 ? .2 + R() * .6 : 0 });
  }
  if (style === "modern") for (let f = 0; f < floors; f++) {           // a ribbon window band per floor, mullions every bay
    const y = gh + f * fh + (fh - bh) * .5 + .2; holes.push({ x0: -w / 2 + .6, x1: w / 2 - .6, y0: y, y1: y + bh });
    const n = bays * 2; for (let i = 0; i < n; i++) { const x = -w / 2 + .6 + (i + .5) * (w - 1.2) / n; wins.push({ x, y, w: (w - 1.2) / n, h: bh, lit: R() < (b.lit ?? .25), kind: Math.floor(R() * 12), blinds: R() < .5 ? .3 + R() * .5 : 0, ribbon: true }); }
  }
  // ground floor openings
  const gf = b.ground || (style === "brick" ? "shops" : "door"), fronts = [];
  if (style === "modern" && gf !== "none") holes.push({ x0: -(b.glassW ?? w * .85) / 2, x1: (b.glassW ?? w * .85) / 2, y0: .25, y1: gh - .45 });
  if (style === "brick" && gf === "shops") {
    const sf = b.storefronts || [{ text: "PHARMACY" }, { text: "DINER", lit: 1.2 }, { text: "HARDWARE" }];
    const sw = w / sf.length;
    sf.forEach((s, i) => { const cx = -w / 2 + (i + .5) * sw, ww = Math.min(sw - 1.2, s.w ?? 5.2); holes.push({ x0: cx - ww / 2, x1: cx + ww / 2, y0: .15, y1: gh - 1.05 }); fronts.push(Object.assign({ cx, ww }, s)); });
  } else if (style === "brick" && gf === "door") { const dw = b.doorW ?? 1.6; holes.push({ x0: (b.doorX ?? 0) - dw / 2, x1: (b.doorX ?? 0) + dw / 2, y0: 0, y1: 2.7 }); }
  if (style === "classical") { const dw = b.doorW ?? 2.2; holes.push({ x0: -dw / 2, x1: dw / 2, y0: .6, y1: .6 + 3.6 }); }
  // the slab (front wall with the openings) + the building behind it
  const slabT = reveal + .12;
  B.add(wallM, slab(w, h, holes, slabT), null, 1);
  {                                                                      // the building behind: sides, top, back - NO front face (the rooms behind
    const bx = new THREE.BoxGeometry(w - .02, h - .01, d - slabT).translate(0, h / 2, -slabT - (d - slabT) / 2).toNonIndexed(), A = bx.attributes;   // the windows must show)
    const keep = bx.groups.filter(gr => gr.materialIndex !== 4), part = new THREE.BufferGeometry();
    for (const a of ["position", "normal", "uv"]) { const src = A[a], out = []; for (const gr of keep) out.push(...src.array.slice(gr.start * src.itemSize, (gr.start + gr.count) * src.itemSize)); part.setAttribute(a, new THREE.Float32BufferAttribute(out, src.itemSize)); }
    B.add(wallM, part, null, 1);
    const back = std("#0d0c0b", { roughness: 1, side: THREE.BackSide }); B.add(back, new THREE.BoxGeometry(w - .1, h - .1, d - slabT - .1).translate(0, h / 2, -slabT - (d - slabT) / 2), null);   // a dark inside
  }
  // windows: frame (+ meeting rail / mullions), sill, head; glass or a lit room behind; blinds
  const fr = .055;
  for (const o of wins) {
    const z = -reveal;
    if (!o.ribbon) {
      for (const [x0, y0, x1, y1] of [[o.x - o.w / 2, o.y, o.x + o.w / 2, o.y + fr], [o.x - o.w / 2, o.y + o.h - fr, o.x + o.w / 2, o.y + o.h], [o.x - o.w / 2, o.y, o.x - o.w / 2 + fr, o.y + o.h], [o.x + o.w / 2 - fr, o.y, o.x + o.w / 2, o.y + o.h],
        [o.x - o.w / 2, o.y + o.h * .52 - .025, o.x + o.w / 2, o.y + o.h * .52 + .025], ...(style === "classical" ? [[o.x - .02, o.y, o.x + .02, o.y + o.h], [o.x - o.w / 2, o.y + o.h * .8 - .02, o.x + o.w / 2, o.y + o.h * .8 + .02]] : [])])
        B.add(trimM, new THREE.BoxGeometry(x1 - x0, y1 - y0, .07).translate((x0 + x1) / 2, (y0 + y1) / 2, z + .02));
      if (style !== "modern") {
        B.add(stoneM, new THREE.BoxGeometry(o.w + .22, .09, .18).translate(o.x, o.y - .045, .06), null, 1);       // sill, proud of the wall
        if (style === "brick") { B.add(stoneM, new THREE.BoxGeometry(o.w + .3, .2, .06).translate(o.x, o.y + o.h + .1, .02), null, 1); B.add(stoneM, new THREE.BoxGeometry(.2, .26, .08).translate(o.x, o.y + o.h + .12, .035), null, 1); }
        else { B.add(stoneM, new THREE.BoxGeometry(o.w + .4, .14, .16).translate(o.x, o.y + o.h + .18, .06), null, 1); }
      }
    } else B.add(trimM, new THREE.BoxGeometry(.06, o.h, .1).translate(o.x - o.w / 2, o.y + o.h / 2, z + .02));
    if (o.lit && b.interiors !== false) {
      const rd = style === "modern" ? 2.4 : 1.6;
      const box = new THREE.BoxGeometry(o.w, o.h, rd); box.translate(o.x, o.y + o.h / 2, z - rd / 2 - .01);
      const mats = roomMats(litCol, o.kind), groups = box.groups;
      // split the box by its 6 material groups into the batch
      const nonIdx = box.toNonIndexed(); for (const gr of groups) { const part = new THREE.BufferGeometry(); for (const a of ["position", "normal", "uv"]) { const A = nonIdx.attributes[a]; part.setAttribute(a, new THREE.BufferAttribute(A.array.slice(gr.start * A.itemSize, (gr.start + gr.count) * A.itemSize), A.itemSize)); }
        if (mats[gr.materialIndex].visible !== false) B.add(mats[gr.materialIndex], part, null); }
      B.add(glassLit, new THREE.PlaneGeometry(o.w, o.h).translate(o.x, o.y + o.h / 2, z - .005), null);
      if (o.blinds) B.add(blindsMat(litCol), new THREE.PlaneGeometry(o.w * .96, o.h * o.blinds).translate(o.x, o.y + o.h * (1 - o.blinds / 2) - .02, z - .03), null);
    } else B.add(glassM, new THREE.PlaneGeometry(o.w, o.h).translate(o.x, o.y + o.h / 2, z - .01), null);
  }
  // horizontal articulation: a string course over the ground floor, bands, the cornice + dentils, the parapet + coping
  if (style !== "modern") {
    B.add(stoneM, moulding(BAND, -w / 2 - .05, w / 2 + .05, gh - .05), null, 1);
    if (b.cornice !== false) {
      B.add(stoneM, moulding(CORNICE, -w / 2 - .25, w / 2 + .25, h - .55), null, 1);
      for (let x = -w / 2 + .1; x < w / 2 - .05; x += .22) B.add(stoneM, new THREE.BoxGeometry(.1, .12, .12).translate(x, h - .55 + .08, .1), null, 1);
      B.add(wallM, new THREE.BoxGeometry(w + .02, .7, .3).translate(0, h + .35, -.15), null, 1);
      B.add(stoneM, new THREE.BoxGeometry(w + .12, .08, .42).translate(0, h + .74, -.14), null, 1);
    }
  } else {
    // modern: vertical fins at every bay, floor slabs as projecting bands, a flat parapet
    const nf = b.fins ?? bays + 1;
    for (let i = 0; i < nf; i++) { const x = -w / 2 + i * w / (nf - 1); B.add(stoneM, new THREE.BoxGeometry(.22, h - gh + .2, .55).translate(Math.max(-w / 2 + .11, Math.min(w / 2 - .11, x)), gh + (h - gh) / 2, .27), null, 1); }
    for (let f = 0; f <= floors; f++) B.add(stoneM, new THREE.BoxGeometry(w + .1, .25, .35).translate(0, gh + f * fh - .05, .17), null, 1);
    B.add(stoneM, new THREE.BoxGeometry(w + .2, .5, .5).translate(0, h + .2, .05), null, 1);
  }
  // rooftop units (silhouettes against the sky)
  const unitM = std("#3a3a38", { roughness: .7 });
  if (b.roofUnits !== false) { const n = 1 + Math.floor(R() * 3); for (let i = 0; i < n; i++) { const uw = 1.2 + R() * 2.2, uh = .9 + R() * 1.4; B.add(unitM, new THREE.BoxGeometry(uw, uh, 1.4 + R()).translate(-w / 2 + 1.5 + R() * (w - 3), h + uh / 2, -1.5 - R() * (d - 3)), null); } }
  // ---------------- ground floors
  if (style === "brick" && gf === "shops") for (const s of fronts) {
    const x0 = s.cx - s.ww / 2, x1 = s.cx + s.ww / 2, top = gh - 1.05, lit = s.lit ?? 1;
    B.add(trimM, new THREE.BoxGeometry(s.ww, .5, .12).translate(s.cx, .4, -.22), null);                          // stall riser
    for (const x of [x0 + .04, s.cx - .55, s.cx + .55, x1 - .04]) B.add(trimM, new THREE.BoxGeometry(.07, top - .65, .08).translate(x, .65 + (top - .65) / 2, -.26), null);
    B.add(trimM, new THREE.BoxGeometry(s.ww, .07, .1).translate(s.cx, top - .03, -.26), null);
    const room = new THREE.BoxGeometry(s.ww - .1, top - .2, 3.2).translate(s.cx, .1 + (top - .2) / 2, -.3 - 1.6);
    const mats = roomMats(s.color || "#ffe2b0", 2 + (s.text || "").length); const ni = room.toNonIndexed();
    for (const gr of room.groups) { const part = new THREE.BufferGeometry(); for (const a of ["position", "normal", "uv"]) { const A = ni.attributes[a]; part.setAttribute(a, new THREE.BufferAttribute(A.array.slice(gr.start * A.itemSize, (gr.start + gr.count) * A.itemSize), A.itemSize)); }
      if (mats[gr.materialIndex].visible !== false) { const m = mats[gr.materialIndex].clone(); m.color.multiplyScalar(lit); B.add(m, part, null); } }
    for (let k = 0; k < 3; k++) B.add(std("#2a2018", { roughness: .8 }), new THREE.BoxGeometry(s.ww * .8, .05, .5).translate(s.cx, .9 + k * .55, -1.2), null);   // shelves
    B.add(glassLit, new THREE.PlaneGeometry(s.ww, top - .65).translate(s.cx, .65 + (top - .65) / 2, -.27), null);
    B.add(std("#18120e", { roughness: .5 }), new THREE.BoxGeometry(1.0, 2.3, .06).translate(s.cx, 1.15, -1.0), null);          // the recessed door
    // the sign board over it (painted, lit by its own gooseneck lamps)
    const sg = sign3d({ text: s.text || "STORE", w: Math.min(s.ww, (s.text || "STORE").length * .42 + 1), h: .62, bg: s.bg || "#1d2a22", fg: s.fg || "#efe4c8", font: s.font || "Newsreader", weight: 600, glow: s.glow ?? .35, k: .58, spacing: 6 });
    sg.position.set(s.cx, gh - .62, .08); g.add(sg);
    const lamp = new THREE.SpotLight("#ffd8a0", 18, 4, DEG(50), .7, 2); lamp.position.set(s.cx, gh - .1, .9); lamp.target.position.set(s.cx, gh - .7, 0); g.add(lamp, lamp.target);
    if (s.awning !== false && (b.awning ?? true)) {                     // a striped canvas awning with a scalloped valance
      const aw = canvasTex(256, 64, (q, W, H) => { const c1 = s.awning?.c1 || ["#7a2a24", "#2a4a3a", "#2c3a5a"][Math.floor(R() * 3)], c2 = s.awning?.c2 || "#d9cfb8"; for (let x = 0; x < W; x += 32) { q.fillStyle = c1; q.fillRect(x, 0, 16, H); q.fillStyle = c2; q.fillRect(x + 16, 0, 16, H); } });
      aw.wrapS = THREE.RepeatWrapping; aw.repeat.set(s.ww / 1.2, 1);
      const am = new THREE.MeshStandardMaterial({ map: aw, roughness: .9, side: THREE.DoubleSide });
      const a = new THREE.Mesh(new THREE.PlaneGeometry(s.ww + .3, 1.5), am); a.position.set(s.cx, gh - 1.25, .75); a.rotation.x = -DEG(58); a.castShadow = true; g.add(a);
      const vg = new THREE.PlaneGeometry(s.ww + .3, .22, 30, 1), P = vg.attributes.position; for (let i = 0; i < P.count; i++) if (P.getY(i) < 0) P.setY(i, P.getY(i) - .05 * Math.abs(Math.sin(P.getX(i) * 6)));
      const v = new THREE.Mesh(vg, am); v.position.set(s.cx, gh - 1.75, 1.38); g.add(v);
    }
  }
  if (style === "brick" && gf === "door") {
    const dw = b.doorW ?? 1.6, dx = b.doorX ?? 0;
    B.add(std("#1b130e", { roughness: .5 }), new THREE.BoxGeometry(dw, 2.7, .06).translate(dx, 1.35, -reveal - .1), null);
    const tr = new THREE.Mesh(new THREE.PlaneGeometry(dw - .1, .5), new THREE.MeshBasicMaterial({ color: new THREE.Color(litCol).multiplyScalar(.9) })); tr.position.set(dx, 2.42, -reveal - .06); g.add(tr);
    const lamp = new THREE.PointLight("#ffc98a", b.doorLight ?? 4, 6, 2); lamp.position.set(dx, 3.2, .6); g.add(lamp);
  }
  if (style === "modern" && gf !== "none") {                           // the glazed hall: mullions, a real lit interior
    const gw = b.glassW ?? w * .85, ghh = gh - .7, gz = -reveal;
    for (let x = -gw / 2; x <= gw / 2 + 1e-3; x += b.mullion ?? 1.5) B.add(trimM, new THREE.BoxGeometry(.07, ghh, .12).translate(x, .25 + ghh / 2, gz + .03), null);
    for (const y of [.25, .25 + ghh * .72, .25 + ghh]) B.add(trimM, new THREE.BoxGeometry(gw, .07, .12).translate(0, y, gz + .03), null);
    B.add(glassLit, new THREE.PlaneGeometry(gw, ghh).translate(0, .25 + ghh / 2, gz), null);
    const hd = b.hallDepth ?? 9, hall = new THREE.Group(); hall.position.set(0, 0, gz - .05); g.add(hall);
    const hc = new THREE.Color(b.glassColor || "#ffd49a").multiplyScalar(b.glassInt ?? 1.1);
    const floorH = new THREE.Mesh(new THREE.PlaneGeometry(gw, hd).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: "#6a5c4c", roughness: .25, metalness: .1 })); floorH.position.set(0, .26, -hd / 2); hall.add(floorH);
    const back = new THREE.Mesh(new THREE.PlaneGeometry(gw, gh), new THREE.MeshBasicMaterial({ color: hc.clone().multiplyScalar(.55), map: canvasTex(512, 128, (q, W, H) => { q.fillStyle = "#b89a74"; q.fillRect(0, 0, W, H); q.fillStyle = "#2a2018"; for (let x = 20; x < W; x += 110) q.fillRect(x, H * .45, 80, H * .55); q.fillStyle = "#f3e8cf"; for (let x = 30; x < W; x += 110) q.fillRect(x, H * .2, 60, 14); }) }));
    back.position.set(0, gh / 2, -hd); hall.add(back);
    const ceil = new THREE.Mesh(new THREE.PlaneGeometry(gw, hd).rotateX(Math.PI / 2), new THREE.MeshBasicMaterial({ color: hc.clone().multiplyScalar(.3) })); ceil.position.set(0, gh - .45, -hd / 2); hall.add(ceil);
    const panel = new THREE.MeshBasicMaterial({ color: hc.clone().multiplyScalar(2.2) });
    for (let x = -gw / 2 + 1.2; x < gw / 2 - .6; x += 2.4) for (let z = -1.2; z > -hd + .5; z -= 2.2) { const p = new THREE.Mesh(new THREE.PlaneGeometry(1.2, .5).rotateX(Math.PI / 2), panel); p.position.set(x, gh - .47, z); hall.add(p); }
    const seatM = std("#3a3029", { roughness: .7 });
    for (let x = -gw / 2 + 2; x < gw / 2 - 2; x += 4.2) for (const z of [-3, -5]) { const s = new THREE.Mesh(new THREE.BoxGeometry(3.2, .45, .5), seatM); s.position.set(x, .5, z); hall.add(s); const bk = new THREE.Mesh(new THREE.BoxGeometry(3.2, .5, .08), seatM); bk.position.set(x, .9, z - .25); hall.add(bk); }
    const ctr = new THREE.Mesh(new THREE.BoxGeometry(gw * .6, 1.05, .8), std("#4a3626", { roughness: .5 })); ctr.position.set(0, .78, -hd + 1.2); hall.add(ctr);
    const pl = new THREE.SpotLight(b.glassColor || "#ffcf94", b.spill ?? 60, 14, DEG(70), .9, 2); pl.position.set(0, gh * .6, -1.2); pl.target.position.set(0, 0, 4); g.add(pl, pl.target);
    if (b.canopy !== false && gf === "terminal") {
      const cpM = std("#2a2b2d", { roughness: .5, metalness: .4 });
      B.add(cpM, new THREE.BoxGeometry(w * .9, .25, 3.4).translate(0, gh - .05, 1.7), null);
      B.add(stoneM, new THREE.BoxGeometry(w * .9 + .1, .55, .18).translate(0, gh - .12, 3.42), null, 1);              // the fascia
      for (let x = -w * .4; x <= w * .4 + 1e-3; x += w * .2) B.add(cpM, new THREE.CylinderGeometry(.11, .11, gh, 16).translate(x, gh / 2, 3.1), null);
      for (let x = -w * .35; x <= w * .35 + 1e-3; x += w * .14) { const dl = new THREE.Mesh(new THREE.CylinderGeometry(.12, .12, .02, 16), new THREE.MeshStandardMaterial({ color: "#000", emissive: "#ffe2b5", emissiveIntensity: 5 })); dl.position.set(x, gh - .19, 1.7); g.add(dl);
        const s = new THREE.SpotLight("#ffd9a5", b.canopyInt ?? 35, 9, DEG(45), .6, 2); s.position.set(x, gh - .22, 1.7); s.target.position.set(x, 0, 2.0); g.add(s, s.target); }
    }
  }
  if (style === "classical") {                                          // bronze doors + a lit transom behind the colonnade
    const dw = b.doorW ?? 2.2; B.add(std("#3a2a18", { roughness: .35, metalness: .7 }), new THREE.BoxGeometry(dw, 2.9, .08).translate(0, .6 + 1.45, -reveal - .1), null);
    const tr = new THREE.Mesh(new THREE.PlaneGeometry(dw - .1, .6), new THREE.MeshBasicMaterial({ color: new THREE.Color(litCol).multiplyScalar(.8) })); tr.position.set(0, .6 + 3.25, -reveal - .06); g.add(tr);
  }
  if (b.columns) {                                                       // the colonnade: fluted shafts with entasis, bases, capitals
    const n = b.columns, cw = w * .8, colH = b.colH ?? Math.min(h * .62, 9), r = b.colR ?? .42, col = await pbr(ctx, b.colTex ?? b.stone ?? "#b4ad9f", { size: 2, rough: .7 });
    for (let i = 0; i < 3; i++) B.add(col, new THREE.BoxGeometry(cw + 1.6 - i * .5, .2, 3.4 - i * .45).translate(0, .1 + i * .2, 1.7 - i * .225), null, 1);
    const shaft = new THREE.CylinderGeometry(r * .86, r, colH - .7, 48, 12, true), P = shaft.attributes.position;
    for (let k = 0; k < P.count; k++) { const x = P.getX(k), z = P.getZ(k), a = Math.atan2(z, x), y = P.getY(k) / (colH - .7) + .5, ent = 1 + .03 * Math.sin(y * Math.PI) * (1 - y * .3);
      const fl = 1 - .075 * Math.pow(Math.max(0, Math.cos(a * 20)), 4); P.setX(k, x * fl * ent); P.setZ(k, z * fl * ent); }
    shaft.computeVertexNormals();
    const base = [new THREE.BoxGeometry(r * 2.5, .18, r * 2.5).translate(0, .09, 0), new THREE.TorusGeometry(r * 1.08, r * .14, 10, 40).rotateX(Math.PI / 2).translate(0, .24, 0), new THREE.TorusGeometry(r * 1.0, r * .09, 10, 40).rotateX(Math.PI / 2).translate(0, .36, 0)];
    const cap = [new THREE.CylinderGeometry(r * 1.25, r * .9, .3, 40).translate(0, colH - .35, 0), new THREE.TorusGeometry(r * .92, r * .07, 8, 40).rotateX(Math.PI / 2).translate(0, colH - .52, 0), new THREE.BoxGeometry(r * 2.7, .22, r * 2.7).translate(0, colH - .1, 0)];
    for (let i = 0; i < n; i++) { const x = -cw / 2 + i * cw / (n - 1), y0 = .6;
      B.add(col, shaft.clone().translate(x, y0 + .4 + (colH - .7) / 2, 2.0), null);
      for (const q of base) B.add(col, q.clone().translate(x, y0, 2.0), null);
      for (const q of cap) B.add(col, q.clone().translate(x, y0, 2.0), null);
      if (b.uplights !== false) { const s = new THREE.SpotLight(b.uplight || "#ffcf8f", b.upInt ?? 45, colH * 1.6, DEG(14), .7, 2); s.position.set(x, .62, 2.6); s.target.position.set(x, .6 + colH, 2.1); g.add(s, s.target); }
    }
    // entablature: architrave (two fasciae), frieze (inscription), cornice with dentils; the pediment with raking cornices
    const eY = .6 + colH, ew = cw + 1.2;
    B.add(col, new THREE.BoxGeometry(ew, .42, 1.05).translate(0, eY + .21, 2.0), null, 1);
    B.add(col, new THREE.BoxGeometry(ew + .06, .1, 1.1).translate(0, eY + .45, 2.0), null, 1);
    B.add(col, new THREE.BoxGeometry(ew, .7, .95).translate(0, eY + .85, 1.98), null, 1);
    B.add(col, moulding(CORNICE.map(([y, z]) => [y * .8, z * .9]), -ew / 2 - .25, ew / 2 + .25, eY + 1.2, 2.45), null, 1);
    for (let x = -ew / 2; x < ew / 2; x += .24) B.add(col, new THREE.BoxGeometry(.11, .13, .14).translate(x, eY + 1.26, 2.53), null, 1);
    const pedH = b.pediment ?? 1.9, py = eY + 1.65;
    const tri = new THREE.Shape([new THREE.Vector2(-ew / 2 - .2, 0), new THREE.Vector2(ew / 2 + .2, 0), new THREE.Vector2(0, pedH)]);
    B.add(col, new THREE.ExtrudeGeometry(tri, { depth: .9, bevelEnabled: false }).translate(0, py, 1.5), null, 1);
    const slope = Math.atan2(pedH, ew / 2 + .2), half = Math.hypot(ew / 2 + .2, pedH);
    for (const sgn of [1, -1]) { const prof = CORNICE.map(([y, z]) => [y * .55, z * .7]), m = sgn > 0 ? moulding(prof, 0, half + .3, 0, 0) : moulding(prof, -(half + .3), 0, 0, 0);
      m.rotateZ(sgn > 0 ? -slope : slope); m.translate(0, py + pedH - .05, 2.42); B.add(col, m, null, 1); }
    if (b.inscription) { const sg = sign3d({ text: b.inscription, w: Math.min(cw, b.inscription.length * .5), h: .55, bg: "#a8a092", fg: "#2c2925", font: "Newsreader", weight: 600, glow: .05, k: .62, spacing: 10 }); sg.position.set(0, eY + .85, 2.46); g.add(sg); }
  }
  if (b.sign) {                                                          // a sign: lit letters on a frame (modern) / a lit panel
    const so = typeof b.sign === "string" ? { text: b.sign } : b.sign;
    if (style === "modern") { const t = canvasTex(1024, 192, (q, W, H) => { q.clearRect(0, 0, W, H); q.fillStyle = "#fff4dc"; q.font = `700 ${H * .62}px 'Inter Tight ExtraBold'`; q.textAlign = "center"; q.textBaseline = "middle"; if ("letterSpacing" in q) q.letterSpacing = (so.spacing ?? 18) + "px"; q.fillText(so.text || "", W / 2, H / 2 + 4); });
      const sw = so.w ?? Math.min(w * .5, 5), sh = so.h ?? .8, lm = new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: "#ffffff", emissiveIntensity: so.glow ?? 1.6, transparent: true, alphaTest: .3, roughness: .4 });
      const letters = new THREE.Mesh(new THREE.PlaneGeometry(sw, sh * 1.0), lm); letters.position.set(b.signX ?? 0, b.signY ?? h + 1.1, .1); letters.castShadow = false; g.add(letters);
      for (const x of [-sw * .4, 0, sw * .4]) B.add(std("#222"), new THREE.BoxGeometry(.05, .9, .05).translate((b.signX ?? 0) + x, h + .55, 0), null);
      B.add(std("#222"), new THREE.BoxGeometry(sw, .05, .05).translate(b.signX ?? 0, h + .6, 0), null);
    } else { const sg = sign3d(Object.assign({ w: Math.min(w * .5, 5), h: .7, glow: 1.1 }, so)); sg.position.set(b.signX ?? 0, b.signY ?? gh + .35, .25); g.add(sg); }
  }
  B.build(g);
  g.position.set(b.at[0], 0, b.at[1]); g.rotation.y = DEG(b.rot || 0);
  return g;
}
