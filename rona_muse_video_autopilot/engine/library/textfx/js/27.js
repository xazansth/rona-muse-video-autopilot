/* Kenyset text preset 27 - "Snap twist-rise by letter"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * A byte diff against 22 (same 42 784 B layout) finds only these changes inside the RIFX body:
 * Position (cdat data @7586) 0, 60, 0 (22: 0, 0, 0), Scale (@7892) 50 / 50 / 83.3 (22: 80/80/160),
 * Rotation (@9406) 38 deg (22: 0), Blur (@35892) 10 / 10 (22: 0), one undecoded byte in the
 * Expression Amount descriptor (tdb4 +74 @6360: 0x38 here, 0x42 in 22, 0x38 in 09), plus the XMP
 * save stamps after the RIFX chunk. Selectors, keys, ease and expression text are byte-identical
 * to 22 (Ease High -100, Offset key 2 at 0.816667 s).
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, 60, 0) px (down), Scale 50 % (z 83.3 ignored, 2-D text), Rotation 38 deg
 *     (clockwise), Opacity 0 %, Blur (10, 10) px
 *   Selector 1  Range Selector: Based On characters, ramp up, Ease High -100 / Ease Low 100,
 *               Offset -100 -> 100 linear over 0.816667 s (49 frames @ 60 fps), Amount 100 %, mode add
 *   Selector 2  Expression Selector (SWITCHED OFF, see below): Based On characters (the file has NO Mode property for it),
 *               Amount =  u = (time - inPoint) - Slider * textIndex
 *                         u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)  : value (static 100 %)
 *               returned as [s, s] (x and y amount equal; z only touches Position z / Scale z,
 *               both inert on 2-D text).
 *               Slider = effect("Slider Control")("Slider"). Preset 27 does NOT add that effect;
 *               preset 16 (Slider Control only) adds it at 0.08 s, the default used here.
 *   SWITCHED OFF in the file: the Expression Selector's group tdsb flag word is 00000000 (enabled
 *   bit clear; json "enabled": false). AE does not render a switched-off selector, so preset 27
 *   plays Range Selector 1 ALONE: an eased sweep, no spring, no overshoot. That is the default
 *   here (o.selector "range"). Decoder confidence: "tdsb bit 0x1 = enabled" is a strong
 *   inference (aep_parser's TdsbChunk layout), not checked against an AE render.
 *   The spring is kept as an OPT-IN only (in AE it needs preset 16's Slider and the selector
 *   switched back on): o.selector = "expression" (the expression never reads selectorValue, so
 *   its result replaces the range selection) or "intersect" (expression x range; alias
 *   range_mix / use_range = true). Which of the two AE would do is not verified.
 *
 * Per character (selection a = the Range Selector's 0..1 by default; in the opt-in expression modes
 *   a = Amount / 100, clamped to the valid -1..1, a < 0 = overshoot):
 *   y        = 0.17578 em * a         (AE Position y 60 px; a < 0 = overshoot UPWARD, peak -0.072 em)
 *   scale    = 1 - 0.50 * a           (AE lerp 100 % -> 50 %; a < 0 = grows past 100 %, peak 120.4 %)
 *   rotation = 38 deg * a             (clockwise; a < 0 = counter-twist, peak -15.5 deg)
 *   opacity  = clamp(1 - a, 0, 1)
 *   blur     = 0.008789 em * max(a, 0) (AE blurriness 10 px x 0.3 = CSS sigma, lottie-web factor)
 *   AE px -> em: 3840 comp fitted to a 1080-wide frame (x 1080/3840) / 96 px reference text size
 *   = 1 em per 341.3 AE px (same scale as 04 / 09 / 10 / 20 / 22).
 *
 * Interface: ks_27(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: delay (opt-in expression modes only: s per textIndex, 0.08 = preset 16's Slider), amp (150 %), freq (2.5 Hz), decay (7 /s),
 * rise_em (0.17578), scale_from (0.50), rotate (38 deg), blur_em (0.008789), origin ("50% 80%"),
 * count_spaces (true), clamp (true), min_stagger (0.35), selector ("range" = the AE look | "expression" | "intersect"),
 * range_mix (false), ease_high (-100), ease_low (100), range_s (0.816667).
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * No OUT part in this preset: the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_27(tl, root, t0, dur, o) {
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
  var RISE_EM = num(o.rise_em, 60 / AE_PX_PER_EM);      // +0.17578 em (down) at full selection
  var SCALE_FROM = num(o.scale_from, 0.50);             // Scale 50 % (x = y)
  var ROT = num(o.rotate, 38);                          // Rotation 38 deg (clockwise)
  var BLUR_EM = Math.max(0, num(o.blur_em, 10 * 0.3 / AE_PX_PER_EM)); // 0.008789 em CSS sigma
  var ORIGIN = o.origin || "50% 80%";                   // AE per-character anchor ~ baseline centre
  var COUNT_SPACES = o.count_spaces !== false;          // Based On "Characters" counts spaces
  var CLAMP = o.clamp !== false;                        // Amount valid range -100..100 %
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var MODE = o.selector === "expression" ? "expression"   // opt-in: the switched-off spring
    : ((o.selector === "intersect" || o.range_mix || o.use_range === true) ? "intersect" : "range");
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.816667)); // range offset key 2 (49 f @ 60 fps)
  var EASE_HIGH = num(o.ease_high, -100), EASE_LOW = num(o.ease_low, 100);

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
    for (var k = 0; k < 40; k++) {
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
  // low 100 / high -100 -> cubic-bezier(1, 0, 1, 0); seen as reveal over time: (0, 1, 0, 1)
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
  var blurPx = BLUR_EM * SIZE;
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
    // Position y + Scale + Rotation: linear in the selection (overshoot allowed)
    tl.fromTo(un.el,
      { y: risePx, scale: SCALE_FROM, rotation: ROT, transformOrigin: ORIGIN },
      { y: 0, scale: 1, rotation: 0, transformOrigin: ORIGIN, duration: end, immediateRender: true,
        ease: function (p) { return p >= 1 ? 1 : 1 - A(p); } }, t0);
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
