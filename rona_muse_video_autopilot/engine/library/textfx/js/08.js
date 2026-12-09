/* Kenyset text preset 08 - "Snap blur slide-in by word, from the right"
 *
 * Rebuilt from the original preset's decoded bytes (nothing executed).
 * After Effects original: comp 3840x3840 @ 60 fps, one Text Animator.
 *   Animator 1 properties (= the state of a word at FULL selection):
 *     Position [94, 0] AE px (to the right), Opacity 0 %, Blur [15, 15] AE px.
 *     Scale [100, 100] and Rotation 0 are no-ops (Scale z 128.2 is ignored on 2-D text).
 *   Selector 1  Range Selector, Based On words, Offset -100 -> 100 linear in 0.7167 s,
 *               ramp up, ease high -100 / ease low 100, mode add, amount 100.
 *   Selector 2  Expression Selector (SWITCHED OFF, see below), Based On words (no Mode property):
 *               u = (time - inPoint) - delay * textIndex      (textIndex is 1-based)
 *               u >= 0 : amount = 150 * cos(2.5 * 2PI * u) / exp(7 * u)   [s, s] %
 *               u <  0 : amount = value = 100 % (fully selected)
 *               delay = effect("Slider Control")("Slider"); 08 does not ship that
 *               effect - it comes from companion preset 16 (Slider = 0.08 s).
 *   SWITCHED OFF in the file: the Expression Selector's group tdsb flag word is 00000000 (enabled
 *   bit clear; json "enabled": false). AE does not render a switched-off selector, so preset 08
 *   plays Range Selector 1 ALONE: no spring, no overshoot. That is the default here
 *   (o.selector "range"). Decoder confidence: "tdsb bit 0x1 = enabled" is a strong inference
 *   (aep_parser's TdsbChunk layout), not checked against an AE render.
 *   The spring is kept as an OPT-IN only (in AE it needs preset 16's Slider and the selector
 *   switched back on): o.selector = "expression" (the expression never reads selectorValue, so
 *   its result replaces the range selection) or "intersect" (expression x range; alias
 *   range_mix / use_range = true). Which of the two AE would do is not verified.
 *
 * Default (range) per word w of n (1-based over all lines), R = 0.716667 s:
 *   ramp position r = (w - 0.5) / n - offset / 100, offset = -100 + 200 t / R (clamped 0..1)
 *   selection a = cubic-bezier(1, 0, 1, 0)(r)   (Ease Low 100 -> x1, Ease High -100 -> y2 = 0,
 *   lottie-web mapping) -> each word moves from t = (w - 0.5) / n x R / 2 for R / 2 = 0.358 s and,
 *   seen over time, SNAPS: half of the move in the first 1 % of its window, 85 % after 10 %,
 *   then a slow glide into place (cubic-bezier(0, 1, 0, 1)).
 *   x       = +0.2754 em * a          (from the right; a < 0 = overshoot left, opt-in spring only)
 *   opacity = clamp(1 - a, 0, 1)
 *   blur    = max(0, a) * 0.0132 em   (CSS blur sigma)
 *   AE px -> em: x 1080/3840 (3840 comp fit to a 1080-wide frame) / 96 px reference
 *   text size; AE blur -> CSS sigma x 0.3 (lottie-web's blurriness-to-sigma factor).
 *
 * Interface: ks_08(tl, root, t0, dur, o) - tl = paused GSAP 3 timeline in video seconds,
 * root holds .ln > .wd > .ch spans, o = {color, accent, size_px, align, ...}.
 * Optional o params (defaults = the preset): selector ("range" = the AE look | "expression" |
 * "intersect"), range_s (0.716667), ease_high (-100), ease_low (100), travel_em (0.2754),
 * blur_em (0.0132); opt-in expression modes only: delay (s per word, 0.08 = preset 16's Slider),
 * amp (150 %), freq (2.5 Hz), decay (7 /s), min_stagger (0.35 = share of the per-word delay kept
 * before the spring itself is time-compressed).
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 * Every value is a GSAP custom ease function (value = from + (to - from) * ease(p)), so every
 * seek time is exact: no onUpdate, no Math.random, no real time.
 * No OUT part in this preset: the text holds, settled, until t0 + dur.
 */
function ks_08(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) {
    if (v === undefined || v === null || v === '') return d;
    v = +v;
    return isFinite(v) ? v : d;
  };
  var size = num(o.size_px, 96);
  if (!(size > 0)) size = 96;
  var AE_EM = 1080 / 3840 / 96;                            // AE comp px -> em of o.size_px

  var travel = num(o.travel_em, 94 * AE_EM) * size;        // px, x offset at full selection
  var blurPx = Math.max(0, num(o.blur_em, 15 * 0.3 * AE_EM) * size); // px, CSS blur sigma
  var delay = Math.max(0, num(o.delay, num(o.stagger, 0.08)));             // s per word (Slider Control, preset 16)
  var amp = num(o.amp, num(o.amplitude, 150)) / 100;                         // selection at u = 0 (1 = 100 %)
  var freq = Math.max(0, num(o.freq, 2.5));                // Hz
  var decay = Math.max(0.001, num(o.decay, 7));            // 1/s
  var minStagger = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var MODE = o.selector === "expression" ? "expression"   // opt-in: the switched-off spring
    : ((o.selector === "intersect" || o.range_mix === true || o.use_range === true) ? "intersect" : "range");
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.716667)); // Range Selector offset key 2 (s)
  var EASE_HIGH = num(o.ease_high, -100), EASE_LOW = num(o.ease_low, 100);

  // one word's natural length: until the envelope amp * exp(-decay * u) is under 1 %
  // (ln(150) / 7 = 0.716 s)
  var settle = Math.max(0.05, Math.log(Math.max(Math.abs(amp) / 0.01, 1.01)) / decay);
  var TAU = 2 * Math.PI;
  var raw = function (u) { return amp * Math.cos(freq * TAU * u) * Math.exp(-decay * u); };
  var tail = raw(settle);                                  // ~0.25 %, faded out linearly -> exact rest at p = 1

  // selection (-1..1) at progress p (0..1) of one word's IN
  var sel = function (p) {
    var s = raw(p * settle) - p * tail;
    return s > 1 ? 1 : (s < -1 ? -1 : s);                  // AE keeps a selection inside -100..100 %
  };
  // Based On = words; textIndex counts words through all lines in reading order
  var pick = function (q) { return Array.prototype.slice.call(root.querySelectorAll(q)); };
  var units = pick('.wd');
  if (!units.length) units = pick('.ln');
  if (!units.length) units = [root];
  var n = units.length;

  // ---- Range Selector 1 (the only selector AE renders): Based On words, ramp up -------------------
  function bezier(x, x1, y1, x2, y2) {                     // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, q = x;
    for (var it = 0; it < 40; it++) {
      var bx = 3 * (1 - q) * (1 - q) * q * x1 + 3 * (1 - q) * q * q * x2 + q * q * q - x;
      if (Math.abs(bx) < 1e-7) break;
      if (bx > 0) hi = q; else lo = q;
      var dd = 3 * (1 - q) * (1 - q) * x1 + 6 * (1 - q) * q * (x2 - x1) + 3 * q * q * (1 - x2);
      var nx = (dd > 1e-6) ? q - bx / dd : (lo + hi) / 2;
      q = (nx > lo && nx < hi) ? nx : (lo + hi) / 2;
    }
    return 3 * (1 - q) * (1 - q) * q * y1 + 3 * (1 - q) * q * q * y2 + q * q * q;
  }
  // AE Ease Low / Ease High -> selection = bezier(ramp) (lottie-web mapping):
  // low 100 / high -100 -> cubic-bezier(1, 0, 1, 0); seen as a reveal over time: (0, 1, 0, 1) = a snap
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;

  // ---- timing ------------------------------------------------------------------------------------
  // range (default): word w (1-based) moves from (w - 0.5) / n x RANGE_S / 2 for RANGE_S / 2;
  //   natural = RANGE_S x (1 + (n - 0.5) / n) / 2; too long -> the whole sweep plays faster (kr).
  // expression (opt-in): the last word (textIndex n) starts at delay * n and settles `settle` later.
  var natRange = RANGE_S * (1 + (n - 0.5) / n) / 2;
  var natExpr = delay * n + settle;
  var natural = MODE === "range" ? natRange : natExpr;
  if (!(dur > 0)) dur = natural / 0.45;
  var budget = Math.min(dur * 0.45, natural);
  var d = delay;                                           // stagger actually used
  var k = 1;                                               // time scale of the spring (1 = AE speed)
  if (MODE !== "range" && natural > budget + 1e-9) {
    if (budget - settle >= delay * minStagger * n) {
      d = (budget - settle) / n;                           // shorten the stagger first
    } else {
      k = budget / (delay * minStagger * n + settle);      // then speed the whole IN up
      d = delay * minStagger * k;
    }
  }
  var len = settle * k;
  var kr = Math.min(MODE === "range" ? 1 : k, budget / natRange); // range sweep time scale
  function rangeSel(t, w) {                                // selection of word w at t s after t0
    var pp = Math.min(Math.max(t / (kr * RANGE_S), 0), 1);
    var off = -100 + 200 * pp;                             // offset keys -100 -> 100, linear
    var r = (w - 0.5) / n - off / 100;                     // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }
  function exprSel(t, w) {                                 // opt-in spring of word w at t s after t0
    var u = t - d * w;
    if (u < 0) return 1;                                   // else { value } -> static 100 %
    return u >= len ? 0 : sel(u / len);
  }

  // one fromTo per property group; S(p) = selection at progress p of [start, start + length]
  function tweens(el, start, length, S) {
    var eX = function (p) { return p >= 1 ? 1 : 1 - S(p); };          // >1 = overshoot left (spring)
    var eOpa = function (p) {
      if (p >= 1) return 1;
      var v = 1 - S(p);
      return v < 0 ? 0 : (v > 1 ? 1 : v);                  // AE clamps opacity to 0..100 %
    };
    var eBlur = function (p) {
      if (p >= 1) return 1;
      var v = S(p);
      return 1 - (v > 0 ? (v > 1 ? 1 : v) : 0);            // blur cannot go negative
    };
    tl.fromTo(el, { x: travel }, { x: 0, duration: length, ease: eX, immediateRender: true }, start);
    tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: length, ease: eOpa, immediateRender: true }, start);
    if (blurPx > 0.001) {
      tl.fromTo(el, { filter: 'blur(' + blurPx.toFixed(3) + 'px)' },
        { filter: 'blur(0px)', duration: length, ease: eBlur, immediateRender: true }, start);
      tl.set(el, { filter: 'none' }, start + length);      // drop the filter layer once settled
    }
  }

  units.forEach(function (el, i) {
    var w = i + 1;                                         // textIndex / word number, 1-based
    if (MODE === "expression") {
      // before t0 + d * w the word is fully selected: invisible, 0.275 em right, blurred
      tweens(el, t0 + d * w, len, sel);
      return;
    }
    var endR = Math.max(1e-3, kr * RANGE_S * (1 + (w - 0.5) / n) / 2);
    var end = MODE === "intersect" ? Math.max(1e-3, Math.min(endR, d * w + len)) : endR;
    tweens(el, t0, end, MODE === "intersect"
      ? function (p) { return exprSel(p * end, w) * rangeSel(p * end, w); }
      : function (p) { return rangeSel(p * end, w); });
  });
  return tl;
}
