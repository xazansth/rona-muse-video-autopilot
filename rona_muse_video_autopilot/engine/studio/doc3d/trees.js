// doc3d CASE FILE kit: realistic Pacific-Northwest conifers (Douglas fir / pine) instead of stacked cones.
// A tapered trunk with real bark (Poly Haven CC0 "pine_bark"), branch whorls from the crown base to the leader, each branch a
// drooping spray of crossed NEEDLE CARDS (alpha-tested, drawn in code: twigs + thousands of needles, lighter tips), lower branches
// longer and drooping, the top ones short and lifting, a few dead stubs under the crown. Normals are bent outward from the trunk
// so the crown shades like a volume; vertex colours darken the inside of the crown. A few prebuilt variants are shared by every
// tree of a forest (a 120-tree forest = ~240 draw calls, ~2.5 M triangles).
// item: {"kind": "pine", "h": 16, "style": "fir" | "pine", "color": "#25331f", "bark": {"tex": "pine_bark"}}
import * as THREE from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { pbr } from "./kit.js";

function rng(seed) { let a = (seed >>> 0) || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

let CARD = null;
function cardTex() {                                                     // a flat fir spray seen from above: main twig + side twigs + needles
  if (CARD) return CARD;
  const W = 512, H = 256, c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d"), R = rng(21);
  g.clearRect(0, 0, W, H); g.lineCap = "round";
  const needleRow = (x0, y0, x1, y1, len, n) => {
    for (let i = 0; i < n; i++) { const k = i / n, x = x0 + (x1 - x0) * k, y = y0 + (y1 - y0) * k, dir = Math.atan2(y1 - y0, x1 - x0), L = len * (1 - .45 * k) * (.75 + R() * .5);
      for (const side of [-1, 1]) { const a = dir + side * (1.05 + R() * .35) - .25 * side * k, ex = x + Math.cos(a) * L, ey = y + Math.sin(a) * L;
        const tip = k > .7 ? .25 : 0, sh = 22 + R() * 22 + tip * 40;
        g.strokeStyle = `rgb(${sh * .8 | 0},${sh * 1.45 + 18 | 0},${sh * .7 | 0})`; g.lineWidth = 2.2 + R() * 1.2; g.beginPath(); g.moveTo(x, y); g.lineTo(ex, ey); g.stroke(); } }
  };
  // main axis (left -> right), side twigs alternating, each with its needles
  const ax = t => [12 + t * (W - 30), H / 2 + Math.sin(t * 2.4) * 10];
  for (let k = 0; k < 11; k++) { const t = .05 + k * .085; const [x, y] = ax(t), side = k % 2 ? 1 : -1, L = (1 - t) * 78 + 14 + R() * 12, a = side * (.62 + R() * .25);
    const ex = x + Math.cos(a) * L, ey = Math.max(14, Math.min(H - 14, y + Math.sin(a) * L));
    g.strokeStyle = "#3a2a1a"; g.lineWidth = 2.5; g.beginPath(); g.moveTo(x, y); g.lineTo(ex, ey); g.stroke(); needleRow(x, y, ex, ey, 13, Math.round(L / 2.6)); }
  g.strokeStyle = "#3b2b1c"; g.lineWidth = 5; g.beginPath(); g.moveTo(...ax(0)); for (let t = 0; t <= 1; t += .05) g.lineTo(...ax(t)); g.stroke();
  needleRow(...ax(0), ...ax(1), 15, 170);
  // the canvas keeps no colour under transparent pixels (premultiplied: black), so the mipmaps of a far tree averaged the needles with
  // black and cut out dark rectangles: copy the pixels into a DataTexture whose transparent texels carry the needles' own colour
  const px = g.getImageData(0, 0, W, H).data, out = new Uint8Array(W * H * 4); let r = 0, gg = 0, b = 0, n = 0;
  for (let i = 0; i < px.length; i += 4) if (px[i + 3] > 200) { r += px[i]; gg += px[i + 1]; b += px[i + 2]; n++; }
  const avg = n ? [r / n, gg / n, b / n] : [30, 50, 28];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const i = (y * W + x) * 4, j = ((H - 1 - y) * W + x) * 4, a = px[i + 3];   // flipped: DataTexture rows run bottom-up
    for (let q = 0; q < 3; q++) out[j + q] = a > 8 ? px[i + q] : avg[q]; out[j + 3] = a; }       // getImageData is un-premultiplied already
  const t = new THREE.DataTexture(out, W, H); t.colorSpace = THREE.SRGBColorSpace; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter; t.anisotropy = 8; t.needsUpdate = true; CARD = t; return t;
}
// one card: a quad L x Wd along +x from the branch base, sagging, 4 segments
function card(L, Wd, sag) {
  const g = new THREE.PlaneGeometry(L, Wd, 4, 1).rotateX(-Math.PI / 2).translate(L / 2, 0, 0), P = g.attributes.position;
  for (let i = 0; i < P.count; i++) { const x = P.getX(i) / L; P.setY(i, -sag * x * x * L); }
  return g;
}
const VAR = new Map();
function variant(style, seed, color) {
  const key = style + seed + color; if (VAR.has(key)) return VAR.get(key);
  const R = rng(seed * 977 + 13), H = 1, crownBase = style === "pine" ? .45 : .14 + R() * .1, cards = [], cols = [];
  const base = new THREE.Color(color || (style === "pine" ? "#2a3a24" : "#27382a"));
  const whorls = Math.round(28 + R() * 6);
  for (let k = 0; k < whorls; k++) {
    const u = k / (whorls - 1), y = crownBase + (H - crownBase) * Math.pow(u, .92), rel = (H - y) / (H - crownBase);
    const len = (style === "pine" ? .14 : .2) * Math.pow(rel, .85) * (.85 + R() * .3) + .02;
    const nb = 4 + Math.floor(R() * 3), a0 = R() * 6.28;
    for (let b = 0; b < nb; b++) {
      const az = a0 + b / nb * 6.28 + (R() - .5) * .5, pitch = (-.35 + .75 * u + (R() - .5) * .25) * (style === "pine" ? .6 : 1), sag = .25 + .35 * (1 - u);
      const segs = Math.max(1, Math.round(len / .035));
      for (let sgi = 0; sgi < segs + 1; sgi++) {                         // cards along the branch, overlapping, alternately rolled
        const t0 = sgi / (segs + 1), cl = Math.min(.055, len * (.6 + R() * .25)) * (.8 + R() * .4), cw = cl * (.55 + R() * .15) * (1 - .3 * t0);
        for (const roll of [0, Math.PI / 2 + (R() - .5) * .4]) {
          if (roll && R() < .45) continue;
          const g = card(cl, cw * (roll ? .7 : 1), sag);
          const m = new THREE.Matrix4().makeRotationX(roll + (R() - .5) * .5);
          m.premultiply(new THREE.Matrix4().makeRotationZ(pitch - t0 * sag * .4));
          m.premultiply(new THREE.Matrix4().makeRotationY(-az));
          const r0 = Math.max(0, len - cl) * t0 * 1.05 + .004;
          m.premultiply(new THREE.Matrix4().makeTranslation(Math.cos(az) * r0, y - Math.sin(-pitch) * r0 * .5, Math.sin(az) * r0));
          g.applyMatrix4(m);
          // bend normals outward from the trunk (+ up): the crown shades as a volume; darker inside / low
          const P = g.attributes.position, N = g.attributes.normal, C = new Float32Array(P.count * 3);
          for (let i = 0; i < P.count; i++) { const px = P.getX(i), py = P.getY(i), pz = P.getZ(i), rr = Math.hypot(px, pz) + 1e-4;
            const out = new THREE.Vector3(px / rr, .55, pz / rr).normalize(), n = new THREE.Vector3(N.getX(i), N.getY(i), N.getZ(i)); if (n.dot(out) < 0) n.negate();
            n.lerp(out, .72).normalize(); N.setXYZ(i, n.x, n.y, n.z);
            const lenHere = (style === "pine" ? .14 : .2) * Math.pow(Math.max(.02, (H - py) / (H - crownBase)), .85) + .02, ao = .38 + .62 * Math.min(1, rr / Math.max(.03, lenHere)), hk = .75 + .25 * py, v = .88 + R() * .24;
            C[i * 3] = base.r * ao * hk * v; C[i * 3 + 1] = base.g * ao * hk * v; C[i * 3 + 2] = base.b * ao * hk * v; }
          g.setAttribute("color", new THREE.BufferAttribute(C, 3)); cards.push(g);
        }
      }
    }
  }
  // the leader (top shoot) + dead stubs under the crown
  const stubs = [];
  for (let i = 0; i < 14; i++) { const y = .05 + R() * (crownBase - .05), az = R() * 6.28, l = .02 + R() * .05; const s = new THREE.CylinderGeometry(.0015, .003, l, 4).rotateZ(Math.PI / 2 - .4).translate(l / 2, 0, 0).rotateY(-az).translate(0, y, 0); stubs.push(s); }
  const crown = mergeGeometries(cards.map(g => { for (const a of Object.keys(g.attributes)) if (!["position", "normal", "uv", "color"].includes(a)) g.deleteAttribute(a); return g; }));
  const v = { crown, stubs: mergeGeometries(stubs), crownBase };
  VAR.set(key, v); return v;
}
const MATS = new Map();
export async function pineTree(s, ctx) {
  const style = s.style || "fir", R = rng(s._seed || s.seed || 3), h = s.h ?? (12 + R() * 9), seed = (s._seed || s.seed || 3) % (s.variants ?? 5);
  const V = variant(style, seed, s.color);
  const key = (s.bark ? JSON.stringify(s.bark) : "pb") + (s.color || "");
  if (!MATS.has(key)) {
    const bark = await pbr(ctx, s.bark ?? { tex: "pine_bark" }, { size: .6, rough: .95, color: "#8a7a6a" });
    const needles = new THREE.MeshStandardMaterial({ map: cardTex(), vertexColors: true, alphaTest: .36, alphaToCoverage: true, side: THREE.DoubleSide, roughness: .85, envMapIntensity: .2 });
    needles.color = new THREE.Color("#ffffff");
    MATS.set(key, { bark, needles, stub: new THREE.MeshStandardMaterial({ color: "#3a2e24", roughness: 1 }) });
  }
  const M = MATS.get(key), g = new THREE.Group();
  const crown = new THREE.Mesh(V.crown, M.needles); crown.scale.setScalar(h); crown.castShadow = crown.receiveShadow = true; g.add(crown);
  const tr = h * (style === "pine" ? .013 : .016);
  const trunk = new THREE.Mesh(new THREE.CylinderGeometry(tr * .12, tr, h * .97, 12, 6).translate(0, h * .485, 0), M.bark);
  { const P = trunk.geometry.attributes.position, uv = trunk.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * tr * 6.28 / .6 * 1.6, P.getY(i) / .6); }
  trunk.castShadow = trunk.receiveShadow = true; g.add(trunk);
  const flare = new THREE.Mesh(new THREE.CylinderGeometry(tr, tr * 1.6, h * .03, 12).translate(0, h * .015, 0), M.bark); g.add(flare);
  const st = new THREE.Mesh(V.stubs, M.stub); st.scale.setScalar(h); g.add(st);
  g.rotation.y = R() * 6.28;
  return g;
}
