// doc3d EXTRAS - items + overlay devices added for the 3D Doc Studio looks (BETA, 2026-10-25), loaded by the page BEFORE engine.js:
// they register into kit.js's KIT (same item keys as every kit prop: "at", "rot", "on", "y", "scale"), so engine.js / sets.js / kit.js
// stay untouched (sets.js only hands a "trail" its ground: scene.userData.ground). Every pixel is drawn here in code (no outside art);
// texts on screens are the doc's own.
//   monitor   a computer screen: "style": "crt" (1980s beige CRT, default) | "flat" (a thin LCD on a stand) | "laptop";
//             "screen": {"mode": "text" | "graph" | "folders" | "blank" | "off", "lines": [...], "fg": "#45ff7d", "bg": "#03110a",
//             "title", "size": px of a text line (on a 1024 px wide screen)}, "light": .8 (a soft light the screen throws on the
//             face in front of it, 0 = none), "lightColor", "glow": .9 (screen brightness), "body": "#cfc8b6", "w" (screen width, m)
//   rack      a server rack: "h": 2.0, "w": .6, "d": 1.0, "units": 14, "leds": ["#3ee86a", "#ffb547", "#57b6ff"], "glow": 2.2,
//             "door": true (smoked glass front), "seed"
//   videowall a grid of flat screens on a wall: "rows": 2, "cols": 3, "w": .95 (one screen), "gap": .05, "screens": [screen specs,
//             one per cell, repeated], "light": 2
//   keyboard  a keyboard lying flat: "color" (default beige), "w": .45
//   cctvcam   a wall-mounted security camera on its bracket (+ a red LED): "color", "led": true, "tilt": degrees down (default 25)
//   piece     a flat-coloured toy token for sand-table / war-map looks: "shape": "jet" (a chunky airliner) | "prop" (a small propeller
//             plane) | "car" | "tank" | "marker" (a cone-topped peg) | "chute" (a parachute canopy on its lines), "color" (flat, default
//             the blue #3c6fd1), "len" (m, default .55); matte rounded boxes, flat-shaded, generic shapes only. Nose / front = +z: a
//             "move" act heads it along its path at the height it was placed at (a flyer: "at": [x, y, z])
//   trail     a flat line laid ON the ground that draws itself (routes, area outlines): "points": [[x, z], ...] (set coordinates),
//             "closed": true (an outline), "color" (default red #c8312c), "width": .1, "lift": .03 (m above the ground); act {"target":
//             id, "do": "draw", "t", "until"} draws it from the first point (no draw act: shown whole), "hide" fades it out. It lies on
//             a diorama's terrain (over water on the surface) or a map's land, else on the floor (y 0), wherever "at" puts the item
//   (piece + trail: member report 2026-11-11 - the kind names and keys of a member's local copy, so their docs render the same)
// Overlay hook: any [data-clock] element of the 2D layer (casefile.py "cctv") shows a running clock: data-clock = the start in
// seconds, data-at = when it starts, data-ff = frames digits (fps) - updated after every seek, frame-exact.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { KIT, std, metal, canvasTex } from "./kit.js";

const bx = (w, h, d, m) => new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m);
const rbox = (w, h, d, r, m) => new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, Math.max(1e-4, Math.min(r, w / 2 - 1e-4, h / 2 - 1e-4, d / 2 - 1e-4))), m);
const put = (o, x = 0, y = 0, z = 0) => { o.position.set(x, y, z); return o; };
const noCast = o => { o.traverse(m => { m.userData.noCast = true; }); return o; };
function rnd(seed) { let a = (seed >>> 0) || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }

// ------------------------------------------------------------------ screen pictures (canvas)
function screenTex(sc = {}, aspect = 4 / 3, seed = 1) {
  const W = 1024, H = Math.round(W / aspect), fg = sc.fg || "#45ff7d", bg = sc.bg || "#03110a", mode = sc.mode || "text", R = rnd(seed);
  return canvasTex(W, H, (g) => {
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    if (mode === "off") return;
    const glow = g.createRadialGradient(W / 2, H / 2, W * .25, W / 2, H / 2, W * .75); glow.addColorStop(0, "rgba(0,0,0,0)"); glow.addColorStop(1, "rgba(0,0,0,.45)");
    g.fillStyle = fg; g.strokeStyle = fg; g.shadowColor = fg; g.shadowBlur = 10;
    const fs = sc.size || 44, font = `600 ${fs}px 'JetBrains Mono', monospace`;
    if (sc.title) { g.font = `700 ${Math.round(fs * .8)}px 'JetBrains Mono', monospace`; g.fillRect(0, 0, W, fs * 1.25); g.fillStyle = bg; g.shadowBlur = 0;
      g.fillText(String(sc.title).toUpperCase(), 24, fs * .95); g.fillStyle = fg; g.shadowBlur = 10; }
    const top = sc.title ? fs * 2.1 : fs * 1.4;
    if (mode === "text") {
      g.font = font;
      const lines = sc.lines || ["> CONNECT 128.32.0.1", "> LOGIN: guest", "> ACCESS GRANTED", "> _"];
      lines.forEach((l, i) => g.fillText(String(l), 30, top + i * fs * 1.32));
    } else if (mode === "graph") {                                   // a live trace + bars: the "monitoring" screen
      g.lineWidth = 4; g.beginPath();
      for (let x = 0; x <= W; x += 8) { const y = H * .45 + Math.sin(x * .021 + seed) * H * .08 + (R() - .5) * H * .1; x ? g.lineTo(x, y) : g.moveTo(x, y); }
      g.stroke();
      for (let i = 0; i < 18; i++) { const h = (.1 + R() * .3) * H; g.globalAlpha = .75; g.fillRect(40 + i * (W - 80) / 18, H * .95 - h, (W - 80) / 18 * .6, h); }
      g.globalAlpha = 1; g.font = font; (sc.lines || []).forEach((l, i) => g.fillText(String(l), 30, top + i * fs * 1.32));
    } else if (mode === "folders") {                                  // a grid of folder icons with names
      const n = sc.n || 6, cols = 3, names = sc.lines || [];
      for (let i = 0; i < n; i++) { const cx = 90 + (i % cols) * (W - 120) / cols, cy = top + 30 + Math.floor(i / cols) * H * .38;
        g.beginPath(); g.moveTo(cx, cy + 30); g.lineTo(cx, cy + 150); g.lineTo(cx + 190, cy + 150); g.lineTo(cx + 190, cy + 18); g.lineTo(cx + 90, cy + 18);
        g.lineTo(cx + 74, cy); g.lineTo(cx + 12, cy); g.closePath(); g.fill();
        if (names[i]) { g.font = `600 ${Math.round(fs * .62)}px 'JetBrains Mono', monospace`; g.fillText(String(names[i]).toUpperCase(), cx - 10, cy + 150 + fs * .9); } }
    }
    g.shadowBlur = 0; g.fillStyle = glow; g.fillRect(0, 0, W, H);
    g.fillStyle = "rgba(0,0,0,.22)"; for (let y = 0; y < H; y += 4) g.fillRect(0, y, W, 2);   // scanlines
  });
}
function screenMesh(w, h, sc, s, seed) {
  const t = screenTex(sc, w / h, seed), off = (sc || {}).mode === "off";
  const m = new THREE.MeshStandardMaterial({ color: "#050505", map: t, emissiveMap: t, emissive: "#ffffff", emissiveIntensity: off ? 0 : (s.glow ?? .9), roughness: .6, metalness: 0 });
  return new THREE.Mesh(new THREE.PlaneGeometry(w, h), m);
}
function screenLight(g, s, sc, x, y, z, w) {                          // the light a screen throws on the face in front of it
  if ((sc || {}).mode === "off" || (s.light ?? .8) <= 0) return;
  const c = new THREE.Color(s.lightColor || (sc || {}).fg || "#45ff7d").lerp(new THREE.Color("#ffffff"), .35);
  const p = new THREE.PointLight(c, (s.light ?? .8) * Math.max(.4, w / .34), s.lightDist ?? 2.6, 2); p.position.set(x, y, z + .45); g.add(p);
}

function monitor(s) {
  const g = new THREE.Group(), st = s.style || "crt", sc = s.screen || {}, seed = s.seed || 7;
  if (st === "flat") {
    const w = s.w ?? .55, h = w * .6, frame = std(s.body || "#141518", { roughness: .45 });
    const bez = rbox(w + .03, h + .03, .035, .008, frame); put(bez, 0, .12 + h / 2, 0); g.add(bez);
    const scr = screenMesh(w, h, sc, s, seed); put(scr, 0, .12 + h / 2, .0185); g.add(noCast(scr));
    g.add(put(bx(.05, .12, .03, frame), 0, .06, -.02)); g.add(put(rbox(.24, .015, .17, .006, frame), 0, .0075, 0));
    screenLight(g, s, sc, 0, .12 + h / 2, .02, w); g.userData.top = .12 + h + .015; return g;
  }
  if (st === "laptop") {
    const w = s.w ?? .32, d = w * .68, body = metal(s.body || "#9a9ca0", .4);
    g.add(put(rbox(w, .018, d, .006, body), 0, .009, 0));
    const lid = new THREE.Group(); lid.position.set(0, .018, -d / 2); lid.rotation.x = -THREE.MathUtils.degToRad(s.open ?? 105) + Math.PI / 2;
    lid.add(put(rbox(w, d * .95, .008, .005, body), 0, d * .95 / 2, -.004));
    const scr = screenMesh(w * .92, d * .82, sc, s, seed); put(scr, 0, d * .95 / 2, .0005); lid.add(noCast(scr)); g.add(lid);
    screenLight(g, s, sc, 0, .2, -d / 2 + .05, w); return g;
  }
  // a 1980s CRT: a deep beige body, a rounded bezel, the screen set back a little
  const w = s.w ?? .34, h = w * .75, D = s.d ?? w * 1.15, body = std(s.body || "#cfc8b6", { roughness: .62 });
  const fr = rbox(w + .08, h + .08, .06, .02, body); put(fr, 0, .05 + (h + .08) / 2, D / 2 - .03); g.add(fr);
  const back = rbox(w * .82, h * .82, D - .05, .04, body); put(back, 0, .05 + (h + .08) / 2 - .01, -.025); g.add(back);
  g.add(put(rbox(w * .6, .05, D * .7, .015, std(s.body || "#c4bca8", { roughness: .7 })), 0, .025, 0));   // the swivel foot
  const scr = screenMesh(w, h, sc, s, seed); put(scr, 0, .05 + (h + .08) / 2, D / 2 + .0012); g.add(noCast(scr));
  const led = new THREE.Mesh(new THREE.SphereGeometry(.005, 8, 6), new THREE.MeshStandardMaterial({ color: "#000", emissive: "#57ff7a", emissiveIntensity: 3 }));
  g.add(put(led, w / 2 - .005, .065, D / 2 + .002));
  screenLight(g, s, sc, 0, .05 + (h + .08) / 2, D / 2, w); g.userData.top = .05 + h + .08; return g;
}

function rack(s) {
  const g = new THREE.Group(), w = s.w ?? .6, h = s.h ?? 2.0, d = s.d ?? 1.0, n = s.units ?? 14, R = rnd(s.seed || 3);
  const leds = s.leds || ["#3ee86a", "#ffb547", "#57b6ff"], frame = metal(s.color || "#1b1d21", .55);
  g.add(put(bx(w, h, d, frame), 0, h / 2, 0));
  const t = canvasTex(512, Math.round(512 * h / w), (c, W, H) => {
    c.fillStyle = "#0b0c0e"; c.fillRect(0, 0, W, H);
    const uh = (H - 40) / n;
    for (let i = 0; i < n; i++) { const y = 20 + i * uh;
      c.fillStyle = i % 3 ? "#202227" : "#2a2d33"; c.fillRect(14, y + 3, W - 28, uh - 6);
      c.fillStyle = "#111"; for (let x = 30; x < W * .55; x += 9) c.fillRect(x, y + uh * .3, 5, uh * .4);   // vents
      for (let k = 0; k < 6; k++) if (R() > .3) { c.fillStyle = leds[Math.floor(R() * leds.length)]; c.shadowColor = c.fillStyle; c.shadowBlur = 8;
        c.beginPath(); c.arc(W * .62 + k * 26, y + uh / 2, 4.5, 0, 6.3); c.fill(); c.shadowBlur = 0; } }
  });
  const em = canvasTex(512, Math.round(512 * h / w), (c, W, H) => {          // only the LEDs glow
    c.fillStyle = "#000"; c.fillRect(0, 0, W, H); const R2 = rnd(s.seed || 3), uh = (H - 40) / n;
    for (let i = 0; i < n; i++) { const y = 20 + i * uh; for (let x = 30; x < W * .55; x += 9) R2();
      for (let k = 0; k < 6; k++) if (R2() > .3) { c.fillStyle = leds[Math.floor(R2() * leds.length)]; c.beginPath(); c.arc(W * .62 + k * 26, y + uh / 2, 4.5, 0, 6.3); c.fill(); } }
  });
  const face = new THREE.Mesh(new THREE.PlaneGeometry(w - .04, h - .06), new THREE.MeshStandardMaterial({ map: t, emissiveMap: em, emissive: "#ffffff", emissiveIntensity: s.glow ?? 2.2, roughness: .5, metalness: .3 }));
  g.add(put(face, 0, h / 2, d / 2 + .002));
  if (s.door !== false) g.add(noCast(put(new THREE.Mesh(new THREE.PlaneGeometry(w - .02, h - .03), new THREE.MeshPhysicalMaterial({ color: "#0a0c10", roughness: .08, transparent: true, opacity: .32, metalness: 0, clearcoat: 1 })), 0, h / 2, d / 2 + .02)));
  g.userData.top = h; return g;
}

function videowall(s) {
  const g = new THREE.Group(), rows = s.rows ?? 2, cols = s.cols ?? 3, w = s.w ?? .95, h = w * .5625, gap = s.gap ?? .05, list = s.screens || [{ mode: "graph" }];
  const frame = std("#0d0e10", { roughness: .4 });
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
    const i = r * cols + c, sc = list[i % list.length], x = (c - (cols - 1) / 2) * (w + gap), y = (r + .5) * (h + gap);
    g.add(put(bx(w + .02, h + .02, .04, frame), x, y, 0));
    g.add(noCast(put(screenMesh(w, h, sc, s, (s.seed || 11) + i), x, y, .0205)));
  }
  if ((s.light ?? 2) > 0) { const p = new THREE.PointLight(new THREE.Color(s.lightColor || (list[0] || {}).fg || "#7fb8ff"), s.light ?? 2, s.lightDist ?? 5, 2); p.position.set(0, rows * (h + gap) / 2, .6); g.add(p); }
  g.userData.top = rows * (h + gap); return g;
}

function keyboard(s) {
  const g = new THREE.Group(), w = s.w ?? .45, d = w * .36, c = s.color || "#d6cfbd";
  g.add(put(rbox(w, .025, d, .006, std(c, { roughness: .7 })), 0, .0125, 0));
  const t = canvasTex(512, Math.round(512 * d / w), (x, W, H) => { x.fillStyle = c; x.fillRect(0, 0, W, H);
    for (let r = 0; r < 5; r++) for (let k = 0; k < 15; k++) { x.fillStyle = "rgba(0,0,0,.18)"; x.fillRect(12 + k * (W - 24) / 15 + 1, 14 + r * (H - 24) / 5 + 2, (W - 24) / 15 - 3, (H - 24) / 5 - 4);
      x.fillStyle = "#e9e3d3"; x.fillRect(12 + k * (W - 24) / 15, 12 + r * (H - 24) / 5, (W - 24) / 15 - 4, (H - 24) / 5 - 5); } });
  g.add(noCast(put(new THREE.Mesh(new THREE.PlaneGeometry(w * .96, d * .9), new THREE.MeshStandardMaterial({ map: t, roughness: .6 })), 0, .0252, 0)));
  g.children[1].rotation.x = -Math.PI / 2; return g;
}

function cctvcam(s) {
  const g = new THREE.Group(), body = std(s.color || "#e4e2dc", { roughness: .45 }), dark = std("#151515", { roughness: .3 });
  g.add(put(bx(.08, .08, .02, body), 0, 0, -.01));                    // the wall plate
  const arm = put(bx(.03, .03, .14, body), 0, 0, .07); g.add(arm);
  const head = new THREE.Group(); head.position.set(0, -.01, .16); head.rotation.x = THREE.MathUtils.degToRad(s.tilt ?? 25);
  head.add(rbox(.1, .09, .24, .02, body)); head.add(put(new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, .02, 24), dark), 0, 0, .125)); head.children[1].rotation.x = Math.PI / 2;
  if (s.led !== false) head.add(put(new THREE.Mesh(new THREE.SphereGeometry(.006, 8, 6), new THREE.MeshStandardMaterial({ color: "#000", emissive: "#ff2a2a", emissiveIntensity: 4 })), .035, .03, .12));
  g.add(head); return g;
}

// ------------------------------------------------------------------ piece: a toy token for sand-table maps
function piece(s) {                                                   // ("seed" is taken and ignored: every token of a shape is the same)
  const g = new THREE.Group(), c = s.color || "#3c6fd1", L = s.len ?? .55, shape = s.shape || "jet";
  const mat = (col, o) => std(col, Object.assign({ roughness: .78, flatShading: true }, o));   // matte + faceted: a painted toy
  const m = mat(c), dk = mat(new THREE.Color(c).multiplyScalar(.62), { roughness: .8 });
  if (shape === "jet" || shape === "prop") {
    const r = L * (shape === "jet" ? .085 : .1);
    g.add(put(rbox(r * 2, r * 2, L, r * .9, m), 0, r, 0));                               // fuselage
    g.add(put(rbox(L * (shape === "jet" ? .92 : .9), r * .35, L * .2, r * .15, m), 0, r * .9, shape === "jet" ? -L * .02 : L * .12));   // wings
    g.add(put(rbox(L * .34, r * .3, L * .1, r * .12, m), 0, r * 1.6, -L * .44));        // tailplane
    g.add(put(rbox(r * .3, L * .18, L * .14, r * .12, dk), 0, r * 2.2, -L * .4));       // fin
    if (shape === "jet") for (const x of [-1, 1]) g.add(put(rbox(r * .9, r * .9, L * .2, r * .4, dk), x * r * 1.4, r * 1.6, -L * .3));   // rear engines
    else g.add(put(rbox(L * .3, r * .2, r * .2, r * .08, dk), 0, r, L * .52));          // propeller bar
  } else if (shape === "car") {
    g.add(put(rbox(L * .45, L * .16, L, L * .05, m), 0, L * .1, 0)); g.add(put(rbox(L * .4, L * .14, L * .5, L * .05, dk), 0, L * .24, -L * .05));
  } else if (shape === "tank") {
    g.add(put(rbox(L * .55, L * .18, L, L * .04, m), 0, L * .1, 0)); g.add(put(rbox(L * .36, L * .14, L * .42, L * .04, m), 0, L * .26, -L * .06));
    const gun = put(new THREE.Mesh(new THREE.CylinderGeometry(L * .025, L * .025, L * .55, 8), dk), 0, L * .27, L * .35); gun.rotation.x = Math.PI / 2; g.add(gun);
  } else if (shape === "chute") {
    const R = L * .5, cap = Math.PI * .42, y0 = L * .9, rimY = y0 + R * Math.cos(cap), rimR = R * Math.sin(cap);
    g.add(put(new THREE.Mesh(new THREE.SphereGeometry(R, 16, 8, 0, Math.PI * 2, 0, cap), mat(c, { side: THREE.DoubleSide })), 0, y0, 0));   // the canopy, seen from below too
    g.add(put(rbox(L * .12, L * .22, L * .08, L * .03, dk), 0, L * .12, 0));             // the pack
    const lm = new THREE.LineBasicMaterial({ color: "#3a3a3a" });                        // the lines run from the canopy's rim to the pack
    for (let a = 0; a < 4; a++) { const q = a / 4 * Math.PI * 2;
      g.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(Math.cos(q) * rimR, rimY, Math.sin(q) * rimR), new THREE.Vector3(0, L * .22, 0)]), lm)); }
  } else {                                                            // "marker": a cone-topped peg
    if (shape !== "marker") console.warn(`[threed] doc3d: piece "shape": "${shape}" - not one of jet / prop / car / tank / marker / chute (a marker is drawn)`);
    g.add(put(new THREE.Mesh(new THREE.CylinderGeometry(L * .12, L * .16, L * .5, 12), m), 0, L * .25, 0));
    g.add(put(new THREE.Mesh(new THREE.ConeGeometry(L * .18, L * .25, 12), m), 0, L * .62, 0));
  }
  return g;
}

// ------------------------------------------------------------------ trail: a flat line laid on the ground that draws itself
const L1 = 1;                                                       // layer 1 (engine.js): out of the AO + depth-of-field depth passes
function trail(s) {
  const g = new THREE.Group(), w = (s.width ?? .1) / 2, lift = s.lift ?? .03, pts = [];
  for (const p of s.points || []) {                                  // [x, z] pairs; a repeated point is dropped (no zero-length step)
    if (!Array.isArray(p) || !(isFinite(p[0]) && isFinite(p[1]))) continue;
    const v = new THREE.Vector2(+p[0], +p[1]); if (!pts.length || v.distanceTo(pts[pts.length - 1]) > 1e-6) pts.push(v);
  }
  const closed = !!s.closed && pts.length > 2; if (closed && pts[0].distanceTo(pts[pts.length - 1]) > 1e-6) pts.push(pts[0].clone());
  if (pts.length < 2) console.warn(`[threed] doc3d: trail${s.id ? ` "${s.id}"` : ""} needs 2+ "points" [[x, z], ...] - nothing is drawn`);
  const mat = new THREE.MeshBasicMaterial({ color: s.color || "#c8312c", transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, side: THREE.DoubleSide, fog: false });
  const geo = new THREE.BufferGeometry(), mesh = new THREE.Mesh(geo, mat);
  mesh.userData.noCast = true; mesh.frustumCulled = false; mesh.renderOrder = 5; mesh.layers.set(L1); g.add(mesh);   // drawn after water / glass
  let built = false, total = 0;
  function build() {                                                 // once, on the set's first frame (its ground exists by then)
    built = true; if (pts.length < 2) return;
    let root = g; while (root.parent) root = root.parent;
    const G = root.userData.ground, yAt = (x, z) => (G ? G.heightAt(x, z) : 0) + lift;   // sets.js: a diorama's terrain / a map's land; else y 0
    const samp = [];                                                 // every ~.12 m, so the line follows the hills
    for (let i = 0; i < pts.length - 1; i++) { const a = pts[i], b = pts[i + 1], n = Math.max(1, Math.ceil(a.distanceTo(b) / .12));
      for (let k = 0; k < n; k++) samp.push(a.clone().lerp(b, k / n)); }
    samp.push(pts[pts.length - 1].clone());
    g.updateWorldMatrix(true, false); const inv = g.matrixWorld.clone().invert(), v = new THREE.Vector3();   // set coordinates, wherever "at" put it
    const pos = [], idx = [], N = samp.length;
    for (let i = 0; i < N; i++) {
      const p = samp[i], nxt = samp[i + 1] || (closed ? samp[1] : p), prv = samp[i - 1] || (closed ? samp[N - 2] : p);   // a closed outline joins seamlessly
      const d = nxt.clone().sub(prv); if (d.lengthSq() < 1e-12) d.set(1, 0); d.normalize(); const nx = -d.y * w, nz = d.x * w;
      for (const e of [1, -1]) { const x = p.x + e * nx, z = p.y + e * nz; v.set(x, yAt(x, z), z).applyMatrix4(inv); pos.push(v.x, v.y, v.z); }   // each edge on its own ground (side slopes)
      if (i < N - 1) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    }
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); geo.setIndex(idx); geo.computeVertexNormals(); total = idx.length;
  }
  g.userData.setProgress = k => { if (!built) build(); geo.setDrawRange(0, Math.floor(total * Math.max(0, Math.min(1, k)) / 6) * 6); };   // act "draw"
  g.userData.life = () => { if (!built) { build(); geo.setDrawRange(0, total); } };   // sets.js runs it every frame: no draw act = the whole line
  g.userData.fadeTo = k => { g.scale.setScalar(g.userData.s0 || 1); mat.opacity = k; };   // "show" / "hide" fade it (a "show" never scales it)
  g.userData.trail = true;                                           // sets.js: a diorama's blast damage skips it (its "at" is not where it lies)
  return g;
}

Object.assign(KIT, { monitor, rack, videowall, keyboard, cctvcam, piece, trail });

// ------------------------------------------------------------------ overlay hook: running clocks ([data-clock])
const pad = (n, k = 2) => String(Math.floor(n)).padStart(k, "0");
function clocks(t) {
  for (const el of document.querySelectorAll("[data-clock]")) {
    const at = +(el.dataset.at || 0), s0 = +(el.dataset.clock || 0), fps = +(el.dataset.ff || 0), v = s0 + Math.max(0, t - at);
    const txt = `${pad(v / 3600 % 24)}:${pad(v / 60 % 60)}:${pad(v % 60)}` + (fps ? ":" + pad((v % 1) * fps) : "");
    if (el._t !== txt) { el.textContent = txt; el._t = txt; }
  }
}
// the page's timeline (window.__timelines = {main: {seek}}) is created by engine.js at the end of its load: wrap its seek when it is set
let TL;
Object.defineProperty(window, "__timelines", { configurable: true, get: () => TL, set: v => {
  if (v && v.main && typeof v.main.seek === "function" && !v.main._extras) {
    const seek = v.main.seek.bind(v.main); v.main.seek = function (t, ...r) { const o = seek(t, ...r); clocks(+t); return o; }; v.main._extras = true;
  }
  TL = v;
} });
