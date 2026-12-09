// doc3d sets: "diorama" (a floating slice of land: faceted terrain, water, soil strata, props), "studio" (a hero object in a
// soft void), "room" (walls + windows with light shafts, figures), "map" (a map table: land, coasts, routes that draw, pins,
// areas, arcs). Each set = its own THREE.Scene + update(t) + anchor(name). Acts (timed animations) are pure functions of t.
import * as THREE from "three";
import { makeProp, MATS, lookAt } from "./props.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { interior, street } from "./interior.js";

const L1 = 1;                                    // layer 1 = volumetric light + dust: out of the depth-of-field depth pass

// ------------------------------------------------------------------ shared pieces
function voidBackground(scene, top, bottom, horizon = .45) {
  const g = new THREE.SphereGeometry(900, 32, 16);
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new THREE.Color(top) }, bottom: { value: new THREE.Color(bottom) }, h: { value: horizon } },
    vertexShader: "varying vec3 vP;void main(){vP=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
    fragmentShader: "uniform vec3 top,bottom;uniform float h;varying vec3 vP;void main(){float k=smoothstep(-.35,.75,vP.y*.5+.5-h+.5);gl_FragColor=vec4(mix(bottom,top,k),1.);}" });
  const s = new THREE.Mesh(g, m); s.renderOrder = -10; scene.add(s); return s;
}

function lights(scene, spec, ctx, size = 20) {
  const L = Object.assign({ key: "#ffe6c4", keyInt: 2.4, keyDir: [-6, 10, 5], fill: "#9db4cc", fillInt: .55, ground: "#2a2622", rim: "#cfe3ff", rimInt: .8,
                            ambient: .0, shadows: true }, ctx.LOOK.light || {}, spec.light || {});
  const hemi = new THREE.HemisphereLight(L.fill, L.ground, L.fillInt); scene.add(hemi);
  const key = new THREE.DirectionalLight(L.key, L.keyInt); key.position.set(...L.keyDir); scene.add(key); scene.add(key.target);
  if (L.shadows) {
    key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = L.softness ?? 6; key.shadow.blurSamples = L.blurSamples ?? 8;
    const c = key.shadow.camera; c.left = -size; c.right = size; c.top = size; c.bottom = -size; c.near = .5; c.far = 200; key.shadow.bias = -.0004; key.shadow.normalBias = .02;
  }
  const rim = new THREE.DirectionalLight(L.rim, L.rimInt); rim.position.set(...(L.rimDir || [7, 6, -9])); scene.add(rim);
  if (L.ambient) scene.add(new THREE.AmbientLight("#ffffff", L.ambient));
  return { hemi, key, rim, L };
}

// a soft volumetric light cone (window shafts, spotlights, a lighthouse beam): additive, fades along its length and at its edges
function beam(b) {
  const len = b.len ?? 10, r = b.radius ?? 1.4;
  const g = new THREE.CylinderGeometry(b.radius0 ?? .08, r, len, 48, 1, true); g.translate(0, -len / 2, 0); g.rotateX(-Math.PI / 2);   // apex at 0, pointing -z... then aimed
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
    uniforms: { color: { value: new THREE.Color(b.color || "#fff1d6") }, alpha: { value: b.alpha ?? .16 }, len: { value: len } },
    vertexShader: "varying float vD;varying vec3 vN;varying vec3 vV;uniform float len;void main(){vD=clamp(-position.z/len,0.,1.);vec4 mv=modelViewMatrix*vec4(position,1.);vN=normalize(normalMatrix*normal);vV=normalize(-mv.xyz);gl_Position=projectionMatrix*mv;}",
    fragmentShader: "uniform vec3 color;uniform float alpha;varying float vD;varying vec3 vN;varying vec3 vV;void main(){float edge=pow(abs(dot(vN,vV)),1.6);float a=alpha*edge*pow(1.-vD,1.4)*smoothstep(0.,.08,vD);gl_FragColor=vec4(color*a,a);}" });
  const mesh = new THREE.Mesh(g, m); mesh.layers.set(L1);
  mesh.position.set(...b.from); mesh.lookAt(new THREE.Vector3(...b.to)); mesh.rotateY(Math.PI);   // the cone runs from "from" towards "to"
  mesh.userData.beam = m; return mesh;
}

// floating dust motes (premium air): drift with t, tiny, soft, catch the light
function dust(spec, ctx) {
  const n = spec.n ?? 600, a = spec.area || [-8, 0, -6, 8, 6, 6], R = ctx.rng(spec.seed ?? 11);
  const pos = new Float32Array(n * 3), ph = new Float32Array(n);
  for (let i = 0; i < n; i++) { pos[i * 3] = ctx.lerp(a[0], a[3], R()); pos[i * 3 + 1] = ctx.lerp(a[1], a[4], R()); pos[i * 3 + 2] = ctx.lerp(a[2], a[5], R()); ph[i] = R() * 100; }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("ph", new THREE.BufferAttribute(ph, 1));
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
    uniforms: { t: { value: 0 }, size: { value: spec.size ?? 14 }, color: { value: new THREE.Color(spec.color || "#fff4e0") }, alpha: { value: spec.alpha ?? .35 } },
    vertexShader: "attribute float ph;uniform float t,size;varying float vA;void main(){vec3 p=position+vec3(sin(t*.11+ph)*.35,sin(t*.07+ph*1.7)*.25,cos(t*.09+ph)*.35);vec4 mv=modelViewMatrix*vec4(p,1.);gl_PointSize=size/-mv.z;vA=.5+.5*sin(t*.6+ph*3.);gl_Position=projectionMatrix*mv;}",
    fragmentShader: "uniform vec3 color;uniform float alpha;varying float vA;void main(){float d=length(gl_PointCoord-.5);float a=smoothstep(.5,.0,d)*alpha*vA;gl_FragColor=vec4(color*a,a);}" });
  const p = new THREE.Points(g, m); p.layers.set(L1); p.frustumCulled = false; p.userData.dust = m; return p;
}

// ------------------------------------------------------------------ acts: timed changes of the set's items
// "show" / "hide" FADE every object (round 3: only beams / areas had a fade - a person stayed fully visible for the whole "dur", then
// vanished in one frame): its own userData.fadeTo when it has one, else every mesh's opacity (the materials cloned for that object
// once, their shader hooks kept: outfit, skin, hair cards, flutter)
function fader(o) {
  if (o.userData.fadeTo) return o.userData.fadeTo;
  const mats = [];
  o.traverse(m => {
    if (!(m.isMesh || m.isPoints || m.isLine) || !m.material) return;
    const own = mt => { const c = mt.clone(); c.onBeforeCompile = mt.onBeforeCompile;
      if (Object.prototype.hasOwnProperty.call(mt, "customProgramCacheKey")) c.customProgramCacheKey = mt.customProgramCacheKey;
      mats.push({ m: c, op: mt.opacity ?? 1, tr: !!mt.transparent }); return c; };
    m.material = Array.isArray(m.material) ? m.material.map(own) : own(m.material);
  });
  o.userData.fadeTo = s => { const f = s < .999;
    for (const x of mats) { if (x.m.transparent !== (x.tr || f)) { x.m.transparent = x.tr || f; x.m.needsUpdate = true; } x.m.opacity = x.op * s; } };
  return o.userData.fadeTo;
}
function applyActs(set, t, ctx) {
  animate(set, t);
  for (const a of set.acts) if (a.do === "jump" && set.items[a.target]) {   // a jumper starts each frame from where it stood (pure in t)
    const o = set.items[a.target], h = o.userData.home || (o.userData.home = { p: o.position.clone(), r: o.rotation.clone() });
    o.position.copy(h.p); o.rotation.copy(h.r);
  }
  for (const a of set.acts) {
    const o = set.items[a.target];
    const k = ctx.clamp((t - a.t) / Math.max(.001, (a.until ?? a.t + (a.dur ?? 1)) - a.t));
    if (a.do === "draw" && o?.userData.setProgress) o.userData.setProgress(t < a.t ? 0 : ctx.ease(a.ease || "inOut", k));
    else if (a.do === "show" && o) { const s = t < a.t ? 0 : ctx.ease("out", ctx.clamp((t - a.t) / (a.dur ?? .8))); o.visible = s > .001; o.scale.setScalar((o.userData.s0 || 1) * (a.pop === false ? 1 : (.6 + .4 * s))); fader(o)(s); }
    else if (a.do === "hide" && o) { if (t >= a.t) { const s = 1 - ctx.ease("in", ctx.clamp((t - a.t) / (a.dur ?? .6))); o.visible = s > .001; fader(o)(s); } }
    else if (a.do === "jump" && o) jump(o, a, t, ctx);
    else if (a.do === "move" && o) {                                // along a path [[x,z] | [x,y,z]...] (ships), heading along it
      const P = (a.path || [a.from, a.to]).map(p => p.length === 2 ? [p[0], o.userData.y0 ?? o.position.y, p[1]] : p);
      const kk = t < a.t ? 0 : ctx.ease(a.ease || "inOut", k);
      const curve = a._curve || (a._curve = new THREE.CatmullRomCurve3(P.map(p => new THREE.Vector3(...p)), false, "centripetal"));
      const p = curve.getPointAt(kk); o.position.copy(p);
      if (a.heading !== false) { const d = curve.getTangentAt(Math.min(.999, Math.max(.001, kk))); o.rotation.y = Math.atan2(d.x, d.z) + THREE.MathUtils.degToRad(a.yaw || 0); }
    }
    else if (a.do === "stairs" && o) {                               // a person walks down (or up) a stair, one tread a step, feet on the treads
      const part = set.items[a.on] || null, tr = part?.userData?.treads;
      if (tr) stairStep(o, part, tr, a, t, ctx);
    }
    else if (a.do === "rise" && o) { const y0 = o.userData.y0 ?? 0; o.position.y = y0 + (a.by ?? 1) * (t < a.t ? 0 : ctx.ease(a.ease || "inOut", k)); }
    else if (a.do === "spin" && o) { if (t >= a.t) o.rotation.y = (o.userData.ry0 || 0) + (a.turns ?? 1) * Math.PI * 2 * ctx.ease(a.ease || "linear", k); }
    else if (a.do === "glow" && o) { o.traverse(m => { if (m.material && m.material.emissive) { m.material.emissive.set(a.color || "#ff9a3c"); m.material.emissiveIntensity = (a.amount ?? 2) * (t < a.t ? 0 : ctx.ease("inOut", k)); } }); }
    else if (a.do === "tilt" && o) { o.rotation.z = THREE.MathUtils.degToRad((a.deg ?? 20) * (t < a.t ? 0 : ctx.ease(a.ease || "in", k))); }
    else if (a.do === "rotate" && o) { const ax = a.axis || "y"; o.rotation[ax] = THREE.MathUtils.degToRad(ctx.lerp(a.from ?? 0, a.to ?? 90, t < a.t ? 0 : ctx.ease(a.ease || "inOut", k))); o.userData.onRotate?.(o.rotation[ax]); }
    else if (a.do === "sink" && o) { const y0 = o.userData.y0 ?? 0; const kk = t < a.t ? 0 : ctx.ease(a.ease || "in", k); o.position.y = y0 - (a.by ?? 2) * kk; o.rotation.x = THREE.MathUtils.degToRad((a.roll ?? 12) * kk); }
  }
  for (const fx of set.fx) {
    if (fx.on && set.items[fx.on]) { const it = set.items[fx.on], o = fx.offset || [0, 0, 0];
      fx.obj.position.set(it.position.x + o[0], it.position.y + o[1], it.position.z + o[2]); }
    fx.update(t);
  }
}
function addEffects(set, spec, ctx) {
  for (const e of spec.effects || []) {
    const at = e.at || [0, 0, 0], e2 = Object.assign({}, e, { at });
    const fx = e.type === "explosion" ? explosion(e2, ctx) : e.type === "smoke" ? smoke(e2, ctx) : e.type === "fire" ? fire(e2, ctx) : null;
    if (!fx) { console.warn(`[threed] doc3d: unknown effect "${e.type}"`); continue; }
    fx.on = e.on; fx.offset = e.offset; set.scene.add(fx.obj); set.fx.push(fx);
  }
}

// explosion: flash light + white core + a rising dome + a ground shockwave + a mushroom of faceted smoke puffs + debris
function explosion(e, ctx) {
  const grp = new THREE.Group(); grp.position.set(...e.at);
  const S = e.size ?? 3, R = ctx.rng(e.seed ?? 3), t0 = e.t;
  const light = new THREE.PointLight(e.color || "#ffb066", 0, S * 30, 1.6); light.position.y = S * .4; grp.add(light);
  const core = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 3), new THREE.MeshBasicMaterial({ color: "#fff3d6", transparent: true, fog: false })); grp.add(core);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24, 0, Math.PI * 2, 0, Math.PI / 2), new THREE.MeshBasicMaterial({ color: "#ffd9a8", transparent: true, opacity: .25, depthWrite: false, side: THREE.DoubleSide, fog: false }));
  grp.add(dome);
  const ring = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 96), new THREE.MeshBasicMaterial({ color: "#fff1dc", transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false }));
  ring.rotation.x = -Math.PI / 2; ring.position.y = .05; grp.add(ring);
  const puffs = [], n = e.puffs ?? 70;
  const pm = new THREE.MeshStandardMaterial({ color: e.smoke || "#c9c3bb", roughness: 1, flatShading: true });
  for (let i = 0; i < n; i++) {
    const m = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 1), pm.clone()); m.castShadow = true;
    const stem = i < n * .45, ang = R() * Math.PI * 2, rad = stem ? R() * .35 : .5 + R() * .9;
    m.userData = { stem, ang, rad, h: stem ? R() : .85 + R() * .35, s: (stem ? .35 : .55) + R() * .5, d: R() * .25, spin: R() * 6 };
    grp.add(m); puffs.push(m);
  }
  const debris = []; const dm = new THREE.MeshStandardMaterial({ color: "#3b332b", roughness: 1 });
  for (let i = 0; i < (e.debris ?? 40); i++) { const m = new THREE.Mesh(new THREE.BoxGeometry(.12, .08, .1), dm); m.userData = { a: R() * Math.PI * 2, v: 2 + R() * 6, up: 3 + R() * 7, sp: R() * 10 }; grp.add(m); debris.push(m); }
  grp.visible = false;
  return { obj: grp, update(t) {
    const a = t - t0; grp.visible = a >= 0;
    if (a < 0) return;
    const rise = Math.min(1, a / 4.5);
    light.intensity = (e.light ?? 600) * Math.exp(-a * 3.5) + (e.glow ?? 40) * Math.exp(-a * .4);
    core.scale.setScalar(S * (.2 + 1.3 * ctx.ease("out", Math.min(1, a / .35)))); core.material.opacity = Math.max(0, 1 - a / .6); core.visible = a < .6;
    const dr = S * (1 + 7 * ctx.ease("out", Math.min(1, a / 1.2))); dome.scale.set(dr, dr * .8, dr); dome.material.opacity = .3 * Math.max(0, 1 - a / 1.2); dome.visible = a < 1.2;
    const rr = S * (1 + (e.shock ?? 22) * ctx.ease("out", Math.min(1, a / 2.4))); ring.scale.setScalar(rr); ring.material.opacity = .55 * Math.max(0, 1 - a / 2.4); ring.visible = a < 2.4;
    const top = S * (e.height ?? 7) * ctx.ease("out", rise);
    for (const p of puffs) {
      const u = p.userData, wob = Math.sin(a * .5 + u.spin) * .15;
      const y = u.stem ? u.h * top : top * u.h, r = (u.stem ? u.rad * S * .5 : u.rad * S * (1.1 + 1.6 * rise)) + wob;
      p.position.set(Math.cos(u.ang) * r, y, Math.sin(u.ang) * r);
      const sc = S * u.s * (.25 + .9 * ctx.ease("out", Math.min(1, (a - u.d) / 2.2))) * (u.stem ? .8 : 1.25);
      p.scale.setScalar(Math.max(.001, sc)); p.visible = a > u.d;
      p.rotation.set(u.spin + a * .1, u.spin * 2 + a * .07, 0);
      const heat = Math.max(0, 1 - a / 1.6); p.material.emissive.set("#ff7a2a"); p.material.emissiveIntensity = heat * 1.4 * (u.stem ? 1 : .6);
    }
    for (const d of debris) { const u = d.userData, tt = Math.min(a, 3); d.position.set(Math.cos(u.a) * u.v * tt, Math.max(0, u.up * tt - 4.9 * tt * tt), Math.sin(u.a) * u.v * tt); d.rotation.set(u.sp * tt, u.sp * .6 * tt, 0); d.visible = a < 3; }
  } };
}

// a column of smoke (a ship on fire, a chimney): faceted puffs born along the time, rising and drifting, deterministic
function smoke(e, ctx) {
  const grp = new THREE.Group(); grp.position.set(...e.at); const R = ctx.rng(e.seed ?? 5), n = e.n ?? 36;
  const m0 = new THREE.MeshStandardMaterial({ color: e.color || "#57524d", roughness: 1, flatShading: true, transparent: true, opacity: e.alpha ?? .9 });
  const P = []; for (let i = 0; i < n; i++) { const m = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 1), m0); m.castShadow = e.shadows ?? false;
    m.userData = { off: i / n + (R() - .5) * .5 / n, s: .7 + R() * .6, sp: R() * 6, x: (R() - .5) * .5, z: (R() - .5) * .5 }; grp.add(m); P.push(m); }
  const life = e.life ?? 6, rise = e.rise ?? .9, wind = e.wind || [.12, 0, .04], size = e.size ?? .5;
  return { obj: grp, update(t) {
    const on = t >= e.t && t < (e.until ?? 1e9) + (e.cut ? 0 : life); grp.visible = on; if (!on) return;
    for (const p of P) {
      const u = p.userData, age = ((t - e.t) / life + u.off) % 1, born = (t - e.t) >= u.off * life;
      if (!born) { p.visible = false; continue; } p.visible = true;
      const a = age * life;
      const grow = .45 + Math.sqrt(a) * (e.grow ?? .6);                         // young puffs small and dense, old ones wide and slow
      p.position.set((u.x * grow + wind[0] * a) * size * 2, rise * a * (1 - age * .25), (u.z * grow + wind[2] * a) * size * 2);
      p.scale.setScalar(size * u.s * grow * (1 - Math.pow(age, 5)));
      p.rotation.set(u.sp + a * .2, u.sp, 0);
    }
  } };
}

let FLAME = null;
function flameTex() {                                                // a soft teardrop flame (bright base, tapering tip, no hard edges)
  if (FLAME) return FLAME;
  const W = 64, H = 128, c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d"), img = g.createImageData(W, H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const v = 1 - y / H, u = (x + .5) / W - .5, half = .5 * Math.pow(Math.max(0, Math.sin(Math.PI * Math.min(1, v * 1.15))), .8) * (1 - .55 * v);   // width along the height
    const r = half > 0 ? Math.abs(u) / half : 9, a = Math.max(0, 1 - r * r) * Math.pow(Math.min(1, v * 6), .7) * Math.pow(1 - v, .6);
    const i = (y * W + x) * 4; img.data[i] = img.data[i + 1] = img.data[i + 2] = 255; img.data[i + 3] = Math.round(255 * Math.min(1, a * 1.2)); }
  g.putImageData(img, 0, 0); FLAME = new THREE.CanvasTexture(c); FLAME.colorSpace = THREE.SRGBColorSpace; return FLAME;
}
function fire(e, ctx) {                                              // flame tongues as soft camera-facing cards (additive), hot orange
  const grp = new THREE.Group(); grp.position.set(...e.at);           // core, red edges - the cones they replace read as pale triangles
  const light = new THREE.PointLight(e.color || "#ff8a3a", 0, (e.size ?? 1) * 14, 2); light.position.y = .4; grp.add(light);
  const mk = (c, o) => new THREE.SpriteMaterial({ map: flameTex(), color: c, transparent: true, opacity: o, blending: THREE.AdditiveBlending, depthWrite: false, fog: false });
  const mats = [mk("#d8360c", .55), mk("#ff7a1e", .55), mk("#ffb347", .5)];   // outer red, orange, a hot (not white) core
  const tongues = []; const R = ctx.rng(e.seed ?? 9), S = e.size ?? 1;
  for (let i = 0; i < (e.n ?? 15); i++) {
    const L = i % 3, m = new THREE.Sprite(mats[L]); m.center.set(.5, .08); m.layers.set(L1);
    m.userData = { x: (R() - .5) * .5 * S * (1 - L * .3), z: (R() - .5) * .5 * S * (1 - L * .3), ph: R() * 10, f: 6 + R() * 7, w: .26 * (1.25 - L * .3), h: .75 * (1.1 - L * .28) };
    grp.add(m); tongues.push(m);
  }
  return { obj: grp, update(t) {
    const on = t >= e.t && t < (e.until ?? 1e9); grp.visible = on; if (!on) return;
    const k = ctx.clamp((t - e.t) / .8), s = S * (.4 + .6 * k);                // catches, then burns
    light.intensity = (e.light ?? 30) * k * (.78 + .14 * Math.sin(t * 23) + .08 * Math.sin(t * 7.3));
    for (const m of tongues) { const u = m.userData, f = .7 + .3 * Math.sin(t * u.f + u.ph) * Math.sin(t * u.f * .37 + u.ph * 2);
      m.position.set(u.x + .04 * s * Math.sin(t * 3 + u.ph), 0, u.z); m.scale.set(u.w * s * (1.1 - f * .2), u.h * s * f * 1.5, 1); m.material.rotation = .12 * Math.sin(t * 2.3 + u.ph); }
  } };
}

// ------------------------------------------------------------------ items (props) + scatter
function lineDist(path, x, z) {                                      // distance to an open polyline [[x, z], ...]
  let d = 1e9;
  for (let i = 1; i < path.length; i++) {
    const [ax, az] = path[i - 1], [bx, bz] = path[i], dx = bx - ax, dz = bz - az, L = dx * dx + dz * dz || 1;
    const k = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / L)); d = Math.min(d, Math.hypot(ax + k * dx - x, az + k * dz - z));
  }
  return d;
}

async function addItems(set, spec, ctx, ground) {
  const list = [...(spec.items || [])];
  for (const sc of spec.scatter || []) {                            // n props of a kind spread over an area, kept off water / roads
    const R = ctx.rng(sc.seed ?? 1), a = sc.area || [-5, -5, 5, 5];
    let placed = 0, tries = 0;
    while (placed < (sc.n ?? 20) && tries++ < (sc.n ?? 20) * 30) {
      const x = ctx.lerp(a[0], a[2], R()), z = ctx.lerp(a[1], a[3], R());
      if (ground && !ground.isLand(x, z, sc.margin ?? .2)) continue;
      if ((spec.roads || []).some(r => lineDist(r.path, x, z) < (r.width ?? .25) / 2 + (sc.roadGap ?? .14) * (sc.scale ?? 1) * 2.5)) continue;   // never on a road / rail
      list.push(Object.assign({}, sc.item || { kind: sc.kind }, { at: [x, z], rot: R() * 360, scale: (sc.scale ?? 1) * (.75 + R() * .5), _seed: Math.floor(R() * 1e6) }));
      placed++;
    }
  }
  set.anim = set.anim || [];
  for (const it of list) {
    const o = await makeProp(it, ctx);
    if (!o) continue;
    const at = it.at || [0, 0];
    let y = at.length === 3 ? at[1] : (ground ? ground.heightAt(at[0], at[1]) : 0) + (it.y ?? 0);
    let x = at[0], z = at.length === 3 ? at[2] : at[1], ry = THREE.MathUtils.degToRad(it.rot || 0);
    const host = typeof it.on === "string" && set.items[it.on];                        // "on": "<item id>" = stands on that item's top, "at" [dx, dz] in its frame
    if (typeof it.on === "string" && !host) console.warn(`[threed] doc3d: "on": "${it.on}" - no item with that id before this one`);
    if (host) {
      const b = new THREE.Box3().setFromObject(host), p = new THREE.Vector3(at[0], 0, at.length === 3 ? at[2] : at[1]).applyEuler(new THREE.Euler(0, host.rotation.y, 0));
      x = host.position.x + p.x; z = host.position.z + p.z; ry += host.rotation.y;
      y = (it.top ?? (host.userData.top !== undefined ? host.position.y + host.userData.top * host.scale.y : b.max.y)) + (it.y ?? 0);
    }
    o.position.set(x, y, z);
    o.rotation.y = ry; if (it.tilt) o.rotation.x = THREE.MathUtils.degToRad(it.tilt); if (it.roll) o.rotation.z = THREE.MathUtils.degToRad(it.roll);
    const s = it.scale ?? 1; o.scale.multiplyScalar(s); o.userData.s0 = o.scale.x; o.userData.y0 = y; o.userData.ry0 = o.rotation.y;
    o.traverse(m => { if (m.isMesh) { m.castShadow = it.shadow !== false && !m.userData.noCast; m.receiveShadow = true; } });
    if (it.hidden) o.visible = false;
    set.scene.add(o);
    if (it.id) set.items[it.id] = o;
    if (it.id && o.userData.parts) for (const [k, v] of Object.entries(o.userData.parts)) set.items[it.id + "." + k] = v;   // acts on a part: "jet.stairs"
    if (it.id && o.userData.anchors) { o.updateMatrixWorld(true); for (const [k, p] of Object.entries(o.userData.anchors)) {   // anchors: "jet.door"
      const w = new THREE.Vector3(...p).applyMatrix4(o.matrixWorld); set.anchors = set.anchors || {}; set.anchors[it.id + "." + k] = [w.x, w.y, w.z]; } }
    if (o.userData.animate || o.userData.pose || o.userData.life) set.anim.push(o);
  }
}

// act "stairs": {"target": "<person>", "do": "stairs", "on": "<id>.stairs" (a part with treads: the airliner's airstair), "from": [x, y, z]
// (where the walk starts, e.g. the door sill; default the first tread), "first": 0, "last": 5 (tread indices), "t", "until",
// "lift": .07 (the swinging foot's clearance), "gauge": .2 (feet apart)} = one tread per step: the stance foot planted on its tread, the
// other foot swung over the edge onto the next one, the body lowered step by step (not a glide), the legs reached onto the treads
// (acting.js legTo), the heading down the stair; the treads are read live from the part (a stair that is still swinging down works)
import { legTo } from "./acting.js";
const _sv = new THREE.Vector3();
function stairStep(o, part, tr, a, t, ctx) {
  part.updateMatrixWorld(true);
  const first = a.first ?? 0, last = Math.min(tr.length - 1, a.last ?? tr.length - 1);
  const pts = [];
  if (a.from) pts.push(new THREE.Vector3(...a.from));
  for (let i = first; i <= last; i++) pts.push(part.localToWorld(new THREE.Vector3(...tr[i])).add(new THREE.Vector3(0, .016, 0)));
  const toL = new THREE.Matrix4().copy(o.parent.matrixWorld).invert(); pts.forEach(p => p.applyMatrix4(toL));
  const N = pts.length - 1; if (N < 1) return;
  const s = t <= a.t ? 0 : t >= (a.until ?? a.t + N * .6) ? N : (t - a.t) / ((a.until ?? a.t + N * .6) - a.t) * N;
  const k = Math.min(N - 1, Math.floor(s)), f = s - k, e = ctx.ease ? ctx.ease("inOut", f) : f;
  const P0 = pts[k], P1 = pts[k + 1], Pm = pts[Math.max(0, k - 1)];
  const head = Math.atan2(P1.x - P0.x, P1.z - P0.z);
  const dir = new THREE.Vector3(Math.sin(head), 0, Math.cos(head)), side = new THREE.Vector3(dir.z, 0, -dir.x);   // side = the person's left
  const sc = o.userData.s0 || 1, gauge = (a.gauge ?? .2) * sc / 2, lift = (a.lift ?? .07) * sc;
  const drop = Math.min(1, Math.max(0, (f - .15) / .7)), dd = drop * drop * (3 - 2 * drop);   // the body drops as the swing foot lands
  o.position.set(P0.x + (P1.x - P0.x) * (.35 + .55 * e), P0.y + (P1.y - P0.y) * dd - .03 * sc * Math.sin(Math.PI * f), P0.z + (P1.z - P0.z) * (.35 + .55 * e));
  o.rotation.y = head;
  o.updateMatrixWorld(true);
  const swingL = k % 2 === 0, ank = (.085 * sc);
  const stance = P0.clone().add(side.clone().multiplyScalar(swingL ? -gauge : gauge));
  const from = Pm.clone().add(side.clone().multiplyScalar(swingL ? gauge : -gauge)), to = P1.clone().add(side.clone().multiplyScalar(swingL ? gauge : -gauge));
  const sw = k === 0 && !a.from ? from.lerp(to, e) : from.lerp(to, e);
  sw.y += lift * Math.sin(Math.PI * Math.min(1, f * 1.15)) + (P0.y - P1.y) * .25 * Math.sin(Math.PI * f);
  const W = v => v.clone().applyMatrix4(o.parent.matrixWorld).add(new THREE.Vector3(0, ank, 0));
  const P = o.children[0]; if (!P) return;
  legTo(P, swingL ? "r" : "l", W(stance));
  legTo(P, swingL ? "l" : "r", W(sw), -.25 * Math.sin(Math.PI * f));
}

// act "jump": {"target": "<person>", "do": "jump", "t": "@jumped", "v": [up, forward] m/s (1.8, 3.0), "wind": [x, y, z] m/s2 (the
// slipstream: default 2 m/s2 the way he leaps), "g": 9.8, "crouch": .14 s (knees bend, then he springs), "tumble": 70 deg/s (pitches forward),
// } = he LEAVES: a crouch, a spring off the tread, arms thrown out, legs trailing, gravity + the wind take him down and out of frame
// (end with a short "hide" for whatever is left in frame). After a "stairs" act (it starts where the stairs left him).
function jump(o, a, t, ctx) {
  const P = o.children[0]; if (!P || t < a.t - (a.crouch ?? .14)) return;
  const sc = o.userData.s0 || 1, cr = a.crouch ?? .14, head = o.rotation.y;
  const fwd = new THREE.Vector3(Math.sin(head), 0, Math.cos(head)), up = new THREE.Vector3(0, 1, 0);
  const B = n => P.getObjectByName(n);
  const turn = (bone, axisW, ang) => { if (!bone || !ang) return; const q = new THREE.Quaternion().setFromAxisAngle(axisW, ang);
    const pq = bone.parent.getWorldQuaternion(new THREE.Quaternion()), wq = bone.getWorldQuaternion(new THREE.Quaternion());
    bone.quaternion.copy(pq.invert().multiply(q.multiply(wq))); bone.updateMatrixWorld(true); };
  const right = new THREE.Vector3().crossVectors(fwd, up).normalize();          // his right
  if (t < a.t) {                                                    // the crouch: knees and hips bend, arms swing back
    const c = ctx.ease("inOut", ctx.clamp((t - (a.t - cr)) / cr));
    o.position.y -= .1 * sc * c; o.updateMatrixWorld(true);
    for (const sd of ["l", "r"]) { turn(B("thigh_" + sd), right, .45 * c); turn(B("calf_" + sd), right, -.8 * c); turn(B("upperarm_" + sd), right, .5 * c); }
    turn(B("spine_02"), right, .25 * c);
    return;
  }
  const A = o.userData.animate;                                     // in the air: the walk clip stops where he left the tread
  if (A) { A.mixer.setTime(A.at + a.t * A.speed); if (o.userData.fix) o.userData.fix(); P.updateMatrixWorld(true); }
  const d = t - a.t, v = a.v || [1.8, 3.0], g = a.g ?? 9.8, W = new THREE.Vector3(...(a.wind || fwd.clone().multiplyScalar(2).toArray()));
  const disp = fwd.clone().multiplyScalar(v[1] * d).add(up.clone().multiplyScalar(v[0] * d - .5 * g * d * d)).addScaledVector(W, .5 * d * d);
  const pitch = THREE.MathUtils.degToRad(a.tumble ?? 70) * d + .35 * ctx.ease("out", ctx.clamp(d / .3));
  const hip = new THREE.Vector3(0, 1.0 * sc, 0), qp = new THREE.Quaternion().setFromAxisAngle(right, pitch);   // he tumbles about his hips, not his feet
  o.position.add(disp).add(hip.clone().sub(hip.clone().applyQuaternion(qp)));
  o.quaternion.premultiply(qp); o.updateMatrixWorld(true);
  const s = ctx.ease("out", ctx.clamp(d / .25));                     // the spring: legs straighten then trail, arms thrown up and out
  for (const [sd, sx] of [["l", -1], ["r", 1]]) {
    turn(B("upperarm_" + sd), fwd, sx * 1.6 * s); turn(B("upperarm_" + sd), right, -.5 * s); turn(B("lowerarm_" + sd), right, -.5 * s);
    turn(B("thigh_" + sd), right, (sd === "l" ? -.35 : .15) * s); turn(B("calf_" + sd), right, (sd === "l" ? -.7 : -.25) * s);
  }
  turn(B("spine_02"), right, -.2 * s); turn(B("Head"), right, -.25 * s);
}

// people that move over time ("anim": speed) and arms raised to point ("point"): after the pose, every frame
const _q = new THREE.Quaternion(), _v = new THREE.Vector3(), _w = new THREE.Vector3();
function animate(set, t) {
  for (const o of set.anim || []) {
    const A = o.userData.animate;
    if (A) { A.mixer.setTime(A.at + t * A.speed); if (o.userData.fix) o.userData.fix(); }   // fix: a pose tweak after the clip (the phone hand off the hair)
    if (o.userData.life) o.userData.life(t);                         // acting.js: breathing / sway, talking hands, gestures (pure in t)
    const P = o.userData.pose;
    if (P && P.look) lookAt(P, Array.isArray(P.look) ? _v.set(...P.look) : o.localToWorld(_v.set(0, 1.6 * (o.userData.s0 || 1), 3)));   // "look": the head turns to a point
    if (P && P.point) {                                             // the right arm straight towards a point (world) or forward
      const arm = P.arm || (P.arm = P.o.getObjectByName("upperarm_r")), fore = P.fore || (P.fore = P.o.getObjectByName("lowerarm_r")), hand = P.hand || (P.hand = P.o.getObjectByName("hand_r"));
      if (!arm || !fore) continue;
      o.updateMatrixWorld(true);
      const tgt = Array.isArray(P.point) ? _v.set(...P.point) : o.localToWorld(_v.set(0, 1.35 * (o.userData.s0 || 1), 3));
      for (let k = 0; k < 2; k++) {                                // aim the upper arm, then straighten the forearm along it
        const from = arm.getWorldPosition(_w.clone()), dir = tgt.clone().sub(from).normalize();
        const childW = fore.getWorldPosition(new THREE.Vector3()), cur = childW.sub(from).normalize();
        _q.setFromUnitVectors(cur, dir); const pq = arm.parent.getWorldQuaternion(new THREE.Quaternion()), wq = arm.getWorldQuaternion(new THREE.Quaternion());
        arm.quaternion.copy(pq.clone().invert().multiply(_q.multiply(wq))); arm.updateMatrixWorld(true);
        const fw = fore.getWorldPosition(new THREE.Vector3()), hw = (hand || fore).getWorldPosition(new THREE.Vector3()), fc = hw.sub(fw).normalize();
        const q2 = new THREE.Quaternion().setFromUnitVectors(fc, dir), pq2 = fore.parent.getWorldQuaternion(new THREE.Quaternion()), wq2 = fore.getWorldQuaternion(new THREE.Quaternion());
        fore.quaternion.copy(pq2.invert().multiply(q2.multiply(wq2))); fore.updateMatrixWorld(true);
      }
      const ix = P.ix === undefined ? (P.ix = P.o.getObjectByName("index_01_r") || null) : P.ix;    // the hand in line: the index points at it
      if (hand && ix) {
        const hw = hand.getWorldPosition(new THREE.Vector3()), cur = ix.getWorldPosition(new THREE.Vector3()).sub(hw).normalize(), dir = tgt.clone().sub(hw).normalize();
        const q3 = new THREE.Quaternion().setFromUnitVectors(cur, dir), pq3 = hand.parent.getWorldQuaternion(new THREE.Quaternion()), wq3 = hand.getWorldQuaternion(new THREE.Quaternion());
        hand.quaternion.copy(pq3.invert().multiply(q3.multiply(wq3))); hand.updateMatrixWorld(true);
      }
    }
  }
}

// static props (no id, no blast damage) merged into one mesh per material: thousands of draw calls -> tens, the same picture
// (software WebGL on a PC without a GPU renders a town of 300 houses many times faster). "bake": false in a set keeps them apart.
function bake(set, skip, pre) {
  const scene = set.scene, ids = new Set(Object.values(set.items)), groups = new Map(), done = [], preGroups = new Map(), preDone = [];
  scene.updateMatrixWorld(true);
  for (const o of [...scene.children]) {
    if (o.userData.s0 === undefined || ids.has(o) || !o.visible || (skip && skip.has(o) && !(pre && pre.has(o)))) continue;
    const before = !!(pre && pre.has(o)), G = before ? preGroups : groups;   // a blast victim: merged copy for "before", itself after
    let ok = true;
    o.traverse(m => { if (m.isSkinnedMesh || m.isPoints || m.isLine || m.isLight || (m.isMesh && (Array.isArray(m.material) || m.material.transparent))) ok = false; });
    if (!ok) continue;
    o.traverse(m => {
      if (!m.isMesh || !m.visible) return;
      const mt = m.material, key = [mt.type, mt.color?.getHex(), mt.roughness, mt.metalness, mt.emissive?.getHex(), mt.emissiveIntensity, mt.map?.uuid,
        mt.flatShading, mt.vertexColors, mt.side, mt.envMapIntensity, m.castShadow].join("|");
      const g = m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone();
      g.applyMatrix4(m.matrixWorld);
      if (!g.attributes.normal) g.computeVertexNormals();
      for (const k of Object.keys(g.attributes)) if (!(k === "position" || k === "normal" || (k === "uv" && mt.map) || (k === "color" && mt.vertexColors))) g.deleteAttribute(k);
      if (!G.has(key)) G.set(key, { mt, cast: m.castShadow, gs: [] });
      G.get(key).gs.push(g);
    });
    (before ? preDone : done).push(o);
  }
  for (const o of done) scene.remove(o);
  for (const o of preDone) o.visible = false;
  const out = (gr) => {
    const ms = [];
    for (const { mt, cast, gs } of gr.values()) {
      const sig = g => Object.keys(g.attributes).sort().join(",");
      const parts = gs.every(g => sig(g) === sig(gs[0])) ? [mergeGeometries(gs, false)] : gs;    // mismatched attributes: kept apart
      for (const geo of parts) {
        if (!geo) continue;
        const m = new THREE.Mesh(geo, mt); m.castShadow = cast; m.receiveShadow = true; m.matrixAutoUpdate = false; scene.add(m); ms.push(m);
      }
    }
    return ms;
  };
  out(groups);
  return { pre: out(preGroups), preObjs: preDone, merged: done.length };
}

// ------------------------------------------------------------------ DIORAMA: a floating slice of the world
function polyInside(poly, x, z) { let c = false; for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) { const [xi, zi] = poly[i], [xj, zj] = poly[j]; if ((zi > z) !== (zj > z) && x < (xj - xi) * (z - zi) / (zj - zi) + xi) c = !c; } return c; }
function polyDist(poly, x, z) {                                     // distance to the polygon's edge
  let d = 1e9;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [ax, az] = poly[j], [bx, bz] = poly[i], dx = bx - ax, dz = bz - az, L = dx * dx + dz * dz || 1;
    const k = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / L)); const ex = ax + k * dx - x, ez = az + k * dz - z; d = Math.min(d, Math.hypot(ex, ez));
  }
  return d;
}

function polyNearest(poly, x, z) {                                  // the nearest point on the polygon's edge
  let best = null, bd = 1e9;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [ax, az] = poly[j], [bx, bz] = poly[i], dx = bx - ax, dz = bz - az, L = dx * dx + dz * dz || 1;
    const k = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / L)), px = ax + k * dx, pz = az + k * dz, dd = Math.hypot(px - x, pz - z);
    if (dd < bd) { bd = dd; best = [px, pz]; }
  }
  return [best, bd];
}

function terrain(spec, ctx) {
  const [w, d] = spec.size || [16, 10], T = spec.terrain || {}, wl = spec.water?.level ?? 0, landH = T.height ?? .5, seed = T.seed ?? 4;
  const lands = spec.land || null, shore = T.shore ?? .6, rough = T.rough ?? .35, nscale = T.scale ?? .35;
  const hills = T.hills || [];                                       // [{at: [x, z], r: 2, h: 1.2}]
  const signed = (x, z) => {                                         // + inside land, - in water (distance to the coast)
    if (!lands) return 9;
    let best = -1e9; for (const p of lands) { const dd = polyDist(p, x, z); best = Math.max(best, polyInside(p, x, z) ? dd : -dd); } return best;
  };
  const height = (x, z) => {
    const s = signed(x, z);
    const sm = k => k * k * (3 - 2 * k);                                // continuous at the coast: a crisp waterline, no cliff of teeth
    let h = s >= 0 ? wl + .03 + Math.min(1, s / shore) * landH : wl - .03 - sm(Math.min(1, -s / (shore * 2))) * (T.depth ?? .5);
    if (s > 0) { h += (ctx.fbm(x * nscale, z * nscale, seed) - .45) * rough * Math.min(1, s / shore); for (const hl of hills) { const r = Math.hypot(x - hl.at[0], z - hl.at[1]); h += hl.h * Math.max(0, 1 - (r / hl.r) ** 2) ** 2; } }
    for (const f of T.flat || []) if (polyInside(f.poly, x, z)) h = h * (1 - (f.k ?? .8)) + ((f.y ?? wl + .05 + landH * .6)) * (f.k ?? .8);   // town squares, yards
    return h;
  };
  const nearest = (x, z) => { let best = null, bd = 1e9; for (const p of lands || []) { const [q, dd] = polyNearest(p, x, z); if (dd < bd) { bd = dd; best = q; } } return best; };
  return { w, d, wl, signed, height, nearest, isLand: (x, z, m = 0) => signed(x, z) > m, heightAt: (x, z) => Math.max(height(x, z), wl) };
}

async function diorama(id, spec, ctx) {
  const scene = new THREE.Scene(), set = { id, scene, items: {}, acts: [], fx: [], anchors: Object.assign({}, spec.anchors || {}) };
  const bg = spec.bg || ctx.LOOK.bg || ["#2a3038", "#0d0f12"];
  voidBackground(scene, bg[0], bg[1]); scene.fog = new THREE.Fog(spec.fogColor || bg[1], spec.fogNear ?? 30, spec.fogFar ?? 90);
  scene.environment = ctx.ENV;
  const G = terrain(spec, ctx), { w, d } = G, thick = spec.thick ?? 2.2, res = spec.res ?? .12;
  const nx = Math.round(w / res), nz = Math.round(d / res);
  // the faceted top: a grid, flat-shaded, coloured by height (sand, grass, rock) + painted zones
  const geo = new THREE.PlaneGeometry(w, d, nx, nz); geo.rotateX(-Math.PI / 2);
  const P = geo.attributes.position, C = [];
  const cS = new THREE.Color(spec.colors?.sand || "#cdbb94"), cG = new THREE.Color(spec.colors?.grass || "#7e8a56"), cG2 = new THREE.Color(spec.colors?.grass2 || "#69744a"),
        cR = new THREE.Color(spec.colors?.rock || "#8a8478"), cB = new THREE.Color(spec.colors?.bed || "#4a5a5c");
  const snap = spec.land ? (spec.snap ?? res * .6) : 0;
  for (let i = 0; i < P.count; i++) {
    let x = P.getX(i), z = P.getZ(i);
    if (snap && Math.abs(x) < w / 2 - 1e-4 && Math.abs(z) < d / 2 - 1e-4 && Math.abs(G.signed(x, z)) < snap) {
      const q = G.nearest(x, z); if (q && Math.hypot(q[0] - x, q[1] - z) < snap) { x = q[0]; z = q[1]; P.setX(i, x); P.setZ(i, z); }
    }
    P.setY(i, G.height(x, z));
  }
  const flat = geo.toNonIndexed(); const FP = flat.attributes.position;
  for (let i = 0; i < FP.count; i += 3) {
    const cx = (FP.getX(i) + FP.getX(i + 1) + FP.getX(i + 2)) / 3, cz = (FP.getZ(i) + FP.getZ(i + 1) + FP.getZ(i + 2)) / 3, cy = (FP.getY(i) + FP.getY(i + 1) + FP.getY(i + 2)) / 3;
    const s = G.signed(cx, cz); let c;
    if (s < 0) c = cB.clone().lerp(new THREE.Color("#25333a"), Math.min(1, -s / 3));
    else { c = cG.clone().lerp(cG2, ctx.fbm(cx * .8, cz * .8, 31)); if (cy - G.wl > (spec.terrain?.height ?? .5) * 1.25) c.lerp(cR, .6); }
    for (const z of spec.paint || []) if (polyInside(z.poly, cx, cz)) c.lerp(new THREE.Color(z.color), z.k ?? .85);
    const j = (ctx.fbm(cx * 3.1, cz * 3.1, 77) - .5) * .06; c.offsetHSL(0, 0, j);
    const beach = spec.terrain?.beach ?? .14, sm = (a, b, x) => { const k = ctx.clamp((x - a) / (b - a)); return k * k * (3 - 2 * k); };
    for (let k = 0; k < 3; k++) {                                     // per vertex: a smooth beach band + lighter shallows (no zigzag)
      const sv = spec.land ? G.signed(FP.getX(i + k), FP.getZ(i + k)) : 9, cv = c.clone();
      if (s >= 0) cv.lerp(cS, sm(beach * 1.5, beach * .4, sv)); else cv.lerp(cS.clone().multiplyScalar(.8), .55 * sm(-.35, 0, sv));
      C.push(cv.r, cv.g, cv.b);
    }
  }
  flat.setAttribute("color", new THREE.Float32BufferAttribute(C, 3)); flat.computeVertexNormals();
  const top = new THREE.Mesh(flat, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .95, flatShading: true, envMapIntensity: .35 }));
  top.receiveShadow = true; top.castShadow = true; scene.add(top);
  // the slab's sides: soil strata down to the bottom (the "slice of cake" read of a miniature)
  const strata = spec.strata || ["#6b5642", "#5a4636", "#4a3a2e", "#3a2e26"];
  const side = (pts) => {                                             // pts along one edge [x, z]
    const pos = [], col = [];
    for (let i = 0; i < pts.length - 1; i++) {
      const [x0, z0] = pts[i], [x1, z1] = pts[i + 1], y0 = G.height(x0, z0), y1 = G.height(x1, z1);
      const ys = [Math.min(y0, y1)]; for (let s = 1; s <= strata.length; s++) ys.push(G.wl - thick * s / strata.length);
      const q = (a, b, c, e, cc) => { pos.push(...a, ...b, ...c, ...a, ...c, ...e); for (let k = 0; k < 6; k++) col.push(cc.r, cc.g, cc.b); };
      q([x0, y0, z0], [x0, ys[1], z0], [x1, ys[1], z1], [x1, y1, z1], new THREE.Color(strata[0]));
      for (let s = 1; s < strata.length; s++) { const c = new THREE.Color(strata[s]).offsetHSL(0, 0, (ctx.noise2(i * .3, s, 5) - .5) * .03); q([x0, ys[s], z0], [x0, ys[s + 1], z0], [x1, ys[s + 1], z1], [x1, ys[s], z1], c); }
    }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals();
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: THREE.DoubleSide, flatShading: true })); m.castShadow = m.receiveShadow = true; scene.add(m);
  };
  const edge = (fx, fz, n) => Array.from({ length: n + 1 }, (_, i) => [fx(i / n), fz(i / n)]);
  side(edge(k => -w / 2 + k * w, () => d / 2, nx)); side(edge(k => w / 2 - k * w, () => -d / 2, nx));
  side(edge(() => w / 2, k => d / 2 - k * d, nz)); side(edge(() => -w / 2, k => -d / 2 + k * d, nz));
  const bottom = new THREE.Mesh(new THREE.PlaneGeometry(w, d), new THREE.MeshStandardMaterial({ color: strata[strata.length - 1], roughness: 1 })); bottom.rotation.x = Math.PI / 2; bottom.position.y = G.wl - thick; scene.add(bottom);
  // water: a glassy sheet inside the slab, its own tint by depth below
  if (spec.water !== false) {
    const wg = new THREE.PlaneGeometry(w - .002, d - .002, 1, 1); wg.rotateX(-Math.PI / 2);
    const water = new THREE.Mesh(wg, new THREE.MeshPhysicalMaterial({ color: spec.water?.color || "#3d5c66", roughness: .18, metalness: 0, transparent: true, opacity: spec.water?.opacity ?? .82,
      clearcoat: .6, clearcoatRoughness: .25, envMapIntensity: .9 }));
    water.position.y = G.wl; water.receiveShadow = true; scene.add(water); set.water = water;
  }
  // a ground plane far below catches nothing: the slab floats in the void; a soft contact shadow under it sells the miniature
  const sh = new THREE.Mesh(new THREE.PlaneGeometry(w * 1.6, d * 1.6), new THREE.ShadowMaterial({ opacity: spec.floorShadow ?? .35 }));
  sh.rotation.x = -Math.PI / 2; sh.position.y = G.wl - thick - (spec.float ?? 1.2); sh.receiveShadow = true; scene.add(sh);
  const Lg = lights(scene, spec, ctx, Math.max(w, d) * .75);
  // roads / rails: flat strips laid on the terrain
  for (const r of spec.roads || []) {
    const pts = r.path.map(([x, z]) => new THREE.Vector3(x, G.heightAt(x, z) + .015, z)); const curve = new THREE.CatmullRomCurve3(pts, false, "centripetal");
    const N = Math.max(8, Math.round(curve.getLength() / .1)), wd = (r.width ?? .25) / 2, pos = [], up = new THREE.Vector3(0, 1, 0);
    for (let i = 0; i <= N; i++) { const p = curve.getPointAt(i / N), tg = curve.getTangentAt(i / N), n = new THREE.Vector3().crossVectors(up, tg).normalize().multiplyScalar(wd);
      const y = G.heightAt(p.x, p.z) + .02; pos.push(p.x + n.x, y, p.z + n.z, p.x - n.x, y, p.z - n.z); }
    const idx = []; for (let i = 0; i < N; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
    const m = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: r.color || (r.rail ? "#3b352f" : "#b9ab90"), roughness: 1, polygonOffset: true, polygonOffsetFactor: -2 }));
    m.receiveShadow = true; scene.add(m);
  }
  await addItems(set, spec, ctx, G);
  if (spec.beams) for (const b of spec.beams) scene.add(beam(b));
  if (spec.dust !== false) scene.add(dust(Object.assign({ area: [-w / 2, G.wl, -d / 2, w / 2, G.wl + 4, d / 2] }, spec.dust || {}), ctx));
  addEffects(set, spec, ctx);
  set.acts = spec.acts || [];
  set.anchor = n => set.anchors[n] || (set.items[n] ? (() => { const b = new THREE.Box3().setFromObject(set.items[n]); const c = b.getCenter(new THREE.Vector3()); return [c.x, b.max.y, c.z]; })() : null);
  set.ground = G; set.lights = Lg;
  scene.userData.ground = G;                                         // extras.js "trail" lies on it (the terrain; over water its surface)
  // blast damage: every prop inside r of the blast leans away from it, sinks and chars after t, the more the closer it stood
  const dmg = [];
  for (const bl of spec.damage || []) {
    const R = ctx.rng(bl.seed ?? 19), char = new THREE.Color(bl.char || "#2b2622");
    scene.children.forEach(o => {
      if (!o.userData || o.userData.s0 === undefined || o.userData.trail) return;   // a trail (extras.js) lies on the ground: never tipped / charred
      const dx = o.position.x - bl.at[0], dz = o.position.z - bl.at[1], d = Math.hypot(dx, dz);
      if (d > bl.r || (bl.keep || []).some(id => set.items[id] === o)) return;
      const mats = []; o.traverse(m => { if (m.isMesh && m.material && m.material.color) { m.material = m.material.clone(); mats.push([m.material, m.material.color.clone()]); } });
      dmg.push({ o, f: Math.pow(1 - d / bl.r, .7), dir: Math.atan2(dz, dx), jit: R(), t: bl.t, spd: bl.speed ?? 1.4, mats, char, y0: o.position.y, r0: o.rotation.clone() });
    });
  }
  set.damage = dmg;
  const B = spec.bake !== false ? bake(set, new Set(dmg.map(x => x.o)), new Set(dmg.map(x => x.o))) : null;
  const tBlast = Math.min(...dmg.map(x => x.t), 1e9);
  set.update = (t, shot) => {
    applyActs(set, t, ctx);
    if (B) { const after = t >= tBlast; for (const m of B.pre) m.visible = !after; for (const o of B.preObjs) o.visible = after; }
    for (const d of dmg) {                                         // before the blast: as built; after: leaning / sunk / charred
      const k = t < d.t ? 0 : ctx.ease("out", ctx.clamp((t - d.t) / (d.spd * (.6 + d.jit * .6))));
      const lean = d.f * k * THREE.MathUtils.degToRad(28 + d.jit * 40);
      d.o.rotation.set(d.r0.x + Math.sin(d.dir) * lean, d.r0.y, d.r0.z - Math.cos(d.dir) * lean);
      d.o.position.y = d.y0 - d.f * k * (.12 + d.jit * .1) * d.o.userData.s0;
      for (const [m, c0] of d.mats) m.color.copy(c0).lerp(d.char, d.f * k * .85);
    }
    scene.traverse(o => { if (o.userData.dust) o.userData.dust.uniforms.t.value = t; });
  };
  set.dof = spec.dof || { tilt: .75, tiltCenter: .5, maxblur: 10 };
  return set;
}

// ------------------------------------------------------------------ STUDIO: an object (or figures) in a soft void
async function studio(id, spec, ctx) {
  const scene = new THREE.Scene(), set = { id, scene, items: {}, acts: [], fx: [], anchors: Object.assign({}, spec.anchors || {}) };
  const bg = spec.bg || ["#2b2f35", "#0b0c0e"]; voidBackground(scene, bg[0], bg[1], .5);
  scene.fog = new THREE.Fog(spec.fogColor || bg[1], spec.fogNear ?? 14, spec.fogFar ?? 60); scene.environment = ctx.ENV;
  const floor = new THREE.Mesh(new THREE.CircleGeometry(60, 96), new THREE.MeshStandardMaterial({ color: spec.floor || "#2e3136", roughness: .85, envMapIntensity: .3 }));
  floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  if (spec.plinth) { const p = spec.plinth; const m = new THREE.Mesh(new THREE.CylinderGeometry(p.r ?? 1.6, (p.r ?? 1.6) * 1.02, p.h ?? .35, 96), new THREE.MeshStandardMaterial({ color: p.color || "#3a3e45", roughness: .6 }));
    m.position.y = (p.h ?? .35) / 2; m.receiveShadow = m.castShadow = true; scene.add(m); }
  const Lg = lights(scene, Object.assign({ light: Object.assign({ keyDir: [-4, 7, 3], keyInt: 2.6 }, spec.light || {}) }, spec), ctx, 8);
  if (spec.spot !== false) {                                         // the hero spotlight from above + its visible cone in the haze
    const sp = new THREE.SpotLight(spec.spotColor || "#fff0dc", spec.spotInt ?? 260, 40, THREE.MathUtils.degToRad(spec.spotAngle ?? 24), .55, 1.6);
    sp.position.set(...(spec.spotFrom || [0, 9, 1])); sp.target.position.set(0, 0, 0); sp.castShadow = true; sp.shadow.mapSize.set(2048, 2048); sp.shadow.radius = 8;
    sp.shadow.bias = spec.shadowBias ?? -.0006; sp.shadow.normalBias = .015; sp.shadow.camera.near = .5; sp.shadow.camera.far = 25;   // no streaky acne on the floor
    scene.add(sp); scene.add(sp.target);
    if (spec.cone !== false) scene.add(beam({ from: spec.spotFrom || [0, 9, 1], to: [0, 0, 0], len: 10, radius: 3.2, alpha: spec.coneAlpha ?? .1, color: spec.spotColor || "#fff0dc" }));
  }
  await addItems(set, spec, ctx, null);
  if (spec.bake !== false) bake(set);
  if (spec.dust !== false) scene.add(dust(Object.assign({ area: [-5, 0, -4, 5, 6, 4], n: 400 }, spec.dust || {}), ctx));
  addEffects(set, spec, ctx);
  set.acts = spec.acts || [];
  set.anchor = n => set.anchors[n] || (set.items[n] ? (() => { const b = new THREE.Box3().setFromObject(set.items[n]); const c = b.getCenter(new THREE.Vector3()); return [c.x, c.y, c.z]; })() : null);
  set.lights = Lg;
  set.update = (t) => { applyActs(set, t, ctx); scene.traverse(o => { if (o.userData.dust) o.userData.dust.uniforms.t.value = t; }); };
  set.dof = spec.dof || { aperture: 1.6, maxblur: 10 };
  return set;
}

// ------------------------------------------------------------------ ROOM: walls, a window throwing a light shaft, figures
async function room(id, spec, ctx) {
  // the CASE FILE upgrade (interior.js): textured floors / walls / wainscot, ceiling lamps with their pools of light, windows at
  // night, an airliner cabin. The old sunlit room below stays exactly as it was for docs that use none of the new keys.
  if (spec.lamps || spec.windows || spec.shape || spec.night || spec.walls || spec.ceiling || spec.wainscot || (spec.floor && typeof spec.floor === "object") || (spec.wall && typeof spec.wall === "object"))
    return interior(id, spec, ctx, HELP);
  const scene = new THREE.Scene(), set = { id, scene, items: {}, acts: [], fx: [], anchors: Object.assign({}, spec.anchors || {}) };
  const [w, d, h] = spec.size || [8, 6, 3.2]; scene.background = new THREE.Color(spec.bg || "#0d0f12"); scene.environment = ctx.ENV;
  scene.fog = new THREE.FogExp2(spec.fogColor || "#14171b", spec.haze ?? .035);
  const wm = new THREE.MeshStandardMaterial({ color: spec.wall || "#8c8a85", roughness: .95 }), fm = new THREE.MeshStandardMaterial({ color: spec.floor || "#5b5249", roughness: .9 });
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(w, d), fm); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  const back = new THREE.Mesh(new THREE.BoxGeometry(w, h, .15), wm); back.position.set(0, h / 2, -d / 2); back.receiveShadow = back.castShadow = true; scene.add(back);
  // the side wall with a window hole: four boxes around the opening, the sun comes through it
  const win = spec.window || { at: 0, w: 1.4, h: 1.6, sill: 1.0 }, sx = w / 2;
  const seg = (y0, y1, z0, z1) => { const m = new THREE.Mesh(new THREE.BoxGeometry(.15, y1 - y0, z1 - z0), wm); m.position.set(sx, (y0 + y1) / 2, (z0 + z1) / 2); m.castShadow = m.receiveShadow = true; scene.add(m); };
  seg(0, h, -d / 2, win.at - win.w / 2); seg(0, h, win.at + win.w / 2, d / 2); seg(0, win.sill, win.at - win.w / 2, win.at + win.w / 2); seg(win.sill + win.h, h, win.at - win.w / 2, win.at + win.w / 2);
  const sunDir = spec.sunDir || [9, 6, 2];
  const sun = new THREE.DirectionalLight(spec.sun || "#fff1d8", spec.sunInt ?? 5); sun.position.set(sx + sunDir[0], sunDir[1], win.at + sunDir[2]); sun.target.position.set(-1, 0, win.at - 1);
  sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 3; const c = sun.shadow.camera; c.left = -8; c.right = 8; c.top = 8; c.bottom = -8; scene.add(sun); scene.add(sun.target);
  scene.add(new THREE.HemisphereLight("#9fb2c6", "#2a241e", spec.fill ?? .35));
  const out = new THREE.Mesh(new THREE.PlaneGeometry(14, 10), new THREE.MeshBasicMaterial({ color: new THREE.Color(spec.outside || spec.sun || "#fff1d8").multiplyScalar(spec.outsideInt ?? 2.2), fog: false }));
  out.position.set(sx + 3.5, h / 2, win.at); out.rotation.y = -Math.PI / 2; scene.add(out);       // what the window looks out on: bright, so the figures read as silhouettes
  scene.add(beam({ from: [sx + 2.5, win.sill + win.h + 1.5, win.at + .5], to: [-1.5, 0, win.at - .8], len: 9, radius: 1.3, alpha: spec.shaft ?? .22, color: spec.sun || "#fff1d8" }));
  await addItems(set, spec, ctx, null);
  if (spec.dust !== false) scene.add(dust(Object.assign({ area: [-w / 2, 0, -d / 2, w / 2, h, d / 2], n: 500, size: 10 }, spec.dust || {}), ctx));
  addEffects(set, spec, ctx);
  set.acts = spec.acts || [];
  set.anchor = n => set.anchors[n] || (set.items[n] ? (() => { const b = new THREE.Box3().setFromObject(set.items[n]); const c = b.getCenter(new THREE.Vector3()); return [c.x, b.max.y * .9, c.z]; })() : null);
  set.update = (t) => { applyActs(set, t, ctx); scene.traverse(o => { if (o.userData.dust) o.userData.dust.uniforms.t.value = t; }); };
  set.dof = spec.dof || { aperture: 1.4, maxblur: 9 };
  return set;
}

// ------------------------------------------------------------------ MAP: a dark map table, land in relief, routes that draw
function ribbon(points, width, color, ctx, o = {}) {
  // a flat ribbon along a path, drawn by a progress uniform (0..1), optionally dashed, with a soft glow
  const curve = new THREE.CatmullRomCurve3(points, false, "centripetal"), N = Math.max(16, Math.round(curve.getLength() / .05));
  const pos = [], uv = [], up = new THREE.Vector3(0, 1, 0);
  for (let i = 0; i <= N; i++) { const p = curve.getPointAt(i / N), tg = curve.getTangentAt(i / N), n = new THREE.Vector3().crossVectors(up, tg).normalize().multiplyScalar(width / 2);
    pos.push(p.x + n.x, p.y, p.z + n.z, p.x - n.x, p.y, p.z - n.z); uv.push(i / N, 0, i / N, 1); }
  const idx = []; for (let i = 0; i < N; i++) idx.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx);
  g.computeVertexNormals();                                          // the AO pass reads normals: without them a route rendered black
  const len = curve.getLength();
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, fog: false,
    uniforms: { color: { value: new THREE.Color(color) }, prog: { value: 0 }, dash: { value: o.dash ?? 0 }, len: { value: len }, alpha: { value: o.alpha ?? 1 } },
    vertexShader: "varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}",
    fragmentShader: "uniform vec3 color;uniform float prog,dash,len,alpha;varying vec2 vUv;void main(){if(vUv.x>prog)discard;float e=1.-pow(abs(vUv.y-.5)*2.,3.);float d=dash>0.?step(.45,fract(vUv.x*len/dash)):1.;float head=smoothstep(prog-.02,prog,vUv.x)*.6;gl_FragColor=vec4(color*(1.+head),alpha*e*d);}" });
  const mesh = new THREE.Mesh(g, m); mesh.renderOrder = 5;
  const grp = new THREE.Group(); grp.add(mesh);
  const head = new THREE.Mesh(new THREE.SphereGeometry(width * 1.1, 16, 12), new THREE.MeshBasicMaterial({ color, fog: false })); head.visible = false; grp.add(head);
  grp.userData.setProgress = k => { m.uniforms.prog.value = k; head.visible = o.head !== false && k > .001 && k < .999; if (head.visible) head.position.copy(curve.getPointAt(Math.min(1, k))); };
  grp.userData.fadeTo = s => { m.uniforms.alpha.value = (o.alpha ?? 1) * s; };
  return grp;
}

async function map(id, spec, ctx) {
  const scene = new THREE.Scene(), set = { id, scene, items: {}, acts: [], fx: [], anchors: Object.assign({}, spec.anchors || {}) };
  const bg = spec.bg || ["#1b2027", "#08090b"]; voidBackground(scene, bg[0], bg[1], .5); scene.fog = new THREE.Fog(bg[1], spec.fogNear ?? 40, spec.fogFar ?? 140); scene.environment = ctx.ENV;
  const geo = ctx.DOC.geo?.[spec.geo || id] || { land: [], lines: [] };     // local x/z (map units), projected by build
  const [w, d] = spec.size || geo.size || [30, 20];
  const sea = new THREE.Mesh(new THREE.BoxGeometry(w, .4, d), new THREE.MeshStandardMaterial({ color: spec.sea || "#1f3440", roughness: .55, envMapIntensity: .5 }));
  sea.position.y = -.2; sea.receiveShadow = true; scene.add(sea);
  // the table edge below the map (a physical object on a desk, not a flat graphic)
  const table = new THREE.Mesh(new THREE.BoxGeometry(w + .6, .9, d + .6), new THREE.MeshStandardMaterial({ color: spec.table || "#2a221c", roughness: .7 })); table.position.y = -.85; table.receiveShadow = table.castShadow = true; scene.add(table);
  if (spec.grid !== false) {                                         // a fine graticule on the sea
    const gm = new THREE.LineBasicMaterial({ color: spec.gridColor || "#4f6b78", transparent: true, opacity: spec.gridAlpha ?? .25 }), gp = [];
    const st = spec.gridStep || Math.max(w, d) / 12;
    for (let x = -w / 2; x <= w / 2 + 1e-6; x += st) gp.push(x, .005, -d / 2, x, .005, d / 2);
    for (let z = -d / 2; z <= d / 2 + 1e-6; z += st) gp.push(-w / 2, .005, z, w / 2, .005, z);
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(gp, 3)); scene.add(new THREE.LineSegments(g, gm));
  }
  const landM = new THREE.MeshStandardMaterial({ color: spec.land || "#9a9384", roughness: .9, envMapIntensity: .4 });
  const hiM = new THREE.MeshStandardMaterial({ color: spec.highlight || "#e9b44c", roughness: .8 });
  for (const poly of geo.land) {                                      // each land polygon extruded a little (relief), bevelled coasts
    const sh = new THREE.Shape(poly.ring.map(([x, z]) => new THREE.Vector2(x, -z)));
    for (const hole of poly.holes || []) sh.holes.push(new THREE.Path(hole.map(([x, z]) => new THREE.Vector2(x, -z))));
    const area = Math.abs(THREE.ShapeUtils.area(sh.getPoints()));
    if (area < 1e-4) continue;                                        // a speck of an island: nothing to see, and its bevel made NaN geometry
    const ex = new THREE.ExtrudeGeometry(sh, { depth: spec.relief ?? .12, bevelEnabled: area > .05, bevelThickness: .03, bevelSize: Math.min(.03, Math.sqrt(area) * .05), bevelSegments: 2, curveSegments: 1 });
    ex.rotateX(-Math.PI / 2);
    const m = new THREE.Mesh(ex, poly.hi ? hiM : landM); m.castShadow = m.receiveShadow = true; scene.add(m);
  }
  if (geo.lines?.length) {                                            // borders / coasts as fine lines on top
    const lp = []; for (const ln of geo.lines) for (let i = 0; i < ln.length - 1; i++) lp.push(ln[i][0], (spec.relief ?? .12) + .035, ln[i][1], ln[i + 1][0], (spec.relief ?? .12) + .035, ln[i + 1][1]);
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(lp, 3));
    scene.add(new THREE.LineSegments(g, new THREE.LineBasicMaterial({ color: spec.lineColor || "#6d6658", transparent: true, opacity: .6 })));
  }
  const Lg = lights(scene, Object.assign({ light: Object.assign({ keyDir: [-10, 16, 8], keyInt: 1.35, fillInt: .4 }, spec.light || {}) }, spec), ctx, Math.max(w, d) * .7);
  const Y = (spec.relief ?? .12) + .05;
  scene.userData.ground = { heightAt: () => (spec.relief ?? .12) + .03 };   // extras.js "trail": on the land's top (relief + its bevel)
  for (const p of geo.points || []) set.anchors[p.id] = [p.x, Y, p.z];
  for (const r of spec.routes || []) {                              // a route: points (anchor ids or [x, z]) -> a ribbon that draws
    const pts = r.path.map(q => typeof q === "string" ? set.anchors[q] : [q[0], Y + (r.lift ?? .02), q[1]]).filter(Boolean).map(p => new THREE.Vector3(p[0], Y + (r.lift ?? .02), p[2]));
    if (r.arc) { const a = pts[0], b = pts[pts.length - 1], mid = a.clone().lerp(b, .5); mid.y += a.distanceTo(b) * r.arc; pts.splice(1, pts.length - 2, mid); }
    const rib = ribbon(pts, r.width ?? .12, r.color || "#e9b44c", ctx, r); scene.add(rib); if (r.id) set.items[r.id] = rib;
    rib.userData.setProgress(r.start ?? 0);
  }
  for (const p of spec.pins || []) {                                 // pins: a disc + a stick + a pulsing ring
    const at = typeof p.at === "string" ? set.anchors[p.at] : [p.at[0], Y, p.at[1]]; if (!at) continue;
    const g = new THREE.Group(); g.position.set(...at);
    const dot = new THREE.Mesh(new THREE.CylinderGeometry(p.r ?? .12, p.r ?? .12, .05, 32), new THREE.MeshStandardMaterial({ color: p.color || "#f2efe8", emissive: p.color || "#f2efe8", emissiveIntensity: .4 }));
    g.add(dot); const ring = new THREE.Mesh(new THREE.RingGeometry(.9, 1, 64), new THREE.MeshBasicMaterial({ color: p.color || "#f2efe8", transparent: true, side: THREE.DoubleSide, depthWrite: false, fog: false }));
    ring.rotation.x = -Math.PI / 2; ring.position.y = .03; g.add(ring);
    g.userData.pulse = { ring, r: p.r ?? .12, from: p.pulse ?? 0 };
    scene.add(g); if (p.id) set.items[p.id] = g; if (p.hidden) g.visible = false;
  }
  for (const a of spec.areas || []) {                               // a zone: a circle (km radius in map units) or a polygon, filled + edged
    const g = new THREE.Group();
    const shape = a.circle ? (() => { const s = new THREE.Shape(); s.absarc(0, 0, a.circle, 0, Math.PI * 2, false); return s; })() : new THREE.Shape(a.poly.map(([x, z]) => new THREE.Vector2(x, -z)));
    const fill = new THREE.Mesh(new THREE.ShapeGeometry(shape, 64), new THREE.MeshBasicMaterial({ color: a.color || "#d9534f", transparent: true, opacity: a.alpha ?? .25, depthWrite: false, fog: false }));
    fill.rotation.x = -Math.PI / 2; g.add(fill);
    const edge = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(shape.getPoints(96).map(p => new THREE.Vector3(p.x, 0, -p.y))), new THREE.LineBasicMaterial({ color: a.color || "#d9534f", transparent: true, fog: false }));
    edge.position.y = .01; g.add(edge);
    const at = a.at ? (typeof a.at === "string" ? set.anchors[a.at] : [a.at[0], Y, a.at[1]]) : [0, Y, 0]; g.position.set(at[0], Y + .02, at[2]);
    g.userData.fadeTo = s => { fill.material.opacity = (a.alpha ?? .25) * s; edge.material.opacity = s; };
    scene.add(g); if (a.id) set.items[a.id] = g; if (a.hidden) g.visible = false;
  }
  await addItems(set, spec, ctx, { heightAt: () => Y - .05, isLand: () => true });
  if (spec.dust !== false) scene.add(dust(Object.assign({ area: [-w / 2, 0, -d / 2, w / 2, 5, d / 2], n: 400, alpha: .2 }, spec.dust || {}), ctx));
  addEffects(set, spec, ctx);
  set.acts = spec.acts || [];
  set.anchor = n => set.anchors[n] || (set.items[n] ? (() => { const v = new THREE.Vector3(); set.items[n].getWorldPosition(v); return [v.x, v.y, v.z]; })() : null);
  set.update = (t) => {
    applyActs(set, t, ctx);
    for (const it of Object.values(set.items)) { const pu = it.userData.pulse; if (pu) { const k = ((t - pu.from) % 2) / 2; pu.ring.scale.setScalar(pu.r * (1.2 + 5 * k)); pu.ring.material.opacity = t < pu.from ? 0 : .7 * (1 - k); } }
    scene.traverse(o => { if (o.userData.dust) o.userData.dust.uniforms.t.value = t; });
  };
  set.dof = spec.dof || { tilt: .6, tiltCenter: .5, maxblur: 8 };
  return set;
}

const HELP = { beam, dust, lights, addItems, applyActs, addEffects, voidBackground, L1 };
const BUILDERS = { diorama, studio, room, map, street: (id, spec, ctx) => street(id, spec, ctx, HELP) };
export async function buildSet(id, spec, ctx) {
  const f = BUILDERS[spec.type || "diorama"];
  if (!f) throw new Error(`[doc3d] unknown set type "${spec.type}" (${Object.keys(BUILDERS).join(", ")})`);
  return f(id, spec, ctx);
}
export { MATS };
