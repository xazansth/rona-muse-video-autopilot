// ------------------------------------------------------------------ figure looks for the themes (included into engine.js at build time)
// Builds, outfits, hair, hats, hands, feet, cel / hatch shading, richer faces - all drawn on the same skeleton points every frame,
// so a costume follows every pose (walk, seiza, kneel, bow). Look keys (fig / cast card):
//  "build": std | classic | history | cozy | cave | journey | mascot, "head": diameter / h, "lw" / "ol": limb / outline width / h,
//  "hollow": true, "shadow": false | {"color"}, "hands": glove | dot | mitt | fist | bare, "feet": sandal | round | boot | tallboot | tick | bare,
//  "torso": "slim", "limbs": "tube", "fstyle": {eyes: solid | oval | dot | pupil | line, catch, freckles, blush, lids, bags, stubble,
//  wrinkles, scar, brows: always | thick | none, gap, scale, pupil_dot: true | colour (a dark pupil in a light oval eye)}, "ears": true, "hair": {kind: topknot | crop | bob | bald | bun | messy | tuft
//  | long, color}, "outfit" top "hoodie" (hood, strings c.trim, zip, pocket), "hat": {kind: hachimaki | headband | helmet | beanie | bone | bicorne | shako | hood, color}, "outfit": {top: kimono | tunic | collar_top | toga
//  | armor | tee | hide | robe, bottom: hakama | wrap | skirt | segmented | shorts | hide | robe, sleeve: wide | short | long | none,
//  pattern: stripes | spots, crest: true, c: {top, bottom, trim, belt, collar, sleeve, spots}}, "carry": [{kind: katana | backpack | teeth}],
//  "shade": cel | hatch, "head_shape": "egg".
const VA = (a, b) => [a[0] + b[0], a[1] + b[1]], VS = (a, b) => [a[0] - b[0], a[1] - b[1]], VM = (a, k) => [a[0] * k, a[1] * k];
const VL = a => Math.hypot(a[0], a[1]), VN = a => { const l = Math.hypot(a[0], a[1]) || 1; return [a[0] / l, a[1] / l]; };
const VP = a => [-a[1], a[0]], VX = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k)];
function hull(P0) {                                   // convex hull (monotone chain) - garments that stay closed in every pose
  const p = P0.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]); if (p.length < 3) return p;
  const cr = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]), lo = [], up = [];
  for (const q of p) { while (lo.length >= 2 && cr(lo[lo.length - 2], lo[lo.length - 1], q) <= 0) lo.pop(); lo.push(q); }
  for (let i = p.length - 1; i >= 0; i--) { const q = p[i]; while (up.length >= 2 && cr(up[up.length - 2], up[up.length - 1], q) <= 0) up.pop(); up.push(q); }
  up.pop(); lo.pop(); return lo.concat(up);
}
function polyPath(P0, rad) {                          // closed path with rounded corners
  g.beginPath(); const n = P0.length; if (!n) return;
  if (!rad) { g.moveTo(...P0[0]); for (let i = 1; i < n; i++) g.lineTo(...P0[i]); g.closePath(); return; }
  for (let i = 0; i < n; i++) {
    const a = P0[(i - 1 + n) % n], b = P0[i], c = P0[(i + 1) % n], ab = VS(a, b), cb = VS(c, b), la = VL(ab) || 1, lc = VL(cb) || 1;
    const p1 = VA(b, VM(ab, Math.min(rad, la / 2) / la)), p2 = VA(b, VM(cb, Math.min(rad, lc / 2) / lc));
    if (i === 0) g.moveTo(...p1); else g.lineTo(...p1); g.quadraticCurveTo(b[0], b[1], p2[0], p2[1]);
  }
  g.closePath();
}
function bboxOf(P0) { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; for (const [x, y] of P0) { x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y); } return [x0, y0, x1, y1]; }
const seedOf = s => { let h = 7; for (const ch of String(s || "a")) h = (h * 31 + ch.charCodeAt(0)) % 9973; return h; };
const lumC = c => { const a = hexA(c); return (a[0] * .3 + a[1] * .59 + a[2] * .11) / 255; };

// one garment piece: fill + shading + outline; "path" is a function that builds the path (called again to clip)
function garment(pathFn, P0, c, f, pts, o = {}) {
  const ol = pts.ol;
  pathFn(); g.fillStyle = col(c); g.fill();
  const sh = o.shade ?? f.shade;
  if (sh || o.pattern) {
    g.save(); pathFn(); g.clip();
    if (o.pattern) o.pattern();
    const [x0, y0, x1, y1] = bboxOf(P0), w = x1 - x0;
    if (sh === "cel") { g.fillStyle = shade(c, -.27); if (LIGHT > 0) g.fillRect(x0 - 5, y0 - 5, w * .34 + 5, y1 - y0 + 10); else g.fillRect(x1 - w * .34, y0 - 5, w * .34 + 5, y1 - y0 + 10); }
    else if (sh === "hatch") { hatchRect(LIGHT > 0 ? x0 : x1 - w * .3, y0, w * .3, y1 - y0, pts); }
    g.restore();
  }
  pathFn(); g.strokeStyle = col(f.color); g.lineWidth = ol; g.lineJoin = "round"; g.stroke();
}
function hatchRect(x, y, w, h2, pts) {                // pale diagonal hatching, kept inside its band (the shadow side only)
  g.save(); g.beginPath(); g.rect(x, y, w, h2); g.clip();
  g.strokeStyle = "#cdd3d6"; g.lineWidth = Math.max(1.4, pts.lw * .2); g.beginPath();
  const step = Math.max(6, pts.r * .13);
  for (let k = -h2; k < w + h2; k += step) { g.moveTo(x + k, y + h2); g.lineTo(x + k + h2 * .55, y); }
  g.stroke(); g.restore();
}

// ---- the body frame (spine axes) used by every garment
function frameOf(f, st, pts) {
  const u = VN(VS(pts.neck, pts.hip)), n = VP(u), h = f.h, fc = st.face;
  const shoT = VX(pts.neck, pts.sho, .35);          // the shoulder line of a garment (a bit under the neck)
  return { u, n, h, fc, shoT, fwd: VM(n, fc * (n[0] >= 0 ? 1 : -1)) };
}
const TOPS = { kimono: [.1, .098], tunic: [.084, .086], tee: [.078, .084], hide: [.074, .078], collar_top: [.07, .068], toga: [.09, .094],
  armor: [.086, .084], robe: [.106, .104], coat: [.098, .09], hoodie: [.094, .09] };     // [shoulder half width, waist half width] / h (kimono / robe: about the head's width)
const BOTS = { hakama: [.86, .078, .088], wrap: [.8, .06, .072], skirt: [.95, .058, .07], segmented: [.38, .07, .075], shorts: [.3, .05, .07],
  hide: [.42, .07, .074], robe: [.9, .066, .085], greatcoat: [.5, .085, .092] };     // [hem fraction of the leg, hem half width, waist half width] (/ h)
const SLEEVES = { hoodie: "long", coat: "long", kimono: "wide", robe: "long", tunic: "short", tee: "short", toga: "none", armor: "short", hide: "none", collar_top: "none" };

function legAt(pts, which, k) {                      // point at fraction k along a leg (hip -> knee -> foot) + its direction
  const kn = pts["kn" + which], ft = pts["ft" + which], L = pts.L, tot = L.th + L.sh, d = k * tot;
  if (d <= L.th) return [VX(pts.hip, kn, d / L.th), VN(VS(kn, pts.hip))];
  return [VX(kn, ft, (d - L.th) / L.sh), VN(VS(ft, kn))];
}
function bottomPoly(f, st, pts, kind) {
  const B = BOTS[kind] || BOTS.skirt, F = frameOf(f, st, pts), h = f.h, P0 = [];
  const ww = B[2] * h, hw = B[1] * h;
  const waist = VA(pts.hip, VM(F.u, .02 * h));
  P0.push(VA(waist, VM(F.n, ww)), VA(waist, VM(F.n, -ww)));
  for (const w of ["F", "B"]) {
    for (const k of [B[0] * .5, B[0]]) {
      if (k * (pts.L.th + pts.L.sh) > pts.L.th + 2 && k === B[0] * .5) continue;
      const [q, d] = legAt(pts, w, k), nn = VP(d); P0.push(VA(q, VM(nn, hw)), VA(q, VM(nn, -hw)));
    }
    if (B[0] * (pts.L.th + pts.L.sh) > pts.L.th) { const kn = pts["kn" + w], d = VN(VS(kn, pts.hip)), nn = VP(d); P0.push(VA(kn, VM(nn, hw * .95)), VA(kn, VM(nn, -hw * .95))); }
  }
  return hull(P0);
}
function topPoly(f, st, pts, kind) {
  const T = TOPS[kind] || TOPS.tunic, F = frameOf(f, st, pts), h = f.h, sw = T[0] * h, ww = T[1] * h;
  const nk = VA(pts.neck, VM(F.u, -.004 * h)), wa = VA(pts.hip, VM(F.u, kind === "tee" || kind === "collar_top" ? .01 * h : kind === "coat" ? -.04 * h : kind === "hoodie" ? -.025 * h : -.01 * h));
  if (kind === "hide") {                              // one strap over the back shoulder: the top edge runs diagonally to the front armpit
    const back = -F.fc * (F.n[0] >= 0 ? 1 : -1);
    return [VA(F.shoT, VM(F.n, back * sw)), VA(VA(F.shoT, VM(F.n, back * sw * .2)), VM(F.u, .005 * h)),
      VA(VX(pts.neck, pts.hip, .38), VM(F.n, -back * sw * 1.02)), VA(wa, VM(F.n, -back * ww)), VA(wa, VM(F.n, back * ww))];
  }
  return [VA(nk, VM(F.n, sw * .45)), VA(F.shoT, VM(F.n, sw)), VA(wa, VM(F.n, ww)), VA(wa, VM(F.n, -ww)), VA(F.shoT, VM(F.n, -sw)), VA(nk, VM(F.n, -sw * .45))];
}
function sleevePoly(f, pts, which, kind) {
  const h = f.h, sho = pts.sho, el = pts["el" + which], ha = pts["ha" + which], d = VN(VS(el, sho)), nn = VP(d);
  if (kind === "wide") {
    const e2 = VX(el, ha, .18);
    return hull([VA(sho, VM(nn, .042 * h)), VA(sho, VM(nn, -.042 * h)), VA(e2, VM(nn, .068 * h)), VA(e2, VM(nn, -.068 * h)), VA(e2, [0, .075 * h]), VA(el, [0, .09 * h])]);
  }
  const end = kind === "long" ? VX(el, ha, .8) : VX(sho, el, .55), w1 = kind === "long" ? .04 : .038;
  const pp = [VA(sho, VM(nn, .044 * h)), VA(sho, VM(nn, -.044 * h)), VA(end, VM(nn, w1 * h)), VA(end, VM(nn, -w1 * h))];
  if (kind === "long") { const d2 = VN(VS(ha, el)), n2 = VP(d2); pp.push(VA(el, VM(n2, .045 * h)), VA(el, VM(n2, -.045 * h))); }
  return hull(pp);
}

// ---- hands + feet
function handVD(f, st, pts, which) {
  const kind = f.hands, h = f.h * (f.hand_k || 1), ha = pts["ha" + which], el = pts["el" + which], d = VN(VS(ha, el)), nn = VP(d), ol = pts.ol, ink = col(f.color);
  g.lineWidth = Math.max(1.4, ol * 1.05); g.strokeStyle = ink;
  if (kind === "dot") { g.fillStyle = ink; g.beginPath(); g.arc(ha[0], ha[1], .024 * h, 0, TAU); g.fill(); return; }
  if (kind === "mitt") { g.fillStyle = ink; g.beginPath(); g.ellipse(ha[0] + d[0] * .01 * h, ha[1] + d[1] * .01 * h, .022 * h, .017 * h, Math.atan2(d[1], d[0]), 0, TAU); g.fill(); return; }
  if (kind === "fist") { g.fillStyle = PAPER; g.beginPath(); g.arc(ha[0], ha[1], .027 * h, 0, TAU); g.fill(); g.stroke(); return; }
  const skin = kind === "bare" ? col(f.fill || PAPER) : PAPER, c0 = VA(ha, VM(d, .014 * h)), a = Math.atan2(d[1], d[0]);
  g.fillStyle = skin;
  g.save(); g.translate(...c0); g.rotate(a);
  const s = .03 * h;                                   // white cartoon glove: palm + three finger bumps + thumb
  g.beginPath(); g.ellipse(0, 0, s * 1.05, s * .92, 0, 0, TAU); g.fill(); g.stroke();
  for (const [fx, fy] of [[.95, -.42], [1.12, 0], [.95, .42]]) { g.beginPath(); g.ellipse(fx * s, fy * s, s * .36, s * .27, 0, 0, TAU); g.fill(); g.stroke(); }
  g.beginPath(); g.ellipse(s * .1, -s * .95 * (st.face || 1), s * .32, s * .24, -.6, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); g.ellipse(0, 0, s * 1.0, s * .86, 0, 0, TAU); g.fill();
  if (kind !== "bare") { g.lineWidth = Math.max(1.6, ol * 1.3); g.beginPath(); g.moveTo(-s * .95, -s * .5); g.lineTo(-s * .95, s * .5); g.stroke(); }
  g.restore();
}
function footVD(f, st, pts, which) {
  const kind = f.feet, h = f.h, ft = pts["ft" + which], kn = pts["kn" + which], s = VN(VS(ft, kn)), fc = st.face, ink = col(f.color), ol = pts.ol;
  let dir = Math.abs(s[1]) < .55 ? s : VN([s[1] * fc, -s[0] * fc]);     // foot along the floor in front of the shin (seated: along the shin)
  if (Math.abs(s[1]) >= .55 && dir[1] < -.2) dir = VN([dir[0], 0]);
  if (kind === "tallboot") { g.lineCap = "round"; g.strokeStyle = "#151515"; g.lineWidth = Math.max(pts.lw * 2.1, .022 * h); g.beginPath();   // riding boot: a black shaft up the shin
    g.moveTo(...ft); g.lineTo(...VX(ft, kn, .5)); g.stroke(); g.strokeStyle = "#3a3a3a"; g.lineWidth = Math.max(1.5, ol * .8); g.beginPath();
    const tp = VX(ft, kn, .5), nn = VP(VN(VS(kn, ft))); g.moveTo(...VA(tp, VM(nn, .012 * h))); g.lineTo(...VA(tp, VM(nn, -.012 * h))); g.stroke(); }
  const a = Math.atan2(dir[1], dir[0]); g.save(); g.translate(...ft); g.rotate(a); g.lineWidth = Math.max(1.4, ol); g.strokeStyle = ink;
  if (kind === "round") { g.fillStyle = f.shoe ? col(f.shoe) : ink; g.beginPath(); g.ellipse(.026 * h, -.004 * h, .044 * h, .019 * h, 0, 0, TAU); g.fill(); if (f.shoe) g.stroke(); }   // "shoe": colour of round shoes
  else if (kind === "tick") { g.lineWidth = pts.lw; g.lineCap = "round"; g.beginPath(); g.moveTo(0, 0); g.lineTo(.055 * h, 0); g.stroke(); }
  else if (kind === "boot" || kind === "tallboot") { g.fillStyle = "#151515"; g.beginPath(); g.roundRect(-.03 * h, -.055 * h, .12 * h, .07 * h, .02 * h); g.fill();
    g.fillStyle = "#2c2c2c"; g.fillRect(-.03 * h, .006 * h, .12 * h, .012 * h); }
  else if (kind === "sandal") {
    g.fillStyle = "#d8c49a"; g.beginPath(); g.roundRect(-.035 * h, .004 * h, .125 * h, .016 * h, .008 * h); g.fill(); g.stroke();
    g.fillStyle = PAPER; g.beginPath(); g.moveTo(-.03 * h, .005 * h); g.lineTo(-.03 * h, -.03 * h); g.quadraticCurveTo(.0, -.04 * h, .04 * h, -.022 * h);
    g.quadraticCurveTo(.085 * h, -.015 * h, .085 * h, .004 * h); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = "#5a3d2e"; g.lineWidth = Math.max(1.4, ol * .9); g.beginPath(); g.moveTo(.035 * h, -.022 * h); g.lineTo(.05 * h, .004 * h); g.stroke();
  } else if (kind === "bare") {
    g.fillStyle = col(f.fill || PAPER); g.beginPath(); g.moveTo(-.025 * h, 0); g.lineTo(-.025 * h, -.03 * h); g.quadraticCurveTo(.02 * h, -.032 * h, .065 * h, -.012 * h);
    for (let i = 0; i < 3; i++) g.arc(.07 * h - i * .016 * h, -.004 * h, .009 * h, -Math.PI / 2, Math.PI / 2);
    g.lineTo(-.025 * h, .004 * h); g.closePath(); g.fill(); g.stroke();
  }
  g.restore();
}

// ---- hair + hats
function hairBack(f, st, pts) {
  const H = typeof f.hair === "object" ? f.hair : null; if (!H) return;
  const [hx, hy] = pts.head, r = pts.r, c = col(H.color || "#16130f");
  if (H.kind === "bob" || H.kind === "long") {
    const bot = H.kind === "long" ? r * 1.25 : r * .58;
    g.fillStyle = c; g.beginPath(); g.arc(hx, hy - r * .02, r * 1.12, Math.PI, 0); g.lineTo(hx + r * 1.12, hy + bot - r * .2);
    g.quadraticCurveTo(hx + r * 1.12, hy + bot, hx + r * .9, hy + bot); g.lineTo(hx - r * .9, hy + bot); g.quadraticCurveTo(hx - r * 1.12, hy + bot, hx - r * 1.12, hy + bot - r * .2);
    g.closePath(); g.fill(); g.strokeStyle = col(f.color); g.lineWidth = pts.ol; g.stroke();
  }
  if (H.kind === "bun") { g.fillStyle = c; g.beginPath(); g.arc(hx - st.face * r * .85, hy - r * .55, r * .3, 0, TAU); g.fill(); g.strokeStyle = col(f.color); g.lineWidth = pts.ol; g.stroke(); }
}
function headClip(pts, f) { const [hx, hy] = pts.head, r = pts.r; g.beginPath(); g.ellipse(hx, hy, r, r * (f.head_shape === "egg" ? 1.06 : 1), 0, 0, TAU); }
function hairFront(f, st, pts) {
  const H = f.hair; if (!H) return;
  const [hx, hy] = pts.head, r = pts.r, fc = st.face, ink = col(f.color), ol = pts.ol;
  if (H === true) { g.fillStyle = INK; for (let i = -2; i <= 2; i++) { g.beginPath(); g.arc(hx + i * r * .3, hy - r * .92, r * .2, 0, TAU); g.fill(); } return; }
  const c = col(H.color || "#16130f"), kind = H.kind || "crop";
  g.strokeStyle = ink; g.lineWidth = ol;
  const cap = (yFront, yBack) => {                    // hair over the top of the head down to a hairline (clipped to the head)
    g.save(); headClip(pts, f); g.clip(); g.fillStyle = c; g.beginPath();
    g.moveTo(hx - r * 1.2, hy - r * 1.3); g.lineTo(hx + r * 1.2, hy - r * 1.3);
    g.lineTo(hx + r * 1.2, hy + (fc > 0 ? yFront : yBack) * r); g.quadraticCurveTo(hx, hy + Math.min(yFront, yBack) * r - r * .12, hx - r * 1.2, hy + (fc > 0 ? yBack : yFront) * r);
    g.closePath(); g.fill(); g.restore();
    g.beginPath(); g.ellipse(hx, hy, r, r * (f.head_shape === "egg" ? 1.06 : 1), 0, Math.PI * 1.02, Math.PI * 1.98); g.stroke();
  };
  if (kind === "topknot") {
    cap(-.42, -.18);
    g.fillStyle = c; g.beginPath(); g.ellipse(hx - fc * r * .08, hy - r * 1.1, r * .2, r * .17, 0, 0, TAU); g.fill(); g.stroke();
    g.beginPath(); g.ellipse(hx - fc * r * .02, hy - r * .98, r * .11, r * .07, 0, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = ol * .9; g.beginPath(); g.arc(hx - fc * r * .1, hy - r * 1.12, r * .1, Math.PI * 1.1, Math.PI * 1.6); g.stroke();
  } else if (kind === "crop") {
    cap(-.38, -.05);
    g.strokeStyle = shade(c, .35); g.lineWidth = ol; g.beginPath(); g.moveTo(hx + fc * r * .25, hy - r * .98); g.lineTo(hx + fc * r * .1, hy - r * .55); g.stroke();
  } else if (kind === "bob" || kind === "long") {
    g.save(); headClip(pts, f); g.clip(); g.fillStyle = c; g.fillRect(hx - r * 1.2, hy - r * 1.3, r * 2.4, r * .98); g.restore();
    g.beginPath(); g.ellipse(hx, hy, r, r, 0, Math.PI * 1.08, Math.PI * 1.92); g.stroke();
    g.beginPath(); g.moveTo(hx - r * .93, hy - r * .32); g.lineTo(hx + r * .93, hy - r * .32); g.stroke();
  } else if (kind === "bun") { cap(-.45, -.2); }
  else if (kind === "messy" || kind === "tuft") {
    const sd = seedOf(f.id), n = kind === "tuft" ? 5 : 15, P0 = [];
    if (kind === "messy") {
      for (let i = 0; i <= n; i++) { const a = Math.PI * (1.0 + i / n), q = rnd(sd + i), rr2 = r * (i % 2 ? 1.08 + .1 * q : 1.28 + .2 * q);
        P0.push([hx + Math.cos(a) * rr2 + (rnd(sd * 3 + i) - .5) * r * .12, hy + Math.sin(a) * rr2 - r * .05]); }
      P0.push([hx + r * .95, hy - r * .1]);
      for (let i = 6; i >= 0; i--) { const a = Math.PI * (1.08 + .84 * i / 6); P0.push([hx + Math.cos(a) * r * .78 + (rnd(sd + 40 + i) - .5) * r * .1, hy + Math.sin(a) * r * .55 - r * .22]); }
      P0.push([hx - r * .95, hy - r * .1]);
      g.fillStyle = c; polyPath(P0, 0); g.fill(); g.lineWidth = ol * .8; g.stroke();
      g.lineWidth = Math.max(1.2, ol * .55); g.beginPath();
      for (let i = 0; i < 6; i++) { const x0 = hx + (rnd(sd + 70 + i) - .5) * r * 1.3, y0 = hy - r * .45; g.moveTo(x0, y0); g.quadraticCurveTo(x0 + r * .08, y0 + r * .14, x0 + (rnd(sd + 90 + i) - .5) * r * .3, y0 + r * .28); }
      g.strokeStyle = c; g.stroke();
    } else {
      g.fillStyle = c; g.beginPath(); for (let i = 0; i < 3; i++) { const x0 = hx + (i - 1) * r * .18; g.moveTo(x0 - r * .1, hy - r * .95); g.lineTo(x0 + (i - 1) * r * .12, hy - r * 1.32); g.lineTo(x0 + r * .1, hy - r * .95); }
      g.fill(); g.stroke();
    }
  }
}
function hatVD(f, st, pts) {
  const H = f.hat; if (!H) return;
  const [hx, hy] = pts.head, r = pts.r, fc = st.face, ink = col(f.color), ol = pts.ol, kind = H.kind || H;
  const c = col(H.color || (kind === "helmet" ? "#c9a24a" : kind === "headband" ? "#518d95" : "#ffffff"));
  g.strokeStyle = ink; g.lineWidth = ol; g.lineJoin = "round";
  if (hatPersia(f, st, pts, H, kind)) return;
  if (hatEra2(f, st, pts, H, kind)) return;
  if (kind === "hood") {                              // a dark cloak hood around the face (a reaper): the face shows through an oval opening
    g.fillStyle = col(H.color || "#16151a"); g.beginPath(); g.moveTo(hx - r * 1.32, hy + r * 1.35); g.quadraticCurveTo(hx - r * 1.45, hy - r * 1.2, hx - fc * r * .1, hy - r * 1.42);
    g.quadraticCurveTo(hx + r * 1.45, hy - r * 1.25, hx + r * 1.32, hy + r * 1.35); g.closePath();
    g.moveTo(hx + fc * r * .12 + r * .78, hy + r * .08); g.ellipse(hx + fc * r * .12, hy + r * .08, r * .78, r * .9, 0, 0, TAU); g.fill("evenodd"); g.stroke(); return; }
  if (kind === "bicorne") {                           // a big black two-cornered hat worn sideways + a cockade (Napoleonic campaign look)
    const by = hy - r * .45, w = r * 1.45; g.fillStyle = col(H.color || "#151515");
    g.beginPath(); g.moveTo(hx - w, by + r * .12); g.quadraticCurveTo(hx - w * .7, by - r * 1.25, hx + fc * r * .05, by - r * 1.05);
    g.quadraticCurveTo(hx + w * .75, by - r * 1.2, hx + w, by + r * .12); g.quadraticCurveTo(hx, by - r * .22, hx - w, by + r * .12); g.closePath(); g.fill(); g.stroke();
    if (H.trim) { g.strokeStyle = col(H.trim); g.lineWidth = ol * 1.4; g.stroke(); g.strokeStyle = ink; g.lineWidth = ol; }
    if (H.cockade !== false) { const cx = hx + fc * r * .2, cy = by - r * .6;
      for (const [rr2, cc] of [[.26, "#c0262b"], [.18, "#f4efe4"], [.1, "#23407a"]]) { g.fillStyle = cc; g.beginPath(); g.arc(cx, cy, r * rr2, 0, TAU); g.fill(); } g.beginPath(); g.arc(cx, cy, r * .26, 0, TAU); g.stroke(); }
    return;
  }
  if (kind === "shako") {                             // a tall cylinder hat with a peak, a plate and a plume (infantry)
    const top = hy - r * 2.0, bot = hy - r * .45; g.fillStyle = col(H.color || "#151515");
    g.beginPath(); g.moveTo(hx - r * .78, bot); g.lineTo(hx - r * .7, top); g.lineTo(hx + r * .7, top); g.lineTo(hx + r * .78, bot); g.closePath(); g.fill(); g.stroke();
    g.beginPath(); g.ellipse(hx + fc * r * .45, bot + r * .02, r * .5, r * .1, 0, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = col(H.trim || "#c9a24a"); g.beginPath(); g.arc(hx + fc * r * .1, (top + bot) / 2 + r * .1, r * .2, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = col(H.plume || "#c0262b"); g.beginPath(); g.ellipse(hx - fc * r * .05, top - r * .45, r * .14, r * .5, 0, 0, TAU); g.fill(); g.stroke();
    return;
  }
  if (kind === "hachimaki" || kind === "headband") {
    const y0 = hy - r * .62, y1 = hy - r * .4;
    g.save(); headClip(pts, f); g.clip(); g.fillStyle = c; g.beginPath(); g.moveTo(hx - r * 1.1, y0 + r * .04); g.lineTo(hx + r * 1.1, y0 - r * .02); g.lineTo(hx + r * 1.1, y1 - r * .02); g.lineTo(hx - r * 1.1, y1 + r * .04); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(hx - r * 1.1, y0 + r * .04); g.lineTo(hx + r * 1.1, y0 - r * .02); g.moveTo(hx - r * 1.1, y1 + r * .04); g.lineTo(hx + r * 1.1, y1 - r * .02); g.stroke(); g.restore();
    if (kind === "hachimaki") {                       // two tails flying at the back of the head
      const bx = hx - fc * r * .96, by = (y0 + y1) / 2, sw = Math.sin(st.t * 3.1) * r * .06;
      g.fillStyle = c;
      for (const [dx, dy] of [[-.55, -.12], [-.48, .16]]) {
        g.beginPath(); g.moveTo(bx, by - r * .07); g.quadraticCurveTo(bx + fc * dx * r * .6, by + dy * r + sw, bx + fc * dx * r, by + dy * r * 1.6 + sw);
        g.lineTo(bx + fc * dx * r * .95, by + dy * r * 1.6 + r * .12 + sw); g.quadraticCurveTo(bx + fc * dx * r * .5, by + dy * r + r * .1, bx, by + r * .07); g.closePath(); g.fill(); g.stroke();
      }
      g.beginPath(); g.arc(bx, by, r * .08, 0, TAU); g.fill(); g.stroke();
    }
  } else if (kind === "beanie") {
    const rib = col(H.rib || shade(c, -.18));
    g.fillStyle = c; g.beginPath(); g.ellipse(hx, hy - r * .38, r * 1.03, r * .86, 0, Math.PI, 0); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = rib; g.lineWidth = Math.max(1.2, ol * .7);
    for (let i = -2; i <= 2; i++) { g.beginPath(); g.moveTo(hx + i * r * .32, hy - r * .42); g.quadraticCurveTo(hx + i * r * .26, hy - r * .9, hx + i * r * .12, hy - r * 1.18); g.stroke(); }
    g.fillStyle = shade(c, -.06); g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.roundRect(hx - r * 1.08, hy - r * .5, r * 2.16, r * .3, r * .1); g.fill(); g.stroke();
    g.strokeStyle = rib; g.lineWidth = Math.max(1.2, ol * .7); g.beginPath();
    for (let i = -8; i <= 8; i++) { g.moveTo(hx + i * r * .12, hy - r * .46); g.lineTo(hx + i * r * .12, hy - r * .24); } g.stroke();
    g.fillStyle = c; g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.ellipse(hx, hy - r * 1.24, r * .13, r * .08, 0, 0, TAU); g.fill(); g.stroke();
  } else if (kind === "helmet") {
    g.fillStyle = c; g.beginPath(); g.arc(hx, hy - r * .12, r * 1.06, Math.PI * 1.02, Math.PI * 1.98); g.lineTo(hx + r * 1.08, hy - r * .22); g.lineTo(hx - r * 1.08, hy - r * .22); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = shade(c, -.2); g.beginPath(); g.moveTo(hx - fc * r * 1.0, hy - r * .25); g.lineTo(hx - fc * r * .78, hy + r * .45); g.lineTo(hx - fc * r * .5, hy + r * .4); g.lineTo(hx - fc * r * .55, hy - r * .25); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = "rgba(255,255,255,.45)"; g.beginPath(); g.ellipse(hx + LIGHT * r * .45, hy - r * .75, r * .2, r * .08, -.5, 0, TAU); g.fill();
    const cc = col(H.crest || "#a3262a"); g.fillStyle = cc; g.beginPath(); g.moveTo(hx - r * .9, hy - r * 1.0); g.quadraticCurveTo(hx - r * .3, hy - r * 1.75, hx + r * .85, hy - r * 1.25);
    g.quadraticCurveTo(hx + r * .2, hy - r * 1.32, hx - r * .9, hy - r * 1.0); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = shade(cc, -.35); g.lineWidth = Math.max(1, ol * .6); g.beginPath();
    for (let i = 0; i < 7; i++) { const x0 = hx - r * .7 + i * r * .22; g.moveTo(x0, hy - r * 1.08 - Math.sin(i / 6 * Math.PI) * r * .1); g.lineTo(x0 + r * .1, hy - r * 1.32 - Math.sin(i / 6 * Math.PI) * r * .3); } g.stroke();
  } else if (kind === "bone") {
    const by = hy - r * 1.22; g.fillStyle = "#f3ead8"; g.beginPath(); g.roundRect(hx - r * .55, by - r * .07, r * 1.1, r * .14, r * .06); g.fill(); g.stroke();
    for (const s of [-1, 1]) for (const d of [-1, 1]) { g.beginPath(); g.arc(hx + s * r * .58, by + d * r * .08, r * .11, 0, TAU); g.fill(); g.stroke(); }
    g.fillStyle = col((f.hair && f.hair.color) || "#16130f"); g.beginPath(); g.moveTo(hx - r * .12, hy - r * .96); g.lineTo(hx, by + r * .02); g.lineTo(hx + r * .12, hy - r * .96); g.closePath(); g.fill();
  }
}

// ---- faces (richer): eyes solid / oval / dot / pupil / line, lids, bags, freckles, blush, stubble, wrinkles, scar
function faceVD(f, st, pts, ink) {
  const F = f.fstyle || {}, [hx, hy] = pts.head, r = pts.r * (F.scale || 1), R0 = pts.r, fc = st.face, m = st.pose.mood;
  if (F === "line" || F.eyes === "line") return faceLine(f, st, pts, ink);
  const eyes = F.eyes || "oval", lw = Math.max(1.6, pts.ol * (F.brows === "thick" ? 2.2 : 1.25));
  const ex = hx + fc * R0 * (F.shift ?? (eyes === "pupil" ? .12 : .16)), ey = hy + R0 * (F.y ?? -.06), sp = R0 * (F.gap ? F.gap : eyes === "pupil" ? .3 : eyes === "solid" ? .26 : eyes === "tall" ? .42 : .3);
  const seed = (f.id || "a").charCodeAt(0) * .37, blink = !["x", "o", "happy", "content", "cry", "wink"].includes(m) && ((st.t + seed) % 3.4) < .11;
  const line = (a, b) => { g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); };
  g.strokeStyle = ink; g.fillStyle = ink; g.lineWidth = lw; g.lineCap = "round";
  if (F.blush || m === "happy" || m === "smug" || m === "content") { g.fillStyle = "rgba(240,120,130,.28)";
    for (const o of [-1, 1]) { g.beginPath(); g.ellipse(ex + o * R0 * .5, ey + R0 * .32, R0 * .15, R0 * .08, 0, 0, TAU); g.fill(); } g.fillStyle = ink; }
  if (F.freckles) { g.fillStyle = shade(ink, .2); for (const o of [-1, 1]) for (let i = 0; i < 3; i++) { g.beginPath(); g.arc(ex + o * R0 * (.42 + (i % 2) * .08) + i * R0 * .04, ey + R0 * (.22 + (i === 1 ? .07 : 0)), R0 * .022, 0, TAU); g.fill(); } g.fillStyle = ink; }
  if (F.stubble) { g.fillStyle = alphaC(ink, .55); const sd = seedOf(f.id);
    for (let i = 0; i < 38; i++) { const a = Math.PI * (.12 + .76 * rnd(sd + i)), q = .55 + .4 * rnd(sd + 50 + i); g.beginPath(); g.arc(hx + Math.cos(a) * R0 * q * .95, hy + Math.sin(a) * R0 * q * .9, R0 * .018, 0, TAU); g.fill(); } g.fillStyle = ink; }
  if (F.wrinkles) { g.lineWidth = lw * .55; for (let i = 0; i < 2; i++) { g.beginPath(); g.moveTo(ex - R0 * .3, hy - R0 * (.55 + i * .1)); g.quadraticCurveTo(ex, hy - R0 * (.6 + i * .1), ex + R0 * .3, hy - R0 * (.55 + i * .1)); g.stroke(); } g.lineWidth = lw; }
  if (F.scar) { g.lineWidth = lw * .7; line([ex - fc * R0 * .55, ey + R0 * .05], [ex - fc * R0 * .35, ey + R0 * .4]); g.lineWidth = lw; }
  // eyes
  const shut = (x, y, w2) => { g.beginPath(); g.arc(x, y + w2 * .3, w2, Math.PI * 1.15, Math.PI * 1.85); g.stroke(); };
  for (const o of [-1, 1]) {
    const x = ex + o * sp, y = ey;
    if (m === "x") { const d = r * .1; line([x - d, y - d], [x + d, y + d]); line([x + d, y - d], [x - d, y + d]); continue; }
    if (m === "cry") { const d = r * .1, s2 = o * fc; g.beginPath(); g.moveTo(x - s2 * d, y - d); g.lineTo(x + s2 * d, y); g.lineTo(x - s2 * d, y + d); g.stroke(); continue; }
    if (m === "happy" || m === "content" || (m === "wink" && o === fc)) { shut(x, y, r * .12); continue; }
    if (blink) { line([x - r * .09, y], [x + r * .09, y]); continue; }
    if (eyes === "tall") {                         // big tall black arches with a flat lid line under them (the "storytime" look)
      const ew = R0 * (F.size || .2) * (m === "o" ? 1.1 : 1), eh = R0 * (F.tall || .85) * (m === "angry" ? .7 : m === "tired" ? .45 : 1), bot = y + R0 * .36;
      g.beginPath(); g.moveTo(x - ew, bot); g.lineTo(x - ew, bot - eh + ew); g.arc(x, bot - eh + ew, ew, Math.PI, 0); g.lineTo(x + ew, bot); g.closePath(); g.fill();
      if (m === "angry") { g.save(); g.fillStyle = col(f.fill || PAPER); g.beginPath(); const s2 = o * fc; g.moveTo(x - ew * 1.3, bot - eh - 2); g.lineTo(x + ew * 1.3, bot - eh - 2); g.lineTo(x + ew * 1.3, bot - eh + ew * (s2 > 0 ? 1.1 : .2)); g.lineTo(x - ew * 1.3, bot - eh + ew * (s2 > 0 ? .2 : 1.1)); g.closePath(); g.fill(); g.restore(); }
      line([x - ew * 1.12, bot], [x + ew * 1.12, bot]); continue;
    }
    if (eyes === "pupil") {
      const er = r * (F.size ? F.size / .3 * .24 : .24) * (m === "o" ? 1.15 : 1), lk = F.look || [fc, 0];
      g.fillStyle = PAPER; g.beginPath(); g.arc(x, y, er, 0, TAU); g.fill(); g.lineWidth = lw * .8; g.stroke();
      g.fillStyle = ink; g.beginPath(); g.arc(x + lk[0] * er * .45, y + lk[1] * er * .4 + er * .1, er * .38, 0, TAU); g.fill();
      const lid = m === "o" ? 0 : F.lids ?? 0;
      if (lid > 0) { g.save(); g.beginPath(); g.arc(x, y, er + lw * .3, 0, TAU); g.clip(); g.fillStyle = col(f.fill || PAPER); g.fillRect(x - er * 1.2, y - er * 1.2, er * 2.4, er * 2.4 * lid);
        g.restore(); g.lineWidth = lw * 1.1; g.beginPath(); g.moveTo(x - er * 1.05, y - er + er * 2 * lid); g.lineTo(x + er * 1.05, y - er + er * 2 * lid); g.stroke(); }
      if (F.bags) { g.lineWidth = lw * .55; g.beginPath(); g.arc(x, y + er * .35, er * 1.05, Math.PI * .2, Math.PI * .8); g.stroke(); g.beginPath(); g.arc(x, y + er * .55, er * .9, Math.PI * .3, Math.PI * .7); g.stroke(); }
      g.lineWidth = lw; continue;
    }
    const big = m === "o" ? 1.35 : 1;
    const ek = F.eye_k || 1, rx = (eyes === "solid" ? .075 : eyes === "dot" ? .055 : .085) * r * big * ek, ry = (eyes === "solid" ? .11 : eyes === "dot" ? .08 : .125) * r * big * ek;   // eye_k: eye size multiplier
    if (m === "o" && eyes !== "solid") { g.fillStyle = PAPER; g.beginPath(); g.arc(x, y, r * .16, 0, TAU); g.fill(); g.lineWidth = lw * .7; g.stroke(); g.fillStyle = ink; g.beginPath(); g.arc(x + fc * r * .03, y, r * .07, 0, TAU); g.fill(); g.lineWidth = lw; continue; }
    g.fillStyle = ink; g.beginPath(); g.ellipse(x, y, rx, ry, 0, 0, TAU); g.fill();
    if (F.pupil_dot) { const lk = F.look || [fc * .35, .1]; g.fillStyle = col(F.pupil_dot === true ? "#16151c" : F.pupil_dot);    // a small dark pupil in a light eye (the vector "what if" look)
      g.beginPath(); g.ellipse(x + lk[0] * rx * .45, y + lk[1] * ry * .4, rx * .42, ry * .36, 0, 0, TAU); g.fill(); g.fillStyle = ink; }
    if (F.catch) { g.fillStyle = PAPER; g.beginPath(); g.arc(x + fc * rx * .35, y - ry * .42, rx * .32, 0, TAU); g.fill(); g.fillStyle = ink; }
    const lid = F.lids ?? (m === "tired" ? .4 : 0);
    if (lid > 0) { g.save(); g.beginPath(); g.ellipse(x, y, rx * 1.3, ry * 1.2, 0, 0, TAU); g.clip(); g.fillStyle = col(f.fill || PAPER); g.fillRect(x - rx * 2, y - ry * 1.3, rx * 4, ry * 2.4 * lid); g.restore();
      g.lineWidth = lw * .8; line([x - rx * 1.4, y - ry + ry * 2.2 * lid], [x + rx * 1.4, y - ry + ry * 2.2 * lid]); g.lineWidth = lw; }
    if (F.bags && eyes !== "pupil") { g.lineWidth = lw * .5; g.beginPath(); g.arc(x, y + ry * .6, rx * 1.6, Math.PI * .25, Math.PI * .75); g.stroke(); g.lineWidth = lw; }
  }
  // brows: [inner dy, outer dy] (negative = up) - "always" draws them on every mood, "none" never
  const BRS = { sad: [-.1, .05], cry: [-.14, .06], angry: [.08, -.08], o: [-.16, -.12], smug: [-.02, -.02], flat: [0, 0], tired: [.02, .04], grimace: [.06, -.06], worried: [-.12, .04] };
  let BR = BRS[m]; if (!BR && F.brows === "always") BR = [-.03, -.01];
  if (F.brows === "none" && !["angry", "sad", "cry", "o"].includes(m)) BR = null;
  if (BR) { g.lineWidth = F.brows === "thick" ? lw * 1.6 : lw; const bw = F.brows === "thick" ? .16 : .12;
    for (const o of [-1, 1]) { const inner = ex + o * sp - o * r * bw, outer = ex + o * sp + o * r * bw, by = ey - r * (eyes === "pupil" ? .38 : .28);
      let a = BR[0], b = BR[1]; if (m === "smug" && o * fc > 0) { a = -.12; b = -.16; } line([inner, by + a * r], [outer, by + b * r]); } g.lineWidth = lw; }
  // mouth
  const mx = ex - fc * R0 * .02, my = hy + R0 * (eyes === "tall" ? .56 : .42); g.fillStyle = ink; g.strokeStyle = ink; g.beginPath();
  if ((m === "happy" || m === "content") && F.mouth !== "open") { g.moveTo(mx - r * .26, my - r * .08); g.quadraticCurveTo(mx, my + r * .34, mx + r * .26, my - r * .08); if (m === "happy") { g.closePath(); g.fill(); } else g.stroke(); }
  else if (m === "sad" || m === "worried") { g.arc(mx, my + r * .18, r * .17, 1.15 * Math.PI, 1.85 * Math.PI); g.stroke(); }
  else if (m === "cry") { g.ellipse(mx, my + r * .02, r * .2, r * .15, 0, 0, TAU); g.fill(); g.fillStyle = "#d77b84"; g.beginPath(); g.ellipse(mx, my + r * .09, r * .1, r * .05, 0, 0, TAU); g.fill();
    g.strokeStyle = ink; g.lineWidth = lw * .7; for (const o of [-1, 1]) { g.beginPath(); g.moveTo(ex + o * sp, ey + r * .14); g.lineTo(ex + o * sp + o * r * .05, ey + r * .5); g.stroke(); } }
  else if (m === "o") { g.ellipse(mx, my + r * .02, r * .1, r * .14, 0, 0, TAU); g.fill(); }
  else if (m === "smug" || m === "wink") { g.moveTo(mx - fc * r * .16, my); g.quadraticCurveTo(mx + fc * r * .05, my + r * .12, mx + fc * r * .24, my - r * .08); g.stroke(); }
  else if (m === "angry") { g.moveTo(mx - r * .16, my + r * .06); g.quadraticCurveTo(mx, my - r * .06, mx + r * .16, my + r * .06); g.stroke(); }
  else if (m === "grimace") { g.save(); g.fillStyle = PAPER; g.beginPath(); g.roundRect(mx - r * .24, my - r * .07, r * .48, r * .15, r * .05); g.fill(); g.lineWidth = lw * .8; g.stroke();
    g.beginPath(); for (let i = 1; i < 4; i++) { g.moveTo(mx - r * .24 + i * r * .12, my - r * .07); g.lineTo(mx - r * .24 + i * r * .12, my + r * .08); } g.moveTo(mx - r * .24, my); g.lineTo(mx + r * .24, my); g.stroke(); g.restore(); }
  else if (m === "flat" || m === "tired") { g.moveTo(mx - r * .13, my); g.quadraticCurveTo(mx, my + r * .02, mx + r * .13, my - r * .01); g.stroke(); }
  else if (m === "x") { g.moveTo(mx - r * .18, my); for (let i = 1; i <= 4; i++) g.lineTo(mx - r * .18 + i * r * .09, my + (i % 2 ? -1 : 1) * r * .045); g.stroke(); }
  else if (F.mouth === "open") { g.save(); g.fillStyle = PAPER; g.lineWidth = Math.max(1.6, lw * .9); g.lineJoin = "round"; g.beginPath(); const w2 = r * .3;   // an open D smile (white inside)
    g.moveTo(mx - w2, my - r * .04); g.lineTo(mx + w2 * 1.05, my - r * .12); g.quadraticCurveTo(mx + w2 * .55, my + r * .3, mx - w2 * .2, my + r * .2); g.quadraticCurveTo(mx - w2 * .8, my + r * .14, mx - w2, my - r * .04); g.closePath(); g.fill(); g.stroke(); g.restore(); }
  else { g.arc(mx, my - r * .12, r * .18, .22 * Math.PI, .78 * Math.PI); g.stroke(); }
  if (m === "o" && eyes !== "pupil") { g.fillStyle = "#5bb7ff"; const sx = hx - fc * R0 * 1.02, sy = hy - R0 * .45;
    g.beginPath(); g.moveTo(sx, sy - R0 * .14); g.quadraticCurveTo(sx + R0 * .1, sy + R0 * .05, sx, sy + R0 * .09); g.quadraticCurveTo(sx - R0 * .1, sy + R0 * .05, sx, sy - R0 * .14); g.fill(); }
}
function faceLine(f, st, pts, ink) {                 // Style 1A / 1B: ink-only marks on a hollow head (no cheeks, no coloured drops)
  const [hx, hy] = pts.head, r = pts.r, fc = st.face, m = st.pose.mood, lw = Math.max(2, pts.lw * .45), ex = hx + fc * r * .15, ey = hy - r * .1, sp = r * .3;
  g.strokeStyle = ink; g.lineWidth = lw; g.lineCap = "round";
  for (const o of [-1, 1]) { g.beginPath();
    if (m === "cry") { const s2 = o * fc, d = r * .12; g.moveTo(ex + o * sp - s2 * d, ey - d); g.lineTo(ex + o * sp + s2 * d * .6, ey); g.lineTo(ex + o * sp - s2 * d, ey + d); }
    else { g.moveTo(ex + o * sp, ey - r * .12); g.lineTo(ex + o * sp, ey + r * .08); } g.stroke(); }
  g.beginPath(); const my = hy + r * .38;
  if (m === "sad" || m === "cry") g.arc(ex, my + r * .25, r * .22, 1.2 * Math.PI, 1.8 * Math.PI); else if (m === "o") g.ellipse(ex, my, r * .1, r * .15, 0, 0, TAU);
  else if (m === "happy") g.arc(ex, my - r * .15, r * .22, .2 * Math.PI, .8 * Math.PI); else { g.moveTo(ex - r * .16, my); g.lineTo(ex + r * .16, my); }
  g.stroke();
}

// ---- carried things (drawn behind / at the belt)
function carryVD(f, st, pts, layer) {
  if (!f.carry) return;
  const F = frameOf(f, st, pts), h = f.h, ink = col(f.color), ol = pts.ol, fc = st.face;
  for (const c of f.carry) {
    const kind = c.kind || c;
    if (carryPersia(f, st, pts, layer, c, kind)) continue;
    if (carryEra2(f, st, pts, layer, c, kind)) continue;
    if (kind === "backpack" && layer === "back") {
      const back = VM(F.n, -fc * (F.n[0] >= 0 ? 1 : -1)), cen = VA(VA(VX(pts.neck, pts.hip, .42), VM(back, .075 * h)), [0, 0]);
      g.save(); g.translate(...cen); g.rotate(Math.atan2(F.u[1], F.u[0]) + Math.PI / 2); const cc = col(c.color || "#a9763d");
      g.fillStyle = cc; g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.roundRect(-.085 * h, -.11 * h, .17 * h, .22 * h, .04 * h); g.fill(); g.stroke();
      g.fillStyle = shade(cc, -.18); g.beginPath(); g.roundRect(-.07 * h, .0, .14 * h, .08 * h, .02 * h); g.fill(); g.stroke(); g.restore();
    }
    if (kind === "backpack" && layer === "front") {    // straps over the shoulder
      g.strokeStyle = shade(c.color || "#a9763d", -.3); g.lineWidth = .016 * h; g.lineCap = "round";
      const a = VA(F.shoT, VM(F.u, -.005 * h)), b = VA(VX(pts.neck, pts.hip, .7), VM(F.n, fc * .02 * h * (F.n[0] >= 0 ? 1 : -1)));
      g.beginPath(); g.moveTo(...a); g.quadraticCurveTo(...VA(VX(a, b, .5), VM(F.n, fc * .03 * h)), ...b); g.stroke();
    }
    if (kind === "katana" && layer === "front" && c.at !== "hand") {
      const belt = VA(pts.hip, VM(F.u, .035 * h)), fw = [fc, 0], dn = VN([-fc * Math.cos(.5), Math.sin(.5)]), upf = VN([fc * Math.cos(.55), -Math.sin(.55)]);
      const sEnd = VA(belt, VM(dn, .36 * h)), hEnd = VA(belt, VM(upf, .12 * h));
      g.lineCap = "round"; g.strokeStyle = ink; g.lineWidth = .026 * h + ol * 2; g.beginPath(); g.moveTo(...belt); g.lineTo(...sEnd); g.stroke();
      g.strokeStyle = "#141418"; g.lineWidth = .026 * h; g.stroke();
      g.strokeStyle = "rgba(255,255,255,.18)"; g.lineWidth = .006 * h; g.beginPath(); g.moveTo(...VA(belt, [0, -.006 * h])); g.lineTo(...VA(sEnd, [0, -.006 * h])); g.stroke();
      g.strokeStyle = ink; g.lineWidth = .024 * h + ol * 2; g.beginPath(); g.moveTo(...belt); g.lineTo(...hEnd); g.stroke(); g.strokeStyle = "#1d1d22"; g.lineWidth = .024 * h; g.stroke();
      g.strokeStyle = "#e9e2d0"; g.lineWidth = .004 * h; g.beginPath();
      for (let i = 1; i < 5; i++) { const q = VX(belt, hEnd, i / 5.2), nn = VP(upf); g.moveTo(...VA(q, VM(nn, .009 * h))); g.lineTo(...VA(VX(belt, hEnd, (i + .5) / 5.2), VM(nn, -.009 * h))); } g.stroke();
      g.fillStyle = "#c9a24a"; g.strokeStyle = ink; g.lineWidth = ol; const tq = VX(belt, hEnd, .06);
      g.beginPath(); g.ellipse(tq[0], tq[1], .028 * h, .012 * h, Math.atan2(upf[1], upf[0]) + Math.PI / 2, 0, TAU); g.fill(); g.stroke();
    }
    if (kind === "teeth" && layer === "front") {
      g.fillStyle = "#f3ead8"; g.strokeStyle = ink; g.lineWidth = Math.max(1, ol * .7);
      for (let i = -2; i <= 2; i++) { const q = VA(VA(pts.neck, VM(F.u, -.03 * h)), VM(F.n, i * .018 * h)), dn2 = VM(F.u, -.03 * h);
        g.beginPath(); g.moveTo(...VA(q, VM(F.n, -.007 * h))); g.lineTo(...VA(q, dn2)); g.lineTo(...VA(q, VM(F.n, .007 * h))); g.closePath(); g.fill(); g.stroke(); }
    }
  }
}

// ---- outfits
function outfitBottom(f, st, pts) {
  const O = f.outfit; if (!O || !O.bottom) return;
  const kind = O.bottom, c = (O.c && O.c.bottom) || (kind === "hakama" ? "hakama" : kind === "wrap" ? "#f4e2cd" : kind === "skirt" ? "#f4e2cd" : kind === "segmented" ? "#7a4a2a" : kind === "shorts" ? "#1a1a1a" : (O.c && O.c.top) || "#be873b");
  const P0 = bottomPoly(f, st, pts, kind), F = frameOf(f, st, pts), h = f.h, path = () => polyPath(P0, .012 * h);
  const pat = () => {
    g.strokeStyle = shade(c, -.32); g.lineWidth = Math.max(1.2, pts.ol * .75); g.beginPath();
    const waist = VA(pts.hip, VM(F.u, .02 * h)), [hb] = legAt(pts, "B", (BOTS[kind] || BOTS.skirt)[0]), [hf] = legAt(pts, "F", (BOTS[kind] || BOTS.skirt)[0]);
    if (kind === "hakama" || kind === "robe") for (const k of [-.55, 0, .55]) { const a = VA(waist, VM(F.n, k * .05 * h)), b = VX(hb, hf, .5 + k * .45); g.moveTo(...a); g.lineTo(...VA(b, VM(F.n, k * .03 * h))); }
    if (kind === "wrap") { g.moveTo(...VA(waist, VM(F.n, -.05 * h))); g.lineTo(...VX(hb, hf, .75)); }
    if (kind === "segmented") for (const k of [-.66, -.22, .22, .66]) { const a = VA(waist, VM(F.n, k * .075 * h)), b = VX(hb, hf, .5 + k * .7); g.moveTo(...a); g.lineTo(...VA(b, VM(F.n, k * .04 * h))); }
    g.stroke();
    if (O.pattern === "spots" && (kind === "hide")) spots(P0, f, O, c);
  };
  garment(path, P0, c, f, pts, { pattern: pat });
  if (kind === "hide") {                              // jagged hem
    const B = BOTS.hide, [qb, db] = legAt(pts, "B", B[0]), [qf, df] = legAt(pts, "F", B[0]), nb = VP(db), nf = VP(df);
    const a = VA(qb, VM(nb, -B[1] * h * Math.sign(nb[0] || 1))), b = VA(qf, VM(nf, B[1] * h * Math.sign(nf[0] || 1)));
    const A = a[0] < b[0] ? a : b, Bp = a[0] < b[0] ? b : a, n = 5, dn = [0, 1];
    g.fillStyle = col(c); g.strokeStyle = col(f.color); g.lineWidth = pts.ol; g.beginPath(); g.moveTo(...VA(A, [0, -.02 * h]));
    for (let i = 0; i <= n; i++) { const q = VX(A, Bp, i / n); g.lineTo(...VA(q, VM(dn, (i % 2 ? .035 : -.004) * h))); }
    g.lineTo(...VA(Bp, [0, -.02 * h])); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(...A); for (let i = 0; i <= n; i++) { const q = VX(A, Bp, i / n); g.lineTo(...VA(q, VM(dn, (i % 2 ? .035 : -.004) * h))); } g.stroke();
  }
  const belt = (O.c && O.c.belt) || (kind === "hakama" ? "obi" : kind === "wrap" || kind === "skirt" ? "#c9a24a" : null);
  if (belt) { const waist = VA(pts.hip, VM(F.u, .02 * h)), w2 = (BOTS[kind] || BOTS.skirt)[2] * h * 1.02;
    const Q = [VA(VA(waist, VM(F.n, w2)), VM(F.u, .032 * h)), VA(VA(waist, VM(F.n, -w2)), VM(F.u, .032 * h)), VA(waist, VM(F.n, -w2)), VA(waist, VM(F.n, w2))];
    garment(() => polyPath(Q, .004 * h), Q, belt, f, pts, { shade: false }); }
}
function spots(P0, f, O, c) {
  const [x0, y0, x1, y1] = bboxOf(P0), sd = seedOf(f.id) + 11; g.fillStyle = col((O.c && O.c.spots) || shade(c, -.55));
  for (let i = 0; i < 14; i++) { const x = x0 + (x1 - x0) * rnd(sd + i), y = y0 + (y1 - y0) * rnd(sd + 30 + i), s = (x1 - x0) * (.06 + .05 * rnd(sd + 60 + i));
    g.beginPath(); g.ellipse(x, y, s, s * .75, rnd(sd + i * 3) * 3, 0, TAU); g.fill(); }
}
function outfitTop(f, st, pts) {
  const O = f.outfit; if (!O || !O.top) return;
  const kind = O.top, h = f.h, F = frameOf(f, st, pts);
  const c = (O.c && O.c.top) || ({ kimono: "kimono", tunic: "#efe6d2", tee: "#ff7a59", hide: "#be873b", collar_top: "#8c5d43", toga: "#efe6d2", armor: "#8a9096", robe: "merchant" }[kind]);
  const P0 = topPoly(f, st, pts, kind), path = () => polyPath(P0, .016 * h);
  const pat = () => {
    if (O.pattern === "stripes") { g.strokeStyle = col((O.c && O.c.stripe) || shade(c, -.2)); g.lineWidth = .012 * h; g.beginPath();
      for (let k = -4; k <= 4; k++) { const a = VA(VA(pts.neck, VM(F.n, k * .03 * h)), VM(F.u, .05 * h)), b = VA(VA(pts.hip, VM(F.n, k * .03 * h)), VM(F.u, -.05 * h)); g.moveTo(...a); g.lineTo(...b); } g.stroke(); }
    if (O.pattern === "spots" || kind === "hide") spots(P0, f, O, c);
    if (kind === "armor") { g.strokeStyle = shade(c, -.3); g.lineWidth = Math.max(1, pts.ol * .6); g.beginPath();
      for (let j = 0; j < 7; j++) for (let k = -3; k <= 3; k++) { const q = VA(VA(VX(pts.neck, pts.hip, .15 + j * .12), VM(F.n, k * .022 * h)), [0, 0]); g.moveTo(q[0] + .011 * h, q[1]); g.arc(q[0], q[1], .011 * h, 0, Math.PI); } g.stroke(); }
    if (kind === "toga") { g.strokeStyle = shade(c, -.22); g.lineWidth = Math.max(1.2, pts.ol * .8); g.beginPath();
      for (const k of [0, .25, .5]) { const a = VA(F.shoT, VM(F.n, (.07 - k * .05) * h)), b = VA(pts.hip, VM(F.n, (-.07 + k * .05) * h)); g.moveTo(...a); g.quadraticCurveTo(...VA(VX(a, b, .5), VM(F.u, -.02 * h)), ...b); } g.stroke(); }
    if (kind === "tee") { g.strokeStyle = shade(c, -.2); g.lineWidth = Math.max(1, pts.ol * .7); g.beginPath(); const q = VX(pts.neck, pts.hip, .7); g.moveTo(...VA(q, VM(F.n, -.03 * h))); g.lineTo(...VA(VA(q, VM(F.n, .01 * h)), VM(F.u, -.02 * h))); g.stroke(); }
    if (O.crest) { const q = VA(VX(pts.neck, pts.hip, .32), VM(F.n, -.035 * h)); g.fillStyle = "#f4efe6"; g.strokeStyle = shade(c, -.35); g.lineWidth = Math.max(1, pts.ol * .6); g.beginPath(); g.arc(q[0], q[1], .022 * h, 0, TAU); g.fill(); g.stroke();
      g.beginPath(); g.arc(q[0], q[1], .011 * h, 0, TAU); g.stroke(); }
  };
  garment(path, P0, c, f, pts, { pattern: pat });
  if (kind === "kimono" || kind === "robe") {         // V collar: white under-collar + the crossing edge
    const nk = pts.neck, cpt = VA(VX(pts.neck, pts.hip, .45), VM(F.n, .012 * h)), l1 = VA(nk, VM(F.n, -.04 * h)), r1 = VA(nk, VM(F.n, .04 * h));
    g.lineCap = "round"; g.strokeStyle = col(f.color); g.lineWidth = .016 * h + pts.ol * 2; g.beginPath(); g.moveTo(...l1); g.lineTo(...cpt); g.moveTo(...r1); g.lineTo(...cpt); g.stroke();
    g.strokeStyle = (O.c && O.c.collar) ? col(O.c.collar) : "#f2ece2"; g.lineWidth = .016 * h; g.stroke();
  }
  if (kind === "collar_top") {                        // broad collar: three bands around the neck
    const ang = Math.atan2(-F.u[1], -F.u[0]), cs = [(O.c && O.c.collar) || "turquoise", (O.c && O.c.trim) || "gold", (O.c && O.c.collar) || "turquoise"];
    for (let i = 2; i >= 0; i--) { const R = (.03 + i * .02 + .02) * h; g.fillStyle = col(cs[i]); g.strokeStyle = col(f.color); g.lineWidth = pts.ol * .8;
      g.beginPath(); g.moveTo(...pts.neck); g.arc(pts.neck[0], pts.neck[1], R, ang - 1.45, ang + 1.45); g.closePath(); g.fill(); g.stroke(); }
  }
  if (kind === "coat") coatDetails(f, pts, F, O);
  if (kind === "hoodie") {                            // hoodie: the hood bunched behind the neck, drawstrings, a zip and a pouch pocket (c.top, c.trim = strings)
    const r = pts.r, hc = shade(c, -.12), back = VA(VA(pts.neck, VM(F.u, .02 * h)), VM(F.fwd, -.025 * h));
    g.fillStyle = col(hc); g.strokeStyle = shade(c, -.45); g.lineWidth = Math.max(1, pts.ol * .7); g.beginPath(); g.ellipse(back[0], back[1], r * (O.hood ?? .62), r * (O.hood ?? .62) * .52, Math.atan2(F.n[1], F.n[0]), 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = col((O.c && O.c.trim) || "#f2efe6"); g.lineWidth = .006 * h; g.lineCap = "round"; g.beginPath();
    for (const sg of [-.022, .022]) { const a = VA(pts.neck, VM(F.n, sg * h)); g.moveTo(...a); g.lineTo(...VA(a, VM(F.u, -.07 * h))); } g.stroke();
    g.strokeStyle = shade(c, -.3); g.lineWidth = Math.max(1.2, pts.ol * .6); g.beginPath(); g.moveTo(...VA(pts.neck, VM(F.u, -.02 * h))); g.lineTo(...VA(pts.hip, VM(F.u, -.02 * h)));
    const pk = VX(pts.neck, pts.hip, .78); g.moveTo(...VA(pk, VM(F.n, -.05 * h))); g.lineTo(...VA(pk, VM(F.n, .05 * h))); g.stroke(); }
  if (kind === "tunic" && O.c && O.c.trim) { g.strokeStyle = col(O.c.trim); g.lineWidth = .01 * h; g.beginPath(); const c2 = VX(pts.neck, pts.hip, .22);
    g.moveTo(...VA(pts.neck, VM(F.n, -.035 * h))); g.lineTo(...c2); g.lineTo(...VA(pts.neck, VM(F.n, .035 * h))); g.stroke(); }
}
// "coat" = a military uniform coat (the "campaign" look): tails just under the hips, a standing collar (c.collar), a column of gold
// buttons (buttons: n, c.trim), epaulettes (epaulettes: true | "small", c.trim), crossbelts (belts: "cross", c.belt), a waist sash
// (sash: true, c.sash) and an order star (star: true). Bottom "greatcoat" = a long coat skirt to just under the knees.
function coatDetails(f, pts, F, O) {
  const h = f.h, C = O.c || {}, gold = col(C.trim || "#d4ad4c"), ink = col(f.color), ol = Math.max(1, pts.ol * .7), sw = TOPS.coat[0] * h;
  g.lineCap = "round"; g.lineJoin = "round";
  if (O.belts === "cross") { g.strokeStyle = ink; g.lineWidth = .02 * h + ol * 2; g.beginPath();
    for (const sg of [-1, 1]) { g.moveTo(...VA(F.shoT, VM(F.n, sg * sw * .8))); g.lineTo(...VA(VA(pts.hip, VM(F.n, -sg * sw * .7)), VM(F.u, -.01 * h))); } g.stroke();
    g.strokeStyle = col(C.belt || "#f2ede2"); g.lineWidth = .02 * h; g.stroke(); }
  if (O.sash) { const a = VA(pts.hip, VM(F.u, .025 * h)); g.strokeStyle = ink; g.lineWidth = .026 * h + ol * 2; g.beginPath(); g.moveTo(...VA(a, VM(F.n, sw * .95))); g.lineTo(...VA(a, VM(F.n, -sw * .95))); g.stroke();
    g.strokeStyle = col(C.sash || C.trim || "#d4ad4c"); g.lineWidth = .026 * h; g.stroke(); }
  const nb = O.buttons ?? 5;
  for (let i = 0; i < nb; i++) { const q = VA(VX(pts.neck, pts.hip, .14 + i * .8 / Math.max(1, nb - 1) * .95), VM(F.fwd, .018 * h));
    g.fillStyle = gold; g.strokeStyle = ink; g.lineWidth = ol * .8; g.beginPath(); g.arc(q[0], q[1], .0085 * h, 0, TAU); g.fill(); g.stroke(); }
  if (O.star) { const q = VA(VX(pts.neck, pts.hip, .35), VM(F.fwd, -.03 * h)); g.fillStyle = "#e9edf2"; g.strokeStyle = ink; g.lineWidth = ol * .8; g.beginPath();
    for (let i = 0; i < 16; i++) { const r2 = (i % 2 ? .008 : .02) * h, a = i * Math.PI / 8; g.lineTo(q[0] + Math.cos(a) * r2, q[1] + Math.sin(a) * r2); } g.closePath(); g.fill(); g.stroke(); }
  g.strokeStyle = ink; g.lineWidth = .026 * h + ol * 2; g.beginPath(); g.moveTo(...VA(pts.neck, VM(F.n, -.036 * h))); g.lineTo(...VA(pts.neck, VM(F.n, .036 * h))); g.stroke();
  g.strokeStyle = col(C.collar || "#b8342c"); g.lineWidth = .026 * h; g.stroke();
  if (O.epaulettes) { const big = O.epaulettes !== "small";
    for (const sg of [-1, 1]) { const q = VA(VA(F.shoT, VM(F.n, sg * sw * .95)), VM(F.u, .004 * h)), rw = (big ? .036 : .026) * h, rh = .016 * h;
      if (big) { g.strokeStyle = gold; g.lineWidth = .004 * h; g.beginPath(); for (let k = -3; k <= 3; k++) { const x0 = q[0] + k * rw / 3.6; g.moveTo(x0, q[1]); g.lineTo(x0, q[1] + .03 * h); } g.stroke(); }
      g.fillStyle = gold; g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.ellipse(q[0], q[1], rw, rh, 0, 0, TAU); g.fill(); g.stroke(); } }
}
function sleeveVD(f, st, pts, which) {
  const O = f.outfit; if (!O || !O.top) return;
  const kind = O.sleeve || SLEEVES[O.top] || "none"; if (kind === "none") return;
  const c = (O.c && (O.c.sleeve || O.c.top)) || ({ kimono: "kimono", tunic: "#efe6d2", tee: "#ff7a59", armor: "#a3262a", robe: "merchant" }[O.top] || "#888");
  if (O.slim_sleeves) {                               // slim tube sleeves along the arm (no convex block when the elbow bends)
    const el = pts["el" + which], end = VX(el, pts["ha" + which], .82), w = .042 * f.h; g.lineCap = g.lineJoin = "round";
    g.strokeStyle = shade(c, -.42); g.lineWidth = w + Math.max(2, pts.ol * 1.6); g.beginPath(); g.moveTo(...pts.sho); g.lineTo(...el); g.lineTo(...end); g.stroke();
    g.strokeStyle = col(which === "B" ? shade(c, -.1) : c); g.lineWidth = w; g.stroke(); return; }
  const P0 = sleevePoly(f, pts, which, kind);
  garment(() => polyPath(P0, .012 * f.h), P0, c, f, pts, { shade: f.shade && which === "B" ? false : f.shade });
}
function tubeBody(f, pts, a, b, w) {                   // Style 1B "tube" body: a white filled limb / torso with a thin dark outline
  g.lineCap = "round"; g.strokeStyle = "#0b0b0b"; g.lineWidth = w + pts.ol * 2.2; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke();
  g.strokeStyle = col(f.fill || PAPER); g.lineWidth = w; g.stroke();
}
function slimTorso(f, st, pts) {                      // Style 4: a closed tapered torso filled white
  const F = frameOf(f, st, pts), h = f.h, top = VA(pts.neck, VM(F.u, -.012 * h)), bot = VA(pts.hip, VM(F.u, -.015 * h));
  const P0 = [VA(top, VM(F.n, .05 * h)), VA(bot, VM(F.n, .11 * h)), VA(bot, VM(F.n, -.11 * h)), VA(top, VM(F.n, -.05 * h))];
  const path = () => { g.beginPath(); g.moveTo(...VX(P0[3], P0[0], .5)); g.quadraticCurveTo(...P0[0], ...VX(P0[0], P0[1], .3)); g.lineTo(...VX(P0[0], P0[1], .85));
    g.quadraticCurveTo(...P0[1], ...VX(P0[1], P0[2], .2)); g.quadraticCurveTo(...VA(VX(P0[1], P0[2], .5), VM(F.u, -.02 * h)), ...VX(P0[1], P0[2], .8));
    g.quadraticCurveTo(...P0[2], ...VX(P0[2], P0[3], .15)); g.lineTo(...VX(P0[2], P0[3], .7)); g.quadraticCurveTo(...P0[3], ...VX(P0[3], P0[0], .5)); g.closePath(); };
  garment(path, P0, f.torso_fill || "#ffffff", f, pts, {});
}

// ---- 1B "scatter": the figure falls apart into its line pieces (and "assemble" snaps it back)
function scatterFig(f, st, pts, ink, k) {
  const segs = [["neck", "hip"], ["sho", "elF"], ["elF", "haF"], ["sho", "elB"], ["elB", "haB"], ["hip", "knF"], ["knF", "ftF"], ["hip", "knB"], ["knB", "ftB"]], sd = seedOf(f.id);
  g.strokeStyle = ink; g.lineWidth = pts.lw; g.lineCap = "round";
  segs.forEach(([a, b], i) => { const A = pts[a], B = pts[b], m = VX(A, B, .5), off = [(rnd(sd + i) - .5) * f.h * .9 * k, (rnd(sd + 20 + i) - .7) * f.h * .5 * k + k * k * f.h * .3], ang = (rnd(sd + 40 + i) - .5) * 5 * k;
    g.save(); g.translate(m[0] + off[0], m[1] + off[1]); g.rotate(ang); g.beginPath(); g.moveTo(A[0] - m[0], A[1] - m[1]); g.lineTo(B[0] - m[0], B[1] - m[1]); g.stroke(); g.restore(); });
  const [hx, hy] = pts.head; g.beginPath(); g.arc(hx + (rnd(sd + 90) - .5) * f.h * .6 * k, hy - k * f.h * .3, pts.r, 0, TAU); g.stroke();
}

function drawFigVD(f, st, pts, alpha, dk) {
  const D = dk === undefined ? 1 : dk;
  g.save(); g.globalAlpha = alpha * (D < 1 ? eOut(cl(D / .8)) : 1);
  const ink = col(f.color), lw = pts.lw, ol = pts.ol, h = f.h, r = pts.r, [hx, hy] = pts.head;
  const tube = f.limbs === "tube";
  if (f.shadow !== false) {                           // soft floor shadow
    const sc = typeof f.shadow === "object" && f.shadow.color ? f.shadow.color : NIGHT ? "rgba(120,160,255,.10)" : "rgba(0,0,0,.12)";
    g.fillStyle = sc; g.beginPath(); g.ellipse(st.x, st.y + 4, h * .2 * (1 - Math.min(.6, st.pose.lift * 3)), h * .03, 0, 0, TAU); g.fill();
  }
  if (st.act === "scatter" || st.act === "assemble") {
    const k = st.act === "scatter" ? eOut(cl(st.lt / .45)) : 1 - eOut(cl(st.lt / .35));
    if (k > .02) { scatterFig(f, st, pts, ink, k); g.restore(); return; }
  }
  if (f.glow) { g.shadowColor = col(f.glow === true ? "accent" : f.glow); g.shadowBlur = h * .06; }
  g.strokeStyle = ink; g.lineWidth = lw; g.lineCap = g.lineJoin = "round";
  const line = (...ps) => { g.beginPath(); g.moveTo(...ps[0]); for (const q of ps.slice(1)) g.lineTo(...q); g.stroke(); };
  const limb = (...ps) => { if (tube) { for (let i = 1; i < ps.length; i++) tubeBody(f, pts, ps[i - 1], ps[i], h * .095); } else { g.strokeStyle = ink; g.lineWidth = lw; line(...ps); } };
  const sleeveFirst = f.outfit && f.outfit.top;
  // back arm (behind the body)
  capeVD(f, st, pts);
  carryVD(f, st, pts, "back");
  limb(pts.sho, pts.elB, pts.haB); if (sleeveFirst) sleeveVD(f, st, pts, "B"); if (f.hands) handVD(f, st, pts, "B");
  // legs
  limb(pts.hip, pts.knB, pts.ftB); limb(pts.hip, pts.knF, pts.ftF);
  if (f.feet) { footVD(f, st, pts, "B"); footVD(f, st, pts, "F"); }
  outfitBottom(f, st, pts);
  // torso
  if (tube) tubeBody(f, pts, VA(pts.neck, [0, r * .1]), pts.hip, h * .2);
  else if (f.torso === "slim") slimTorso(f, st, pts);
  else { g.strokeStyle = ink; g.lineWidth = lw; line(pts.neck, pts.hip); }
  outfitTop(f, st, pts);
  carryVD(f, st, pts, "front");
  // front arm
  limb(pts.sho, pts.elF, pts.haF); if (sleeveFirst) sleeveVD(f, st, pts, "F"); if (f.hands) handVD(f, st, pts, "F");
  carryVD(f, st, pts, "late");
  g.shadowBlur = 0;
  // head
  hatBackVD(f, st, pts);
  hairBack(f, st, pts);
  if (f.ears) { g.fillStyle = col(f.fill || PAPER); g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.ellipse(hx - st.face * r * .92, hy + r * .08, r * .17, r * .22, 0, 0, TAU); g.fill(); g.stroke(); }
  const egg = f.head_shape === "egg" ? 1.06 : 1;
  g.beginPath(); g.ellipse(hx, hy, r, r * egg, 0, 0, TAU);
  if (f.hollow) { g.fillStyle = CURBG; g.fill(); g.strokeStyle = ink; g.lineWidth = lw; g.stroke(); }
  else {
    const fillC = f.fill ? col(f.fill) : (tube ? PAPER : FILL); g.fillStyle = fillC; g.fill();
    if (f.shade === "cel") { g.save(); headClip(pts, f); g.clip(); g.fillStyle = shade(fillC, -.13); g.fillRect(hx - r * 1.2, hy - r * 1.2, r * 2.4, r * 2.4);
      g.fillStyle = fillC; g.beginPath(); g.ellipse(hx + LIGHT * r * .2, hy - r * .04, r * .97, r * egg * .99, 0, 0, TAU); g.fill(); g.restore(); }
    else if (f.shade === "hatch") { g.save(); headClip(pts, f); g.clip(); g.beginPath(); g.rect(LIGHT > 0 ? hx - r * 1.2 : hx + r * .45, hy - r * 1.2, r * .75, r * 2.4);
      g.ellipse(hx + LIGHT * r * .22, hy, r * .96, r * egg * .98, 0, 0, TAU); g.clip("evenodd"); hatchRect(hx - r * 1.2, hy - r * 1.2, r * 2.4, r * 2.4, pts); g.restore(); }
    g.beginPath(); g.ellipse(hx, hy, r, r * egg, 0, 0, TAU); g.strokeStyle = tube ? "#0b0b0b" : ink; g.lineWidth = tube ? ol * 1.2 : ol; g.stroke();
  }
  if (!f.noface) {
    const fillC = f.hollow ? CURBG : f.fill ? col(f.fill) : (tube ? PAPER : FILL);
    const fi = f.face_ink ? col(f.face_ink) : lumC(fillC) > .5 ? (lumC(ink) < .5 ? ink : "#0b0b0f") : (lumC(ink) > .5 ? ink : "#f2f2f2");
    if (f.fstyle) faceVD(f, st, pts, fi); else face(f, st, pts, fi);
  }
  beardVD(f, st, pts);
  hairFront(f, st, pts);
  hatVD(f, st, pts);
  if (f.cap) { g.fillStyle = col(f.cap); g.beginPath(); g.arc(hx, hy, r + lw * .5, Math.PI * 1.08, Math.PI * 1.92); g.closePath(); g.fill();
    g.beginPath(); g.ellipse(hx + st.face * r * .75, hy - r * .42, r * .55, lw * .5, st.face * .12, 0, TAU); g.fill(); }
  if (f.label) label(f.label, hx, hy - r - 60, 60, f.labelColor || "ink");
  g.restore();
}

// ------------------------------------------------------------------ era costume pack (2026-11-17, Persia video): beards, crowns, turbans,
// fur hats, head cloths, soft caps, laurels, cone helmets, capes, held spears / swords / scimitars / shields / scrolls, bows + quivers.
// Look keys: "beard": {kind: full | long | goatee | mustache, color, len, square, curls, droop}, "cape": "<colour>" | {color, trim},
// "hat": {kind: crown (tall, globe, ribbons, color) | turban (color, taj, kulah, jewel, plume) | fur (color, fur, flaps) | headcloth (color,
// band, check) | phrygian (color, ribbons) | laurel | conehelm (color, plume, mail, rim)}, "carry": [{kind: spear | sword | scimitar (at:
// "hand" = held, else at the belt) | shield (color, emblem: sun | star | none, rim, size) | scroll | book | bow | quiver}].
// Asymmetric pieces are drawn facing +x and mirrored with the face direction.
function inFace(fc, hx, hy, fn) { g.save(); g.translate(hx, hy); g.scale(fc, 1); fn(); g.restore(); }
function beardVD(f, st, pts) {
  const B = f.beard; if (!B) return;
  const kind = B.kind || B, [hx, hy] = pts.head, r = pts.r, fc = st.face, ink = col(f.color), ol = pts.ol;
  const c = col(B.color || (f.hair && f.hair.color) || "#2b1d12");
  g.strokeStyle = ink; g.lineWidth = ol; g.lineJoin = "round"; g.fillStyle = c;
  inFace(fc, hx, hy, () => {
    const mx = r * .14;
    if (kind !== "mustache") {
      const len = B.len ?? (kind === "long" ? 1.0 : kind === "goatee" ? .35 : .55), bot = r * (.72 + len);
      const path = () => {
        g.beginPath();
        if (kind === "goatee") { g.moveTo(mx - r * .3, r * .6); g.quadraticCurveTo(mx - r * .3, bot, mx, bot); g.quadraticCurveTo(mx + r * .3, bot, mx + r * .3, r * .6); g.quadraticCurveTo(mx, r * .7, mx - r * .3, r * .6); g.closePath(); return; }
        g.moveTo(-r * .97, r * .02);
        if (B.square) { g.lineTo(-r * .8, bot - r * .18); g.quadraticCurveTo(-r * .78, bot, -r * .55, bot); g.lineTo(r * .65, bot); g.quadraticCurveTo(r * .85, bot, r * .86, bot - r * .18); g.lineTo(r * .97, r * .02); }
        else { g.quadraticCurveTo(-r * .98, bot - r * .12, mx, bot); g.quadraticCurveTo(r * .98, bot - r * .12, r * .97, r * .02); }
        g.quadraticCurveTo(mx + r * .55, r * .3, mx + r * .34, r * .62); g.quadraticCurveTo(mx, r * .76, mx - r * .34, r * .62); g.quadraticCurveTo(mx - r * .55, r * .3, -r * .97, r * .02); g.closePath();
      };
      path(); g.fill();
      if (B.curls || kind === "long") {
        g.save(); path(); g.clip(); g.strokeStyle = shade(c, -.32); g.lineWidth = Math.max(1.2, ol * .6);
        for (let y = r * .55, row = 0; y < bot + r * .1; y += r * .2, row++) { g.beginPath(); for (let x = -r * 1.1 + (row % 2) * r * .11; x < r * 1.1; x += r * .22) { g.moveTo(x + r * .09, y); g.arc(x, y, r * .09, 0, Math.PI); } g.stroke(); }
        g.restore();
      }
      path(); g.stroke();
    }
    if (B.mustache !== false) {
      const dr = kind === "mustache" && B.droop ? .55 : .1; g.fillStyle = c;
      for (const s of [-1, 1]) { g.beginPath(); g.moveTo(mx, r * .33); g.quadraticCurveTo(mx + s * r * .26, r * .25, mx + s * r * .44, r * (.42 + dr)); g.quadraticCurveTo(mx + s * r * .2, r * .47, mx, r * .44); g.closePath(); g.fill(); g.stroke(); }
    }
  });
}
function capeVD(f, st, pts) {
  const C = f.cape; if (!C) return;
  const c = col(C.color || C), F = frameOf(f, st, pts), h = f.h, back = VM(F.fwd, -1);
  const a = VA(pts.neck, VM(F.n, .1 * h)), b2 = VA(pts.neck, VM(F.n, -.1 * h)), down = VM(F.u, -1);
  const knee = (pts.knF[1] + pts.knB[1]) / 2, len = Math.max(.3 * h, knee - pts.neck[1] + .06 * h);
  const sway = [Math.sin(st.t * 2.2) * .012 * h, 0], bk = VA(VM(back, .05 * h), sway);
  const c1 = VA(VA(VA(b2, VM(down, len)), VM(F.n, -.07 * h)), bk), c2 = VA(VA(VA(a, VM(down, len)), VM(F.n, .07 * h)), bk);
  g.beginPath(); g.moveTo(...a); g.lineTo(...b2); g.quadraticCurveTo(...VA(VX(b2, c1, .5), VM(back, .06 * h)), ...c1); g.lineTo(...c2);
  g.quadraticCurveTo(...VA(VX(c2, a, .5), VM(back, .06 * h)), ...a); g.closePath(); g.fillStyle = c; g.fill();
  g.strokeStyle = col(f.color); g.lineWidth = pts.ol; g.lineJoin = "round"; g.stroke();
  if (C.trim) { g.strokeStyle = col(C.trim); g.lineWidth = pts.ol * 1.6; g.beginPath(); g.moveTo(...c1); g.lineTo(...c2); g.stroke(); }
}
function hatBackVD(f, st, pts) {                       // the part of a head cloth that falls behind the head onto the shoulders
  const H = f.hat; if (!H || (H.kind || H) !== "headcloth") return;
  const [hx, hy] = pts.head, r = pts.r, c = col(H.color || "#f4efe4");
  g.fillStyle = c; g.strokeStyle = col(f.color); g.lineWidth = pts.ol; g.lineJoin = "round";
  g.beginPath(); g.moveTo(hx - r * 1.12, hy - r * .3); g.lineTo(hx - r * 1.32, hy + r * 1.55); g.lineTo(hx + r * 1.32, hy + r * 1.55); g.lineTo(hx + r * 1.12, hy - r * .3); g.closePath(); g.fill(); g.stroke();
  if (H.check) {
    g.save(); g.clip(); g.strokeStyle = col(H.check); g.lineWidth = Math.max(1.5, r * .05); g.beginPath();
    for (let k = -3; k <= 3; k++) { g.moveTo(hx + k * r * .38 - r, hy - r * .3); g.lineTo(hx + k * r * .38 + r * .6, hy + r * 1.6); g.moveTo(hx + k * r * .38 + r, hy - r * .3); g.lineTo(hx + k * r * .38 - r * .6, hy + r * 1.6); }
    g.stroke(); g.restore();
  }
}
function hatPersia(f, st, pts, H, kind) {             // returns true when it drew the hat
  const [hx, hy] = pts.head, r = pts.r, fc = st.face, ink = col(f.color), ol = pts.ol;
  g.strokeStyle = ink; g.lineWidth = ol; g.lineJoin = "round";
  if (kind === "crown") {                              // stepped (Achaemenid) crown; tall = the kidaris; globe = the Sasanian korymbos; ribbons fly behind
    const gold = col(H.color || "#d6a83c"), by = hy - r * .5, ty = by - r * (H.tall ? 1.0 : .55), w = r * (H.tall ? .86 : .96), n = 7, seg = 2 * w / n;
    if (H.ribbons || H.globe) inFace(fc, hx, hy, () => {
      g.fillStyle = col(H.ribbon_color || "#c0262b"); const sw = Math.sin(st.t * 3) * r * .08, y0 = by - hy;
      for (const dy of [-.05, .2]) { g.beginPath(); g.moveTo(-r * .85, y0 + r * dy); g.quadraticCurveTo(-r * 1.4, y0 + r * (dy + .3) + sw, -r * 1.8, y0 + r * (dy + .9) + sw);
        g.lineTo(-r * 1.68, y0 + r * (dy + 1.0) + sw); g.quadraticCurveTo(-r * 1.3, y0 + r * (dy + .5) + sw, -r * .8, y0 + r * (dy + .22)); g.closePath(); g.fill(); g.stroke(); }
    });
    if (H.globe) {
      g.fillStyle = col(H.globe_color || "#efe6cf"); g.beginPath(); g.arc(hx, ty - r * .5, r * .55, 0, TAU); g.fill(); g.stroke();
      g.fillStyle = gold; g.beginPath(); g.arc(hx, ty - r * .5, r * .55, Math.PI * .15, Math.PI * .85); g.closePath(); g.fill(); g.stroke();
    }
    g.fillStyle = gold; g.beginPath(); g.moveTo(hx - w, by);
    for (let k = 0; k < n; k++) { const x = hx - w + k * seg, yk = k % 2 === 0 ? ty - r * .22 : ty; g.lineTo(x, yk); g.lineTo(x + seg, yk); }
    g.lineTo(hx + w, by); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = shade(gold, -.35); g.lineWidth = Math.max(1.2, ol * .7); g.beginPath(); g.moveTo(hx - w, by - r * .16); g.lineTo(hx + w, by - r * .16); g.stroke();
    for (let k = 0; k < 4; k++) { g.fillStyle = k % 2 ? "#2f6db5" : "#c0262b"; g.beginPath(); g.arc(hx - w * .65 + k * w * .43, by - r * .3 - (H.tall ? r * .35 : 0), r * .08, 0, TAU); g.fill(); }
    return true;
  }
  if (kind === "turban") {
    const c = col(H.color || "#f4efe4"), by = hy - r * .36, low = H.taj || H.kulah;
    if (H.taj) {
      const tc = col(H.taj === true ? "#c0262b" : H.taj); g.fillStyle = tc; g.beginPath(); g.moveTo(hx - r * .34, by - r * .5); g.lineTo(hx - r * .14, hy - r * 2.05); g.quadraticCurveTo(hx, hy - r * 2.18, hx + r * .14, hy - r * 2.05); g.lineTo(hx + r * .34, by - r * .5); g.closePath(); g.fill(); g.stroke();
      g.strokeStyle = shade(tc, -.35); g.lineWidth = Math.max(1, ol * .6); g.beginPath(); for (const k of [-.15, 0, .15]) { g.moveTo(hx + k * r * 2, by - r * .55); g.lineTo(hx + k * r * .8, hy - r * 2.0); } g.stroke(); g.strokeStyle = ink; g.lineWidth = ol;
    }
    if (H.kulah) { g.fillStyle = col(H.kulah === true ? "#7d2e33" : H.kulah); g.beginPath(); g.ellipse(hx, by - r * .78, r * .5, r * .55, 0, Math.PI, 0); g.closePath(); g.fill(); g.stroke(); }
    g.fillStyle = c; g.beginPath(); g.moveTo(hx - r * 1.1, by); g.bezierCurveTo(hx - r * 1.38, hy - r * (low ? 1.15 : 1.5), hx + r * 1.38, hy - r * (low ? 1.15 : 1.5), hx + r * 1.1, by);
    g.quadraticCurveTo(hx, by + r * .14, hx - r * 1.1, by); g.closePath(); g.fill(); g.stroke();
    g.save(); g.clip(); g.strokeStyle = shade(c, -.22); g.lineWidth = Math.max(1.2, ol * .8); g.beginPath();
    for (let k = 0; k < 5; k++) { g.moveTo(hx - r * 1.3 + k * r * .55, by + r * .1); g.quadraticCurveTo(hx - r * .9 + k * r * .55, hy - r * .8, hx - r * .5 + k * r * .58, hy - r * 1.5); }
    g.stroke(); g.restore();
    if (H.jewel || H.plume) {
      const jx = hx + fc * r * .22, jy = by - r * .48;
      if (H.plume) { g.fillStyle = col(H.plume === true ? "#f4efe4" : H.plume); g.beginPath(); g.ellipse(jx + fc * r * .12, jy - r * .55, r * .12, r * .5, fc * .35, 0, TAU); g.fill(); g.stroke(); }
      g.fillStyle = col(H.jewel === true || !H.jewel ? "#c0262b" : H.jewel); g.beginPath(); g.arc(jx, jy, r * .14, 0, TAU); g.fill(); g.stroke();
      g.strokeStyle = "#d6a83c"; g.lineWidth = Math.max(1.2, ol * .8); g.beginPath(); g.arc(jx, jy, r * .2, 0, TAU); g.stroke();
    }
    return true;
  }
  if (kind === "fur") {                                // Mongol hat: a coloured cone cap over a thick upturned fur brim (+ ear flaps)
    const c = col(H.color || "#a7423a"), fur = col(H.fur || "#7a5638"), by = hy - r * .42;
    if (H.flaps !== false) { g.fillStyle = fur; for (const s of [-1, 1]) { g.beginPath(); g.roundRect(hx + s * r * .82 - r * .2, by - r * .1, r * .4, r * .9, r * .18); g.fill(); g.stroke(); } }
    g.fillStyle = c; g.beginPath(); g.moveTo(hx - r * .82, by - r * .1); g.quadraticCurveTo(hx - r * .7, hy - r * 1.7, hx, hy - r * 1.9); g.quadraticCurveTo(hx + r * .7, hy - r * 1.7, hx + r * .82, by - r * .1); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = col(H.knob || "#d6a83c"); g.beginPath(); g.arc(hx, hy - r * 1.92, r * .12, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = fur; g.beginPath(); g.moveTo(hx - r * 1.14, by + r * .12);
    for (let k = 0; k <= 12; k++) { const x = hx - r * 1.14 + k * r * 2.28 / 12, y = by - r * .32 - (k % 2 ? r * .07 : 0); g.lineTo(x, y); }
    g.lineTo(hx + r * 1.14, by + r * .12); g.quadraticCurveTo(hx, by + r * .22, hx - r * 1.14, by + r * .12); g.closePath(); g.fill(); g.stroke();
    g.strokeStyle = shade(fur, -.3); g.lineWidth = Math.max(1, ol * .6); g.beginPath(); for (let k = 1; k < 12; k++) { const x = hx - r * 1.1 + k * r * .19; g.moveTo(x, by - r * .22); g.lineTo(x + r * .04, by + r * .05); } g.stroke();
    return true;
  }
  if (kind === "headcloth") {                          // Arab head cloth (front part; hatBackVD draws the back) + the dark agal cord
    const c = col(H.color || "#f4efe4");
    g.fillStyle = c; g.beginPath(); g.moveTo(hx - r * 1.12, hy - r * .3); g.quadraticCurveTo(hx - r * 1.25, hy - r * 1.45, hx, hy - r * 1.3); g.quadraticCurveTo(hx + r * 1.25, hy - r * 1.45, hx + r * 1.12, hy - r * .3);
    g.lineTo(hx + r * .9, hy - r * .22); g.quadraticCurveTo(hx, hy - r * .66, hx - r * .9, hy - r * .22); g.closePath(); g.fill(); g.stroke();
    if (H.check) {
      g.save(); g.clip(); g.strokeStyle = col(H.check); g.lineWidth = Math.max(1.5, r * .05); g.beginPath();
      for (let k = -4; k <= 4; k++) { g.moveTo(hx + k * r * .32, hy - r * 1.4); g.lineTo(hx + k * r * .32 + r * .4, hy - r * .2); g.moveTo(hx + k * r * .32, hy - r * 1.4); g.lineTo(hx + k * r * .32 - r * .4, hy - r * .2); }
      g.stroke(); g.restore();
    }
    if (H.band !== false) {
      g.strokeStyle = col(H.band || "#1d1a1a"); g.lineWidth = r * .12; g.beginPath(); g.ellipse(hx, hy - r * .74, r * 1.0, r * .2, 0, Math.PI * .98, Math.PI * 2.02); g.stroke();
      g.lineWidth = r * .07; g.beginPath(); g.ellipse(hx, hy - r * .9, r * .95, r * .18, 0, Math.PI * .98, Math.PI * 2.02); g.stroke();
    }
    return true;
  }
  if (kind === "phrygian") {                           // soft cap with a tip that falls forward + cheek flaps (Parthians, Medes, Achaemenid soldiers)
    const c = col(H.color || "#c98a3a");
    inFace(fc, hx, hy, () => {
      g.fillStyle = c; g.beginPath(); g.roundRect(-r * 1.05, -r * .35, r * .42, r * 1.15, r * .16); g.fill(); g.stroke();
      g.beginPath(); g.moveTo(-r * 1.07, -r * .28); g.bezierCurveTo(-r * 1.2, -r * 1.6, r * .1, -r * 2.05, r * .82, -r * 1.48); g.quadraticCurveTo(r * 1.02, -r * 1.26, r * .78, -r * 1.06);
      g.quadraticCurveTo(r * 1.08, -r * .8, r * 1.06, -r * .32); g.quadraticCurveTo(0, -r * .62, -r * 1.07, -r * .28); g.closePath(); g.fill(); g.stroke();
      g.strokeStyle = shade(c, -.3); g.lineWidth = Math.max(1, ol * .6); g.beginPath(); g.moveTo(-r * .5, -r * .5); g.quadraticCurveTo(-r * .2, -r * 1.4, r * .55, -r * 1.5); g.stroke();
      if (H.ribbons) {
        g.fillStyle = col(H.ribbons === true ? "#f4efe4" : H.ribbons); g.strokeStyle = ink; g.lineWidth = ol; const sw = Math.sin(st.t * 3) * r * .08;
        g.beginPath(); g.moveTo(-r * 1.0, -r * .42); g.quadraticCurveTo(-r * 1.5, -r * .2 + sw, -r * 1.75, r * .3 + sw); g.lineTo(-r * 1.6, r * .38 + sw); g.quadraticCurveTo(-r * 1.4, -r * .1, -r * .98, -r * .28); g.closePath(); g.fill(); g.stroke();
      }
    });
    return true;
  }
  if (kind === "laurel") {
    g.fillStyle = col(H.color || "#6f9a4a");
    for (let k = 0; k < 9; k++) { const a = Math.PI * (1.08 + k * .105), x = hx + Math.cos(a) * r * 1.0, y = hy - r * .3 + Math.sin(a) * r * .55;
      g.beginPath(); g.ellipse(x, y, r * .16, r * .08, a + Math.PI / 2 + .5, 0, TAU); g.fill(); g.stroke(); }
    return true;
  }
  if (kind === "conehelm") {                           // a pointed steel helmet with a mail curtain (Sasanian / Mongol / Persian soldiers)
    const c = col(H.color || "#9aa3ad");
    if (H.mail !== false) inFace(fc, hx, hy, () => {
      g.fillStyle = shade(c, -.15); g.beginPath(); g.moveTo(-r * 1.06, -r * .3); g.lineTo(-r * 1.08, r * .7); g.quadraticCurveTo(-r * .7, r * .9, -r * .35, r * .55); g.lineTo(-r * .45, -r * .3); g.closePath(); g.fill(); g.stroke();
      g.save(); g.clip(); g.fillStyle = shade(c, -.45); for (let y = -r * .2; y < r * .9; y += r * .13) for (let x = -r * 1.1; x < -r * .3; x += r * .13) { g.beginPath(); g.arc(x, y, r * .03, 0, TAU); g.fill(); } g.restore();
    });
    g.fillStyle = c; g.beginPath(); g.moveTo(hx - r * 1.03, hy - r * .32); g.quadraticCurveTo(hx - r * 1.0, hy - r * 1.4, hx, hy - r * 1.82); g.quadraticCurveTo(hx + r * 1.0, hy - r * 1.4, hx + r * 1.03, hy - r * .32); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = "rgba(255,255,255,.4)"; g.beginPath(); g.ellipse(hx + LIGHT * r * .4, hy - r * 1.05, r * .12, r * .32, .3, 0, TAU); g.fill();
    g.fillStyle = col(H.rim || "#d6a83c"); g.beginPath(); g.roundRect(hx - r * 1.08, hy - r * .46, r * 2.16, r * .2, r * .08); g.fill(); g.stroke();
    g.strokeStyle = ink; g.lineWidth = ol * 1.3; g.beginPath(); g.moveTo(hx, hy - r * 1.82); g.lineTo(hx, hy - r * 2.1); g.stroke();
    if (H.plume) { g.fillStyle = col(H.plume === true ? "#c0262b" : H.plume); g.lineWidth = ol; g.beginPath(); g.ellipse(hx - fc * r * .12, hy - r * 2.35, r * .13, r * .32, -fc * .4, 0, TAU); g.fill(); g.stroke(); }
    return true;
  }
  return false;
}
function carryPersia(f, st, pts, layer, c, kind) {   // returns true when it handled the item
  const F = frameOf(f, st, pts), h = f.h, ink = col(f.color), ol = pts.ol, fc = st.face, ha = pts.haF;
  const stick = (a, b, w, cc) => { g.lineCap = "round"; g.strokeStyle = ink; g.lineWidth = w + ol * 2; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); g.strokeStyle = col(cc); g.lineWidth = w; g.stroke(); };
  if (kind === "spear") {
    if (layer !== "front") return true;
    const bot = [ha[0] - fc * .02 * h, ha[1] + .42 * h], top = [ha[0] + fc * .05 * h, ha[1] - 1.0 * h], d = VN(VS(top, bot)), nn = VP(d);
    stick(bot, top, .022 * h, c.color || "#7a5a34");
    g.fillStyle = col(c.tip || "#c9d2da"); g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.moveTo(...VA(top, VM(d, .13 * h))); g.lineTo(...VA(top, VM(nn, .03 * h))); g.lineTo(...VA(top, VM(d, -.02 * h))); g.lineTo(...VA(top, VM(nn, -.03 * h))); g.closePath(); g.fill(); g.stroke();
    if (c.butt !== false) { g.fillStyle = col(c.butt || "#d6a83c"); g.beginPath(); g.arc(...bot, .028 * h, 0, TAU); g.fill(); g.stroke(); }   // the Immortals' golden pomegranate
    return true;
  }
  if (kind === "sword" || (kind === "scimitar" && c.at === "hand")) {
    if (layer !== "late") return true;
    const d = VN(VS(ha, pts.elF)), nn = VP(d), L = .42 * h, tip = VA(ha, VM(d, L));
    g.fillStyle = "#d9dee3"; g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.moveTo(...VA(ha, VM(nn, .016 * h)));
    if (kind === "scimitar") { g.quadraticCurveTo(...VA(VA(ha, VM(d, L * .6)), VM(nn, .07 * h)), ...tip); g.quadraticCurveTo(...VA(VA(ha, VM(d, L * .55)), VM(nn, .02 * h)), ...VA(ha, VM(nn, -.016 * h))); }
    else { g.lineTo(...VA(tip, VM(nn, .012 * h))); g.lineTo(...VA(tip, VM(d, .04 * h))); g.lineTo(...VA(tip, VM(nn, -.012 * h))); g.lineTo(...VA(ha, VM(nn, -.016 * h))); }
    g.closePath(); g.fill(); g.stroke();
    stick(VA(ha, VM(nn, .045 * h)), VA(ha, VM(nn, -.045 * h)), .014 * h, "#d6a83c");
    return true;
  }
  if (kind === "scimitar") {                           // in its scabbard at the belt
    if (layer !== "front") return true;
    const belt = VA(pts.hip, VM(F.u, .03 * h)), dn = VN([-fc * .8, .6]), end = VA(belt, VM(dn, .34 * h));
    g.strokeStyle = ink; g.lineWidth = .03 * h + ol * 2; g.lineCap = "round"; g.beginPath(); g.moveTo(...belt); g.quadraticCurveTo(...VA(VX(belt, end, .6), [0, .05 * h]), ...end); g.stroke();
    g.strokeStyle = col(c.color || "#5a2e22"); g.lineWidth = .03 * h; g.stroke();
    stick(belt, VA(belt, VM(VN([fc * .8, -.6]), .09 * h)), .02 * h, "#d6a83c");
    return true;
  }
  if (kind === "shield") {
    if (layer !== "late") return true;
    const cen = VA(pts.haF, VM(F.fwd, .02 * h)), R = (c.size || .17) * h, cc = col(c.color || "#a7423a"), rim = col(c.rim || "#d6a83c");
    g.fillStyle = cc; g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.arc(...cen, R, 0, TAU); g.fill(); g.stroke();
    g.strokeStyle = rim; g.lineWidth = R * .12; g.beginPath(); g.arc(...cen, R * .86, 0, TAU); g.stroke();
    if (c.emblem === "sun" || c.emblem === undefined) { g.lineWidth = R * .06; g.beginPath(); for (let i = 0; i < 12; i++) { const a = i / 12 * TAU; g.moveTo(cen[0] + Math.cos(a) * R * .3, cen[1] + Math.sin(a) * R * .3); g.lineTo(cen[0] + Math.cos(a) * R * .62, cen[1] + Math.sin(a) * R * .62); } g.stroke(); }
    if (c.emblem === "star") { g.fillStyle = rim; g.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr2 = i % 2 ? R * .25 : R * .6; g.lineTo(cen[0] + Math.cos(a) * rr2, cen[1] + Math.sin(a) * rr2); } g.closePath(); g.fill(); }
    g.fillStyle = rim; g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.arc(...cen, R * .2, 0, TAU); g.fill(); g.stroke();
    return true;
  }
  if (kind === "scroll" || kind === "book") {
    if (layer !== "late") return true;
    const cen = VA(pts.haF, [fc * .01 * h, -.02 * h]);
    g.strokeStyle = ink; g.lineWidth = ol;
    if (kind === "scroll") {
      g.fillStyle = "#efe2c0"; g.beginPath(); g.roundRect(cen[0] - .03 * h, cen[1] - .08 * h, .06 * h, .16 * h, .02 * h); g.fill(); g.stroke();
      g.fillStyle = "#c2a25f"; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(cen[0], cen[1] + s * .08 * h, .04 * h, .014 * h, 0, 0, TAU); g.fill(); g.stroke(); }
    } else {
      g.fillStyle = col(c.color || "#7d2e33"); g.beginPath(); g.roundRect(cen[0] - .06 * h, cen[1] - .05 * h, .12 * h, .1 * h, .008 * h); g.fill(); g.stroke();
      g.fillStyle = "#f4efe4"; g.fillRect(cen[0] - .055 * h, cen[1] + .035 * h, .11 * h, .012 * h); g.strokeStyle = "#d6a83c"; g.lineWidth = Math.max(1, ol * .6); g.strokeRect(cen[0] - .035 * h, cen[1] - .03 * h, .07 * h, .05 * h);
    }
    return true;
  }
  if (kind === "bow" || kind === "quiver") {
    if (layer !== "back") return true;
    const back = VM(F.fwd, -1), cen = VA(VX(pts.neck, pts.hip, .42), VM(back, .07 * h));
    g.save(); g.translate(...cen);
    if (kind === "quiver") {
      g.rotate(Math.atan2(F.u[1], F.u[0]) + Math.PI / 2 - fc * .35);      // the mouth leans to the back shoulder: the arrows show beside the head
      g.fillStyle = "#c2a25f"; g.strokeStyle = ink; g.lineWidth = ol * .7;
      for (let i = -1; i <= 1; i++) { g.beginPath(); g.moveTo(i * .02 * h, -.13 * h); g.lineTo(i * .02 * h - .015 * h, -.19 * h); g.lineTo(i * .02 * h + .015 * h, -.19 * h); g.closePath(); g.fill(); g.stroke(); }
      g.fillStyle = col(c.color || "#7a4a2a"); g.lineWidth = ol; g.beginPath(); g.roundRect(-.04 * h, -.14 * h, .08 * h, .28 * h, .02 * h); g.fill(); g.stroke();
    } else {
      g.rotate(Math.atan2(F.u[1], F.u[0]) + Math.PI / 2 - fc * .5); g.strokeStyle = ink; g.lineWidth = .02 * h + ol * 2; g.lineCap = "round";
      g.beginPath(); g.moveTo(0, -.22 * h); g.bezierCurveTo(fc * .12 * h, -.15 * h, -fc * .05 * h, -.03 * h, 0, 0); g.bezierCurveTo(-fc * .05 * h, .03 * h, fc * .12 * h, .15 * h, 0, .22 * h); g.stroke();
      g.strokeStyle = col(c.color || "#6b4228"); g.lineWidth = .02 * h; g.stroke();
      g.strokeStyle = "#e9e2d0"; g.lineWidth = Math.max(1, ol * .5); g.beginPath(); g.moveTo(0, -.22 * h); g.lineTo(0, .22 * h); g.stroke();
    }
    g.restore();
    return true;
  }
  return false;
}

// era costume pack, part 2 (2026-11-18): hats bork (Janissary felt hat folding down the back) | fedora | stahlhelm | m1 | fieldcap |
// peaked (officer cap) - each {kind, color, band / badge}; carry axe (held, layer late) | rifle (held across the body, or at: "back").
function hatEra2(f, st, pts, H, kind) {
  const [hx, hy] = pts.head, r = pts.r, fc = st.face, ink = col(f.color), ol = pts.ol;
  g.strokeStyle = ink; g.lineWidth = ol; g.lineJoin = "round";
  if (kind === "bork") {
    const c = col(H.color || "#f4efe4");
    inFace(fc, hx, hy, () => {
      g.fillStyle = c; g.beginPath(); g.moveTo(-r * .7, -r * .5); g.lineTo(-r * .55, -r * 2.2); g.quadraticCurveTo(-r * .2, -r * 2.5, r * .2, -r * 2.25);
      g.quadraticCurveTo(-r * .5, -r * 1.9, -r * 1.2, -r * 1.2); g.quadraticCurveTo(-r * 1.6, -r * .2, -r * 1.35, r * 1.1); g.lineTo(-r * 1.0, r * 1.1); g.quadraticCurveTo(-r * 1.1, -r * .3, -r * .7, -r * .5); g.closePath(); g.fill(); g.stroke();   // the felt folding down the back
      g.beginPath(); g.moveTo(-r * .72, -r * .4); g.lineTo(-r * .55, -r * 2.15); g.lineTo(r * .35, -r * 2.0); g.lineTo(r * .78, -r * .4); g.closePath(); g.fill(); g.stroke();   // the tall front
      g.fillStyle = col(H.band || "#d6a83c"); g.beginPath(); g.roundRect(-r * .95, -r * .66, r * 1.95, r * .3, r * .1); g.fill(); g.stroke();
      g.beginPath(); g.moveTo(r * .1, -r * .66); g.lineTo(r * .02, -r * 1.5); g.lineTo(r * .28, -r * 1.5); g.lineTo(r * .3, -r * .66); g.closePath(); g.fill(); g.stroke();   // the spoon holder at the front
    });
    return true;
  }
  if (kind === "fedora") {
    const c = col(H.color || "#3a3530");
    g.fillStyle = c; g.beginPath(); g.ellipse(hx, hy - r * .55, r * 1.45, r * .26, 0, 0, TAU); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(hx - r * .82, hy - r * .6); g.quadraticCurveTo(hx - r * .9, hy - r * 1.55, hx - r * .25, hy - r * 1.45); g.quadraticCurveTo(hx, hy - r * 1.3, hx + r * .25, hy - r * 1.45);
    g.quadraticCurveTo(hx + r * .9, hy - r * 1.55, hx + r * .82, hy - r * .6); g.closePath(); g.fill(); g.stroke();
    g.fillStyle = col(H.band || "#1a1714"); g.beginPath(); g.roundRect(hx - r * .84, hy - r * .9, r * 1.68, r * .26, r * .05); g.fill();
    return true;
  }
  if (kind === "stahlhelm" || kind === "m1") {
    const c = col(H.color || (kind === "m1" ? "#5d6b45" : "#5f655c"));
    g.fillStyle = c; g.beginPath();
    if (kind === "stahlhelm") { g.moveTo(hx - r * 1.2, hy + r * .05); g.quadraticCurveTo(hx - r * 1.05, hy - r * .3, hx - r * 1.02, hy - r * .55); g.quadraticCurveTo(hx - r * .95, hy - r * 1.55, hx, hy - r * 1.6);
      g.quadraticCurveTo(hx + r * .95, hy - r * 1.55, hx + r * 1.02, hy - r * .55); g.quadraticCurveTo(hx + r * 1.05, hy - r * .3, hx + r * 1.2, hy + r * .05); g.lineTo(hx + r * .9, hy - r * .05); g.quadraticCurveTo(hx, hy - r * .5, hx - r * .9, hy - r * .05); g.closePath(); }
    else { g.moveTo(hx - r * 1.25, hy - r * .42); g.quadraticCurveTo(hx - r * 1.1, hy - r * 1.55, hx, hy - r * 1.58); g.quadraticCurveTo(hx + r * 1.1, hy - r * 1.55, hx + r * 1.25, hy - r * .42); g.quadraticCurveTo(hx, hy - r * .58, hx - r * 1.25, hy - r * .42); g.closePath(); }
    g.fill(); g.stroke();
    g.fillStyle = "rgba(255,255,255,.28)"; g.beginPath(); g.ellipse(hx + LIGHT * r * .4, hy - r * 1.15, r * .3, r * .12, -.3, 0, TAU); g.fill();
    if (kind === "m1" && H.net !== false) { g.save(); g.strokeStyle = shade(c, -.3); g.lineWidth = Math.max(1, ol * .5); g.beginPath(); for (let k = -4; k <= 4; k++) { g.moveTo(hx + k * r * .25, hy - r * .5); g.lineTo(hx + k * r * .15, hy - r * 1.5); } g.stroke(); g.restore(); }
    return true;
  }
  if (kind === "fieldcap" || kind === "peaked") {
    const c = col(H.color || (kind === "peaked" ? "#4a4a3a" : "#7a7f5a"));
    if (kind === "peaked") { g.fillStyle = c; g.beginPath(); g.moveTo(hx - r * .95, hy - r * .55); g.lineTo(hx - r * 1.25, hy - r * 1.15); g.quadraticCurveTo(hx, hy - r * 1.45, hx + r * 1.25, hy - r * 1.15); g.lineTo(hx + r * .95, hy - r * .55); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = col(H.band || "#2a2a2a"); g.beginPath(); g.roundRect(hx - r * .97, hy - r * .78, r * 1.94, r * .24, r * .05); g.fill(); g.stroke(); }
    else { g.fillStyle = c; g.beginPath(); g.moveTo(hx - r * .98, hy - r * .55); g.quadraticCurveTo(hx - r * 1.0, hy - r * 1.35, hx, hy - r * 1.35); g.quadraticCurveTo(hx + r * 1.0, hy - r * 1.35, hx + r * .98, hy - r * .55); g.closePath(); g.fill(); g.stroke(); }
    g.fillStyle = "#1a1a1a"; g.beginPath(); g.ellipse(hx + fc * r * .65, hy - r * .55, r * .55, r * .13, fc * .12, 0, TAU); g.fill(); g.stroke();   // visor
    if (H.badge !== false) { g.fillStyle = col(H.badge || "#d6a83c"); g.beginPath(); g.arc(hx + fc * r * .1, hy - (kind === "peaked" ? r * 1.0 : r * .9), r * .11, 0, TAU); g.fill(); g.stroke(); }
    return true;
  }
  return false;
}
function carryEra2(f, st, pts, layer, c, kind) {
  const F = frameOf(f, st, pts), h = f.h, ink = col(f.color), ol = pts.ol, fc = st.face, ha = pts.haF;
  const stick = (a, b, w, cc) => { g.lineCap = "round"; g.strokeStyle = ink; g.lineWidth = w + ol * 2; g.beginPath(); g.moveTo(...a); g.lineTo(...b); g.stroke(); g.strokeStyle = col(cc); g.lineWidth = w; g.stroke(); };
  if (kind === "axe") {
    if (layer !== "late") return true;
    const d = VN(VS(ha, pts.elF)), nn = VP(d), top = VA(ha, VM(d, .38 * h)), bot = VA(ha, VM(d, -.06 * h));
    stick(bot, top, .02 * h, "#7a5a34");
    const bc = VA(top, VM(d, -.05 * h)), s = fc * (nn[0] >= 0 ? 1 : -1);
    g.fillStyle = col(c.color || "#c9d2da"); g.strokeStyle = ink; g.lineWidth = ol; g.beginPath(); g.moveTo(...VA(bc, VM(d, .04 * h))); g.quadraticCurveTo(...VA(VA(bc, VM(nn, s * .12 * h)), VM(d, .07 * h)), ...VA(VA(bc, VM(nn, s * .13 * h)), VM(d, .06 * h)));
    g.lineTo(...VA(VA(bc, VM(nn, s * .13 * h)), VM(d, -.07 * h))); g.quadraticCurveTo(...VA(VA(bc, VM(nn, s * .1 * h)), VM(d, -.04 * h)), ...VA(bc, VM(d, -.03 * h))); g.closePath(); g.fill(); g.stroke();
    return true;
  }
  if (kind === "rifle") {
    const onBack = c.at === "back";
    if (onBack ? layer !== "back" : layer !== "front") return true;
    let a, b;
    if (onBack) { const back = VM(F.fwd, -1), cen = VA(VX(pts.neck, pts.hip, .45), VM(back, .06 * h)); a = VA(cen, [-fc * .16 * h, -.22 * h]); b = VA(cen, [fc * .12 * h, .22 * h]); }
    else { a = VA(ha, [fc * .02 * h, .12 * h]); b = VA(ha, [fc * .24 * h, -.36 * h]); }
    const d = VN(VS(b, a));
    stick(a, VA(a, VM(VS(b, a), .38)), .04 * h, c.color || "#6b4228");      // stock
    stick(VA(a, VM(VS(b, a), .38)), b, .018 * h, "#2a2a2a");                  // barrel
    stick(VA(a, VM(VS(b, a), .4)), VA(a, VM(VS(b, a), .7)), .03 * h, c.color || "#6b4228");
    return true;
  }
  return false;
}
