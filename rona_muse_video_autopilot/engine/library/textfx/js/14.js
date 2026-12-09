/* Kenyset text preset 14 - "Blur drop bounce by letter"
 * Rebuilt from the original preset (decoded numbers only; nothing in the original preset was
 * executed).  GSAP 3 only.  IN animation only: the preset has no OUT part, the text stays settled until
 * t0 + dur.
 *
 * After Effects original (comp 3840x3840 @ 60 fps, AE 2026), Animator 1:
 *   Range Selector 1       Based On lines, ramp up, ease high 50 / low 100, mode add, amount 100 %,
 *                          offset -100 -> +100 linear over 0 -> 0.716667 s (43 frames @ 60 fps)
 *   Expression Selector 1  Based On characters, Amount =
 *                            t = (time - inPoint) - 0.03 * textIndex      (0.03 = effect "Slider Control")
 *                            t >= 0 ? 150 * cos(2.5 * t * 2PI) / exp(7 t)  : value (= 100 %)
 *   properties at full selection: Position (0, -70, 0) px, Scale (100, 100, 185.19) %, Rotation 0,
 *                                 Opacity 0 %, Blur (24, 24) px
 * An Expression Selector has no Mode in AE: its Amount is what reaches the properties, and this expression
 * never reads selectorValue, so Range Selector 1 above it has no visible effect.  o.use_range = true
 * multiplies it back in (the "intersect" reading, see UNKNOWNS in the spec).
 * Scale x/y are 100 % (no-op); Scale z 185 % and Position z 0 do nothing to flat text; Rotation is 0.
 *
 * Per character, with a = selection (Amount / 100; 1 before the character starts, clamped to -1..1):
 *   y       = a * -0.21875 em    (-70 AE px / 320 px reference text; a < 0 = below the baseline)
 *   opacity = 1 - clamp(a, 0, 1)
 *   blur    = clamp(a, 0, 1) * 0.0225 em CSS sigma   (24 AE px x 0.3 / 320)
 *
 * Seek-safe: no callbacks, no real time, no randomness.  Every value is a pure function of timeline time,
 * computed in custom ease functions (ease(p) = 1 - a(t0 + p * span)).
 *
 * Optional o params (defaults = the preset): delay (0.03 s per textIndex), amp (150 %), freq (2.5 Hz),
 * decay (7 /s), rise_em (-0.21875, + = down), blur_em (0.0225 CSS sigma at full selection), opacity (0 %),
 * clamp (true), count_spaces (true = Based On "Characters"; false = "excluding spaces"), use_range (false).
 * color / accent / align are not animated by this preset (host styling).
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_14(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { return (typeof v === "number" && isFinite(v)) ? v : d; };
  if (!tl || !root || !(dur > 0)) return tl;
  t0 = num(t0, 0);

  // ---- decoded preset values ----------------------------------------------------------------------
  var AE_REF_FONT_PX = 320;                            // 3840 comp ~ 1080 frame: 90 px text x 3840/1080
  var cssSize = 0;
  try { cssSize = parseFloat(window.getComputedStyle(root).fontSize) || 0; } catch (e) { cssSize = 0; }
  var size = num(o.size_px, cssSize || 90);
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.03)));         // Slider Control > Slider: s per textIndex
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                     // expression amplitude 150 % -> 1.5
  var FREQ = Math.max(0.01, num(o.freq, 2.5));         // Hz
  var DECAY = Math.max(0, num(o.decay, 7));            // 1/s
  var riseY = num(o.rise_em, -70 / AE_REF_FONT_PX) * size;                       // px at full selection
  var blurPx = Math.max(0, num(o.blur_em, 24 * 0.3 / AE_REF_FONT_PX) * size);   // CSS sigma px
  var OP0 = Math.min(1, Math.max(0, num(o.opacity, 0) / 100));
  var CLAMP = o.clamp !== false;                       // Amount valid range -100..100 %
  var COUNT_SPACES = o.count_spaces !== false;
  var USE_RANGE = o.use_range === true || o.range_mix === true || o.selector === "intersect";
  var SWEEP = 43 / 60;                                 // Range Selector offset key span (s)
  var EASE_HIGH = 50, EASE_LOW = 100;                  // Range Selector Advanced > Ease High / Ease Low

  // ---- units: every visible .ch with its AE textIndex (1-based; spaces and line breaks take a slot) --
  var toArr = function (nl) { return Array.prototype.slice.call(nl || []); };
  var isWs = function (el) { return !/\S/.test(el.textContent || ""); };
  var lines = toArr(root.querySelectorAll(".ln"));
  if (!lines.length) lines = [root];
  var units = [], idx = 0, prev = null;
  lines.forEach(function (ln, li) {
    var chars = toArr(ln.querySelectorAll(".ch"));
    if (!chars.length) chars = toArr(ln.querySelectorAll(".wd"));   // unsplit fallback: word = unit
    if (!chars.length) chars = [ln];
    var prevWord = null;
    chars.forEach(function (ch, ci) {
      var word = ch.closest ? ch.closest(".wd") : null;
      if (COUNT_SPACES && prev && !isWs(prev) && !isWs(ch)) {
        if (ci === 0 && li > 0) idx += 1;               // the wrap space / return between lines
        else if (ci > 0 && word !== prevWord) idx += 1; // the space between words (not its own .ch)
      }
      var blank = isWs(ch);
      if (COUNT_SPACES || !blank) idx += 1;
      if (!blank) units.push({ el: ch, i: Math.max(1, idx), line: li });
      prevWord = word;
      prev = ch;
    });
  });
  if (!units.length) return tl;
  var nLast = units[units.length - 1].i;
  var nLines = lines.length;

  // ---- settle: end on the zero crossing of the cosine where the envelope is ~1 % (0.7 s) -----------
  var quarter = 1 / (4 * FREQ), T = quarter;
  while (AMP * Math.exp(-DECAY * T) > 0.0125 && T < 10) T += 2 * quarter;

  // ---- fit the IN into W = min(dur*0.45, natural) ---------------------------------------------------
  // natural = last character's start (DELAY*nLast) + T.  Too long -> shrink the stagger first (down to
  // 30 %), then speed the bounce up too; the stagger never takes more than half of the window.
  var natural = DELAY * nLast + T;
  var W = Math.max(1e-3, Math.min(dur * 0.45, natural));
  var D = DELAY, kb = 1;
  if (natural > W + 1e-9) {
    D = Math.max(DELAY * 0.3, (W - T) / nLast);
    if (D * nLast + T > W + 1e-9) {
      D = Math.min(D, 0.5 * W / nLast);
      kb = (W - D * nLast) / T;
    }
  }
  var len = T * kb;                                    // timeline seconds each character's bounce takes
  var sweep = SWEEP * kb;                              // range offset sweep (only with use_range)

  // ---- selection --------------------------------------------------------------------------------------
  function exprSel(t, i) {                             // Expression Selector Amount / 100 at t s after t0
    var tau = (t - D * i) / kb;                        // back to preset seconds
    if (tau < 0) return 1;                             // else { value } -> static Amount 100 %
    if (tau >= T) return 0;
    var a = AMP * Math.cos(2 * Math.PI * FREQ * tau) * Math.exp(-DECAY * tau);
    return CLAMP ? (a > 1 ? 1 : (a < -1 ? -1 : a)) : a;
  }
  function bezier(x, x1, y1, x2, y2) {                 // cubic-bezier y(x): bisection + Newton
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var k = 0; k < 30; k++) {
      var bx = 3 * (1 - s) * (1 - s) * s * x1 + 3 * (1 - s) * s * s * x2 + s * s * s - x;
      if (Math.abs(bx) < 1e-7) break;
      if (bx > 0) hi = s; else lo = s;
      var d = 3 * (1 - s) * (1 - s) * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2);
      var n = (d > 1e-6) ? s - bx / d : (lo + hi) / 2;
      s = (n > lo && n < hi) ? n : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * y1 + 3 * (1 - s) * s * s * y2 + s * s * s;
  }
  // Ease Low -> first control point, Ease High -> second (lottie-web TextSelectorProp): cubic-bezier(1,0,.5,1)
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  function rangeSel(t, line) {                         // Range Selector 1 (lines, ramp up) at a line's centre
    var p = sweep > 0 ? Math.min(Math.max(t / sweep, 0), 1) : 1;
    var off = -100 + 200 * p;
    var s = off / 100 * nLines, e = (100 + off) / 100 * nLines;
    var r = (line + 0.5 - s) / (e - s);
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }

  // ---- tweens: per character, from t0 to its settle time --------------------------------------------
  // String(+x.toFixed(3)): GSAP 3.14 misreads trailing zeros in a filter string ("blur(1.800px)" tweens
  // like 180 px), so the number is written without them ("blur(1.8px)").
  var blurStr = "blur(" + String(+blurPx.toFixed(3)) + "px)";
  units.forEach(function (u) {
    var span = D * u.i + len;                          // the bounce ends here (relative to t0)
    if (USE_RANGE) span = Math.min(span, sweep);       // range at 0 everywhere once the offset hits +100
    if (!(span > 0)) span = 1e-3;
    var A = function (p) {
      var t = (p <= 0 ? 0 : (p >= 1 ? 1 : p)) * span;
      if (p >= 1) return 0;
      var a = exprSel(t, u.i);
      return USE_RANGE ? a * rangeSel(t, u.line) : a;
    };
    var easeMove = function (p) { return 1 - A(p); };                                   // y (signed)
    var easeVis = function (p) { var a = A(p); return 1 - (a > 1 ? 1 : (a < 0 ? 0 : a)); };  // opacity, blur

    tl.fromTo(u.el, { y: riseY }, { y: 0, duration: span, ease: easeMove, immediateRender: true }, t0);
    var vFrom = { opacity: OP0 }, vTo = { opacity: 1, duration: span, ease: easeVis, immediateRender: true };
    if (blurPx > 0) { vFrom.filter = blurStr; vTo.filter = "blur(0px)"; }
    tl.fromTo(u.el, vFrom, vTo, t0);
    if (blurPx > 0) tl.set(u.el, { filter: "none" }, t0 + span);   // drop the filter layer once settled
  });
  return tl;
}
