/* Kenyset text preset 34 - "Fade up by line, snap-and-settle"
 * Rebuilt from the original preset (decoded numbers only).  GSAP 3 only.
 * IN animation only: the preset has no OUT part, the text stays settled until t0 + dur.
 *
 * After Effects original (comp 1920x1080 @ 30 fps), Animator 1, one Range Selector, nothing else:
 *   Based On lines, units percent, Start 0, End 100, Offset keyed -100 (0 s) -> +100 (1.433333 s = 43 frames),
 *   both keys linear; Mode add, Amount 100 %, Shape Ramp Up, Ease High -50, Ease Low +100, randomize off.
 *   Properties at FULL selection: Position (0, 50, 0) px, Opacity 0 %.
 *
 * Selection of line i (0-based) of N, offset O (percent), window [s, e] = [Start + O, End + O]:
 *   r = clamp((c - s) / (e - s), 0, 1), c = 100 (i + 0.5) / N      (Ramp Up sampled at the line centre)
 *   a = E(r),  E = cubic-bezier(x1, y1, x2, y2) on r with lottie-web's Ease Low / Ease High mapping:
 *       Ease Low  > 0: x1 = low/100,      y1 = 0   | <= 0: x1 = 0, y1 = -low/100
 *       Ease High > 0: x2 = 1 - high/100, y2 = 1   | <= 0: x2 = 1, y2 = 1 + high/100
 *     -> here E = cubic-bezier(1, 0, 1, 0.5)
 *   y = 50 px * a  (-> 0.3125 em, 160 AE px = 1 em),   opacity = 1 - a
 * With O linear in time each line's own reveal lasts 0.716667 s and, over time, eases as
 * 1 - E(1 - p) = cubic-bezier(0, 0.5, 0, 1): about half visible on the first frame, then a long soft settle.
 * Line i starts at T (i + 0.5) / (2N) and ends T/2 later (T = 1.433333 s); natural IN = T (1 - 1/(4N)).
 *
 * Seek-safe: no callbacks, no real time, no randomness.  Every value is a pure function of timeline time,
 * computed in one custom ease per unit (ratio = 1 - selection) over a fromTo from the full-selection state.
 *
 * Optional o params (defaults = the preset): based_on ("lines" | "words" | "characters" |
 * "characters_excluding_spaces"), ref_px (160 AE px per em), rise_em (50 / ref_px = 0.3125), shift_x_em (0),
 * opacity (0 %), sweep_s (1.433333), offset_from (-100), offset_to (100), start (0), end (100), amount (100),
 * ease_high (-50), ease_low (100), ease_model ("lottie" | "hermite"), sample ("center" | "average"),
 * trim_lead (false: keep AE's wait before the first line moves).  color / accent / align are host styling.
 */
function ks_34(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { return (typeof v === "number" && isFinite(v)) ? v : d; };
  var clamp = function (v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); };
  if (!tl || !root || !(dur > 0)) return tl;
  t0 = num(t0, 0);

  // ---- decoded preset values ----------------------------------------------------------------------
  var REF = Math.max(1, num(o.ref_px, 160));         // 90 px text in a 1080 frame x 1920/1080 (comp width)
  var size = num(o.size_px, 96);
  var DY = num(o.rise_em, 50 / REF) * size;          // px at full selection, + = down (AE Position y 50)
  var DX = num(o.shift_x_em, 0) * size;              // AE Position x 0
  var OP = clamp(num(o.opacity, 0), 0, 100) / 100;   // AE Opacity 0 % at full selection
  var T = Math.max(1e-3, num(o.sweep_s, 1.433333));  // Offset key 1 -> key 2 (43 frames @ 30 fps)
  var OF0 = num(o.offset_from, -100), OF1 = num(o.offset_to, 100);
  var S0 = num(o.start, 0), E0 = num(o.end, 100);
  var SMIN = Math.min(S0, E0), SMAX = Math.max(S0, E0), W = SMAX - SMIN;
  var AMT = num(o.amount, 100) / 100;
  var EH = clamp(num(o.ease_high, -50), -100, 100);
  var EL = clamp(num(o.ease_low, 100), -100, 100);
  var HERMITE = o.ease_model === "hermite";
  var AVG = o.sample === "average";
  var basedOn = String(o.based_on || "lines");

  // ---- units ----------------------------------------------------------------------------------------
  var arr = function (nl) { return Array.prototype.slice.call(nl); };
  var blank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var leaves = function (el) {                       // what gets the transform: chars > words > the unit
    var c = arr(el.querySelectorAll(".ch"));
    if (c.length) return c;
    var w = arr(el.querySelectorAll(".wd"));
    return w.length ? w : [el];
  };
  var units = [];
  if (basedOn === "words") {
    arr(root.querySelectorAll(".wd")).forEach(function (w) { if (!blank(w)) units.push(leaves(w)); });
  } else if (basedOn === "characters" || basedOn === "characters_excluding_spaces") {
    arr(root.querySelectorAll(".ch")).forEach(function (c) {
      if (basedOn === "characters" || !blank(c)) units.push([c]);
    });
  } else {
    arr(root.querySelectorAll(".ln")).forEach(function (l) { units.push(leaves(l)); });
  }
  if (!units.length) units.push(leaves(root));
  var N = units.length;

  // ---- range shape: Ramp Up + Ease High / Ease Low ---------------------------------------------------
  var x1, y1, x2, y2, mL, mH;
  if (EL > 0) { x1 = EL / 100; y1 = 0; } else { x1 = 0; y1 = -EL / 100; }
  if (EH > 0) { x2 = 1 - EH / 100; y2 = 1; } else { x2 = 1; y2 = 1 + EH / 100; }
  mL = 1 - EL / 100; mH = 1 - EH / 100;             // Hermite end slopes (alternative model)
  var bx = function (t) { var s = 1 - t; return 3 * s * s * t * x1 + 3 * s * t * t * x2 + t * t * t; };
  var by = function (t) { var s = 1 - t; return 3 * s * s * t * y1 + 3 * s * t * t * y2 + t * t * t; };
  var bdx = function (t) { var s = 1 - t; return 3 * s * s * x1 + 6 * s * t * (x2 - x1) + 3 * t * t * (1 - x2); };
  var solveT = function (x) {                        // x(t) = x, monotone on [0, 1] (x1, x2 in [0, 1])
    var lo = 0, hi = 1;
    for (var k = 0; k < 52; k++) { var m = 0.5 * (lo + hi); if (bx(m) < x) lo = m; else hi = m; }
    return 0.5 * (lo + hi);
  };
  // E(r): selection for a ramp value r in [0, 1]
  var shape = function (r) {
    if (r <= 0) return 0;
    if (r >= 1) return 1;
    if (HERMITE) return clamp(r * r * (3 - 2 * r) + mL * r * (1 - r) * (1 - r) - mH * r * r * (1 - r), 0, 1);
    return by(solveT(r));
  };
  // F(r) = integral of E from 0 to r (r in [0, 1]); exact: Hermite closed form, bezier 3-point Gauss-Legendre
  var GL = [[-0.7745966692414834, 0.5555555555555556], [0, 0.8888888888888888], [0.7745966692414834, 0.5555555555555556]];
  var F = function (r) {
    if (HERMITE) {
      var r2 = r * r, r3 = r2 * r, r4 = r3 * r;
      return r3 - r4 / 2 + mL * (r4 / 4 - 2 * r3 / 3 + r2 / 2) + mH * (r4 / 4 - r3 / 3);
    }
    var tb = solveT(r), sum = 0;                     // integral of y(t) x'(t) dt on [0, tb]: degree 5
    for (var g = 0; g < 3; g++) { var tt = 0.5 * tb * (GL[g][0] + 1); sum += GL[g][1] * by(tt) * bdx(tt); }
    return 0.5 * tb * sum;
  };
  var F1 = F(1);
  var G = function (u) { return u <= 0 ? 0 : (u >= 1 ? F1 + (u - 1) : F(u)); };   // E clamped outside [0, 1]

  // ---- selection of unit i at preset time tau (seconds after the layer's start) ---------------------
  var H = AVG ? 50 / N : 0;                          // half a unit, in percent (average sampling only)
  var offsetAt = function (tau) { return OF0 + (OF1 - OF0) * clamp(tau / T, 0, 1); };   // linear keys
  var selection = function (i, tau) {
    var O = offsetAt(tau), s = SMIN + O, e = SMAX + O, c = 100 * (i + 0.5) / N, a;
    if (W <= 1e-9) {
      a = c >= e ? 1 : 0;
    } else if (!AVG) {
      a = shape((c - s) / W);
    } else {
      var ulo = (c - H - s) / W, uhi = (c + H - s) / W;
      a = (G(uhi) - G(ulo)) / (uhi - ulo);
    }
    return clamp(a * AMT, -1, 1);                    // one selector, Mode add onto 0
  };

  // ---- when anything moves: per-unit change interval in preset time --------------------------------
  var lead = T, natural = 0;
  if (OF1 !== OF0) {
    for (var i = 0; i < N; i++) {
      var c = 100 * (i + 0.5) / N;
      var oa = c - H - SMAX, ob = c + H - SMIN;       // offsets between which unit i is partly selected
      var ta = T * (oa - OF0) / (OF1 - OF0), tb = T * (ob - OF0) / (OF1 - OF0);
      var lo = clamp(Math.min(ta, tb), 0, T), hi = clamp(Math.max(ta, tb), 0, T);
      if (hi > lo) { if (lo < lead) lead = lo; if (hi > natural) natural = hi; }
    }
  }
  var base = (o.trim_lead === true && natural > lead) ? lead : 0;
  var span = natural - base;                        // preset seconds that are played

  // ---- states and tweens ----------------------------------------------------------------------------
  // from = full selection (a = 1), to = rest (a = 0); GSAP ratio = 1 - a, so any a(t) is reproduced.
  var fromState = function () { var v = { y: DY, opacity: OP }; if (DX) v.x = DX; return v; };
  var stateAt = function (a) {
    var v = { y: DY * a, opacity: clamp(1 - (1 - OP) * a, 0, 1) };
    if (DX) v.x = DX * a;
    return v;
  };
  if (!(span > 1e-6)) {                              // nothing animates: hold the selector's state
    units.forEach(function (els, i) { tl.set(els, stateAt(selection(i, T)), t0); });
    return tl;
  }
  var Win = Math.max(1 / 240, Math.min(dur * 0.45, span));   // IN must end by min(dur * 0.45, natural)
  units.forEach(function (els, i) {
    var ease = function (p) { return 1 - selection(i, base + clamp(p, 0, 1) * span); };
    var to = { y: 0, opacity: 1, duration: Win, ease: ease, immediateRender: true };
    if (DX) to.x = 0;
    tl.fromTo(els, fromState(), to, t0);
  });
  return tl;
}
