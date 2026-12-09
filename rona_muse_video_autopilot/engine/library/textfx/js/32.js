/* Kenyset text preset 32 - "Snap rise by word"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * Structure family E, shared only with 33. A byte diff against preset 33's original file (same 41 680 B layout)
 * finds one change inside the RIFX body: Ease High (cdat @4746) -100 here, +50 in 33. The other
 * differing bytes are the XMP save stamps after the RIFX chunk. Against 31 (family D): 32 has NO
 * Expression Selector, and its Offset key 2 sits at 40 frames (31: 49 frames).
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Position (0, 60, 0) px (60 px BELOW rest; AE y grows downward), Rotation 0 (no-op),
 *     Opacity 0 %, Blur (10, 10) px
 *   Selector 1  Range Selector (the only selector, so it IS the visible motion):
 *               Based On WORDS, units percent, Start 0, End 100, Amount 100 %, Mode add,
 *               Shape RAMP UP, Ease High -100 / Ease Low +100, Randomize Order off,
 *               Offset -100 -> +100, both keys linear (ldat 1/1), 0 -> 0.666667 s
 *               (20480 ticks / 30720 = 40 frames @ 60 fps).
 *
 * Range selection of word j (0-based, N words, lottie-web TextSelectorProperty reading):
 *   s = (Start + Offset) / 100, e = (End + Offset) / 100      (fractions of the N units)
 *   r = ((j + 0.5) / N - s) / (e - s)                          (ramp up, read at the unit centre)
 *   sel = Amount * B(clamp(r, 0, 1)),  B = cubic-bezier from Ease Low / Ease High:
 *     Low  > 0: (x1, y1) = (Low / 100, 0)      Low  < 0: (0, -Low / 100)
 *     High > 0: (x2, y2) = (1 - High / 100, 1) High < 0: (1, 1 + High / 100)
 *     Low 100 / High -100 -> B = cubic-bezier(1, 0, 1, 0) = (1 - (1 - r)^(1/3))^3
 *   Ramp up: units past End are fully selected, units before Start are free, so the -100 -> 100
 *   sweep releases the words left to right. Each word's own window is half the sweep (0.3333 s);
 *   windows open 0.6667 / (2N) s apart. Seen over time a word's reveal is
 *   1 - B(1 - q) = cubic-bezier(0, 1, 0, 1)(q): it snaps most of the way at once (75 % after
 *   16.7 ms) and settles over the rest of its window.
 * Per word (all its characters share sel; the animator moves each character by the same amount):
 *   y       = +0.17578 em * sel     (AE 60 px; 3840 comp fitted to a 1080-wide frame, 96 px text
 *                                     reference -> 1 em = 341.33 AE px, same scale as 22-31)
 *   opacity = 1 - sel
 *   blur    = 0.0087891 em * sel   (AE blurriness 10 px x 0.3 = CSS sigma, lottie-web factor)
 *
 * Interface: ks_32(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: rise_em (0.17578, + = starts below), shift_em (0, AE Position x), blur_em
 * (0.0087891), opacity_from (0), range_s (0.666667), ease_high (-100), ease_low (100),
 * ease_model ("bezier" = lottie-web | "hermite" = end slopes 1 - ease/100), sample ("centre" |
 * "coverage" = average over the unit's share of the axis), based_on ("words" | "characters" |
 * "characters_excluding_spaces" | "lines"), count_breaks (true, characters mode only).
 * Seek-safe: every value is a pure function of timeline time, computed in a per-tween custom ease
 * (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * Nothing in the preset is random. No OUT part: the text holds its rest state until t0 + dur.
 */
function ks_32(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) {
    if (v === undefined || v === null || v === "") return d;
    v = +v;
    return (v === v && v !== Infinity && v !== -Infinity) ? v : d;
  };
  var clamp = function (v, a, b) { return v < a ? a : (v > b ? b : v); };
  if (!tl || !root) return tl;
  t0 = num(t0, 0);
  dur = num(dur, 0);

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var AE_PX_PER_EM = 3840 / 1080 * 96;                  // 341.33 AE px = 1 em of o.size_px
  var SIZE = num(o.size_px, 96);
  if (!(SIZE > 0)) SIZE = 96;
  var RISE_EM = num(o.rise_em, 60 / AE_PX_PER_EM);      // +0.17578 em (below rest) at full selection
  var SHIFT_EM = num(o.shift_em, 0);                    // Position x 0 in this preset
  var BLUR_EM = Math.max(0, num(o.blur_em, 10 * 0.3 / AE_PX_PER_EM)); // 0.0087891 em CSS sigma
  var OP_FROM = clamp(num(o.opacity_from, 0), 0, 1);    // Opacity 0 % at full selection
  var RANGE_S = Math.max(0.001, num(o.range_s, 20480 / 30720)); // Offset key 2: 40 f @ 60 fps
  var EASE_HIGH = clamp(num(o.ease_high, -100), -100, 100);
  var EASE_LOW = clamp(num(o.ease_low, 100), -100, 100);
  var HERMITE = o.ease_model === "hermite";
  var COVERAGE = o.sample === "coverage";
  var BASED_ON = o.based_on || "words";
  var COUNT_BREAKS = o.count_breaks !== false;
  var START = 0, END = 100, OFF0 = -100, OFF1 = 100;    // Range Selector Start / End / Offset keys

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- units ------------------------------------------------------------------------------------
  // words: every non-blank .wd over all lines (AE textTotal = word count). A word without .ch spans
  // is moved as one element; a line without .wd spans is split into words at whitespace .ch.
  var arr = function (q) { return Array.prototype.slice.call(q); };
  var blank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var lines = arr(root.querySelectorAll(".ln"));
  if (!lines.length) lines = [root];
  var words = [];                                       // {els: [...], li: line index}
  lines.forEach(function (ln, li) {
    var wds = arr(ln.querySelectorAll(".wd"));
    if (wds.length) {
      wds.forEach(function (w) {
        if (blank(w)) return;
        var chs = arr(w.querySelectorAll(".ch")).filter(function (c) { return !blank(c); });
        words.push({ els: chs.length ? chs : [w], li: li });
      });
      return;
    }
    var chs = arr(ln.querySelectorAll(".ch"));
    if (!chs.length) { if (!blank(ln)) words.push({ els: [ln], li: li }); return; }
    var cur = null;
    chs.forEach(function (c) {
      if (blank(c)) { cur = null; return; }
      if (!cur) { cur = { els: [], li: li }; words.push(cur); }
      cur.els.push(c);
    });
  });
  if (!words.length) return tl;

  // each unit: targets + its span [x0, x1) on the 0..N axis the range selector divides
  var units = [], N = 0;
  if (BASED_ON === "lines") {
    var byLine = {};
    words.forEach(function (w) {
      if (!byLine[w.li]) { byLine[w.li] = { els: [], x0: N, x1: N + 1 }; units.push(byLine[w.li]); N++; }
      byLine[w.li].els = byLine[w.li].els.concat(w.els);
    });
  } else if (BASED_ON === "characters" || BASED_ON === "characters_excluding_spaces") {
    var withSpaces = BASED_ON === "characters";         // a space / line break takes one slot
    words.forEach(function (w, wi) {
      if (withSpaces && wi > 0) {
        if (w.li === words[wi - 1].li) N++;             // the space between two words
        else if (COUNT_BREAKS) N++;                     // the line break (AE "\r")
      }
      w.els.forEach(function (el) {
        var len = Math.max(1, (el.textContent || "").replace(/\s+/g, "").length); // unsplit word
        units.push({ els: [el], x0: N, x1: N + len });
        N += len;
      });
    });
  } else {                                              // "words" (the preset)
    words.forEach(function (w, j) { units.push({ els: w.els, x0: j, x1: j + 1 }); });
    N = words.length;
  }

  // ---- shape + ease: selection of a point at axis fraction x (0..1) at sweep progress p ---------
  function bezier(x, x1, y1, x2, y2) {                  // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var k = 0; k < 48; k++) {
      var bx = 3 * (1 - s) * (1 - s) * s * x1 + 3 * (1 - s) * s * s * x2 + s * s * s - x;
      if (Math.abs(bx) < 1e-9) break;
      if (bx > 0) hi = s; else lo = s;
      var d = 3 * (1 - s) * (1 - s) * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2);
      var n = (d > 1e-6) ? s - bx / d : (lo + hi) / 2;
      s = (n > lo && n < hi) ? n : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * y1 + 3 * (1 - s) * s * s * y2 + s * s * s;
  }
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  var m0 = 1 - EASE_LOW / 100, m1 = 1 - EASE_HIGH / 100; // Hermite end slopes (alternative model)
  function easeShape(r) {                               // ramp value 0..1 -> eased selection 0..1
    if (r <= 0) return 0;
    if (r >= 1) return 1;
    if (!HERMITE) return bezier(r, bx1, by1, bx2, by2);
    var r2 = r * r, r3 = r2 * r;
    return clamp((-2 * r3 + 3 * r2) + m0 * (r3 - 2 * r2 + r) + m1 * (r3 - r2), 0, 1);
  }
  function selPoint(x, p) {                             // ramp up: below Start 0, past End 1
    var off = OFF0 + (OFF1 - OFF0) * p;                 // Offset keys, linear
    var s = (START + off) / 100, e = (END + off) / 100;
    return easeShape((x - s) / (e - s));
  }
  var SAMPLES = 32;
  function selUnit(u, p) {                              // Amount 100 %, Mode add, single selector
    if (!COVERAGE) return selPoint((u.x0 + u.x1) / 2 / N, p);
    var sum = 0;
    for (var q = 0; q < SAMPLES; q++) sum += selPoint((u.x0 + (u.x1 - u.x0) * (q + 0.5) / SAMPLES) / N, p);
    return sum / SAMPLES;
  }
  // sweep progress at which a unit is fully released (selection 0 from then on)
  function pRest(u) {
    var x = COVERAGE ? u.x1 / N : (u.x0 + u.x1) / 2 / N;
    return clamp((100 * x - START - OFF0) / (OFF1 - OFF0), 0, 1);
  }

  // ---- fit the IN into min(dur * 0.45, natural length): uniform time scale of the sweep --------
  // natural = the moment the last unit is released: 0.6667 * (1 + (N - 0.5) / N) / 2 for words
  var pMax = 0;
  units.forEach(function (u) { u.pr = pRest(u); if (u.pr > pMax) pMax = u.pr; });
  var natural = RANGE_S * pMax;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  var k = (natural > 1e-9 && natural > W) ? W / natural : 1;
  var SWEEP = k * RANGE_S;                              // real seconds for Offset -100 -> 100

  // ---- tweens: one per unit (all its characters), from t0 to the unit's release time ------------
  var risePx = RISE_EM * SIZE, shiftPx = SHIFT_EM * SIZE, blurPx = BLUR_EM * SIZE;
  units.forEach(function (u) {
    var end = Math.max(SWEEP * u.pr, 1e-3);
    var pr = u.pr;
    var ease = function (q) {                           // 1 - selection at tween progress q
      if (q >= 1) return 1;
      if (q <= 0) return 1 - selUnit(u, 0);
      return 1 - clamp(selUnit(u, q * pr), 0, 1);
    };
    var vf = { y: risePx, opacity: OP_FROM };
    var vt = { y: 0, opacity: 1, duration: end, ease: ease, immediateRender: true };
    if (shiftPx) { vf.x = shiftPx; vt.x = 0; }
    if (blurPx > 0.001) { vf.filter = "blur(" + blurPx.toFixed(4) + "px)"; vt.filter = "blur(0px)"; }
    tl.fromTo(u.els, vf, vt, t0);
    if (blurPx > 0.001) tl.set(u.els, { filter: "none" }, t0 + end); // drop the filter layer at rest
  });
  return tl;
}
