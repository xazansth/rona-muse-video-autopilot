/* Kenyset text preset 15 - "Eased blur drop-in by line"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, -70, 0) px (70 px ABOVE rest; AE y grows downward), Opacity 0 %,
 *     Blur (24, 24) px.  Scale (100, 100) and Rotation 0 are no-ops (Scale z 185.2 is a
 *     constrain-proportions leftover, ignored on 2-D text).
 *   Selector 1  Range Selector: Based On lines, ramp up, Ease High 50 / Ease Low 100,
 *               Offset -100 -> 100 linear over 0.716667 s (43 frames @ 60 fps), Amount 100 %, mode add
 *   Selector 2  Expression Selector (SWITCHED OFF, see below): Based On lines (it has NO Mode property), Amount =
 *                 u = (time - inPoint) - Slider * textIndex          (textIndex = line, 1-based)
 *                 u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)  : value (static 100 %)
 *               Slider = effect("Slider Control")("Slider"), which preset 15 does NOT add:
 *               companion preset 16 (Slider Control only) carries it at 0.08 s.
 *   SWITCHED OFF in the file: the Expression Selector's group tdsb flag word is 00000000 (enabled
 *   bit clear; json "enabled": false). AE does not render a switched-off selector, so preset 15
 *   plays Range Selector 1 ALONE: an eased sweep, no spring, no overshoot. That is the default
 *   here (o.selector "range"). Decoder confidence: "tdsb bit 0x1 = enabled" is a strong
 *   inference (aep_parser's TdsbChunk layout), not checked against an AE render.
 *   The spring is kept as an OPT-IN only (in AE it needs preset 16's Slider and the selector
 *   switched back on): o.selector = "expression" (the expression never reads selectorValue, so
 *   its result replaces the range selection) or "intersect" (expression x range; alias
 *   range_mix / use_range = true). Which of the two AE would do is not verified.
 *
 * Per line (selection a = the Range Selector's 0..1 by default; in the opt-in expression modes
 *   a = Amount / 100, clamped to the valid -1..1, a < 0 = overshoot):
 *   y       = -0.2051 em * a        (AE Position y -70 px; a > 0 = above rest, a < 0 = overshoot BELOW)
 *   opacity = clamp(1 - a, 0, 1)
 *   blur    = 0.02109 em * max(a, 0) (AE blurriness 24 px x 0.3 = CSS sigma)
 *   AE px -> em: 3840 comp fitted to a 1080-wide frame (x 1080/3840) / 96 px reference text size
 *   = 1 em per 341.3 AE px (same scale as 04 / 08 / 09).
 *
 * Interface: ks_15(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: delay (opt-in expression modes only: s per line, 0.08 = preset 16's Slider), amp (150 %), freq (2.5 Hz), decay (7 /s),
 * travel_em (-0.2051, negative = starts above), blur_em (0.02109), clamp (true),
 * min_stagger (0.35), selector ("range" = the AE look | "expression" | "intersect"), range_mix (false),
 * ease_high (50), ease_low (100), range_s (0.716667).
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * No OUT part in this preset: the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_15(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) {
    if (v === undefined || v === null || v === "") return d;
    v = +v;
    return (v === v && v !== Infinity && v !== -Infinity) ? v : d;
  };
  if (!root) return tl;
  t0 = num(t0, 0);

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var AE_PX_PER_EM = 3840 / 1080 * 96;                  // 341.33 AE px = 1 em of o.size_px
  var SIZE = num(o.size_px, 96);
  if (!(SIZE > 0)) SIZE = 96;
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.08)));          // Slider Control "Slider" (s per textIndex)
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                      // expression amplitude 150 %
  var FREQ = Math.max(0.01, num(o.freq, 2.5));          // Hz
  var DECAY = Math.max(0, num(o.decay, 7));             // 1/s
  var TRAVEL_EM = num(o.travel_em, -70 / AE_PX_PER_EM); // -0.2051 em (above rest)
  var BLUR_EM = Math.max(0, num(o.blur_em, 24 * 0.3 / AE_PX_PER_EM)); // 0.02109 em CSS sigma
  var CLAMP = o.clamp !== false;                        // Amount valid range -100..100 %
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var MODE = o.selector === "expression" ? "expression"   // opt-in: the switched-off spring
    : ((o.selector === "intersect" || o.range_mix === true || o.use_range === true) ? "intersect" : "range");
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.716667)); // range offset key 2
  var EASE_HIGH = num(o.ease_high, 50), EASE_LOW = num(o.ease_low, 100);

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- spring length: end on a zero crossing of the cosine once the next lobe is < 1 % ----------
  // defaults: lobes at 0.173 s (-40.7 %), 0.373 s (+10.0 %), 0.573 s (-2.5 %); exact rest at 0.700 s
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (Math.abs(AMP) * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;

  // ---- units: AE Based On "lines"; textIndex = line number, 1-based, top to bottom --------------
  var found = root.querySelectorAll(".ln");
  var lines = found.length ? Array.prototype.slice.call(found) : [root];
  var N = lines.length;

  // ---- fit the IN into min(dur * 0.45, natural length) -----------------------------------------
  // natural = last line's kick (DELAY * N) + spring T.  Too long -> shrink the stagger first (down
  // to MIN_STAGGER of the original), then play stagger and spring faster together.
  // range (default): natural = the moment the sweep has released the last line; too long -> the
  // whole sweep plays faster (kr).
  var natRange = RANGE_S * (1 + (N - 0.5) / N) / 2;
  var natural = MODE === "range" ? natRange : DELAY * N + T;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  var D = DELAY, kb = 1;
  if (MODE !== "range" && natural > W + 1e-9) {
    var D1 = (W - T) / N;
    if (DELAY > 0 && D1 >= DELAY * MIN_STAGGER) {
      D = D1;
    } else {
      kb = W / (DELAY * MIN_STAGGER * N + T);
      D = DELAY * MIN_STAGGER * kb;
    }
  }
  var kr = Math.min(MODE === "range" ? 1 : kb, W / natRange); // range sweep time scale

  // ---- selection helpers (t = seconds after t0, video time) ------------------------------------
  function exprAmount(t, i) {                            // Expression Selector Amount / 100
    var u = (t - D * i) / kb;                            // preset seconds since this line's kick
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
  // AE Ease Low / Ease High -> selection bezier (lottie-web mapping): low 100 / high 50 = (1, 0, 0.5, 1)
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  function rangeSel(t, i) {                              // Range Selector 1, ramp up, line centre
    var p = Math.min(Math.max((t / kr) / RANGE_S, 0), 1);
    var off = -100 + 200 * p;                            // offset keys -100 -> 100, linear
    var r = (i - 0.5) / N - off / 100;                   // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }

  // ---- tweens: two per line, from t0 to the line's rest time ------------------------------------
  var travelPx = TRAVEL_EM * SIZE;
  var blurPx = BLUR_EM * SIZE;
  lines.forEach(function (el, li) {
    var i = li + 1;                                      // AE textIndex
    var endR = kr * RANGE_S * (1 + (i - 0.5) / N) / 2;   // the ramp has passed this line
    var endE = D * i + T * kb;                           // the spring has settled (opt-in modes)
    var end = Math.max(1e-3, MODE === "range" ? endR : (MODE === "intersect" ? Math.min(endE, endR) : endE));
    var A = function (p) {
      var t = p * end;
      if (MODE === "range") return rangeSel(t, i);
      var a = exprAmount(t, i);
      return MODE === "intersect" ? a * rangeSel(t, i) : a;
    };
    // Position y: linear in the selection (overshoot below rest allowed)
    tl.fromTo(el, { y: travelPx },
      { y: 0, duration: end, immediateRender: true,
        ease: function (p) { return p >= 1 ? 1 : 1 - A(p); } }, t0);
    // Opacity (clamped 0..100 %) + Blur (never negative): both = 1 - max(a, 0) when a <= 1
    var vf = { opacity: 0 }, vt = { opacity: 1 };
    if (blurPx > 0.001) { vf.filter = "blur(" + blurPx.toFixed(3) + "px)"; vt.filter = "blur(0px)"; }
    vt.duration = end;
    vt.immediateRender = true;
    vt.ease = function (p) { if (p >= 1) return 1; var v = 1 - A(p); return v < 0 ? 0 : (v > 1 ? 1 : v); };
    tl.fromTo(el, vf, vt, t0);
    if (blurPx > 0.001) tl.set(el, { filter: "none" }, t0 + end);   // drop the filter layer at rest
  });
  return tl;
}
