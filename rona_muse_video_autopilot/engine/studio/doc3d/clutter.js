// doc3d clutter kit (round 2): the lived-in detail the reference rooms have (Shortary / VZION sets are full of it) - all drawn here in
// code, no outside art, every text generic. Placed by hand ("kind": ...) or automatically by a set's "clutter" key (studio/doc3d/
// clutter.py writes the items at build time: along the walls, on the desks / counters / tables, in the corners, by set type + density).
// Every prop: origin on the floor (or the surface it stands on), its front facing +z.
//   cup (style "paper" | "mug"), papers (loose typed sheets, n), folders (a manila stack, n), tray (in / out tray with papers), pencup,
//   typewriter, bookcase (shelves of binders / books / boxes: w, h, d, seed), cabinet (a steel filing cabinet: drawers, color),
//   coatrack (+ a coat and a hat), bin (a waste basket with crumpled paper), poster (style travel | notice | map | safety | chart,
//   "text", w, h - a framed print on a wall), wallsign (text, arrow: "left" | "right", lit), corkboard (pinned notes), boxes (archive
//   boxes stacked, n), board (a flight departure board: rows), suitcase (color), clock (a plain wall clock, no maker's word),
//   calendar (month, year), stanchion (rope posts, n, gap)
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { canvasTex, std, metal, pbr } from "./kit.js";

const bx = (w, h, d, m) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
const rb = (w, h, d, r, m) => new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, Math.max(1e-4, Math.min(r, w / 2 - 1e-4, h / 2 - 1e-4, d / 2 - 1e-4))), m);
const cyl = (r0, r1, h, m, seg = 20, open = false) => new THREE.Mesh(new THREE.CylinderGeometry(r0, r1, h, seg, 1, open), m);
const at = (o, x = 0, y = 0, z = 0) => { o.position.set(x, y, z); return o; };
function rnd(seed) { let a = (seed >>> 0) || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const PAPER = ["#ece5d3", "#e8e1cc", "#f0ead9", "#e3dcc6"];
function typed(c, W, H, R, o = {}) {                                  // a typed page: header lines + body text bars
  c.fillStyle = o.paper || PAPER[Math.floor(R() * PAPER.length)]; c.fillRect(0, 0, W, H);
  for (let i = 0; i < W * H / 120; i++) { c.fillStyle = `rgba(70,55,30,${R() * .04})`; c.fillRect(R() * W, R() * H, 2, 2); }
  c.fillStyle = "rgba(35,30,25,.75)"; c.fillRect(W * .1, H * .07, W * (.3 + R() * .3), H * .025);
  let y = H * .15;
  while (y < H * .9) { const n = R() < .15 ? 0 : 1; if (n) { c.fillStyle = "rgba(40,35,30,.28)"; c.fillRect(W * .1, y, W * (.6 + R() * .25), H * .012); } y += H * (R() < .12 ? .045 : .024); }
  if (o.stamp) { c.save(); c.translate(W * .68, H * .25); c.rotate(-.2); c.strokeStyle = "rgba(160,40,35,.8)"; c.lineWidth = W * .012; c.strokeRect(-W * .16, -H * .03, W * .32, H * .07); c.restore(); }
}
const TEX = new Map();
function pageTex(seed, o = {}) { const k = seed + JSON.stringify(o); if (!TEX.has(k)) { const R = rnd(seed); TEX.set(k, canvasTex(256, 330, (c, W, H) => typed(c, W, H, R, o))); } return TEX.get(k); }

function cup(s) {
  const g = new THREE.Group();
  if (s.style === "mug") {
    const cer = new THREE.MeshPhysicalMaterial({ color: s.color || "#e6e1d6", roughness: .3, clearcoat: .5 });
    g.add(at(cyl(.042, .04, .095, cer, 24, true), 0, .0475)); const b = new THREE.Mesh(new THREE.CircleGeometry(.04, 24), cer); b.rotation.x = -Math.PI / 2; b.position.y = .002; g.add(b);
    const cof = new THREE.Mesh(new THREE.CircleGeometry(.04, 24), new THREE.MeshPhysicalMaterial({ color: "#21130a", roughness: .12 })); cof.rotation.x = -Math.PI / 2; cof.position.y = .078; g.add(cof);
    const h = new THREE.Mesh(new THREE.TorusGeometry(.026, .007, 8, 20, Math.PI * 1.2), cer); h.position.set(.046, .05, 0); h.rotation.z = -Math.PI / 2 - .5; g.add(h);
    cer.side = THREE.DoubleSide; return g;
  }
  const t = canvasTex(256, 128, (c, W, H) => { c.fillStyle = "#ece6d8"; c.fillRect(0, 0, W, H); c.fillStyle = s.band || "#6b3d22"; c.fillRect(0, H * .38, W, H * .3);
    c.fillStyle = "#ece6d8"; for (let x = 0; x < W; x += 32) c.fillRect(x + 10, H * .47, 12, H * .12); });
  const m = new THREE.MeshStandardMaterial({ map: t, roughness: .7, side: THREE.DoubleSide });
  g.add(at(cyl(.045, .033, .12, m, 24, true), 0, .06));
  const lid = cyl(.047, .046, .012, std("#e9e4d6", { roughness: .5 }), 24); lid.position.y = .123; g.add(lid);
  return g;
}
function papers(s) {
  const g = new THREE.Group(), R = rnd(s.seed ?? 4), n = s.n ?? 4;
  for (let i = 0; i < n; i++) {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(.216, .279), new THREE.MeshStandardMaterial({ map: pageTex(((s.seed ?? 4) * 31 + i) % 9, { stamp: R() < .2 }), roughness: .85, side: THREE.DoubleSide }));
    m.rotation.x = -Math.PI / 2; m.rotation.z = (R() - .5) * 1.2; m.position.set((R() - .5) * .18, .0008 + i * .0006, (R() - .5) * .14); m.receiveShadow = true; g.add(m);
  }
  return g;
}
function folders(s) {
  const g = new THREE.Group(), R = rnd(s.seed ?? 6), n = s.n ?? 4, cols = ["#cfa962", "#c4a058", "#b98f4f", "#a9b2a0", "#c9b48a"];
  let y = 0;
  for (let i = 0; i < n; i++) { const th = .006 + R() * .012, f = bx(.245, th, .31, std(cols[Math.floor(R() * cols.length)], { roughness: .85 }));
    f.position.set((R() - .5) * .03, y + th / 2, (R() - .5) * .03); f.rotation.y = (R() - .5) * .12; g.add(f);
    const tab = bx(.07, th * .8, .02, f.material); tab.position.set(-.06 + R() * .12, y + th / 2, -.165); tab.rotation.y = f.rotation.y; g.add(tab); y += th; }
  const top = new THREE.Mesh(new THREE.PlaneGeometry(.2, .26), new THREE.MeshStandardMaterial({ map: pageTex(s.seed ?? 6), roughness: .85 }));
  top.rotation.x = -Math.PI / 2; top.position.set(0, y + .002, .01); top.rotation.z = (R() - .5) * .2; if (s.paper !== false) g.add(top);
  return g;
}
function tray(s) {
  const g = new THREE.Group(), wood = std(s.color || "#4a3322", { roughness: .6 });
  for (let k = 0; k < (s.tiers ?? 2); k++) { const y = k * .07;
    g.add(at(bx(.27, .008, .34, wood), 0, y + .004)); for (const x of [-.135, .135]) g.add(at(bx(.01, .05, .34, wood), x, y + .025)); g.add(at(bx(.27, .05, .01, wood), 0, y + .025, -.17));
    const p = papers({ n: 3, seed: (s.seed ?? 2) + k }); p.position.y = y + .01; p.scale.setScalar(.9); g.add(p);
    for (const x of [-.13, .13]) for (const z of [-.16, .16]) if (k > 0) g.add(at(cyl(.004, .004, .07, metal("#555", .4), 6), x, y - .035, z)); }
  return g;
}
function pencup(s) {
  const g = new THREE.Group(), R = rnd(s.seed ?? 3);
  g.add(at(cyl(.035, .035, .1, std(s.color || "#2b2b2b", { roughness: .4, metalness: .3 }), 20), 0, .05));
  const cols = ["#d9b23a", "#1d2a4a", "#a8302a", "#d9b23a", "#222"];
  for (let i = 0; i < 6; i++) { const p = cyl(.004, .004, .16, std(cols[i % cols.length], { roughness: .5 }), 6); p.position.set((R() - .5) * .04, .1, (R() - .5) * .04); p.rotation.set((R() - .5) * .4, 0, (R() - .5) * .4); g.add(p); }
  return g;
}
function typewriter(s) {
  const g = new THREE.Group(), body = std(s.color || "#3d4a42", { roughness: .45, metalness: .25 }), black = std("#151515", { roughness: .4 }), chrome = metal("#c8c8c8", .25);
  const base = rb(.42, .09, .36, .03, body); base.position.y = .045; g.add(base);
  const top = rb(.36, .07, .16, .03, body); top.position.set(0, .12, -.06); g.add(top);
  const car = cyl(.025, .025, .48, black, 16); car.rotation.z = Math.PI / 2; car.position.set(0, .165, -.11); g.add(car);
  for (const x of [-.25, .25]) g.add(at(cyl(.018, .018, .02, chrome, 12).rotateZ(Math.PI / 2), x, .165, -.11));
  const keyM = std("#1b1b1b", { roughness: .3 }), capM = std("#e6e0d0", { roughness: .4 });
  for (let r = 0; r < 4; r++) for (let c = 0; c < 11 - (r === 3 ? 4 : 0); c++) {
    const k = cyl(.011, .011, .012, keyM, 10); k.position.set(-.15 + c * .03 + r * .008 + (r === 3 ? .06 : 0), .1 + r * .006, .1 - r * .028); g.add(k);
    const cp = new THREE.Mesh(new THREE.CircleGeometry(.009, 10), capM); cp.rotation.x = -Math.PI / 2; cp.position.set(k.position.x, k.position.y + .0065, k.position.z); g.add(cp); }
  const sp = bx(.24, .02, .02, black); sp.position.set(0, .09, .15); g.add(sp);
  const pg = new THREE.Mesh(new THREE.PlaneGeometry(.216, .2), new THREE.MeshStandardMaterial({ map: pageTex(s.seed ?? 8), roughness: .85, side: THREE.DoubleSide }));
  pg.position.set(0, .26, -.13); pg.rotation.x = -.25; if (s.paper !== false) g.add(pg);
  return g;
}
async function bookcase(s, ctx) {
  const g = new THREE.Group(), w = s.w ?? 1.0, h = s.h ?? 1.9, d = s.d ?? .34, R = rnd(s.seed ?? 5), n = s.shelves ?? 5;
  const wood = await pbr(ctx, s.tex ?? "dark_paneled_wood", { size: 1, color: s.color || "#6a4a32", rough: .7 });
  const t = .025;
  for (const x of [-w / 2 + t / 2, w / 2 - t / 2]) g.add(at(bx(t, h, d, wood), x, h / 2));
  g.add(at(bx(w, h, .012, wood), 0, h / 2, -d / 2 + .006));
  for (let i = 0; i <= n; i++) g.add(at(bx(w - 2 * t, t, d, wood), 0, .06 + i * (h - .08) / n));
  g.add(at(bx(w, .08, .02, wood), 0, .04, d / 2 - .01));
  const spines = ["#1e2b3c", "#5a1d1d", "#2f3a2c", "#3a2f25", "#20201f", "#6b5a3c", "#123142", "#4a3c2a", "#7a6a4a", "#2b2b30"];
  const binders = [];
  for (let i = 0; i < n; i++) {
    const y0 = .06 + i * (h - .08) / n + t / 2, sh = (h - .08) / n - t - .02;
    let x = -w / 2 + t + .01;
    while (x < w / 2 - t - .05) {
      const r = R();
      if (r < .1) { x += .06 + R() * .15; continue; }                         // a gap
      if (r < .22) {                                                      // a box / a lying stack
        const bw = .22 + R() * .1, bh = Math.min(sh, .15 + R() * .12); if (x + bw > w / 2 - t) break;
        const b = bx(bw, bh, d * .8, std(R() < .5 ? "#b49a72" : "#c3a983", { roughness: .9 })); b.position.set(x + bw / 2, y0 + bh / 2, .01); g.add(b);
        x += bw + .01; continue; }
      const bt = r < .6 ? .045 + R() * .03 : .02 + R() * .025, bh = Math.min(sh, (r < .6 ? .26 : .17) + R() * .06), lean = R() < .08 ? (R() - .5) * .3 : 0;
      if (x + bt > w / 2 - t) break;
      binders.push([x + bt / 2, y0 + bh / 2, bt, bh, spines[Math.floor(R() * spines.length)], lean, r < .6]);
      x += bt + .002;
    }
  }
  // spines drawn on one atlas (label stripes), instanced by colour
  const lab = canvasTex(64, 256, (c, W, H) => { c.fillStyle = "#fff"; c.fillRect(0, 0, W, H); c.fillStyle = "#e9e1cc"; c.fillRect(W * .15, H * .12, W * .7, H * .2); c.fillStyle = "rgba(0,0,0,.25)"; c.fillRect(W * .2, H * .17, W * .6, H * .03); c.fillRect(W * .2, H * .23, W * .45, H * .03); c.fillStyle = "rgba(0,0,0,.18)"; c.fillRect(0, H * .8, W, H * .04); });
  const byCol = new Map();
  for (const b of binders) { if (!byCol.has(b[4])) byCol.set(b[4], []); byCol.get(b[4]).push(b); }
  for (const [col, list] of byCol) {
    const side = std(col, { roughness: .7 }), face = new THREE.MeshStandardMaterial({ color: col, map: lab, roughness: .6 });
    const geo = new THREE.BoxGeometry(1, 1, 1), im = new THREE.InstancedMesh(geo, [side, side, side, side, face, side], list.length), M4 = new THREE.Matrix4(), q = new THREE.Quaternion();
    list.forEach(([x, y, bt, bh, , lean], i) => { q.setFromEuler(new THREE.Euler(0, 0, lean)); M4.compose(new THREE.Vector3(x, y, .01), q, new THREE.Vector3(bt, bh, d * .78)); im.setMatrixAt(i, M4); });
    im.castShadow = im.receiveShadow = true; g.add(im);
  }
  return g;
}
function cabinet(s) {
  const g = new THREE.Group(), w = s.w ?? .46, h = s.h ?? 1.33, d = s.d ?? .62, n = s.drawers ?? 4, R = rnd(s.seed ?? 3);
  const steel = std(s.color || "#5d6152", { roughness: .42 + R() * .15, metalness: .45 }), chrome = metal("#bdbdb8", .3);
  g.add(at(rb(w, h, d, .012, steel), 0, h / 2));
  const dh = (h - .05) / n, op = Array.isArray(s.open) ? s.open : null;   // round 3: "open": [drawer, metres] = a drawer pulled out
  for (let i = 0; i < n; i++) {
    const y = .03 + dh * (i + .5), out = op && op[0] === i ? op[1] : 0;
    const dr = new THREE.Group(); dr.position.z = out; g.add(dr);
    const fr = rb(w - .03, dh - .018, .02, .006, steel); fr.position.set(0, y, d / 2 + .006); dr.add(fr);
    if (s.dent && i === n - 1) fr.rotation.z = (R() - .5) * .03;                                   // a knocked drawer front
    const hd = rb(.14, .018, .03, .006, chrome); hd.position.set(0, y + dh * .12, d / 2 + .025); dr.add(hd);
    const lab = bx(.08, .035, .004, std(R() < .3 ? "#d8cfa9" : "#e9e2cf", { roughness: .8 })); lab.position.set((R() - .5) * .02, y + dh * .3, d / 2 + .018); dr.add(lab);
    if (out) {                                                       // the open drawer: its box + hanging files sticking up
      const box = bx(w - .05, dh - .05, out + .02, steel); box.position.set(0, y - .01, d / 2 - out / 2); dr.add(box);
      for (let k = 0; k < 7; k++) {
        const f = bx(w - .1, dh * (.55 + R() * .25), .004, std(["#c9b47a", "#d8cca8", "#b89a62", "#e3dccb"][k % 4], { roughness: .9 }));
        f.position.set((R() - .5) * .01, y + dh * .12, d / 2 - .02 - k * (out - .04) / 7); f.rotation.x = (R() - .5) * .2; dr.add(f);
      }
    }
  }
  if (s.topper === "boxes") { const b = rb(.36, .24, .3, .01, std("#a68a62", { roughness: .9 })); b.position.set((R() - .5) * .06, h + .12, 0); b.rotation.y = (R() - .5) * .3; g.add(b); }
  if (s.topper === "papers") for (let k = 0; k < 4; k++) { const p = bx(.22, .004, .3, std("#e9e4d6", { roughness: .9 })); p.position.set((R() - .5) * .05, h + .002 + k * .004, (R() - .5) * .05); p.rotation.y = (R() - .5) * .4; g.add(p); }
  if (s.topper === "lamp") { const l = desklamp({ seed: s.seed, on: false }); l.position.set(0, h, 0); g.add(l); }
  return g;
}
// round 3 hero objects: an ashtray (glass) with stubbed-out butts, a desk lamp (a gooseneck with a warm bulb: "on": true = lit), coffee
// rings on a table top (a stain decal)
function ashtray(s) {
  const g = new THREE.Group(), R = rnd(s.seed ?? 5);
  const glass = new THREE.MeshPhysicalMaterial({ color: "#b8c4c0", roughness: .08, transparent: true, opacity: .55, clearcoat: 1, envMapIntensity: 1.2, depthWrite: false });
  const pts = [[0, 0], [.055, 0], [.06, .004], [.062, .022], [.05, .024], [.044, .01], [0, .01]].map(([r, y]) => new THREE.Vector2(r, y));
  g.add(new THREE.Mesh(new THREE.LatheGeometry(pts, 32), glass));
  const ash = new THREE.Mesh(new THREE.CircleGeometry(.042, 24), std("#5f5a54", { roughness: 1 })); ash.rotation.x = -Math.PI / 2; ash.position.y = .0115; g.add(ash);
  for (let i = 0; i < (s.butts ?? 4); i++) {
    const b = new THREE.Group(), a = R() * Math.PI * 2, r = .012 + R() * .025;
    b.add(at(cyl(.0042, .0042, .03, std("#ece6da", { roughness: .9 }), 10), 0, .015)); b.add(at(cyl(.0044, .0044, .014, std("#c58a4a", { roughness: .8 }), 10), 0, -.004));
    b.position.set(Math.cos(a) * r, .016, Math.sin(a) * r); b.rotation.set(Math.PI / 2 - .25, 0, a + (R() - .5)); g.add(b);
  }
  return g;
}
function desklamp(s) {
  const g = new THREE.Group(), R = rnd(s.seed ?? 2), col = s.color || ["#2b2b2a", "#3b4a3d", "#5a4a32"][Math.floor(R() * 3)];
  const m = std(col, { roughness: .4, metalness: .5 }), mi = std(col, { roughness: .4, metalness: .5, side: THREE.DoubleSide });
  g.add(at(cyl(.07, .08, .025, m, 24), 0, .0125));
  const arm = new THREE.CatmullRomCurve3([[0, .02, 0], [0, .2, -.02], [.05, .36, .02], [.14, .4, .09]].map(p => new THREE.Vector3(...p)));
  g.add(new THREE.Mesh(new THREE.TubeGeometry(arm, 16, .007, 8), m));
  const sh = new THREE.Mesh(new THREE.ConeGeometry(.07, .1, 24, 1, true), mi); sh.position.set(.16, .38, .1); sh.rotation.set(.9, 0, -.4); g.add(sh);
  const bulb = new THREE.Mesh(new THREE.SphereGeometry(.022, 12, 8), new THREE.MeshStandardMaterial({ color: "#fff3d6", emissive: "#ffd79a", emissiveIntensity: s.on ? 4 : .05 }));
  bulb.position.set(.165, .355, .11); g.add(bulb);
  if (s.on) { const L = new THREE.SpotLight("#ffd9a0", s.int ?? 6, 3, .8, .6, 2); L.position.set(.165, .35, .11); L.target.position.set(.2, 0, .2); g.add(L, L.target); }
  return g;
}
function rings(s) {
  const R = rnd(s.seed ?? 9), t = canvasTex(256, 256, (c, W, H) => {
    c.clearRect(0, 0, W, H);
    for (let i = 0; i < 2 + Math.floor(R() * 2); i++) {
      const x = W * (.3 + R() * .4), y = H * (.3 + R() * .4), r = W * (.13 + R() * .03);
      c.strokeStyle = "rgba(70,40,20," + (.25 + R() * .2).toFixed(2) + ")"; c.lineWidth = 3 + R() * 3; c.beginPath(); c.arc(x, y, r, R() * .5, Math.PI * (1.6 + R() * .4)); c.stroke();
    }
  });
  const m = new THREE.Mesh(new THREE.PlaneGeometry(.2, .2), new THREE.MeshStandardMaterial({ map: t, transparent: true, depthWrite: false, roughness: .6, polygonOffset: true, polygonOffsetFactor: -2 }));
  m.rotation.x = -Math.PI / 2; m.position.y = .001; const g = new THREE.Group(); g.add(m); return g;
}
function coatrack(s) {
  const g = new THREE.Group(), wood = std(s.color || "#3a2618", { roughness: .5 }), h = s.h ?? 1.8;
  g.add(at(cyl(.022, .028, h, wood, 12), 0, h / 2));
  for (let i = 0; i < 4; i++) { const a = i / 4 * Math.PI * 2; const f = cyl(.014, .018, .34, wood, 8); f.position.set(Math.cos(a) * .14, .1, Math.sin(a) * .14); f.rotation.set(Math.sin(a) * 1.1, 0, -Math.cos(a) * 1.1); g.add(f);
    const hk = cyl(.008, .01, .16, wood, 8); hk.position.set(Math.cos(a + .4) * .07, h - .1, Math.sin(a + .4) * .07); hk.rotation.set(Math.sin(a + .4) * .9, 0, -Math.cos(a + .4) * .9); g.add(hk); }
  g.add(at(new THREE.Mesh(new THREE.SphereGeometry(.035, 12, 8), wood), 0, h + .01));
  if (s.coat !== false) {                                             // a coat hanging off a hook: a lathed drape, shoulders up
    const pts = [[.0, 0], [.09, .02], [.16, .1], [.19, .4], [.2, .75], [.17, .92], [.08, .99], [.0, 1.0]].map(([r, y]) => new THREE.Vector2(r, y));
    const coat = new THREE.Mesh(new THREE.LatheGeometry(pts, 20), std(s.coatColor || "#4a4136", { roughness: .9 }));
    coat.scale.set(.85, 1.0, .55); coat.position.set(.12, h - 1.1, .02); coat.rotation.z = .08; g.add(coat);
  }
  if (s.hat !== false) {                                              // a fedora on the top hook
    const hp = [[0, .12], [.06, .118], [.085, .1], [.09, .04], [.095, .025], [.16, .02], [.17, .012], [.165, .0], [0, 0]].map(([r, y]) => new THREE.Vector2(r, y));
    const hat = new THREE.Mesh(new THREE.LatheGeometry(hp.reverse(), 24), std(s.hatColor || "#2c2a27", { roughness: .85, side: THREE.DoubleSide }));
    hat.position.set(-.08, h - .06, .0); hat.rotation.z = .35; g.add(hat);
  }
  return g;
}
function bin(s) {
  const g = new THREE.Group(), m = std(s.color || "#4b4f47", { roughness: .5, metalness: .4, side: THREE.DoubleSide }), R = rnd(s.seed ?? 3);
  g.add(at(cyl(.15, .12, .34, m, 24, true), 0, .17)); const b = new THREE.Mesh(new THREE.CircleGeometry(.12, 24), m); b.rotation.x = -Math.PI / 2; b.position.y = .004; g.add(b);
  g.add(at(new THREE.Mesh(new THREE.TorusGeometry(.15, .006, 6, 32), m).rotateX(Math.PI / 2), 0, .34));
  const pap = std("#e9e3d2", { roughness: .9, flatShading: true });
  for (let i = 0; i < (s.n ?? 6); i++) { const c = new THREE.Mesh(new THREE.IcosahedronGeometry(.04 + R() * .025, 0), pap); c.position.set((R() - .5) * .12, .26 + R() * .08, (R() - .5) * .12); c.rotation.set(R() * 3, R() * 3, R() * 3); g.add(c); }
  return g;
}
function poster(s) {
  const g = new THREE.Group(), w = s.w ?? .6, h = s.h ?? .85, R = rnd(s.seed ?? 7), style = s.style || "travel";
  const tex = canvasTex(512, Math.round(512 * h / w), (c, W, H) => {
    if (style === "travel") {                                       // a generic regional travel print: sky, mountains, trees, a title
      const sky = c.createLinearGradient(0, 0, 0, H * .6); sky.addColorStop(0, s.c1 || "#e8c27a"); sky.addColorStop(1, s.c2 || "#d9875a"); c.fillStyle = sky; c.fillRect(0, 0, W, H);
      c.fillStyle = "#f3e6c4"; c.beginPath(); c.arc(W * .7, H * .25, W * .1, 0, 7); c.fill();
      for (const [col, y0, amp] of [["#6c7a8a", .45, .18], ["#3e5266", .55, .12], ["#24343a", .66, .08]]) { c.fillStyle = col; c.beginPath(); c.moveTo(0, H);
        for (let x = 0; x <= W; x += W / 8) c.lineTo(x, H * (y0 - amp * Math.abs(Math.sin(x / W * 5 + R() * 2)))); c.lineTo(W, H); c.fill(); }
      c.fillStyle = "#18262a"; for (let i = 0; i < 14; i++) { const x = R() * W, hh = H * (.08 + R() * .1); c.beginPath(); c.moveTo(x, H * .82 - hh); c.lineTo(x - hh * .3, H * .82); c.lineTo(x + hh * .3, H * .82); c.fill(); }
      c.fillStyle = "#18262a"; c.fillRect(0, H * .82, W, H * .18);
      c.fillStyle = "#f1e5c8"; c.font = `800 ${W * .085}px 'Inter Tight ExtraBold'`; c.textAlign = "center"; c.fillText(s.text || "THE NORTHWEST", W / 2, H * .9);
      c.font = `${W * .04}px 'Inter Tight'`; c.fillText(s.sub || "FLY THE JET AGE", W / 2, H * .95);
    } else if (style === "map") {                                   // a pinned regional map: coast, rivers, roads, a grid
      c.fillStyle = "#e4dcc2"; c.fillRect(0, 0, W, H); c.fillStyle = "#b7cdd3"; c.beginPath(); c.moveTo(0, 0); for (let y = 0; y <= H; y += 20) c.lineTo(W * (.18 + .06 * Math.sin(y * .05 + R())), y); c.lineTo(0, H); c.fill();
      c.strokeStyle = "rgba(60,90,120,.7)"; c.lineWidth = 3; for (let k = 0; k < 3; k++) { c.beginPath(); let x = W * .2, y = R() * H; c.moveTo(x, y); for (let i = 0; i < 10; i++) { x += W * .08; y += (R() - .5) * 60; c.lineTo(x, y); } c.stroke(); }
      c.strokeStyle = "rgba(150,50,40,.6)"; c.lineWidth = 2; for (let k = 0; k < 4; k++) { c.beginPath(); c.moveTo(R() * W, 0); c.lineTo(R() * W, H); c.stroke(); }
      c.strokeStyle = "rgba(0,0,0,.08)"; for (let x = 0; x < W; x += W / 8) { c.beginPath(); c.moveTo(x, 0); c.lineTo(x, H); c.stroke(); } for (let y = 0; y < H; y += W / 8) { c.beginPath(); c.moveTo(0, y); c.lineTo(W, y); c.stroke(); }
      c.fillStyle = "#c0392b"; for (let i = 0; i < 5; i++) { c.beginPath(); c.arc(W * (.3 + R() * .6), H * (.1 + R() * .8), 7, 0, 7); c.fill(); }
      c.fillStyle = "#2a2a2a"; c.font = `600 ${W * .05}px 'Inter Tight SemiBold'`; c.fillText(s.text || "DISTRICT 4", W * .55, H * .07);
    } else if (style === "chart") {                                 // a wall chart: bars / lines
      c.fillStyle = "#ece6d4"; c.fillRect(0, 0, W, H); c.strokeStyle = "#555"; c.lineWidth = 2; c.strokeRect(W * .1, H * .15, W * .8, H * .7);
      for (let i = 0; i < 9; i++) { const bh = H * (.1 + R() * .55); c.fillStyle = i % 3 ? "#5d6e7e" : "#a8463a"; c.fillRect(W * (.14 + i * .085), H * .85 - bh, W * .06, bh); }
      c.fillStyle = "#222"; c.font = `600 ${W * .055}px 'Inter Tight SemiBold'`; c.fillText(s.text || "CASES BY MONTH", W * .1, H * .1);
    } else {                                                        // notice / safety: a typed bulletin with a bold header
      c.fillStyle = "#efe9d8"; c.fillRect(0, 0, W, H); c.fillStyle = style === "safety" ? "#b8382c" : "#1f2b3a"; c.fillRect(0, 0, W, H * .16);
      c.fillStyle = "#f2ecdc"; c.font = `800 ${W * .09}px 'Inter Tight ExtraBold'`; c.textAlign = "center"; c.fillText(s.text || (style === "safety" ? "SAFETY FIRST" : "NOTICE"), W / 2, H * .11);
      c.textAlign = "left"; let y = H * .25; while (y < H * .9) { c.fillStyle = "rgba(40,35,30,.3)"; c.fillRect(W * .1, y, W * (.6 + R() * .25), H * .015); y += H * .035; }
    }
  });
  const frame = std(s.frame || "#1c1a17", { roughness: .4, metalness: .2 });
  g.add(at(bx(w + .04, h + .04, .025, frame), 0, 0, .012));
  const face = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshPhysicalMaterial({ map: tex, roughness: .5, clearcoat: s.glass === false ? 0 : .6, clearcoatRoughness: .1 }));
  face.position.z = .026; g.add(face);
  return g;
}
function wallsign(s) {
  const g = new THREE.Group(), w = s.w ?? .9, h = s.h ?? .22;
  const t = canvasTex(1024, Math.round(1024 * h / w), (c, W, H) => { c.fillStyle = s.bg || "#1b2228"; c.fillRect(0, 0, W, H); c.fillStyle = s.fg || "#efe6cf";
    c.font = `600 ${H * .5}px 'Inter Tight SemiBold'`; c.textBaseline = "middle"; const tx = s.text || "GATES 1-12";
    const arrow = s.arrow; c.textAlign = arrow === "left" ? "left" : arrow === "right" ? "right" : "center";
    c.fillText(tx, arrow === "left" ? H * 1.1 : arrow === "right" ? W - H * 1.1 : W / 2, H * .54);
    if (arrow) { c.save(); c.translate(arrow === "left" ? H * .55 : W - H * .55, H / 2); if (arrow === "left") c.scale(-1, 1); c.beginPath(); c.moveTo(-H * .28, -H * .08); c.lineTo(H * .05, -H * .08); c.lineTo(H * .05, -H * .22); c.lineTo(H * .32, 0); c.lineTo(H * .05, H * .22); c.lineTo(H * .05, H * .08); c.lineTo(-H * .28, H * .08); c.fill(); c.restore(); } });
  const m = new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: "#ffffff", emissiveIntensity: s.lit ? .9 : .05, roughness: .5 });
  g.add(new THREE.Mesh(new THREE.BoxGeometry(w, h, .03), [std("#111"), std("#111"), std("#111"), std("#111"), m, std("#111")])); return g;
}
function corkboard(s) {
  const g = new THREE.Group(), w = s.w ?? 1.0, h = s.h ?? .7, R = rnd(s.seed ?? 9);
  const cork = canvasTex(512, Math.round(512 * h / w), (c, W, H) => { c.fillStyle = "#a8835a"; c.fillRect(0, 0, W, H); for (let i = 0; i < W * H / 6; i++) { c.fillStyle = `rgba(${R() < .5 ? "70,45,20" : "200,160,110"},${R() * .25})`; c.fillRect(R() * W, R() * H, 2, 2); } });
  g.add(at(bx(w + .05, h + .05, .02, std("#3a2a1c", { roughness: .5 })), 0, 0, .01));
  const face = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: cork, roughness: .95 })); face.position.z = .021; g.add(face);
  const notes = ["#efe9d8", "#f1e27a", "#efe9d8", "#e9c9a8", "#ffffff", "#cfe0e8"];
  for (let i = 0; i < (s.n ?? 9); i++) { const nw = .1 + R() * .12, nh = .08 + R() * .14, x = (R() - .5) * (w - nw), y = (R() - .5) * (h - nh);
    const p = new THREE.Mesh(new THREE.PlaneGeometry(nw, nh), new THREE.MeshStandardMaterial({ map: R() < .6 ? pageTex(i % 9) : null, color: notes[i % notes.length], roughness: .85 }));
    p.position.set(x, y, .023 + i * .0005); p.rotation.z = (R() - .5) * .2; g.add(p);
    const pin = new THREE.Mesh(new THREE.SphereGeometry(.008, 8, 6), std(R() < .5 ? "#b8302a" : "#2b5a8a", { roughness: .3 })); pin.position.set(x, y + nh * .4, .03); g.add(pin); }
  return g;
}
function boxes(s) {
  const g = new THREE.Group(), R = rnd(s.seed ?? 4), n = s.n ?? 3;
  const lab = canvasTex(256, 128, (c, W, H) => { c.fillStyle = "#efe8d6"; c.fillRect(0, 0, W, H); c.strokeStyle = "#555"; c.lineWidth = 3; c.strokeRect(4, 4, W - 8, H - 8); c.fillStyle = "rgba(30,30,30,.7)"; c.fillRect(20, 30, W * .6, 14); c.fillRect(20, 62, W * .4, 10); });
  let y = 0;
  for (let i = 0; i < n; i++) { const w = .4 + R() * .06, h = .26, d = .31, col = ["#b49a72", "#a8906a", "#c3a983"][i % 3];
    const b = bx(w, h, d, std(col, { roughness: .9 })); b.position.set((R() - .5) * .05, y + h / 2, (R() - .5) * .04); b.rotation.y = (R() - .5) * .15; g.add(b);
    const lid = bx(w + .012, .05, d + .012, std("#a68c64", { roughness: .9 })); lid.position.set(b.position.x, y + h - .02, b.position.z); lid.rotation.y = b.rotation.y; g.add(lid);
    const l = new THREE.Mesh(new THREE.PlaneGeometry(.16, .08), new THREE.MeshStandardMaterial({ map: lab, roughness: .8 })); l.position.set(0, h * .45, d / 2 + .002); b.add(l); y += h + .002;
    if (R() < .3 && i < n - 1) break; }
  return g;
}
function board(s) {                                                   // a flip departure board: generic rows, amber letters
  const g = new THREE.Group(), w = s.w ?? 2.6, h = s.h ?? 1.1;
  const rows = s.rows || [["305", "SEATTLE", "2:50", "12", "BOARDING"], ["118", "SPOKANE", "3:15", "7", "ON TIME"], ["442", "BOISE", "3:40", "9", "ON TIME"], ["27", "SAN FRANCISCO", "4:05", "4", "DELAYED"],
    ["590", "RENO", "4:30", "11", "ON TIME"], ["74", "LOS ANGELES", "5:10", "2", "ON TIME"], ["213", "ANCHORAGE", "6:00", "15", "CANCELLED"]];
  const t = canvasTex(1536, Math.round(1536 * h / w), (c, W, H) => { c.fillStyle = "#0e0f10"; c.fillRect(0, 0, W, H);
    c.fillStyle = "#d8d2c0"; c.font = `600 ${H * .065}px 'Inter Tight SemiBold'`; c.fillText(s.title || "DEPARTURES", W * .03, H * .1);
    const cx = [.03, .14, .5, .64, .74]; c.font = `${H * .04}px 'JetBrains Mono'`; c.fillStyle = "#8c877a"; ["FLIGHT", "TO", "TIME", "GATE", "REMARKS"].forEach((x, i) => c.fillText(x, W * cx[i], H * .19));
    rows.forEach((r, j) => { const y = H * (.23 + j * .105);
      r.forEach((txt, i) => { const len = [4, 14, 5, 3, 10][i]; for (let k = 0; k < len; k++) { const cxk = W * cx[i] + k * H * .056; c.fillStyle = "#1c1d1f"; c.fillRect(cxk, y, H * .05, H * .085); c.fillStyle = "#000"; c.fillRect(cxk, y + H * .041, H * .05, H * .003); }
        c.fillStyle = i === 4 && /DELAY|CANCEL/.test(txt) ? "#e8a33a" : "#efe2a6"; c.font = `${H * .07}px 'JetBrains Mono'`; [...String(txt)].forEach((ch, k) => c.fillText(ch, W * cx[i] + k * H * .056 + H * .006, y + H * .068)); }); }); });
  const face = new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: "#ffffff", emissiveIntensity: s.glow ?? .7, roughness: .45 });
  g.add(new THREE.Mesh(new THREE.BoxGeometry(w, h, .12), [std("#151515"), std("#151515"), std("#151515"), std("#151515"), face, std("#151515")]));
  g.add(at(bx(w + .06, .04, .14, std("#2a2a2a", { metalness: .5, roughness: .4 })), 0, h / 2 + .02, 0));
  return g;
}
function suitcase(s) {
  const g = new THREE.Group(), w = s.w ?? .62, h = s.h ?? .44, d = s.d ?? .2, m = std(s.color || "#5a3b2a", { roughness: .55 }), chrome = metal("#bdbdb8", .3);
  g.add(at(rb(w, h, d, .03, m), 0, h / 2)); g.add(at(rb(w + .004, .02, d + .004, .008, std("#2a2420")), 0, h * .55));
  const hd = new THREE.Mesh(new THREE.TorusGeometry(.05, .01, 8, 20, Math.PI), std("#2a1d14", { roughness: .5 })); hd.position.set(0, h + .002, 0); g.add(hd);
  for (const x of [-w * .32, w * .32]) g.add(at(bx(.03, .022, .012, chrome), x, h * .58, d / 2 + .004));
  return g;
}
function clock(s) {
  const g = new THREE.Group(), r = s.r ?? .17;
  const t = canvasTex(512, 512, (c, W, H) => { c.fillStyle = "#efeadb"; c.beginPath(); c.arc(W / 2, H / 2, W / 2, 0, 7); c.fill(); c.translate(W / 2, H / 2);
    c.strokeStyle = "#1d1d1d"; for (let i = 0; i < 60; i++) { c.lineWidth = i % 5 ? 3 : 9; const a = i / 60 * Math.PI * 2, r0 = W * (i % 5 ? .44 : .4); c.beginPath(); c.moveTo(Math.sin(a) * r0, -Math.cos(a) * r0); c.lineTo(Math.sin(a) * W * .47, -Math.cos(a) * W * .47); c.stroke(); }
    const hh = (s.time ?? 9.25) % 12, mm = (hh % 1) * 60;
    c.lineCap = "round"; c.lineWidth = 16; c.beginPath(); c.moveTo(0, 0); c.lineTo(Math.sin(hh / 12 * 6.283) * W * .25, -Math.cos(hh / 12 * 6.283) * W * .25); c.stroke();
    c.lineWidth = 10; c.beginPath(); c.moveTo(0, 0); c.lineTo(Math.sin(mm / 60 * 6.283) * W * .38, -Math.cos(mm / 60 * 6.283) * W * .38); c.stroke(); });
  const rim = cyl(r + .015, r + .015, .045, std(s.rim || "#1b1b1b", { roughness: .35, metalness: .3 }), 40); rim.rotation.x = Math.PI / 2; g.add(rim);
  const face = new THREE.Mesh(new THREE.CircleGeometry(r, 40), new THREE.MeshPhysicalMaterial({ map: t, roughness: .4, clearcoat: .8 })); face.position.z = .024; g.add(face);
  return g;
}
function calendar(s) {
  const g = new THREE.Group(), w = s.w ?? .32, h = s.h ?? .46;
  const t = canvasTex(320, 460, (c, W, H) => { c.fillStyle = "#f1ece0"; c.fillRect(0, 0, W, H); c.fillStyle = "#3c4e5c"; c.fillRect(0, 0, W, H * .42);
    c.fillStyle = "#e8dfc6"; c.fillRect(W * .08, H * .05, W * .84, H * .32); c.fillStyle = "#6c7a6a"; c.beginPath(); c.moveTo(W * .08, H * .37); c.lineTo(W * .4, H * .15); c.lineTo(W * .65, H * .3); c.lineTo(W * .92, H * .2); c.lineTo(W * .92, H * .37); c.fill();
    c.fillStyle = "#222"; c.font = "600 26px 'Inter Tight SemiBold'"; c.textAlign = "center"; c.fillText(s.month || "NOVEMBER", W / 2, H * .5);
    c.font = "15px 'JetBrains Mono'"; for (let d = 0; d < 35; d++) { const x = W * (.1 + (d % 7) * .13), y = H * (.58 + Math.floor(d / 7) * .08); const n = d - 0; if (n >= 0 && n < 30) c.fillText(String(n + 1), x + 8, y); }
    if (s.mark) { c.strokeStyle = "#b8302a"; c.lineWidth = 3; const d = s.mark - 1, x = W * (.1 + (d % 7) * .13) + 8, y = H * (.58 + Math.floor(d / 7) * .08) - 5; c.beginPath(); c.arc(x, y, 13, 0, 7); c.stroke(); } });
  const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: t, roughness: .8 })); p.position.z = .004; g.add(p);
  return g;
}
function stanchion(s) {
  const g = new THREE.Group(), n = s.n ?? 3, gap = s.gap ?? 1.4, chrome = metal("#c9c6bc", .25), rope = std(s.rope || "#7a1f1f", { roughness: .6 });
  const pts = [];
  for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * gap; g.add(at(cyl(.022, .022, .95, chrome, 12), x, .475)); g.add(at(cyl(.14, .16, .03, chrome, 20), x, .015)); g.add(at(new THREE.Mesh(new THREE.SphereGeometry(.035, 12, 8), chrome), x, .97)); pts.push(x); }
  for (let i = 0; i < n - 1; i++) { const a = new THREE.Vector3(pts[i], .9, 0), b = new THREE.Vector3(pts[i + 1], .9, 0), m = a.clone().lerp(b, .5); m.y -= .16;
    g.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(a, m, b), 16, .016, 8), rope)); }
  return g;
}

export const CLUTTER = { cup, papers, folders, tray, pencup, typewriter, bookcase, cabinet, coatrack, bin, poster, wallsign, corkboard, boxes, board, suitcase, clock, calendar, stanchion,
  ashtray, desklamp, rings };
