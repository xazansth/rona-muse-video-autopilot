// doc3d acting (round 2): realistic people (people.py looks) that ACT on top of the 86 UAL clips instead of only holding a pose.
//   * "idle" (default on): breathing, a slow weight sway in the spine, small head movement - no frozen statues ("idle": false = off)
//   * "talk": {"t": "@word", "until": "@word", "hand": "r" | "l" | "both", "energy": 1} = talking hands synced to the voice: the
//     forearms come up, the hands move on the stressed words (the build writes their times from words.json), the palms open on some
//     beats, the other hand joins now and then, the head nods a little on the beats; the hands drop in pauses longer than ~0.9 s
//   * "gestures": [{"t", "until" | "dur", "do": open | present | count | shrug | stop | chest | explain | nod | shake, "hand",
//     "n": 3 (count: the fingers go 1, 2, 3 across the gesture)}] = one gesture on its words (eased in / out over ~0.35 s)
//   * "hold": "briefcase" | "folder" | "papers" | "cup" | {"kind", "hand": "l" | "r", ...the prop's own keys} = a prop in the hand,
//     the arm posed to carry it (a briefcase hangs from a gripping hand, a folder is held against the chest, papers are read in front,
//     a cup at chest height); walking people carry it too (it is attached to the hand bone)
// Arm targets are in the body frame from the chest bone (metres at 1.75 m: x = the person's own left, y up, z forward); two-bone reach
// for the arm, the hand turned so its palm faces "up" / "in" / "out" / "back", the fingers from props.js HAND_POSES.
import * as THREE from "three";
import { reach, applyHand, HAND_POSES } from "./props.js";
import { makeKit } from "./kit.js";

const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };
export const ARM = {
  talk: { r: [-.17, -.21, .25], palm: "in", fingers: "relaxed" },
  open: { r: [-.21, -.19, .31], palm: "up", fingers: "open" },
  present: { r: [-.42, -.15, .24], palm: "up", fingers: "open" },
  count: { r: [-.1, -.03, .31], palm: "out", fingers: "one" },
  chest: { r: [-.03, -.1, .12], palm: "back", fingers: "open" },
  stop: { r: [-.11, .02, .37], palm: "out", fingers: "five" },
  shrug: { r: [-.33, -.3, .17], l: [.33, -.3, .17], palm: "up", fingers: "open", shoulders: .09 },
  explain: { r: [-.16, -.17, .3], l: [.16, -.19, .28], palm: "in", fingers: "open" },
  folder: { l: [.07, -.2, .15], palm: "back", fingers: "grip" },
  papers: { r: [-.13, -.13, .33], palm: "up", fingers: "grip" },
  cup: { r: [-.13, -.16, .25], palm: "in", fingers: "grip" },
};
const PALM = { up: [[0, 1, 0], [-.25, 0, 1]], in: [[1, 0, 0], [0, .15, 1]], out: [[0, 0, 1], [0, 1, 0]], back: [[0, 0, -1], [1, .25, 0]], down: [[0, -1, 0], [0, 0, 1]] };

function wp(b, v = new THREE.Vector3()) { return b.getWorldPosition(v); }
function turnWorld(bone, q) {                                         // a world-space rotation applied to a bone
  const pq = bone.parent.getWorldQuaternion(new THREE.Quaternion()), wq = bone.getWorldQuaternion(new THREE.Quaternion());
  bone.quaternion.copy(pq.invert().multiply(q.clone().multiply(wq))); bone.updateMatrixWorld(true);
}
function basis(f, n) {                                                // x = fingers, y = palm normal (made orthogonal), z = x cross y
  const x = f.clone().normalize(), y = n.clone().sub(x.clone().multiplyScalar(n.dot(x))).normalize(), z = new THREE.Vector3().crossVectors(x, y);
  return new THREE.Matrix4().makeBasis(x, y, z);
}
function orientHand(o, side, fW, nW) {                                // turn the hand so its fingers / palm face fW / nW (world)
  const hand = o.getObjectByName("hand_" + side), mid = o.getObjectByName("middle_01_" + side), ix = o.getObjectByName("index_01_" + side), pk = o.getObjectByName("pinky_01_" + side);
  if (!hand || !mid || !ix || !pk) return;
  const H = wp(hand), d0 = wp(mid).sub(H).normalize(), a = wp(ix).sub(wp(pk)).normalize();
  const n = (side === "l" ? new THREE.Vector3().crossVectors(d0, a) : new THREE.Vector3().crossVectors(a, d0)).normalize();
  const Mc = basis(d0, n), Mt = basis(fW, nW);
  const R = new THREE.Matrix4().multiplyMatrices(Mt, Mc.clone().transpose());
  let q = new THREE.Quaternion().setFromRotationMatrix(R);
  if (q.w < 0) { q.x = -q.x; q.y = -q.y; q.z = -q.z; q.w = -q.w; }  // the short way round
  const ang = 2 * Math.acos(Math.min(1, q.w));
  // never break the wrist - a SOFT limit (round 3): the old hard clamp at 1.4 rad flipped the hand 90-120 degrees in a frame when the
  // turn it needed crossed the limit; past ~1.0 rad the turn is compressed smoothly towards 1.4 (continuous in the target)
  const lim = ang < 1.0 ? ang : 1.0 + .4 * Math.tanh((ang - 1.0) / .4);
  if (ang > 1e-4 && lim < ang) q = new THREE.Quaternion().slerp(q, lim / ang);
  turnWorld(hand, q);
}
function lerpPose(a, b, w) {                                          // two HAND_POSES blended
  const A = typeof a === "string" ? HAND_POSES[a] || HAND_POSES.relaxed : a, B = typeof b === "string" ? HAND_POSES[b] || HAND_POSES.relaxed : b, out = {};
  for (const k of ["thumb", "index", "middle", "ring", "pinky"]) out[k] = A[k].map((v, i) => v + (B[k][i] - v) * w);
  out.close = (A.close ?? 0) + ((B.close ?? 0) - (A.close ?? 0)) * w; return out;
}
function hash(i, s) { const x = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return x - Math.floor(x); }

// props held in the hand: built by kit.js (briefcase, docs) or here (cup), placed in the body frame, then attached to the hand bone
async function heldProp(kind, spec, ctx) {
  if (kind === "cup") {
    const g = new THREE.Group(), cer = new THREE.MeshPhysicalMaterial({ color: spec.color || "#e9e4da", roughness: .25, clearcoat: .6 });
    const body = new THREE.Mesh(new THREE.CylinderGeometry(.041, .034, .095, 28, 1, true), cer); body.position.y = .0475; g.add(body);
    const base = new THREE.Mesh(new THREE.CircleGeometry(.034, 28), cer); base.rotation.x = Math.PI / 2; g.add(base);
    const cof = new THREE.Mesh(new THREE.CircleGeometry(.039, 28), new THREE.MeshPhysicalMaterial({ color: "#2a170c", roughness: .15 })); cof.rotation.x = -Math.PI / 2; cof.position.y = .082; g.add(cof);
    const hd = new THREE.Mesh(new THREE.TorusGeometry(.024, .006, 10, 24, Math.PI * 1.25), cer); hd.position.set(.045, .05, 0); hd.rotation.z = -Math.PI / 2 - .4; g.add(hd);
    return g;
  }
  if (kind === "briefcase") return makeKit(Object.assign({}, spec, { kind: "briefcase", open: 0 }), ctx);
  if (kind === "folder") return makeKit(Object.assign({ n: 4 }, spec, { kind: "docs", folder: { label: spec.label || "CASE FILE", sub: spec.sub || "", stamp: spec.stamp } }), ctx);
  if (kind === "papers") return makeKit(Object.assign({ n: 2 }, spec, { kind: "docs", top: { title: spec.title || "REPORT", lines: ["~", "~"] } }), ctx);
  return null;
}

export async function actor(g, o, s, ctx, hands) {
  const X = o.getObjectByName("Armature")?.userData || {};
  const B = n => o.getObjectByName(n);
  const chest = B("spine_03"); if (!chest || !B("hand_r")) return null;
  const idle = s.idle !== false, talk = s.talk && typeof s.talk === "object" ? s.talk : null;
  const gest = (s.gestures || []).map(x => Object.assign({}, x, { until: x.until ?? (x.t + (x.dur ?? 1.6)) })).filter(x => x.t !== undefined);
  let hold = s.hold ? (typeof s.hold === "string" ? { kind: s.hold } : Object.assign({}, s.hold)) : null;
  if (!idle && !talk && !gest.length && !hold) return null;
  const k = (o.scale.x * (X.height || 1.75)) / 1.75;
  const seed = (s._seed ?? 0) + (s.id ? [...s.id].reduce((a, c) => a + c.charCodeAt(0), 0) : 7), ph = hash(seed, 1) * 6.28;
  const walking = /Walk|Jog|Run|Sprint/i.test(s.pose || "");
  const handBase = typeof s.hands === "string" ? s.hands : (talk || gest.length ? "curled" : "relaxed");   // talkers rest curled
  const still = !g.userData.animate;
  const bones = []; o.traverse(b => { if (b.isBone) bones.push(b); });
  let base = null;                                                    // a still pose: every bone as posed at load (restored each frame)
  const body = (v, sd) => { const p = new THREE.Vector3(v[0] * k, v[1] * k, v[2] * k); return p; };
  const gq = () => g.getWorldQuaternion(new THREE.Quaternion());
  const toG = new THREE.Matrix4();
  const chestG = () => { g.updateMatrixWorld(true); toG.copy(g.matrixWorld).invert(); return wp(chest).applyMatrix4(toG).add(new THREE.Vector3(0, .1 * k, 0)); };   // the
  // chest bone sits at the lower ribs: the body frame's origin is 10 cm above it (mid-chest)
  const dirW = v => new THREE.Vector3(...v).normalize().applyQuaternion(gq());
  // one arm to a body-frame target, its palm / fingers, blended over the current pose by w
  const arm = (side, target, palm, fingers, w, extra) => {
    if (w < .002) return;
    const up = B("upperarm_" + side), lo = B("lowerarm_" + side), ha = B("hand_" + side); if (!up || !lo || !ha) return;
    const q0 = [up.quaternion.clone(), lo.quaternion.clone(), ha.quaternion.clone()];
    const off = target.slice(); if (side === "l" && extra?.mirror) off[0] = -off[0];
    const T = chestG().add(body(off));
    if (extra?.dy) T.y += extra.dy * k; if (extra?.dz) T.z += extra.dz * k; if (extra?.dx) T.x += extra.dx * k * (side === "l" ? -1 : 1);
    reach(o, side, T);
    const P = PALM[palm] || PALM.in, sx = side === "l" ? -1 : 1;
    const fW = dirW([P[1][0] * sx, P[1][1], P[1][2]]), nW = dirW([P[0][0] * sx, P[0][1], P[0][2]]);
    if (extra?.palmUp) nW.lerp(dirW([0, 1, 0]), extra.palmUp).normalize();
    orientHand(o, side, fW, nW);
    const q1 = [up.quaternion.clone(), lo.quaternion.clone(), ha.quaternion.clone()];
    [up, lo, ha].forEach((b, i) => { b.quaternion.copy(q0[i]).slerp(q1[i], w); b.updateMatrixWorld(true); });
    if (hands && fingers) applyHand(hands[side], lerpPose(handBase, fingers, w));
  };
  const spin = (name, axis, ang) => { const b = B(name); if (b && Math.abs(ang) > 1e-5) turnWorld(b, new THREE.Quaternion().setFromAxisAngle(dirW(axis), ang)); };
  // ---- the prop in the hand
  let holdArm = null;
  if (hold) {
    const kind = hold.kind || "briefcase", side = hold.hand || (kind === "folder" ? "l" : "r");
    holdArm = kind === "briefcase" ? { side, fingers: "grip" } : Object.assign({ side }, ARM[kind] || ARM.cup, { target: (ARM[kind] || ARM.cup)[side] || (ARM[kind] || ARM.cup).r || (ARM[kind] || ARM.cup).l });
    const pr = await heldProp(kind, hold, ctx);
    if (pr) {
      pr.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
      if (holdArm.target) arm(side, holdArm.target, holdArm.palm, holdArm.fingers, 1, { mirror: false });
      else if (hands) applyHand(hands[side], "grip");
      g.updateMatrixWorld(true);
      const ha = B("hand_" + side), mid = B("middle_01_" + side), palmC = wp(ha).lerp(wp(mid), .75);
      pr.scale.setScalar(1 / (g.getWorldScale(new THREE.Vector3()).x || 1));
      const fwd = dirW([0, 0, 1]), upv = dirW([0, 1, 0]), lft = dirW([1, 0, 0]);
      const m4 = new THREE.Matrix4();
      if (kind === "briefcase") {                                      // hanging: the handle (on the case's +z face) up, its width along
        m4.makeBasis(fwd, lft, upv);                                    // the walking direction; the handle point in the palm
        pr.quaternion.setFromRotationMatrix(m4);
        const hp = new THREE.Vector3(0, (hold.h ?? .1) * .55, (hold.d ?? .34) / 2 + .03).applyQuaternion(pr.quaternion).multiplyScalar(pr.scale.x);
        pr.position.copy(palmC).sub(hp).add(upv.clone().multiplyScalar(-.01));
      } else if (kind === "folder" || kind === "papers") {               // a folder upright against the chest; papers tilted up to read
        const tilt = kind === "papers" ? .9 : .15, face = kind === "papers" ? -1 : 1;   // papers face the reader
        const yv = fwd.clone().multiplyScalar(Math.cos(tilt) * face).add(upv.clone().multiplyScalar(Math.sin(tilt))).normalize();
        const zv = upv.clone().multiplyScalar(Math.cos(tilt)).sub(fwd.clone().multiplyScalar(Math.sin(tilt) * face)).normalize().negate();
        m4.makeBasis(new THREE.Vector3().crossVectors(yv, zv), yv, zv); pr.quaternion.setFromRotationMatrix(m4);
        pr.position.copy(palmC).add(upv.clone().multiplyScalar(kind === "papers" ? .03 : .08)).add(fwd.clone().multiplyScalar(kind === "folder" ? .03 : 0));
      } else {                                                          // the cup: upright, its side in the palm
        pr.position.copy(palmC).add(lft.clone().multiplyScalar(side === "r" ? .035 : -.035)).add(upv.clone().multiplyScalar(-.045));
      }
      ha.attach(pr);
    }
  }
  const flut = s.flutter ? flutter(o, +s.flutter) : null;              // a coat blown by the wind
  return function life(t) {
    if (flut) flut(t);
    if (still) {
      if (!base) base = bones.map(b => b.quaternion.clone());
      else bones.forEach((b, i) => b.quaternion.copy(base[i]));
      o.updateMatrixWorld(true);
    }
    if (idle) {                                                         // breathing + a slow sway + small head moves
      const br = Math.sin(t * 6.283 / 4.2 + ph);
      spin("spine_02", [1, 0, 0], .011 * br); spin("spine_03", [1, 0, 0], .007 * br);
      if (!walking) { spin("spine_01", [0, 0, 1], .012 * Math.sin(t * 6.283 / 7.3 + ph * 1.7)); spin("spine_02", [0, 1, 0], .01 * Math.sin(t * 6.283 / 9.1 + ph)); }
      spin("neck_01", [0, 1, 0], .03 * Math.sin(t * 6.283 / 5.3 + ph) + .014 * Math.sin(t * 6.283 / 2.7 + ph * 2.3));
      spin("Head", [1, 0, 0], .016 * Math.sin(t * 6.283 / 3.9 + ph * 1.3));
    }
    // ---- gestures on their words (the last active one per hand wins)
    let usedR = false, usedL = false, nodAmt = 0, shakeAmt = 0;
    for (const G of gest) {
      if (t < G.t - .4 || t > G.until + .4) continue;
      const w = sm(G.t - .15, G.t + .45, t) * (1 - sm(G.until - .45, G.until + .1, t));   // round 3: eased over ~14 frames (it snapped)
      if (G.do === "nod") { nodAmt += w * Math.sin((t - G.t) * 9) * .09; continue; }
      if (G.do === "shake") { shakeAmt += w * Math.sin((t - G.t) * 8) * .12; continue; }
      const A = ARM[G.do] || ARM.open, hand = G.hand || (A.l && A.r ? "both" : "r");
      let fingers = A.fingers;
      if (G.do === "count") { const n = Math.max(1, Math.min(5, G.n ?? 3)), NM = ["one", "two", "three", "four", "five"], step = Math.max(.2, (G.until - G.t) / n);
        const x = Math.max(0, (t - G.t) / step), i = Math.min(n - 1, Math.floor(x)), f = i >= n - 1 ? 0 : sm(.75, 1, x - i);   // the next finger
        fingers = lerpPose(NM[i], NM[Math.min(n - 1, i + 1)], f); }                                                       // comes up over ~.15 s
      if (hand !== "l") { arm("r", A.r || A.l.map((v, i) => i ? v : -v), A.palm, fingers, w, {}); usedR = true; }
      if (hand !== "r") { arm("l", A.l || A.r.map((v, i) => i ? v : -v), A.palm, fingers, w, {}); usedL = true; }
      if (A.shoulders) { spin("clavicle_r", [0, 0, 1], -A.shoulders * w); spin("clavicle_l", [0, 0, 1], A.shoulders * w); spin("Head", [0, 0, 1], .06 * w); }
    }
    // ---- talking hands on the voice
    if (talk && t > talk.t - .5 && t < (talk.until ?? 1e9) + .5) {
      let w = sm(talk.t - .2, talk.t + .45, t) * (1 - sm((talk.until ?? 1e9) - .45, (talk.until ?? 1e9) + .1, t));
      for (const [a, b] of talk._rest || []) w *= 1 - sm(a + .1, a + .6, t) * (1 - sm(b - .55, b - .05, t));
      const E = talk.energy ?? 1, beats = talk._beats || [];
      let dy = 0, dz = 0, open = 0, other = 0, nod = 0;
      for (let i = 0; i < beats.length; i++) {
        const d = t - beats[i]; if (d < -.65 || d > 1.2) continue;   // the window covers every ramp below (a cut-off mid-ramp = a jump)
        const env = Math.exp(-(((d - .06) / .2) ** 2));                // round 3: wider, softer beats (neighbouring beats no longer
        dy -= .04 * E * env; dz += .018 * E * env; nod += .03 * env;     // stack into a bob), the palm opens / the other hand joins
        if (hash(i, seed) > .55) open = Math.max(open, sm(-.42, .1, d) * (1 - sm(.55, 1.05, d)));   // over ~.5 s, not 2-3 frames
        if (hash(i, seed + 3) > .7) other = Math.max(other, sm(-.5, .1, d) * (1 - sm(.6, 1.1, d)));
      }
      const side = talk.hand || "r", sway = .025 * Math.sin(t * 2.1 + ph);
      const fo = lerpPose(handBase, "open", open);                       // the fingers open WITH the palm (they flipped at .5)
      if (side !== "l" && !usedR && !(holdArm && holdArm.side === "r")) arm("r", ARM.talk.r, "in", fo, w, { dy, dz, dx: sway, palmUp: open * .6 });
      if ((side === "both" || side === "l" || other > 0) && !usedL && !(holdArm && holdArm.side === "l")) arm("l", [.17, -.23, .23], "in", handBase, w * (side === "r" ? other : 1), { dy: dy * .6, dz: dz * .6, palmUp: open * .4 });
      nodAmt += nod * w;
    }
    if (holdArm && !still && holdArm.target) arm(holdArm.side, holdArm.target, holdArm.palm, holdArm.fingers, 1, {});
    if (nodAmt) spin("Head", [1, 0, 0], nodAmt);
    if (shakeAmt) spin("neck_01", [0, 1, 0], shakeAmt);
  };
}

// ------------------------------------------------------------------ walking down stairs (sets.js act "stairs"): the legs reach the treads
// a two-bone leg reach in the plane that bends the knee forward; the foot turned flat on the tread (its rest orientation in the body)
const _restFoot = new WeakMap();
function restFootQ(o, side) {
  let m = _restFoot.get(o); if (!m) { m = {}; _restFoot.set(o, m); }
  if (m[side]) return m[side];
  let sk = null; o.traverse(x => { if (!sk && x.isSkinnedMesh) sk = x.skeleton; });
  const ft = o.getObjectByName("foot_" + side); if (!sk || !ft) return null;
  const bm = new THREE.Matrix4().copy(sk.boneInverses[sk.bones.indexOf(ft)]).invert(), q = new THREE.Quaternion();
  bm.decompose(new THREE.Vector3(), q, new THREE.Vector3()); m[side] = q; return q;
}
export function legTo(o, side, ankleW, pitch = 0) {
  const th = o.getObjectByName("thigh_" + side), ca = o.getObjectByName("calf_" + side), ft = o.getObjectByName("foot_" + side);
  if (!th || !ca || !ft) return;
  o.updateMatrixWorld(true);
  const S = wp(th), K = wp(ca), A = wp(ft), a = S.distanceTo(K), b = K.distanceTo(A);
  const c = Math.min(a + b - 1e-4, Math.max(Math.abs(a - b) + 1e-4, S.distanceTo(ankleW)));
  const oq = o.getWorldQuaternion(new THREE.Quaternion()), right = new THREE.Vector3(-1, 0, 0).applyQuaternion(oq);   // the knee bends forward
  const u = K.clone().sub(S), v = A.clone().sub(K), bend = u.angleTo(v);
  const want = Math.PI - Math.acos(Math.min(1, Math.max(-1, (a * a + b * b - c * c) / (2 * a * b))));
  turnWorld(ca, new THREE.Quaternion().setFromAxisAngle(right, -(want - bend)));
  const A2 = wp(ft);
  turnWorld(th, new THREE.Quaternion().setFromUnitVectors(A2.sub(S).normalize(), ankleW.clone().sub(S).normalize()));
  const rq = restFootQ(o, side);                                       // the foot flat (+ a little toe-down pitch while it swings)
  if (rq) { const want = oq.clone().multiply(rq); if (pitch) want.premultiply(new THREE.Quaternion().setFromAxisAngle(right, pitch));
    const pq = ft.parent.getWorldQuaternion(new THREE.Quaternion()); ft.quaternion.copy(pq.invert().multiply(want)); ft.updateMatrixWorld(true); }
}
// a coat that flutters in the wind ("flutter": 0..1 on a person in an overcoat): the coat skirt's vertices sway in the bind pose, more
// towards the hem, blown backwards a little
export function flutter(o, amount) {
  let mats = [];
  o.traverse(m => { if (m.isMesh && /coat_skirt/.test(m.name || m.material?.name || "")) mats.push(m.material); });
  const U = { uFlutT: { value: 0 }, uFlut: { value: amount } };
  for (const mt of mats) {
    const prev = mt.onBeforeCompile;
    mt.onBeforeCompile = (sh, r) => { if (prev) prev(sh, r); Object.assign(sh.uniforms, U);
      sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nuniform float uFlutT, uFlut;")
        .replace("#include <begin_vertex>", `#include <begin_vertex>
          { float hem = clamp((1.02 - position.y) / .55, 0., 1.); hem *= hem;
            float w = sin(uFlutT * 11. + position.x * 9. + position.y * 7.) * .6 + sin(uFlutT * 17.3 + position.z * 13. - position.y * 5.) * .4;
            transformed += normal * w * .02 * uFlut * hem; transformed.z -= (.03 + .012 * w) * uFlut * hem; transformed.y += .012 * uFlut * hem; }`); };   // round 3: damped (it flapped like a kilt)
    const key = mt.customProgramCacheKey ? mt.customProgramCacheKey() : "";
    mt.customProgramCacheKey = () => key + "-flutter";
    mt.needsUpdate = true;
  }
  return mats.length ? t => { U.uFlutT.value = t; } : null;
}
