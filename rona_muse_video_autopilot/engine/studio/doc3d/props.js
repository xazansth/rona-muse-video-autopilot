// doc3d props: procedural era props in a matte "clay miniature" look (no outside art: every pixel is drawn here) + the CC0
// Quaternius mannequin (library/3d/human) as the faceless documentary figure. makeProp(spec, ctx) -> THREE.Object3D.
//   kinds: house, block, church, factory, warehouse, pier, tree, ship, lighthouse, crate, barrel, locomotive, wagon, train, rowboat, lamp,
//          fence, person, paper, sign, flag, cannon, telegraph, box (any colour / size), model (a .glb from the project's assets)
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import * as SkeletonUtils from "three/addons/utils/SkeletonUtils.js";
import { makeKit } from "./kit.js";
import { actor } from "./acting.js";

const M = (color, o = {}) => new THREE.MeshStandardMaterial(Object.assign({ color, roughness: .82, metalness: 0, envMapIntensity: .45 }, o));
export const MATS = {
  wall: "#d8cfc0", wall2: "#bfae96", brick: "#9c5a43", roof: "#5a4a40", roof2: "#6e3f33", wood: "#8a6a4e", dark: "#2c2a28", metal: "#4a4d52",
  white: "#ece8e0", hull: "#2f3438", deck: "#a58c6a", funnel: "#c2a26a", leaf: "#5f7a46", leaf2: "#4f6a3c", trunk: "#5c4636", stone: "#a9a397",
};
const pal = (spec, k, d) => spec[k] || MATS[d] || d;
const place = (m, x = 0, y = 0, z = 0) => { m.position.set(x, y, z); return m; };
const box = (w, h, d, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat); m.position.set(x, y + h / 2, z); return m; };

function gable(w, d, h, mat) {                                     // a pitched roof as a prism (ridge along x)
  const s = new THREE.Shape([new THREE.Vector2(-d / 2 - .04, 0), new THREE.Vector2(d / 2 + .04, 0), new THREE.Vector2(0, h)]);
  const g = new THREE.ExtrudeGeometry(s, { depth: w + .08, bevelEnabled: false }); g.translate(0, 0, -(w + .08) / 2); g.rotateY(Math.PI / 2);
  return new THREE.Mesh(g, mat);
}

// a window grid as a texture: rows x cols of dark panes (a few lit at night) on the wall colour
const TEX = new Map();
function windows(wallColor, rows, cols, lit = 0, seed = 1) {
  const key = [wallColor, rows, cols, lit, seed].join("|"); if (TEX.has(key)) return TEX.get(key);
  const c = document.createElement("canvas"); c.width = 256; c.height = 256; const g = c.getContext("2d");
  g.fillStyle = wallColor; g.fillRect(0, 0, 256, 256);
  let s = seed; const R = () => (s = (s * 16807) % 2147483647) / 2147483647;
  const cw = 256 / cols, rh = 256 / rows;
  for (let r = 0; r < rows; r++) for (let k = 0; k < cols; k++) {
    const on = R() < lit; g.fillStyle = on ? "#ffd58a" : "#2b3035";
    g.fillRect(k * cw + cw * .28, r * rh + rh * .22, cw * .44, rh * .5);
    g.fillStyle = "rgba(255,255,255,.18)"; g.fillRect(k * cw + cw * .28, r * rh + rh * .72, cw * .44, rh * .05);
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; TEX.set(key, t); return t;
}
function walls(w, h, d, color, rows, cols, lit, seed) {
  const tx = windows(color, rows, cols, lit, seed), tz = windows(color, rows, Math.max(1, Math.round(cols * d / w)), lit, seed + 7);
  const fm = M(color, { map: tx }), sm = M(color, { map: tz }), plain = M(color);
  return new THREE.Mesh(new THREE.BoxGeometry(w, h, d), [sm, sm, plain, plain, fm, fm]);
}

// ------------------------------------------------------------------ buildings
function house(s) {
  const g = new THREE.Group(), w = s.w ?? .55, d = s.d ?? .45, h = s.h ?? .35, rh = s.roofH ?? .22;
  const body = walls(w, h, d, pal(s, "color", "wall"), Math.max(1, Math.round(h / .18)), Math.max(1, Math.round(w / .16)), s.lit ?? 0, s._seed || 3);
  body.position.y = h / 2; g.add(body);
  const roof = gable(w, d, rh, M(pal(s, "roofColor", "roof"))); roof.position.y = h; g.add(roof);
  if (s.chimney !== false) g.add(box(.07, rh * .9, .07, M(MATS.brick), w * .25, h + rh * .25, 0));
  return g;
}
function block(s) {                                                 // a town block / office / tenement with window rows
  const g = new THREE.Group(), w = s.w ?? .8, d = s.d ?? .6, h = s.h ?? .9;
  const b = walls(w, h, d, pal(s, "color", "wall2"), Math.max(1, Math.round(h / .17)), Math.max(1, Math.round(w / .14)), s.lit ?? 0, s._seed || 5);
  b.position.y = h / 2; g.add(b);
  g.add(box(w + .04, .04, d + .04, M(pal(s, "trim", "dark")), 0, h, 0));
  if (s.roof === "gable") { const r = gable(w, d, .25, M(pal(s, "roofColor", "roof2"))); r.position.y = h; g.add(r); }
  return g;
}
function church(s) {
  const g = new THREE.Group(), w = s.w ?? 1.1, d = s.d ?? .55, h = s.h ?? .55;
  g.add(place(walls(w, h, d, pal(s, "color", "stone"), 1, 4, 0, 9), 0, h / 2, 0));
  const r = gable(w, d, .35, M(pal(s, "roofColor", "roof"))); r.position.y = h; g.add(r);
  const tw = .3, th = h * 2.1; g.add(box(tw, th, tw, M(pal(s, "color", "stone")), -w / 2 + tw / 2, 0, 0));
  const sp = new THREE.Mesh(new THREE.ConeGeometry(tw * .72, .6, 4), M(pal(s, "roofColor", "roof"))); sp.position.set(-w / 2 + tw / 2, th + .3, 0); sp.rotation.y = Math.PI / 4; g.add(sp);
  return g;
}
function factory(s) {                                               // sawtooth sheds + tall stacks (a refinery, a mill)
  const g = new THREE.Group(), w = s.w ?? 1.6, d = s.d ?? 1.0, h = s.h ?? .5, n = s.teeth ?? 4;
  g.add(place(walls(w, h, d, pal(s, "color", "brick"), 2, 8, s.lit ?? 0, 11), 0, h / 2, 0));
  for (let i = 0; i < n; i++) {
    const tw = w / n, sh = new THREE.Shape([new THREE.Vector2(0, 0), new THREE.Vector2(tw, 0), new THREE.Vector2(tw, .22)]);
    const geo = new THREE.ExtrudeGeometry(sh, { depth: d, bevelEnabled: false }); geo.translate(-w / 2 + i * tw, h, -d / 2);
    g.add(new THREE.Mesh(geo, M(pal(s, "roofColor", "roof"))));
  }
  for (let i = 0; i < (s.stacks ?? 2); i++) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.06, .08, s.stackH ?? 1.4, 12), M(MATS.brick)); c.position.set(w * .3 - i * .3, (s.stackH ?? 1.4) / 2, -d * .3); g.add(c); }
  return g;
}
function warehouse(s) {
  const g = new THREE.Group(), w = s.w ?? 1.4, d = s.d ?? .7, h = s.h ?? .45;
  g.add(place(walls(w, h, d, pal(s, "color", "wood"), 1, 6, 0, 13), 0, h / 2, 0));
  const r = gable(w, d, .2, M(pal(s, "roofColor", "metal"))); r.position.y = h; g.add(r); return g;
}
function lighthouse(s) {
  const g = new THREE.Group(), h = s.h ?? .75;
  const t = new THREE.Mesh(new THREE.CylinderGeometry(.075, .11, h, 24), M(pal(s, "color", "white"))); t.position.y = h / 2; g.add(t);
  for (let i = 1; i < 4; i++) g.add(place(new THREE.Mesh(new THREE.CylinderGeometry(.078 + .03 * (1 - i / 4), .08 + .03 * (1 - i / 4), .06, 24), M("#a3322c")), 0, h * i / 4, 0));
  const lamp = new THREE.Mesh(new THREE.CylinderGeometry(.065, .065, .08, 16), M("#fff3c4", { emissive: "#ffd27a", emissiveIntensity: s.on ? 3 : .3 })); lamp.position.y = h + .04; g.add(lamp);
  const cap = new THREE.Mesh(new THREE.ConeGeometry(.09, .09, 16), M(MATS.dark)); cap.position.y = h + .125; g.add(cap); return g;
}
function pier(s) {                                                  // a wooden wharf on piles out over the water
  const g = new THREE.Group(), w = s.w ?? .4, l = s.l ?? 1.6;
  g.add(box(w, .05, l, M(pal(s, "color", "wood")), 0, .08, l / 2));
  for (let z = .1; z < l; z += .3) for (const x of [-w / 2 + .03, w / 2 - .03]) g.add(box(.04, .22, .04, M(MATS.dark), x, -.12, z));
  return g;
}
function tree(s) {
  const g = new THREE.Group(), R = mulberry(s._seed || 1), h = s.h ?? (.35 + R() * .2);
  g.add(box(.035, h * .45, .035, M(MATS.trunk)));
  if ((s.type || "pine") === "pine") {
    for (let i = 0; i < 3; i++) { const c = new THREE.Mesh(new THREE.ConeGeometry(h * (.32 - i * .07), h * .42, 7), M(i % 2 ? MATS.leaf2 : MATS.leaf, { flatShading: true })); c.position.y = h * (.42 + i * .2); g.add(c); }
  } else { const c = new THREE.Mesh(new THREE.IcosahedronGeometry(h * .36, 0), M(R() < .5 ? MATS.leaf : MATS.leaf2, { flatShading: true })); c.position.y = h * .72; g.add(c); }
  return g;
}

// ------------------------------------------------------------------ ships (bow = +z)
function hullGeo(L, B, D) {                                         // a ship hull: pointed bow, rounded stern, sheer
  const s = new THREE.Shape(); const hb = B / 2;
  s.moveTo(0, L / 2); s.quadraticCurveTo(hb * 1.05, L * .22, hb, 0); s.lineTo(hb, -L * .36); s.quadraticCurveTo(hb * .95, -L / 2, 0, -L / 2);
  s.quadraticCurveTo(-hb * .95, -L / 2, -hb, -L * .36); s.lineTo(-hb, 0); s.quadraticCurveTo(-hb * 1.05, L * .22, 0, L / 2);
  const g = new THREE.ExtrudeGeometry(s, { depth: D, bevelEnabled: true, bevelThickness: D * .12, bevelSize: B * .05, bevelSegments: 2, curveSegments: 10 });
  g.rotateX(Math.PI / 2); g.translate(0, D, 0); return g;
}
function ship(s) {
  const g = new THREE.Group(), type = s.type || "steamer", L = s.l ?? (type === "tug" ? .7 : 2.2), B = s.b ?? L * .15, D = s.depth ?? B * .55;
  const hull = new THREE.Mesh(hullGeo(L, B, D), M(pal(s, "hull", "hull"))); hull.position.y = -D * .55; g.add(hull);
  const deck = new THREE.Mesh(new THREE.BoxGeometry(B * .9, .02, L * .78), M(pal(s, "deck", "deck"))); deck.position.y = D * .45; g.add(deck);
  if (s.band !== false) { const bd = new THREE.Mesh(hullGeo(L * 1.001, B * 1.01, D * .14), M(s.band || "#7a2e26")); bd.position.y = -D * .55; g.add(bd); }
  if (type === "sail") {
    for (const [z, h] of [[L * .22, L * .7], [-L * .12, L * .6]]) {
      g.add(place(new THREE.Mesh(new THREE.CylinderGeometry(.012, .016, h, 8), M(MATS.wood)), 0, D * .45 + h / 2, z));
      for (let k = 0; k < 3; k++) { const sail = new THREE.Mesh(new THREE.PlaneGeometry(B * 2.2 - k * B * .4, h * .22), M("#e8e1d0", { side: THREE.DoubleSide })); sail.position.set(0, D * .45 + h * (.25 + k * .25), z + .01); g.add(sail); }
    }
  } else {
    const sw = B * .7, sl = L * (type === "tug" ? .35 : .2), sh = B * .55;   // the superstructure + bridge
    g.add(walls(sw, sh, sl, pal(s, "house", "white"), 2, 4, s.lit ?? 0, 21).translateY(D * .45 + sh / 2).translateZ(type === "tug" ? 0 : L * -.02));
    g.add(box(sw * 1.08, .025, sl * 1.1, M(MATS.dark), 0, D * .45 + sh, type === "tug" ? 0 : L * -.02));
    const nf = s.funnels ?? 1;
    for (let i = 0; i < nf; i++) { const f = new THREE.Mesh(new THREE.CylinderGeometry(B * .14, B * .16, B * 1.1, 16), M(pal(s, "funnel", "funnel"))); f.position.set(0, D * .45 + sh + B * .55, (type === "tug" ? -.05 : -L * .12) - i * B * .5); g.add(f);
      const tp = new THREE.Mesh(new THREE.CylinderGeometry(B * .145, B * .145, B * .16, 16), M(MATS.dark)); tp.position.copy(f.position); tp.position.y += B * .5; g.add(tp); }
    for (const z of type === "tug" ? [] : [L * .3, -L * .32]) g.add(place(new THREE.Mesh(new THREE.CylinderGeometry(.01, .013, L * .32, 6), M(MATS.dark)), 0, D * .45 + L * .16, z));
    if (type !== "tug") for (const z of [L * .2, L * .1, -L * .26]) g.add(box(B * .5, B * .2, L * .07, M(MATS.dark), 0, D * .45, z));   // hatches / cargo
  }
  if (s.deckload) {                                                 // drums / barrels lashed on deck (the Mont-Blanc's benzol)
    const n = s.deckload, mat = M(s.deckColor || "#8a7a5a");
    for (let i = 0; i < n; i++) { const r = B * .09, b = new THREE.Mesh(new THREE.CylinderGeometry(r, r, r * 2.4, 10), mat);
      b.position.set((i % 3 - 1) * r * 2.3, D * .45 + r * 1.2, L * .36 - Math.floor(i / 3) * r * 2.3); g.add(b); }
  }
  if (s.sign) { const sg = sign({ text: s.sign, w: L * .45, h: B * .35, bg: "#1f1f1f", fg: "#f2efe8" }); sg.rotation.y = Math.PI / 2; sg.position.set(B / 2 + .005, D * .05, 0); g.add(sg); const sg2 = sg.clone(); sg2.rotation.y = -Math.PI / 2; sg2.position.x = -B / 2 - .005; g.add(sg2); }
  return g;
}

// ------------------------------------------------------------------ small props
function crate(s) { const w = s.w ?? .12; const g = new THREE.Group(); g.add(box(w, w, w, M(pal(s, "color", "wood")))); return g; }
function barrel(s) { const g = new THREE.Group(), h = s.h ?? .14, r = s.r ?? .05; const m = new THREE.Mesh(new THREE.CylinderGeometry(r * .92, r * .92, h, 16), M(pal(s, "color", "wood"))); m.position.y = h / 2; g.add(m);
  for (const y of [.15, .85]) { const b = new THREE.Mesh(new THREE.CylinderGeometry(r * .95, r * .95, h * .06, 16), M(MATS.metal)); b.position.y = h * y; g.add(b); } return g; }
function lamp(s) { const g = new THREE.Group(), h = s.h ?? .45; g.add(box(.015, h, .015, M(MATS.dark))); const l = new THREE.Mesh(new THREE.SphereGeometry(.035, 12, 8), M("#fff1c9", { emissive: "#ffcf7a", emissiveIntensity: s.on ? 3 : .2 })); l.position.y = h; g.add(l); return g; }
function fence(s) { const g = new THREE.Group(), l = s.l ?? 1; for (let x = -l / 2; x <= l / 2; x += .12) g.add(box(.015, .09, .015, M(MATS.wood), x, 0, 0)); g.add(box(l, .015, .012, M(MATS.wood), 0, .06, 0)); return g; }
function locomotive(s) {
  const g = new THREE.Group(), L = s.l ?? .9, c = M(pal(s, "color", "dark"));
  const boiler = new THREE.Mesh(new THREE.CylinderGeometry(.09, .09, L * .6, 20), c); boiler.rotation.x = Math.PI / 2; boiler.position.set(0, .2, L * .1); g.add(boiler);
  g.add(box(.22, .22, L * .28, c, 0, .1, -L * .3)); g.add(box(.24, .04, L, M(MATS.metal), 0, .06, 0));
  const st = new THREE.Mesh(new THREE.CylinderGeometry(.03, .04, .14, 12), c); st.position.set(0, .34, L * .32); g.add(st);
  for (const z of [-L * .35, -L * .1, L * .15, L * .35]) for (const x of [-.11, .11]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(.06, .06, .02, 16), M(MATS.metal)); w.rotation.z = Math.PI / 2; w.position.set(x, .06, z); g.add(w); }
  return g;
}
function train(s) {                                               // a locomotive + n wagons in one group (moves as one along a rail path)
  const g = new THREE.Group(), n = s.wagons ?? 3, L = s.l ?? .9;
  g.add(locomotive(s));
  for (let i = 0; i < n; i++) { const w = wagon({ l: L * .85, color: s.wagonColor || (i % 2 ? "#6b4a36" : "#5a3d2d") }); w.position.z = -(L * .55 + L * .9 * (i + .5)); g.add(w); }
  return g;
}
function rowboat(s) {                                              // a lifeboat with its crew (tiny mannequin-like figures in blocks)
  const g = new THREE.Group(), L = s.l ?? .32, B = L * .32;
  const hull = new THREE.Mesh(hullGeo(L, B, B * .4), M(pal(s, "color", "wood"))); hull.position.y = -B * .2; g.add(hull);
  for (let i = 0; i < (s.crew ?? 4); i++) { const p = box(B * .38, B * .55, B * .32, M("#d6d4cf", { roughness: .4 }), 0, B * .1, L * (.28 - i * .18)); g.add(p); }
  return g;
}
function wagon(s) { const g = new THREE.Group(), L = s.l ?? .8; g.add(box(.22, .18, L, M(pal(s, "color", "wood")), 0, .08, 0)); for (const z of [-L * .35, L * .35]) for (const x of [-.11, .11]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(.05, .05, .02, 16), M(MATS.metal)); w.rotation.z = Math.PI / 2; w.position.set(x, .05, z); g.add(w); } return g; }
function cannon(s) { const g = new THREE.Group(); const b = new THREE.Mesh(new THREE.CylinderGeometry(.03, .045, .5, 16), M(MATS.metal, { metalness: .6, roughness: .4 })); b.rotation.x = Math.PI / 2 - .15; b.position.set(0, .12, .08); g.add(b); g.add(box(.16, .08, .3, M(MATS.wood))); return g; }
function telegraph(s) {                                             // a telegraph key + sounder on a wooden base (a desk prop)
  const g = new THREE.Group(); g.add(box(.3, .03, .18, M(MATS.wood)));
  g.add(box(.18, .015, .025, M("#b08d57", { metalness: .7, roughness: .35 }), 0, .03, .03));
  const k = new THREE.Mesh(new THREE.CylinderGeometry(.018, .018, .02, 16), M(MATS.dark)); k.position.set(.08, .06, .03); g.add(k);
  for (const x of [-.08, -.03]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.018, .018, .07, 16), M("#7a4b2a", { metalness: .3 })); c.position.set(x, .065, -.05); g.add(c); }
  return g;
}

// a document: paper with typed / handwritten lines drawn from the script (the member's own words, never a real archive scan)
function paper(s) {
  const W = 1024, Hh = Math.round(1024 * (s.h ?? 1.3) / (s.w ?? 1)), c = document.createElement("canvas"); c.width = W; c.height = Hh;
  const g = c.getContext("2d"); g.fillStyle = s.paper || "#ece3cf"; g.fillRect(0, 0, W, Hh);
  for (let i = 0; i < 2500; i++) { g.fillStyle = `rgba(80,60,30,${Math.random() * .03})`; g.fillRect(Math.random() * W, Math.random() * Hh, 2, 2); }
  g.fillStyle = s.ink || (s.hand ? "#1d2a4a" : "#2a2622"); const font = s.font || (s.hand ? "Caveat" : "Special Elite"), fs = s.size ?? (s.hand ? 60 : 34);
  let y = 110;
  if (s.title) { g.font = `${Math.round(fs * 1.5)}px '${font}'`; g.fillText(s.title, 90, y); y += fs * 2.2; }
  g.font = `${fs}px '${font}'`;
  for (const line of (s.lines || [])) { for (const ln of wrap(g, line, W - 180)) { g.fillText(ln, 90, y); y += fs * 1.45; } y += fs * .4; }
  if (s.stamp) { g.save(); g.translate(W * .68, Hh * .78); g.rotate(-.18); g.strokeStyle = "#a33a2f"; g.lineWidth = 8; g.strokeRect(-200, -60, 400, 120); g.fillStyle = "#a33a2f"; g.font = `bold 64px '${font}'`; g.textAlign = "center"; g.fillText(s.stamp, 0, 22); g.restore(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(s.w ?? 1, s.h ?? 1.3, 8, 8), M("#ffffff", { map: t, roughness: .9, side: THREE.DoubleSide }));
  const P = m.geometry.attributes.position; for (let i = 0; i < P.count; i++) P.setZ(i, Math.sin(P.getX(i) * 2.2) * .012 + Math.cos(P.getY(i) * 1.7) * .008);   // a gentle curl
  m.geometry.computeVertexNormals(); m.rotation.x = -Math.PI / 2; m.position.y = .005;
  const g2 = new THREE.Group(); g2.add(m); return g2;
}
function wrap(g, text, w) { const out = []; let cur = ""; for (const word of String(text).split(/\s+/)) { const tr = cur ? cur + " " + word : word; if (g.measureText(tr).width > w && cur) { out.push(cur); cur = word; } else cur = tr; } if (cur) out.push(cur); return out; }
function sign(s) {
  const c = document.createElement("canvas"); c.width = 1024; c.height = Math.round(1024 * (s.h ?? .3) / (s.w ?? 1));
  const g = c.getContext("2d"); g.fillStyle = s.bg || "#efe9dc"; g.fillRect(0, 0, c.width, c.height);
  g.fillStyle = s.fg || "#222"; g.font = `${Math.round(c.height * .55)}px '${s.font || "Inter Tight"}'`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(s.text || "", c.width / 2, c.height / 2);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(s.w ?? 1, s.h ?? .3), M("#fff", { map: t, side: THREE.DoubleSide })); const grp = new THREE.Group(); grp.add(m); return grp;
}
function flag(s) { const g = new THREE.Group(), h = s.h ?? .6; g.add(box(.012, h, .012, M(MATS.dark))); const f = new THREE.Mesh(new THREE.PlaneGeometry(.3, .18, 6, 3), M(s.color || "#a33a2f", { side: THREE.DoubleSide })); f.position.set(.15, h - .1, 0); g.add(f); return g; }

// ------------------------------------------------------------------ the mannequin (CC0 Quaternius, posed from its animations)
const GLB = new Map();
async function glb(ctx, path) {
  if (!GLB.has(path)) GLB.set(path, new GLTFLoader().loadAsync(path).catch(() => null));
  return GLB.get(path);
}
// faceless clothed people: the same CC0 mannequin, its clothes painted per pixel from where each point sits on the body at rest
// (bind pose, metres, y up, front +z) + which bones move it (head / hands = skin, arms = sleeves, feet = shoes). No face is ever
// drawn: a blank skin-tone head with painted hair. "outfit": suit | shirt | skirt | casual | coat (+ "colors" to change any part).
export const OUTFITS = {
  suit:   { jacket: "#23262c", pants: "#23262c", shirt: "#e8e5dd", tie: "#5a1d1d", shoes: "#14110f", hem: .88, v0: 1.28, jk: 1, tie_: 1 },
  coat:   { jacket: "#3b3830", pants: "#23262c", shirt: "#e8e5dd", tie: "#141414", shoes: "#14110f", hem: .46, v0: 1.29, jk: 1, tie_: 1 },
  shirt:  { jacket: "#23262c", pants: "#2b2a29", shirt: "#d9d5cb", tie: "#3a2a20", shoes: "#1a1512", hem: .975, v0: 1.25, jk: 0, tie_: 0 },
  skirt:  { jacket: "#23324a", pants: "#23324a", shirt: "#ece8df", tie: "#8a2a2a", shoes: "#151311", hem: .975, v0: 1.3, jk: 1, tie_: 0, skirt: .53 },
  casual: { jacket: "#4f4537", pants: "#2c3950", shirt: "#d9d5cb", tie: "#333", shoes: "#2a2420", hem: .95, v0: 1.25, jk: 0, tie_: 0, sweater: 1 },
};
// cloth has thickness: the waist / hips of a jacket and the trouser legs stand off the body (rest normal, before skinning)
const CLOTH_GLSL = `{ float torso = 1. - clamp(aMask.x + aMask.y + aMask.z + aMask.w, 0., 1.);
  float waist = smoothstep(.84, .97, aRest.y) * (1. - smoothstep(1.26, 1.42, aRest.y));
  transformed += normal * uCloth * (torso * (waist * .022 + .005) + aMask.z * .006 + aMask.w * .011 * (1. - step(1.05, aRest.y))); }`;
const SKIN = { light: "#d9b59a", medium: "#b98a68", tan: "#a4734f", dark: "#6e4a33" };
const PART = { skin: /^(Head|neck_01|hand_[lr]|index_|middle_|pinky_|ring_|thumb_)/, feet: /^(foot_|ball_)/, arm: /^(upperarm_|lowerarm_)/, leg: /^(thigh_|calf_)/ };
const GEO = new Map();
function outfitGeo(mesh) {                                            // + aRest (bind position) + aMask (skin, feet, arm, leg weights)
  if (GEO.has(mesh.geometry.uuid)) return GEO.get(mesh.geometry.uuid);
  const g = mesh.geometry.clone(), P = g.attributes.position, J = g.attributes.skinIndex, Wt = g.attributes.skinWeight, names = mesh.skeleton.bones.map(b => b.name);
  const mask = new Float32Array(P.count * 4);
  for (let i = 0; i < P.count; i++) for (let k = 0; k < 4; k++) {
    const n = names[J.getComponent(i, k)] || "", w = Wt.getComponent(i, k);
    if (PART.skin.test(n)) mask[i * 4] += w; else if (PART.feet.test(n)) mask[i * 4 + 1] += w; else if (PART.arm.test(n)) mask[i * 4 + 2] += w; else if (PART.leg.test(n)) mask[i * 4 + 3] += w;
  }
  g.setAttribute("aRest", P.clone()); g.setAttribute("aMask", new THREE.BufferAttribute(mask, 4));
  GEO.set(mesh.geometry.uuid, g); return g;
}
const OUTFIT_GLSL = `
uniform vec3 cSkin, cHair, cJacket, cShirt, cTie, cPants, cShoes; uniform float uJk, uTie, uHem, uV0, uSkirt, uSweater, uHair;
varying vec3 vRest; varying vec4 vMask;
float oS(float d){ float f = max(fwidth(d), 1e-5); return clamp(d / f * .7 + .5, 0., 1.); }
vec3 outfitCol(out float rg){
  vec3 p = vRest; vec4 m = vMask; float ax = abs(p.x);
  vec3 upper = mix(cShirt, cJacket, max(uJk, uSweater));
  vec3 c = mix(cPants, upper, oS(p.y - uHem)); rg = .86;
  c = mix(c, vec3(.07, .06, .055), (1. - uJk) * oS(.014 - abs(p.y - uHem - .008)));                      // a belt under a shirt / sweater
  if (uSkirt > 0.) c = mix(c, cSkin * .8, oS(uSkirt - p.y));                                           // stockings below the skirt
  float t = clamp((p.y - uV0) / (1.5 - uV0), 0., 1.), w = .056 * t, notArm = oS(.5 - m.z);
  float vm = uJk * oS(p.z - .015) * oS(p.y - uV0) * oS(1.535 - p.y) * oS(w - ax) * notArm;
  c = mix(c, c * .7, uJk * oS(p.z - .015) * oS(p.y - uV0 + .025) * oS(1.5 - p.y) * oS(w + .018 - ax) * notArm * (1. - vm));   // lapels
  c = mix(c, cShirt, vm);
  float tw = mix(.009, .019, clamp((1.49 - p.y) / .2, 0., 1.));
  float tie = vm * uTie * oS(tw - ax) * oS(p.y - uV0 - .02); c = mix(c, cTie, tie);
  c = mix(c, c * .35, uJk * oS(p.z - .06) * oS(.007 - ax) * max(oS(.007 - abs(p.y - 1.215)), oS(.007 - abs(p.y - 1.135))));   // buttons
  float arm = oS(m.z - .5);
  c = mix(c, mix(upper, cShirt, uJk * oS(ax - .716)), arm);                                            // sleeves, a shirt cuff under a jacket
  float skin = oS(m.x - .5); c = mix(c, cSkin, skin);
  float collar = oS(p.y - 1.47) * oS(1.522 - p.y) * oS(.09 - ax) * notArm * oS(.3 - ax);
  c = mix(c, mix(cShirt, upper, uSweater), collar);
  float hl = mix(1.615, 1.79, smoothstep(-.06, .1, p.z)) - .045 * smoothstep(.06, .085, ax) * (1. - smoothstep(.0, .07, p.z));
  float hair = uHair * skin * oS(.2 - ax) * oS(p.y - 1.55) * oS(p.y - hl); c = mix(c, cHair, hair);
  float shoe = oS(m.y - .5); c = mix(c, cShoes, shoe);
  rg = mix(rg, .7, max(vm, collar)); rg = mix(rg, .5, tie); rg = mix(rg, .58, skin); rg = mix(rg, .62, hair); rg = mix(rg, .3, shoe);
  return c;
}`;
function outfitMat(s) {
  const O = Object.assign({}, OUTFITS[s.outfit] || OUTFITS.suit), C = s.colors || {};
  const col = k => new THREE.Color(C[k] || O[k]);
  const skin = C.skin ? (SKIN[C.skin] || C.skin) : (SKIN[s.skin] || s.skin || SKIN.light);
  const U = { cSkin: { value: new THREE.Color(skin) }, cHair: { value: new THREE.Color(C.hair || s.hair || "#2a2019") }, cJacket: { value: col("jacket") }, cShirt: { value: col("shirt") },
    cTie: { value: col("tie") }, cPants: { value: col("pants") }, cShoes: { value: col("shoes") }, uJk: { value: O.jk }, uTie: { value: s.tie === false ? 0 : s.tie ? 1 : O.tie_ },
    uHem: { value: O.hem }, uV0: { value: O.v0 }, uSkirt: { value: O.skirt || 0 }, uSweater: { value: O.sweater || 0 }, uHair: { value: s.hair === false ? 0 : 1 }, uCloth: { value: s.cloth ?? 1 } };
  const m = new THREE.MeshPhysicalMaterial({ color: "#ffffff", roughness: .8, sheen: .35, sheenRoughness: .8, sheenColor: new THREE.Color("#8a8a8a"), envMapIntensity: .55 });
  m.onBeforeCompile = sh => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nattribute vec3 aRest; attribute vec4 aMask; varying vec3 vRest; varying vec4 vMask; uniform float uCloth;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvRest = aRest; vMask = aMask;\n" + CLOTH_GLSL);
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\n" + OUTFIT_GLSL)
      .replace("vec4 diffuseColor = vec4( diffuse, opacity );", "float oRg; vec4 diffuseColor = vec4( diffuse * outfitCol(oRg), opacity );")
      .replace("#include <roughnessmap_fragment>", "#include <roughnessmap_fragment>\nroughnessFactor = oRg;");
  };
  m.customProgramCacheKey = () => "doc3d-outfit";
  return m;
}
async function clips(ctx) {                                          // the 43 + 43 animations of UAL 1 + 2 (same skeleton)
  const a = await glb(ctx, "assets/human.glb"), b = await glb(ctx, "assets/human2.glb");
  return [...(a?.animations || []), ...(b?.animations || [])];
}
// ------------------------------------------------------------------ realistic faceless people (studio/doc3d/people.py, MakeHuman CC0)
// assets/people/<look>.glb: a rigged, clothed MakeHuman body with a smooth blank face, real hair and shoes; its skeleton is the UAL one
// (same bone names, rest turned onto the body), so the 86 UAL clips play with no retarget: rotations + the pelvis height x hipScale.
// The build resolves "outfit" + "sex" (or "look") to s._look and copies the .glb; "colors" recolour garment REGIONS (a mask in the
// .glb: jacket / pants / shirt / tie) keeping the cloth's own folds and weave; "hair": "#hex" tints the real hair, false hides it.
const SKIN_MH = { light: "#e2b394", medium: "#c08d6a", tan: "#a8764f", dark: "#6e4a33" };
const REGIONS = ["jacket", "pants", "shirt", "tie"];
const RIGCLIP = new Map();
function rigClip(clip, hip, have) {                                  // a UAL clip on another body: rotations only + the hips' height scaled
  const key = clip.uuid + "|" + hip.toFixed(4); if (RIGCLIP.has(key)) return RIGCLIP.get(key);
  const tracks = [];
  for (const tr of clip.tracks) {
    const i = tr.name.lastIndexOf("."), node = tr.name.slice(0, i), prop = tr.name.slice(i + 1);
    if (!have.has(node)) continue;
    if (prop === "quaternion") tracks.push(tr);
    else if (prop === "position" && node === "pelvis") { const t = tr.clone(); for (let k = 0; k < t.values.length; k++) t.values[k] *= hip; tracks.push(t); }
  }
  const c = new THREE.AnimationClip(clip.name, clip.duration, tracks); RIGCLIP.set(key, c); return c;
}
const lum3 = c => .2126 * c[0] + .7152 * c[1] + .0722 * c[2];
// skin that reads as skin, not plastic: a wrapped diffuse whose red wraps furthest round the terminator (the cheap subsurface look: the
// light bleeds warm into the shadow side, the blank face gets soft modelling instead of a hard paper edge), a little sheen, low spec
const SSS_PARS = THREE.ShaderChunk.lights_physical_pars_fragment.replace(
  "reflectedLight.directDiffuse += irradiance * BRDF_Lambert( material.diffuseColor );",
  `{ float nlw = dot( geometryNormal, directLight.direction );
     vec3 wr = clamp( ( vec3( nlw ) + uWrap ) / ( 1.0 + uWrap ), 0.0, 1.0 );
     wr *= mix( vec3( 1.0 ), vec3( 1.0, .86, .8 ), clamp( 1.0 - nlw * 2.5, 0.0, 1.0 ) );     // the terminator warms
     wr = mix( vec3( clamp( nlw, 0.0, 1.0 ) ), wr, smoothstep( .04, .38, dot( geometryNormal, geometryViewDir ) ) );   // not at a
     // silhouette: a lamp behind the head drew a red line down the face edge there (round 3) - the wrap fades out at grazing views
     reflectedLight.directDiffuse += wr * directLight.color * BRDF_Lambert( material.diffuseColor ); }`);
// skin micro detail (round 2): a tiling pore / fine-crease normal map drawn here (noise dots + soft streaks -> heights -> normals) at
// ~3 mm a pore, very low strength: a tight close-up reads as skin, not plastic; "pores": 0 = off (doc.json person key, default .16)
let PORES = null;
function poreTex() {
  if (PORES) return PORES;
  const N = 256, c = document.createElement("canvas"); c.width = c.height = N; const g = c.getContext("2d");
  g.fillStyle = "#808080"; g.fillRect(0, 0, N, N);
  let a = 7; const R = () => { a = (a * 16807) % 2147483647; return a / 2147483647; };
  for (let i = 0; i < 900; i++) { const x = R() * N, y = R() * N, r = .6 + R() * 1.6; g.fillStyle = `rgba(0,0,0,${.25 + R() * .35})`; for (const ox of [-N, 0, N]) for (const oy of [-N, 0, N]) { g.beginPath(); g.arc(x + ox, y + oy, r, 0, 7); g.fill(); } }
  for (let i = 0; i < 60; i++) { const x = R() * N, y = R() * N; g.strokeStyle = `rgba(0,0,0,${.06 + R() * .08})`; g.lineWidth = .8; g.beginPath(); g.moveTo(x, y); g.lineTo(x + (R() - .5) * 30, y + (R() - .5) * 10); g.stroke(); }
  const h = g.getImageData(0, 0, N, N).data, out = g.createImageData(N, N), H = (x, y) => h[(((y + N) % N) * N + ((x + N) % N)) * 4] / 255;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const dx = (H(x + 1, y) - H(x - 1, y)) * 2.2, dy = (H(x, y + 1) - H(x, y - 1)) * 2.2, l = Math.hypot(dx, dy, 1), i = (y * N + x) * 4;
    out.data[i] = (-dx / l * .5 + .5) * 255; out.data[i + 1] = (dy / l * .5 + .5) * 255; out.data[i + 2] = (1 / l * .5 + .5) * 255; out.data[i + 3] = 255; }
  g.putImageData(out, 0, 0);
  PORES = new THREE.CanvasTexture(c); PORES.wrapS = PORES.wrapT = THREE.RepeatWrapping; PORES.repeat.set(36, 36); PORES.anisotropy = 4; return PORES;
}
function skinMat(s, scalp) {                                         // smooth faceless skin (warm, soft, subsurface-like); the scalp under
  const C = s.colors || {}, hex = C.skin ? (SKIN_MH[C.skin] || C.skin) : (SKIN_MH[s.skin] || s.skin || SKIN_MH.light);   // the hair in its colour
  // round 3: the sheen was the skin colour made MORE saturated - at a grazing silhouette (a lamp behind the head) it drew a pink-red
  // line down the face edge; now a dim, near-neutral sheen (a soft velvet edge, never a coloured rim)
  const shc = new THREE.Color(hex).lerp(new THREE.Color("#c8c2bc"), .6);
  const m = new THREE.MeshPhysicalMaterial({ color: hex, roughness: .5, sheen: s.skinSheen ?? .22, sheenRoughness: .5, sheenColor: shc,
    specularIntensity: .55, clearcoat: .04, clearcoatRoughness: .45, envMapIntensity: .5 });
  if ((s.pores ?? .16) > 0) { m.normalMap = poreTex(); m.normalScale.set(s.pores ?? .16, s.pores ?? .16); }
  const u = { uScalp: { value: scalp || new THREE.Color(0, 0, 0) }, uWrap: { value: new THREE.Vector3(...(s.sss ?? [.32, .17, .1])) } };
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, u);
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform vec3 uWrap;")
      .replace("#include <lights_physical_pars_fragment>", SSS_PARS);
    if (!scalp) return;
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nattribute float _scalp; varying float vScalp;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvScalp = _scalp;");
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nvarying float vScalp; uniform vec3 uScalp;")
      .replace("#include <color_fragment>", "#include <color_fragment>\ndiffuseColor.rgb = mix(diffuseColor.rgb, uScalp, smoothstep(.1, .8, vScalp));")
      // round 3: the scalp under the hair (a parting, the crown) is matte - its skin glint lit a white spot through the part from behind
      .replace("#include <lights_physical_fragment>", "#include <lights_physical_fragment>\n{ float sc = smoothstep(.05, .5, vScalp); material.specularColor *= 1. - .9 * sc;" +
        " material.specularF90 *= 1. - .9 * sc; material.roughness = mix(material.roughness, 1., sc);\n#ifdef USE_SHEEN\nmaterial.sheenColor *= 1. - sc;\n#endif\n" +
        "#ifdef USE_CLEARCOAT\nmaterial.clearcoat *= 1. - sc;\n#endif\n}"); };
  m.customProgramCacheKey = () => "doc3d-skin-sss3" + (scalp ? "-scalp" : "");
  return m;
}
// a glTF (standard) material as a physical one: the cloth gets a wool / cotton sheen (grazing light catches lapels, folds, seams)
function toPhysical(m0, extra = {}) {
  const m = new THREE.MeshPhysicalMaterial(); THREE.MeshStandardMaterial.prototype.copy.call(m, m0);
  m.defines = { STANDARD: "", PHYSICAL: "" }; return Object.assign(m, extra);
}
// the region's colour x the cloth's own light / dark (folds, weave, stripes) relative to its mean, softened (^uExp: .7, a shirt .45)
// so a strong pattern recoloured to a pale colour stays cloth, not a bold print; uFlat flattens a region to its colour ("tie": false)
const REGION_GLSL = `{ vec4 rm = texture2D(uRegMask, vMapUv); float tie = 1. - rm.a;
  float l = dot(diffuseColor.rgb, vec3(.2126, .7152, .0722)); vec3 c = diffuseColor.rgb;
  vec4 f = mix(pow(clamp(vec4(l) / uRef, 0., 4.), uExp), vec4(1.), uFlat);
  c = mix(c, uT0 * f.x, rm.r * uOn.x); c = mix(c, uT1 * f.y, rm.g * uOn.y);
  c = mix(c, uT2 * f.z, rm.b * uOn.z); c = mix(c, uT3 * f.w, tie * uOn.w);
  diffuseColor.rgb = c; }`;
async function clothMat(mt, s, gl, dflt = {}) {                      // a garment: its own texture, regions recoloured by doc.json "colors"
  const C = Object.assign({}, dflt, s.colors || {}), X = mt.userData || {}, mean = X.mean || {};
  const m = toPhysical(mt, { roughness: .88, envMapIntensity: .5, sheen: s.sheen ?? .45, sheenRoughness: .7, sheenColor: new THREE.Color(.16, .16, .17) });
  if (m.map) m.map.anisotropy = 8;
  const tint = REGIONS.map(r => (C[r] && mean[r]) ? new THREE.Color(C[r]) : null), flat = [0, 0, 0, 0];
  if (s.tie === false && mean.tie) { flat[3] = .85; tint[3] = C.shirt ? new THREE.Color(C.shirt) : new THREE.Color().setRGB(...(mean.shirt || [.75, .75, .75]), THREE.LinearSRGBColorSpace); }
  const FL = s.flat ?? dflt._flat ?? {};                              // "flat": {"shirt": .8} = that region's print / stripes mostly gone
  for (const [k, v] of Object.entries(FL)) { const i = REGIONS.indexOf(k); if (i >= 0 && tint[i]) flat[i] = Math.max(flat[i], +v); }
  // white cloth is never paper-white: albedo over ~.7 is compressed (a lit white shirt / blouse bloomed into a glowing blob)
  const WHITE_GLSL = "{ float lm = max(diffuseColor.r, max(diffuseColor.g, diffuseColor.b)); if (lm > .7) diffuseColor.rgb *= mix(1., (.7 + (lm - .7) * .25) / lm, .9); }";
  if (!tint.some(Boolean) || !m.map) {
    m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace("#include <map_fragment>", "#include <map_fragment>\n" + WHITE_GLSL); };
    m.customProgramCacheKey = () => "doc3d-cloth-white"; return m; }
  let mask = null;
  if (X.mask !== undefined && gl.parser) mask = await gl.parser.getDependency("texture", X.mask).catch(() => null);
  if (!mask) { const k = REGIONS.indexOf(X.role); if (k < 0) return m;
    mask = new THREE.DataTexture(new Uint8Array([k === 0 ? 255 : 0, k === 1 ? 255 : 0, k === 2 ? 255 : 0, k === 3 ? 0 : 255]), 1, 1); mask.needsUpdate = true; }
  const U = { uRegMask: { value: mask }, uOn: { value: new THREE.Vector4(...tint.map(t => t ? 1 : 0)) }, uFlat: { value: new THREE.Vector4(...flat) },
    uExp: { value: new THREE.Vector4(.7, .7, .45, .7) }, uRef: { value: new THREE.Vector4(...REGIONS.map(r => Math.max(.004, mean[r] ? lum3(mean[r]) : .1))) } };
  tint.forEach((t, i) => U["uT" + i] = { value: t || new THREE.Color(1, 1, 1) });
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, U);
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform sampler2D uRegMask; uniform vec4 uOn, uRef, uExp, uFlat; uniform vec3 uT0, uT1, uT2, uT3;")
      .replace("#include <map_fragment>", "#include <map_fragment>\n" + REGION_GLSL + "\n" + WHITE_GLSL); };
  m.customProgramCacheKey = () => "doc3d-region";
  return m;
}
// real hair, not a helmet: the MakeHuman hair's strand texture with its alpha as coverage (4x MSAA: soft strand edges), a dim
// anisotropic sheen across the strands in the hair's own colour (no white hot spot on the crown), darker towards the roots; two thin
// shells over it ("hairShells": 0 = none) break the silhouette into strands. "hair": "#hex" tints it by the texture's luminance.
const HAIR_GLSL = `{ float l = dot(diffuseColor.rgb, vec3(.2126, .7152, .0722));
  if (uTintOn > .5) diffuseColor.rgb = mix(diffuseColor.rgb, uTint * min(l * uGain, 1.6), .9);
  float st = fract(sin(floor(vMapUv.x * 1400.) * 12.9898 + floor(vMapUv.y * 9.) * 4.1414) * 43758.5453);
  diffuseColor.rgb *= .82 + .3 * st;                                  // strand-to-strand value
  if (uShell > 0.) { float cut = uShell > 1.5 ? .78 : .56; if (st < cut) discard; diffuseColor.a = min(1., diffuseColor.a * 1.15); } }`;
// round 3: seen from behind / over the shoulder the hair painted glowing white squares at the nape and ears (DOF + bloom spread them):
// the anisotropic highlight's tangent frame came from screen derivatives, which collapse on cards seen edge-on under the scalp normal ->
// a huge (finite) specular value. The hair meshes now carry real tangents (personMH: computeTangents) and the hair's light is clamped
// to a sane range (1.5: a lit crown stays a soft sheen, never a white blob after the metering + bloom; + NaN / Inf -> black)
const HAIR_CLAMP = "if (any(isnan(outgoingLight)) || any(isinf(outgoingLight))) outgoingLight = vec3(0.); outgoingLight = clamp(outgoingLight, 0., 1.5);";
function hairMat(mt, hex, shell = 0) {
  const ref = Math.max(.01, mt.userData?.mean ? lum3(mt.userData.mean) : .05);
  const base = hex ? new THREE.Color(hex) : (mt.userData?.mean ? new THREE.Color().setRGB(...mt.userData.mean, THREE.LinearSRGBColorSpace) : new THREE.Color(.05, .035, .025));
  const m = toPhysical(mt, { roughness: .52, metalness: 0, anisotropy: .85, anisotropyRotation: Math.PI / 2, specularIntensity: .5,
    specularColor: base.clone().lerp(new THREE.Color(1, .95, .9), .35), envMapIntensity: .3, alphaToCoverage: true, alphaTest: shell ? .5 : .4,
    transparent: false, side: THREE.DoubleSide });
  const u = { uTint: { value: hex ? new THREE.Color(hex) : new THREE.Color(1, 1, 1) }, uGain: { value: 1 / ref }, uTintOn: { value: hex ? 1 : 0 }, uShell: { value: shell },
    uPush: { value: shell * .0026 } };
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, u);
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nuniform float uPush;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\ntransformed += normal * uPush;");
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform vec3 uTint; uniform float uGain, uTintOn, uShell;")
      .replace("#include <map_fragment>", "#include <map_fragment>\n" + HAIR_GLSL)
      .replace("#include <opaque_fragment>", HAIR_CLAMP + "\n#include <opaque_fragment>"); };
  m.customProgramCacheKey = () => "doc3d-hair3";
  return m;
}
// strand-card hair (people.py + hair.py, round 2): ~2000 thin cards, each a clump of single strands (the atlas alpha = coverage, ragged
// tapered tips) with alpha-to-coverage (4x MSAA: soft strand edges, no sorting); the colour is the style's (or "hair": "#hex"), darker
// at the roots, each card a little lighter / darker than its neighbours, the hairline cards fainter; a dim anisotropic sheen along the
// strands and a soft sheen at grazing angles. The shading normal is the scalp's (volume, not flat ribbons).
const HAIRC_GLSL = `{ float l = dot(diffuseColor.rgb, vec3(.2126, .7152, .0722)) / uRef;
  float root = smoothstep(0., .6, vMapUv.y);
  diffuseColor.rgb = uTint * uGain * mix(.8, 1.04, root) * (.82 + .36 * vHair.x) * clamp(mix(.7, 1.15, l), .5, 1.4);
  float sid = fract(sin(floor(vMapUv.x * 520.) * 12.9898 + vHair.x * 78.233) * 43758.5453);   // one value per strand of the card
  if (sid < vHair.y) discard;                                         // the hairline / taper: strands thin out one by one
  diffuseColor.a *= 1. - .3 * vHair.y; }`;
function hairCardMat(mt, hex, gain) {
  const X = mt.userData || {}, base = new THREE.Color(hex || X.color || "#2a2019");
  const m = toPhysical(mt, { roughness: .5, metalness: 0, anisotropy: .8, anisotropyRotation: Math.PI / 2, specularIntensity: .6,
    specularColor: base.clone().lerp(new THREE.Color(1, .94, .86), .35), sheen: .35, sheenRoughness: .55, sheenColor: base.clone().lerp(new THREE.Color(1, .95, .9), .25),
    envMapIntensity: .3, alphaToCoverage: true, alphaTest: .32, transparent: false, side: THREE.DoubleSide });
  const u = { uTint: { value: base }, uRef: { value: Math.max(.05, X.ref || .6) }, uGain: { value: gain ?? 1.6 } };   // gain: dark hair is never
                                                                     // pitch black (light scatters through it) - "hairGain"
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, u);
    sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nattribute vec2 _hair; varying vec2 vHair;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvHair = _hair;");
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform vec3 uTint; uniform float uRef, uGain; varying vec2 vHair;")
      .replace("#include <map_fragment>", "#include <map_fragment>\n" + HAIRC_GLSL)
      .replace("#include <opaque_fragment>", HAIR_CLAMP + "\n#include <opaque_fragment>"); };
  m.customProgramCacheKey = () => "doc3d-hairc2";
  return m;
}
function tintMat(mt, hex) {                                         // a whole material recoloured by its texture's luminance (shoes)
  const m = toPhysical(mt, { roughness: .45, sheen: .2, sheenRoughness: .5, sheenColor: new THREE.Color(.1, .1, .1) });
  const u = { uTint: { value: new THREE.Color(hex) } };
  m.onBeforeCompile = sh => { Object.assign(sh.uniforms, u);
    sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nuniform vec3 uTint;")
      .replace("#include <map_fragment>", "#include <map_fragment>\n{ float l = dot(diffuseColor.rgb, vec3(.2126, .7152, .0722)); diffuseColor.rgb = uTint * clamp(.55 + 1.6 * l, .4, 1.6); }"); };
  m.customProgramCacheKey = () => "doc3d-tint";
  return m;
}
// a 1960s-70s telephone handset (black bakelite) held at the ear: earpiece on the ear, mouthpiece by the mouth
function handset() {
  const g = new THREE.Group(), mat = new THREE.MeshPhysicalMaterial({ color: "#101012", roughness: .32, clearcoat: .6, clearcoatRoughness: .25, envMapIntensity: .8 });
  const curve = new THREE.CatmullRomCurve3([[0, .006, -.085], [0, .02, -.04], [0, .024, 0], [0, .02, .04], [0, .006, .085]].map(p => new THREE.Vector3(...p)));
  const h = new THREE.Mesh(new THREE.TubeGeometry(curve, 24, .0115, 10), mat); h.scale.set(1.25, 1, 1); g.add(h);
  for (const z of [-.088, .088]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.026, .02, .03, 24), mat); c.position.set(0, -.006, z); g.add(c); }
  g.traverse(m => { if (m.isMesh) m.castShadow = true; });
  return g;                                                         // local: +z = the earpiece end, -y = the cups' open faces
}
async function personMH(s, ctx) {
  const gl = await glb(ctx, `assets/people/${s._look}.glb`);
  if (!gl) { console.warn(`[threed] doc3d: no people asset "${s._look}" (the build copies library/3d/people/<look>.glb)`); return null; }
  const o = SkeletonUtils.clone(gl.scene), X = o.getObjectByName("Armature")?.userData || {};
  const have = new Set(); o.traverse(n => have.add(n.name));
  const done = new Map(), meshes = [], shells = [];
  let hasTie = false, hairMean = null;
  o.traverse(m => { if (m.isMesh) { meshes.push(m); if (/^hairc?$/.test(m.material?.userData?.kind || "")) hairMean = m.material.userData.mean; } });
  const hc = (s.colors || {}).hair || (typeof s.hair === "string" ? s.hair : null);
  const scalp = s.hair === false || !(hc || hairMean) ? null : (hc ? new THREE.Color(hc) : new THREE.Color().setRGB(...hairMean, THREE.LinearSRGBColorSpace)).multiplyScalar(.75);
  const skin = skinMat(s, scalp);
  for (const m of meshes) {
    m.castShadow = m.receiveShadow = true; m.frustumCulled = false;
    const mt = m.material, kind = mt.userData?.kind;
    if (mt.name === "skin") { m.material = skin; continue; }
    if ((kind === "hairc" || kind === "hair") && s.hair !== false) {   // a stable tangent frame for the anisotropic sheen (see HAIR_CLAMP)
      const G = m.geometry; if (!G.attributes.tangent && G.index && G.attributes.uv && G.attributes.normal) G.computeTangents();
    }
    if (kind === "hairc") {                                            // strand cards (round 2)
      if (s.hair === false) { m.visible = false; continue; }
      m.material = hairCardMat(mt, (s.colors || {}).hair || (typeof s.hair === "string" ? s.hair : null), s.hairGain); continue;
    }
    if (kind === "hair") {
      if (s.hair === false) { m.visible = false; continue; }
      const hx = (s.colors || {}).hair || (typeof s.hair === "string" ? s.hair : null);
      m.material = hairMat(mt, hx);
      for (let k = 1; k <= (s.hairShells ?? 2); k++) {                // strand shells (same skin, pushed out along the normal)
        const sm = m.clone(); sm.material = hairMat(mt, hx, k); sm.castShadow = false; shells.push([m.parent, sm]);
      }
      continue;
    }
    const shoes = (s.colors || {}).shoes || (X.spec || {}).shoes;
    if (/^shoes/.test(mt.name || "") && shoes) { m.material = tintMat(mt, shoes); continue; }   // "colors": {"shoes": "#hex"}
    if (mt.userData?.mean?.tie) hasTie = true;
    if (!done.has(mt)) done.set(mt, kind === "clothes" ? await clothMat(mt, s, gl, Object.assign({ _flat: (X.spec || {}).flat }, X.defaults || {})) : mt);
    m.material = done.get(mt);
  }
  for (const [p, sm] of shells) p.add(sm);
  const H = X.height || 1.75; o.scale.setScalar((s.h ?? H) / H);
  const hands = s.hands === false ? null : handRig(o);              // the bind pose's palms, before any clip moves them
  const all = await clips(ctx), name = s.pose || "Idle_Loop";
  const src = all.find(a => a.name === name) || all.find(a => a.name === "Idle_Loop");
  if (!all.some(a => a.name === name)) console.warn(`[threed] doc3d: unknown pose "${s.pose}"`);
  const clip = src && rigClip(src, X.hipScale || 1, have);
  if (clip) { const mixer = new THREE.AnimationMixer(o); mixer.clipAction(clip).play(); mixer.setTime(s.poseAt ?? 0); o.userData.mixer = mixer; o.userData.clip = clip; }
  const g = new THREE.Group(); g.add(o);
  if (s.anim && clip) g.userData.animate = { mixer: o.userData.mixer, speed: s.anim === true ? 1 : +s.anim, at: s.poseAt ?? 0 };
  if (s.point || s.lookAt) g.userData.pose = { o, point: s.point, look: s.lookAt, still: !g.userData.animate };
  const fixes = [];                                                  // pose tweaks after the clip: once now, after every frame if animated
  if (s.stance !== false && /^Idle_/.test(src?.name || "")) { const f = stance(g, o, all, typeof s.stance === "number" ? s.stance : .24); if (f) fixes.push(f); }
  const ad = s.arms ?? (/^Idle_(Loop|Talking_Loop|TalkingPhone_Loop|No_Loop|Look)/.test(src?.name || "") ? 7 : 0);
  if (ad) { const f = armsIn(g, o, ad); if (f) fixes.push(f); }
  let phoneSide = null;
  if (s.phone ?? /Phone/i.test(name)) { const f = phoneAtEar(g, o, s); if (f) { fixes.push(f); phoneSide = f.side; } }
  const hp = hands && handPoses(s, phoneSide);
  if (hp) { const f = () => { applyHand(hands.l, hp.l); applyHand(hands.r, hp.r); }; f(); fixes.push(f); }
  if (s.tie === true && !hasTie && X.anchors?.front) drawnTie(o, X.anchors.front, (s.colors || {}).tie || "#5a1d1d");
  if (fixes.length && g.userData.animate) g.userData.fix = () => fixes.forEach(f => f());
  const life = await actor(g, o, s, ctx, hands);                    // acting.js: idle life, talking hands, gestures, props in the hand
  if (life) { g.userData.life = life; if (g.userData.pose) g.userData.pose.still = false; }
  return g;
}
// the UAL idles stand wide-legged on bent, bowed knees (made for a stylised mannequin): a standing idle keeps its upper body but gets
// real standing legs - straight (the A pose's legs), the feet planted "stance" metres apart (.24 at 1.75 m) under the hips, toes a
// little out, flat on the floor; the hips are lifted so straight legs reach the floor ("stance": false keeps the clip's legs)
function stance(g, o, all, width) {
  const tp = all.find(a => a.name === "A_TPose"); if (!tp) return null;
  const Q = {};
  for (const tr of tp.tracks) { const i = tr.name.lastIndexOf("."), n = tr.name.slice(0, i); if (tr.name.endsWith(".quaternion") && /^(thigh|calf|ball)_[lr]$/.test(n)) Q[n] = new THREE.Quaternion().fromArray(tr.values, 0); }
  let sk = null; o.traverse(m => { if (!sk && m.isSkinnedMesh) sk = m.skeleton; });
  const pel = o.getObjectByName("pelvis"); if (!sk || !pel) return null;
  const legs = ["l", "r"].map(sd => ({ sx: sd === "l" ? 1 : -1, th: o.getObjectByName("thigh_" + sd), ca: o.getObjectByName("calf_" + sd), ft: o.getObjectByName("foot_" + sd), sd }));
  if (legs.some(L => !L.th || !L.ca || !L.ft)) return null;
  const rest = n => new THREE.Matrix4().copy(sk.boneInverses[sk.bones.indexOf(n)]).invert();      // bind pose of a bone, model space
  for (const L of legs) { const m = rest(L.ft), q = new THREE.Quaternion(); m.decompose(new THREE.Vector3(), q, new THREE.Vector3());
    L.restQ = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), L.sx * .14).multiply(q); L.restY = new THREE.Vector3().setFromMatrixPosition(m).y; }
  const fix = () => {
    for (const [n, q] of Object.entries(Q)) { const b = o.getObjectByName(n); if (b) b.quaternion.copy(q); }
    g.updateMatrixWorld(true);
    const toL = new THREE.Matrix4().copy(g.matrixWorld).invert(), gq = g.getWorldQuaternion(new THREE.Quaternion()), gs = g.getWorldScale(new THREE.Vector3()).y;
    const W = n => n.getWorldPosition(new THREE.Vector3()).applyMatrix4(toL), kk = o.scale.y * (o.getObjectByName("Armature")?.userData?.height || 1.75) / 1.75;
    const floor = legs[0].restY * o.scale.y, half = width / 2 * kk, len = Math.min(...legs.map(L => W(L.th).distanceTo(W(L.ft))));
    const pc = W(pel), hipY = (W(legs[0].th).y + W(legs[1].th).y) / 2, lat = Math.abs(W(legs[0].th).x - W(legs[1].th).x) / 2 - half;
    const dy = floor + Math.sqrt(Math.max(.01, len * len - lat * lat)) - hipY - .004 * kk;     // straight legs reach the floor
    const pp = pel.parent.getWorldPosition(new THREE.Vector3());
    pel.position.add(pel.parent.worldToLocal(pp.add(new THREE.Vector3(0, dy * gs, 0).applyQuaternion(gq)))); g.updateMatrixWorld(true);
    const ow = o.getWorldQuaternion(new THREE.Quaternion());
    for (const L of legs) {
      const hip = W(L.th), ank = W(L.ft), T = new THREE.Vector3(pc.x + L.sx * half, floor, hip.z + .01 * kk);
      const q = new THREE.Quaternion().setFromUnitVectors(ank.sub(hip).normalize().applyQuaternion(gq), T.sub(hip).normalize().applyQuaternion(gq));
      const pq = L.th.parent.getWorldQuaternion(new THREE.Quaternion()), wq = L.th.getWorldQuaternion(new THREE.Quaternion());
      L.th.quaternion.copy(pq.invert().multiply(q.multiply(wq))); L.th.updateMatrixWorld(true);
      const fpq = L.ft.parent.getWorldQuaternion(new THREE.Quaternion());              // the foot as at rest: flat, toes a little out
      L.ft.quaternion.copy(fpq.invert().multiply(ow.clone().multiply(L.restQ))); L.ft.updateMatrixWorld(true);
    }
  };
  fix(); return fix;
}
// the UAL idles hold the arms out from the body (room for the mannequin's bulk): on a real body the hands hang in the air beside the
// thighs. "arms": degrees the upper arms come in (default 7 on standing idles; 0 = the clip's own)
function armsIn(g, o, deg) {
  const ul = o.getObjectByName("upperarm_l"), ur = o.getObjectByName("upperarm_r"); if (!ul || !ur) return null;
  const fix = () => {
    g.updateMatrixWorld(true);
    const fw = new THREE.Vector3(0, 0, 1).applyQuaternion(o.getWorldQuaternion(new THREE.Quaternion())).normalize();
    for (const [b, sg] of [[ul, -1], [ur, 1]]) {
      const q = new THREE.Quaternion().setFromAxisAngle(fw, sg * THREE.MathUtils.degToRad(deg));
      const pq = b.parent.getWorldQuaternion(new THREE.Quaternion()), wq = b.getWorldQuaternion(new THREE.Quaternion());
      b.quaternion.copy(pq.invert().multiply(q.multiply(wq))); b.updateMatrixWorld(true);
    }
  };
  fix(); return fix;
}
// a tie for a look that has none ("tie": true on a shirt): drawn down the chest's midline (people.py anchors.front: the outermost cloth
// across the tie's width), knot at the collar, lying on the chest and hanging straight below it; skinned like the shirt under it (each
// tie vertex takes the bone weights of the nearest garment vertex), so it bends with the body
function drawnTie(o, front, color) {
  let host = null; o.traverse(m => { if (m.isSkinnedMesh && m.material?.userData?.kind === "clothes" && (!host || m.geometry.attributes.position.count > host.geometry.attributes.position.count)) host = m; });
  if (!host) o.traverse(m => { if (!host && m.isSkinnedMesh) host = m; });
  if (!host) return;
  let zm = -1; const path = front.filter(p => p[1] > 0).map(([y, z]) => { zm = Math.max(zm, z); return [y, zm + .009]; });
  if (path.length < 4) return;
  const len = [0]; for (let i = 1; i < path.length; i++) len.push(len[i - 1] + Math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]));
  const L = Math.min(len[len.length - 1], .5), at = d => { let i = 1; while (i < len.length - 1 && len[i] < d) i++; const t = (d - len[i - 1]) / Math.max(1e-6, len[i] - len[i - 1]);
    return [path[i - 1][0] + (path[i][0] - path[i - 1][0]) * t, path[i - 1][1] + (path[i][1] - path[i - 1][1]) * t]; };
  const wid = d => d < .036 ? .042 - (.012 * d / .036) : d < L - .05 ? .03 + .05 * (d - .036) / (L - .086) : .08 * (L - d) / .05;
  const N = 40, pos = [], ids = [];                                 // a strip down the chest, 40 rows (it follows the curve), 3 columns
  for (let r = 0; r <= N; r++) { const d = L * r / N, [y, z] = at(d), w = wid(d) / 2, kn = d < .036 ? .006 : 0;
    for (const x of [-w, 0, w]) pos.push(x, y, z + kn + (x === 0 ? .0015 : 0)); }
  for (let r = 0; r < N; r++) for (let c = 0; c < 2; c++) { const i = r * 3 + c, j = i + 3; ids.push(i, i + 1, j, i + 1, j + 1, j); }
  const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); geo.setIndex(ids); geo.computeVertexNormals();
  const P = geo.attributes.position;
  const HP = host.geometry.attributes.position, HI = host.geometry.attributes.skinIndex, HW = host.geometry.attributes.skinWeight, ix = host.geometry.index?.array;
  const si = new Uint16Array(P.count * 4), sw = new Float32Array(P.count * 4);
  for (let i = 0; i < P.count; i++) {                               // the garment surface straight behind the tie vertex: its triangle's
    const x = P.getX(i), y = P.getY(i), z = P.getZ(i), acc = new Map();   // three vertices' bones, blended like the cloth there
    let bz = -1e9, hit = null;
    for (let t = 0; ix && t < ix.length; t += 3) {
      const a = ix[t], b = ix[t + 1], c = ix[t + 2], ax = HP.getX(a), ay = HP.getY(a), bx = HP.getX(b), by = HP.getY(b), cx = HP.getX(c), cy = HP.getY(c);
      const d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy); if (Math.abs(d) < 1e-12) continue;
      const l1 = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / d, l2 = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / d, l3 = 1 - l1 - l2;
      if (l1 < 0 || l2 < 0 || l3 < 0) continue;
      const zt = l1 * HP.getZ(a) + l2 * HP.getZ(b) + l3 * HP.getZ(c);
      if (zt > bz && zt < z + .03) { bz = zt; hit = [[a, l1], [b, l2], [c, l3]]; }
    }
    if (!hit) { let best = 0, bd = 1e9; for (let j = 0; j < HP.count; j++) { const d = (HP.getX(j) - x) ** 2 + (HP.getY(j) - y) ** 2 + (HP.getZ(j) - z) ** 2; if (d < bd) { bd = d; best = j; } } hit = [[best, 1]]; }
    for (const [v, w] of hit) for (let c = 0; c < 4; c++) { const bi = HI.getComponent(v, c), bw = HW.getComponent(v, c) * w; if (bw > 0) acc.set(bi, (acc.get(bi) || 0) + bw); }
    const top = [...acc.entries()].sort((p, q) => q[1] - p[1]).slice(0, 4), tot = top.reduce((a, e) => a + e[1], 0) || 1;
    top.forEach(([bi, bw], c) => { si[i * 4 + c] = bi; sw[i * 4 + c] = bw / tot; });
  }
  geo.setAttribute("skinIndex", new THREE.Uint16BufferAttribute(si, 4)); geo.setAttribute("skinWeight", new THREE.Float32BufferAttribute(sw, 4));
  const m = new THREE.SkinnedMesh(geo, new THREE.MeshPhysicalMaterial({ color, roughness: .45, sheen: .5, sheenRoughness: .4, sheenColor: new THREE.Color(color).offsetHSL(0, 0, .15), envMapIntensity: .6, side: THREE.DoubleSide }));
  m.castShadow = m.receiveShadow = true; m.frustumCulled = false;
  host.parent.add(m); m.bind(host.skeleton, host.bindMatrix);
}
// a rest-pose point of the body (people.py "anchors": ears, mouth, eyes, head top) where the posed Head bone has carried it, in o's
// parent space: the Head's world matrix x its inverse bind matrix (exactly how the skin moves a vertex bound to the head)
export function headPoint(o, rest) {
  let sk = null; o.traverse(m => { if (!sk && m.isSkinnedMesh) sk = m.skeleton; });
  const head = o.getObjectByName("Head"); if (!sk || !head) return null;
  const inv = sk.boneInverses[sk.bones.indexOf(head)], par = o.parent;
  const v = new THREE.Vector3(...rest).applyMatrix4(inv).applyMatrix4(head.matrixWorld);
  if (par) { par.updateMatrixWorld(true); v.applyMatrix4(new THREE.Matrix4().copy(par.matrixWorld).invert()); }
  return v;
}
// a two-bone reach in the arm's own bend plane: the elbow opens / closes so the shoulder-hand distance fits, then the upper arm aims
// the hand at T (o's parent space)
export function reach(o, side, T) {
  const up = o.getObjectByName("upperarm_" + side), fo = o.getObjectByName("lowerarm_" + side), ha = o.getObjectByName("hand_" + side);
  if (!up || !fo || !ha) return;
  const par = o.parent, toL = par ? new THREE.Matrix4().copy(par.matrixWorld).invert() : new THREE.Matrix4();
  const W = n => n.getWorldPosition(new THREE.Vector3()).applyMatrix4(toL);
  const turn = (bone, q) => { const pq = bone.parent.getWorldQuaternion(new THREE.Quaternion()), wq = bone.getWorldQuaternion(new THREE.Quaternion());
    bone.quaternion.copy(pq.invert().multiply(q.multiply(wq))); bone.updateMatrixWorld(true); };
  const pr = par ? par.getWorldQuaternion(new THREE.Quaternion()) : new THREE.Quaternion();     // directions: parent space -> world
  o.updateMatrixWorld(true);
  let S = W(up), E = W(fo), H = W(ha);
  const a = S.distanceTo(E), b = E.distanceTo(H), c = Math.min(a + b - 1e-4, Math.max(Math.abs(a - b) + 1e-4, S.distanceTo(T)));
  const u = E.clone().sub(S), v = H.clone().sub(E); let n = new THREE.Vector3().crossVectors(u, v);
  if (n.lengthSq() < 1e-10) n.crossVectors(u, new THREE.Vector3(0, 1, 0));
  n.normalize();
  const bend = u.angleTo(v), want = Math.PI - Math.acos(Math.min(1, Math.max(-1, (a * a + b * b - c * c) / (2 * a * b))));
  turn(fo, new THREE.Quaternion().setFromAxisAngle(n.applyQuaternion(pr), want - bend));
  H = W(ha);
  turn(up, new THREE.Quaternion().setFromUnitVectors(H.sub(S).normalize().applyQuaternion(pr), T.clone().sub(S).normalize().applyQuaternion(pr)));
}
// the phone pose: the hand that is up goes beside the ear (just off the hair: the UAL clip was made for the bald mannequin, whose hand
// sat inside real hair) and holds a 1970s handset - earpiece on the ear, mouthpiece by the mouth. "phone": false = no handset.
function phoneAtEar(g, o, s) {
  const A = o.getObjectByName("Armature")?.userData?.anchors, hl = o.getObjectByName("hand_l"), hr = o.getObjectByName("hand_r");
  if (!A || !hl || !hr) return;
  g.updateMatrixWorld(true);
  const W = n => n.getWorldPosition(new THREE.Vector3()), mouthC = headPoint(o, A.mouth);
  const side = W(hl).distanceTo(mouthC) < W(hr).distanceTo(mouthC) ? "l" : "r", sx = side === "l" ? 1 : -1, ear = A["ear_" + side];
  const at = s.phoneAt || {}, ho = at.hand || [.05, -.1, .02];         // the wrist: out from the ear, below it (the fingers run up the handset)
  const handRest = [ear[0] + sx * ho[0], ear[1] + ho[1], ear[2] + ho[2]];
  const fix = () => { g.updateMatrixWorld(true); reach(o, side, headPoint(o, handRest)); };
  fix();
  if (s.phone !== false && s.handset !== false) {
    const k = o.scale.x, ph = handset(); ph.scale.setScalar(k);
    const e = headPoint(o, [ear[0] + sx * .012, ear[1] + .004, ear[2] + .004]), mo = headPoint(o, [A.mouth[0] + sx * .045, A.mouth[1] - .035, A.mouth[2] - .005]);
    const zA = e.clone().sub(mo).normalize(), out = headPoint(o, [ear[0] + sx, ear[1], ear[2]]).sub(headPoint(o, ear)).normalize();
    const yA = out.sub(zA.clone().multiplyScalar(out.dot(zA))).normalize(), xA = new THREE.Vector3().crossVectors(yA, zA);
    ph.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(xA, yA, zA));
    ph.position.copy(e).sub(zA.clone().multiplyScalar(.088 * k)).add(yA.clone().multiplyScalar(.014 * k));   // the earpiece cup on the ear
    g.add(ph); ph.updateMatrixWorld(true); o.getObjectByName("hand_" + side).attach(ph);
  }
  fix.side = side;
  return fix;                                                        // re-applied after every animated frame (sets.js animate)
}
// hands (realistic people): the UAL clips' finger rotations were made for the mannequin's hand and splay / claw on the MakeHuman hand
// (its fingers rest in another roll), so a realistic person's fingers take a hand pose of their own, built from the bind pose's palm:
// each joint flexes about its own axis towards the palm and the fingers close up. "hands": "relaxed" (default) | "open" | "grip" | "fist" |
// "point" | false (the clip's own fingers) | {"l": ..., "r": ...}; a "point" person's right hand points, a phone hand grips the handset.
const FING = ["thumb", "index", "middle", "ring", "pinky"];
export const HAND_POSES = {                                           // [01, 02, 03] flexion (rad) per finger + "close" (spread taken out)
  relaxed: { thumb: [.08, .16, .12], index: [.16, .24, .14], middle: [.22, .3, .18], ring: [.28, .34, .2], pinky: [.34, .38, .22], close: .6 },
  // round 3: a soft, curled rest between beats (talkers): the fingers fall into a gentle cascade, the little finger most curled
  curled: { thumb: [.16, .26, .2], index: [.32, .42, .24], middle: [.42, .52, .3], ring: [.52, .58, .32], pinky: [.6, .62, .34], close: .72 },
  open: { thumb: [.04, .08, .06], index: [.1, .14, .08], middle: [.14, .18, .1], ring: [.18, .2, .12], pinky: [.22, .24, .14], close: .4 },
  grip: { thumb: [.3, .4, .3], index: [.95, 1.1, .6], middle: [1.0, 1.1, .6], ring: [1.05, 1.1, .6], pinky: [1.1, 1.05, .55], close: .85 },
  fist: { thumb: [.45, .6, .5], index: [1.4, 1.6, .9], middle: [1.45, 1.6, .9], ring: [1.5, 1.6, .9], pinky: [1.55, 1.55, .85], close: .9 },
  point: { thumb: [.45, .55, .4], index: [.03, .05, .03], middle: [1.4, 1.6, .9], ring: [1.5, 1.6, .9], pinky: [1.55, 1.55, .85], close: .3 },
  // counting on the fingers (acting.js "count"): 1 = the index, 2 = + middle, 3 = + ring, 4 = all four, 5 = the open hand + thumb
  one: { thumb: [.5, .6, .45], index: [.03, .05, .03], middle: [1.4, 1.6, .9], ring: [1.5, 1.6, .9], pinky: [1.55, 1.55, .85], close: .3 },
  two: { thumb: [.5, .6, .45], index: [.03, .05, .03], middle: [.04, .06, .04], ring: [1.5, 1.6, .9], pinky: [1.55, 1.55, .85], close: .1 },
  three: { thumb: [.5, .6, .45], index: [.03, .05, .03], middle: [.04, .06, .04], ring: [.06, .08, .05], pinky: [1.55, 1.55, .85], close: .1 },
  four: { thumb: [.55, .65, .5], index: [.03, .05, .03], middle: [.04, .06, .04], ring: [.06, .08, .05], pinky: [.08, .1, .06], close: .05 },
  five: { thumb: [0, .02, .02], index: [.03, .05, .03], middle: [.04, .06, .04], ring: [.06, .08, .05], pinky: [.08, .1, .06], close: 0 },
};
export function handRig(o) {                                                // the bind pose (before any clip): per finger joint its rest + axes
  o.updateMatrixWorld(true);
  const B = n => o.getObjectByName(n), WP = b => b.getWorldPosition(new THREE.Vector3()), out = {};
  for (const sd of ["l", "r"]) {
    const hand = B("hand_" + sd), mid = B("middle_01_" + sd), ix = B("index_01_" + sd), pk = B("pinky_01_" + sd);
    if (!hand || !mid || !ix || !pk) return null;
    const H = WP(hand), a = WP(ix).sub(WP(pk)).normalize(), d0 = WP(mid).sub(H).normalize();
    const n = (sd === "l" ? new THREE.Vector3().crossVectors(d0, a) : new THREE.Vector3().crossVectors(a, d0)).normalize();   // palm side
    const dirOf = ch => ch.map((b, i) => (i < 2 ? WP(ch[i + 1]).sub(WP(b)) : WP(b).sub(WP(ch[1]))).normalize());
    const midDir = dirOf([1, 2, 3].map(i => B(`middle_0${i}_${sd}`)))[0];
    const F = {};
    for (const f of FING) {
      const ch = [1, 2, 3].map(i => B(`${f}_0${i}_${sd}`)); if (ch.some(b => !b)) return null;
      const dirs = dirOf(ch);
      F[f] = ch.map((b, i) => {
        const wq = b.getWorldQuaternion(new THREE.Quaternion()), iq = wq.clone().invert();
        const ax = new THREE.Vector3().crossVectors(dirs[i], f === "thumb" ? n.clone().addScaledVector(a, -.6).normalize() : n).normalize().applyQuaternion(iq);
        let close = null;                                            // the 01 joints turn towards the middle finger (no splayed claw)
        if (i === 0 && f !== "middle" && f !== "thumb") {
          const qw = new THREE.Quaternion().setFromUnitVectors(dirs[0], midDir);
          close = { iq, wq, qw };
        }
        return { b, rest: b.quaternion.clone(), ax, close };
      });
    }
    out[sd] = F;
  }
  return out;
}
const _hq = new THREE.Quaternion(), _hq2 = new THREE.Quaternion(), _QI = new THREE.Quaternion();
export function applyHand(F, pose) {
  const P = typeof pose === "string" ? HAND_POSES[pose] || HAND_POSES.relaxed : pose;
  for (const f of FING) F[f].forEach((J, i) => {
    J.b.quaternion.copy(J.rest);
    if (J.close && P.close) {                                        // conjugated into the joint's frame: rest x (wq^-1 . part of qw . wq)
      _hq2.copy(_QI).slerp(J.close.qw, P.close * .85);
      J.b.quaternion.multiply(_hq.copy(J.close.iq).multiply(_hq2).multiply(J.close.wq));
    }
    J.b.quaternion.multiply(_hq.setFromAxisAngle(J.ax, (P[f] || [0, 0, 0])[i]));
  });
}
function handPoses(s, phoneSide) {                                   // doc.json "hands" -> {l, r} pose names (or false)
  const h = s.hands;
  if (h === false) return null;
  const base = typeof h === "string" ? h : "relaxed", out = { l: base, r: base };
  if (h && typeof h === "object") Object.assign(out, h);
  if (s.point && !(h && typeof h === "object" && h.r)) out.r = "point";
  if (phoneSide && !(h && typeof h === "object" && h[phoneSide])) out[phoneSide] = "grip";
  return out;
}
// "lookAt": [x, y, z] (world) = the head (and a little of the neck) turns to face that point, at most ~70 degrees from the pose's own
// direction; applied after the clip every frame (sets.js animate)
const _lv = new THREE.Vector3(), _lw = new THREE.Vector3();
export function lookAt(P, target) {
  const o = P.o, X = o.getObjectByName("Armature")?.userData || {}, A = X.anchors;
  const chain = [["spine_03", .22], ["neck_01", .33], ["Head", .45]].map(([n, k]) => [o.getObjectByName(n), k]);   // the turn spread down the
  if (!A || chain.some(c => !c[0])) return;                          // spine (the hair is skinned to the neck too: a head-only turn tears it)
  if (!P.lookBase) P.lookBase = chain.map(c => c[0].quaternion.clone());
  if (P.still) chain.forEach((c, i) => c[0].quaternion.copy(P.lookBase[i]));   // a static pose: from the pose each frame
  o.updateMatrixWorld(true);
  const eye = headPoint(o, A.eye), back = headPoint(o, [A.eye[0], A.eye[1], A.eye[2] - .12]);
  const par = o.parent; if (!eye || !back) return;
  const toW = v => par ? v.applyMatrix4(par.matrixWorld) : v;
  const e = toW(eye.clone()), fwd = e.clone().sub(toW(back.clone())).normalize(), want = _lv.copy(target).sub(e).normalize();
  const ang = fwd.angleTo(want); if (ang < 1e-3) return;
  const lim = Math.min(ang, P.lookMax ?? 1.05), axis = _lw.crossVectors(fwd, want).normalize();
  for (const [b, k] of chain) {
    const q = new THREE.Quaternion().setFromAxisAngle(axis, lim * k);
    const pq = b.parent.getWorldQuaternion(new THREE.Quaternion()), wq = b.getWorldQuaternion(new THREE.Quaternion());
    b.quaternion.copy(pq.invert().multiply(q.multiply(wq))); b.updateMatrixWorld(true);
  }
}
async function person(s, ctx) {
  if (s._look) { const p = await personMH(s, ctx); if (p) return p; }
  const gl = await glb(ctx, "assets/human.glb");
  const o = SkeletonUtils.clone(gl.scene);
  const mat = s.outfit ? outfitMat(s) : new THREE.MeshPhysicalMaterial({ color: s.color || "#d6d4cf", roughness: s.rough ?? .38, clearcoat: .35, clearcoatRoughness: .4, envMapIntensity: .8 });
  o.traverse(m => { if (m.isMesh) { if (s.outfit && m.isSkinnedMesh) m.geometry = outfitGeo(m); m.material = mat; m.castShadow = m.receiveShadow = true; m.frustumCulled = false; } });
  const box3 = new THREE.Box3().setFromObject(o), h = box3.max.y - box3.min.y || 1.8;
  o.scale.setScalar((s.h ?? .3) / h);                                // diorama scale by default (30 cm = a 1.8 m person in a 1:6 town)
  const all = gl.animations.some(a => a.name === (s.pose || "Idle_Loop")) ? gl.animations : await clips(ctx);
  const clip = all.find(a => a.name === (s.pose || "Idle_Loop")) || gl.animations[0];
  if (!all.some(a => a.name === (s.pose || "Idle_Loop"))) console.warn(`[threed] doc3d: unknown pose "${s.pose}"`);
  if (clip) { const mixer = new THREE.AnimationMixer(o); const act = mixer.clipAction(clip); act.play(); mixer.setTime(s.poseAt ?? 0);
    o.userData.mixer = mixer; o.userData.clip = clip; }
  const g = new THREE.Group(); g.add(o);
  if (s.anim && clip) g.userData.animate = { mixer: o.userData.mixer, speed: s.anim === true ? 1 : +s.anim, at: s.poseAt ?? 0 };
  if (s.point) g.userData.pose = { o, point: s.point };               // an arm raised towards a point (applied after the pose, every frame)
  return g;
}

async function model(s, ctx) {                                      // any .glb the build copied into assets/ (2026-11-15: "file" =
  // a .glb in the project folder or the tool folder, or human.glb / human2.glb / people/<look>.glb, the build's own copies)
  const gl = await glb(ctx, "assets/" + s.file);
  if (!gl) { console.warn(`[threed] doc3d: model "${s.file}" did not load - left out`); return new THREE.Group(); }   // (2026-11-15) one bad model never stops the page
  const o = SkeletonUtils.clone(gl.scene);
  if (s.color) o.traverse(m => { if (m.isMesh) m.material = M(s.color); });
  const g = new THREE.Group(); g.add(o); return g;
}

function mulberry(seed) { let a = seed >>> 0 || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

const KINDS = { house, block, church, factory, warehouse, pier, tree, ship, lighthouse, crate, barrel, lamp, fence, locomotive, wagon, train, rowboat, cannon, telegraph, paper, sign, flag,
  box: s => { const g = new THREE.Group(); g.add(box(s.w ?? .3, s.h ?? .3, s.d ?? .3, M(s.color || MATS.wall))); return g; } };
export async function makeProp(spec, ctx) {
  if (spec.kind === "person") return person(spec, ctx);
  if (spec.kind === "model") return model(spec, ctx);
  const k = await makeKit(spec, ctx);                                // the CASE FILE kit (kit.js): lamps, desks, hero objects, Poly Haven models
  if (k !== undefined) return k;
  const f = KINDS[spec.kind];
  if (!f) { console.warn(`[threed] doc3d: unknown prop kind "${spec.kind}"`); return null; }
  return f(spec, ctx);
}
