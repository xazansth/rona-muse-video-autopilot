/* Kenyset text preset 29 - "Fast spring pop from zero by letter"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * Structure family A: like 21, the file CARRIES its own Slider Control effect (Slider = 0.02 s),
 * so the expression works as soon as the preset is applied. Not byte-identical to any preset.
 * A byte diff against preset 21's original file (same 45 284 B layout) finds only these changes:
 *   byte 6570   Expression Amount tdb4 +74: 0x50 (21: 0x40; differs between presets, not decoded)
 *   byte 7807   Position y cdat 60 (21: 71)
 *   byte 8104+  Scale cdat (0, 0, 0) (21: 80, 80, 160)
 *   byte 9618   Rotation cdat 0 (21: 54)
 *   byte 36104+ Blur cdat (10, 10) (21: 18, 18)
 *   byte 39590 / 40466  Slider stored value + cdat 0.02 (21: 0.03)
 *   XMP block   save time and document IDs.
 * Against 28 (same motion values) it differs only in the Range Selector's Randomize Order (29: off,
 * 28: on, seed 20) and in carrying the Slider (28 relies on preset 16's 0.08 s).
 *
 * After Effects original (AE 2026, saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, 60, 0) px (60 px DOWN), Scale (0, 0, 0) % (z ignored: flat glyphs),
 *     Opacity 0 %, Blur (10, 10) px, Rotation 0 (added to the animator but a no-op)
 *   Selector 1  Range Selector: Based On characters, Shape ramp up, Ease High 50 / Ease Low 100,
 *               Start 0, End 100, Offset -100 -> 100 linear over 0.816667 s (49 frames @ 60 fps),
 *               Amount 100 %, Mode add, Randomize Order off
 *   Selector 2  Expression Selector: Based On characters (the file has NO Mode property for it),
 *               Amount =  u = (time - inPoint) - Slider * textIndex
 *                         u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)  : value (static 100 %)
 *               returned as [s, s] (x and y amount equal).
 *               Slider = effect("Slider Control")("Slider") = 0.02 s, carried by THIS preset.
 *   The expression never reads selectorValue, so its result REPLACES the selection the Range
 *   Selector built (same reading as 03 / 04 / 09 / 10 / 11 / 21 / 22 / 28): the sweep does not show.
 *   o.selector = "range" plays the Range Selector alone (Ease High 50 / Low 100 visible),
 *   o.selector = "intersect" (or o.range_mix = true) multiplies the two selectors.
 *
 * Per character (selection a = Amount / 100, clamped to the property's valid -1..1):
 *   scale   = 1 - a                   (AE lerp 100 % -> 0 %; a < 0 = grows past 100 %, peak 140.7 %)
 *   y       = +0.17578 em * a         (AE Position y 60 px; a < 0 = overshoot UPWARD, peak -0.0716 em)
 *   opacity = clamp(1 - a, 0, 1)      (AE Opacity is clamped to 0..100 %)
 *   blur    = 0.008789 em * max(a, 0) (AE blurriness 10 px x 0.3 = CSS sigma, lottie-web factor)
 *   AE px -> em: 3840 comp fitted to a 1080-wide frame (x 1080/3840) / 96 px reference text size
 *   = 1 em per 341.3 AE px (same scale as 04 / 09 / 10 / 13 / 21 / 22 / 28).
 *
 * Interface: ks_29(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: delay (s per textIndex, 0.02), amp (150 %), freq (2.5 Hz), decay (7 /s),
 * scale_from (0), rise_em (0.17578, + = starts below), shift_em (0), rotate (0 deg),
 * blur_em (0.008789), origin ("50% 80%"), count_spaces (true), clamp (true), min_stagger (0.35),
 * selector ("expression" | "range" | "intersect"), range_mix (false), ease_high (50),
 * ease_low (100), range_s (0.816667).
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * No OUT part in this preset: the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_29(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { v = +v; return (v === v && v !== Infinity && v !== -Infinity) ? v : d; };
  if (!root) return tl;
  t0 = num(t0, 0);
  dur = num(dur, 0);

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var AE_PX_PER_EM = 3840 / 1080 * 96;                  // 341.33 AE px = 1 em of o.size_px
  var SIZE = num(o.size_px, 96);
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.02)));          // Slider Control "Slider" (s per textIndex)
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                      // expression amplitude 150 %
  var FREQ = Math.max(0.01, num(o.freq, 2.5));          // Hz
  var DECAY = Math.max(0, num(o.decay, 7));             // 1/s
  var SCALE_FROM = num(o.scale_from, 0);                // Scale 0 % (x = y)
  var RISE_EM = num(o.rise_em, 60 / AE_PX_PER_EM);      // Position y +60 px (down) = 0.17578 em
  var SHIFT_EM = num(o.shift_em, 0 / AE_PX_PER_EM);     // Position x 0 px in the preset
  var ROT = num(o.rotate, 0);                           // Rotation 0 deg in the preset
  var BLUR_EM = Math.max(0, num(o.blur_em, 10 * 0.3 / AE_PX_PER_EM)); // Blur 10 px -> 0.008789 em
  var ORIGIN = o.origin || "50% 80%";                   // AE per-character anchor ~ baseline centre
  var COUNT_SPACES = o.count_spaces !== false;          // Based On "Characters" counts spaces
  var CLAMP = o.clamp !== false;                        // Amount valid range -100..100 %
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var MODE = o.selector === "range" ? "range"
    : ((o.selector === "intersect" || o.range_mix || o.use_range === true) ? "intersect" : "expression");
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.816667)); // range offset key 2 (49 f @ 60 fps)
  var EASE_HIGH = num(o.ease_high, 50), EASE_LOW = num(o.ease_low, 100);

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- spring length: end on a zero crossing of the cosine once the next lobe is < 1 % ----------
  // defaults: lobes at 0.173 s (-40.7 %), 0.373 s (+10.0 %), 0.573 s (-2.5 %); rest at 0.700 s
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (Math.abs(AMP) * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;

  // ---- units: AE textIndex over characters (1-based; a space / line break takes one slot) ------
  var lines = root.querySelectorAll(".ln");
  if (!lines.length) lines = [root];
  var units = [], idx = 0, started = false, slotOpen = false;  // slotOpen: last slot was a space
  function space() { if (COUNT_SPACES && started && !slotOpen) { idx++; slotOpen = true; } }
  for (var li = 0; li < lines.length; li++) {
    var words = lines[li].querySelectorAll(".wd");
    if (!words.length) words = [lines[li]];
    for (var wi = 0; wi < words.length; wi++) {
      space();                                           // implied space between words / lines
      var chs = words[wi].querySelectorAll(".ch");
      if (!chs.length) {                                 // no .ch split: the word is one unit
        units.push({ el: words[wi], i: idx + 1 });
        idx += Math.max(1, (words[wi].textContent || "").length);
        started = true; slotOpen = false;
        continue;
      }
      for (var ci = 0; ci < chs.length; ci++) {
        if (/^\s*$/.test(chs[ci].textContent || "")) { space(); continue; } // explicit space span
        idx++;
        started = true; slotOpen = false;
        units.push({ el: chs[ci], i: idx });
      }
    }
  }
  if (!units.length) return tl;
  var nLast = units[units.length - 1].i;                 // textIndex of the last animated character
  var nSlots = Math.max(idx, nLast);                     // textTotal the range selector divides by

  // ---- fit the IN into min(dur * 0.45, natural length) -----------------------------------------
  // expression: natural = last character's kick + spring. Too long -> shrink the stagger first
  // (down to MIN_STAGGER of the original), then play stagger and spring faster together.
  // range: natural = the moment the sweep has fully released the last character,
  //   RANGE_S x (1 + (c - 0.5) / N) / 2 (c = the last character's textIndex);
  //   too long -> the whole sweep plays faster (kr), so that character lands exactly at t0 + W.
  var natRange = RANGE_S * (1 + (nLast - 0.5) / nSlots) / 2;   // the sweep releases the last character
  var natural = MODE === "range" ? natRange : DELAY * nLast + T;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  var D = DELAY, kb = 1;
  if (MODE !== "range" && natural > W + 1e-9) {
    var D1 = (W - T) / nLast;
    if (DELAY > 0 && D1 >= DELAY * MIN_STAGGER) {
      D = D1;
    } else {
      kb = W / (DELAY * MIN_STAGGER * nLast + T);
      D = DELAY * MIN_STAGGER * kb;
    }
  }
  var kr = Math.min(MODE === "range" ? 1 : kb, W / natRange); // range sweep time scale

  // ---- selection helpers (t = seconds after t0, video time) ------------------------------------
  function exprAmount(t, i) {                            // Expression Selector Amount / 100
    var u = (t - D * i) / kb;                            // preset seconds since this char's kick
    if (u < 0) return 1;                                 // else { value } -> static 100 %
    if (u >= T) return 0;
    var a = AMP * Math.cos(2 * Math.PI * FREQ * u) * Math.exp(-DECAY * u);
    return CLAMP ? (a > 1 ? 1 : (a < -1 ? -1 : a)) : a;
  }
  function bezier(x, x1, y1, x2, y2) {                   // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var it = 0; it < 40; it++) {
      var bx = 3 * (1 - s) * (1 - s) * s * x1 + 3 * (1 - s) * s * s * x2 + s * s * s - x;
      if (Math.abs(bx) < 1e-7) break;
      if (bx > 0) hi = s; else lo = s;
      var d = 3 * (1 - s) * (1 - s) * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2);
      var n = (d > 1e-6) ? s - bx / d : (lo + hi) / 2;
      s = (n > lo && n < hi) ? n : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * y1 + 3 * (1 - s) * s * s * y2 + s * s * s;
  }
  // AE Ease Low / Ease High -> selection = bezier(ramp) (lottie-web mapping):
  // low 100 / high 50 -> cubic-bezier(1, 0, 0.5, 1); seen as reveal over time: (0.5, 0, 0, 1)
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  function rangeSel(t, i) {                              // Range Selector 1, ramp up, unit centre
    var p = Math.min(Math.max(t / (kr * RANGE_S), 0), 1);
    var off = -100 + 200 * p;                            // offset keys -100 -> 100, linear
    var r = (i - 0.5) / nSlots - off / 100;              // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }

  // ---- tweens: two per character, from t0 to the character's rest time --------------------------
  var risePx = RISE_EM * SIZE;
  var shiftPx = SHIFT_EM * SIZE;
  var blurPx = Math.round(BLUR_EM * SIZE * 1000) / 1000;  // plain number, no trailing zeros
  units.forEach(function (un) {
    var end = MODE === "range"
      ? kr * RANGE_S * (1 + (un.i - 0.5) / nSlots) / 2   // ramp has fully passed this character
      : D * un.i + T * kb;                               // spring has settled
    end = Math.max(end, 1e-3);
    var A = function (p) {
      var t = p * end;
      if (MODE === "range") return rangeSel(t, un.i);
      var a = exprAmount(t, un.i);
      return MODE === "intersect" ? a * rangeSel(t, un.i) : a;
    };
    // Scale + Position y (+ optional x / rotation): linear in the selection, overshoot allowed
    // (a < 0 -> bigger than 100 % and above the line)
    var sf = { scale: SCALE_FROM, y: risePx, transformOrigin: ORIGIN };
    var st = { scale: 1, y: 0, transformOrigin: ORIGIN, duration: end, immediateRender: true,
      ease: function (p) { return p >= 1 ? 1 : 1 - A(p); } };
    if (shiftPx) { sf.x = shiftPx; st.x = 0; }
    if (ROT) { sf.rotation = ROT; st.rotation = 0; }
    tl.fromTo(un.el, sf, st, t0);
    // Opacity (clamped 0..100 %) + Blur (never negative): both = 1 - max(a, 0) when a <= 1
    var vf = { opacity: 0 }, vt = { opacity: 1 };
    if (blurPx > 0) { vf.filter = "blur(" + blurPx + "px)"; vt.filter = "blur(0px)"; }
    vt.duration = end;
    vt.immediateRender = true;
    vt.ease = function (p) { if (p >= 1) return 1; var v = 1 - A(p); return v < 0 ? 0 : (v > 1 ? 1 : v); };
    tl.fromTo(un.el, vf, vt, t0);
    if (blurPx > 0) tl.set(un.el, { filter: "none" }, t0 + end);   // drop the filter layer at rest
  });
  return tl;
}
