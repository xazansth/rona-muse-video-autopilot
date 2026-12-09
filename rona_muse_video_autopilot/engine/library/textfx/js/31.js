/* Kenyset text preset 31 - "Spring blur rise by word"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * A byte diff against preset 07's original file (same 45 284 B layout, 13 short runs differ before the XMP) shows only:
 * the Range Offset's 2nd key time (25088 ticks = 0.816667 s; 07: 0.716667 s), Position (0, 60)
 * (07: 94, 0), the Scale property hidden = not in the animator (tdsb 0x03; its stored 100 % is
 * unused; 07: 80 %), Blur 10 (07: 15), Slider Control 0.08 (07: 0.03) and one undecoded byte in the
 * Expression Amount descriptor (tdb4 +74). Selectors, shape, ease and expression text are identical.
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, 60, 0) px (60 px BELOW rest; AE y grows downward), Opacity 0 %,
 *     Blur (10, 10) px. Rotation 0 is in the animator but equals the normal state (no-op).
 *   Selector 1  Range Selector: Based On WORDS, ramp up, Ease High -100 / Ease Low 100,
 *               Offset -100 -> 100 linear over 0.816667 s (49 frames @ 60 fps), Start 0, End 100,
 *               Amount 100 %, mode add, randomize off
 *   Selector 2  Expression Selector: Based On WORDS (the file has NO Mode property for it):
 *                 u = (time - inPoint) - Slider * textIndex     (textIndex = word, 1-based,
 *                                                                counted across lines)
 *                 u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)  : value (static 100 %)
 *               returned as [s, s]. Slider = effect("Slider Control")("Slider") = 0.08, and this
 *               preset adds that effect itself (no missing reference).
 *   The expression never reads selectorValue, so its result REPLACES the selection built by the
 *   Range Selector above it: the range sweep has no visible effect (same reading as 03-30).
 *   o.selector = "range" plays the Range Selector alone (that is close to preset 32, which is this
 *   animator without the Expression Selector and a 0.667 s sweep); o.selector = "intersect" (or
 *   o.range_mix = true) multiplies the two selectors.
 *   With the defaults 31 plays exactly like 30 (30 differs only in its inactive Range Selector and
 *   in leaving the Slider Control to companion preset 16).
 *
 * Per word (selection a = Amount / 100, clamped to the property's valid -1..1; every letter of
 * the word gets the same a, so the word moves as one block):
 *   y       = +0.17578 em * a          (AE Position y 60 px; a > 0 = below rest, a < 0 = ABOVE)
 *   opacity = clamp(1 - a, 0, 1)
 *   blur    = 0.0087891 em * max(a, 0)  (AE blurriness 10 px x 0.3 = CSS sigma, lottie-web factor)
 *   AE px -> em: the data says 3840x3840, so the 1080x1920 default does not apply; the comp is
 *   fitted to a 1080-wide frame (x 1080/3840) with a 96 px reference text size
 *   = 1 em per 341.33 AE px (same scale as 09-30).
 *
 * Interface: ks_31(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: delay (s per textIndex, 0.08; alias stagger), index_base (1), amp (150 %),
 * freq (2.5 Hz), decay (7 /s), rise_em (0.17578, positive = starts below), shift_em (0),
 * blur_em (0.0087891), per_char (false), clamp (true), min_stagger (0.35),
 * selector ("expression" | "range" | "intersect"), range_mix (false = alias for "intersect"),
 * ease_high (-100), ease_low (100), range_s (0.816667).
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * No OUT part in this preset: the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_31(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) {
    if (v === undefined || v === null || v === "") return d;
    v = +v;
    return (v === v && v !== Infinity && v !== -Infinity) ? v : d;
  };
  if (!tl || !root) return tl;
  t0 = num(t0, 0);
  dur = num(dur, 0);

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var AE_PX_PER_EM = 3840 / 1080 * 96;                  // 341.33 AE px = 1 em of o.size_px
  var cssSize = 0;
  try { cssSize = parseFloat(window.getComputedStyle(root).fontSize) || 0; } catch (e) { cssSize = 0; }
  var SIZE = num(o.size_px, cssSize || 96);
  if (!(SIZE > 0)) SIZE = 96;
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.08))); // Slider Control "Slider" (s per textIndex)
  var IB = Math.max(0, num(o.index_base, 1));           // AE textIndex starts at 1
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                      // expression amplitude 150 %
  var FREQ = Math.max(0.01, num(o.freq, 2.5));          // Hz
  var DECAY = Math.max(0, num(o.decay, 7));             // 1/s
  var RISE_EM = num(o.rise_em, 60 / AE_PX_PER_EM);      // +0.17578 em (below rest) at full selection
  var SHIFT_EM = num(o.shift_em, 0 / AE_PX_PER_EM);     // Position x 0 px in the preset
  var BLUR_EM = Math.max(0, num(o.blur_em, 10 * 0.3 / AE_PX_PER_EM)); // 0.0087891 em CSS sigma
  var PER_CHAR = o.per_char === true;                   // tween the letters instead of the word
  var CLAMP = o.clamp !== false;                        // Amount valid range -100..100 %
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var MODE = o.selector === "range" ? "range"
    : ((o.selector === "intersect" || o.range_mix || o.use_range === true) ? "intersect" : "expression");
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.816667)); // range offset key 2 (49 frames @ 60)
  var EASE_HIGH = num(o.ease_high, -100), EASE_LOW = num(o.ease_low, 100);

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- spring length: end on a zero crossing of the cosine once the next lobe is < 1 % ----------
  // defaults: lobes at 0.173 s (-40.7 %), 0.373 s (+10.0 %), 0.573 s (-2.5 %); exact rest at 0.700 s
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (Math.abs(AMP) * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;

  // ---- units: words (both selectors are Based On words) ----------------------------------------
  // textIndex = word, 1-based, counted across lines; a .wd holding only whitespace is not a word.
  var slice = function (q) { return Array.prototype.slice.call(q || []); };
  var isBlank = function (el) { return !/\S/.test(el.textContent || ""); };
  var words = [];
  var wds = slice(root.querySelectorAll(".wd")).filter(function (w) { return !isBlank(w); });
  if (wds.length) {
    wds.forEach(function (w) {
      words.push({ el: w, chars: slice(w.querySelectorAll(".ch")).filter(function (c) { return !isBlank(c); }) });
    });
  } else {
    var lines = slice(root.querySelectorAll(".ln"));
    if (!lines.length) lines = [root];
    lines.forEach(function (ln) {
      var chs = slice(ln.querySelectorAll(".ch"));
      if (chs.length) {                                 // .ch without .wd: whitespace splits words
        var cur = null;
        chs.forEach(function (c) {
          if (isBlank(c)) { cur = null; return; }
          if (!cur) { cur = { el: null, chars: [] }; words.push(cur); }
          cur.chars.push(c);
        });
      } else if (!isBlank(ln)) {
        words.push({ el: ln, chars: [] });              // plain text line: one block
      }
    });
  }
  if (!words.length) return tl;
  var n = words.length;                                 // textTotal (words)
  var lastK = n - 1 + IB;                               // kick multiplier of the last word

  // ---- fit the IN into min(dur * 0.45, natural length) -----------------------------------------
  // expression: natural = last word's kick + spring. Too long -> shrink the stagger first (down to
  // MIN_STAGGER of the original), then play stagger and spring faster together.
  // range: natural = the moment the sweep has fully released the last word, scaled as a whole.
  var natRange = RANGE_S * (1 + (n - 0.5) / n) / 2;
  var natExpr = DELAY * lastK + T;
  var natural = MODE === "range" ? natRange : natExpr;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  var D = DELAY, kb = 1;
  if (MODE !== "range" && natural > W + 1e-9) {
    var D1 = lastK > 0 ? (W - T) / lastK : -1;
    if (DELAY > 0 && lastK > 0 && D1 >= DELAY * MIN_STAGGER) {
      D = D1;
    } else {
      kb = W / (DELAY * MIN_STAGGER * lastK + T);
      D = DELAY * MIN_STAGGER * kb;
    }
  }
  var kr = Math.min(MODE === "range" ? 1 : kb, W / natRange); // range sweep time scale

  // ---- selection helpers (t = seconds after t0, video time) ------------------------------------
  function exprAmount(t, k) {                           // Expression Selector Amount / 100, word k
    var u = (t - D * (k - 1 + IB)) / kb;                // preset seconds since this word's kick
    if (u < 0) return 1;                                // else { value } -> static 100 %
    if (u >= T) return 0;
    var a = AMP * Math.cos(2 * Math.PI * FREQ * u) * Math.exp(-DECAY * u);
    return CLAMP ? (a > 1 ? 1 : (a < -1 ? -1 : a)) : a;
  }
  function bezier(x, x1, y1, x2, y2) {                  // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var q = 0; q < 48; q++) {
      var bx = 3 * (1 - s) * (1 - s) * s * x1 + 3 * (1 - s) * s * s * x2 + s * s * s - x;
      if (Math.abs(bx) < 1e-9) break;
      if (bx > 0) hi = s; else lo = s;
      var d = 3 * (1 - s) * (1 - s) * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2);
      var nx = (d > 1e-6) ? s - bx / d : (lo + hi) / 2;
      s = (nx > lo && nx < hi) ? nx : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * y1 + 3 * (1 - s) * s * s * y2 + s * s * s;
  }
  // AE Ease Low / Ease High -> selection = bezier(ramp) (lottie-web mapping):
  // low 100 / high -100 -> cubic-bezier(1, 0, 1, 0); seen as a reveal over time: (0, 1, 0, 1)
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  function rangeSel(t, k) {                             // Range Selector 1, ramp up, word k centre
    var p = Math.min(Math.max(t / (kr * RANGE_S), 0), 1);
    var off = -100 + 200 * p;                           // offset keys -100 -> 100, linear
    var r = (k - 0.5) / n - off / 100;                  // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }
  var releaseR = function (k) { return kr * RANGE_S * (1 + (k - 0.5) / n) / 2; };

  // ---- targets: the whole word (letters only if asked, or if the .wd cannot be transformed) ------
  var inlineEl = function (el) {                        // transforms do not apply to display:inline
    try { return window.getComputedStyle(el).display === "inline"; } catch (e) { return false; }
  };
  var targets = [];
  words.forEach(function (w, j) {
    var useChars = w.chars.length && (PER_CHAR || !w.el || inlineEl(w.el));
    if (useChars) w.chars.forEach(function (c) { targets.push({ el: c, k: j + 1 }); });
    else targets.push({ el: w.el || root, k: j + 1 });
  });

  // ---- tweens: per target, from t0 to its rest time ---------------------------------------------
  var risePx = RISE_EM * SIZE;
  var shiftPx = SHIFT_EM * SIZE;
  var blurPx = Math.round(BLUR_EM * SIZE * 1000) / 1000;
  targets.forEach(function (un) {
    var endE = D * (un.k - 1 + IB) + T * kb;            // spring has settled
    var endR = releaseR(un.k);                          // ramp has fully passed this word
    var end = MODE === "range" ? endR : (MODE === "intersect" ? Math.min(endE, endR) : endE);
    end = Math.max(end, 1e-3);
    var A = function (p) {
      var t = p * end;
      if (MODE === "range") return rangeSel(t, un.k);
      var a = exprAmount(t, un.k);
      return MODE === "intersect" ? a * rangeSel(t, un.k) : a;
    };
    var eMove = function (p) { return p >= 1 ? 1 : 1 - A(p); };         // linear in a, overshoot ok
    var eVis = function (p) { if (p >= 1) return 1; var v = 1 - A(p); return v < 0 ? 0 : (v > 1 ? 1 : v); };
    // Position: y (and optional x), linear in the selection; a < 0 lifts the word above rest
    var mf = { y: risePx }, mt = { y: 0 };
    if (shiftPx) { mf.x = shiftPx; mt.x = 0; }
    mt.duration = end; mt.ease = eMove; mt.immediateRender = true;
    tl.fromTo(un.el, mf, mt, t0);
    // Opacity (clamped 0..100 %) + Blur (never negative): both = 1 - max(a, 0) while a <= 1
    var vf = { opacity: 0 }, vt = { opacity: 1 };
    if (blurPx > 0.001) { vf.filter = "blur(" + blurPx + "px)"; vt.filter = "blur(0px)"; }
    vt.duration = end; vt.ease = eVis; vt.immediateRender = true;
    tl.fromTo(un.el, vf, vt, t0);
    if (blurPx > 0.001) tl.set(un.el, { filter: "none" }, t0 + end);   // drop the filter layer at rest
  });
  return tl;
}
