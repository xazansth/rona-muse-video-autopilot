/* Kenyset text preset 26 - "Snap blur tilt-rise by line"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * Structure family B (same 42 784 B layout as 08 / 09 / 10 / 22 / 23 / 25 / 27 / 28 / 30).
 * A byte diff against 25 finds only two changes inside the RIFX body: Rotation 38 deg (cdat @ 9406,
 * 25: 0) and one undecoded byte in the Expression Amount descriptor (tdb4 +74 @ 6360: 0x30 here,
 * 0x36 in 25), plus the XMP block. Against 23 it also differs in the Range Selector's Based On
 * (lines here, characters in 23), Ease High (-100 here, 50 in 23) and Position y (60 here, 0 in 23).
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, 60, 0) px (down), Scale 50 % (x = y; z 83.3 ignored: flat glyphs),
 *     Rotation 38 deg (clockwise), Opacity 0 %, Blur (34, 34) px
 *   Selector 1  Range Selector: Based On LINES, ramp up, Ease High -100 / Ease Low 100,
 *               Offset -100 -> 100 linear over 0.816667 s (49 frames @ 60 fps), Start 0, End 100,
 *               Amount 100 %, mode add, Randomize Order off
 *   Selector 2  Expression Selector (SWITCHED OFF, see below): Based On characters (the file has NO Mode property for it),
 *               Amount =  u = (time - inPoint) - Slider * textIndex
 *                         u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)  : value (static 100 %)
 *               Slider = effect("Slider Control")("Slider"). Preset 26 does NOT add that effect;
 *               preset 16 (Slider Control only) adds it at 0.08 s, the default used here.
 *   SWITCHED OFF in the file: the Expression Selector's group tdsb flag word is 00000000 (enabled
 *   bit clear; json "enabled": false). AE does not render a switched-off selector, so preset 26
 *   plays Range Selector 1 ALONE: an eased sweep, no spring, no overshoot. That is the default
 *   here (o.selector "range"). Decoder confidence: "tdsb bit 0x1 = enabled" is a strong
 *   inference (aep_parser's TdsbChunk layout), not checked against an AE render.
 *   The spring is kept as an OPT-IN only (in AE it needs preset 16's Slider and the selector
 *   switched back on): o.selector = "expression" (the expression never reads selectorValue, so
 *   its result replaces the range selection) or "intersect" (expression x range; alias
 *   range_mix / use_range = true). Which of the two AE would do is not verified.
 *   The Range Selector is Based On LINES: by default every line rises, untilts and grows as one
 *   block (o.range_based_on = "characters" sweeps letter by letter instead).
 *
 * Per character (selection a = the Range Selector's 0..1 by default; in the opt-in expression modes
 *   a = Amount / 100, clamped to the valid -1..1, a < 0 = overshoot):
 *   y        = +0.17578 em * a       (AE Position y 60 px; a > 0 = below rest, a < 0 = overshoot UP)
 *   scale    = 1 - 0.50 * a          (AE lerp 100 % -> 50 %; a < 0 = grows past 100 %, peak 120.4 %)
 *   rotation = 38 deg * a            (AE and CSS both: + = clockwise; a < 0 = tips counter-clockwise)
 *   opacity  = clamp(1 - a, 0, 1)
 *   blur     = 0.02988 em * max(a, 0) (AE blurriness 34 px x 0.3 = CSS sigma, lottie-web factor)
 *   AE px -> em: 3840 comp fitted to a 1080-wide frame (x 1080/3840) / 96 px reference text size
 *   = 1 em per 341.3 AE px (same scale as 04 / 08 / 09 / 10 / 21 / 22 / 23).
 *
 * Interface: ks_26(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: delay (opt-in expression modes only: s per textIndex, 0.08 = preset 16's Slider), amp (150 %), freq (2.5 Hz), decay (7 /s),
 * drop_em (0.17578, + = starts below), scale_from (0.50), rot_deg (38), blur_em (0.02988),
 * origin ("50% 80%"), count_spaces (true), clamp (true), min_stagger (0.35),
 * selector ("range" = the AE look | "expression" | "intersect"), range_mix (false), range_based_on ("lines" |
 * "characters"), ease_high (-100), ease_low (100), range_s (0.816667).
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * No OUT part in this preset: the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_26(tl, root, t0, dur, o) {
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
  var DROP_EM = num(o.drop_em, 60 / AE_PX_PER_EM);      // +0.17578 em (AE y +60 = below the slot)
  var SCALE_FROM = num(o.scale_from, 0.50);             // Scale 50 % (x = y)
  var ROT_DEG = num(o.rot_deg, 38);                     // Rotation 38 deg at full selection
  var BLUR_EM = Math.max(0, num(o.blur_em, 34 * 0.3 / AE_PX_PER_EM)); // 0.02988 em CSS sigma
  var ORIGIN = o.origin || "50% 80%";                   // AE per-character anchor ~ baseline centre
  var COUNT_SPACES = o.count_spaces !== false;          // Based On "Characters" counts spaces
  var CLAMP = o.clamp !== false;                        // Amount valid range -100..100 %
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var MODE = o.selector === "expression" ? "expression"   // opt-in: the switched-off spring
    : ((o.selector === "intersect" || o.range_mix || o.use_range === true) ? "intersect" : "range");
  var RANGE_LINES = o.range_based_on !== "characters"; // Range Selector Based On = lines
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.816667)); // range offset key 2 (49 f @ 60 fps)
  var EASE_HIGH = num(o.ease_high, -100), EASE_LOW = num(o.ease_low, 100);

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- spring length: end on a zero crossing of the cosine once the next lobe is < 1 % ----------
  // defaults: lobes at 0.173 s (-40.7 %), 0.373 s (+10.0 %), 0.573 s (-2.5 %); rest at 0.700 s
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (Math.abs(AMP) * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;

  // ---- units: AE textIndex over characters (1-based; a space / line break takes one slot) ------
  // each unit also keeps its line number L (1-based, lines that hold at least one character)
  var lines = root.querySelectorAll(".ln");
  if (!lines.length) lines = [root];
  var units = [], idx = 0, started = false, slotOpen = false;  // slotOpen: last slot was a space
  var nLines = 0;
  function space() { if (COUNT_SPACES && started && !slotOpen) { idx++; slotOpen = true; } }
  for (var li = 0; li < lines.length; li++) {
    var words = lines[li].querySelectorAll(".wd");
    if (!words.length) words = [lines[li]];
    var lineUsed = false;
    for (var wi = 0; wi < words.length; wi++) {
      space();                                           // implied space between words / lines
      var chs = words[wi].querySelectorAll(".ch");
      if (!chs.length) {                                 // no .ch split: the word is one unit
        if (!lineUsed) { nLines++; lineUsed = true; }
        units.push({ el: words[wi], i: idx + 1, L: nLines });
        idx += Math.max(1, (words[wi].textContent || "").length);
        started = true; slotOpen = false;
        continue;
      }
      for (var ci = 0; ci < chs.length; ci++) {
        if (/^\s*$/.test(chs[ci].textContent || "")) { space(); continue; } // explicit space span
        idx++;
        started = true; slotOpen = false;
        if (!lineUsed) { nLines++; lineUsed = true; }
        units.push({ el: chs[ci], i: idx, L: nLines });
      }
    }
  }
  if (!units.length) return tl;
  var nLast = units[units.length - 1].i;                 // textIndex of the last animated character
  var nSlots = Math.max(idx, nLast);                     // textTotal (characters) of the text
  nLines = Math.max(1, nLines);                          // textTotal the LINE range divides by

  // ---- fit the IN into min(dur * 0.45, natural length) -----------------------------------------
  // expression: natural = last character's kick + spring. Too long -> shrink the stagger first
  // (down to MIN_STAGGER of the original), then play stagger and spring faster together.
  // range: natural = the moment the sweep has fully released the last unit,
  //   RANGE_S x (1 + (c - 0.5) / N) / 2 (c = the last unit's slot / line, as rangeCentre);
  //   too long -> the whole sweep plays faster (kr), so that unit lands exactly at t0 + W.
  var cMax = 0;                                          // centre of the last unit the sweep releases
  units.forEach(function (un) { var c = rangeCentre(un); if (c > cMax) cMax = c; });
  var natRange = RANGE_S * (1 + cMax) / 2;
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
  function rangeCentre(un) {                             // unit centre on the range's 0..1 axis
    return RANGE_LINES ? (un.L - 0.5) / nLines : (un.i - 0.5) / nSlots;
  }
  function rangeSel(t, c) {                              // Range Selector 1, ramp up, unit centre c
    var p = Math.min(Math.max(t / (kr * RANGE_S), 0), 1);
    var off = -100 + 200 * p;                            // offset keys -100 -> 100, linear
    var r = c - off / 100;                               // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }

  // ---- tweens: two per character, from t0 to the character's rest time --------------------------
  var dropPx = DROP_EM * SIZE;
  var blurPx = Math.round(BLUR_EM * SIZE * 1000) / 1000;  // plain number, no trailing zeros
  units.forEach(function (un) {
    var c = rangeCentre(un);
    var end = MODE === "range"
      ? kr * RANGE_S * (1 + c) / 2                       // ramp has fully passed this unit's line
      : D * un.i + T * kb;                               // spring has settled
    end = Math.max(end, 1e-3);
    var A = function (p) {
      var t = p * end;
      if (MODE === "range") return rangeSel(t, c);
      var a = exprAmount(t, un.i);
      return MODE === "intersect" ? a * rangeSel(t, c) : a;
    };
    // Position y + Scale + Rotation: linear in the selection (overshoot allowed)
    tl.fromTo(un.el, { y: dropPx, scale: SCALE_FROM, rotation: ROT_DEG, transformOrigin: ORIGIN },
      { y: 0, scale: 1, rotation: 0, transformOrigin: ORIGIN, duration: end, immediateRender: true,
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
