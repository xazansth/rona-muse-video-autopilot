/* Kenyset text preset 13 - "Spring zoom-drop by letter"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, -70, 0) px (70 px UP), Scale 157 % (z 101.9 ignored, 2-D text), Rotation 0 (no-op),
 *     Opacity 0 %, Blur (24, 24) px
 *   Selector 1  Range Selector: Based On lines, ramp up, Ease High 50 / Ease Low 100,
 *               Offset -100 -> 100 linear over 0.716667 s (43 frames @ 60 fps), Amount 100 %, mode add
 *   Selector 2  Expression Selector: Based On characters (it has NO Mode property), Amount =
 *                 u = (time - inPoint) - Slider * textIndex
 *                 u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)  : value (static 100 %)
 *               returned as [s, s] (x and y use the same selection)
 *               Slider = effect("Slider Control")("Slider") = 0.03 s, carried by this preset.
 *   The expression never reads selectorValue, so its result REPLACES the selection built by the
 *   Range Selector above it: the range sweep has no visible effect (same reading as 03 / 05 / 09).
 *   o.range_mix = true multiplies the range selector back in (the "intersect" reading, see spec).
 *
 * Per character (selection a = Amount / 100, clamped to the property's valid -1..1):
 *   y       = -0.2051 em * a        (AE Position y -70 px; a < 0 = dips BELOW the baseline)
 *   scale   = 1 + 0.57 * a          (AE lerp 100 % -> 157 %; a < 0 = shrinks under 100 %)
 *   opacity = clamp(1 - a, 0, 1)
 *   blur    = 0.02109 em * max(a, 0) (AE blurriness 24 px x 0.3 = CSS sigma)
 *   AE px -> em: 3840 comp fitted to a 1080-wide frame (x 1080/3840) / 96 px reference text size
 *   = 1 em per 341.33 AE px (same scale as 04 / 09 / 11).
 *
 * Interface: ks_13(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: delay (s per textIndex, 0.03), amp (150 %), freq (2.5 Hz), decay (7 /s),
 * drop_em (-0.2051, negative = starts above), scale_from (1.57), blur_em (0.02109),
 * origin ("50% 80%"), count_spaces (true), clamp (true), min_stagger (0.35), range_mix (false),
 * ease_high (50), ease_low (100), range_s (0.716667).
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * No OUT part in this preset: the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_13(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { v = +v; return (v === v && v !== Infinity && v !== -Infinity) ? v : d; };
  if (!root) return tl;

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var AE_PX_PER_EM = 3840 / 1080 * 96;                  // 341.33 AE px = 1 em of o.size_px
  var SIZE = num(o.size_px, 96);
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.03)));          // Slider Control "Slider" (s per textIndex)
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                      // expression amplitude 150 %
  var FREQ = Math.max(0.01, num(o.freq, 2.5));          // Hz
  var DECAY = Math.max(0, num(o.decay, 7));             // 1/s
  var DROP_EM = num(o.drop_em, -70 / AE_PX_PER_EM);     // -0.2051 em (AE y -70 = above the slot)
  var SCALE_FROM = num(o.scale_from, 1.57);             // Scale 157 %
  var BLUR_EM = Math.max(0, num(o.blur_em, 24 * 0.3 / AE_PX_PER_EM)); // 0.02109 em CSS sigma
  var ORIGIN = o.origin || "50% 80%";                   // AE per-character anchor ~ baseline centre
  var COUNT_SPACES = o.count_spaces !== false;          // Based On "Characters" counts spaces
  var CLAMP = o.clamp !== false;                        // Amount valid range -100..100 %
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var RANGE_MIX = o.range_mix === true || o.use_range === true || o.selector === "intersect";
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.716667)); // range offset key 2
  var EASE_HIGH = num(o.ease_high, 50), EASE_LOW = num(o.ease_low, 100);

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- spring length: end on a zero crossing of the cosine once the next lobe is < 1 % ----------
  // defaults: lobes at 0.173 s (-40.7 %), 0.373 s (+10.0 %), 0.573 s (-2.5 %); rest at 0.700 s
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (Math.abs(AMP) * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;

  // ---- units: AE textIndex over characters (1-based; a space / line break takes a slot) ---------
  var lines = root.querySelectorAll(".ln");
  if (!lines.length) lines = [root];
  var units = [], idx = 0, first = true;
  for (var li = 0; li < lines.length; li++) {
    var words = lines[li].querySelectorAll(".wd");
    if (!words.length) words = [lines[li]];
    for (var wi = 0; wi < words.length; wi++) {
      var gap = !first;                                  // implied space between words / lines
      first = false;
      var chs = words[wi].querySelectorAll(".ch");
      if (!chs.length) {                                 // no .ch split: the word is one unit
        if (gap && COUNT_SPACES) idx++;
        units.push({ el: words[wi], i: idx + 1, line: li });
        idx += Math.max(1, (words[wi].textContent || "").length);
        continue;
      }
      for (var ci = 0; ci < chs.length; ci++) {
        if (/^\s*$/.test(chs[ci].textContent || "")) {   // explicit space span: a slot, not animated
          if (COUNT_SPACES) idx++;
          gap = false;
          continue;
        }
        if (gap && COUNT_SPACES) idx++;
        gap = false;
        idx++;
        units.push({ el: chs[ci], i: idx, line: li });
      }
    }
  }
  if (!units.length) return tl;
  var nLast = units[units.length - 1].i;                 // textIndex of the last animated character
  var nLines = lines.length;                             // Range Selector 1 is Based On lines

  // ---- fit the IN into min(dur * 0.45, natural length) -----------------------------------------
  // natural = last character's kick + spring.  Too long -> shrink the stagger first (down to
  // MIN_STAGGER of the original), then play stagger and spring faster together.
  var natural = DELAY * nLast + T;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  var D = DELAY, kb = 1;
  if (natural > W + 1e-9) {
    var D1 = (W - T) / nLast;
    if (DELAY > 0 && D1 >= DELAY * MIN_STAGGER) {
      D = D1;
    } else {
      kb = W / (DELAY * MIN_STAGGER * nLast + T);
      D = DELAY * MIN_STAGGER * kb;
    }
  }
  var kr = Math.min(kb, W / RANGE_S);                    // range sweep time scale (range_mix only)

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
  // AE Ease Low / Ease High -> selection bezier (lottie-web mapping): low 100 / high 50 = (1,0,0.5,1)
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  function rangeSel(t, line) {                           // Range Selector 1, lines, ramp up, centre
    var p = Math.min(Math.max((t / kr) / RANGE_S, 0), 1);
    var off = -100 + 200 * p;                            // offset keys -100 -> 100, linear
    var r = (line + 0.5) / nLines - off / 100;           // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }

  // ---- tweens: two per character, from t0 to the character's rest time --------------------------
  var r3 = function (v) { return Math.round(v * 1000) / 1000; };  // no trailing zeros in blur()
  var dropPx = r3(DROP_EM * SIZE);
  var blurPx = r3(BLUR_EM * SIZE);
  units.forEach(function (un) {
    var end = D * un.i + T * kb;                         // seconds after t0 when this char rests
    var A = function (p) {
      var t = p * end;
      var a = exprAmount(t, un.i);
      return RANGE_MIX ? a * rangeSel(t, un.line) : a;
    };
    // Position y + Scale: linear in the selection (overshoot allowed: a < 0 dips and shrinks)
    tl.fromTo(un.el, { y: dropPx, scale: SCALE_FROM, transformOrigin: ORIGIN },
      { y: 0, scale: 1, transformOrigin: ORIGIN, duration: end, immediateRender: true,
        ease: function (p) { return p >= 1 ? 1 : 1 - A(p); } }, t0);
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
