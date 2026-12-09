// doc3d CASE FILE kit: a GENERIC rear-engined tri-jet airliner (no livery, no logos, no real registration), drawn in code.
// Real proportions of a 1960s narrow-body (~40 m long, 33 m span): a lofted fuselage (superellipse sections, upswept tail cone),
// cockpit glazing, passenger windows (lit at night), door / exit outlines and skin panel lines in its texture; swept wings with
// an airfoil section, flap-track fairings, wing-root fairing; two side engines on pylons + the centre engine (S-duct intake at
// the fin root, exhaust in the tail cone); a T-tail; nose + main gear; the VENTRAL AFT AIRSTAIR (a real opening in the belly with
// a lit well, the stair hinged at its front edge: part "stairs", act {"target": "<id>.stairs", "do": "rotate", "axis": "x"}),
// nav lights, beacons. Nose = -z, origin on the ground under the wing; "gear": false = in flight (no wheels).
// item: {"kind": "airliner", "id": "jet", "at": [x, z], "rot": deg, "gear": true, "stairs": 0..1 (0 = closed, 1 = down to the
//        ground), "lit": .8 (cabin windows), "colors": {"top": "#e9e7e1", "belly": "#9ea3a8", "stripe": "#2d3440" | false},
//        "beacon": 1, "doorLight": 1}
import * as THREE from "three";

const DEG = THREE.MathUtils.degToRad;
function rng(seed) { let a = (seed >>> 0) || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const sm = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
const glowM = (c, k) => new THREE.MeshStandardMaterial({ color: "#000", emissive: c, emissiveIntensity: k, roughness: 1 });

// fuselage stations: z, centre height, half width, half height (gear down: belly ~1.2 m off the ground)
const ST = [[-21.3, 2.86, .02, .02], [-21.05, 2.88, .42, .4], [-20.5, 2.95, .86, .88], [-19.7, 3.05, 1.28, 1.36], [-18.8, 3.13, 1.6, 1.72], [-17.8, 3.19, 1.8, 1.96], [-16.6, 3.22, 1.88, 2.05],
  [-15.5, 3.22, 1.89, 2.06], [8.5, 3.22, 1.89, 2.06], [10.5, 3.3, 1.84, 1.98], [13, 3.58, 1.6, 1.72], [15.5, 3.95, 1.2, 1.28], [17.6, 4.25, .86, .9], [18.9, 4.38, .66, .68]];
const Z0 = ST[0][0], Z1 = ST[ST.length - 1][0];
// monotone cubic (Fritsch-Carlson) through the stations: a smooth skin with no bumps at the stations; the nose cap is elliptic
const SLOPES = [1, 2, 3].map(j => { const n = ST.length, d = [], m = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) d.push((ST[i + 1][j] - ST[i][j]) / (ST[i + 1][0] - ST[i][0]));
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : 3 * (ST[i + 1][0] - ST[i - 1][0]) / ((2 * ST[i + 1][0] - ST[i][0] - ST[i - 1][0]) / d[i - 1] + (ST[i + 1][0] + ST[i][0] - 2 * ST[i - 1][0]) / d[i]);
  m[0] = d[0]; m[n - 1] = d[n - 2]; return m; });
function station(z) {
  let i = 0; while (i < ST.length - 2 && ST[i + 1][0] < z) i++;
  const A = ST[i], B = ST[i + 1], h = B[0] - A[0], t = Math.min(1, Math.max(0, (z - A[0]) / h));
  const herm = j => { const m0 = SLOPES[j - 1][i] * h, m1 = SLOPES[j - 1][i + 1] * h, t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * A[j] + (t3 - 2 * t2 + t) * m0 + (-2 * t3 + 3 * t2) * B[j] + (t3 - t2) * m1; };
  if (i === 0) { const e = Math.sqrt(Math.max(0, 1 - (1 - t) * (1 - t))); return { yc: herm(1), a: A[2] + (B[2] - A[2]) * e, b: A[3] + (B[3] - A[3]) * e }; }
  return { yc: herm(1), a: herm(2), b: herm(3) };
}
const SEN = 2.25;                                                       // superellipse exponent: a little boxier than a circle
function section(z, th) {                                               // th: 0 = right side (+x), pi/2 = top
  const { yc, a, b } = station(z), c = Math.cos(th), s = Math.sin(th);
  const aa = s < 0 ? a * (1 - .04 * -s) : a;                             // the lower lobe a touch narrower (double bubble)
  return [aa * Math.sign(c) * Math.pow(Math.abs(c), 2 / SEN), yc + b * Math.sign(s) * Math.pow(Math.abs(s), 2 / SEN)];
}

// ------------------------------------------------------------------ the fuselage skin texture (u = along z, v = around from the belly)
const SKINS = new Map();
function skinMaps(o) {                                                  // cached per livery colours + window share (2 x 4096x1024 canvases)
  const key = JSON.stringify([o.colors || {}, o.litShare ?? .8]); if (SKINS.has(key)) return SKINS.get(key);
  const r = skinMaps0(o); SKINS.set(key, r); return r;
}
function skinMaps0(o) {
  const W = 4096, H = 1024, L = Z1 - Z0, R = rng(5);
  const U = z => (z - Z0) / L * W, V = v => (1 - v) * H;                // v = (th + pi/2) / 2pi
  const vOf = th => (th + Math.PI / 2) / (Math.PI * 2);
  const winTh = Math.asin(.42 / 2.06);                                  // the window line, a little above the widest point
  const C = o.colors || {};
  const draw = (emis) => { const c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d");
    if (!emis) {
      const top = C.top || "#e6e4de", belly = C.belly || "#a3a7ab";
      const gr = g.createLinearGradient(0, V(.5), 0, V(0)); g.fillStyle = top; g.fillRect(0, 0, W, H);
      g.fillStyle = belly; g.fillRect(0, V(vOf(-.18)), W, V(0) - V(vOf(-.18))); g.fillRect(0, V(1), W, V(vOf(Math.PI + .18)) - V(1));
      void gr;
      for (let i = 0; i < 4000; i++) { g.fillStyle = `rgba(0,0,0,${R() * .035})`; g.fillRect(R() * W, R() * H, 2 + R() * 6, 1 + R() * 2); }
      if (C.stripe !== false) { g.fillStyle = C.stripe || "#2d3440"; for (const th of [winTh, Math.PI - winTh]) { const v = vOf(th); g.fillRect(U(-18.6), V(v) - 30, U(17) - U(-18.6), 9); g.fillRect(U(-18.6), V(v) + 24, U(17) - U(-18.6), 4); } }
      // skin panel lines: frames every ~.5 m, stringer laps, darker near the belly
      g.strokeStyle = "rgba(40,45,52,.16)"; g.lineWidth = 1.2; for (let z = -18; z < 18.5; z += .5) { g.beginPath(); g.moveTo(U(z), 0); g.lineTo(U(z), H); g.stroke(); }
      g.strokeStyle = "rgba(40,45,52,.22)"; for (const v of [.08, .17, .33, .42, .58, .67, .83, .92]) { g.beginPath(); g.moveTo(0, V(v)); g.lineTo(W, V(v)); g.stroke(); }
      g.fillStyle = "rgba(30,30,30,.18)"; for (let z = -18; z < 18; z += .25) for (const v of [.08, .17, .83, .92]) g.fillRect(U(z), V(v) - 1, 2, 2);   // rivet rows
    } else { g.fillStyle = "#000"; g.fillRect(0, 0, W, H); }
    // passenger windows (both sides), gaps at the doors / exits
    const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x - w / 2, y - h / 2, w, h, r); g.fill(); };
    const Rw = rng(9);
    for (const [th, side] of [[winTh, 1], [Math.PI - winTh, -1]]) {
      const v = vOf(th);
      for (let z = -15.1; z < 8.6; z += .508) {
        if (z > -3.2 && z < -1.9) continue;                              // the overwing exits
        if (emis) { const on = Rw() < (o.litShare ?? .8); if (!on) continue; g.fillStyle = `rgba(255,${205 + Rw() * 30 | 0},${140 + Rw() * 40 | 0},${.75 + Rw() * .25})`; }
        else g.fillStyle = "#14171c";
        rr(U(z), V(v), 24, 34, 9);
      }
      // doors / exits: outlines (+ handles), on the skin only
      if (!emis) { g.strokeStyle = "rgba(25,28,34,.7)"; g.lineWidth = 3;
        const door = (z0, z1, v0, v1) => { g.beginPath(); g.roundRect(U(z0), V(v1), U(z1) - U(z0), V(v0) - V(v1), 14); g.stroke(); };
        door(-17.0, -16.1, vOf(th < Math.PI / 2 ? -.48 : Math.PI + .48), vOf(th < Math.PI / 2 ? .52 : Math.PI - .52));
        door(-3.1, -2.0, vOf(th < Math.PI / 2 ? .03 : Math.PI - .03), vOf(th < Math.PI / 2 ? .36 : Math.PI - .36));
        void side; }
    }
    // cockpit glazing: six panes round the nose + the eyebrow windows
    if (!emis) {                                                       // windshield (2 panes on the nose slope) + 2 side panes a side + eyebrows
      const quad = (z0, z1, t0, t1, k = 0) => { g.beginPath(); g.moveTo(U(z0), V(vOf(t0))); g.lineTo(U(z0 + k), V(vOf(t1))); g.lineTo(U(z1), V(vOf(t1))); g.lineTo(U(z1 - k * .5), V(vOf(t0))); g.closePath(); g.fill(); };
      g.fillStyle = "#9a9da0"; quad(-20.05, -18.15, .5, Math.PI - .5);                                         // the frame band (painted metal)
      g.fillStyle = "#07090c";
      quad(-19.95, -19.32, Math.PI / 2 + .03, Math.PI / 2 + .62, .05); quad(-19.95, -19.32, Math.PI / 2 - .62, Math.PI / 2 - .03, .05);
      for (const [z0, z1] of [[-19.24, -18.78], [-18.7, -18.28]]) { quad(z0, z1, .62, 1.0); quad(z0, z1, Math.PI - 1.0, Math.PI - .62); }
      for (const t of [1.12, Math.PI - 1.12]) rr(U(-18.9), V(vOf(t)), 16, 10, 3);
    }
    // the aft airstair door outline under the tail cone (the opening itself is cut in the mesh)
    if (!emis) { g.strokeStyle = "rgba(25,28,34,.6)"; g.lineWidth = 3; g.strokeRect(U(11.6), V(vOf(-Math.PI / 2 + .42)), U(14.9) - U(11.6), V(vOf(-Math.PI / 2 - .42 + Math.PI * 2 * 0)) - V(vOf(-Math.PI / 2 + .42))); }
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
  return { map: draw(false), emissiveMap: draw(true) };
}

function fuselage(o) {
  const NZ = 180, NT = 96, pos = [], uv = [], idx = [];
  const hole = o.stairs > 0 ? { z0: 11.6, z1: 14.9, th: .42 } : null;   // the airstair opening in the belly
  const zs = []; for (let i = 0; i <= NZ; i++) { const u = i / NZ; zs.push(Z0 + (Z1 - Z0) * (u < .12 ? Math.pow(u / .12, 1.6) * .12 : u)); }   // denser at the nose
  for (const z of zs) for (let j = 0; j <= NT; j++) { const th = -Math.PI / 2 + j / NT * Math.PI * 2, [x, y] = section(z, th); pos.push(x, y, z); uv.push((z - Z0) / (Z1 - Z0), j / NT); }
  for (let i = 0; i < NZ; i++) for (let j = 0; j < NT; j++) {
    if (hole) { const zc = (zs[i] + zs[i + 1]) / 2, th = -Math.PI / 2 + (j + .5) / NT * Math.PI * 2, dth = Math.min(Math.abs(th + Math.PI / 2), Math.abs(th - Math.PI * 1.5));
      if (zc > hole.z0 && zc < hole.z1 && dth < hole.th) continue; }
    const a = i * (NT + 1) + j, b = a + NT + 1; idx.push(a, a + 1, b, a + 1, b + 1, b);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  return { geo: g, hole };
}
// an airfoil section (NACA 4-digit-ish, a little camber), chord along +z from the leading edge, thickness t
function airfoil(n, t, camber = .02) {
  const up = [], lo = [];
  for (let i = 0; i <= n; i++) { const x = (1 - Math.cos(i / n * Math.PI)) / 2, yt = 5 * t * (.2969 * Math.sqrt(x) - .126 * x - .3516 * x * x + .2843 * x * x * x - .1036 * x * x * x * x), yc = camber * 4 * x * (1 - x);
    up.push([x, yc + yt]); lo.push([x, yc - yt]); }
  return [...up.reverse(), ...lo.slice(1)];                             // TE -> upper -> LE -> lower -> TE (closed loop of 2n+1)
}
// a lofted lifting surface between sections: secs = [{at: [x, y, z] (leading edge), chord, t, twist, dir: "h" | "v"}]
function surface(secs, mat, n = 22) {
  const loop = airfoil(n, 1), pos = [], uv = [], idx = [], M = loop.length;
  secs.forEach((s, k) => loop.forEach(([x, y], i) => {
    const ch = s.chord, tt = s.t, lx = x * ch, ly = y * ch * tt;
    if (s.dir === "v") pos.push(s.at[0] + ly, s.at[1], s.at[2] + lx); else pos.push(s.at[0], s.at[1] + ly, s.at[2] + lx);
    uv.push(i / (M - 1), k / (secs.length - 1)); }));
  for (let k = 0; k < secs.length - 1; k++) for (let i = 0; i < M - 1; i++) { const a = k * M + i, b = a + M; idx.push(a, b, a + 1, a + 1, b, b + 1); }
  const caps = [0, secs.length - 1];                                    // close the tip (a flat cap)
  const base = pos.length / 3, last = caps[1] * M; let cx = 0, cy = 0, cz = 0; for (let i = 0; i < M; i++) { cx += pos[(last + i) * 3]; cy += pos[(last + i) * 3 + 1]; cz += pos[(last + i) * 3 + 2]; }
  pos.push(cx / M, cy / M, cz / M); uv.push(.5, 1); for (let i = 0; i < M - 1; i++) idx.push(last + i, base, last + i + 1);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
  const m = new THREE.Mesh(g, mat); m.castShadow = m.receiveShadow = true; return m;
}
function nacelle(L, R, mats) {                                          // a turbofan pod along +z: rounded lip, body, tapered nozzle
  const p = [[R * .78, 0], [R * .93, .06], [R, .3], [R * .99, L * .45], [R * .9, L * .78], [R * .7, L * .94], [R * .62, L]].map(([r, z]) => new THREE.Vector2(r, z));
  const body = new THREE.Mesh(new THREE.LatheGeometry(p, 48).rotateX(Math.PI / 2), mats.pod); body.castShadow = body.receiveShadow = true;
  const g = new THREE.Group(); g.add(body);
  const lip = new THREE.Mesh(new THREE.TorusGeometry(R * .85, R * .08, 12, 48), mats.lip); lip.position.z = .03; g.add(lip);
  const inl = new THREE.Mesh(new THREE.CylinderGeometry(R * .78, R * .78, .9, 40, 1, true).rotateX(Math.PI / 2), mats.inlet); inl.position.z = .45; g.add(inl);
  const fan = new THREE.Mesh(new THREE.CircleGeometry(R * .76, 40), mats.fan); fan.position.z = .85; fan.rotation.y = Math.PI; g.add(fan);
  const cone = new THREE.Mesh(new THREE.ConeGeometry(R * .22, R * .5, 24).rotateX(-Math.PI / 2), mats.lip); cone.position.z = .6; g.add(cone);
  const ex = new THREE.Mesh(new THREE.CylinderGeometry(R * .6, R * .62, .4, 32, 1, true).rotateX(Math.PI / 2), mats.exhaust); ex.position.z = L - .1; g.add(ex);
  const plug = new THREE.Mesh(new THREE.ConeGeometry(R * .32, R * .7, 24).rotateX(Math.PI / 2), mats.exhaust); plug.position.z = L - .05; g.add(plug);
  return g;
}
function wheel(r, w, mats) {
  const g = new THREE.Group();
  const tire = new THREE.Mesh(new THREE.TorusGeometry(r * .78, r * .24, 16, 40), mats.tire); tire.scale.z = w / (r * .48); g.add(tire);
  const hub = new THREE.Mesh(new THREE.CylinderGeometry(r * .58, r * .58, w * .8, 28).rotateX(Math.PI / 2), mats.hub); g.add(hub);
  const cap = new THREE.Mesh(new THREE.CylinderGeometry(r * .2, r * .25, w * .9, 16).rotateX(Math.PI / 2), mats.metal); g.add(cap);
  g.rotation.y = Math.PI / 2; g.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } }); return g;
}
const tube = (a, b, r, mat) => { const A = new THREE.Vector3(...a), B = new THREE.Vector3(...b), m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, A.distanceTo(B), 12), mat);
  m.position.copy(A).lerp(B, .5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), B.clone().sub(A).normalize()); m.castShadow = true; return m; };

export async function airliner(s, ctx) {
  const o = Object.assign({ gear: true, stairs: 0, lit: .8, beacon: 1 }, s), g = new THREE.Group(), C = o.colors || {};
  const maps = skinMaps(o);
  const skin = new THREE.MeshPhysicalMaterial({ map: maps.map, emissiveMap: maps.emissiveMap, emissive: "#ffffff", emissiveIntensity: o.lit * 2.2, roughness: .32, metalness: .25, clearcoat: .7, clearcoatRoughness: .2, envMapIntensity: .8 });
  const F = fuselage(o), fus = new THREE.Mesh(F.geo, skin); fus.castShadow = fus.receiveShadow = true; g.add(fus);
  const inner = new THREE.Mesh(F.geo, new THREE.MeshStandardMaterial({ color: "#0c0d0f", side: THREE.BackSide, roughness: 1 })); g.add(inner);   // never see-through
  const wingM = new THREE.MeshPhysicalMaterial({ color: C.wing || "#b9bdc1", roughness: .3, metalness: .55, clearcoat: .4, envMapIntensity: .9, side: THREE.DoubleSide });
  const darkM = new THREE.MeshStandardMaterial({ color: "#1b1d20", roughness: .6, metalness: .3 });
  const mats = { pod: new THREE.MeshPhysicalMaterial({ color: C.engines || "#c9ccce", roughness: .25, metalness: .7, clearcoat: .5, envMapIntensity: 1, side: THREE.DoubleSide }), lip: new THREE.MeshStandardMaterial({ color: "#d8dadb", roughness: .2, metalness: .9 }),
    inlet: new THREE.MeshStandardMaterial({ color: "#2a2c2f", roughness: .5, metalness: .6, side: THREE.BackSide }), fan: new THREE.MeshStandardMaterial({ color: "#16181a", roughness: .4, metalness: .7 }),
    exhaust: new THREE.MeshStandardMaterial({ color: "#3b3631", roughness: .5, metalness: .7, side: THREE.DoubleSide }), tire: new THREE.MeshStandardMaterial({ color: "#151515", roughness: .85 }),
    hub: new THREE.MeshStandardMaterial({ color: "#8d9093", roughness: .4, metalness: .8 }), metal: new THREE.MeshStandardMaterial({ color: "#b5b8bb", roughness: .3, metalness: .9 }) };
  // wings: root inside the fuselage, 32 deg sweep, 3 deg dihedral, airfoil 12 % -> 9 %; flap-track fairings under them
  const wy = 1.55, rootLE = -6.2, span = 16.45;
  for (const sx of [1, -1]) {
    const sec = (x, le, ch, t, dy = 0) => ({ at: [sx * x, wy + (x - 1.6) * Math.tan(DEG(3)) + dy, le], chord: ch, t });
    const w = surface([sec(.4, rootLE - .3, 8.4, .13), sec(1.6, rootLE, 7.6, .125), sec(5.6, rootLE + 4 * Math.tan(DEG(33)), 5.2, .11), sec(span, rootLE + (span - 1.6) * Math.tan(DEG(32)), 1.75, .09)], wingM);
    if (sx < 0) { const a = w.geometry.index.array; for (let i = 0; i < a.length; i += 3) { const t = a[i]; a[i] = a[i + 1]; a[i + 1] = t; } w.geometry.computeVertexNormals(); }
    g.add(w);
    for (const [x, f] of [[3.6, .42], [6.8, .42], [10.2, .38]]) {           // canoe fairings under the trailing edge
      const le = rootLE + (x - 1.6) * Math.tan(DEG(32)), ch = 7.6 + (1.75 - 7.6) * (x - 1.6) / (span - 1.6);
      const can = new THREE.Mesh(new THREE.CapsuleGeometry(.16, ch * f + 1.2, 6, 14).rotateX(Math.PI / 2), wingM); can.scale.set(.8, 1, 1);
      can.position.set(sx * x, wy + (x - 1.6) * Math.tan(DEG(3)) - .22, le + ch * .78); can.castShadow = true; g.add(can);
    }
    const nav = new THREE.Mesh(new THREE.SphereGeometry(.09, 12, 8), glowM(sx > 0 ? "#30ff70" : "#ff2a2a", 8)); nav.position.set(sx * (span + .02), wy + (span - 1.6) * Math.tan(DEG(3)), rootLE + (span - 1.6) * Math.tan(DEG(32)) + .4); g.add(nav);
    const pl = new THREE.PointLight(sx > 0 ? "#30ff70" : "#ff2a2a", 1.2, 6, 2); pl.position.copy(nav.position); g.add(pl);
  }
  // the wing-to-body fairing (a long flattened bulge under the centre section)
  const belly = new THREE.Mesh(new THREE.SphereGeometry(1, 40, 20), wingM); belly.scale.set(2.05, .75, 6.4); belly.position.set(0, 1.55, -2.2); belly.castShadow = true; g.add(belly);
  // engines: two side pods on stub pylons, the centre engine (intake on the fin root, exhaust in the tail cone)
  for (const sx of [1, -1]) {
    const n = nacelle(5.4, .74, mats); n.position.set(sx * 3.05, 4.05, 6.3); g.add(n);
    const py = surface([{ at: [sx * 1.3, 4.0, 7.4], chord: 3.0, t: .16, dir: "h" }, { at: [sx * 2.5, 4.03, 7.5], chord: 2.8, t: .16, dir: "h" }], mats.pod);
    if (sx < 0) { const a = py.geometry.index.array; for (let i = 0; i < a.length; i += 3) { const t = a[i]; a[i] = a[i + 1]; a[i + 1] = t; } py.geometry.computeVertexNormals(); }
    g.add(py);
  }
  const intake = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16, 0, Math.PI * 2, 0, Math.PI / 2), mats.pod); intake.scale.set(.82, .7, 4.2); intake.position.set(0, 5.0, 12.2); intake.castShadow = true; g.add(intake);
  const mouth = new THREE.Mesh(new THREE.CircleGeometry(1, 32, 0, Math.PI), mats.fan); mouth.scale.set(.66, .55, 1); mouth.position.set(0, 5.04, 8.05); mouth.rotation.y = Math.PI; g.add(mouth);
  const lipC = new THREE.Mesh(new THREE.TorusGeometry(1, .07, 10, 40, Math.PI), mats.lip); lipC.scale.set(.74, .64, 1); lipC.position.set(0, 5.02, 8.02); g.add(lipC);
  const cnoz = new THREE.Mesh(new THREE.CylinderGeometry(.58, .62, .5, 32, 1, true).rotateX(Math.PI / 2), mats.exhaust); cnoz.position.set(0, 4.38, 19.0); g.add(cnoz);
  const cplug = new THREE.Mesh(new THREE.CircleGeometry(.56, 32), new THREE.MeshStandardMaterial({ color: "#121212", roughness: .9 })); cplug.position.set(0, 4.38, 18.9); g.add(cplug);
  // the fin (swept ~50 deg) and the T-tail
  const fin = surface([{ at: [0, 4.9, 9.6], chord: 8.6, t: .11, dir: "v" }, { at: [0, 6.2, 11.4], chord: 7.0, t: .1, dir: "v" }, { at: [0, 10.15, 15.5], chord: 3.9, t: .09, dir: "v" }], wingM.clone());
  fin.material.color = new THREE.Color(C.tail || C.top || "#e6e4de"); { const a = fin.geometry.index.array; for (let i = 0; i < a.length; i += 3) { const t = a[i]; a[i] = a[i + 1]; a[i + 1] = t; } fin.geometry.computeVertexNormals(); } g.add(fin);
  const fair = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 12), mats.pod); fair.scale.set(.35, .35, 1.6); fair.position.set(0, 10.25, 17.6); g.add(fair);
  for (const sx of [1, -1]) {
    const h = surface([{ at: [0, 10.25, 15.6], chord: 4.0, t: .1 }, { at: [sx * 5.4, 10.15, 15.6 + 5.4 * Math.tan(DEG(36))], chord: 1.5, t: .08 }].map(q => (q.at[0] === 0 ? q : q)), wingM);
    if (sx < 0) { const a = h.geometry.index.array; for (let i = 0; i < a.length; i += 3) { const t = a[i]; a[i] = a[i + 1]; a[i + 1] = t; } h.geometry.computeVertexNormals(); }
    g.add(h);
  }
  // landing gear
  if (o.gear) {
    const nz = -16.2; g.add(tube([0, 1.2, nz], [0, .42, nz], .08, mats.metal));
    for (const x of [-.2, .2]) { const w = wheel(.4, .22, mats); w.position.set(x, .4, nz); g.add(w); }
    for (const sx of [1, -1]) {
      g.add(tube([sx * 2.85, 1.7, 1.6], [sx * 2.85, .62, 1.6], .13, mats.metal)); g.add(tube([sx * 2.85, 1.2, 1.6], [sx * 1.6, 1.85, .4], .06, mats.metal));
      for (const dz of [-.35, .35]) { const w = wheel(.57, .36, mats); w.position.set(sx * 2.85, .57, 1.6 + dz); g.add(w); }
      const dr = new THREE.Mesh(new THREE.BoxGeometry(.04, 1.0, 1.1), wingM); dr.position.set(sx * 2.45, 1.25, 1.6); g.add(dr);
    }
  }
  // the ventral aft airstair: hinged at the front of the opening, folds down + back; k = 0 closed, 1 = on the ground
  const parts = {};
  if (F.hole) {
    const z0 = F.hole.z0, z1 = F.hole.z1, yb = station((z0 + z1) / 2).yc - station((z0 + z1) / 2).b;
    const well = new THREE.Group(); g.add(well);
    const wm = new THREE.MeshStandardMaterial({ color: "#8f877a", roughness: .7, side: THREE.BackSide, emissive: "#ffcf96", emissiveIntensity: (o.doorLight ?? 1) * .12 });
    const wb = new THREE.Mesh(new THREE.BoxGeometry(1.3, 1.6, z1 - z0 - .05), wm); wb.position.set(0, yb + .95, (z0 + z1) / 2); well.add(wb);
    const wl = new THREE.PointLight("#ffd29a", (o.doorLight ?? 1) * 3, 7, 2); wl.position.set(0, yb + 1.2, (z0 + z1) / 2); well.add(wl);
    const st = new THREE.Group(); st.position.set(0, yb + .03, z0 + .05); g.add(st); parts.stairs = st;
    const stM = new THREE.MeshStandardMaterial({ color: "#6a6d70", roughness: .45, metalness: .8 }), len = 4.6, n = 14;
    const under = new THREE.Mesh(new THREE.BoxGeometry(1.0, .06, len), skin); under.position.set(0, -.06, len / 2); st.add(under);     // the door skin = the stair's underside
    for (const x of [-.48, .48]) { const sr = new THREE.Mesh(new THREE.BoxGeometry(.05, .22, len), stM); sr.position.set(x, .06, len / 2); st.add(sr); }
    const treads = [];                                                 // the treads' top centres (stair-local): a "stairs" act walks on them
    for (let i = 0; i < n; i++) { const tr = new THREE.Mesh(new THREE.BoxGeometry(.92, .03, .2), stM); tr.position.set(0, .16, .3 + i * (len - .4) / (n - 1)); tr.rotation.x = -DEG(o.stairStepTilt ?? 40); st.add(tr);
      treads.push([0, .16, .3 + i * (len - .4) / (n - 1)]); }
    st.userData.treads = treads; st.userData.treadTilt = -DEG(o.stairStepTilt ?? 40);
    const rails = new THREE.Group(); rails.position.y = .1; st.add(rails);  // the handrails fold flat into the stair as it closes (closed, they
    for (const x of [-.5, .5]) { rails.add(tube([x, .85, .2], [x, .85, len - .2], .022, stM));   // stood up through the hull skin)
      for (let i = 0; i <= 6; i++) rails.add(tube([x, 0, .2 + i * (len - .4) / 6], [x, .85, .2 + i * (len - .4) / 6], .015, stM)); }
    const full = DEG(o.stairAngle ?? 40);
    st.userData.onRotate = a => { const f = Math.min(1, Math.max(0, (a - DEG(3)) / Math.max(DEG(6), full * .5)));
      rails.scale.y = Math.max(.001, f * f * (3 - 2 * f)); rails.visible = f > .01; };
    const ang = full * Math.min(1, o.stairs);                              // 0 = flush with the belly, angle = down
    st.rotation.x = ang; st.userData.k = o.stairs; st.userData.onRotate(ang);
    const dl = new THREE.SpotLight("#ffd7a6", (o.doorLight ?? 1) * 40, 12, DEG(55), .7, 2); dl.position.set(0, yb + .8, z0 + .6); dl.target.position.set(0, 0, z0 + 3.5); dl.castShadow = true; dl.shadow.mapSize.set(1024, 1024); dl.shadow.bias = -.0003; dl.shadow.normalBias = .02; g.add(dl, dl.target);
  }
  // lights: red beacons (top + belly), white tail light
  for (const [y, z] of [[5.3, -4], [1.18, -4.5]]) { const b = new THREE.Mesh(new THREE.SphereGeometry(.1, 12, 8), glowM("#ff2010", 10 * o.beacon)); b.position.set(0, y, z); g.add(b);
    const p = new THREE.PointLight("#ff2a18", 2.5 * o.beacon, 8, 2); p.position.set(0, y + (y > 3 ? .3 : -.3), z); g.add(p); }
  const tl = new THREE.Mesh(new THREE.SphereGeometry(.05, 10, 8), glowM("#ffffff", 5)); tl.position.set(0, 5.06, 19.0); g.add(tl);   // above the centre exhaust (inside it, it read as a headlamp)
  g.userData.parts = parts;
  g.userData.anchors = { door: [0, 1.6, 12.5], stairsFoot: [0, .2, 15.5], nose: [0, 3.2, -19.5], tail: [0, 10, 16] };
  return g;
}
