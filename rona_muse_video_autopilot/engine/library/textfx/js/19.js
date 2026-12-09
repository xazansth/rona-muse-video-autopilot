/* Kenyset text preset 19 - "Eased blur drop-in by word"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * A byte diff against 15 shows only these differences: the Range Selector's Based On (3 = words
 * here, 4 = lines in 15), the Expression Selector's Based On (1 = characters here, 4 = lines),
 * Position y (-60 vs -70), Blur (15 vs 24), the Scale z leftover, one undecoded tdb4 byte and the XMP.
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, -60, 0) px (60 px ABOVE rest; AE y grows downward), Opacity 0 %,
 *     Blur (15, 15) px.  Scale (100, 100) and Rotation 0 are no-ops (Scale z 1111.1 is a
 *     constrain-proportions leftover, ignored on 2-D text).
 *   Selector 1  Range Selector (enabled): Based On WORDS, ramp up, Ease High 50 / Ease Low 100,
 *               Offset -100 -> 100 linear over 0.716667 s (43 frames @ 60 fps), Amount 100 %, mode add
 *   Selector 2  Expression Selector, switched OFF in the file (its group's tdsb flag word is
 *               00000000, enabled bit clear; json `enabled: false`). AE does not render it, so
 *               preset 19 plays Range Selector 1 ALONE: whole words, no spring. This is the
 *               default here (o.selector "range").
 *               Its expression (Based On characters, 150 cos(2.5 u 2PI) / exp(7 u) with
 *               u = (time - inPoint) - Slider * textIndex, Slider from preset 16 = 0.08 s) is kept
 *               only as an opt-in for a user who adds preset 16 and switches the selector back on:
 *               o.selector = "expression" (its result replaces the range selection) or
 *               "intersect" / o.range_mix = true (expression x range). Which of the two AE would
 *               do is not verified.
 *
 * Per word w of N (1-based, counted over the whole text), T = 0.716667 s:
 *   ramp position r = (w - 0.5) / N - offset / 100, offset = -100 + 200 t / T  (clamped 0..1)
 *   selection a = cubic-bezier(1, 0, 0.5, 1)(r)   (Ease Low 100 -> x1, Ease High 50 -> x2, lottie-web)
 *   -> the word moves from t = (w - 0.5) / N * T / 2 for T / 2 = 0.358 s, eased over time as
 *      cubic-bezier(0.5, 0, 0, 1); every character of the word gets the same a.
 *   y       = -0.1758 em * a         (AE Position y -60 px, above rest)
 *   opacity = 1 - a
 *   blur    = 0.01318 em * a         (AE blurriness 15 px x 0.3 = CSS sigma, lottie-web factor)
 *   AE px -> em: 3840 comp fitted to a 1080-wide 1080x1920 frame (x 1080/3840) / 96 px reference
 *   text size = 1 em per 341.3 AE px (same scale as 04 / 08 / 09 / 10 / 15).
 *
 * Interface: ks_19(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: selector ("range" | "expression" | "intersect"; default "range"), range_mix (false =
 * alias for "intersect"), range_s (0.716667), ease_high (50), ease_low (100), travel_em (-0.1758,
 * negative = starts above), blur_em (0.01318).
 * Opt-in expression modes only: delay (s per textIndex, 0.08), amp (150 %), freq (2.5 Hz),
 * decay (7 /s), count_spaces (true), count_breaks (true), clamp (true), min_stagger (0.35).
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no random numbers, no clock, no frame callbacks, no CSS transitions).
 * No OUT part in this preset: the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_19(tl, root, t0, dur, o) {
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
  var SIZE = num(o.size_px, 96);
  if (!(SIZE > 0)) SIZE = 96;
  // Range Selector 1 - the only selector AE renders (Expression Selector 1 is switched off)
  var MODE = o.selector === "expression" ? "expression"
    : ((o.selector === "intersect" || o.range_mix || o.use_range === true) ? "intersect" : "range");
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.716667)); // range offset key 2 (s)
  var EASE_HIGH = num(o.ease_high, 50), EASE_LOW = num(o.ease_low, 100);
  var TRAVEL_EM = num(o.travel_em, -60 / AE_PX_PER_EM); // -0.1758 em (above rest)
  var BLUR_EM = Math.max(0, num(o.blur_em, 15 * 0.3 / AE_PX_PER_EM)); // 0.01318 em CSS sigma
  // opt-in only (o.selector "expression" / "intersect"): the switched-off Expression Selector
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.08)));          // Slider Control "Slider" (s per textIndex)
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                      // expression amplitude 150 %
  var FREQ = Math.max(0.01, num(o.freq, 2.5));          // Hz
  var DECAY = Math.max(0, num(o.decay, 7));             // 1/s
  var COUNT_SPACES = o.count_spaces !== false;          // Based On "Characters" counts spaces
  var COUNT_BREAKS = o.count_breaks !== false;          // ... and the line break character
  var CLAMP = o.clamp !== false;                        // Amount valid range -100..100 %
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- spring length (expression modes): end on a zero crossing once the next lobe is < 1 % ------
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (Math.abs(AMP) * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;

  // ---- units ------------------------------------------------------------------------------------
  // Range Selector: Based On words -> word index w (1-based over the whole text, all lines).
  // Each visible .ch is tweened with its word's selection (AE applies it per character).
  // Expression Selector (opt-in): textIndex over characters (1-based); a space and a line break
  // each take one slot.
  var slice = function (q) { return Array.prototype.slice.call(q); };
  var lines = slice(root.querySelectorAll(".ln"));
  if (!lines.length) lines = [root];
  var units = [], idx = 0, nWords = 0, started = false, slotOpen = false;
  function gap(counted) {                               // one whitespace slot (never two in a row)
    if (counted && started && !slotOpen) { idx++; slotOpen = true; }
  }
  for (var li = 0; li < lines.length; li++) {
    if (li > 0) gap(COUNT_BREAKS);                      // the line break (AE "\r")
    var words = slice(lines[li].querySelectorAll(".wd"));
    if (!words.length) words = [lines[li]];
    for (var wi = 0; wi < words.length; wi++) {
      if (wi > 0) gap(COUNT_SPACES);                    // implied space between words
      var w = 0;                                        // word index, given at its first glyph
      var chs = slice(words[wi].querySelectorAll(".ch"));
      if (!chs.length) {                                // no .ch split: the word is one unit
        var txt = (words[wi].textContent || "").replace(/^\s+|\s+$/g, "");
        if (!txt) { gap(COUNT_SPACES); continue; }
        idx++;
        units.push({ el: words[wi], i: idx, w: ++nWords });
        idx += txt.length - 1;
        started = true; slotOpen = false;
        continue;
      }
      for (var ci = 0; ci < chs.length; ci++) {
        if (/^\s*$/.test(chs[ci].textContent || "")) { gap(COUNT_SPACES); continue; } // space span
        idx++;
        started = true; slotOpen = false;
        if (!w) w = ++nWords;
        units.push({ el: chs[ci], i: idx, w: w });
      }
    }
  }
  if (!units.length) return tl;
  var nLast = units[units.length - 1].i;                // textIndex of the last animated character

  // ---- fit the IN into min(dur * 0.45, natural length) -----------------------------------------
  // range (default): natural = the moment the sweep has fully released the last word
  //   = T/2 x (1 + (N - 0.5) / N); too long -> the whole sweep is played faster (kr).
  // expression: natural = last character's kick + spring. Too long -> shrink the stagger first
  // (down to MIN_STAGGER of the original), then play stagger and spring faster together.
  var natRange = RANGE_S * (1 + (nWords - 0.5) / nWords) / 2;
  var natExpr = DELAY * nLast + T;
  var natural = MODE === "range" ? natRange : natExpr;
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
  function bezier(x, x1, y1, x2, y2) {                  // cubic-bezier y(x), Newton + bisection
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
  // low 100 / high 50 -> cubic-bezier(1, 0, 0.5, 1); seen as a reveal over time: (0.5, 0, 0, 1)
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  function rangeSel(t, w) {                             // Range Selector 1, ramp up, word centre
    var p = Math.min(Math.max(t / (kr * RANGE_S), 0), 1);
    var off = -100 + 200 * p;                           // offset keys -100 -> 100, linear
    var r = (w - 0.5) / nWords - off / 100;             // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }
  function exprAmount(t, i) {                           // opt-in: Expression Selector Amount / 100
    var u = (t - D * i) / kb;                           // preset seconds since this char's kick
    if (u < 0) return 1;                                // else { value } -> static 100 %
    if (u >= T) return 0;
    var a = AMP * Math.cos(2 * Math.PI * FREQ * u) * Math.exp(-DECAY * u);
    return CLAMP ? (a > 1 ? 1 : (a < -1 ? -1 : a)) : a;
  }

  // ---- tweens: two per character, from t0 to the character's rest time --------------------------
  var travelPx = TRAVEL_EM * SIZE;
  var blurPx = BLUR_EM * SIZE;
  units.forEach(function (un) {
    var endR = kr * RANGE_S * (1 + (un.w - 0.5) / nWords) / 2; // ramp has fully passed this word
    var endE = D * un.i + T * kb;                       // spring has settled (opt-in modes)
    var end = MODE === "range" ? endR : (MODE === "intersect" ? Math.min(endE, endR) : endE);
    end = Math.max(end, 1e-3);
    var A = function (p) {
      var t = p * end;
      if (MODE === "range") return rangeSel(t, un.w);
      var a = exprAmount(t, un.i);
      return MODE === "intersect" ? a * rangeSel(t, un.w) : a;
    };
    // Position y: linear in the selection (only the opt-in spring can overshoot below rest)
    tl.fromTo(un.el, { y: travelPx },
      { y: 0, duration: end, immediateRender: true,
        ease: function (p) { return p >= 1 ? 1 : 1 - A(p); } }, t0);
    // Opacity (clamped 0..100 %) + Blur (never negative): both = 1 - max(a, 0) when a <= 1
    var vf = { opacity: 0 }, vt = { opacity: 1 };
    if (blurPx > 0.001) { vf.filter = "blur(" + blurPx.toFixed(3) + "px)"; vt.filter = "blur(0px)"; }
    vt.duration = end;
    vt.immediateRender = true;
    vt.ease = function (p) { if (p >= 1) return 1; var v = 1 - A(p); return v < 0 ? 0 : (v > 1 ? 1 : v); };
    tl.fromTo(un.el, vf, vt, t0);
    if (blurPx > 0.001) tl.set(un.el, { filter: "none" }, t0 + end);   // drop the filter layer at rest
  });
  return tl;
}
