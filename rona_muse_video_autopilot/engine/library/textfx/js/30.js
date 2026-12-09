/* Kenyset text preset 30 - "Eased blur rise by letter"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * A byte diff against preset 28's original file (same 42 784 B layout, 14 bytes differ before the XMP) shows only:
 * Scale 100/100/100 % here (28: 0/0/0), the Expression Selector's Based On (3 = words here,
 * 1 = characters in 28), Randomize Order off with its seed hidden (28: on, seed 20), and one
 * undecoded byte in the Expression Amount descriptor (tdb4 +74: 0x00 here, 0x4e in 28).
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, 60, 0) px (60 px BELOW rest; AE y grows downward), Opacity 0 %,
 *     Blur (10, 10) px.  Scale (100, 100, 100) % and Rotation 0 are in the animator but equal the
 *     normal state, so they do nothing.
 *   Selector 1  Range Selector: Based On CHARACTERS, ramp up, Ease High 50 / Ease Low 100,
 *               Offset -100 -> 100 linear over 0.816667 s (49 frames @ 60 fps), Amount 100 %,
 *               mode add, randomize off
 *   Selector 2  Expression Selector (SWITCHED OFF, see below): Based On WORDS (the file has NO Mode property for it):
 *                 u = (time - inPoint) - Slider * textIndex     (textIndex = word, 1-based,
 *                                                                counted across lines)
 *                 u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)  : value (static 100 %)
 *               Slider = effect("Slider Control")("Slider"), which preset 30 does NOT add:
 *               companion preset 16 (Slider Control only) carries it at 0.08 s, the default here.
 *   SWITCHED OFF in the file: the Expression Selector's group tdsb flag word is 00000000 (enabled
 *   bit clear; json "enabled": false). AE does not render a switched-off selector, so preset 30
 *   plays Range Selector 1 ALONE: an eased sweep, no spring, no overshoot. That is the default
 *   here (o.selector "range"). Decoder confidence: "tdsb bit 0x1 = enabled" is a strong
 *   inference (aep_parser's TdsbChunk layout), not checked against an AE render.
 *   The spring is kept as an OPT-IN only (in AE it needs preset 16's Slider and the selector
 *   switched back on): o.selector = "expression" (the expression never reads selectorValue, so
 *   its result replaces the range selection) or "intersect" (expression x range; alias
 *   range_mix / use_range = true). Which of the two AE would do is not verified.
 *   The Range Selector is Based On CHARACTERS (the expression was Based On words): by default the
 *   letters rise one after another, left to right.
 *
 * Per letter (default, range: a = the Range Selector's 0..1 for each character slot, each .ch moves on
 *   its own) / per word (opt-in "expression": a = Amount / 100, clamped to the valid -1..1, a < 0 =
 *   overshoot; the whole .wd moves, every letter of the word gets the same a):
 *   y       = +0.17578 em * a        (AE Position y 60 px; a > 0 = below rest, a < 0 = overshoot ABOVE)
 *   opacity = clamp(1 - a, 0, 1)
 *   blur    = 0.0087891 em * max(a, 0) (AE blurriness 10 px x 0.3 = CSS sigma, lottie-web factor)
 *   AE px -> em: 3840 comp fitted to a 1080-wide 1080x1920 frame (x 1080/3840) / 96 px reference
 *   text size = 1 em per 341.3 AE px (same scale as 04 / 08 / 09 / 10 / 15 / 19 / 20 / 25).
 *
 * Interface: ks_30(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: delay (opt-in expression modes only: s per textIndex, 0.08 = preset 16's Slider), amp (150 %), freq (2.5 Hz), decay (7 /s),
 * rise_em (0.17578, positive = starts below), shift_em (0), scale_from (1), blur_em (0.0087891),
 * origin ("50% 80%", only used when scale_from != 1), per_char (false), count_spaces (true),
 * count_breaks (true: a line break takes one character slot, the library reading; false = lottie-web / Skottie,
 * not verified in AE), clamp (true), min_stagger (0.35), selector ("range" = the AE look | "expression" |
 * "intersect"), range_mix (false = alias for "intersect"), ease_high (50), ease_low (100),
 * range_s (0.816667).
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * No OUT part in this preset: the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_30(tl, root, t0, dur, o) {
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
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.08)));          // Slider Control "Slider" (s per textIndex)
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                      // expression amplitude 150 %
  var FREQ = Math.max(0.01, num(o.freq, 2.5));          // Hz
  var DECAY = Math.max(0, num(o.decay, 7));             // 1/s
  var RISE_EM = num(o.rise_em, 60 / AE_PX_PER_EM);      // +0.17578 em (below rest) at full selection
  var SHIFT_EM = num(o.shift_em, 0 / AE_PX_PER_EM);     // Position x 0 px in the preset
  var SCALE_FROM = num(o.scale_from, 1);                // Scale 100 % in the preset (no-op)
  var BLUR_EM = Math.max(0, num(o.blur_em, 10 * 0.3 / AE_PX_PER_EM)); // 0.0087891 em CSS sigma
  var ORIGIN = o.origin || "50% 80%";                   // ~ glyph baseline centre (AE anchor)
  var PER_CHAR = o.per_char === true;                   // animate letters even in expression mode
  var COUNT_SPACES = o.count_spaces !== false;          // Range "Characters" counts spaces ...
  var COUNT_BREAKS = o.count_breaks !== false;          // ... and the line break character
  var CLAMP = o.clamp !== false;                        // Amount valid range -100..100 %
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var MODE = o.selector === "expression" ? "expression"   // opt-in: the switched-off spring
    : ((o.selector === "intersect" || o.range_mix || o.use_range === true) ? "intersect" : "range");
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.816667)); // range offset key 2 (49 frames @ 60)
  var EASE_HIGH = num(o.ease_high, 50), EASE_LOW = num(o.ease_low, 100);

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- spring length: end on a zero crossing of the cosine once the next lobe is < 1 % ----------
  // defaults: lobes at 0.173 s (-40.7 %), 0.373 s (+10.0 %), 0.573 s (-2.5 %); exact rest at 0.700 s
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (Math.abs(AMP) * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;

  // ---- units ------------------------------------------------------------------------------------
  // Expression Selector: Based On words -> textIndex = word, 1-based, counted across lines (a .wd
  // holding only whitespace is not a word). Range Selector: Based On characters -> character slot,
  // 1-based, where a space and a line break each take one slot (only used by "range"/"intersect").
  var slice = function (q) { return Array.prototype.slice.call(q || []); };
  var isBlank = function (el) { return !/\S/.test(el.textContent || ""); };
  var lines = slice(root.querySelectorAll(".ln"));
  if (!lines.length) lines = [root];
  var words = [], slot = 0, started = false, slotOpen = false;
  function gap(counted) {                               // one whitespace slot (never two in a row)
    if (counted && started && !slotOpen) { slot++; slotOpen = true; }
  }
  function newWord(el) {
    var w = { el: el, idx: words.length + 1, chars: [], first: 0, last: 0 };
    words.push(w);
    return w;
  }
  function addChar(w, ch) {                             // a drawn glyph: takes the next slot
    slot++;
    started = true; slotOpen = false;
    if (!w.first) w.first = slot;
    w.last = slot;
    w.chars.push({ el: ch, i: slot });
  }
  for (var li = 0; li < lines.length; li++) {
    if (li > 0) gap(COUNT_BREAKS);                      // the line break (AE "\r")
    var wds = slice(lines[li].querySelectorAll(".wd"));
    if (wds.length) {
      var firstWord = true;
      for (var wi = 0; wi < wds.length; wi++) {
        if (isBlank(wds[wi])) { gap(COUNT_SPACES); continue; }  // a space-only .wd
        if (!firstWord) gap(COUNT_SPACES);              // implied space between words
        firstWord = false;
        var w = newWord(wds[wi]);
        var chs = slice(wds[wi].querySelectorAll(".ch"));
        if (!chs.length) {                              // no .ch split: the word is one block
          var txt = (wds[wi].textContent || "").replace(/^\s+|\s+$/g, "");
          slot++; w.first = slot; slot += txt.length - 1; w.last = slot;
          started = true; slotOpen = false;
          continue;
        }
        for (var ci = 0; ci < chs.length; ci++) {
          if (isBlank(chs[ci])) { gap(COUNT_SPACES); continue; }
          addChar(w, chs[ci]);
        }
      }
    } else {
      var lchs = slice(lines[li].querySelectorAll(".ch"));
      if (lchs.length) {                                // .ch without .wd: a whitespace .ch, or
        var cur = null, prev = null;                    // anything between two glyphs, splits words
        for (var cj = 0; cj < lchs.length; cj++) {
          if (isBlank(lchs[cj])) { gap(COUNT_SPACES); cur = null; prev = null; continue; }
          if (cur && !(prev && prev.nextSibling === lchs[cj])) { gap(COUNT_SPACES); cur = null; }
          if (!cur) cur = newWord(null);
          addChar(cur, lchs[cj]);
          prev = lchs[cj];
        }
      } else if (!isBlank(lines[li])) {                 // plain text line: one block
        var lw = newWord(lines[li]);
        var lt = (lines[li].textContent || "").replace(/^\s+|\s+$/g, "");
        slot++; lw.first = slot; slot += lt.length - 1; lw.last = slot;
        started = true; slotOpen = false;
      }
    }
  }
  if (!words.length) return tl;
  var nWords = words.length;                            // textIndex of the last word
  var nSlots = Math.max(1, slot);                       // Range Selector textTotal (characters)

  // ---- fit the IN into min(dur * 0.45, natural length) -----------------------------------------
  // expression: natural = last word's kick + spring. Too long -> shrink the stagger first (down to
  // MIN_STAGGER of the original), then play stagger and spring faster together.
  // range: natural = the moment the sweep has fully released the last letter, scaled as a whole.
  var natRange = RANGE_S * (1 + (nSlots - 0.5) / nSlots) / 2;
  var natExpr = DELAY * nWords + T;
  var natural = MODE === "range" ? natRange : natExpr;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  var D = DELAY, kb = 1;
  if (MODE !== "range" && natural > W + 1e-9) {
    var D1 = (W - T) / nWords;
    if (DELAY > 0 && D1 >= DELAY * MIN_STAGGER) {
      D = D1;
    } else {
      kb = W / (DELAY * MIN_STAGGER * nWords + T);
      D = DELAY * MIN_STAGGER * kb;
    }
  }
  var kr = Math.min(MODE === "range" ? 1 : kb, W / natRange); // range sweep time scale

  // ---- selection helpers (t = seconds after t0, video time) ------------------------------------
  function exprAmount(t, k) {                           // Expression Selector Amount / 100, word k
    var u = (t - D * k) / kb;                           // preset seconds since this word's kick
    if (u < 0) return 1;                                // else { value } -> static 100 %
    if (u >= T) return 0;
    var a = AMP * Math.cos(2 * Math.PI * FREQ * u) * Math.exp(-DECAY * u);
    return CLAMP ? (a > 1 ? 1 : (a < -1 ? -1 : a)) : a;
  }
  function bezier(x, x1, y1, x2, y2) {                  // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var q = 0; q < 40; q++) {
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
  function rangeSel(t, c) {                             // Range Selector 1, ramp up, slot centre c
    var p = Math.min(Math.max(t / (kr * RANGE_S), 0), 1);
    var off = -100 + 200 * p;                           // offset keys -100 -> 100, linear
    var r = (c - 0.5) / nSlots - off / 100;             // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }
  var releaseR = function (c) { return kr * RANGE_S * (1 + (c - 0.5) / nSlots) / 2; };

  // ---- targets: whole words in expression mode (all letters share a), letters otherwise ----------
  var inlineWord = function (el) {                      // transforms do not apply to display:inline
    try { return window.getComputedStyle(el).display === "inline"; } catch (e) { return false; }
  };
  var targets = [];
  words.forEach(function (w) {
    var c = (w.first + w.last) / 2;                     // slot centre for an unsplit block
    var useChars = w.chars.length && (MODE !== "expression" || PER_CHAR || !w.el || inlineWord(w.el));
    if (useChars) {
      w.chars.forEach(function (ch) { targets.push({ el: ch.el, k: w.idx, c: ch.i }); });
    } else {
      targets.push({ el: w.el || root, k: w.idx, c: c });
    }
  });

  // ---- tweens: per target, from t0 to its rest time ---------------------------------------------
  var risePx = RISE_EM * SIZE;
  var shiftPx = SHIFT_EM * SIZE;
  var blurPx = Math.round(BLUR_EM * SIZE * 1000) / 1000;
  targets.forEach(function (un) {
    var endE = D * un.k + T * kb;                       // spring has settled
    var endR = releaseR(un.c);                          // ramp has fully passed this slot
    var end = MODE === "range" ? endR : (MODE === "intersect" ? Math.min(endE, endR) : endE);
    end = Math.max(end, 1e-3);
    var A = function (p) {
      var t = p * end;
      if (MODE === "range") return rangeSel(t, un.c);
      var a = exprAmount(t, un.k);
      return MODE === "intersect" ? a * rangeSel(t, un.c) : a;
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
    // Scale: 100 % in this preset, so no tween unless o.scale_from is set
    if (SCALE_FROM !== 1) {
      tl.fromTo(un.el, { scale: SCALE_FROM, transformOrigin: ORIGIN },
        { scale: 1, transformOrigin: ORIGIN, duration: end, ease: eMove, immediateRender: true }, t0);
    }
  });
  return tl;
}
