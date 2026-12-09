/* Kenyset text preset 28 - "Eased grow-from-zero rise by letter, shuffled"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * 28 is the FIRST family-B file the creator saved (XMP 2026-09-03 22:54:48; 27 follows at
 * 22:58:09, 24 at 23:02:16, 23 at 23:03:01). A byte diff against 24 (same 42 784 B layout) finds
 * only these changes:
 *   byte 5624   Range Selector "Random Seed" cdat 20 (24: 0)
 *   byte 6278   Expression Amount tdb4 +74: 0x4e (24: 0x54; differs in every B preset, not decoded)
 *   byte 7578   Position cdat (0, 60, 0) (24: 0, 0, 0)
 *   byte 7884   Scale cdat (0, 0, 0) (24: 50, 50, 83.3)
 *   byte 35884  Blur cdat (10, 10) (24: 34, 34)
 *   XMP block   save time and document IDs.
 * Against 27 it differs in Ease High (50; 27: -100), Randomize Order (on; 27: off) + seed 20,
 * Scale (0; 27: 50) and Rotation (0; 27: 38). The spring expression is byte-identical.
 *
 * After Effects original (AE 2026, saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, 60, 0) px (60 px DOWN), Scale (0, 0, 0) % (z ignored: flat glyphs),
 *     Opacity 0 %, Blur (10, 10) px, Rotation 0 (added to the animator but a no-op)
 *   Selector 1  Range Selector: Based On characters, Shape ramp up, Ease High 50 / Ease Low 100,
 *               Start 0, End 100, Offset -100 -> 100 linear over 0.816667 s (49 frames @ 60 fps),
 *               Amount 100 %, Mode add, Randomize Order ON, Random Seed 20
 *   Selector 2  Expression Selector (SWITCHED OFF, see below): Based On characters (the file has NO Mode property for it),
 *               Amount =  u = (time - inPoint) - Slider * textIndex
 *                         u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)  : value (static 100 %)
 *               returned as [s, s] (x and y amount equal).
 *               Slider = effect("Slider Control")("Slider"). Preset 28 does NOT add that effect;
 *               preset 16 (Slider Control only) adds it at 0.08 s, the default used here.
 *   SWITCHED OFF in the file: the Expression Selector's group tdsb flag word is 00000000 (enabled
 *   bit clear; json "enabled": false). AE does not render a switched-off selector, so preset 28
 *   plays Range Selector 1 ALONE: an eased sweep, no spring, no overshoot. That is the default
 *   here (o.selector "range"). Decoder confidence: "tdsb bit 0x1 = enabled" is a strong
 *   inference (aep_parser's TdsbChunk layout), not checked against an AE render.
 *   The spring is kept as an OPT-IN only (in AE it needs preset 16's Slider and the selector
 *   switched back on): o.selector = "expression" (the expression never reads selectorValue, so
 *   its result replaces the range selection) or "intersect" (expression x range; alias
 *   range_mix / use_range = true). Which of the two AE would do is not verified.
 *   Randomize Order (on, seed 20) lives in the Range Selector, so with the range selector driving
 *   (the default) the letters arrive in a seeded SHUFFLED order. o.shuffle_kicks = true (NOT AE)
 *   also feeds the shuffled order to the opt-in spring's kicks.
 *
 * Randomize Order: AE's own shuffle generator is not documented. The rebuild ranks the textIndex
 * slots (spaces included, Based On characters) by a seeded 32-bit integer hash of (slot, seed)
 * (Math.imul mixing, same hash as 24, no Math.random), so every render and every seek gives the
 * same order. Seed 20 is the preset value; any other o.seed gives another fixed order.
 *
 * Per character (selection a = the Range Selector's 0..1 by default; in the opt-in expression modes
 *   a = Amount / 100, clamped to the valid -1..1, a < 0 = overshoot):
 *   scale   = 1 - a                  (AE lerp 100 % -> 0 %; a < 0 = grows past 100 %, peak 140.7 %)
 *   y       = 0.17578 em * a         (AE Position y 60 px; a < 0 = overshoot UPWARD, peak -0.0716 em)
 *   opacity = clamp(1 - a, 0, 1)
 *   blur    = 0.008789 em * max(a, 0) (AE blurriness 10 px x 0.3 = CSS sigma, lottie-web factor)
 *   AE px -> em: 3840 comp fitted to a 1080-wide frame (x 1080/3840) / 96 px reference text size
 *   = 1 em per 341.3 AE px (same scale as 04 / 09 / 10 / 20 / 22 / 23 / 24).
 *
 * Interface: ks_28(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: delay (opt-in expression modes only: s per textIndex, 0.08 = preset 16's Slider), amp (150 %), freq (2.5 Hz), decay (7 /s),
 * scale_from (0), rise_em (0.17578), shift_em (0), rotate (0 deg), blur_em (0.008789),
 * origin ("50% 80%"), count_spaces (true), clamp (true), min_stagger (0.35),
 * selector ("range" = the AE look | "expression" | "intersect"), range_mix (false), ease_high (50),
 * ease_low (100), range_s (0.816667), randomize (true), seed (20), shuffle_kicks (false).
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * No OUT part in this preset: the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_28(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { v = +v; return (v === v && v !== Infinity && v !== -Infinity) ? v : d; };
  if (!root) return tl;
  t0 = num(t0, 0);
  dur = num(dur, 0);

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var AE_PX_PER_EM = 3840 / 1080 * 96;                  // 341.33 AE px = 1 em of o.size_px
  var SIZE = num(o.size_px, 96);
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.08)));          // Slider Control "Slider" (s per textIndex)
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
  var MODE = o.selector === "expression" ? "expression"   // opt-in: the switched-off spring
    : ((o.selector === "intersect" || o.range_mix || o.use_range === true) ? "intersect" : "range");
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.816667)); // range offset key 2 (49 f @ 60 fps)
  var EASE_HIGH = num(o.ease_high, 50), EASE_LOW = num(o.ease_low, 100);
  var RANDOMIZE = o.randomize !== false;                // Range Selector "Randomize Order" = on
  var SEED = Math.round(num(o.seed, 20));               // "Random Seed" = 20
  var SHUFFLE_KICKS = o.shuffle_kicks === true;         // NOT AE: shuffled order for the spring too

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
  var nSlots = Math.max(idx, units[units.length - 1].i); // textTotal the range selector divides by

  // ---- Randomize Order: seeded permutation of the textIndex slots (deterministic) ---------------
  function hash01(j) {                                   // 32-bit integer mix (murmur3 fmix32)
    var x = Math.imul(j | 0, 0x9E3779B1) ^ Math.imul((SEED | 0) + 0x632BE5AB, 0x85EBCA77);
    x ^= x >>> 16; x = Math.imul(x, 0x85EBCA6B);
    x ^= x >>> 13; x = Math.imul(x, 0xC2B2AE35);
    x ^= x >>> 16;
    return (x >>> 0) / 4294967296;
  }
  var rankOf = [];                                       // rankOf[textIndex] = place in the sweep
  if (RANDOMIZE) {
    var order = [];
    for (var j = 1; j <= nSlots; j++) order.push({ j: j, h: hash01(j) });
    order.sort(function (a, b) { return (a.h - b.h) || (a.j - b.j); });
    for (var q = 0; q < order.length; q++) rankOf[order[q].j] = q + 1;
  }
  units.forEach(function (un) {
    un.r = RANDOMIZE ? rankOf[un.i] : un.i;              // range selector position (1-based)
    un.k = SHUFFLE_KICKS ? un.r : un.i;                  // expression kick index (AE: textIndex)
  });
  var kMax = 0;
  units.forEach(function (un) { if (un.k > kMax) kMax = un.k; });

  // ---- fit the IN into min(dur * 0.45, natural length) -----------------------------------------
  // expression: natural = last character's kick + spring. Too long -> shrink the stagger first
  // (down to MIN_STAGGER of the original), then play stagger and spring faster together.
  // range: natural = the moment the sweep has fully released the last character,
  //   RANGE_S x (1 + (c - 0.5) / N) / 2 (c = the highest shuffled place a drawn letter holds);
  //   too long -> the whole sweep plays faster (kr), so that character lands exactly at t0 + W.
  var rMax = 0;                                          // last sweep place held by a drawn letter
  units.forEach(function (un) { if (un.r > rMax) rMax = un.r; });
  var natRange = RANGE_S * (1 + (rMax - 0.5) / nSlots) / 2;
  var natural = MODE === "range" ? natRange : DELAY * kMax + T;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  var D = DELAY, kb = 1;
  if (MODE !== "range" && natural > W + 1e-9) {
    var D1 = (W - T) / kMax;
    if (DELAY > 0 && D1 >= DELAY * MIN_STAGGER) {
      D = D1;
    } else {
      kb = W / (DELAY * MIN_STAGGER * kMax + T);
      D = DELAY * MIN_STAGGER * kb;
    }
  }
  var kr = Math.min(MODE === "range" ? 1 : kb, W / natRange); // range sweep time scale

  // ---- selection helpers (t = seconds after t0, video time) ------------------------------------
  function exprAmount(t, k) {                            // Expression Selector Amount / 100
    var u = (t - D * k) / kb;                            // preset seconds since this char's kick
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
  function rangeSel(t, r) {                              // Range Selector 1, ramp up, unit centre
    var p = Math.min(Math.max(t / (kr * RANGE_S), 0), 1);
    var off = -100 + 200 * p;                            // offset keys -100 -> 100, linear
    var x = (r - 0.5) / nSlots - off / 100;              // (centre - start) / (end - start)
    return bezier(x < 0 ? 0 : (x > 1 ? 1 : x), bx1, by1, bx2, by2);
  }

  // ---- tweens: two per character, from t0 to the character's rest time --------------------------
  var risePx = RISE_EM * SIZE;
  var shiftPx = SHIFT_EM * SIZE;
  var blurPx = BLUR_EM * SIZE;
  units.forEach(function (un) {
    var end = MODE === "range"
      ? kr * RANGE_S * (1 + (un.r - 0.5) / nSlots) / 2   // ramp has fully passed this character
      : D * un.k + T * kb;                               // spring has settled
    end = Math.max(end, 1e-3);
    var A = function (p) {
      var t = p * end;
      if (MODE === "range") return rangeSel(t, un.r);
      var a = exprAmount(t, un.k);
      return MODE === "intersect" ? a * rangeSel(t, un.r) : a;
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
    if (blurPx > 0) { vf.filter = "blur(" + blurPx.toFixed(3) + "px)"; vt.filter = "blur(0px)"; }
    vt.duration = end;
    vt.immediateRender = true;
    vt.ease = function (p) { if (p >= 1) return 1; var v = 1 - A(p); return v < 0 ? 0 : (v > 1 ? 1 : v); };
    tl.fromTo(un.el, vf, vt, t0);
    if (blurPx > 0) tl.set(un.el, { filter: "none" }, t0 + end);   // drop the filter layer at rest
  });
  return tl;
}
