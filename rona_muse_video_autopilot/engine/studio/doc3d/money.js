// doc3d money props (CASE FILE kit): hero props that read as cloth and paper, not clay. Every pixel is drawn here in code, on Poly
// Haven CC0 textures (studio/doc3d/assets.py fetches them once per PC).
//  moneybag: a canvas bank bag - real fabric (Poly Haven "rough_linen" weave, dyed with "color") + a stencilled generic "BANK" mark,
//            gathered pleats into a cinched neck, a twisted cord with a knot and two frayed tails, a ruffled crown, a sagging body,
//            cavity shading baked into vertex colours; new bundles showing at its mouth
//            keys: color, tex (a Poly Haven texture id), tiles [u, v], text "BANK" | ["BANK", "No. 4"] | false, sub, textSize, ink,
//                  cord (colour), size, lean, pleats, seed, full (false = no notes at the mouth), peek (bundles shown), aged
//  cash:     banknote bundles drawn as STACKS of notes - an invented green note (guilloche border, rosettes, numeral, made-up serial;
//            never a real currency design), stack edges of single sheets, ends that fan, a paper band that pinches the middle, curled
//            loose notes; "aged": 0..1 = stained, darker, frayed (bills found years later)
//            keys: rows, cols, layers, pile, loose, notes (single curled notes), thick, value, word, series, serial, serial2, band,
//                  bandColor, aged, seed
// (from the research prototype research/doc3d/r_sets/engine/r_props.js)
import * as THREE from "three";

function rnd(seed) { let a = (seed >>> 0) || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const sm = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
function vnoise(seed) {                                           // smooth 1D periodic noise on [0, 1) (n cells)
  const R = rnd(seed), n = 16, v = Array.from({ length: n }, () => R() * 2 - 1);
  return (u, cells = n) => { const x = (((u % 1) + 1) % 1) * cells, i = Math.floor(x), f = x - i, a = v[i % n], b = v[(i + 1) % cells % n], k = f * f * (3 - 2 * f); return a + (b - a) * k; };
}
function canvas(w, h, draw) { const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h); return c; }
function tex(c, srgb = true, rep = [1, 1]) { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep); return t; }
const IMG = new Map();
function img(url) { if (!IMG.has(url)) IMG.set(url, new Promise(ok => { const i = new Image(); i.onload = () => ok(i); i.onerror = () => ok(null); i.src = url; })); return IMG.get(url); }

// ------------------------------------------------------------------ the canvas bank bag
export const BAG_COLOR = "#958c6c";                               // undyed canvas (old docs that name no colour get this)
function finite(g) {                                              // one NaN vertex makes bloom paint black boxes: never let one through
  for (const k of ["position", "normal"]) { const a = g.attributes[k]?.array; if (!a) continue; for (let i = 0; i < a.length; i++) if (!Number.isFinite(a[i])) a[i] = 0; }
  return g;
}
// a 2:1 canvas texture around the lathe (u = around, v = up): the weave photo tiled `tiles` times, tinted, grime low down and in
// the pleats' direction, a side seam, the stencil mark once at u = .5 (the bag's +z face)
async function bagMaps(s) {
  const W = 2048, H = 1024, id = typeof s.tex === "string" ? s.tex : (s.tex?.tex || s.tex?.id || "rough_linen"), tiles = s.tiles ?? [7, 3.5];
  const [dImg, nImg] = await Promise.all([img(`assets/tex/${id}/diff.jpg`), img(`assets/tex/${id}/nor.jpg`)]);
  const R = rnd(s.seed ?? 4), col = new THREE.Color(s.color || BAG_COLOR);
  const diff = canvas(W, H, (g) => {
    g.fillStyle = "#" + col.getHexString(); g.fillRect(0, 0, W, H);
    if (dImg) {                                                    // the weave photo in grey (its own dye removed), normalised, multiplied over the dye colour
      const m = canvas(16, 16, (q) => { q.filter = "grayscale(1)"; q.drawImage(dImg, 0, 0, 16, 16); }), px = m.getContext("2d").getImageData(0, 0, 16, 16).data;
      let avg = 0; for (let i = 0; i < px.length; i += 4) avg += px[i]; avg /= px.length / 4 * 255;
      g.fillStyle = "#" + col.clone().multiplyScalar(Math.min(1.8, 1 / Math.max(.3, avg))).getHexString(); g.fillRect(0, 0, W, H);
      g.globalCompositeOperation = "multiply"; g.filter = "grayscale(1)"; const tw = W / tiles[0], th = H / tiles[1];
      for (let x = 0; x < tiles[0]; x++) for (let y = 0; y < tiles[1]; y++) g.drawImage(dImg, x * tw, y * th, tw + 1, th + 1);
      g.filter = "none"; g.globalCompositeOperation = "source-over";
    } else { for (let y = 0; y < H; y += 3) { g.fillStyle = `rgba(40,35,20,${.06 + R() * .08})`; g.fillRect(0, y, W, 1); } for (let x = 0; x < W; x += 3) { g.fillStyle = `rgba(255,250,230,${R() * .06})`; g.fillRect(x, 0, 1, H); } }
    // grime: darker towards the bottom (handled on floors) and in long streaks running up into the neck
    const gr = g.createLinearGradient(0, H, 0, 0); gr.addColorStop(0, "rgba(30,24,14,.55)"); gr.addColorStop(.18, "rgba(30,24,14,.12)"); gr.addColorStop(.6, "rgba(30,24,14,0)"); gr.addColorStop(1, "rgba(20,16,10,.25)");
    g.fillStyle = gr; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 70; i++) { const x = R() * W, y = H * (.1 + R() * .8), r = 20 + R() * 120; const rg = g.createRadialGradient(x, y, 0, x, y, r); rg.addColorStop(0, `rgba(45,35,20,${.05 + R() * .12})`); rg.addColorStop(1, "rgba(45,35,20,0)"); g.fillStyle = rg; g.fillRect(x - r, y - r, r * 2, r * 2); }
    // the side seam (u = 0 / 1 = the back) + its stitches; a hem near the bottom
    g.fillStyle = "rgba(25,20,12,.45)"; g.fillRect(0, 0, 10, H); g.fillRect(W - 10, 0, 10, H);
    g.fillStyle = "rgba(220,210,180,.35)"; for (let y = 6; y < H; y += 16) { g.fillRect(16, y, 3, 9); g.fillRect(W - 19, y, 3, 9); }
    g.fillStyle = "rgba(25,20,12,.3)"; g.fillRect(0, H * .9, W, 6); g.fillStyle = "rgba(220,210,180,.3)"; for (let x = 4; x < W; x += 18) g.fillRect(x, H * .9 + 10, 9, 3);
    // the stencil mark: letters with stencil bridges, sprayed (soft edge), the weave showing through
    if (s.text !== false) {
      const lines = Array.isArray(s.text) ? s.text : [s.text || "BANK", s.sub ?? "No. 4"];
      g.save(); g.translate(W * .5, H * .54); g.rotate(-.015);
      g.globalCompositeOperation = "multiply"; g.fillStyle = s.ink || "#2a2c33"; g.textAlign = "center"; g.textBaseline = "middle";
      g.filter = "blur(1.2px)";
      const big = s.textSize ?? 170; g.font = `800 ${big}px 'Inter Tight ExtraBold'`;
      if ("letterSpacing" in g) g.letterSpacing = "18px";
      g.globalAlpha = .82; g.fillText(lines[0], 0, 0);
      if (lines[1]) { g.font = `800 ${big * .42}px 'Inter Tight ExtraBold'`; g.fillText(lines[1], 0, big * .82); }
      g.filter = "none"; g.globalCompositeOperation = "source-over"; g.globalAlpha = 1;
      const tw = g.measureText(lines[0]).width;                      // stencil bridges: thin canvas-coloured gaps through the letters
      g.font = `800 ${big}px 'Inter Tight ExtraBold'`; const w0 = g.measureText(lines[0]).width;
      g.fillStyle = "#" + col.clone().multiplyScalar(.92).getHexString(); g.globalAlpha = .9;
      for (let i = 0; i < lines[0].length; i++) { const x = -w0 / 2 + (i + .5) * w0 / lines[0].length; g.fillRect(x - 3, -big * .5, 6, big * .32); g.fillRect(x - 3, big * .12, 6, big * .2); }
      g.globalAlpha = .18; for (let i = 0; i < 50; i++) { g.fillStyle = "rgba(40,42,50,1)"; g.fillRect((R() - .5) * w0 * 1.3, (R() - .5) * big * 1.6, 1.5, 1.5); }   // overspray
      g.restore(); void tw;
    }
  });
  const nor = nImg ? canvas(W, H, (g) => { const tw = W / tiles[0], th = H / tiles[1]; for (let x = 0; x < tiles[0]; x++) for (let y = 0; y < tiles[1]; y++) g.drawImage(nImg, x * tw, y * th, tw + 1, th + 1); }) : null;
  return { map: tex(diff), normalMap: nor ? tex(nor, false) : null };
}
function bagGeometry(s) {
  const k = s.size ?? 1, H = .44 * k, NA = 128, NV = 96, R = rnd(s.seed ?? 4), nA = vnoise((s.seed ?? 4) + 1), nB = vnoise((s.seed ?? 4) + 7), nC = vnoise((s.seed ?? 4) + 13);
  // the radius along the height: a full sack, pinched at the cord (v ~ .8), a flared ruffle above
  const C = [[0, .02], [.03, .1], [.1, .15], [.3, .174], [.5, .166], [.64, .136], [.74, .088], [.8, .047], [.84, .052], [.9, .086], [.95, .108], [1, .118]];
  const rad = v => { let j = 0; while (j < C.length - 2 && C[j + 1][0] < v) j++; const [a0, r0] = C[j], [a1, r1] = C[j + 1], u = sm(0, 1, (v - a0) / (a1 - a0)); return (r0 + (r1 - r0) * u) * k; };
  const nP = s.pleats ?? 11, ph = Array.from({ length: nP }, () => R() * .6);
  const pos = [], uv = [], col = [], idx = [];
  for (let j = 0; j <= NV; j++) {
    const v = j / NV;
    for (let i = 0; i <= NA; i++) {
      const u = i / NA, a = Math.PI + u * Math.PI * 2;
      // pleats: gathered fabric - rounded ridges, sharp valleys; strongest at the cord, fading into the body and flaring in the crown
      const fr = x => ((x % 1) + 1) % 1, np = v < .8 ? Math.round(nP * .55) : nP, pk = fr(u * np + ph[Math.floor(u * np) % nP] + .3 * nA(v * .6 + u, 8));   // fr: never negative (pow of a negative = NaN = black bloom blocks)
      const pk2 = fr(u * nP + ph[Math.floor(u * nP) % nP] + .25 * nA(v * .6 + u + .3, 8)), mixP = sm(.68, .8, v);
      const ridge = (Math.pow(Math.max(0, Math.sin(pk * Math.PI)), .55) - .62) * (1 - mixP) + (Math.pow(Math.max(0, Math.sin(pk2 * Math.PI)), .55) - .62) * mixP;
      const gather = sm(.6, .79, v) * (1 - sm(.8, .86, v) * .55) * (.6 + .4 * nC(u * 2 + .2, 8)) + sm(.86, 1, v) * 1.3;
      let r = rad(v) * (1 + .26 * gather * ridge);
      r *= 1 + .045 * nB(u + v * .3, 6) * sm(.05, .4, v) * (1 - sm(.7, .8, v)) + .02 * nC(u * 3 + v, 16);         // soft body dents
      let y = v * H;
      if (v > .86) y += .014 * k * nA(u * 2.1, 12) * sm(.86, 1, v) - .03 * k * sm(.94, 1, v);                   // a ragged top edge rolling over
      if (v < .08) y = y * (.25 + v / .08 * .75);                                                                    // the bottom sits flat
      let x = Math.sin(a) * r, z = Math.cos(a) * r;
      const slump = sm(0, .55, v) * (1 - sm(.55, .8, v));                                                           // the weight sags forward / sideways
      x += (s.lean ?? .018) * k * slump; z += .012 * k * slump; y *= 1 - .06 * (1 - v);
      pos.push(x, y, z); uv.push(u, v);
      const cav = Math.max(0, -ridge) * gather;                                                                      // pleat valleys + under the cord = darker
      const ao = (1 - .55 * Math.min(1, cav * 1.5)) * (1 - .35 * Math.exp(-Math.pow((v - .8) / .035, 2))) * (.72 + .28 * sm(0, .12, v));
      col.push(ao, ao, ao);
    }
  }
  for (let j = 0; j < NV; j++) for (let i = 0; i < NA; i++) { const p = j * (NA + 1) + i, q = p + NA + 1; idx.push(p, q, p + 1, p + 1, q, q + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3)); g.setIndex(idx); g.computeVertexNormals(); finite(g);
  // the bottom disc (flat, darker) closing the lathe
  return { g, H, neckY: .8 * H * (1 - .06 * .2), neckR: rad(.8) };
}
function ropeTex() {
  const c = canvas(256, 64, (g, W, H) => { g.fillStyle = "#8a7b5c"; g.fillRect(0, 0, W, H);
    for (let i = -4; i < 12; i++) { const gr = g.createLinearGradient(i * 32, 0, i * 32 + 40, H); gr.addColorStop(0, "#4b3f2b"); gr.addColorStop(.5, "#b3a27c"); gr.addColorStop(1, "#4b3f2b");
      g.save(); g.transform(1, 0, -.7, 1, 0, 0); g.fillStyle = gr; g.fillRect(i * 32, 0, 30, H); g.restore(); } });
  return tex(c, true, [24, 1]);
}
function ropeNor() {                                               // the twist's grooves as a normal map (each strand a rounded ridge)
  const c = canvas(256, 64, (g, W, H) => { g.fillStyle = "rgb(128,128,255)"; g.fillRect(0, 0, W, H);
    for (let i = -4; i < 12; i++) { const gr = g.createLinearGradient(i * 32, 0, i * 32 + 40, H); gr.addColorStop(0, "rgb(60,128,200)"); gr.addColorStop(.5, "rgb(128,128,255)"); gr.addColorStop(1, "rgb(196,128,200)");
      g.save(); g.transform(1, 0, -.7, 1, 0, 0); g.fillStyle = gr; g.fillRect(i * 32, 0, 30, H); g.restore(); }
    const R = rnd(17); for (let i = 0; i < 1400; i++) { g.fillStyle = `rgba(${100 + R() * 56 | 0},${100 + R() * 56 | 0},255,.35)`; g.fillRect(R() * W, R() * H, 3, 1); } });
  return tex(c, false, [24, 1]);
}
export async function moneybag(s, ctx) {
  const k = s.size ?? 1, grp = new THREE.Group(), B = bagGeometry(s), maps = await bagMaps(s);
  const cloth = new THREE.MeshPhysicalMaterial({ map: maps.map, normalMap: maps.normalMap, normalScale: new THREE.Vector2(.9, .9), vertexColors: true, roughness: .93,
    sheen: .35, sheenRoughness: .85, sheenColor: new THREE.Color("#d9cfae"), side: THREE.DoubleSide, envMapIntensity: .35 });
  const bag = new THREE.Mesh(B.g, cloth); bag.castShadow = bag.receiveShadow = true; grp.add(bag);
  const bot = new THREE.Mesh(new THREE.CircleGeometry(.03 * k, 24).rotateX(Math.PI / 2), cloth); bot.position.y = .001; grp.add(bot);
  // the cord: a twisted rope round the neck (pressed into the pleats), a knot, two tails with frayed ends
  const ropeM = new THREE.MeshPhysicalMaterial({ map: ropeTex(), normalMap: ropeNor(), normalScale: new THREE.Vector2(1.4, 1.4), color: s.cord || "#d2c4a0", roughness: 1,   // fibre, not
    sheen: .7, sheenRoughness: .9, sheenColor: new THREE.Color("#8a7a58"), specularIntensity: .25, envMapIntensity: .12 }), R = rnd((s.seed ?? 4) + 3), cr = .011 * k;   // glossy clay
  const ring = []; for (let i = 0; i <= 64; i++) { const a = i / 64 * Math.PI * 2, r = B.neckR + cr * .6 + .002 * k * Math.sin(a * 11); ring.push(new THREE.Vector3(Math.sin(a) * r + (s.lean ?? .018) * k * .1, B.neckY + .004 * k * Math.sin(a * 3 + 1), Math.cos(a) * r)); }
  const rope = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(ring, true), 128, cr, 10, true), ropeM); rope.castShadow = true; grp.add(rope);
  const kx = Math.sin(.35) * (B.neckR + cr), kz = Math.cos(.35) * (B.neckR + cr);
  const knot = new THREE.Mesh(new THREE.SphereGeometry(cr * 1.9, 16, 12), ropeM); knot.scale.set(1.2, .9, 1); knot.position.set(kx, B.neckY - .002, kz); grp.add(knot);
  for (const [dx, len, sw] of [[-.012, .11, .02], [.01, .085, -.015]]) {
    const pts = [[kx, B.neckY - .004 * k, kz], [kx + dx * k + sw * .4 * k, B.neckY - .03 * k, kz + .03 * k], [kx + dx * k + sw * k, B.neckY - len * .6 * k, kz + .048 * k], [kx + dx * 1.5 * k + sw * 1.3 * k, B.neckY - len * k, kz + .052 * k + R() * .01 * k]].map(p => new THREE.Vector3(...p));
    const curve = new THREE.CatmullRomCurve3(pts), t = new THREE.Mesh(new THREE.TubeGeometry(curve, 30, cr * .85, 8), ropeM); t.castShadow = true; grp.add(t);
    const end = curve.getPoint(1), fray = new THREE.Mesh(new THREE.ConeGeometry(cr * 1.4, .016 * k, 10, 1, true), new THREE.MeshStandardMaterial({ color: "#b8aa86", roughness: 1, side: THREE.DoubleSide }));
    fray.position.copy(end).add(new THREE.Vector3(0, -.006 * k, 0)); fray.rotation.x = Math.PI; grp.add(fray);
  }
  // the contents showing in the mouth (new bundles), set into the crown
  if (s.full !== false) for (let i = 0; i < (s.peek ?? 3); i++) {
    const b = bundle({ seed: (s.seed ?? 4) * 7 + i, aged: s.aged, value: s.value, band: s.band }); const a = R() * Math.PI * 2, rr = .022 * k * R();
    b.position.set(Math.sin(a) * rr, B.H * .84, Math.cos(a) * rr); b.rotation.set((R() - .5) * .5, R() * 3, Math.PI / 2 + (R() - .5) * .5); b.scale.setScalar(.82 * k); grp.add(b);
  }
  return grp;
}

// ------------------------------------------------------------------ banknotes (an invented generic note)
const NOTE = new Map();
function guilloche(g, cx, cy, R0, R1, n, waves, col, lw = 1.2, alpha = .55) {
  g.save(); g.strokeStyle = col; g.lineWidth = lw; g.globalAlpha = alpha;
  for (let i = 0; i < n; i++) { const ph = i / n * Math.PI * 2; g.beginPath();
    for (let s = 0; s <= 360; s++) { const a = s / 360 * Math.PI * 2, r = R0 + (R1 - R0) * (.5 + .5 * Math.sin(a * waves + ph)); const x = cx + Math.cos(a) * r, y = cy + Math.sin(a) * r * .92; s ? g.lineTo(x, y) : g.moveTo(x, y); }
    g.stroke(); }
  g.restore();
}
function ropeBorder(g, x0, y0, x1, y1, col, amp = 9, per = 22, n = 4) {
  g.save(); g.strokeStyle = col; g.lineWidth = 1.3; g.globalAlpha = .7;
  for (let i = 0; i < n; i++) { const ph = i / n * Math.PI * 2;
    const side = (ax, ay, bx, by) => { const L = Math.hypot(bx - ax, by - ay), dx = (bx - ax) / L, dy = (by - ay) / L; g.beginPath();
      for (let s = 0; s <= L; s += 2) { const o = amp * Math.sin(s / per * Math.PI * 2 + ph); const x = ax + dx * s - dy * o, y = ay + dy * s + dx * o; s ? g.lineTo(x, y) : g.moveTo(x, y); } g.stroke(); };
    side(x0, y0, x1, y0); side(x1, y0, x1, y1); side(x1, y1, x0, y1); side(x0, y1, x0, y0); }
  g.restore();
}
export function noteMaps(s = {}) {
  const key = [s.value || "20", s.word || "TWENTY", s.aged || 0, s.band || "$2000", s.bandColor || ""].join("|"); if (NOTE.has(key)) return NOTE.get(key);
  const W = 1024, H = 434, ink = "#2d5a44", ink2 = "#1f3f31", R = rnd(12), aged = s.aged || 0;
  const paper = (g) => { g.fillStyle = "#a3aa8e"; g.fillRect(0, 0, W, H);   // a grey-green note paper (a pale mint read as white under a lamp)
    g.strokeStyle = "rgba(45,90,68,.22)"; g.lineWidth = 1; for (let x = -H; x < W; x += 6) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x + H * .6, H); g.stroke(); }
    for (let i = 0; i < 2600; i++) { g.fillStyle = `rgba(90,100,80,${R() * .05})`; g.fillRect(R() * W, R() * H, 1 + R() * 2, 1 + R() * 2); }
    for (let i = 0; i < 40; i++) { g.strokeStyle = R() < .5 ? "rgba(180,40,40,.35)" : "rgba(40,60,170,.35)"; g.lineWidth = .8; g.beginPath(); const x = R() * W, y = R() * H; g.moveTo(x, y); g.quadraticCurveTo(x + R() * 10, y + R() * 10, x + 6 + R() * 10, y + R() * 8); g.stroke(); } };
  const age = (g) => { if (!aged) return;
    g.fillStyle = `rgba(105,82,38,${.38 * aged})`; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 18; i++) { const x = R() * W, y = R() * H, r = 30 + R() * 140; const rg = g.createRadialGradient(x, y, r * .2, x, y, r); rg.addColorStop(0, `rgba(60,42,16,${.5 * aged})`); rg.addColorStop(.85, `rgba(90,65,25,${.22 * aged})`); rg.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = rg; g.fillRect(x - r, y - r, r * 2, r * 2); } };
  const face = canvas(W, H, (g) => {
    paper(g);
    g.fillStyle = "rgba(45,90,68,.08)"; g.fillRect(30, 30, W - 60, H - 60);
    ropeBorder(g, 34, 34, W - 34, H - 34, ink, 8, 18, 4); ropeBorder(g, 50, 50, W - 50, H - 50, ink, 4, 11, 3);
    g.strokeStyle = ink2; g.lineWidth = 3; g.strokeRect(24, 24, W - 48, H - 48);
    g.save(); g.strokeStyle = "rgba(31,63,49,.55)"; g.lineWidth = 1.3;                // engraved line fields over the whole face (a real note is
    for (let y = 60; y < H - 60; y += 3.2) { g.beginPath(); g.moveTo(60, y); for (let x = 60; x <= W - 60; x += 8) g.lineTo(x, y + 1.6 * Math.sin(x * .045 + y * .11)); g.stroke(); }   // ink almost everywhere:
    g.strokeStyle = "rgba(31,63,49,.3)"; for (let x = 60; x < W - 60; x += 4.5) { g.beginPath(); g.moveTo(x, 60); g.lineTo(x + 14, H - 60); g.stroke(); } g.restore();   // read from afar, grey-green)
    { const cx = W * .33, cy = H * .5;                                   // the engraved oval: a dark, finely hatched field (where a real note
      g.fillStyle = "rgba(24,50,38,.86)"; g.beginPath(); g.ellipse(cx, cy, 104, 122, 0, 0, 7); g.fill();   // has its portrait - abstract here,
      g.save(); g.beginPath(); g.ellipse(cx, cy, 104, 122, 0, 0, 7); g.clip(); g.lineWidth = 1;   // never a face): it is what makes a bill read
      g.strokeStyle = "rgba(150,170,140,.1)"; for (let k = -260; k < 260; k += 3.5) { g.beginPath(); g.moveTo(cx + k, cy - 130); g.lineTo(cx + k + 60, cy + 130); g.stroke(); }   // as money,
      g.strokeStyle = "rgba(150,170,140,.07)"; for (let k = -260; k < 260; k += 5) { g.beginPath(); g.moveTo(cx + k, cy + 130); g.lineTo(cx + k + 90, cy - 130); g.stroke(); }   // not a coupon)
      guilloche(g, cx, cy, 30, 62, 26, 7, "rgba(170,190,160,.9)", 1, .16); g.restore();
      g.lineWidth = 4; g.strokeStyle = "#1b3a2c"; g.beginPath(); g.ellipse(cx, cy, 106, 124, 0, 0, 7); g.stroke(); }
    guilloche(g, W * .33, H * .5, 112, 150, 46, 11, ink, 1, .55);               // the medallion's frame (an abstract rosette)
    g.fillStyle = "rgba(190,200,175,.85)"; g.font = "600 44px 'Newsreader'"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(s.value || "20", W * .33, H * .5 + 2);
    for (const [x, y] of [[96, 96], [W - 96, 96], [96, H - 96], [W - 96, H - 96]]) { guilloche(g, x, y, 30, 52, 22, 9, ink, 1, .5); g.fillStyle = ink2; g.font = "700 46px 'Newsreader'"; g.fillText(s.value || "20", x, y + 2); }
    g.fillStyle = ink2; g.font = "600 56px 'Newsreader'"; g.fillText(s.word || "TWENTY", W * .7, H * .62);
    g.font = "500 22px 'Inter Tight SemiBold'"; g.globalAlpha = .8; if ("letterSpacing" in g) g.letterSpacing = "6px"; g.fillText(s.series || "SERIES 1969", W * .7, H * .78); g.globalAlpha = 1; if ("letterSpacing" in g) g.letterSpacing = "0px";
    g.fillStyle = "#2f5f49"; g.font = "26px 'JetBrains Mono'"; g.fillText(s.serial || "L 71061124 A", W * .7, H * .3); g.fillText(s.serial2 || "L 71061124 A", W * .14, H * .82);
    g.strokeStyle = "rgba(31,63,49,.35)"; g.lineWidth = 1; for (let y = 140; y < 300; y += 5) { g.beginPath(); g.moveTo(W * .52, y); g.lineTo(W * .9, y + 6 * Math.sin(y)); g.stroke(); }   // engraved line fill
    age(g);
  });
  const back = canvas(W, H, (g) => { paper(g); g.fillStyle = "rgba(48,104,72,.55)"; g.fillRect(24, 24, W - 48, H - 48);
    ropeBorder(g, 34, 34, W - 34, H - 34, "#16402c", 8, 18, 4); guilloche(g, W * .5, H * .5, 70, 150, 60, 13, "#16402c", 1, .5);
    g.fillStyle = "#123826"; g.font = "700 120px 'Newsreader'"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(s.value || "20", W * .5, H * .52);
    for (const [x, y] of [[100, 100], [W - 100, H - 100]]) { guilloche(g, x, y, 30, 54, 22, 9, "#16402c", 1, .6); } age(g); });
  // the stack's edge: one line per note, paper white with a green hairline, uneven
  const edge = canvas(64, 512, (g, w, h) => { g.fillStyle = "#9ca18a"; g.fillRect(0, 0, w, h);    // the stack's side: grey-green paper, never white
    for (let y = 0; y < h; y += 5) { const b = 122 + R() * 32; g.fillStyle = `rgb(${b - 14},${b},${b - 26})`; g.fillRect(0, y, w, 3.4); g.fillStyle = `rgba(40,70,50,${.35 + R() * .35})`; g.fillRect(0, y + 3.4, w, 1.6); }
    if (aged) { g.fillStyle = `rgba(100,75,35,${.35 * aged})`; g.fillRect(0, 0, w, h); } });
  const edgeN = canvas(64, 512, (g, w, h) => { g.fillStyle = "rgb(128,128,255)"; g.fillRect(0, 0, w, h); for (let y = 0; y < h; y += 5) { g.fillStyle = "rgb(128,170,230)"; g.fillRect(0, y + 3.2, w, 1); g.fillStyle = "rgb(128,90,230)"; g.fillRect(0, y + 4.2, w, 1); } });
  const band = canvas(512, 128, (g, w, h) => { g.fillStyle = s.bandColor || "#b98f3e"; g.fillRect(0, 0, w, h);
    for (let i = 0; i < 900; i++) { g.fillStyle = `rgba(80,55,20,${R() * .12})`; g.fillRect(R() * w, R() * h, 2, 2); }
    g.fillStyle = "rgba(60,40,15,.85)"; g.font = "700 50px 'Inter Tight ExtraBold'"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(s.band || "$2000", w / 2, h / 2 + 3);
    g.fillStyle = "rgba(60,40,15,.5)"; g.fillRect(0, 10, w, 3); g.fillRect(0, h - 13, w, 3); if (aged) { g.fillStyle = `rgba(70,50,20,${.4 * aged})`; g.fillRect(0, 0, w, h); } });
  const rough = aged ? .9 : .78;
  const r = { face: new THREE.MeshStandardMaterial({ map: tex(face), roughness: rough, side: THREE.DoubleSide }), back: new THREE.MeshStandardMaterial({ map: tex(back), roughness: rough, side: THREE.DoubleSide }),
    edge: new THREE.MeshStandardMaterial({ map: tex(edge), normalMap: tex(edgeN, false), normalScale: new THREE.Vector2(.6, .6), roughness: .9 }),
    band: new THREE.MeshStandardMaterial({ map: tex(band), roughness: .7 }) };
  r.faceF = r.face.clone(); r.faceF.side = THREE.FrontSide; r.backB = r.back.clone(); r.backB.side = THREE.BackSide;
  NOTE.set(key, r); return r;
}
// one note as a gently bent sheet (corners lifting) - loose notes and the top of each bundle
function noteSheet(M, L, Wd, o = {}) {
  const geo = new THREE.PlaneGeometry(L, Wd, 16, 6).rotateX(-Math.PI / 2), P = geo.attributes.position;
  for (let i = 0; i < P.count; i++) { const x = P.getX(i) / (L / 2), z = P.getZ(i) / (Wd / 2);
    P.setY(i, (o.curl ?? .003) * Math.pow(Math.abs(x), 3) + (o.bow ?? 0) * (1 - x * x) + (o.twist ?? 0) * x * z + (o.cornerUp ?? 0) * Math.max(0, x) * Math.max(0, z) * x); }
  geo.computeVertexNormals();
  const g = new THREE.Group(); g.add(new THREE.Mesh(geo, M.faceF)); g.add(new THREE.Mesh(geo, M.backB)); g.userData.geo = geo;
  g.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
  return g;
}
// a bundle: a subdivided block whose sides are the stack's edges, thicker towards the fanned ends, pinched under the band
export function bundle(s, R = rnd(s.seed ?? 5)) {
  const L = .156, Wd = .066, T = s.thick ?? .0105, M = noteMaps(s), g = new THREE.Group();
  const geo = new THREE.BoxGeometry(L, T, Wd, 24, 4, 6), P = geo.attributes.position, sh = R() * 6;
  for (let i = 0; i < P.count; i++) {
    const x = P.getX(i), y = P.getY(i), z = P.getZ(i), u = x / (L / 2), h = y / T + .5;
    const fan = 1 + .22 * Math.pow(Math.abs(u), 2.2) - .1 * Math.exp(-Math.pow(x / .022, 2));          // the ends splay, the band pinches
    const yy = h * T * fan;
    const misX = .0012 * Math.sin(h * 9 + sh) + .0008 * Math.sin(h * 23 + sh * 2), misZ = .001 * Math.sin(h * 13 + sh * 3);   // notes not quite square
    P.setXYZ(i, x + misX * Math.sign(x || 1) * Math.abs(u), yy, z + misZ * Math.sign(z || 1));
  }
  geo.computeVertexNormals();
  const block = new THREE.Mesh(geo, [M.edge, M.edge, M.face, M.back, M.edge, M.edge]); block.castShadow = block.receiveShadow = true; g.add(block);
  const topY = T * 1.22;
  const tn = noteSheet(M, L * .995, Wd * .99, { curl: .0035 + R() * .003, cornerUp: R() * .004 }); tn.position.set((R() - .5) * .002, T * (1 + .0) + .0004, (R() - .5) * .0015); tn.rotation.y = (R() - .5) * .025;
  { const Q = tn.userData.geo.attributes.position; for (let i = 0; i < Q.count; i++) { const u = Q.getX(i) / (L / 2); Q.setY(i, Q.getY(i) + T * (.22 * Math.pow(Math.abs(u), 2.2) - .1 * Math.exp(-Math.pow(Q.getX(i) / .022, 2)))); } tn.userData.geo.computeVertexNormals(); }
  g.add(tn);
  if (s.band !== false) {                                           // the paper strap round the waist
    const bw = .032, bt = T * .92 + .0012, band = new THREE.Mesh(new THREE.BoxGeometry(bw, bt, Wd + .0016, 1, 1, 1), M.band); band.position.y = bt / 2 - .0002; band.castShadow = true; g.add(band);
  }
  g.userData.top = topY; void sh;
  return g;
}
export function cash(s) {
  const g = new THREE.Group(), R = rnd(s.seed ?? 3), L = .158, W = .068, T = s.thick ?? .0105;
  const rows = s.rows ?? 3, cols = s.cols ?? 2, layers = s.layers ?? 3;
  for (let l = 0; l < layers; l++) for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    if (s.pile && l > 0 && R() < .35) continue;
    const b = bundle(s, R); b.position.set((c - (cols - 1) / 2) * L + (R() - .5) * .008, l * T * 1.15, (r - (rows - 1) / 2) * W + (R() - .5) * .008); b.rotation.y = (R() - .5) * (s.pile ? .35 : .04);
    if (s.pile && l > 0) { b.rotation.z = (R() - .5) * .12; b.rotation.x = (R() - .5) * .1; }
    g.add(b);
  }
  const M = noteMaps(s);
  for (let i = 0; i < (s.loose ?? 0); i++) { const b = bundle(s, R); b.position.set((R() - .5) * L * (cols + 1.5), 0, (R() - .5) * W * (rows + 2)); b.rotation.y = R() * 6.28; if (R() < .4) { b.rotation.z = (R() - .5) * .2; b.position.y += .004; } g.add(b); }
  for (let i = 0; i < (s.notes ?? (s.loose ? 3 : 0)); i++) {      // single notes slipping out, curled
    const n = noteSheet(M, .156, .066, { curl: .004 + R() * .01, bow: (R() - .3) * .006, twist: (R() - .5) * .03 }); n.position.set((R() - .5) * L * (cols + 1), .0012 + R() * .003, (R() - .5) * W * (rows + 1.5)); n.rotation.y = R() * 6.28; g.add(n);
  }
  return g;
}
