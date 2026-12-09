// doc3d CASE FILE sets: realistic lamp-lit interiors at night ("room" with the new keys), an airliner cabin ("room" + "shape":
// "cabin") and night exteriors ("street": wet asphalt, fog, rain, street lamps, building facades). PBR textures are Poly Haven
// CC0 (assets/tex, fetched by the build); every light you see in frame is a real light (shadows, its pool, its cone in the haze).
// The real cabin (cabin.js) and the facades with depth (facades.js) are the defaults; "style": "tube" / "flat" = the first versions.
// Floors, street ground and sidewalks are tagged as mirror surfaces (engine.js "mirror": wet asphalt / polished floors reflect).
import * as THREE from "three";
import { pbr, boxUV, std, metal, canvasTex, cone, sign3d } from "./kit.js";
import { cabin2 } from "./cabin.js";
import { facade2 } from "./facades.js";

const DEG = THREE.MathUtils.degToRad;
function rng(seed) { let a = (seed >>> 0) || 1; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const put = (m, x, y, z, cast) => { m.position.set(x, y, z); if (cast) m.castShadow = true; return m; };
const glow = (c, k) => new THREE.MeshStandardMaterial({ color: "#000", emissive: c, emissiveIntensity: k, roughness: 1 });

// ------------------------------------------------------------------ rain: streaks falling through a box, brighter near the lamps
export function rain(o, lampsAt = []) {
  const n = o.n ?? 4000, a = o.area || [-8, 0, -8, 8, 7, 8], R = rng(o.seed ?? 5);
  const pos = new Float32Array(n * 6), ph = new Float32Array(n * 2), end = new Float32Array(n * 2);
  for (let i = 0; i < n; i++) { const x = a[0] + (a[3] - a[0]) * R(), z = a[2] + (a[5] - a[2]) * R(), p = R();
    for (let k = 0; k < 2; k++) { pos.set([x, 0, z], (i * 2 + k) * 3); ph[i * 2 + k] = p; end[i * 2 + k] = k; } }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("ph", new THREE.BufferAttribute(ph, 1)); g.setAttribute("e", new THREE.BufferAttribute(end, 1));
  const L = lampsAt.slice(0, 6); while (L.length < 6) L.push([0, -999, 0]);
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
    uniforms: { t: { value: 0 }, top: { value: a[4] }, bot: { value: a[1] }, speed: { value: o.speed ?? 9 }, len: { value: o.len ?? .35 }, wind: { value: new THREE.Vector2(...(o.wind || [.12, .05])) },
      color: { value: new THREE.Color(o.color || "#c9d6e6") }, alpha: { value: o.alpha ?? .09 }, lamps: { value: L.map(p => new THREE.Vector3(...p)) }, near: { value: o.glow ?? 3.5 } },
    vertexShader: `attribute float ph, e; uniform float t, top, bot, speed, len, near; uniform vec2 wind; uniform vec3 lamps[6]; varying float vA;
      void main(){ float h = top - bot; float y = top - mod(ph * h * 7.31 + t * speed, h); vec3 p = position; p.y = y + e * len; p.x += (top - p.y) * wind.x; p.z += (top - p.y) * wind.y;
        float l = 0.; for (int i = 0; i < 6; i++) { vec3 d = p - lamps[i]; l += exp(-dot(d, d) / (near * near)); }
        vA = (1. - e * .8) * (.12 + 4. * l); gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.); }`,
    fragmentShader: "uniform vec3 color; uniform float alpha; varying float vA; void main(){ float a = alpha * vA; gl_FragColor = vec4(color * a, a); }" });
  const ls = new THREE.LineSegments(g, m); ls.layers.set(1); ls.frustumCulled = false; ls.userData.rain = m; return ls;
}

// a night window pane: deep blue, a few far lit windows, haze
function nightTex(o = {}) {
  return canvasTex(512, 512, (c, W, H) => {
    const gr = c.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, o.top || "#0b1424"); gr.addColorStop(1, o.bottom || "#1a2638"); c.fillStyle = gr; c.fillRect(0, 0, W, H);
    if (o.city !== false) { const R = rng(o.seed ?? 3);
      for (let b = 0; b < 7; b++) { const bx = R() * W, bw = 40 + R() * 90, bh = H * (.3 + R() * .5); c.fillStyle = `rgba(6,10,16,${.6 + R() * .3})`; c.fillRect(bx, H - bh, bw, bh);
        for (let y = H - bh + 10; y < H - 8; y += 16) for (let x = bx + 6; x < bx + bw - 8; x += 13) if (R() < .22) { c.fillStyle = `rgba(255,${190 + R() * 40 | 0},${110 + R() * 50 | 0},${.35 + R() * .5})`; c.fillRect(x, y, 6, 8); } } }
    const fg = c.createLinearGradient(0, H * .55, 0, H); fg.addColorStop(0, "rgba(40,55,75,0)"); fg.addColorStop(1, "rgba(40,55,75,.55)"); c.fillStyle = fg; c.fillRect(0, 0, W, H);
  });
}
// a DAYLIGHT pane (a window "day": true, or any window of a room with a "sun"): a warm sky, the sun's haze, a far tree line and
// roofs - "top" / "bottom" (sky colours), "trees": false, "treeColor", "sunAt": [u, v] (0..1 on the pane), "seed"
function dayTex(o = {}) {
  return canvasTex(512, 512, (c, W, H) => {
    const gr = c.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, o.top || "#a9c4da"); gr.addColorStop(.62, o.bottom || "#f4dcb2"); gr.addColorStop(1, o.ground || "#a99470");
    c.fillStyle = gr; c.fillRect(0, 0, W, H);
    const [su, sv] = o.sunAt || [.75, .35], sg = c.createRadialGradient(su * W, sv * H, 4, su * W, sv * H, W * .55);
    sg.addColorStop(0, "rgba(255,244,214,.95)"); sg.addColorStop(.25, "rgba(255,226,170,.45)"); sg.addColorStop(1, "rgba(255,220,160,0)"); c.fillStyle = sg; c.fillRect(0, 0, W, H);
    const R = rng(o.seed ?? 4);
    if (o.roofs !== false) for (let b = 0; b < 5; b++) { const bx = R() * W, bw = 50 + R() * 110, bh = H * (.12 + R() * .16); c.fillStyle = `rgba(${120 + R() * 40 | 0},${104 + R() * 30 | 0},${88 + R() * 20 | 0},.85)`; c.fillRect(bx, H * .78 - bh, bw, bh); }
    if (o.trees !== false) { c.fillStyle = o.treeColor || "rgba(62,76,48,.92)";
      for (let x = -10; x < W + 10; x += 5) { const hh = H * (.2 + .08 * Math.sin(x * .021 + R() * .6) + .05 * Math.sin(x * .093) + R() * .035); c.beginPath(); c.arc(x, H - hh, 9 + R() * 9, 0, 7); c.fill(); c.fillRect(x - 6, H - hh, 12, hh); } }
    const fg = c.createLinearGradient(0, H * .5, 0, H); fg.addColorStop(0, "rgba(255,236,200,0)"); fg.addColorStop(1, "rgba(255,236,200,.35)"); c.fillStyle = fg; c.fillRect(0, 0, W, H);
  });
}
// a wall (or a run of it) minus its openings -> rectangles [u0, u1, y0, y1]
function pieces(len, h, holes) {
  const out = [], hs = [...holes].sort((a, b) => a.at - b.at); let u = -len / 2;
  for (const o of hs) { const a = o.at - o.w / 2, b = o.at + o.w / 2; if (a > u) out.push([u, a, 0, h]); out.push([a, b, 0, o.sill ?? 0]); out.push([a, b, (o.sill ?? 0) + o.h, h]); u = b; }
  if (u < len / 2) out.push([u, len / 2, 0, h]);
  return out.filter(r => r[1] - r[0] > 1e-3 && r[3] - r[2] > 1e-3);
}

// ------------------------------------------------------------------ ROOM (CASE FILE): a lamp-lit interior at night
export async function interior(id, spec, ctx, H) {
  if (spec.shape === "cabin") return spec.style === "tube" ? cabin(id, spec, ctx, H) : cabin2(id, spec, ctx, H);
  const scene = new THREE.Scene(), set = { id, scene, items: {}, acts: [], fx: [], anchors: Object.assign({}, spec.anchors || {}) };
  const [w, d, h] = spec.size || [8, 6, 3];
  scene.background = new THREE.Color(spec.bg || "#030405"); scene.environment = ctx.ENV; set.env = spec.env ?? .16;
  scene.fog = new THREE.FogExp2(spec.fogColor || "#0e0f12", spec.haze ?? .03);
  const floorM = await pbr(ctx, spec.floor ?? "#3a2c22", { size: 1.4, rough: 1 });
  const floor = new THREE.Mesh(boxUV(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), 1), floorM); floor.receiveShadow = true; scene.add(floor); floor.userData.mirror = { kind: "floor" };
  const wallM = await pbr(ctx, spec.wall ?? "#5d564c", { size: 2.2 }), th = .14;
  const which = spec.walls || ["back", "left", "right"];
  const WIN = (spec.windows || []).map(o => Object.assign({ wall: "back", at: 0, w: 1.2, h: 1.5, sill: .95 }, o));
  const ws = spec.wainscot ? Object.assign({ h: 1.0 }, spec.wainscot) : null, wsM = ws ? await pbr(ctx, ws.tex ?? ws.color ?? "#3a2618", { size: 1.2, rough: .9 }) : null;
  const trim = std(spec.trim || "#1a1410", { roughness: .6 });
  for (const side of which) {
    const along = side === "back" || side === "front" ? w : d, holes = WIN.filter(o => o.wall === side).concat((spec.doors || []).filter(o => o.wall === side).map(o => Object.assign({ sill: 0, h: 2.1, w: .95, door: true }, o)));
    // a box on that wall: [u0, u1] along it, [y0, y1] up, "depth" thick, its centre "off" metres in front of the wall's inner face
    // (negative = inside the wall). back: inner face z = -d/2, front: z = d/2, left: x = -w/2, right: x = w/2; u runs along x / z.
    const place = (u0, u1, y0, y1, depth, off) => {
      const len = u1 - u0, hh = y1 - y0, uc = (u0 + u1) / 2, yc = (y0 + y1) / 2;
      if (side === "back") return new THREE.BoxGeometry(len, hh, depth).translate(uc, yc, -d / 2 + off);
      if (side === "front") return new THREE.BoxGeometry(len, hh, depth).translate(uc, yc, d / 2 - off);
      return new THREE.BoxGeometry(depth, hh, len).translate(side === "left" ? -w / 2 + off : w / 2 - off, yc, uc);
    };
    for (const [u0, u1, y0, y1] of pieces(along, h, holes)) {
      const m = new THREE.Mesh(boxUV(place(u0, u1, y0, y1, th, -th / 2), 1), wallM); m.receiveShadow = m.castShadow = true; scene.add(m);
      if (y0 < .001) scene.add(new THREE.Mesh(place(u0, u1, 0, .11, .03, .015), trim));
      if (ws && y0 < ws.h) { const top = Math.min(ws.h, y1); if (top - y0 > .02) { const p = new THREE.Mesh(boxUV(place(u0, u1, y0, top, .025, .0125), 1), wsM); p.receiveShadow = true; scene.add(p);
        if (top >= ws.h - 1e-3) scene.add(new THREE.Mesh(place(u0, u1, ws.h - .02, ws.h + .03, .05, .025), trim)); } }
    }
    for (const o of holes) {                                        // window: a frame, mullions, the night beyond, blinds
      if (o.door) continue;
      const fr = std(o.frame || "#1d1a17", { roughness: .5 }), u = o.at, y0 = o.sill, y1 = o.sill + o.h, k = .06;
      for (const [a, b, c2, e] of [[u - o.w / 2, u + o.w / 2, y0, y0 + k], [u - o.w / 2, u + o.w / 2, y1 - k, y1], [u - o.w / 2, u - o.w / 2 + k, y0, y1], [u + o.w / 2 - k, u + o.w / 2, y0, y1],
        [u - .02, u + .02, y0, y1], [u - o.w / 2, u + o.w / 2, (y0 + y1) / 2 - .02, (y0 + y1) / 2 + .02]]) scene.add(new THREE.Mesh(place(a, b, c2, e, .08, -th / 2), fr));
      const sill = new THREE.Mesh(place(u - o.w / 2 - .06, u + o.w / 2 + .06, y0 - .04, y0, .22, .04), trim); scene.add(sill);
      const day = o.day ?? !!spec.sun;
      const glass = new THREE.Mesh(new THREE.PlaneGeometry(o.w, o.h), new THREE.MeshBasicMaterial({ map: day ? dayTex(o) : nightTex(o), color: new THREE.Color(o.glow || "#ffffff").multiplyScalar(o.glowInt ?? (day ? 1.6 : .5)), fog: false }));
      if (side === "back") { glass.position.set(u, (y0 + y1) / 2, -d / 2 - th * .6); }
      else if (side === "front") { glass.position.set(u, (y0 + y1) / 2, d / 2 + th * .6); glass.rotation.y = Math.PI; }
      else { glass.position.set(side === "left" ? -w / 2 - th * .6 : w / 2 + th * .6, (y0 + y1) / 2, u); glass.rotation.y = side === "left" ? Math.PI / 2 : -Math.PI / 2; }
      scene.add(glass);
      if (o.blinds) { const n = Math.round(o.h / .05 * o.blinds), sl = std(o.blindColor || "#cfc6b2", { roughness: .7 });
        for (let i = 0; i < n; i++) { const yy = y1 - .03 - i * .05; const s = new THREE.Mesh(place(u - o.w / 2 + .05, u + o.w / 2 - .05, yy - .004, yy, .045, .05), sl); s.castShadow = true; scene.add(s); } }
    }
  }
  if (spec.ceiling) { const cm = await pbr(ctx, spec.ceiling === true ? "#2a2724" : spec.ceiling, { size: 2 });
    const c = new THREE.Mesh(boxUV(new THREE.PlaneGeometry(w, d).rotateX(Math.PI / 2), 1), cm); c.position.y = h; c.receiveShadow = true; scene.add(c); }
  scene.add(new THREE.HemisphereLight(spec.fillColor || "#8394a8", spec.fillGround || "#2a2018", spec.fill ?? .05));
  if (spec.moon) { const mo = Object.assign({ int: .35, color: "#7f9cc8", dir: [0, 3, -6] }, spec.moon === true ? {} : spec.moon);
    const L = new THREE.DirectionalLight(mo.color, mo.int); L.position.set(...mo.dir); L.target.position.set(0, 0, 0); L.castShadow = true; L.shadow.mapSize.set(1024, 1024); L.shadow.bias = -.0004; L.shadow.normalBias = .03;   // (no acne on layered cloth)
    const sc = L.shadow.camera; sc.left = -w; sc.right = w; sc.top = h * 2; sc.bottom = -h; scene.add(L, L.target); }
  if (spec.sun) {                                                     // DAYLIGHT: a warm sun through the windows (hard shadows of the
    const su = Object.assign({ int: 3.2, color: "#ffd8a0", shafts: .06 }, spec.sun === true ? {} : spec.sun);   // frames + blinds on the floor) + light shafts
    const w0 = WIN[0] || { wall: "back", at: 0 }, out = { back: [0, 0, -1], front: [0, 0, 1], left: [-1, 0, 0], right: [1, 0, 0] }[w0.wall] || [0, 0, -1];
    const dir = new THREE.Vector3(...(su.dir || [out[0] * 6 + (out[2] ? -2.2 : 0), 3.6, out[2] * 6 + (out[0] ? 2.2 : 0)])).normalize();
    const L = new THREE.DirectionalLight(su.color, su.int); L.position.copy(dir).multiplyScalar(Math.max(w, d) * 1.5); L.target.position.set(0, 0, 0);
    L.castShadow = true; L.shadow.mapSize.set(2048, 2048); L.shadow.bias = -.0004; L.shadow.normalBias = .03; L.shadow.radius = su.softness ?? 3;
    const sc = L.shadow.camera, R0 = Math.max(w, d, h) * 1.2; sc.left = -R0; sc.right = R0; sc.top = R0; sc.bottom = -R0; sc.near = .5; sc.far = Math.max(w, d) * 4;
    scene.add(L, L.target);
    if (su.shafts > 0) for (const o of WIN) {                          // a soft cone of sunlit haze from each window, along the sun
      const y = o.sill + o.h / 2, c = o.wall === "back" ? [o.at, y, -d / 2] : o.wall === "front" ? [o.at, y, d / 2] : [o.wall === "left" ? -w / 2 : w / 2, y, o.at];
      const len = su.shaftLen ?? Math.max(w, d) * .9, from = new THREE.Vector3(...c).addScaledVector(dir, .25), to = from.clone().addScaledVector(dir, -len);
      scene.add(H.beam({ from: from.toArray(), to: to.toArray(), radius0: Math.max(o.w, o.h) * .45, radius: Math.max(o.w, o.h) * .7, len, alpha: su.shafts, color: su.color }));
    }
  }
  const lampPos = [];
  for (const lp of spec.lamps || []) {                                // ceiling lamps: the pool of light + a soft bounce off the floor
    const o = Object.assign({ kind: "pendant", drop: .7 }, lp), at = o.at.length === 3 ? o.at : [o.at[0], null, o.at[1]];
    if (o.kind === "pendant") {
      const { makeProp } = await import("./props.js");
      const g = await makeProp(Object.assign({}, o, { kind: "pendant" }), ctx);
      const by = at[1] ?? (h - o.drop - .12); g.position.set(at[0], by, at[2]); g.traverse(m => { if (m.isMesh) { m.castShadow = !m.userData.noCast; m.receiveShadow = true; } }); scene.add(g);
      lampPos.push([at[0], by, at[2]]);
    } else {                                                         // a recessed / track spot: a small lit disc at the ceiling + the light
      const y = at[1] ?? h - .02, to = o.to || [at[0], 0, at[2]];
      const disc = new THREE.Mesh(new THREE.CylinderGeometry(.07, .07, .02, 24), glow(o.color || "#ffe2b8", 6)); disc.position.set(at[0], y, at[2]); scene.add(disc);
      const s = new THREE.SpotLight(o.color || "#ffd9a8", o.int ?? 40, o.dist ?? 14, DEG(o.angle ?? 32), o.pen ?? .55, 2); s.position.set(at[0], y - .03, at[2]); s.target.position.set(...to);
      if (o.shadow !== false) { s.castShadow = true; s.shadow.mapSize.set(1024, 1024); s.shadow.bias = -.0002; s.shadow.normalBias = .015; s.shadow.radius = 5; s.shadow.blurSamples = 10; }
      scene.add(s, s.target); if ((o.cone ?? .08) > 0) scene.add(cone([at[0], y - .03, at[2]], to, { angle: o.angle ?? 32, alpha: o.cone ?? .08, color: o.color || "#ffd9a8" }));
      lampPos.push([at[0], y, at[2]]);
    }
    if ((o.bounce ?? .5) > 0) { const b = new THREE.PointLight(o.bounceColor || "#c99a6a", o.bounce ?? .5, o.bounceDist ?? 5, 2); b.position.set(at[0], .35, at[2]); scene.add(b); }
  }
  await H.addItems(set, spec, ctx, null);
  if (spec.dust !== false) scene.add(H.dust(Object.assign({ area: [-w / 2, 0, -d / 2, w / 2, h, d / 2], n: 700, size: 7, alpha: .28, color: "#ffe6c2" }, spec.dust || {}), ctx));
  if (spec.rain) scene.add(rain(spec.rain, lampPos));
  H.addEffects(set, spec, ctx);
  set.acts = spec.acts || [];
  set.anchor = n => set.anchors[n] || (set.items[n] ? (() => { const b = new THREE.Box3().setFromObject(set.items[n]); const c = b.getCenter(new THREE.Vector3()); return [c.x, b.max.y * .9, c.z]; })() : null);
  set.update = (t) => { H.applyActs(set, t, ctx); scene.traverse(o => { if (o.userData.dust) o.userData.dust.uniforms.t.value = t; if (o.userData.rain) o.userData.rain.uniforms.t.value = t; }); };
  set.dof = spec.dof || { aperture: 1.6, maxblur: 10 };
  return set;
}

// ------------------------------------------------------------------ an airliner cabin at night: the tube, seat rows, small dark windows,
// overhead bins with reading lights, dim cove light; "aft": {"open": true} = the rear door open on the stairs, rain beyond (nose = -z)
async function cabin(id, spec, ctx, H) {
  const scene = new THREE.Scene(), set = { id, scene, items: {}, acts: [], fx: [], anchors: Object.assign({}, spec.anchors || {}) };
  const d = (spec.size || [3.5, 14, 2.1])[1], R = spec.radius ?? 1.95, top = spec.height ?? 2.12, cy = top - R, half = Math.sqrt(R * R - cy * cy);
  scene.background = new THREE.Color(spec.bg || "#020304"); scene.environment = ctx.ENV; set.env = spec.env ?? .12;
  scene.fog = new THREE.FogExp2(spec.fogColor || "#0d0e10", spec.haze ?? .025);
  const shellM = std(spec.wall || "#cfc6b4", { roughness: .62, side: THREE.BackSide });
  const tube = new THREE.Mesh(new THREE.CylinderGeometry(R, R, d, 72, 1, true), shellM); tube.rotation.x = Math.PI / 2; tube.position.y = cy; tube.receiveShadow = true; scene.add(tube);
  if (spec.hull !== false) {                                         // the fuselage seen from outside (aft / exterior shots): dark painted metal
    const hm = std(spec.hullColor || "#2b2e33", { roughness: .38, metalness: .55 });
    const hull = new THREE.Mesh(new THREE.CylinderGeometry(R + .07, R + .07, d, 72, 1, true), hm); hull.rotation.x = Math.PI / 2; hull.position.y = cy; hull.castShadow = true; scene.add(hull);
  }
  const carpet = await pbr(ctx, spec.floor ?? { tex: "dirty_carpet", color: "#6a5a4a" }, { size: 1.2, rough: 1 });
  const fl = new THREE.Mesh(boxUV(new THREE.PlaneGeometry(half * 2, d).rotateX(-Math.PI / 2), 1), carpet); fl.receiveShadow = true; scene.add(fl);
  const under = new THREE.Mesh(new THREE.PlaneGeometry(half * 2, d).rotateX(Math.PI / 2), std("#15171a", { roughness: .8 })); under.position.y = -.02; scene.add(under);
  for (const ze of [-d / 2, d / 2]) { const s = new THREE.Shape(), a0 = Math.asin(-cy / R); s.moveTo(-half, -.02);
    for (let k = 0; k <= 32; k++) { const a = Math.PI - a0 + k / 32 * (Math.PI + 2 * a0); s.lineTo(Math.cos(a) * (R + .07), cy + Math.sin(a) * (R + .07)); } s.lineTo(half, -.02);
    const m = new THREE.Mesh(new THREE.ShapeGeometry(s, 16), std(spec.hullColor || "#2b2e33", { roughness: .5, metalness: .4, side: THREE.DoubleSide })); m.position.z = ze; scene.add(m); }
  const z0 = -d / 2 + .8, z1 = d / 2 - .9, pitch = spec.windowPitch ?? .51, wy = spec.windowY ?? 1.12;
  const winM = new THREE.MeshBasicMaterial({ map: nightTex({ city: false, top: "#03060b", bottom: "#0b1320" }), color: new THREE.Color("#ffffff").multiplyScalar(spec.windowGlow ?? .7), fog: false });
  const bez = std(spec.bezel || "#b8af9c", { roughness: .55 }), shadeM = std("#ddd5c4", { roughness: .7 });
  const rr = (w, h, r) => { const s = new THREE.Shape(); s.moveTo(-w / 2 + r, -h / 2); s.lineTo(w / 2 - r, -h / 2); s.quadraticCurveTo(w / 2, -h / 2, w / 2, -h / 2 + r); s.lineTo(w / 2, h / 2 - r); s.quadraticCurveTo(w / 2, h / 2, w / 2 - r, h / 2); s.lineTo(-w / 2 + r, h / 2); s.quadraticCurveTo(-w / 2, h / 2, -w / 2, h / 2 - r); s.lineTo(-w / 2, -h / 2 + r); s.quadraticCurveTo(-w / 2, -h / 2, -w / 2 + r, -h / 2); return s; };
  const ring = rr(.3, .4, .1); ring.holes.push(rr(.22, .32, .08));
  const ringG = new THREE.ShapeGeometry(ring, 8), paneG = new THREE.ShapeGeometry(rr(.22, .32, .08), 8);
  for (let z = z0; z <= z1; z += pitch) for (const sx of [-1, 1]) {
    const yy = wy - cy, x = sx * Math.sqrt(R * R - yy * yy), nrm = new THREE.Vector3(-x, -yy, 0).normalize();
    const g = new THREE.Group(); g.position.set(x + nrm.x * .012, wy + nrm.y * .012, z); g.lookAt(g.position.clone().add(nrm)); scene.add(g);
    g.add(new THREE.Mesh(ringG, bez)); const p = new THREE.Mesh(paneG, winM); p.position.z = -.008; g.add(p);
    if (spec.shades !== false && ((z * 7.3) % 1 + 1) % 1 < .35) { const sh = new THREE.Mesh(new THREE.PlaneGeometry(.22, .14), shadeM); sh.position.set(0, .09, .002); g.add(sh); }
  }
  const binM = std(spec.bins || "#ddd6c6", { roughness: .5 }), dark = std("#24211d", { roughness: .7 });
  for (const sx of [-1, 1]) {
    const bin = new THREE.Mesh(new THREE.BoxGeometry(.6, .36, d - 1.2), binM); bin.position.set(sx * (half - .62), 1.74, 0); bin.rotation.z = sx * -.18; bin.castShadow = bin.receiveShadow = true; scene.add(bin);
    const psu = new THREE.Mesh(new THREE.BoxGeometry(.5, .03, d - 1.2), dark); psu.position.set(sx * (half - .66), 1.545, 0); psu.rotation.z = sx * -.18; scene.add(psu);
    for (let z = -d / 2 + 1; z < d / 2 - 1; z += 1.45) { const ln = new THREE.Mesh(new THREE.BoxGeometry(.61, .37, .01), dark); ln.position.set(sx * (half - .62), 1.74, z); ln.rotation.z = sx * -.18; scene.add(ln); }
    const cove = new THREE.Mesh(new THREE.BoxGeometry(.04, .03, d - 1.4), glow(spec.cove || "#ffe4bd", spec.coveGlow ?? 1.4)); cove.position.set(sx * (half - .95), 1.94, 0); scene.add(cove);
  }
  for (let z = -d / 2 + 1.5; z < d / 2 - 1; z += 2.6) { const p = new THREE.PointLight(spec.cove || "#ffe0b4", spec.cabinLight ?? .9, 4.5, 2); p.position.set(0, 1.85, z); scene.add(p); }
  scene.add(new THREE.HemisphereLight("#9fb0c6", "#2b2118", spec.fill ?? .05));
  // seat rows: two blocks of 3 either side of the aisle, facing the nose (-z)
  const { makeProp } = await import("./props.js");
  const rows = spec.rows || { n: 10, from: -d / 2 + 1.6, pitch: .86 }, aisle = spec.aisle ?? .52;
  for (let i = 0; i < (rows.n ?? 10); i++) for (const sx of [-1, 1]) {
    const z = (rows.from ?? -d / 2 + 1.6) + i * (rows.pitch ?? .86);
    if ((rows.skip || []).includes(i)) continue;
    const sr = await makeProp({ kind: "seats", n: 3, color: rows.color, cover: rows.cover }, ctx);
    sr.position.set(sx * (aisle / 2 + .76), 0, z); sr.rotation.y = Math.PI; sr.traverse(m => { if (m.isMesh) { m.castShadow = m.receiveShadow = true; } }); scene.add(sr);
  }
  // the ends: a bulkhead (nose side) and the aft wall with the door to the stairs
  const endShape = (zEnd, door) => { const s = new THREE.Shape(); const a0 = Math.asin(-cy / R); s.moveTo(-half, 0);
    for (let k = 0; k <= 48; k++) { const a = Math.PI - a0 - k / 48 * (Math.PI - 2 * a0); s.lineTo(Math.cos(a) * R, cy + Math.sin(a) * R); } s.lineTo(-half, 0);
    if (door) { const hp = new THREE.Path(); hp.moveTo(-door.w / 2, 0.02); hp.lineTo(door.w / 2, .02); hp.lineTo(door.w / 2, door.h); hp.lineTo(-door.w / 2, door.h); hp.lineTo(-door.w / 2, .02); s.holes.push(hp); }
    const geo = new THREE.ShapeGeometry(s, 24), inward = zEnd < 0;                     // its +z face looks into the cabin at the nose, out of it at the tail
    const inner = new THREE.Mesh(geo, std(spec.endWall || "#bdb3a0", { roughness: .65, side: inward ? THREE.FrontSide : THREE.BackSide }));
    const outer = new THREE.Mesh(geo, std(spec.hullColor || "#2b2e33", { roughness: .38, metalness: .55, side: inward ? THREE.BackSide : THREE.FrontSide }));
    for (const m of [inner, outer]) { m.position.z = zEnd; m.receiveShadow = true; scene.add(m); } };
  endShape(-d / 2, null);
  const aft = spec.aft || {}, door = aft.open ? { w: aft.w ?? .9, h: aft.h ?? 1.85 } : null;
  endShape(d / 2, door);
  if (door && spec.tail !== false) {                                // the tail cone: tapering and sweeping up, open underneath where the stair hangs
    const L = spec.tailLen ?? 5.5, N = 18, S = 72, R2 = R + .07, pos = [], idx = [], open = DEG(spec.tailOpen ?? 30);
    for (let k = 0; k <= N; k++) { const u = k / N, r = R2 * (1 - .8 * Math.pow(u, 1.1)), yc = cy + (R2 - r) * .92;
      for (let j = 0; j <= S; j++) { const a = j / S * Math.PI * 2; pos.push(Math.cos(a) * r, yc + Math.sin(a) * r, d / 2 + u * L); } }
    for (let k = 0; k < N; k++) for (let j = 0; j < S; j++) { const a = (j + .5) / S * Math.PI * 2;
      if (Math.abs(a - Math.PI * 1.5) < open && k / N < .6) continue;
      const p = k * (S + 1) + j, q = p + S + 1; idx.push(p, q, p + 1, p + 1, q, q + 1); }
    const tg = new THREE.BufferGeometry(); tg.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); tg.setIndex(idx); tg.computeVertexNormals();
    const tail = new THREE.Mesh(tg, std(spec.hullColor || "#2b2e33", { roughness: .38, metalness: .55, side: THREE.DoubleSide })); tail.castShadow = tail.receiveShadow = true; scene.add(tail);
  }
  const lampPos = [];
  if (door) {                                                        // the airstair going down into the night, wet and cold-lit
    const st = new THREE.Group(); st.position.set(0, 0, d / 2); scene.add(st); set.items.stairs = st;      // acts: {"target": "stairs", "do": "rotate", "axis": "x", "from": -37.6, "to": 0}
    st.rotation.x = THREE.MathUtils.degToRad(aft.stairs ?? 0);
    const stM = metal("#5b5d60", .45), n = 10;
    for (let i = 0; i < n; i++) { const tr = new THREE.Mesh(new THREE.BoxGeometry(door.w - .06, .04, .3), stM); tr.position.set(0, -i * .2 - .02, .15 + i * .26); tr.castShadow = tr.receiveShadow = true; st.add(tr); }
    for (const x of [-door.w / 2 + .02, door.w / 2 - .02]) { const rail = new THREE.Mesh(new THREE.CylinderGeometry(.02, .02, 3.2, 8), stM); rail.position.set(x, -.4 + .9, 1.3); rail.rotation.x = DEG(52); st.add(rail); }
    const cold = new THREE.SpotLight(aft.light || "#9fb6d6", aft.int ?? 25, 12, DEG(40), .6, 2); cold.position.set(0, 2.6, d / 2 + 2.2); cold.target.position.set(0, -.5, d / 2 + 1); scene.add(cold, cold.target);
    if (aft.rain !== false) { const r = rain(Object.assign({ area: [-2.5, -3, d / 2 + .3, 2.5, 3.2, d / 2 + 5], n: 2500, alpha: .22 }, aft.rain || {}), [[0, 1.5, d / 2 + .6]]); scene.add(r); }
    set.anchors.door = set.anchors.door || [0, 1.1, d / 2];
  }
  for (const lp of spec.lamps || []) {                                // reading lights / spots on chosen seats
    const o = Object.assign({ angle: 26, int: 6, color: "#ffe2b4", cone: .1 }, lp), at = o.at.length === 3 ? o.at : [o.at[0], 1.55, o.at[1]], to = o.to || [at[0], .45, at[2]];
    scene.add(put(new THREE.Mesh(new THREE.CylinderGeometry(.03, .03, .015, 16), glow(o.color, 8)), ...at));
    const s = new THREE.SpotLight(o.color, o.int, 6, DEG(o.angle), .65, 2); s.position.set(at[0], at[1] - .02, at[2]); s.target.position.set(...to);
    if (o.shadow !== false) { s.castShadow = true; s.shadow.mapSize.set(1024, 1024); s.shadow.bias = -.0002; s.shadow.normalBias = .015; s.shadow.radius = 4; }
    scene.add(s, s.target); if (o.cone > 0) scene.add(cone([at[0], at[1] - .02, at[2]], to, { angle: o.angle, alpha: o.cone, color: o.color })); lampPos.push(at);
  }
  await H.addItems(set, spec, ctx, null);
  if (spec.dust !== false) scene.add(H.dust(Object.assign({ area: [-half, 0, -d / 2, half, top, d / 2], n: 600, size: 6, alpha: .25, color: "#ffe6c2" }, spec.dust || {}), ctx));
  H.addEffects(set, spec, ctx);
  set.acts = spec.acts || [];
  set.anchor = n => set.anchors[n] || (set.items[n] ? (() => { const b = new THREE.Box3().setFromObject(set.items[n]); const c = b.getCenter(new THREE.Vector3()); return [c.x, b.max.y * .9, c.z]; })() : null);
  set.update = (t) => { H.applyActs(set, t, ctx); scene.traverse(o => { if (o.userData.dust) o.userData.dust.uniforms.t.value = t; if (o.userData.rain) o.userData.rain.uniforms.t.value = t; }); };
  set.dof = spec.dof || { aperture: 1.6, maxblur: 10 };
  return set;
}

// ------------------------------------------------------------------ STREET: a night exterior (wet ground, fog, rain, lamps, facades)
async function facade(b, ctx) {
  const g = new THREE.Group(), w = b.w ?? 12, h = b.h ?? 12, d = b.d ?? 8, R = rng(b.seed ?? 7);
  const wallM = await pbr(ctx, b.tex ?? b.color ?? "large_red_bricks", { size: b.size ?? 2.2, color: b.tint });
  const body = new THREE.Mesh(boxUV(new THREE.BoxGeometry(w, h, d).translate(0, h / 2, -d / 2), 1), wallM); body.castShadow = body.receiveShadow = true; g.add(body);
  const stone = await pbr(ctx, b.stone ?? "#8d8679", { size: 2, rough: .8 });
  const gh = b.groundH ?? Math.min(4.2, h * .32), floors = b.floors ?? Math.max(0, Math.floor((h - gh) / 3.3)), bays = b.bays ?? Math.max(1, Math.round(w / 2.6));
  const bw = b.winW ?? 1.1, bh = b.winH ?? 1.65;
  const paneTex = (kind, seed) => canvasTex(128, 192, (c, W, H) => { const r = rng(seed), gr = c.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, "#fff1d6"); gr.addColorStop(1, "#c98a45"); c.fillStyle = gr; c.fillRect(0, 0, W, H);
    if (kind === 1) { c.fillStyle = "rgba(60,35,15,.55)"; for (let y = 0; y < H; y += 9) c.fillRect(0, y, W, 4); }                      // blinds
    if (kind === 2) { c.fillStyle = "rgba(90,50,20,.6)"; c.fillRect(0, 0, W * .3, H); c.fillRect(W * .7, 0, W * .3, H); }             // curtains
    if (r() < .5) { c.fillStyle = "rgba(30,18,10,.6)"; c.beginPath(); c.arc(W * (.3 + r() * .4), H * .55, 14, 0, 7); c.fill(); c.fillRect(W * .3, H * .62, 40, H * .4); } });
  const litMs = [0, 1, 2].map(k => new THREE.MeshStandardMaterial({ color: "#000", emissive: b.litColor || "#ffffff", emissiveMap: paneTex(k, k + (b.seed ?? 7)), emissiveIntensity: (b.litInt ?? 1.2) * [1, .7, .5][k], roughness: .4 }));
  const litM = litMs[0];
  const darkM = new THREE.MeshPhysicalMaterial({ color: "#0b0e13", roughness: .08, metalness: 0, clearcoat: 1, envMapIntensity: 1 });
  const lintel = new THREE.InstancedMesh(new THREE.BoxGeometry(bw + .24, .16, .1), stone, floors * bays), sill = new THREE.InstancedMesh(new THREE.BoxGeometry(bw + .18, .07, .16), stone, floors * bays);
  const panes = [[], [], [], []], M4 = new THREE.Matrix4();
  let k = 0;
  for (let f = 0; f < floors; f++) for (let i = 0; i < bays; i++) {
    const x = -w / 2 + (i + .5) * w / bays, y = gh + f * ((h - gh - .6) / Math.max(1, floors)) + 1.1;
    const lit = R() < (b.lit ?? .25); panes[lit ? 1 + Math.floor(R() * 3) : 0].push([x, y + bh / 2]);
    lintel.setMatrixAt(k, M4.makeTranslation(x, y + bh + .08, .05)); sill.setMatrixAt(k, M4.makeTranslation(x, y - .035, .08)); k++;
  }
  g.add(lintel, sill); lintel.castShadow = sill.castShadow = true;
  panes.forEach((list, li) => { if (!list.length) return; const im = new THREE.InstancedMesh(new THREE.PlaneGeometry(bw, bh), li ? litMs[li - 1] : darkM, list.length);
    list.forEach(([x, y], j) => im.setMatrixAt(j, M4.makeTranslation(x, y, .012))); g.add(im);
    const fr = new THREE.InstancedMesh(new THREE.BoxGeometry(.05, bh, .05), std("#1b1a18"), list.length); list.forEach(([x, y], j) => fr.setMatrixAt(j, M4.makeTranslation(x, y, .03))); g.add(fr); });
  g.add(Object.assign(new THREE.Mesh(boxUV(new THREE.BoxGeometry(w + .3, .4, .45).translate(0, h - .2, .1), 1), stone), { castShadow: true }));
  g.add(new THREE.Mesh(boxUV(new THREE.BoxGeometry(w + .1, .25, .2).translate(0, gh, .05), 1), stone));
  const gf = b.ground || "door";
  if (gf === "glass" || gf === "lobby" || gf === "terminal") {                 // a lit glass front with mullions: an airport terminal, a lobby
    const gw = b.glassW ?? w * .85, ghh = gh - .5;
    const glassM = new THREE.MeshStandardMaterial({ color: "#000", emissive: b.glassColor || "#ffd49a", emissiveIntensity: b.glassInt ?? 1.1, roughness: .2,
      emissiveMap: canvasTex(512, 256, (c, W, H) => { const gr = c.createLinearGradient(0, 0, 0, H); gr.addColorStop(0, "#c9b08a"); gr.addColorStop(1, "#5a4630"); c.fillStyle = gr; c.fillRect(0, 0, W, H);
        const r2 = rng(5); for (let i = 0; i < 9; i++) { const x = r2() * W, hh = 60 + r2() * 30; c.fillStyle = "rgba(30,22,15,.55)"; c.fillRect(x, H - hh - 20, 14 + r2() * 6, hh); c.beginPath(); c.arc(x + 9, H - hh - 28, 9, 0, 7); c.fill(); }
        for (let x = 0; x < W; x += 64) { c.fillStyle = "rgba(255,240,210,.5)"; c.fillRect(x + 20, 8, 24, 6); } }) });
    const pane = new THREE.Mesh(new THREE.PlaneGeometry(gw, ghh), glassM); pane.position.set(0, .25 + ghh / 2, .015); g.add(pane);
    const mm = std("#121314", { roughness: .4, metalness: .6 });
    for (let x = -gw / 2; x <= gw / 2 + 1e-3; x += b.mullion ?? 1.5) g.add(put(new THREE.Mesh(new THREE.BoxGeometry(.08, ghh, .1), mm), x, .25 + ghh / 2, .05));
    for (const y of [.25, .25 + ghh * .72, .25 + ghh]) g.add(put(new THREE.Mesh(new THREE.BoxGeometry(gw, .08, .1), mm), 0, y, .05));
    const pl = new THREE.SpotLight(b.glassColor || "#ffcf94", b.spill ?? 60, 14, DEG(70), .9, 2); pl.position.set(0, gh * .6, -1.2); pl.target.position.set(0, 0, 4); g.add(pl, pl.target);
    if (b.canopy !== false && gf === "terminal") { const cp = new THREE.Mesh(new THREE.BoxGeometry(w * .9, .25, 3.2), std("#2a2b2d", { roughness: .5, metalness: .4 })); cp.position.set(0, gh - .05, 1.6); cp.castShadow = true; g.add(cp);
      for (let x = -w * .4; x <= w * .4 + 1e-3; x += w * .2) { const col = new THREE.Mesh(new THREE.CylinderGeometry(.09, .09, gh, 12), std("#2a2b2d", { metalness: .5, roughness: .4 })); col.position.set(x, gh / 2, 3); col.castShadow = true; g.add(col); }
      for (let x = -w * .35; x <= w * .35 + 1e-3; x += w * .14) { const dl = new THREE.Mesh(new THREE.CylinderGeometry(.12, .12, .02, 16), glow("#ffe2b5", 5)); dl.position.set(x, gh - .19, 1.6); g.add(dl);
        const s = new THREE.SpotLight("#ffd9a5", b.canopyInt ?? 35, 9, DEG(45), .6, 2); s.position.set(x, gh - .22, 1.6); s.target.position.set(x, 0, 1.9); g.add(s, s.target); } }
  } else if (gf === "door") {
    const dm = std("#15110e", { roughness: .5 }), dw = b.doorW ?? 1.6;
    g.add(put(new THREE.Mesh(new THREE.BoxGeometry(dw, 2.6, .12), dm), b.doorX ?? 0, 1.3, .02));
    const tr = new THREE.Mesh(new THREE.PlaneGeometry(dw - .1, .5), litM); tr.position.set(b.doorX ?? 0, 2.95, .015); g.add(tr);
    const lamp = new THREE.PointLight("#ffc98a", b.doorLight ?? 4, 6, 2); lamp.position.set(b.doorX ?? 0, 3.2, .6); g.add(lamp);
  }
  if (b.columns) {                                                   // a classical front: steps, columns, entablature, pediment, uplights
    const n = b.columns, cw = w * .8, colH = b.colH ?? Math.min(h * .62, 9), r = b.colR ?? .38, col = await pbr(ctx, b.stone ?? "#a49d8f", { size: 2, rough: .7 });
    for (let i = 0; i < 3; i++) { const st = new THREE.Mesh(boxUV(new THREE.BoxGeometry(cw + 1.6 - i * .5, .2, 3.4 - i * .45).translate(0, .1 + i * .2, 1.7 - i * .225), 1), col); st.receiveShadow = st.castShadow = true; g.add(st); }
    for (let i = 0; i < n; i++) { const x = -cw / 2 + i * cw / (n - 1); const c = new THREE.Mesh(new THREE.CylinderGeometry(r * .9, r, colH, 28), col); c.position.set(x, .6 + colH / 2, 2.0); c.castShadow = c.receiveShadow = true; g.add(c);
      for (const yy of [.6 + .12, .6 + colH - .12]) g.add(put(new THREE.Mesh(new THREE.BoxGeometry(r * 2.3, .24, r * 2.3), col), x, yy, 2.0, true));
      if (b.uplights !== false) { const s = new THREE.SpotLight(b.uplight || "#ffcf8f", b.upInt ?? 45, colH * 1.6, DEG(14), .7, 2); s.position.set(x, .62, 2.55); s.target.position.set(x, .6 + colH, 2.1); g.add(s, s.target); } }
    const ent = new THREE.Mesh(boxUV(new THREE.BoxGeometry(cw + 1.2, 1.1, 1.0).translate(0, .6 + colH + .55, 2.0), 1), col); ent.castShadow = true; g.add(ent);
    const sh = new THREE.Shape([new THREE.Vector2(-(cw + 1.2) / 2, 0), new THREE.Vector2((cw + 1.2) / 2, 0), new THREE.Vector2(0, b.pediment ?? 1.8)]);
    const ped = new THREE.Mesh(new THREE.ExtrudeGeometry(sh, { depth: .9, bevelEnabled: false }), col); ped.position.set(0, .6 + colH + 1.1, 1.55); ped.castShadow = true; g.add(ped);
    if (b.inscription) { const sg = sign3d({ text: b.inscription, w: Math.min(cw, b.inscription.length * .55), h: .6, bg: "#8f887b", fg: "#2c2925", font: "Newsreader", weight: 600, glow: .05, k: .62, spacing: 8 }); sg.position.set(0, .6 + colH + .55, 2.52); g.add(sg); }
  }
  if (b.sign) { const sg = sign3d(Object.assign({ w: Math.min(w * .5, 5), h: .7, glow: 1.1 }, typeof b.sign === "string" ? { text: b.sign } : b.sign)); sg.position.set(b.signX ?? 0, b.signY ?? gh + .35, .25); g.add(sg); }
  g.position.set(b.at[0], 0, b.at[1]); g.rotation.y = DEG(b.rot || 0);
  return g;
}

export async function street(id, spec, ctx, H) {
  const scene = new THREE.Scene(), set = { id, scene, items: {}, acts: [], fx: [], anchors: Object.assign({}, spec.anchors || {}) };
  const [w, d] = spec.size || [60, 40], sky = spec.sky || ["#0d131c", "#06080b"];
  H.voidBackground(scene, sky[0], sky[1], .5); scene.environment = ctx.ENV; set.env = spec.env ?? .12;
  scene.fog = new THREE.FogExp2(spec.fogColor || "#10151c", spec.fog ?? .04);
  const gm = await pbr(ctx, spec.ground ?? "asphalt_02", { size: 4, rough: spec.wet ?? .42, env: .9, color: spec.groundTint || "#6c6c6c", normal: 1.3 });
  if (spec.ground !== false) {                                        // "ground": false = in the air (an airliner in flight)
    const ground = new THREE.Mesh(boxUV(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), 1), gm); ground.receiveShadow = true; scene.add(ground); ground.userData.mirror = { kind: "street" }; }
  for (const sw of spec.sidewalks || []) {                            // [{"z": -6, "w": 4, "from": -30, "to": 30, "tex"}] (or "x" for one along z)
    const m = await pbr(ctx, sw.tex ?? "concrete_pavement", { size: sw.size ?? 2, rough: sw.wet ?? .7, color: sw.color, normal: sw.normal }), len = (sw.to ?? w / 2) - (sw.from ?? -w / 2), mid = ((sw.to ?? w / 2) + (sw.from ?? -w / 2)) / 2, hh = sw.h ?? .15;
    const geo = sw.x !== undefined ? new THREE.BoxGeometry(sw.w ?? 4, hh, len).translate(sw.x, hh / 2, mid) : new THREE.BoxGeometry(len, hh, sw.w ?? 4).translate(mid, hh / 2, sw.z);
    const s = new THREE.Mesh(boxUV(geo, 1), m); s.receiveShadow = true; s.castShadow = sw.cast ?? hh > .05; s.userData.mirror = { kind: "street" }; scene.add(s);   // a 3 cm road strip casts nothing
  }
  for (const b of spec.buildings || []) scene.add(b.style === "flat" ? await facade(b, ctx) : await facade2(b, ctx));
  scene.add(new THREE.HemisphereLight(spec.fillColor || "#2a3a52", "#070707", spec.fill ?? .12));
  if (spec.sun || spec.moon !== false) { const mo = spec.sun ? Object.assign({ int: 2.6, color: "#ffcf96", dir: [-18, 7, -12] }, spec.sun === true ? {} : spec.sun)   // "sun":
      : Object.assign({ int: .12, color: "#8aa4cc", dir: [-8, 14, -10] }, spec.moon || {}); const L = new THREE.DirectionalLight(mo.color, mo.int); L.position.set(...mo.dir);   // a low warm sun (day)
    L.castShadow = true; L.shadow.mapSize.set(2048, 2048); L.shadow.bias = -.0005; L.shadow.normalBias = .04; const c = L.shadow.camera; c.left = -25; c.right = 25; c.top = 25; c.bottom = -25; c.far = 80; scene.add(L, L.target); }
  await H.addItems(set, spec, ctx, null);
  const lampPos = []; scene.traverse(o => { if (o.isSpotLight) { const p = new THREE.Vector3(); o.getWorldPosition(p); lampPos.push([p.x, p.y, p.z]); } });
  if (spec.rain) scene.add(rain(Object.assign({ area: [-14, 0, -12, 14, 9, 10], n: 9000 }, spec.rain === true ? {} : spec.rain), lampPos.slice(0, 6)));
  if (spec.dust) scene.add(H.dust(Object.assign({ area: [-10, 0, -8, 10, 6, 8], n: 500, size: 10, alpha: .2 }, spec.dust), ctx));
  H.addEffects(set, spec, ctx);
  set.acts = spec.acts || [];
  set.anchor = n => set.anchors[n] || (set.items[n] ? (() => { const b = new THREE.Box3().setFromObject(set.items[n]); const c = b.getCenter(new THREE.Vector3()); return [c.x, c.y, c.z]; })() : null);
  set.update = (t) => { H.applyActs(set, t, ctx); scene.traverse(o => { if (o.userData.dust) o.userData.dust.uniforms.t.value = t; if (o.userData.rain) o.userData.rain.uniforms.t.value = t; }); };
  set.dof = spec.dof || { aperture: 1.1, maxblur: 9 };
  return set;
}
