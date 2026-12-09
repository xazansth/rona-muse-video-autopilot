// Stickman shorts engine (canvas 2D) - draws a scene description frame-exactly for the HyperFrames renderer.
// The page defines window.SCENE (format: studio/stickman/__init__.py) and loads this script. Every frame is computed
// from the timeline time (a GSAP property setter - the renderer SEEKS each frame and GSAP skips onUpdate on seek).
const S = window.SCENE, W = 1080, H = 1920;
// "aspect": "16:9" (long-form, V3.5): the canvas is 1920x1080 (CW x CH) and the SAME world (sets, props, figures, ground ~1400-1560) is
// seen through a wider window: zoom 1 shows KS = .75 -> 2560 x 1440 world px, centred on x 540 (x -740..1820), the ground at ~78 %
// of the frame (default camera y = ground - 400). W / H stay the world design size the sets are drawn in; XP = how much further the
// sets / floors paint left and right. Screen-space parts (header, captions, chapter cards, wipes, textures) use CW / CH.
// "part": {"t0", "dur"} = this page renders only [t0, t0 + dur) of the timeline (long videos render in parts, joined after).
const LAND = S.aspect === "16:9", CW = LAND ? 1920 : 1080, CH = LAND ? 1080 : 1920, KS = LAND ? (S.world_scale || .75) : 1, XP = LAND ? 1000 : 0;
const T_OFF = S.part ? S.part.t0 : 0, DUR = S.part ? S.part.dur : S.duration;
const GND0 = typeof S.ground === "number" ? S.ground : 1400;
const camY0 = b => LAND ? ((b && typeof b.ground === "number" ? b.ground : GND0) - (S.cam_dy ?? 400)) : 960;   // default camera y of a beat
let CY_BASE = 960;                                     // the current beat's default camera y (parallax reference)
const CAPY = LAND ? 985 : 1600, HDY = LAND ? 120 : 210, MID = CW / 2;   // default caption line / header centre (screen px), screen centre x
const cv = document.getElementById("c"); let g = cv.getContext("2d");
// theme "night" (from the 5-14 M view POV mindset shorts): near-black stage, white line figures, sets drawn dim + inverted, neon bloom
// "dark": true (theme classic_dark) = the night colour logic without its sets / bloom defaults
const NIGHT = S.theme === "night" || S.dark === true, DAYINK = "#141414";
let INK = S.ink || (NIGHT ? "#eef1f6" : DAYINK);
const BG = S.bg || (NIGHT ? "#050608" : "#f7f2e8"), ACC = S.accent || (NIGHT ? "#3d8bff" : "#17a34a"), RED = "#e5392b", GOLD = "#f6b40e", PAPER = "#ffffff";
const FILL = NIGHT ? "#0e1015" : PAPER;          // head / bubble / house body fill (dark in night so the white outlines glow)
const FONT = "Anton, 'Arial Black', Impact, sans-serif", SERIF = "HeadSerif, Georgia, serif", HAND = "Hand, 'Comic Sans MS', cursive";
// font registry: "font" / "caption_font" / "kicker_font" keys -> the embedded family (studio/stickman/__init__.py FONTS embeds the files)
const FAMS = { anton: FONT, serif: SERIF, hand: HAND, kalam: HAND, lilita: "Lilita, " + FONT, cinzel: "CinzelX, Georgia, serif",
  shippori: "Shippori, CinzelX, Georgia, serif", nunito: "NunitoX, 'Segoe UI', sans-serif", caveat: "CaveatX, " + HAND, marker: "MarkerX, " + HAND,
  grotesk: "InterTightX, 'Segoe UI', Arial, sans-serif", condensed: "BarlowCX, 'Arial Narrow', sans-serif", jakarta: "JakartaX, 'Segoe UI', sans-serif",
  montserrat: "MontX, 'Segoe UI', sans-serif", inter: "InterX, 'Segoe UI', Arial, sans-serif", raleway: "RalewayX, 'Segoe UI', sans-serif", archivo: "ArchivoBlackX, 'Arial Black', sans-serif" };
const PAL = S.palette || {};                      // named colours of the theme / era pack ("kimono", "violet" ...)
const PAL0 = !S.theme || S.theme === "night" ? {} : { kimono: "#26445c", hakama: "#7e7c79", obi: "#1b2f40", merchant: "#3d5a3a", stripe: "#d8c3a5", lantern: "#e8b25a", wood: "#5a3d2e",
  rice: "#d8c49a", turquoise: "#518d95", linen: "#f4e2cd", tunic: "#8c5d43", sandstone: "#dbb281", palm: "#7d9a5a", clay: "#a8664a", roman: "#a3262a",
  bronze: "#c9a24a", steel: "#8a9096", grass: "#7f9a52", tan: "#c8a77a", toga: "#efe6d2", violet: "#7b6fd0", violet_line: "#5e5298", crowd: "#b6b5b6",
  light: "#fbe3b0", cyan: "#63c1dc", electric: "#2f8fd8", success: "#5fbb59", slate: "#1d2733" };   // themed scenes: every era / theme colour name resolves (unthemed scenes keep CSS names like violet / tan as before)
const col = c => (c && (PAL[c] || PAL0[c])) || ({ accent: ACC, red: RED, gold: GOLD, ink: INK, white: PAPER, bg: BG, fill: FILL, grey: NIGHT ? "#7d828c" : "#9a958b" }[c] || c || INK);
const hexA = c => { c = col(c); if (typeof c !== "string" || c[0] !== "#") { const m = /rgba?\(([^)]+)\)/.exec(c || ""); return m ? m[1].split(",").slice(0, 3).map(Number) : [128, 128, 128]; }
  if (c.length === 4 || c.length === 5) c = "#" + [...c.slice(1, 4)].map(x => x + x).join(""); const n = parseInt(c.slice(1, 7), 16); return [n >> 16 & 255, n >> 8 & 255, n & 255]; };
const rgbS = (a, al) => al === undefined ? `rgb(${a.map(v => Math.round(Math.max(0, Math.min(255, v)))).join(",")})` : `rgba(${a.map(v => Math.round(Math.max(0, Math.min(255, v)))).join(",")},${al})`;
const shade = (c, k) => { const a = hexA(c); return rgbS(k < 0 ? a.map(v => v * (1 + k)) : a.map(v => v + (255 - v) * k)); };   // k < 0 darker, > 0 lighter
const mixC = (c1, c2, k) => { const a = hexA(c1), b = hexA(c2); return rgbS(a.map((v, i) => v + (b[i] - v) * k)); };
const alphaC = (c, al) => rgbS(hexA(c), al);
const LIGHT = S.light ?? 1;                        // cel / hatch shading: light from the right (1) or the left (-1)
const lerp = (a, b, k) => a + (b - a) * k, cl = (v, a = 0, b = 1) => Math.max(a, Math.min(b, v));
const eOut = k => 1 - Math.pow(1 - k, 3), eIn = k => k * k * k, eIO = k => k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
const back = k => { const c = 2.2; return 1 + (c + 1) * Math.pow(k - 1, 3) + c * Math.pow(k - 1, 2); };
const rnd = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };   // stable noise
const TAU = Math.PI * 2;

// ------------------------------------------------------------------ poses (angles in rad, 0 = straight down, + = forward)
// F/B = front / back limb. s = shoulder (upper arm), e = elbow (forearm relative), h = hip (thigh), k = knee (shin bends back)
// sq = squash (<1) / stretch (>1) about the feet; breathing, landings and pop-ins use it
const BASE = { lean: 0, head: 0, sF: .16, eF: .12, sB: -.16, eB: -.12, hF: .07, kF: 0, hB: -.07, kB: 0, lift: 0, rot: 0, sq: 1 };
const breath = t => 1 + .012 * Math.sin(t * 2.6);
const P = {
  stand: t => ({ sF: .16 + .03 * Math.sin(t * 2.2), sB: -.16 - .03 * Math.sin(t * 2.2), head: .05 * Math.sin(t * 1.7), sq: breath(t) }),
  walk: (t, ph) => { const s = Math.sin(TAU * ph);
    return { lean: .07, hF: .42 * s, hB: -.42 * s, kF: .1 + .75 * Math.max(0, Math.sin(TAU * ph + 1.3)), kB: .1 + .75 * Math.max(0, Math.sin(TAU * ph + 1.3 + Math.PI)),
             sF: -.45 * s, eF: .35, sB: .45 * s, eB: .35, head: .06 * Math.sin(TAU * ph * 2) }; },
  run: (t, ph) => { const s = Math.sin(TAU * ph);
    return { lean: .3, head: -.15, hF: .25 + .85 * s, hB: .25 - .85 * s, kF: .35 + 1.3 * Math.max(0, Math.sin(TAU * ph + 1.5)), kB: .35 + 1.3 * Math.max(0, Math.sin(TAU * ph + 1.5 + Math.PI)),
             sF: -1.0 * s, eF: 1.7, sB: 1.0 * s, eB: 1.7, lift: .05 * Math.abs(Math.sin(TAU * ph)) }; },
  point: t => ({ sF: 1.5, eF: .02, sB: -.2, eB: -.2, head: -.05, sq: breath(t) * (1 + .04 * Math.exp(-t * 8)) }),
  think: t => ({ sF: 1.35, eF: 2.7, sB: .55, eB: 1.35, head: -.18 + .04 * Math.sin(t * 2), hF: .05, hB: -.05, sq: breath(t) }),
  celebrate: t => { const j = Math.abs(Math.sin(Math.PI * t / .55)), land = Math.max(0, 1 - j / .3);
    return { sF: 2.6 + .15 * Math.sin(t * 11), eF: .25, sB: -2.6 - .15 * Math.sin(t * 11), eB: -.25, lift: .13 * j, kF: .5 * (1 - j), kB: .5 * (1 - j),
             hF: .25 * (1 - j) + .1, hB: -.1, sq: 1 + .06 * j - .13 * land }; },
  sad: t => ({ lean: .16, head: .32, sF: .06, eF: .1, sB: -.04, eB: .1, hF: .04, hB: -.04, sq: .97 + .01 * Math.sin(t * 1.6) }),
  shrug: t => ({ sF: .85, eF: 1.75, sB: -.85, eB: -1.75, head: .14 * Math.sin(t * 3), lift: 0, sq: 1 + .03 * Math.max(0, Math.sin(t * 6)) }),
  shock: t => ({ lean: -.12, head: -.12, sF: 2.25, eF: 1.0, sB: -2.25, eB: -1.0, hF: .18, hB: -.18, lift: .05 * Math.max(0, Math.sin(Math.PI * cl(t / .3))),
                 sq: 1 + .1 * Math.sin(Math.PI * cl(t / .3)) - .08 * Math.max(0, Math.sin(Math.PI * cl((t - .3) / .2))) }),
  hold: t => ({ sF: 1.05, eF: .55, sB: .95, eB: .65, sq: breath(t) }),
  wave: t => ({ sF: 2.55 + .35 * Math.sin(t * 12), eF: .35, sB: -.18, eB: -.1, head: .06 * Math.sin(t * 6), sq: breath(t) }),
  facepalm: t => ({ sF: 2.2, eF: 1.6, sB: -.1, eB: -.1, head: .3, lean: .12 }),
  smug: t => ({ sF: .9, eF: 2.1, sB: -.9, eB: -2.1, lean: -.06, head: -.12, sq: breath(t) }),          // hands on hips, chin up
  sit: t => ({ hF: 1.55, kF: 1.55, hB: 1.45, kB: 1.45, sF: .55, eF: .6, sB: .45, eB: .6, lean: -.05, lift: -.2 }),
  fall: t => { const k = eIn(cl(t / .45)), u = t - .45, b = u > 0 ? .05 * Math.exp(-u * 9) * Math.abs(Math.sin(u * 30)) : 0;
    return { rot: -Math.PI / 2 * k, sF: lerp(.2, 2.6, eOut(cl(t / .35))), eF: .4, sB: lerp(-.2, 2.2, eOut(cl(t / .35))), eB: .3,
             hF: lerp(.07, .45, k), kF: .3 * k, hB: -.07, lift: b, mood: t < .5 ? "o" : "x" }; },
  lie: t => ({ rot: -Math.PI / 2, sF: 2.6, eF: .3, sB: 2.2, eB: .3, hF: .45, kF: .3, hB: -.07, head: .05 * Math.sin(t * 2) }),
};
// new acts (2026-10-21, stickman-video-director themes): "seat" = hip height above the ground in leg lengths (seated poses)
Object.assign(P, {
  seiza: t => ({ hF: 1.5, kF: 3.02, hB: 1.46, kB: 2.98, sF: .32, eF: .95, sB: .22, eB: 1.0, lean: -.03, seat: .13, sq: breath(t) }),
  cross: t => ({ hF: 1.38, kF: 2.62, hB: 1.26, kB: 2.5, sF: .55, eF: .55, sB: .45, eB: .6, lean: -.02, seat: .1, sq: breath(t) }),
  kneel: t => ({ hF: 1.57, kF: 1.57, hB: .02, kB: 1.62, sF: .35, eF: .5, sB: .2, eB: .4, seat: .5, sq: breath(t) }),
  bow: t => { const k = eOut(cl(t / .5)); return { lean: .85 * k, head: .25 * k, sF: -.7 * k + .16 * (1 - k), eF: .05, sB: -.75 * k - .16 * (1 - k), eB: .05, hF: -.04 * k + .07 * (1 - k), hB: -.1 * k - .07 * (1 - k) }; },
  give: t => ({ sF: 1.25, eF: .25, sB: -.15, eB: -.1, head: .06, lean: .04, sq: breath(t) }),
  write: t => ({ sF: .95 + .04 * Math.sin(t * 16), eF: .7 + .06 * Math.sin(t * 13), sB: .55, eB: 1.15, head: .3, lean: .08, sq: breath(t) }),
  pet: t => ({ sF: .95 + .2 * Math.sin(t * 3.2), eF: .25, sB: .2, eB: .3, head: .18, lean: .12, hF: 1.57, kF: 1.57, hB: .02, kB: 1.62, seat: .5 }),
  carry: t => ({ sF: .95, eF: 1.2, sB: .85, eB: 1.3, lean: -.04, sq: breath(t) }),
  clutch: t => ({ sF: 2.75, eF: 2.35, sB: 2.55, eB: 2.5, head: .12, lean: .1, hF: 1.5, kF: 3.0, hB: 1.46, kB: 2.98, seat: .14 }),
  brace: t => ({ hF: .55, kF: 1.1, hB: .25, kB: .9, lean: .18, head: .3, sF: 2.65, eF: 1.0, sB: 2.5, eB: 1.1, sq: 1 }),
  lift: t => ({ sF: 3.05, eF: .02, sB: 2.95, eB: .05, head: -.15, hF: .12, hB: -.12, sq: breath(t) }),
  push: t => ({ lean: .42, head: -.1, sF: 1.45, eF: .12, sB: 1.35, eB: .2, hF: .6, kF: .5, hB: -.45, kB: .05, sq: 1 + .015 * Math.sin(t * 9) }),
  tremble: t => ({ sF: .5, eF: 1.2, sB: -.4, eB: -1.1, head: .1, lean: .06, hF: .1, kF: .15, hB: -.08, kB: .12 }),
  phone: t => ({ sF: .78, eF: 1.75, sB: .1, eB: .1, head: .3, sq: breath(t) }),
  drink: t => ({ sF: 1.15, eF: 2.3, sB: .1, eB: .1, head: -.12, sq: breath(t) }),
  climb: (t, ph) => { const s = Math.sin(t * 3.4); return { lean: .12, head: -.2, sF: 2.65 + .3 * s, eF: .3, sB: 2.45 - .3 * s, eB: .4, hF: .9 + .35 * s, kF: 1.25, hB: .35 - .3 * s, kB: .7 }; },
  reach: t => ({ sF: 2.6, eF: .1, sB: -.2, eB: -.1, head: -.25, lift: .02, sq: breath(t) }),
  talk: t => ({ sF: .75 + .3 * Math.sin(t * 5), eF: .9 + .2 * Math.sin(t * 7), sB: .45 + .2 * Math.sin(t * 4 + 1), eB: .8, head: .05 * Math.sin(t * 3), sq: breath(t) }),
  offer: t => ({ sF: 1.3, eF: .2, sB: .9, eB: .3, lean: .05, sq: breath(t) }),
  chair: t => ({ hF: 1.52, kF: 1.52, hB: 1.44, kB: 1.44, sF: .42, eF: .65, sB: .36, eB: .6, lean: -.03, seat: .5, sq: breath(t) }),   // on a chair: feet flat on the floor
});
P.scatter = P.stand; P.assemble = P.stand;
const MOOD = { celebrate: "happy", sad: "sad", shock: "o", fall: "o", lie: "x", think: "flat", facepalm: "sad", wave: "happy", shrug: "flat", run: "flat", smug: "smug",
  clutch: "cry", brace: "o", tremble: "o", bow: "flat", push: "angry", phone: "flat", write: "flat", carry: "flat", climb: "flat", talk: "smile", offer: "smile", give: "smile" };
const AIMED = new Set(["point", "give", "offer", "pet"]);     // acts whose front arm aims at "at": [x, y]
const SPEED = { walk: .62, run: 1.7 };           // body heights per second
const STRIDE = { walk: .95, run: 1.5 };          // body heights per leg cycle (feet never slide)

function figState(f, t) {
  // position + blended pose at time t for a figure item {x, y, h, face, acts: [{t, act, to, dur}]}
  const acts = f.acts && f.acts.length ? f.acts : [{ t: f.t, act: f.act || "stand" }];
  let x = f.x, y = f.y, face = typeof f.face === "number" ? f.face : (f.dir || 1), dist = 0, cur = null, prev = null;
  for (const a of acts) {
    if (a.t > t) break;
    prev = cur; cur = a;
    if (a.face) face = a.face;
    if (a.to !== undefined) {
      const to = Array.isArray(a.to) ? a.to : [a.to, y], d = Math.hypot(to[0] - x, to[1] - y);
      const dur = a.dur || d / ((SPEED[a.act] || .62) * f.h), k = cl((t - a.t) / dur);
      if (!a.face && Math.abs(to[0] - x) > 1) face = Math.sign(to[0] - x);
      x = lerp(x, to[0], k); y = lerp(y, to[1], k); dist = d * k;
      a._moving = k < 1;
    }
  }
  if (!cur) cur = acts[0];
  const lt = Math.max(0, t - cur.t), name = cur._moving === false && cur.act in SPEED ? "stand" : cur.act;
  const ph = cur.to !== undefined && cur._moving ? dist / ((STRIDE[name] || 1) * f.h) : lt * (name === "run" ? 1.9 : 1.1);
  const legsOf = (a, q, tt, pp2) => { if (a.legs && P[a.legs]) { const L2 = P[a.legs](tt, pp2); for (const k of ["hF", "kF", "hB", "kB", "seat"]) if (L2[k] !== undefined) q[k] = L2[k]; } return q; };
  let pose = legsOf(cur, { ...BASE, ...(P[name] || P.stand)(lt, ph) }, lt, ph);
  if (pose.seat !== undefined) pose.seatMix = 1;
  if (prev && lt < .22 && !(name === "fall")) {        // ease from the previous action
    const pl = t - prev.t, pp = legsOf(prev, { ...BASE, ...(P[prev.act] || P.stand)(pl, pl * 1.1) }, pl, pl * 1.1), k = eIO(lt / .22);
    for (const key in BASE) pose[key] = lerp(pp[key], pose[key], k);
    if (pose.seat !== undefined && pp.seat !== undefined) pose.seat = lerp(pp.seat, pose.seat, k);
    else if (pose.seat !== undefined) pose.seatMix = k;
    else if (pp.seat !== undefined) { pose.seat = pp.seat; pose.seatMix = 1 - k; }
  }
  pose.mood = cur.mood || pose.mood || f.mood || MOOD[name] || "smile";
  if (cur.tremble || name === "tremble" || name === "clutch") x += Math.sin(t * 52) * f.h * (cur.tremble === undefined ? .006 : +cur.tremble || .006);   // fear shiver
  return { x, y, face, pose, act: name, lt, at: cur.at, t, look: cur.look };
}

// body builds (fractions of the height h): r = head radius, ne = neck, to = torso, th / sh = thigh / shin, ua / la = arms, sho = shoulder point
const BUILDS = {
  std: { r: .15, ne: .04, to: .26, th: .2, sh: .2, ua: .17, la: .16, sho: .88 },
  classic: { r: .095, ne: .01, to: .35, th: .22, sh: .22, ua: .19, la: .18, sho: .95 },          // Style 1A / 1B: small head, long body
  history: { r: .12, ne: .025, to: .30, th: .21, sh: .21, ua: .16, la: .15, sho: .9 },          // Style 5: head .24 h
  cozy: { r: .145, ne: .01, to: .30, th: .17, sh: .17, ua: .18, la: .17, sho: .86 },             // Style 4: slim closed torso
  cave: { r: .145, ne: .03, to: .27, th: .2, sh: .19, ua: .17, la: .16, sho: .9 },              // Style 3: big egg head
  journey: { r: .12, ne: .02, to: .31, th: .215, sh: .215, ua: .16, la: .16, sho: .92 },        // Style 2B
  mascot: { r: .128, ne: 0, to: .33, th: .205, sh: .205, ua: .15, la: .15, sho: .92 },          // Style 2A
};
function buildL(f, h) {
  const B = { ...(BUILDS[f.build] || BUILDS.std) };
  if (f.head) {                                       // "head": diameter / h - the body below rescales so the height stays h
    const r = f.head / 2, k = (1 - 2 * r - B.ne) / (1 - 2 * B.r - B.ne);
    for (const q of ["to", "th", "sh", "ua", "la"]) B[q] *= k; B.r = r;
  }
  if (f.build_k) for (const q in f.build_k) B[q] = f.build_k[q];
  const L = { sho: B.sho }; for (const q of ["r", "ne", "to", "th", "sh", "ua", "la"]) L[q] = B[q] * h;
  return L;
}
function figPoints(f, st) {
  // forward kinematics in px; big-head proportions (head = 30 % of the height); feet on the ground unless lifted / sitting
  const h = f.h, p = st.pose, fc = st.face, L = buildL(f, h);
  const dir = (a, l) => [Math.sin(a) * l * fc, Math.cos(a) * l];
  const add = (a, b) => [a[0] + b[0], a[1] + b[1]];
  const hip = [0, 0];
  const neck = add(hip, [Math.sin(p.lean) * L.to * fc, -Math.cos(p.lean) * L.to]);
  const ha = p.lean + p.head * .5;
  const head = add(neck, [Math.sin(ha) * (L.ne + L.r) * fc, -Math.cos(ha) * (L.ne + L.r)]);
  const sho = add(hip, [Math.sin(p.lean) * L.to * L.sho * fc, -Math.cos(p.lean) * L.to * L.sho]);
  let sF = p.sF;
  if (st.at && AIMED.has(st.act)) {                 // aim the pointing arm at a spot on screen
    const dx = (st.at[0] - st.x) * fc, dy = st.at[1] - (st.y - .63 * h);
    sF = Math.atan2(dx, dy) - p.lean;
  }
  const arm = (s, e) => { const el = add(sho, dir(p.lean + s, L.ua)); return [el, add(el, dir(p.lean + s + e, L.la))]; };
  const leg = (hh, k) => { const kn = add(hip, dir(hh, L.th)); return [kn, add(kn, dir(hh - k, L.sh))]; };
  const [elF, haF] = arm(sF, p.eF), [elB, haB] = arm(p.sB, p.eB), [knF, ftF] = leg(p.hF, p.kF), [knB, ftB] = leg(p.hB, p.kB);
  let pts = { hip, neck, head, sho, elF, haF, elB, haB, knF, ftF, knB, ftB };
  const lw = f.lw ? Math.max(2.5, f.lw * h) : Math.max(8, h * .034);
  const low = p.lift < 0 ? L.th + L.sh : Math.max(ftF[1], ftB[1]);                     // ground the lower foot
  const piv = [(ftF[0] + ftB[0]) / 2, low];
  if (p.seat !== undefined) {                        // seated (seiza / kneel / cross): the hip sits "seat" leg lengths above the ground
    const m = p.seatMix ?? 1, sy = p.seat * (L.th + L.sh) + lw * .5;
    piv[0] = lerp(piv[0], 0, m); piv[1] = lerp(piv[1], sy, m);
  }
  const c = Math.cos(p.rot * fc), s = Math.sin(p.rot * fc);
  for (const k in pts) {
    let [px, py] = pts[k]; px -= piv[0]; py -= piv[1];
    pts[k] = [st.x + px * c - py * s, st.y + px * s + py * c - p.lift * h];
  }
  if (p.rot) {                                       // knocked over: rest the lowest point (head included) on the ground
    const low2 = Math.max(...Object.values(pts).map(q => q[1]), pts.head[1] + L.r) + lw / 2;
    const k = Math.min(1, Math.abs(p.rot) / (Math.PI / 2)), dy = (low2 - st.y) * k;
    for (const q in pts) pts[q] = [pts[q][0], pts[q][1] - dy];
  }
  const sq = p.sq * (st.pop ?? 1), sx = st.pop !== undefined ? st.pop : 1 / Math.sqrt(p.sq);   // squash keeps the volume
  if (sq !== 1 || sx !== 1) for (const q in pts) pts[q] = [st.x + (pts[q][0] - st.x) * sx, st.y + (pts[q][1] - st.y) * sq];
  pts.r = L.r * (st.pop ?? 1); pts.lw = lw; pts.L = L;
  pts.ol = f.ol ? Math.max(1.6, f.ol * h) : lw;
  return pts;
}

function drawFig(f, st, pts, alpha, dk) {
  // dk = draw-on progress 0..1 ("in": "draw": the line art writes itself on - head, body, legs, arms, then face + colour)
  if (f._vd) return drawFigVD(f, st, pts, alpha, dk);  // theme looks (outfits, hands, feet, builds ...): vd_figure.js
  g.save(); g.globalAlpha = alpha;
  const ink = col(f.color), lw = pts.lw, D = dk === undefined ? 1 : dk;
  const seg = (a, b) => cl((D - a) / (b - a));
  g.fillStyle = NIGHT ? "rgba(120,160,255,.10)" : "rgba(0,0,0,.10)"; g.beginPath();      // soft floor shadow
  g.ellipse(st.x, st.y + 4, f.h * .2 * (1 - Math.min(.6, st.pose.lift * 3)) * seg(.7, 1), f.h * .03, 0, 0, TAU); g.fill();
  if (f.glow) { g.shadowColor = col(f.glow === true ? "accent" : f.glow); g.shadowBlur = f.h * .06; }
  g.strokeStyle = ink; g.lineWidth = lw; g.lineCap = g.lineJoin = "round";
  const line = (k, ...ps) => { if (k <= 0) return; if (k >= 1) { g.beginPath(); g.moveTo(...ps[0]); for (const q of ps.slice(1)) g.lineTo(...q); g.stroke(); } else partial(ps, k); };
  const [hx, hy] = pts.head, r = pts.r, fc = st.face;
  const hk = seg(0, .3);
  if (D < 1) { g.beginPath(); g.arc(hx, hy, r, -Math.PI / 2, -Math.PI / 2 + TAU * hk); g.stroke(); }
  line(seg(.28, .45), pts.neck, pts.hip); line(seg(.42, .6), pts.hip, pts.knB, pts.ftB); line(seg(.5, .68), pts.hip, pts.knF, pts.ftF);
  line(seg(.6, .78), pts.sho, pts.elB, pts.haB); line(seg(.68, .86), pts.sho, pts.elF, pts.haF);
  const fk = seg(.8, 1);
  g.save(); g.globalAlpha = alpha * (D < 1 ? fk : 1);
  g.fillStyle = f.fill ? col(f.fill) : FILL; g.beginPath(); g.arc(hx, hy, r, 0, TAU); g.fill(); if (D >= 1 || fk > 0) g.stroke();
  g.restore();
  g.shadowBlur = 0;
  const capK = D < 1 ? cl((D - .3) / .08) : 1;          // the hero's colour tag comes right after the head: the look never goes bare
  if (capK <= 0) { g.restore(); return; }
  g.globalAlpha = alpha * capK;
  if (f.cap) {                                                          // baseball cap = the character's colour tag
    g.fillStyle = col(f.cap); g.beginPath(); g.arc(hx, hy, r + lw * .5, Math.PI * 1.08, Math.PI * 1.92); g.closePath(); g.fill();
    g.beginPath(); g.ellipse(hx + fc * r * .75, hy - r * .42, r * .55, lw * .5, fc * .12, 0, TAU); g.fill();
  }
  if (f.hair) { g.fillStyle = INK; for (let i = -2; i <= 2; i++) { g.beginPath(); g.arc(hx + i * r * .3, hy - r * .92, r * .2, 0, TAU); g.fill(); } }
  if (D < .8) { g.restore(); return; }
  g.globalAlpha = alpha * fk;
  if (!f.noface) face(f, st, pts, ink);
  if (f.label) label(f.label, hx, hy - r - 60, 60, f.labelColor || "ink");
  g.restore();
}

function face(f, st, pts, ink) {
  // big readable expressions: eyes look the way the figure faces; brows carry the emotion; blinks every ~3 s
  const [hx, hy] = pts.head, r = pts.r, fc = st.face, m = st.pose.mood, lw = pts.lw * .55;
  const ex = hx + fc * r * .2, ey = hy - r * .06, sp = r * .34, seed = (f.id || "a").charCodeAt(0) * .37;
  const blink = !["x", "o", "happy"].includes(m) && ((st.t + seed) % 3.2) < .12;
  const line = (a, b) => { g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); };
  g.strokeStyle = ink; g.fillStyle = ink; g.lineWidth = lw; g.lineCap = "round";
  if (m === "happy" || m === "smug") {                              // pink cheeks
    g.fillStyle = "rgba(255,120,140,.35)";
    for (const o of [-1, 1]) { g.beginPath(); g.ellipse(ex + o * r * .52, ey + r * .3, r * .14, r * .08, 0, 0, TAU); g.fill(); }
    g.fillStyle = ink;
  }
  for (const o of [-sp, sp]) {                                       // eyes
    const x = ex + o;
    if (m === "x") { const d = r * .11; line([x - d, ey - d], [x + d, ey + d]); line([x + d, ey - d], [x - d, ey + d]); }
    else if (m === "happy") { g.beginPath(); g.arc(x, ey + r * .06, r * .12, Math.PI * 1.1, Math.PI * 1.9); g.stroke(); }
    else if (m === "o") { g.fillStyle = PAPER; g.beginPath(); g.arc(x, ey, r * .17, 0, TAU); g.fill(); g.lineWidth = lw * .7; g.stroke();
      g.fillStyle = ink; g.beginPath(); g.arc(x + fc * r * .03, ey, r * .075, 0, TAU); g.fill(); g.lineWidth = lw; }
    else if (blink) line([x - r * .1, ey], [x + r * .1, ey]);
    else if (m === "smug") { g.beginPath(); g.ellipse(x, ey + r * .02, r * .09, r * .11, 0, 0, Math.PI); g.fill(); line([x - r * .13, ey], [x + r * .13, ey - r * .02]); }
    else { g.beginPath(); g.ellipse(x, ey, r * .085, r * .125, 0, 0, TAU); g.fill(); }
  }
  // brows: [inner dy, outer dy] (negative = up)
  const BR = { sad: [-.1, .05], angry: [.07, -.08], o: [-.16, -.12], smug: [-.02, -.02], flat: [0, 0] }[m];
  if (BR) for (const o of [-sp, sp]) {
    const s = Math.sign(o) * fc, inner = ex + o - Math.sign(o) * r * .13, outer = ex + o + Math.sign(o) * r * .13, by = ey - r * .27;
    let a = BR[0], b = BR[1]; if (m === "smug" && o * fc > 0) { a = -.12; b = -.16; }   // one raised brow
    line([inner, by + a * r], [outer, by + b * r]);
  }
  const mx = ex, my = hy + r * .42;
  g.beginPath();
  if (m === "happy") { g.moveTo(mx - r * .3, my - r * .1); g.quadraticCurveTo(mx, my + r * .42, mx + r * .3, my - r * .1); g.closePath(); g.fill();
    g.save(); g.clip(); g.fillStyle = "#f2627a"; g.beginPath(); g.ellipse(mx, my + r * .2, r * .14, r * .09, 0, 0, TAU); g.fill(); g.restore(); }
  else if (m === "sad") { g.arc(mx, my + r * .2, r * .2, 1.15 * Math.PI, 1.85 * Math.PI); g.stroke();
    g.fillStyle = "#5bb7ff"; const tx = ex - fc * sp, ty = ey + r * .2 + ((st.t * .6) % 1) * r * .4;
    g.beginPath(); g.moveTo(tx, ty - r * .1); g.quadraticCurveTo(tx + r * .08, ty + r * .04, tx, ty + r * .07); g.quadraticCurveTo(tx - r * .08, ty + r * .04, tx, ty - r * .1); g.fill(); }
  else if (m === "o") { g.ellipse(mx, my + r * .02, r * .12, r * .17, 0, 0, TAU); g.fill();
    g.fillStyle = "#5bb7ff"; const sx = hx - fc * r * 1.05, sy = hy - r * .45;                 // sweat drop
    g.beginPath(); g.moveTo(sx, sy - r * .16); g.quadraticCurveTo(sx + r * .12, sy + r * .06, sx, sy + r * .1); g.quadraticCurveTo(sx - r * .12, sy + r * .06, sx, sy - r * .16); g.fill(); }
  else if (m === "smug") { g.moveTo(mx - fc * r * .18, my); g.quadraticCurveTo(mx + fc * r * .05, my + r * .12, mx + fc * r * .26, my - r * .1); g.stroke(); }
  else if (m === "angry") { g.moveTo(mx - r * .18, my + r * .06); g.quadraticCurveTo(mx, my - r * .06, mx + r * .18, my + r * .06); g.stroke(); }
  else if (m === "flat") { g.moveTo(mx - r * .16, my); g.lineTo(mx + r * .16, my); g.stroke(); }
  else if (m === "x") { g.moveTo(mx - r * .2, my); for (let i = 1; i <= 4; i++) g.lineTo(mx - r * .2 + i * r * .1, my + (i % 2 ? -1 : 1) * r * .05); g.stroke(); }
  else { g.arc(mx, my - r * .14, r * .22, .2 * Math.PI, .8 * Math.PI); g.stroke(); }
}

let CURBG = BG, CAM = { x: 540, y: 960, zoom: 1 }, CURBEAT = null, CURT = 0;   // the beat being drawn (hollow heads, parallax, set time)
/*@include vd_figure.js*/

// ------------------------------------------------------------------ sets: line-art backgrounds per beat ("set": name)
// drawn in world space behind everything; thinner lines than the figures so the characters stay on top
const SKY = "#dcefff", FLOOR = "#ebe2cf", WALL = "#f3ece0";
function setLines(w) { g.strokeStyle = INK; g.lineWidth = w || 7; g.lineCap = g.lineJoin = "round"; }
function box(x, y, w, h, fill, r) { g.beginPath(); r ? g.roundRect(x, y, w, h, r) : g.rect(x, y, w, h); if (fill) { g.fillStyle = col(fill); g.fill(); } g.stroke(); }
function windowPane(x, y, w, h) {
  box(x, y, w, h, SKY); g.beginPath(); g.moveTo(x + w / 2, y); g.lineTo(x + w / 2, y + h); g.moveTo(x, y + h * .5); g.lineTo(x + w, y + h * .5); g.stroke();
  g.save(); g.lineWidth = 4; g.strokeStyle = "rgba(255,255,255,.9)"; g.beginPath(); g.moveTo(x + w * .12, y + h * .3); g.lineTo(x + w * .3, y + h * .1); g.stroke(); g.restore();
}
function skyline(G, by, alpha, dense) {               // buildings far away (calm: few windows, soft lines) or seen through a window
  g.save(); g.globalAlpha = alpha || 1;
  const B = [[-80, 260, 640], [190, 200, 520], [395, 230, 720], [630, 200, 470], [835, 320, 600]];
  B.forEach(([x, w, top], i) => {
    box(x, top, w, by - top, i % 2 ? "#fbf8f2" : "#f1ebdf");
    const sx = dense ? 62 : 96, sy = dense ? 82 : 130;
    for (let wy = top + 50; wy < by - 120; wy += sy) for (let wx = x + 34; wx < x + w - 60; wx += sx) {
      const lit = rnd(i * 31 + wx * .7 + wy) > .86; g.lineWidth = 4; box(wx, wy, 36, 52, lit ? GOLD : null); g.lineWidth = 6;
    }
  });
  g.restore();
}
const keep = (b, n) => !(b && b.hide && b.hide.includes(n));   // furniture a beat hides (build: what crosses a figure)
const SETS = {
  street(G, b) {
    setLines(6); for (const sh of LAND ? [-1240, 0, 1240] : [0]) { g.save(); g.translate(sh, 0); g.globalAlpha = .7; skyline(G, G - 30); g.restore(); } setLines();   // 16:9: the skyline repeats
    box(-300 - XP, G - 30, W + 600 + 2 * XP, 30, "#d8cfbd");                             // sidewalk
    if (keep(b, "lamp")) { const lx = 1000; g.beginPath(); g.moveTo(lx, G - 30); g.lineTo(lx, G - 640); g.quadraticCurveTo(lx, G - 700, lx - 70, G - 700); g.stroke();
    g.fillStyle = GOLD; g.beginPath(); g.moveTo(lx - 110, G - 690); g.lineTo(lx - 30, G - 690); g.lineTo(lx - 50, G - 650); g.lineTo(lx - 90, G - 650); g.closePath(); g.fill(); g.stroke(); }
    g.beginPath(); g.moveTo(-40, G - 30); g.lineTo(-40, G - 300); g.stroke();
  },
  office(G, b) {
    setLines(); box(-300 - XP, -300, W + 600 + 2 * XP, G + 300, WALL); g.lineWidth = 7;
    if (keep(b, "window")) { windowPane(80, 360, 340, 430); g.save(); g.beginPath(); g.rect(80, 360, 340, 430); g.clip(); g.translate(80, 360); g.scale(.33, .33); skyline(1300, 1300, .9, true); g.restore();
    setLines(); box(80, 360, 340, 430);
    for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(80, 380 + i * 22); g.lineTo(420, 380 + i * 22); g.stroke(); } }   // blinds
    if (keep(b, "clock")) { box(960, 700, 100, 100, PAPER, 50); g.beginPath(); g.moveTo(1010, 750); g.lineTo(1010, 718); g.moveTo(1010, 750); g.lineTo(1034, 760); g.stroke(); }
    if (keep(b, "desk")) { const dy = G - 330;                                               // desk + monitor + plant
    box(600, dy, 520, 30, "#d9c3a0"); box(630, dy + 30, 26, G - dy - 30, "#d9c3a0"); box(1050, dy + 30, 26, G - dy - 30, "#d9c3a0");
    box(700, dy - 250, 250, 170, INK, 14); box(716, dy - 236, 218, 142, SKY, 8); box(800, dy - 80, 50, 80, INK);
    g.lineWidth = 5; for (let i = 0; i < 3; i++) { g.beginPath(); g.moveTo(735, dy - 210 + i * 34); g.lineTo(735 + [150, 110, 170][i], dy - 210 + i * 34); g.stroke(); }
    setLines(); box(990, dy - 90, 60, 90, "#c9805a");
    g.fillStyle = ACC; for (const [x, y, a] of [[1005, dy - 130, -.5], [1035, dy - 140, .4], [1020, dy - 175, 0]]) { g.beginPath(); g.ellipse(x, y, 20, 46, a, 0, TAU); g.fill(); g.stroke(); } }
    g.beginPath(); g.moveTo(-300 - XP, G - 40); g.lineTo(W + 300 + XP, G - 40); g.stroke();
  },
  bank(G) {
    setLines(); box(-300 - XP, -300, W + 600 + 2 * XP, G + 300, WALL);
    g.fillStyle = PAPER; g.beginPath(); g.moveTo(90, 640); g.lineTo(540, 470); g.lineTo(990, 640); g.closePath(); g.fill(); g.stroke();
    g.font = `72px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = INK; g.fillText("BANK", 540, 604);
    box(70, 640, 940, 60, PAPER);
    for (const x of [130, 330, 680, 880]) { box(x, 700, 76, G - 790, PAPER); box(x - 14, 700, 104, 24, PAPER); box(x - 14, G - 114, 104, 24, PAPER);
      g.lineWidth = 4; for (const d of [22, 38, 54]) { g.beginPath(); g.moveTo(x + d, 730); g.lineTo(x + d, G - 120); g.stroke(); } setLines(); }
    box(30, G - 90, 1020, 45, PAPER); box(-10, G - 45, 1100, 45, PAPER);
    g.fillStyle = GOLD; g.beginPath(); g.arc(540, 534, 28, 0, TAU); g.fill(); g.stroke(); g.fillStyle = INK; g.font = `34px ${FONT}`; g.fillText("$", 540, 536);
  },
  home(G, b) {
    setLines(); box(-300 - XP, -300, W + 600 + 2 * XP, G + 300, WALL);
    if (keep(b, "window")) { windowPane(90, 420, 300, 380);
    g.fillStyle = ACC; for (const [x, s] of [[60, 1], [420, -1]]) { g.beginPath(); g.moveTo(x, 390); g.lineTo(x + s * 80, 390); g.quadraticCurveTo(x + s * 40, 620, x + s * 70, 830); g.lineTo(x, 830); g.closePath(); g.globalAlpha = .8; g.fill(); g.globalAlpha = 1; g.stroke(); }
    g.beginPath(); g.moveTo(40, 390); g.lineTo(440, 390); g.stroke(); }
    if (keep(b, "picture")) { box(700, 400, 250, 180, PAPER, 6); g.beginPath(); g.moveTo(720, 560); g.lineTo(790, 470); g.lineTo(840, 520); g.lineTo(880, 480); g.lineTo(930, 560); g.stroke();
    g.fillStyle = GOLD; g.beginPath(); g.arc(900, 440, 18, 0, TAU); g.fill(); g.stroke(); }
    if (keep(b, "sofa")) { const sy = G - 250; g.globalAlpha = 1;                            // sofa
    box(560, sy, 460, 150, "#e7c9a6", 30); box(540, sy + 90, 500, 130, "#e7c9a6", 26); box(520, sy + 60, 70, 150, "#d9b48d", 24); box(990, sy + 60, 70, 150, "#d9b48d", 24);
    box(600, G - 30, 26, 30, INK); box(950, G - 30, 26, 30, INK); }
    g.beginPath(); g.moveTo(-300 - XP, G - 40); g.lineTo(W + 300 + XP, G - 40); g.stroke();
  },
  shop(G, b) {
    setLines(); box(-300 - XP, -300, W + 600 + 2 * XP, G + 300, WALL);
    for (let i = 0; i < 14; i++) { const x = -40 + i * 82; g.fillStyle = i % 2 ? PAPER : col("red"); g.fillRect(x, 300, 82, 110); }
    g.strokeRect(-40, 300, 1160, 110);
    for (let i = 0; i < 14; i++) { const x = -40 + i * 82; g.fillStyle = i % 2 ? PAPER : col("red"); g.beginPath(); g.arc(x + 41, 410, 41, 0, Math.PI); g.fill(); g.stroke(); }
    if (keep(b, "shelves")) { for (const y of [700, 930, 1160]) { box(560, y, 500, 18, "#d9c3a0");
      for (let i = 0; i < 6; i++) { const w = 50 + rnd(y + i) * 30, hh = 70 + rnd(y * 2 + i) * 70; box(575 + i * 80, y - hh, w, hh, [ACC, GOLD, RED, SKY, PAPER][Math.floor(rnd(i + y) * 5)], 6); } } }
    if (keep(b, "sign")) { g.save(); g.translate(230, 560); g.rotate(-.12); box(-120, -60, 240, 120, RED, 12); g.fillStyle = PAPER; g.font = `80px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("SALE", 0, 4); g.restore(); }
    setLines(); g.beginPath(); g.moveTo(-300 - XP, G - 40); g.lineTo(W + 300 + XP, G - 40); g.stroke();
  },
  wall(G) {                                                           // plain room: for charts and big numbers
    setLines(); box(-300 - XP, -300, W + 600 + 2 * XP, G + 300, WALL);
    g.lineWidth = 5; g.strokeStyle = "rgba(20,20,20,.12)"; for (let x = -40 - Math.ceil(XP / 120) * 120; x < W + 80 + XP; x += 120) { g.beginPath(); g.moveTo(x, -300); g.lineTo(x, G - 40); g.stroke(); }
    setLines(); g.beginPath(); g.moveTo(-300 - XP, G - 40); g.lineTo(W + 300 + XP, G - 40); g.stroke();
  },
  phone(G, b) {                                                          // close-up of a phone screen filling the frame
    setLines(14); box(80, 120, 920, 1360, INK, 90); box(110, 150, 860, 1300, PAPER, 66);
    box(430, 170, 220, 46, INK, 23);
    g.fillStyle = INK; g.font = `44px ${FONT}`; g.textAlign = "left"; g.textBaseline = "middle"; g.fillText("9:41", 170, 194);
    setLines(5); box(840, 178, 64, 32, null, 6); g.fillStyle = INK; g.fillRect(846, 184, 40, 20);
    g.fillStyle = ACC; g.fillRect(110, 240, 860, 140); g.fillStyle = PAPER; g.font = `70px ${FONT}`; g.textAlign = "center"; g.fillText(b.app || S.app || "MY BANK", 540, 312);
    setLines(5); for (let i = 0; i < 3; i++) box(170, 1080 + i * 110, 740, 80, "#f1efe9", 18);
  },
};

/*@include vd_sets.js*/

// ------------------------------------------------------------------ props
const FAM = f => f === "kicker" ? FAM(S.kicker_font || "serif") : FAMS[f] || (f === "hand" ? HAND : f === "serif" ? SERIF : FONT);
function label(text, x, y, size, c, box, font, stk) {
  // stk (text item "stroke"): false = no halo, a colour = that outline (date / place titles: white letters, dark outline); else the
  // scene's "text_stroke" (false | colour), else the old halo in the page colour
  g.font = `${size}px ${FAM(font)}`; g.textAlign = "center"; g.textBaseline = "middle";
  const tw = g.measureText(text).width;
  if (box) { g.fillStyle = col(box); rr(x - tw / 2 - size * .3, y - size * .66, tw + size * .6, size * 1.32, size * .22); g.fill(); g.fillStyle = PAPER; }
  else { const sk = stk !== undefined ? stk : S.text_stroke !== undefined ? S.text_stroke : null;
    if (sk !== false) { g.lineWidth = size * (sk ? .14 : .16); g.strokeStyle = sk ? col(sk) : BG; g.lineJoin = "round"; g.strokeText(text, x, y + size * .04); } g.fillStyle = col(c); }
  g.fillText(text, x, y + size * .04);
}
function rr(x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, r); }
function arrowHead(x, y, ang, s) { g.beginPath(); g.moveTo(x + Math.cos(ang) * s, y + Math.sin(ang) * s);
  g.lineTo(x + Math.cos(ang + 2.5) * s, y + Math.sin(ang + 2.5) * s); g.lineTo(x + Math.cos(ang - 2.5) * s, y + Math.sin(ang - 2.5) * s); g.closePath(); g.fill(); }
function bill(x, y, s, ang) {
  g.save(); g.translate(x, y); g.rotate(ang || 0);
  g.fillStyle = "#7cc77f"; g.strokeStyle = INK; g.lineWidth = s * .06; rr(-s * .8, -s * .42, s * 1.6, s * .84, s * .08); g.fill(); g.stroke();
  g.fillStyle = "#4f9d55"; g.beginPath(); g.arc(0, 0, s * .26, 0, TAU); g.fill();
  g.fillStyle = PAPER; g.font = `${s * .4}px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("$", 0, s * .02);
  g.restore();
}
function coin(x, y, s, ang) {
  g.save(); g.translate(x, y); g.rotate(ang || 0);
  g.fillStyle = GOLD; g.strokeStyle = INK; g.lineWidth = s * .08; g.beginPath(); g.arc(0, 0, s * .5, 0, TAU); g.fill(); g.stroke();
  g.strokeStyle = "rgba(0,0,0,.25)"; g.lineWidth = s * .04; g.beginPath(); g.arc(0, 0, s * .36, 0, TAU); g.stroke();
  g.fillStyle = INK; g.font = `${s * .5}px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("$", 0, s * .03);
  g.restore();
}
function stroke(c, w) { g.strokeStyle = col(c); g.lineWidth = w; g.lineCap = g.lineJoin = "round"; }
function partial(pts, k) {                     // polyline drawn up to fraction k; returns tip + direction
  const seg = []; let tot = 0;
  for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(d); tot += d; }
  let left = tot * k; g.beginPath(); g.moveTo(...pts[0]); let tip = pts[0], ang = 0;
  for (let i = 1; i < pts.length && left > 0; i++) {
    const u = Math.min(1, left / seg[i - 1]); tip = [lerp(pts[i - 1][0], pts[i][0], u), lerp(pts[i - 1][1], pts[i][1], u)];
    ang = Math.atan2(pts[i][1] - pts[i - 1][1], pts[i][0] - pts[i - 1][0]); g.lineTo(...tip); left -= seg[i - 1];
  }
  g.stroke(); return { tip, ang };
}
function curve(a, b, bend, n = 24) {          // quadratic arc between two points, "bend" = sideways bulge (fraction of length)
  const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, dx = b[0] - a[0], dy = b[1] - a[1];
  const cx = mx - dy * bend, cy = my + dx * bend, out = [];
  for (let i = 0; i <= n; i++) { const u = i / n; out.push([(1 - u) * (1 - u) * a[0] + 2 * u * (1 - u) * cx + u * u * b[0], (1 - u) * (1 - u) * a[1] + 2 * u * (1 - u) * cy + u * u * b[1]]); }
  return out;
}
const fmt = (v, d) => v.toLocaleString("en-US", { maximumFractionDigits: d || 0, minimumFractionDigits: d || 0 });

const PROPS = {
  text(p, k) { String(p.text).split("|").forEach((ln, i, a) => label(ln, 0, (i - (a.length - 1) / 2) * (p.size || 120) * 1.08, p.size || 120, p.color || "ink", p.box, p.font, p.stroke)); },
  counter(p, k, lt) { const v = lerp(p.start || 0, p.value, eOut(cl(lt / (p.dur || 1)))); label(`${p.prefix || ""}${fmt(v, p.decimals)}${p.suffix || ""}`, 0, 0, p.size || 150, p.color || "accent", p.box); },
  arrow(p, k, lt, A) {
    const a = A.from, b = A.to, pts = curve(a, b, p.bend ?? .15), w = p.width || 18;
    stroke(p.color || "accent", w); const { tip, ang } = partial(pts, eOut(cl(lt / (p.draw || .45))));
    g.fillStyle = col(p.color || "accent"); if (lt > .05) arrowHead(tip[0], tip[1], ang, w * 2.1);
  },
  graph(p, k, lt) {
    const w = p.w || 640, h = p.h || 420, v = p.points || [.2, .35, .3, .6, .9], c = p.color || (v[v.length - 1] < v[0] ? "red" : "accent");
    stroke("ink", 12); g.beginPath(); g.moveTo(-w / 2, -h / 2); g.lineTo(-w / 2, h / 2); g.lineTo(w / 2, h / 2); g.stroke();
    const pts = v.map((y, i) => [-w / 2 + 30 + (w - 60) * i / (v.length - 1), h / 2 - 25 - (h - 50) * y]);
    stroke(c, 16); const { tip, ang } = partial(pts, eIO(cl(lt / (p.draw || 1.1))));
    g.fillStyle = col(c); arrowHead(tip[0], tip[1], ang, 30);
    if (p.label) label(p.label, 0, -h / 2 - 80, 92, c);
  },
  bars(p, k, lt) {
    const v = p.values, mx = Math.max(...v), w = p.w || 620, h = p.h || 440, bw = w / v.length * .62;
    stroke("ink", 12); g.beginPath(); g.moveTo(-w / 2, h / 2); g.lineTo(w / 2, h / 2); g.stroke();
    v.forEach((y, i) => {
      const gk = eOut(cl((lt - i * .18) / .5)), bh = (h - 20) * y / mx * gk, x = -w / 2 + w * (i + .5) / v.length;
      g.fillStyle = col((p.colors || [])[i] || (i === v.length - 1 ? "accent" : "#bdb6a8")); g.strokeStyle = INK; g.lineWidth = 9;
      if (bh > 1) { rr(x - bw / 2, h / 2 - bh, bw, bh, 10); g.fill(); g.stroke(); }
      if (p.labels) label(p.labels[i], x, h / 2 + 60, 68, "ink");
      if (p.tags && gk > .9) label(p.tags[i], x, h / 2 - bh - 50, 58, (p.colors || [])[i] || (i === v.length - 1 ? "accent" : "ink"));
    });
  },
  coin(p) { coin(0, 0, p.size || 120); },
  bill(p) { bill(0, 0, p.size || 120, p.angle); },
  stack(p, k, lt) {                                     // pile of bills that grows to n
    const n = p.n || 6, s = p.size || 120, shown = Math.ceil(n * eOut(cl(lt / (p.dur || .8))));
    for (let i = 0; i < shown; i++) bill((rnd(i + 3) - .5) * s * .15, -i * s * .32, s, (rnd(i) - .5) * .12);
  },
  phone(p, k, lt) {
    const s = p.size || 220; g.fillStyle = INK; rr(-s * .3, -s * .55, s * .6, s * 1.1, s * .09); g.fill();
    g.fillStyle = p.screen ? col(p.screen) : "#dff3ff"; rr(-s * .25, -s * .47, s * .5, s * .9, s * .05); g.fill();
    if (p.text) label(p.text, 0, 0, s * .2, p.textColor || "ink");
  },
  house(p) {
    const s = p.size || 260; stroke("ink", 12); g.fillStyle = FILL;
    g.beginPath(); g.rect(-s * .4, -s * .1, s * .8, s * .55); g.fill(); g.stroke();
    g.fillStyle = col(p.color || "accent"); g.beginPath(); g.moveTo(-s * .52, -s * .08); g.lineTo(0, -s * .5); g.lineTo(s * .52, -s * .08); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = INK; g.fillRect(-s * .08, s * .15, s * .16, s * .3);
  },
  car(p, k, lt) {
    const s = p.size || 340, wob = Math.sin(lt * 20) * (p.drive ? 3 : 0); stroke("ink", 12);
    g.fillStyle = col(p.color || "accent"); rr(-s * .5, -s * .28 + wob, s, s * .24, s * .06); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(-s * .3, -s * .28 + wob); g.lineTo(-s * .18, -s * .48 + wob); g.lineTo(s * .18, -s * .48 + wob); g.lineTo(s * .3, -s * .28 + wob); g.fill(); g.stroke();
    g.fillStyle = "#dff3ff"; g.beginPath(); g.moveTo(-s * .2, -s * .3 + wob); g.lineTo(-s * .13, -s * .43 + wob); g.lineTo(s * .13, -s * .43 + wob); g.lineTo(s * .2, -s * .3 + wob); g.fill();
    g.fillStyle = FILL; for (const x of [-s * .3, s * .3]) { g.beginPath(); g.arc(x, -s * .06, s * .1, 0, TAU); g.fill(); g.stroke(); }
  },
  bubble(p) {                                          // thought / speech bubble with text or an icon
    const size = p.size || 80; g.font = `${size}px ${FONT}`; const tw = Math.max(size * 1.2, g.measureText(p.text || "").width);
    const w = tw + size * .9, h = size * 1.7; stroke("ink", 10); g.fillStyle = FILL;
    rr(-w / 2, -h / 2, w, h, h * .45); g.fill(); g.stroke();
    if (p.think) for (const [x, y, r] of [[-w * .18, h * .62, 16], [-w * .26, h * .86, 10]]) { g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); g.stroke(); }
    else { g.beginPath(); g.moveTo(-w * .12, h / 2 - 5); g.lineTo(-w * .24, h / 2 + 46); g.lineTo(-w * .02, h / 2 - 5); g.fill(); g.stroke();
           g.fillRect(-w * .12 + 6, h / 2 - 12, w * .1 - 6, 14); }
    if (p.icon) PROPS[p.icon]({ size: size * 1.1 }, 1, 9); else label(p.text, 0, 0, size, p.color || "ink");
  },
  cross(p, k, lt) { const s = (p.size || 200) / 2; stroke("red", p.width || 34);
    partial([[-s, -s], [s, s]], eOut(cl(lt / .18))); if (lt > .14) partial([[s, -s], [-s, s]], eOut(cl((lt - .14) / .18))); },
  check(p, k, lt) { const s = (p.size || 200) / 2; stroke("accent", p.width || 34); partial([[-s, 0], [-s * .3, s * .65], [s, -s * .7]], eOut(cl(lt / .35))); },
  ring(p, k, lt) { const s = (p.size || 220) / 2; stroke(p.color || "red", 14); g.beginPath(); g.ellipse(0, 0, s * 1.25, s, -.1, -1.4, -1.4 + TAU * eOut(cl(lt / .4))); g.stroke(); },
  line(p, k, lt, A) { stroke(p.color || "ink", p.width || 12); partial([A.from, A.to], eOut(cl(lt / (p.draw || .3)))); },
  clock(p, k, lt) { const s = (p.size || 200) / 2; stroke("ink", 12); g.fillStyle = FILL; g.beginPath(); g.arc(0, 0, s, 0, TAU); g.fill(); g.stroke();
    const a = lt * (p.spin || 6); g.beginPath(); g.moveTo(0, 0); g.lineTo(Math.sin(a) * s * .75, -Math.cos(a) * s * .75); g.moveTo(0, 0); g.lineTo(Math.sin(a / 12) * s * .5, -Math.cos(a / 12) * s * .5); g.stroke(); },
  box(p) { const w = p.w || 300, h = p.h || 200; stroke("ink", 12); g.fillStyle = col(p.color || "fill"); rr(-w / 2, -h / 2, w, h, 18); g.fill(); g.stroke();
    if (p.text) label(p.text, 0, 0, p.size || 70, p.textColor || "ink"); },
  rain(p, k, lt) {                                     // money falling from the top of the frame
    const n = p.n || 22, s = p.size || 110, fall = 1150;
    for (let i = 0; i < n; i++) {
      const t0 = rnd(i) * (p.spread || .5), u = lt - t0; if (u < 0) continue;
      const x = -470 + rnd(i + 50) * 940, y = -1100 + u * fall, a = Math.sin(u * 3 + i) * .6;
      if (y > 1000) continue;
      (p.icon === "coin" || (p.icon === "mix" && i % 2)) ? coin(x, y, s * .8, a) : bill(x, y, s, a);
    }
  },
  pipe(p, k, lt) {                                     // a thick pipe along "path" (world points) with coins / drops flowing through it
    const pts = p.path || [[-300, 0], [300, 0]], w = p.width || 46, dk = eOut(cl(lt / (p.draw || .5)));
    g.lineCap = g.lineJoin = "round";
    stroke("ink", w + 16); partial(pts, dk); stroke(p.color || (NIGHT ? "#3a3f4b" : "#c9ccd2"), w); partial(pts, dk);
    if (dk < 1 || !p.flow) return;
    const seg = [], tot = pts.slice(1).reduce((s, q, i) => { const d = Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1]); seg.push(d); return s + d; }, 0);
    const at = u => { let left = u * tot; for (let i = 0; i < seg.length; i++) { if (left <= seg[i]) { const v = left / seg[i]; return [lerp(pts[i][0], pts[i + 1][0], v), lerp(pts[i][1], pts[i + 1][1], v)]; } left -= seg[i]; } return pts[pts.length - 1]; };
    const n = p.n || Math.max(3, Math.round(tot / 160)), sp = (p.speed || 220) / tot, s = w * .9;
    for (let i = 0; i < n; i++) { const u = ((lt - (p.draw || .5)) * sp + i / n) % 1; if (u < 0) continue; const [x, y] = at(u);
      if (p.flow === "coin") coin(x, y, s); else if (p.flow === "bill") bill(x, y, s * .8, 0); else { g.fillStyle = col(p.flowColor || "accent"); g.beginPath(); g.arc(x, y, s * .32, 0, TAU); g.fill(); } }
  },
  tank(p, k, lt) {                                     // a labelled container whose level rises / falls ("level" -> "to" over "dur")
    const w = p.w || 240, h = p.h || 320, lv = lerp(p.level ?? .2, p.to ?? p.level ?? .2, eIO(cl((lt - (p.delay || 0)) / (p.dur || 1.5))));
    g.fillStyle = FILL; rr(-w / 2, -h / 2, w, h, 18); g.fill();
    g.save(); rr(-w / 2, -h / 2, w, h, 18); g.clip(); g.fillStyle = col(p.color || "accent");
    const wave = Math.sin(lt * 4) * 6, top = h / 2 - h * lv; g.beginPath(); g.moveTo(-w / 2, h / 2); g.lineTo(-w / 2, top + wave); g.quadraticCurveTo(0, top - wave, w / 2, top + wave); g.lineTo(w / 2, h / 2); g.fill(); g.restore();
    stroke("ink", 12); rr(-w / 2, -h / 2, w, h, 18); g.stroke();
    if (p.label) label(p.label, 0, -h / 2 - 60, p.labelSize || 64, p.labelColor || "ink", p.labelBox);
    if (p.tap) { stroke("ink", 12); g.beginPath(); g.moveTo(w / 2, h * .3); g.lineTo(w / 2 + 50, h * .3); g.lineTo(w / 2 + 50, h * .3 + 40); g.stroke(); }
  },
  arm(p, k, lt) {                                      // a robot arm hanging from a ceiling mount: reaches for "at" [x, y] / a figure's head, grabs, pulls back
    const L1 = p.len || 260, L2 = p.len2 || L1 * .9, per = p.every || 0, u0 = per ? lt % per : lt;
    let tx = 0, ty = L1 * .9;                          // rest: folded below the mount
    let goal = p.at ? [p.at[0] - p.x, p.at[1] - p.y] : null;
    if (typeof p.target === "string" && FIGS[p.target]) { const q = FIGS[p.target].pts; goal = [q.head[0] - p.x + (p.tdx || 0), q.head[1] - q.r * 1.1 - p.y + (p.tdy || 0)]; }
    const R = p.reach || .7, Hd = p.hold || .35, B = p.back || .7;
    const e = !goal ? 0 : u0 < R ? eIO(u0 / R) : u0 < R + Hd ? 1 : u0 < R + Hd + B ? 1 - eIO((u0 - R - Hd) / B) : 0;
    if (goal) { tx = lerp(tx, goal[0], e); ty = lerp(ty, goal[1], e); }
    const d = Math.min(L1 + L2 - 1, Math.hypot(tx, ty)), a = Math.atan2(ty, tx), c1 = Math.acos(cl((L1 * L1 + d * d - L2 * L2) / (2 * L1 * d), -1, 1)) * (p.flip ? -1 : 1);
    const j = [Math.cos(a - c1) * L1, Math.sin(a - c1) * L1], hd = [j[0] + Math.cos(Math.atan2(ty - j[1], tx - j[0])) * L2, j[1] + Math.sin(Math.atan2(ty - j[1], tx - j[0])) * L2];
    const mc = NIGHT ? "#d9dde6" : "#8e96a3";
    g.fillStyle = col("grey"); stroke("ink", 10); rr(-90, -40, 180, 40, 8); g.fill(); g.stroke();
    for (const [a1, b1] of [[[0, 0], j], [j, hd]]) { stroke("ink", 44); g.beginPath(); g.moveTo(...a1); g.lineTo(...b1); g.stroke(); stroke(mc, 28); g.beginPath(); g.moveTo(...a1); g.lineTo(...b1); g.stroke(); }
    for (const q of [[0, 0], j]) { g.fillStyle = col("accent"); stroke("ink", 8); g.beginPath(); g.arc(q[0], q[1], 24, 0, TAU); g.fill(); g.stroke(); }
    const ga = Math.atan2(hd[1] - j[1], hd[0] - j[0]), open = goal ? (u0 < R ? .55 : .15) : .4;
    stroke("ink", 12);
    for (const sgn of [-1, 1]) { g.beginPath(); g.moveTo(...hd); const c = [hd[0] + Math.cos(ga + sgn * open) * 50, hd[1] + Math.sin(ga + sgn * open) * 50]; g.lineTo(...c);
      g.lineTo(c[0] + Math.cos(ga - sgn * .5) * 34, c[1] + Math.sin(ga - sgn * .5) * 34); g.stroke(); }
    if (p.carry && goal && u0 >= R) { g.save(); g.translate(hd[0] + Math.cos(ga) * 70, hd[1] + Math.sin(ga) * 70); glyph(p.carry, p.carrySize || 90, p.carryColor); g.restore(); }
  },
  guitar(p) { glyph("guitar", p.size || 280, p.color); },
  icon(p) { glyph(p.name || p.icon || "star", p.size || 120, p.color); },
  icons(p, k, lt) {                                    // a row of icons (habits / distractions / goals) that pop in one by one
    const ns = p.names || [], s = p.size || 110, gap = p.gap || s * 1.25, x0 = -gap * (ns.length - 1) / 2;
    ns.forEach((n, i) => { const u = lt - i * (p.stagger ?? .14); if (u < 0) return;
      g.save(); g.translate(x0 + i * gap, 0); const sc = u < .3 ? Math.max(0, back(u / .3)) : 1; g.scale(sc, sc);
      glyph(n, s, (p.colors || [])[i] || p.color); g.restore(); });
    if (p.cross && lt > ns.length * (p.stagger ?? .14) + .2) { const w = gap * ns.length * .5; stroke("red", 16); partial([[-w, s * .45], [w, -s * .45]], eOut(cl((lt - ns.length * (p.stagger ?? .14) - .2) / .25))); }
  },
  window(p, k, lt) {                                   // a rounded panel / comic frame drawn in the scene (Sprouts-style panels)
    const w = p.w || 600, h = p.h || 420; stroke(p.color || "ink", p.width || 10);
    if (p.fill) { g.save(); g.globalAlpha *= eOut(cl(lt / (p.draw || .35))); g.fillStyle = col(p.fill); rr(-w / 2, -h / 2, w, h, p.r ?? 12); g.fill(); g.restore(); }
    partial([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2], [-w / 2, -h / 2]], eOut(cl(lt / (p.draw || .35))));
    if (p.tag) { g.font = `${p.tagSize || 54}px ${HAND}`; const tw = g.measureText(p.tag).width + 40, th = (p.tagSize || 54) * 1.3;
      g.fillStyle = FILL; g.fillRect(-w / 2, -h / 2 - th / 2, tw, th); stroke("ink", 6); g.strokeRect(-w / 2, -h / 2 - th / 2, tw, th);
      const n = Math.floor(p.tag.length * cl((lt - .25) / .5)); g.fillStyle = INK; g.textAlign = "left"; g.textBaseline = "middle"; g.fillText(p.tag.slice(0, n), -w / 2 + 20, -h / 2 + 4); }
  },
};
function glyph(n, s, c) {
  // simple line icons (all drawn in code): the emoji rows above heads in the POV shorts, without emoji art
  const r = s / 2, lw = Math.max(6, s * .07); stroke("ink", lw); const F = q => { g.fillStyle = col(q); g.fill(); g.stroke(); };
  const C = c ? col(c) : null; g.beginPath();
  switch (n) {
    case "bulb": g.arc(0, -r * .2, r * .6, Math.PI * .8, Math.PI * 2.2); g.lineTo(r * .25, r * .55); g.lineTo(-r * .25, r * .55); g.closePath(); F(c || "gold");
      g.beginPath(); g.moveTo(-r * .25, r * .75); g.lineTo(r * .25, r * .75); g.moveTo(-r * .18, r * .92); g.lineTo(r * .18, r * .92); g.stroke(); break;
    case "target": for (const [k, q] of [[1, "red"], [.66, "fill"], [.33, "red"]]) { g.beginPath(); g.arc(0, 0, r * .9 * k, 0, TAU); F(q); }
      g.beginPath(); g.moveTo(0, 0); g.lineTo(r * .9, -r * .9); g.stroke(); break;
    case "dumbbell": g.rect(-r * .45, -lw / 2, r * .9, lw); F("ink"); for (const x of [-1, 1]) { g.beginPath(); g.roundRect(x * r * .45 - (x > 0 ? 0 : r * .3), -r * .5, r * .3, r, 6); F(c || "grey");
      g.beginPath(); g.roundRect(x * r * .75 - (x > 0 ? 0 : r * .2), -r * .32, r * .2, r * .64, 5); F(c || "grey"); } break;
    case "book": g.moveTo(0, -r * .5); g.quadraticCurveTo(-r * .45, -r * .75, -r * .9, -r * .55); g.lineTo(-r * .9, r * .6); g.quadraticCurveTo(-r * .45, r * .4, 0, r * .65);
      g.quadraticCurveTo(r * .45, r * .4, r * .9, r * .6); g.lineTo(r * .9, -r * .55); g.quadraticCurveTo(r * .45, -r * .75, 0, -r * .5); g.closePath(); F(c || "#4f8be8");
      g.beginPath(); g.moveTo(0, -r * .5); g.lineTo(0, r * .65); g.stroke(); break;
    case "heart": g.moveTo(0, r * .8); g.bezierCurveTo(-r * 1.2, 0, -r * .7, -r * 1, 0, -r * .35); g.bezierCurveTo(r * .7, -r * 1, r * 1.2, 0, 0, r * .8); F(c || "red"); break;
    case "gamepad": g.roundRect(-r * .95, -r * .45, r * 1.9, r * .95, r * .45); F(c || "grey"); g.beginPath(); g.moveTo(-r * .55, -r * .02); g.lineTo(-r * .25, -r * .02);
      g.moveTo(-r * .4, -r * .17); g.lineTo(-r * .4, r * .13); g.stroke(); for (const [x, y] of [[.35, -.1], [.6, .1]]) { g.beginPath(); g.arc(r * x, r * y, r * .09, 0, TAU); F("red"); } break;
    case "bottle": g.moveTo(-r * .12, -r * .95); g.lineTo(r * .12, -r * .95); g.lineTo(r * .12, -r * .5); g.quadraticCurveTo(r * .38, -r * .38, r * .38, -r * .1); g.lineTo(r * .38, r * .9);
      g.lineTo(-r * .38, r * .9); g.lineTo(-r * .38, -r * .1); g.quadraticCurveTo(-r * .38, -r * .38, -r * .12, -r * .5); g.closePath(); F(c || "#8a5a2b"); break;
    case "coffee": g.moveTo(-r * .55, -r * .35); g.lineTo(r * .45, -r * .35); g.lineTo(r * .35, r * .85); g.lineTo(-r * .45, r * .85); g.closePath(); F(c || "white");   // takeaway cup + lid + sleeve + steam
      g.beginPath(); g.roundRect(-r * .65, -r * .55, r * 1.2, r * .22, 6); F("#6b4428"); g.beginPath(); g.moveTo(-r * .51, r * .05); g.lineTo(r * .41, r * .05); g.lineTo(r * .38, r * .42); g.lineTo(-r * .47, r * .42); g.closePath(); F("#c98b4a");
      g.beginPath(); for (const x of [-.22, .12]) { g.moveTo(r * x, -r * .7); g.quadraticCurveTo(r * (x + .14), -r * .82, r * x, -r * .95); } g.stroke(); break;
    case "skull": g.arc(0, -r * .15, r * .7, Math.PI * .85, Math.PI * 2.15); g.lineTo(r * .35, r * .75); g.lineTo(-r * .35, r * .75); g.closePath(); F(c || "white");
      g.fillStyle = DAYINK; for (const x of [-1, 1]) { g.beginPath(); g.arc(x * r * .27, -r * .1, r * .17, 0, TAU); g.fill(); } break;
    case "flag": g.moveTo(-r * .55, r * .95); g.lineTo(-r * .55, -r * .95); g.stroke(); g.beginPath(); g.moveTo(-r * .55, -r * .9); g.lineTo(r * .8, -r * .6); g.lineTo(-r * .55, -r * .2); g.closePath(); F(c || "red"); break;
    case "gradcap": g.moveTo(-r, -r * .2); g.lineTo(0, -r * .6); g.lineTo(r, -r * .2); g.lineTo(0, r * .2); g.closePath(); F(c || "ink");
      g.beginPath(); g.moveTo(-r * .55, 0); g.lineTo(-r * .55, r * .45); g.quadraticCurveTo(0, r * .7, r * .55, r * .45); g.lineTo(r * .55, 0); g.stroke(); break;
    case "bolt": g.moveTo(r * .15, -r); g.lineTo(-r * .55, r * .1); g.lineTo(-r * .02, r * .1); g.lineTo(-r * .2, r); g.lineTo(r * .55, -r * .15); g.lineTo(r * .02, -r * .15); g.closePath(); F(c || "gold"); break;
    case "star": for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, q = i % 2 ? r * .42 : r * .95; g.lineTo(Math.cos(a) * q, Math.sin(a) * q); } g.closePath(); F(c || "gold"); break;
    case "trophy": g.moveTo(-r * .55, -r * .8); g.lineTo(r * .55, -r * .8); g.quadraticCurveTo(r * .55, r * .1, 0, r * .2); g.quadraticCurveTo(-r * .55, r * .1, -r * .55, -r * .8); F(c || "gold");
      g.beginPath(); g.moveTo(0, r * .2); g.lineTo(0, r * .55); g.moveTo(-r * .4, r * .75); g.lineTo(r * .4, r * .75); g.stroke();
      for (const x of [-1, 1]) { g.beginPath(); g.arc(x * r * .62, -r * .5, r * .22, x > 0 ? -Math.PI / 2 : Math.PI / 2, x > 0 ? Math.PI / 2 : Math.PI * 1.5); g.stroke(); } break;
    case "hourglass": g.moveTo(-r * .55, -r * .9); g.lineTo(r * .55, -r * .9); g.lineTo(-r * .55, r * .9); g.lineTo(r * .55, r * .9); g.closePath(); F(c || "#f4d58a"); break;
    case "fire": g.moveTo(0, r * .9); g.bezierCurveTo(-r * .9, r * .8, -r * .7, -r * .2, 0, -r); g.bezierCurveTo(r * .2, -r * .4, r * .9, -r * .2, r * .6, r * .5); g.quadraticCurveTo(r * .4, r * .9, 0, r * .9); F(c || "#ff7a1a"); break;
    case "lock": g.roundRect(-r * .6, -r * .1, r * 1.2, r * .95, 10); F(c || "gold"); g.beginPath(); g.arc(0, -r * .1, r * .38, Math.PI, 0); g.stroke(); break;
    case "moneybag": g.moveTo(-r * .2, -r * .6); g.quadraticCurveTo(-r * .95, r * .1, -r * .6, r * .8); g.lineTo(r * .6, r * .8); g.quadraticCurveTo(r * .95, r * .1, r * .2, -r * .6); g.closePath(); F(c || "#c9a46a");
      g.fillStyle = DAYINK; g.font = `${r * .9}px ${FONT}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("$", 0, r * .28); break;
    case "burger": g.arc(0, -r * .05, r * .85, Math.PI, 0); g.closePath(); F(c || "#e0a54a"); g.beginPath(); g.rect(-r * .85, r * .05, r * 1.7, r * .2); F("#7a4a24");
      g.beginPath(); g.roundRect(-r * .85, r * .3, r * 1.7, r * .3, 8); F("#e0a54a"); break;
    case "tv": g.roundRect(-r * .9, -r * .6, r * 1.8, r * 1.15, 12); F(c || "grey"); g.beginPath(); g.moveTo(-r * .3, r * .9); g.lineTo(0, r * .55); g.lineTo(r * .3, r * .9); g.stroke(); break;
    case "clock": g.arc(0, 0, r * .85, 0, TAU); F(c || "fill"); g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -r * .55); g.moveTo(0, 0); g.lineTo(r * .4, 0); g.stroke(); break;
    case "guitar": g.save(); g.rotate(.35); g.rect(-r * .07, -r * 1.05, r * .14, r * .95); F("#7a4a24");
      g.beginPath(); g.roundRect(-r * .11, -r * 1.25, r * .22, r * .24, 4); F("#5a3518");
      g.beginPath(); g.arc(0, r * .05, r * .3, 0, TAU); g.moveTo(r * .42, r * .52); g.arc(0, r * .52, r * .42, 0, TAU); F(c || "#d08a45");
      g.beginPath(); g.arc(0, r * .2, r * .12, 0, TAU); g.fillStyle = DAYINK; g.fill();
      g.lineWidth = Math.max(2, lw * .25); g.beginPath(); for (const x of [-.04, 0, .04]) { g.moveTo(r * x, -r * 1.05); g.lineTo(r * x, r * .7); } g.stroke(); g.restore(); break;
    case "phone": g.roundRect(-r * .45, -r * .9, r * .9, r * 1.8, r * .15); F("ink"); g.beginPath(); g.roundRect(-r * .35, -r * .75, r * .7, r * 1.45, r * .08); g.fillStyle = col(c || "#7fc8ff"); g.fill(); break;
    default: label(n, 0, 0, s * .6, c || "ink");
  }
}
const POP = new Set(["text", "counter", "coin", "bill", "phone", "house", "car", "bubble", "clock", "box", "stack", "bars", "graph", "icon", "guitar"]);
/*@include vd_props.js*/

// ------------------------------------------------------------------ frame
const FIGS = {};
function anchor(p) {                                   // {"on": figId, "at": "head"|"hand"|"above"|"side"} -> screen point
  const q = FIGS[p.on]; if (!q) return [p.x, p.y];
  const [x, y] = q.pts[p.at === "hand" ? "haF" : p.at === "hand2" ? "haB" : "head"], d = p.dx || 0, e = p.dy || 0;
  if (p.at === "hand" || p.at === "hand2" || p.at === "face") return [x + d, y + e];
  if (p.at === "foot" || p.at === "feet") return [(q.pts.ftF[0] + q.pts.ftB[0]) / 2 + d, Math.max(q.pts.ftF[1], q.pts.ftB[1]) + e];
  if (p.at === "hip") return [q.pts.hip[0] + d, q.pts.hip[1] + e];
  if (p.at === "side") return [x + q.st.face * 260 + d, y - 40 + e];
  return [x + q.st.face * 60 + d, y - q.pts.r - 150 + e];
}
function pt(v) { return typeof v === "string" ? (FIGS[v] ? FIGS[v].pts.head : [540, 960]) : v; }

// ------------------------------------------------------------------ layout safety: everything readable, inside the frame, off the figures
const MARGIN = S.margin ?? 40, MINPX = S.min_text ?? 34;        // px at 1080 wide
const FIT = new Set(["text", "counter", "icons", "icon", "bubble", "box", "bars", "graph", "guitar"]);
const AVOID = new Set(["text", "counter", "icons", "icon", "box"]);
const SOLID = new Set(["tank", "bars", "graph", "house", "clock", "phone"]);
function itemBox(p) {
  // local size (before the item's scale) of what the item draws, centred on its anchor: [w, h, fontPx|0]
  const sz = p.size || 120;
  if (p.type === "text" || p.type === "counter") {
    const s = p.type === "text" ? String(p.text) : `${p.prefix || ""}${fmt(Math.max(Math.abs(p.value || 0), Math.abs(p.start || 0)), p.decimals)}${p.suffix || ""}`;
    const size = p.type === "counter" ? (p.size || 150) : sz, lines = s.split("|");
    g.save(); g.font = `${size}px ${FAM(p.font)}`; const w = Math.max(...lines.map(l => g.measureText(l).width)); g.restore();
    return [w + size * (p.box ? .6 : .2), lines.length * size * 1.08 + (p.box ? size * .3 : 0), size];
  }
  if (p.type === "icons") { const s = p.size || 110, n = (p.names || []).length; return [(p.gap || s * 1.25) * Math.max(0, n - 1) + s, s, 0]; }
  if (p.type === "icon") return [p.size || 120, p.size || 120, 0];
  if (p.type === "guitar") return [(p.size || 280) * .6, (p.size || 280) * 1.2, 0];
  if (p.type === "bubble") { const s = p.size || 80; g.save(); g.font = `${s}px ${FONT}`; const tw = Math.max(s * 1.2, g.measureText(p.text || "").width); g.restore(); return [tw + s * .9, s * 1.7 + 60, s]; }
  if (p.type === "box") return [p.w || 300, p.h || 200, 0];
  if (p.type === "tank") return [(p.w || 240) + 20, (p.h || 320) + 150, 0];
  if (p.type === "house" || p.type === "clock" || p.type === "phone") return [p.size || 260, p.size || 260, 0];
  if (p.type === "bars") return [(p.w || 620) + 40, (p.h || 440) + 230, 0];
  if (p.type === "graph") return [(p.w || 640) + 60, (p.h || 420) + (p.label ? 230 : 60), 0];
  if (p.type === "window") return [(p.w || 600) + 20, (p.h || 420) + (p.tag ? 80 : 20), 0];
  return null;
}
function safeRect() {
  // screen area items must stay in: the frame or the window, minus the margin, under the header, above the captions
  let x0 = MARGIN, y0 = MARGIN, x1 = CW - MARGIN, y1 = CH - MARGIN;
  if (WIN) { x0 = WIN.x + MARGIN * .6; y0 = WIN.y + MARGIN * .6; x1 = WIN.x + WIN.w - MARGIN * .6; y1 = WIN.y + WIN.h - MARGIN * .6; }
  else {
    if (S.header) { const hd = typeof S.header === "string" ? {} : S.header;
      y0 = Math.max(y0, hd.style === "strip" ? (hd.h || (LAND ? 120 : 170)) + 24 : (hd.y ?? HDY) + (hd.h || 230) / 2 + 20); }
    if ((S.captions || []).length) y1 = Math.min(y1, (S.caption_y || CAPY) - (S.caption_style === "sub" ? 50 : 80));
  }
  return [x0, y0, x1, y1];
}
function figBoxes(b, t, skip) {
  // world boxes of the figures standing in beat b at time t (head + cap + body + arms)
  const out = [];
  for (const f of b.items) if (f.type === "fig" && f !== skip && t >= f.t && t < f.until) {
    const st = figState(f, t), q = figPoints(f, st), xs = [], ys = [];
    for (const k of ["hip", "neck", "elF", "haF", "elB", "haB", "knF", "ftF", "knB", "ftB"]) { xs.push(q[k][0]); ys.push(q[k][1]); }
    xs.push(q.head[0] - q.r * 1.15, q.head[0] + q.r * 1.15); ys.push(q.head[1] - q.r * 1.25, q.head[1] + q.r);
    out.push([Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]);
  }
  return out;
}
const hit = (a, b, pad) => a[0] < b[2] + pad && a[2] > b[0] - pad && a[1] < b[3] + pad && a[3] > b[1] - pad;
function anchorAt(q, b, tt) {
  // where an item attached to a figure ("on") sits at time tt (same rule as anchor(), from the figure's pose then)
  const f = b.items.find(x => x.type === "fig" && x.id === q.on && tt >= x.t && tt < x.until); if (!f) return null;
  const st = figState(f, tt), pts = figPoints(f, st), d = q.dx || 0, e = q.dy || 0, [x, y] = pts[q.at === "hand" ? "haF" : q.at === "hand2" ? "haB" : "head"];
  if (q.at === "hand" || q.at === "hand2" || q.at === "face") return [x + d, y + e];
  if (q.at === "foot" || q.at === "feet") return [(pts.ftF[0] + pts.ftB[0]) / 2 + d, Math.max(pts.ftF[1], pts.ftB[1]) + e];
  if (q.at === "hip") return [pts.hip[0] + d, pts.hip[1] + e];
  if (q.at === "side") return [x + st.face * 260 + d, y - 40 + e];
  return [x + st.face * 60 + d, y - pts.r - 150 + e];
}
function avoidOffset(p) {
  // a deterministic nudge (world px) computed once, at the moment the item has finished popping in: off the figures' heads and
  // bodies and off the text placed before it in the same beat; the smallest move that stays inside the frame wins
  if (p._av) return p._av;
  p._av = [0, 0];
  if (!AVOID.has(p.type) || p.on || p.avoid === false || p.x === undefined) return p._av;
  const b = BEATS.find(bb => bb.items.includes(p)); if (!b) return p._av;
  const tr = Math.min(p.until - .01, p.t + .35), box = itemBox(p); if (!box) return p._av;
  const PAD = 30;
  for (const shrink of [1, .85, .72, .6]) {          // no free spot at full size: try it a bit smaller
    const r = tryPlace(p, b, tr, box, (p.scale || 1) * shrink, PAD);
    if (r) { p._av = r; p._avs = shrink; return p._av; }
  }
  return p._av;
}
function tryPlace(p, b, tr, box, sc, PAD) {
  const hw = box[0] * sc / 2, hh = box[1] * sc / 2;
  const obs = figBoxes(b, tr);
  for (const q of b.items) if (SOLID.has(q.type) && q.x !== undefined && tr >= q.t && tr < q.until) {   // drawn objects are obstacles too
    const bq = itemBox(q); if (bq) obs.push([q.x - bq[0] / 2, q.y - bq[1] / 2 - (q.type === "tank" ? 65 : 0), q.x + bq[0] / 2, q.y + bq[1] / 2 - (q.type === "tank" ? 65 : 0)]); }
  for (const q of b.items) if (q !== p && q.on && q.until > p.t && q.t < p.until) {   // bubbles / icons attached to a figure
    const tq = Math.min(q.until - .01, Math.max(p.t, q.t) + .35), bq = itemBox(q), c = anchorAt(q, b, tq); if (!bq || !c) continue;
    const s2 = q.scale || 1; obs.push([c[0] - bq[0] * s2 / 2, c[1] - bq[1] * s2 / 2, c[0] + bq[0] * s2 / 2, c[1] + bq[1] * s2 / 2]);
  }
  for (const q of b.items) {                          // text / icons placed earlier in the list that are on screen then
    if (q === p) break;
    if (!AVOID.has(q.type) || q.on || tr < q.t || tr >= q.until || q.x === undefined) continue;
    const bq = itemBox(q); if (!bq) continue; const o = avoidOffset(q), s2 = q.scale || 1;
    obs.push([q.x + o[0] - bq[0] * s2 / 2, q.y + o[1] - bq[1] * s2 / 2, q.x + o[0] + bq[0] * s2 / 2, q.y + o[1] + bq[1] * s2 / 2]);
  }
  const at = (dx, dy) => [p.x + dx - hw, p.y + dy - hh, p.x + dx + hw, p.y + dy + hh];
  const free = (dx, dy) => obs.every(o => !hit(at(dx, dy), o, PAD));
  if (free(0, 0)) return [0, 0];
  const cands = [[0, 0]];
  for (const o of obs) { const r = at(0, 0);
    cands.push([0, o[1] - PAD - r[3]], [0, o[3] + PAD - r[1]], [o[0] - PAD - r[2], 0], [o[2] + PAD - r[0], 0]); }
  for (const c of cands.slice()) for (const d of cands.slice()) if (c[0] && !c[1] && d[1] && !d[0]) cands.push([c[0], d[1]]);
  const VW = CW / KS, VH = CH / KS, vx = LAND ? ((b.cam || {}).x ?? 540) - VW / 2 : 0, vy = LAND ? ((b.cam || {}).y ?? camY0(b)) - VH / 2 : 0;   // world view at zoom 1
  const capW = LAND ? vy + ((S.caption_y || CAPY) - (S.caption_style === "sub" ? 30 : 50)) / KS : (S.caption_y || 1600);
  const inside = (dx, dy) => { const r = at(dx, dy); return r[0] >= vx + 20 && r[2] <= vx + VW - 20 && r[1] >= vy + 60 && r[3] <= capW - 60; };
  let best = null;
  for (const c of cands) if (free(...c) && inside(...c)) { const d = Math.hypot(...c); if (!best || d < best[2]) best = [c[0], c[1], d]; }
  return best ? [best[0], best[1]] : null;
}
function fitItem(p, sc) {
  // per frame, screen space: shrink to the safe width / height, then slide inward; text never below MINPX on screen
  const box = itemBox(p); if (!box) return [sc, 0, 0];
  const M = g.getTransform(), z = Math.hypot(M.a, M.b), [x0, y0, x1, y1] = safeRect();
  let f = 1; const sw = box[0] * sc * z, sh = box[1] * sc * z;
  if (sw > x1 - x0) f = Math.min(f, (x1 - x0) / sw);
  if (sh > y1 - y0) f = Math.min(f, (y1 - y0) / sh);
  if (box[2] && box[2] * sc * z * f < MINPX) f = Math.max(f, MINPX / (box[2] * sc * z));   // readable wins (build warns)
  const hw = sw * f / 2, hh = sh * f / 2, cx = M.e, cy = M.f;
  let dx = 0, dy = 0;
  if (cx - hw < x0) dx = x0 - (cx - hw); else if (cx + hw > x1) dx = x1 - (cx + hw);
  if (cy - hh < y0) dy = y0 - (cy - hh); else if (cy + hh > y1) dy = y1 - (cy + hh);
  return [sc * f, dx / z, dy / z];
}

function dropPos(p, t) {
  // "drop": {"t", "to": [x, y] | "<fig id>", "at": "hand", "dur": .6, "arc": 60} = release -> travel -> receive (a prop changes hands / lands)
  const d = p.drop; if (!d || t < d.t) return null;
  if (!p._d0) { const b = BEATS.find(bb => bb.items.includes(p)); p._d0 = (p.on && b && anchorAt(p, b, d.t)) || [p.x ?? 540, p.y ?? 960]; }
  const to = typeof d.to === "string" ? (FIGS[d.to] ? anchor({ on: d.to, at: d.at || "hand" }) : p._d0) : (d.to || p._d0), u = eIO(cl((t - d.t) / (d.dur || .6)));
  return [lerp(p._d0[0], to[0], u), lerp(p._d0[1], to[1], u) - Math.sin(u * Math.PI) * (d.arc ?? 60), u];
}
function drawItem(p, t) {
  if (p.type === "inset") return drawInset(p, t);
  if (p.type === "split") return drawSplit(p, t);
  const lt = t - p.t, outK = p.out ? cl((p.until - t) / .15) : 1;
  if (lt < 0 || t >= p.until) return;
  const inn = p.in || (POP.has(p.type) ? (S.item_in || "pop") : "none"), k = cl(lt / .32);
  g.save();
  let [x, y] = p.on ? anchor(p) : [p.x ?? 540, p.y ?? 960];
  const dp = dropPos(p, t); if (dp) { x = dp[0]; y = dp[1]; }
  if (p.float) y += Math.sin(t * 2.4 + x) * 10;
  if (p.move) { const mr = cl((t - (p.move.t ?? p.t)) / (p.move.dur || .6)), mk = p.move.ease === "linear" ? mr : eIO(mr); x = lerp(x, p.move.to[0], mk); y = lerp(y, p.move.to[1], mk); }
  const av = avoidOffset(p); x += av[0]; y += av[1];
  g.translate(x, y);
  let sc = (p.scale || 1) * (p._avs || 1);
  if (FIT.has(p.type) && p.fit !== false) { const [f, dx, dy] = fitItem(p, sc); sc = f; g.translate(dx, dy); x += dx; y += dy; }
  sc *= lerp(.6, 1, outK);
  if (inn === "pop") sc *= lt < .32 ? Math.max(0, back(k)) : 1;
  if (inn === "slide") g.translate(0, (1 - eOut(k)) * 160);
  if (inn === "focus" && lt < .3) { g.translate(0, (1 - eOut(cl(lt / .3))) * 20); g.filter = `blur(${(1 - eOut(cl(lt / .3))) * 12}px)`; }   // rack focus: blur -> sharp + rise
  g.globalAlpha = (inn === "fade" || inn === "slide" || inn === "focus" ? eOut(k) : 1) * outK;
  if (p.on && p.follow && FIGS[p.on] && !(dp && dp[2] > 0)) {                // turns with the forearm that holds it
    const q = FIGS[p.on].pts, h1 = q[p.at === "hand2" ? "haB" : "haF"], e1 = q[p.at === "hand2" ? "elB" : "elF"];
    g.rotate(Math.atan2(h1[1] - e1[1], h1[0] - e1[0]) + (p.follow === "up" ? -Math.PI / 2 : 0));
  }
  if (p.rot) g.rotate(p.rot);
  if (p.pulse) sc *= 1 + .04 * Math.sin(lt * 9);
  g.scale(sc, sc);
  if (inn === "write" || inn === "wipe") {             // revealed left -> right (handwriting / marker feel)
    let w = p.w || 700;
    if (!p.w && (p.type === "text" || p.type === "counter")) { g.font = `${p.size || 120}px ${FAM(p.font)}`; w = Math.max(...String(p.text || "0000").split("|").map(l => g.measureText(l).width)) + (p.size || 120) * .8; }
    const wk = eIO(cl(lt / (p.draw || Math.min(1.2, .25 + w / 1400)))), hh = (p.h || p.size || 300) * 1.6;
    g.beginPath(); g.rect(-w / 2 - 40, -hh, w * wk + 40, hh * 2); g.clip();
  }
  if (p.glow) { g.shadowColor = col(p.glow === true ? "accent" : p.glow); g.shadowBlur = p.glow_size || 26; }
  if (p.blur) g.filter = `blur(${p.blur}px)`;
  if (p.flip) g.scale(-1, 1);
  const A = p.from ? { from: [pt(p.from)[0] - x, pt(p.from)[1] - y], to: [pt(p.to)[0] - x, pt(p.to)[1] - y] } : null;
  (PROPS[p.type] || PROPS.text)(p, k, lt, A);
  g.restore();
}
function drawNested(items, t) {                        // figures + items of an inset / split panel (their own coordinates)
  for (const q of items) if (q.type === "fig" && t >= q.t && t < q.until) { const st = figState(q, t); FIGS[q.id] = { st, pts: figPoints(q, st), p: q }; }
  for (const q of items) {
    if (q.type === "fig") { const f = FIGS[q.id]; if (f && f.p === q && t >= q.t && t < q.until) drawFig(q, f.st, f.pts, q.out ? cl((q.until - t) / .1) : 1, q.in === "draw" ? cl((t - q.t) / (q.draw || .9)) : undefined); }
    else drawItem(q, t);
  }
}
function drawInset(p, t) {
  // "type": "inset" = a clipped mini scene (thought disc / picture-in-picture) with its own colours ("palette": "day"), items + view
  const lt = t - p.t; if (lt < 0 || t >= p.until) return;
  const pop = p.in === "none" ? 1 : Math.max(0, back(cl(lt / .4))), outK = p.out ? cl((p.until - t) / .25) : 1, r = p.r || 360, sh = p.shape || "circle";
  const x = p.x ?? 540, y = p.y ?? 700, rim = col(p.rim || "violet");
  g.save();
  if (p.dots_to && FIGS[p.dots_to]) {                  // trailing thought dots from the thinker's head to the disc
    const hd = FIGS[p.dots_to].pts.head, d0 = [hd[0], hd[1] - FIGS[p.dots_to].pts.r * 1.3], dk2 = eOut(cl(lt / .3));
    for (let i = 0; i < 3; i++) { const u = (i + 1) / 4; g.fillStyle = PAPER; g.shadowColor = rim; g.shadowBlur = 12; g.beginPath(); g.arc(lerp(d0[0], x, u * .8), lerp(d0[1], y + r * .7, u * .8), (10 + i * 8) * dk2 * outK, 0, TAU); g.fill(); }
    g.shadowBlur = 0;
  }
  g.translate(x, y); g.scale(pop * lerp(.2, 1, outK), pop * lerp(.2, 1, outK));
  const clip = () => { g.beginPath(); if (sh === "circle") g.arc(0, 0, r, 0, TAU); else g.roundRect(-(p.w || r * 2) / 2, -(p.h || r * 2) / 2, p.w || r * 2, p.h || r * 2, p.radius ?? 30); };
  g.shadowColor = rim; g.shadowBlur = p.glow === false ? 0 : 30; clip(); g.fillStyle = col(p.bg || (p.palette === "day" ? "#fafafa" : CURBG)); g.fill(); g.shadowBlur = 0;
  g.save(); clip(); g.clip();
  const vw = p.view || {}, z = vw.zoom || 1; g.scale(z, z); g.translate(-(vw.x ?? x), -(vw.y ?? y));
  const inkS = INK, bgS = CURBG; if (p.palette === "day") { INK = DAYINK; CURBG = col(p.bg || "#fafafa"); }
  if (p.ground !== undefined && p.ground !== false) { g.fillStyle = "rgba(0,0,0,.05)"; g.fillRect((vw.x ?? x) - 3000, p.ground, 6000, 3000); stroke("#c9c9c9", 3); g.beginPath(); g.moveTo((vw.x ?? x) - 3000, p.ground); g.lineTo((vw.x ?? x) + 3000, p.ground); g.stroke(); }
  drawNested(p.items || [], t);
  INK = inkS; CURBG = bgS;
  g.restore();
  clip(); g.strokeStyle = rim; g.lineWidth = p.rim_w || r * .04; g.shadowColor = rim; g.shadowBlur = 18; g.stroke();
  g.restore();
}
function drawSplit(p, t) {
  // "type": "split" = n panels with slanted dividers (stacked at 9:16: "dir": "h"; side by side: "v"), each panel = {bg, items, t}
  const lt = t - p.t; if (lt < 0 || t >= p.until) return;
  const n = p.n || (p.panels || []).length || 3, tan = Math.tan((p.angle ?? 5) * Math.PI / 180), M = g.getTransform(), vert = p.dir === "v";
  const edge = (i, s) => vert ? [CW * i / n + tan * (s - CH / 2), s] : [s, CH * i / n + tan * (s - CW / 2)];
  (p.panels || []).forEach((pn, i) => {
    const appear = pn.t !== undefined ? pn.t : p.t; if (t < appear) return;
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
    const S0 = vert ? [edge(i, -200), edge(i + 1, -200), edge(i + 1, CH + 200), edge(i, CH + 200)] : [edge(i, -200), edge(i, CW + 200), edge(i + 1, CW + 200), edge(i + 1, -200)];
    g.beginPath(); g.moveTo(...S0[0]); for (const q of S0.slice(1)) g.lineTo(...q); g.closePath(); g.clip();
    g.globalAlpha = eOut(cl((t - appear) / .3));
    if (pn.bg) { g.fillStyle = col(pn.bg); g.fillRect(0, 0, CW, CH); }
    g.setTransform(M); if (pn.dx || pn.dy) g.translate(pn.dx || 0, pn.dy || 0);
    drawNested(pn.items || [], t);
    g.restore();
  });
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.strokeStyle = col(p.line || "violet_line"); g.lineWidth = p.width || 12; g.lineCap = "butt";
  for (let i = 1; i < n; i++) { const k2 = eOut(cl((lt - i * .08) / .3)), a = edge(i, -50), b = edge(i, (vert ? CH : CW) + 50); g.beginPath(); g.moveTo(...a); g.lineTo(...VX(a, b, k2)); g.stroke(); }
  g.restore();
}

const BEATS = S.beats;
const WIN = S.window ? { x: 40, y: 430, w: 1000, h: 1220, r: 44, ...S.window } : null;   // the world shown inside a rounded panel
const BUF = document.createElement("canvas"); BUF.width = CW; BUF.height = CH; const bg2 = BUF.getContext("2d");
const SETL = document.createElement("canvas"); SETL.width = CW; SETL.height = CH; const sl2 = SETL.getContext("2d");   // night: the set layer
let DBUF = null, dctx = null;                          // the previous beat for "in": "dissolve"

function camBase(b, t) {
  // camera of a beat: "cam" {x, y, zoom} -> "to" over the beat (default gentle push-in), or "keys": [{t, x, y, zoom, dur, ease}]
  const bt = t - b.t, blen = b.until - b.t, c = b.cam || {};
  const c0 = { x: 540, y: camY0(b), zoom: 1, ...c };
  if (c.keys && c.keys.length) {
    let cur = { x: c0.x, y: c0.y, zoom: c0.zoom };
    for (const k of c.keys) {
      if (t < k.t) break;
      const d = k.dur ?? .8, u = cl((t - k.t) / Math.max(.01, d)), e = k.ease === "linear" ? u : k.ease === "out" ? eOut(u) : eIO(u);
      cur = { x: lerp(cur.x, k.x ?? cur.x, e), y: lerp(cur.y, k.y ?? cur.y, e), zoom: lerp(cur.zoom, k.zoom ?? cur.zoom, e) };
    }
    return cur;
  }
  const c1 = { ...c0, zoom: c0.zoom * 1.05, ...(c.to || {}) }, ck = eIO(cl(bt / Math.max(.1, blen)));
  return { x: lerp(c0.x, c1.x, ck), y: lerp(c0.y, c1.y, ck), zoom: lerp(c0.zoom, c1.zoom, ck) };
}
function camAt(b, t) {
  const cam = camBase(b, t), c = b.cam || {};
  if (c.follow) {                                       // "follow": "<fig id>" = a lateral tracking shot (the set scrolls under the walker)
    const f = b.items.find(q => q.type === "fig" && q.id === c.follow);
    if (f) { const st = figState(f, Math.max(f.t, Math.min(t, f.until - .001))); cam.x = st.x + (c.lead ?? 0) * st.face + (c.dx || 0); }
  }
  const bi = BEATS.indexOf(b), nb = BEATS[bi + 1];
  if (nb && nb.in === "fill" && nb.from) {              // fly-through: the camera dives into an item of this beat, the next beat opens inside it
    const it = b.items.find(q => q.id === nb.from), d = nb.fill_dur || .7, u = cl((t - (nb.t - d)) / d);
    if (it && u > 0) { const tx = it.x ?? 540, ty = it.y ?? 960, e = eIn(u); cam.x = lerp(cam.x, tx, e); cam.y = lerp(cam.y, ty, e); cam.zoom *= lerp(1, nb.fill_zoom || 4, e); }
  }
  return cam;
}

function rich(text, x, y, size, font, base, hot, maxw) {
  size = Math.max(MINPX + 6, size);
  // one or more centred lines; *word* = hot colour, | = line break, long lines wrap at maxw
  g.font = `${size}px ${font}`; g.textAlign = "left"; g.textBaseline = "middle";
  const lines = [];
  for (const raw of String(text).split("|")) {
    let cur = "";
    for (const w of raw.split(" ")) { const tr = cur ? cur + " " + w : w; if (cur && g.measureText(tr.replace(/\*/g, "")).width > maxw) { lines.push(cur); cur = w; } else cur = tr; }
    lines.push(cur);
  }
  let open = false;
  lines.forEach((ln, i) => {
    const tw = g.measureText(ln.replace(/\*/g, "")).width; let px = x - tw / 2;
    const ly = y + (i - (lines.length - 1) / 2) * size * 1.18;
    ln.split("*").forEach((pt, j) => { if (j) open = !open; g.fillStyle = open ? hot : base; g.fillText(pt, px, ly); px += g.measureText(pt).width; });
  });
  return lines.length;
}

function header(t) {
  // a beat "header": "<text>" | {...} changes the header text from that beat on (compilations: one entry title per entry), merged over
  // the scene header (its style); "header": false on a beat hides it from there
  let hd = S.header; for (const bb of BEATS) { if (bb.t > t) break; if (bb.header !== undefined) hd = bb.header === false ? null : { ...(typeof S.header === "object" ? S.header : {}), ...(typeof bb.header === "string" ? { text: bb.header } : bb.header) }; }
  if (!hd) return;
  const hd2 = typeof hd === "string" ? { text: hd } : hd, st = hd2.style || "card";
  if (st === "strip") {                    // a page-colour title strip over the top of the frame + a dark rule (compilation entry title)
    const h = hd2.h || (LAND ? 120 : 170); g.fillStyle = col(hd2.bg || "#fbf7dc"); g.fillRect(0, 0, CW, h); g.fillStyle = col(hd2.rule || "#141414"); g.fillRect(0, h - 6, CW, 6);
    rich(String(hd2.text || ""), MID, h / 2 - 2, hd2.size || (LAND ? 58 : 64), FAM(hd2.font || "hand"), col(hd2.color || "#141414"), col(hd2.hot || "red"), CW - 120); return;
  }
  const y = hd2.y ?? (WIN ? WIN.y - 180 : HDY), size = hd2.size || (st === "band" ? 76 : 72);
  if (hd2.kicker) rich(hd2.kicker, MID, y - (hd2.h || 230) / 2 - 50, hd2.kickerSize || 42, SERIF, "#ffffff", GOLD, CW - 80);
  if (st === "card") {                     // white-to-grey gradient plate, heavy serif, key words in red
    const x0 = 20, w = CW - 40, h = hd2.h || 230, yy = y - h / 2;
    const gr = g.createLinearGradient(0, yy, 0, yy + h); gr.addColorStop(0, "#ffffff"); gr.addColorStop(.7, "#ecebf1"); gr.addColorStop(1, "#cfcdd8");
    g.fillStyle = gr; g.fillRect(x0, yy, w, h); g.strokeStyle = "rgba(255,255,255,.85)"; g.lineWidth = 4; g.strokeRect(x0, yy, w, h);
    rich(hd2.text, MID, y, size, SERIF, DAYINK, col(hd2.hot || "red"), w - 80);
  } else if (st === "band") {             // black band, white italic caps (stickman-comedy POV title)
    const h = hd2.h || 210; g.fillStyle = "#000"; g.fillRect(0, y - h / 2, CW, h);
    g.save(); g.translate(MID, y); g.transform(1, 0, -.12, 1, 0, 0); rich(String(hd2.text).toUpperCase(), 0, 0, size, FONT, "#ffffff", col(hd2.hot || "gold"), CW - 100); g.restore();
  } else {                                // plain: text only, on the page colour
    rich(hd2.text, MID, y, size, hd2.font === "anton" ? FONT : SERIF, hd2.color ? col(hd2.color) : (NIGHT || WIN ? "#ffffff" : DAYINK), col(hd2.hot || "red"), CW - 80);
  }
}

function captionsDraw(t) {
  const cap = (S.captions || []).find(c => t >= c.t && t < c.until); if (!cap) return;
  const cs = S.caption_style || "pop", y = S.caption_y || (WIN ? Math.min(CH - 80, WIN.y + WIN.h + 110) : CAPY);
  // theme keys: "caption_font" (font registry name), "caption_weight" (variable fonts), "caption_color", "caption_stroke" (colour | false), "caption_case": "upper" | "none"
  const CF = S.caption_font ? FAM(S.caption_font) : null, CC = S.caption_color ? col(S.caption_color) : null, CS = S.caption_stroke;
  if (cs === "sub") {                     // small white dialogue / sentence subtitles with a dark outline (no pop)
    const size = S.caption_size || 54, CW = S.caption_weight ? S.caption_weight + " " : ""; g.save(); g.font = CF ? `${CW}${size}px ${CF}` : `600 ${size}px Inter, 'Segoe UI', Arial, sans-serif`;
    g.textAlign = "center"; g.textBaseline = "middle"; g.lineJoin = "round";
    const txt = S.caption_case === "upper" ? cap.text.toUpperCase() : cap.text, maxw = LAND ? 1500 : 960;
    let sz = size; while (sz > 34 && g.measureText(txt).width > maxw) { sz -= 2; g.font = CF ? `${CW}${sz}px ${CF}` : `600 ${sz}px Inter, 'Segoe UI', Arial, sans-serif`; }
    if (CS !== false) { g.lineWidth = sz * .22; g.strokeStyle = CS ? col(CS) : "rgba(0,0,0,.85)"; g.strokeText(txt, MID, y); }
    g.fillStyle = CC || "#ffffff"; g.fillText(txt, MID, y); g.restore();
    return;
  }
  const k = cl((t - cap.t) / .12), s = .82 + .18 * back(k), size = S.caption_size || 112;
  g.save(); g.translate(MID, y); g.scale(s, s); g.font = `${S.caption_weight && CF ? S.caption_weight + " " : ""}${size}px ${CF || FONT}`; g.textAlign = "center"; g.textBaseline = "middle";
  const txt = S.caption_case === "none" ? cap.text : cap.text.toUpperCase(), dark = NIGHT || WIN;
  const tw = g.measureText(txt).width, mw = LAND ? 1500 : 980; if (tw > mw) g.scale(mw / tw, mw / tw);
  if (CS !== false) { g.lineWidth = size * .2; g.strokeStyle = CS ? col(CS) : dark ? "#000" : PAPER; g.lineJoin = "round"; g.strokeText(txt, 0, 0); }
  g.fillStyle = (/[0-9$%]/.test(txt) || cap.hot) && S.caption_hot !== false ? ACC : CC || (dark ? "#ffffff" : DAYINK); g.fillText(txt, 0, 0);
  g.restore();
}
// ------------------------------------------------------------------ colour grade per beat (the "drained" punch) + hand-drawn wobble
const LOOKS = { drained: "grayscale(.9) contrast(1.15) brightness(.82)", grey: "grayscale(1)", noir: "grayscale(1) contrast(1.5) brightness(.8)",
  sepia: "sepia(.85) saturate(1.2) brightness(.92)", warm: "sepia(.35) saturate(1.35) brightness(1.04)", cold: "saturate(.7) brightness(.92) hue-rotate(-14deg)",
  danger: "sepia(1) saturate(3.5) hue-rotate(-45deg) brightness(.75)", vivid: "saturate(1.5) contrast(1.08)" };
function gradeAt(b, t) {
  // "grade": "sepia" | {"look": "drained", "t": "@word", "dur": .3} | [{...}, {...}]  (beat or scene level; later keys win)
  let out = null;
  for (const src of [S.grade, b.grade]) {
    if (!src) continue;
    for (const gk of Array.isArray(src) ? src : [src]) {
      const o = typeof gk === "string" ? { look: gk } : gk, t0 = o.t ?? (src === b.grade ? b.t : 0);
      if (t >= t0) out = { look: LOOKS[o.look] || o.look, k: eOut(cl((t - t0) / (o.dur ?? .3))) * (o.amount ?? 1) };
    }
  }
  return out;
}
function applyGrade(gr) {
  if (!gr || gr.k <= 0 || gr.look === "none") return;
  bg2.setTransform(1, 0, 0, 1, 0, 0); bg2.filter = "none"; bg2.clearRect(0, 0, CW, CH); bg2.drawImage(g.canvas, 0, 0);
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = gr.k; g.filter = gr.look; g.drawImage(BUF, 0, 0); g.restore();
}
function wobbleOn(A, f) {
  // hand-drawn line art: every line is split into short pieces and nudged by a stable noise that "boils" 8 times a second
  const o = { m: g.moveTo, l: g.lineTo, a: g.arc }; let lx = 0, ly = 0;
  const J = (x, y) => [x + (rnd(x * .0131 + y * .0073 + f * 1.7) - .5) * 2 * A, y + (rnd(x * .0077 - y * .0119 + f * 2.3 + 9) - .5) * 2 * A];
  g.moveTo = (x, y) => { lx = x; ly = y; o.m.call(g, ...J(x, y)); };
  g.lineTo = (x, y) => { const n = Math.max(1, Math.min(12, Math.round(Math.hypot(x - lx, y - ly) / 60)));
    for (let i = 1; i <= n; i++) { const u = i / n; o.l.call(g, ...J(lx + (x - lx) * u, ly + (y - ly) * u)); } lx = x; ly = y; };
  g.arc = (cx, cy, r, a0, a1, ccw) => { if (r < 10) return o.a.call(g, cx, cy, r, a0, a1, ccw);
    let sweep = a1 - a0; if (!ccw && sweep < 0) sweep += TAU; if (ccw && sweep > 0) sweep -= TAU;
    const n = Math.max(8, Math.min(32, Math.round(Math.abs(sweep) * r / 30)));
    for (let i = 0; i <= n; i++) { const a = a0 + sweep * i / n, px = cx + Math.cos(a) * r, py = cy + Math.sin(a) * r; o.l.call(g, ...J(px, py)); lx = px; ly = py; } };
  return () => { g.moveTo = o.m; g.lineTo = o.l; g.arc = o.a; };
}

// ------------------------------------------------------------------ textures (made once, seeded: every render worker draws the same grain)
const TEXC = {};
function texCanvas(kind) {
  if (TEXC[kind]) return TEXC[kind];
  const w = 540, h = 960, c = document.createElement("canvas"); c.width = w; c.height = h; const x = c.getContext("2d"), id = x.createImageData(w, h), d = id.data;
  const vn = (px, py, cell, seed) => { const gx = px / cell, gy = py / cell, x0 = Math.floor(gx), y0 = Math.floor(gy), fx = gx - x0, fy = gy - y0, s = q => q * q * (3 - 2 * q);
    const v = (a, b) => rnd(a * 57.3 + b * 131.7 + seed); return lerp(lerp(v(x0, y0), v(x0 + 1, y0), s(fx)), lerp(v(x0, y0 + 1), v(x0 + 1, y0 + 1), s(fx)), s(fy)); };
  for (let py = 0; py < h; py++) for (let px = 0; px < w; px++) {
    const i = (py * w + px) * 4, n = rnd(px * 1.37 + py * 91.1);
    let v = kind === "grain" ? 128 + (n - .5) * 110 : kind === "paper" ? 226 + (vn(px, py, 44, 3) - .5) * 46 + (vn(px, py, 9, 7) - .5) * 20 + (n - .5) * 24
      : 240 + (vn(px, py, 52, 5) - .5) * 26 + (n - .5) * 6;
    v = Math.max(0, Math.min(255, v)); d[i] = d[i + 1] = d[i + 2] = v; if (kind === "paper") { d[i] = Math.min(255, v + 8); d[i + 2] = Math.max(0, v - 14); } d[i + 3] = 255;
  }
  x.putImageData(id, 0, 0); return (TEXC[kind] = c);
}
function textureOn(kind, amt) {                        // "texture": "grain" (painterly sets) | "paper" (hand-drawn) | "mottle" (1A canvas)
  if (!kind) return;
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
  if (kind === "grain") { g.globalCompositeOperation = "soft-light"; g.globalAlpha = amt ?? .32; }
  else { g.globalCompositeOperation = "multiply"; g.globalAlpha = amt ?? (kind === "paper" ? .6 : .55); }
  g.drawImage(texCanvas(kind), 0, 0, W, H); if (LAND) { g.translate(2 * W, 0); g.scale(-1, 1); g.drawImage(texCanvas(kind), 0, 0, W, H); } g.restore();   // 16:9: a mirrored 2nd tile (same grain size, no seam)
}
function vignetteOn(a) { const gr = g.createRadialGradient(CW / 2, CH / 2, LAND ? 560 : 500, CW / 2, CH / 2, LAND ? 1200 : 1150); gr.addColorStop(0, "rgba(0,0,0,0)"); gr.addColorStop(1, `rgba(0,0,0,${a})`); g.fillStyle = gr; g.fillRect(0, 0, CW, CH); }
function wipeDraw(o, u) {
  // a foreground object crossing the lens; the cut lands while it covers the frame (u = .5): pillar | leaves | shard | katana | door | passerby | black | white
  const shape = o.shape || "pillar", s = o.dir === "lr" ? 1 : -1, cx = 540 + s * lerp(-1750, 1750, u);
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); if (LAND) { const k = CW / W; g.translate(CW / 2 - 540 * k, CH / 2 - 960 * k); g.scale(k, k); }   // 16:9: the 9:16 wipe scaled to cover the width
  if (shape === "pillar" || shape === "black" || shape === "white" || shape === "post") {
    const c = shape === "white" ? "#ffffff" : shape === "black" ? "#000000" : col(o.color || (shape === "post" ? "#412b23" : "#2d3c4f"));
    g.fillStyle = c; g.fillRect(cx - 760, -10, 1520, H + 20);
    if (shape !== "black" && shape !== "white") { g.fillStyle = shade(c, .12); g.fillRect(cx + s * 640 - 60, -10, 90, H + 20); g.fillStyle = "rgba(0,0,0,.25)"; g.fillRect(cx - s * 760 - 40, -10, 40, H + 20); }
  } else if (shape === "leaves") {
    for (let i = 0; i < 40; i++) { const a = rnd(i) * TAU, r0 = rnd(i + 9) * 900; g.beginPath(); g.arc(cx + Math.cos(a) * r0 * .7, 960 + Math.sin(a) * r0 * 1.3, 260 + rnd(i * 3) * 200, 0, TAU);
      g.fillStyle = ["#5f775f", "#4d6450", "#93b07a", "#3f5040"][i % 4]; g.fill(); }
  } else if (shape === "shard") {
    g.beginPath(); g.moveTo(cx - 1000, -300); g.lineTo(cx + 700, -150); g.lineTo(cx + 1000, 2100); g.lineTo(cx - 800, 2250); g.closePath(); g.fillStyle = "#e9e9ee"; g.fill(); g.lineWidth = 10; g.strokeStyle = "#111"; g.stroke();
    g.save(); g.clip(); g.strokeStyle = "rgba(255,255,255,.9)"; g.lineWidth = 40; g.beginPath(); g.moveTo(cx - 600, 300); g.lineTo(cx + 200, 1500); g.moveTo(cx - 300, 200); g.lineTo(cx + 300, 1000); g.stroke(); g.restore();
  } else if (shape === "katana") {
    g.translate(cx, 960); g.rotate(-.35); g.fillStyle = "#16161a"; g.beginPath(); g.roundRect(-2400, -760, 4800, 1520, 300); g.fill();
    g.strokeStyle = "#e9e2d0"; g.lineWidth = 60; g.beginPath(); for (let i = -6; i < 6; i++) { g.moveTo(i * 380, -600); g.lineTo(i * 380 + 300, 600); g.moveTo(i * 380 + 300, -600); g.lineTo(i * 380, 600); } g.stroke();
  } else if (shape === "door") {
    g.fillStyle = "#6b4a35"; g.fillRect(cx - 760, -10, 1520, H + 20); g.strokeStyle = "#3a281f"; g.lineWidth = 14; g.beginPath(); for (let x = -760; x < 760; x += 190) { g.moveTo(cx + x, 0); g.lineTo(cx + x, H); } g.stroke();
  } else if (shape === "passerby") {
    g.fillStyle = col(o.color || "#1b1d24"); g.beginPath(); g.arc(cx, 380, 420, 0, TAU); g.fill(); g.beginPath(); g.roundRect(cx - 520, 700, 1040, 1500, 300); g.fill();
  }
  g.restore();
}
// ------------------------------------------------------------------ chapter cards (long-form, V3.5): beat "chapter"
// "chapter": "Title" | {"title", "kicker": "Chapter 2" (or "n": 2), "sub": "one line under the rule", "layout": "full" (the theme's stage,
// title centred; the beat's set + items are not drawn) | "side" (the beat's scene stays; the title block sits right of x 46 % - keep the
// figures in the left 40 %)}. The look comes from the theme (themes.py "chapter": font, kicker_font, color, kicker_color, rule, bg,
// stroke, case, weight) so every theme speaks its own language; a scene "chapter_style" dict overrides it.
function chapterCard(b, t) {
  const c = typeof b.chapter === "string" ? { title: b.chapter } : b.chapter, th = { ...(S.chapter || {}), ...(S.chapter_style || {}) }, lt = t - b.t;
  const side = c.layout === "side", bgc = col(c.bg || th.bg || CURBG);
  if (!side && (c.bg || th.bg)) { g.fillStyle = bgc; g.fillRect(0, 0, CW, CH); }
  const lum = (() => { const a = hexA(bgc); return (a[0] * .3 + a[1] * .59 + a[2] * .11) / 255; })();
  const ink = col(th.color || (lum < .45 ? "#ffffff" : INK)), kc = col(th.kicker_color || "accent"), rc = col(th.rule || "accent");
  const up = s => (th.case || "upper") === "upper" ? String(s).toUpperCase() : String(s);
  const title = up(c.title || ""), kick = up(c.kicker || (c.n ? `Chapter ${c.n}` : "")), sub = c.sub || "";
  const tf = FAM(th.font || S.caption_font || "anton"), kf = FAM(th.kicker_font || S.kicker_font || th.font || "anton"), wt = th.weight ? th.weight + " " : "";
  const maxw = side ? CW * .48 : (LAND ? 1500 : 940);
  let size = c.size || th.size || (LAND ? 118 : 104);
  g.save(); g.textBaseline = "middle";
  g.font = `${wt}${size}px ${tf}`; while (size > 56 && g.measureText(title).width > maxw) { size -= 4; g.font = `${wt}${size}px ${tf}`; }
  const tw = Math.min(maxw, g.measureText(title).width);
  const x = side ? CW * .47 : MID, y = c.y ?? (side ? CH * .42 : CH * .46), al = side ? "left" : "center";
  const ka = eOut(cl(lt / .35)), ta = eOut(cl((lt - .12) / .45)), ra = eIO(cl((lt - .35) / .55)), sa = eOut(cl((lt - .6) / .4));
  if (kick) { const ks = Math.round(size * .36); g.font = `${ks}px ${kf}`; g.textAlign = al; try { g.letterSpacing = `${Math.round(ks * .18)}px`; } catch (e) {}
    g.globalAlpha = ka; g.fillStyle = kc; g.fillText(kick, x, y - size * .95 + (1 - ka) * 16); try { g.letterSpacing = "0px"; } catch (e) {} }
  g.font = `${wt}${size}px ${tf}`; g.textAlign = al; g.globalAlpha = ta; const ty = y + (1 - ta) * 34;
  if (th.stroke) { g.lineJoin = "round"; g.lineWidth = size * .12; g.strokeStyle = col(th.stroke); g.strokeText(title, x, ty); }
  g.fillStyle = ink; g.fillText(title, x, ty);
  const rw = Math.min(tw, LAND ? 560 : 420) * ra, ry = y + size * .72;
  g.globalAlpha = 1; g.fillStyle = rc; if (rw > 1) g.fillRect(side ? x : x - rw / 2, ry, rw, Math.max(5, size * .06));
  if (sub) { const ss = Math.round(size * .34); g.font = `${ss}px ${FAM(th.sub_font || S.caption_font || "inter")}`; g.globalAlpha = sa; g.fillStyle = ink;
    g.fillText(sub, x, ry + ss * 1.4); }
  g.restore();
}
function drawScene(bi, t) {
  const b = BEATS[bi], bt = t - b.t;
  CURT = t; CURBEAT = b; CURBG = col(b.bg || BG);
  if (b._foot) {                                        // a real-footage beat: the clip plays under the canvas - only its screen overlays
    g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, CW, CH); CAM = { x: 540, y: camY0(b), zoom: 1 };
    { const vg = b.vignette; if (vg) vignetteOn(vg === true ? .45 : vg); }
    for (const p of b.items) if (isOverlay(p)) drawScreen(p, t);
    return;
  }
  g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = WIN ? (S.page || "#000") : CURBG; g.fillRect(0, 0, CW, CH); CY_BASE = camY0(b);
  if (S.paper && !WIN && S.paper.vignette) vignetteOn(S.paper.vignette);
  const cam = camAt(b, t), snap = bi > 0 && !b.smooth && !b.in ? .06 * (1 - eOut(cl(bt / .25))) : 0;
  let cx = cam.x, cy = cam.y, z = cam.zoom * (1 + snap);
  for (const s of b.shakes || []) { const u = t - s; if (u >= 0 && u < .35) { const a = 22 * (1 - u / .35); cx += Math.sin(u * 95) * a; cy += Math.cos(u * 81) * a; } }
  CAM = { x: cx, y: cy, zoom: z };
  let sw = KS, ox = CW / 2, oy = CH / 2;
  if (WIN) {                                            // world inside a rounded window: scale to its width, centre on the camera
    sw = KS * WIN.w / CW; ox = WIN.x + WIN.w / 2; oy = WIN.y + WIN.h / 2;
    g.save(); g.beginPath(); g.roundRect(WIN.x, WIN.y, WIN.w, WIN.h, WIN.r); g.clip(); g.fillStyle = CURBG; g.fillRect(WIN.x, WIN.y, WIN.w, WIN.h);
  }
  const Z = z * sw; g.setTransform(Z, 0, 0, Z, ox - cx * Z, oy - cy * Z);
  const G = b.ground === false ? 1400 : b.ground;
  const WB = b.wobble ?? S.wobble, unwob = WB ? wobbleOn(WB === true ? 3 : WB, Math.floor(t * 8)) : null;
  let post = null;
  const CHF = b.chapter && (b.chapter.layout || "full") === "full";   // a full chapter card: the theme stage only (no set, no items)
  const place = () => {
    if (CHF) return;
    const ps = PSETS[b.set];
    if (ps) { g.save(); post = ps(G, b, b.set_opts || {}) || null; g.restore(); return; }   // painted colour set (paints its own ground)
    if (b.set && SETS[b.set]) { g.save(); SETS[b.set](G, b); g.restore(); }
    const fl = b.floor ?? S.floor; if (fl === false) return;
    const FC = fl ? col(fl) : FLOOR;
    if (b.ground !== false) { g.fillStyle = FC; g.fillRect(-300 - XP, G, W + 600 + 2 * XP, 900); if (S.floor_line !== false) { stroke("ink", 12); g.beginPath(); g.moveTo(-300 - XP, G); g.lineTo(W + 300 + XP, G); g.stroke(); } }
    else if (b.set !== "phone" && S.floor_band !== false && !WIN) { g.fillStyle = FC; g.fillRect(-300 - XP, G, W + 600 + 2 * XP, 900); }   // same caption band every beat
  };
  if (S.theme === "night") {                            // the day sets, inverted + dimmed: line-art places at night, figures stay bright
    // the set is drawn ONCE into a layer, then the layer goes on with the filter: with g.filter set on the stage itself every stroke of
    // the line art became its own full-frame filter layer (~1.4 s of a ~1.5 s frame, CDP profile 2026-10-21). Same pixels (pointwise
    // colour filter), measured PSNR > 60 dB against the old way.
    const keep = INK; INK = DAYINK;
    const T0 = g.getTransform(), g0 = g; sl2.setTransform(1, 0, 0, 1, 0, 0); sl2.clearRect(0, 0, CW, CH); sl2.setTransform(T0);
    g = sl2; const uw2 = WB ? wobbleOn(WB === true ? 3 : WB, Math.floor(t * 8)) : null;   // the boil on the layer's strokes too
    try { place(); } finally { if (uw2) uw2(); g = g0; }
    INK = keep;
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.filter = `invert(1) hue-rotate(180deg) brightness(${S.set_dim ?? .55})`; g.drawImage(SETL, 0, 0); g.restore();
    if (b.ground !== false) { g.save(); stroke(S.floor_line || "rgba(160,190,255,.55)", 6); g.beginPath(); g.moveTo(-300 - XP, G); g.lineTo(W + 300 + XP, G); g.stroke(); g.restore(); }
  } else place();
  for (const id in FIGS) delete FIGS[id];
  const items = CHF ? [] : b.items;
  for (const p of items) if (p.type === "fig" && t >= p.t && t < p.until) {
    const st = figState(p, t);
    if (p.fade && t - p.t < .3 && p.in !== "draw" && p.in !== "none") st.pop = Math.max(.05, back(cl((t - p.t) / .3)));   // pops in with a squash
    FIGS[p.id] = { st, pts: figPoints(p, st), p };
  }
  for (const p of items) if (p.type === "ring" && p.style === "brush" && p.on) { p._half = "back"; drawItem(p, t); p._half = "front"; }   // brush ring: back half behind the figure
  for (const p of items) {
    if (isOverlay(p)) continue;                         // screen overlays (vd_props.js OVER): drawn below in frame px, never pushed by the camera
    if (p.type === "fig") { const q = FIGS[p.id]; if (q) drawFig(p, q.st, q.pts, (p.out ? cl((p.until - t) / .1) : 1) * (p.alpha ?? 1), p.in === "draw" ? cl((t - p.t) / (p.draw || .9)) : undefined); }
    else drawItem(p, t);
  }
  if (unwob) unwob();
  const tm = (b.set_opts || {}).time; if (tm && TINT[tm]) timeTint(tm);                 // dusk / night / warm light over the whole place
  if (post) { g.save(); post(); g.restore(); }                                         // lights after the tint (lantern / fire glows)
  g.setTransform(1, 0, 0, 1, 0, 0);
  for (const p of items) if (isOverlay(p)) drawScreen(p, t);
  if (b.chapter) chapterCard(b, t);
  if ((S.theme === "night" || S.glow) && (S.glow_amount ?? .5) > 0) {                // neon bloom: a blurred copy added on top
    bg2.setTransform(1, 0, 0, 1, 0, 0); bg2.clearRect(0, 0, CW, CH); bg2.filter = `blur(${S.glow_blur || 16}px)`; bg2.drawImage(g.canvas, 0, 0); bg2.filter = "none";
    g.save(); g.globalCompositeOperation = "lighter"; g.globalAlpha = S.glow_amount ?? .5; g.drawImage(BUF, 0, 0); g.restore();
  }
  applyGrade(gradeAt(b, t));
  { const vg = b.vignette ?? S.vignette; if (vg) vignetteOn(vg === true ? .45 : vg); }   // "vignette": .45 (scene or beat) = darkened corners over the picture
  textureOn(b.texture ?? S.texture); if (S.paper && S.paper.mottle) textureOn("mottle", S.paper.mottle * 18);
  if (WIN) { g.restore(); g.setTransform(1, 0, 0, 1, 0, 0);
    if (WIN.border !== false) { g.strokeStyle = WIN.border || "rgba(255,255,255,.18)"; g.lineWidth = 3; g.beginPath(); g.roundRect(WIN.x, WIN.y, WIN.w, WIN.h, WIN.r); g.stroke(); } }
}
function draw(t) {
  let bi = 0; while (bi < BEATS.length - 1 && t >= BEATS[bi + 1].t) bi++;
  const b = BEATS[bi], bt = t - b.t;
  drawScene(bi, t);
  if (b.in === "dissolve" && bi > 0 && bt < (b.in_dur || .4)) {                     // cross-dissolve from the previous beat's last frame
    if (!DBUF) { DBUF = document.createElement("canvas"); DBUF.width = CW; DBUF.height = CH; dctx = DBUF.getContext("2d"); }
    const g0 = g; g = dctx; try { drawScene(bi - 1, BEATS[bi - 1].until - .001); } finally { g = g0; }
    CURT = t; CURBEAT = b; CURBG = col(b.bg || BG);
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1 - eIO(cl(bt / (b.in_dur || .4))); g.drawImage(DBUF, 0, 0); g.restore();
  }
  if (b.whip && bi > 0 && bt < .22) {                   // whip smear: ghost copies along the move, fading out
    const u = 1 - bt / .22, d = (b.whip === "left" ? -1 : 1) * 140 * u;
    bg2.setTransform(1, 0, 0, 1, 0, 0); bg2.clearRect(0, 0, CW, CH); bg2.drawImage(cv, 0, 0);
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0); for (let j = 1; j <= 4; j++) { g.globalAlpha = .22 * u; g.drawImage(BUF, d * j, 0); } g.restore();
  }
  const nb = BEATS[bi + 1];                             // foreground wipe across the cut ("in": "wipe", "wipe": {"shape", "dir", "dur"})
  for (const [wb, c0] of [[nb, nb && nb.t], [b, b.t]]) if (wb && wb.in === "wipe" && (wb !== b || bi > 0)) {
    const o = wb.wipe || {}, d = o.dur || .6, u = (t - (c0 - d / 2)) / d; if (u >= 0 && u <= 1) wipeDraw(o, u);
  }
  header(t);
  if (S.footer) { const f = typeof S.footer === "string" ? { text: S.footer } : S.footer;
    rich(f.text, MID, f.y ?? (WIN ? WIN.y + WIN.h + 70 : CH - 140), f.size || 42, f.font === "serif" ? SERIF : "Inter, Arial, sans-serif", f.color ? col(f.color) : "#ffffff", col(f.hot || "red"), CW - 100); }
  captionsDraw(t);
}

try {                                                // embedded fonts (never wait more than 4 s for them)
  const L = [["Anton", window.FONT_B64], ...Object.entries(window.FONTS || {})].map(([n, b]) => new FontFace(n, `url(data:font/ttf;base64,${b})`, (window.FONT_DESC || {})[n] || {}).load().then(x => document.fonts.add(x)));   // FONT_DESC: weight ranges of variable fonts
  await Promise.race([Promise.all(L), new Promise(r => setTimeout(r, 4000))]);
} catch (e) {}
window.__timelines = window.__timelines || {};
const tl = gsap.timeline({ paused: true });
let T = -1;
const clock = { get t() { return T; }, set t(v) { if (v !== T) { T = v; draw(v + T_OFF); } } };
tl.fromTo(clock, { t: 0 }, { t: DUR, duration: DUR, ease: "none" }, 0);
draw(T_OFF);
window.__timelines["main"] = tl;
