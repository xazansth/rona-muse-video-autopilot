/*
 * ks_07 - "Spring slide-in by word, from the right" (Kenyset free pack, preset 07)
 * Source data: the original preset's decoded numbers
 * (nothing in the original preset was executed).
 *
 * After Effects original (comp 3840x3840 @ 60 fps):
 *   Animator 1 properties (= values AT FULL selection):
 *     Position (+94, 0, 0) px, Scale 80 %, Rotation 0, Opacity 0 %, Blur 15 px
 *   Selector 1: Range Selector (Based On Words, Ramp Up, Ease High -100 / Low +100,
 *               Amount 100 %, Offset -100 -> 100 linear in 0.7167 s = 43 frames @ 60 fps)
 *   Selector 2: Expression Selector, Based On = Words, Amount =
 *       t = (time - inPoint) - 0.03 * textIndex        // Slider Control = 0.03
 *       t >= 0 ? 150 * cos(2.5 * t * 2PI) / exp(7 t)   // damped cosine, percent
 *              : value (= 100 %)
 *   The Expression Selector has no Mode; its Amount is the selection handed to the
 *   properties and the chain above it only reaches it through selectorValue, which
 *   this expression never reads. So in AE the Range Selector has no visible effect
 *   (o.use_range = true multiplies it back in, as if the expression returned
 *   selectorValue * s / 100).
 *
 * Per word, selection S (percent, clamped to -100..100 like a selector amount) blends
 * AE-style between the normal state and the animator values:
 *   x       = shift * S/100          (S < 0 -> overshoot to the LEFT of the rest place)
 *   scale   = 1 - 0.2 * S/100        (per CHARACTER, AE default anchor grouping)
 *   opacity = clamp(1 - S/100, 0, 1)
 *   blur    = blurMax * max(S, 0)/100
 * Each is a fromTo(full selection -> normal) tween whose ease is e(p) = 1 - S(p*span)/100
 * (custom ease functions only: pure functions of progress, safe for frame seeking,
 * no onUpdate callbacks, which HyperFrames may suppress while seeking).
 *
 * Interface: ks_07(tl, root, t0, dur, o); GSAP 3 only, every tween at an absolute time
 * on the paused timeline tl (seconds). Deterministic (no randomness, no real time).
 * No OUT part (the original has none): the text stays settled until t0 + dur.
 * Optional o (defaults = the preset; the library-wide convention: delay in s, amp in %):
 *   delay 0.03 (s per word = the embedded Slider Control; alias stagger)
 *   amp 150 (% at u = 0; alias amplitude)   freq 2.5 (Hz)   decay 7 (1/s)
 *   settle_s (spring length, s; default = the first zero crossing after the envelope < 1.5 %, 0.7 s)
 *   index_base 1 (AE textIndex is 1-based; 0 = word 1 kicks at t0)
 *   shift_em 0.294 (x at full selection, + = from the right)   scale_from 0.8 (0..1)
 *   blur_em 0.0141 (CSS blur sigma, em of size_px)   ch_origin "50% 80%" (per-letter pivot)
 *   clamp true (selection kept in -100..100 %)
 *   use_range false (true = multiply the Range Selector back in; aliases range_mix: true,
 *   selector: "intersect")
 * color is set on root when given; accent / align are host styling (the markup carries them).
 */
function ks_07(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { v = +v; return (v === v && v !== Infinity && v !== -Infinity) ? v : d; };
  var cssSize = 0;
  try { cssSize = parseFloat(window.getComputedStyle(root).fontSize) || 0; } catch (e) { cssSize = 0; }
  var size = num(o.size_px, cssSize || 90);

  // AE px -> em: 3840 px comp ~ 1080 px target width, so the AE text is taken as
  // 320 px (= 90 px x 3840/1080). AE Blur (blurriness) x 0.3 = CSS blur() sigma.
  var AE_REF_FONT_PX = 320;
  var stagger = Math.max(0, num(o.delay, num(o.stagger, 0.03)));          // Slider Control "Slider" (s per textIndex)
  var indexBase = num(o.index_base, 1);                      // AE textIndex starts at 1
  var freq = Math.max(0.01, num(o.freq, 2.5));               // Hz
  var amp = num(o.amp, num(o.amplitude, 150));                           // percent
  var decay = Math.max(0.01, num(o.decay, 7.0));             // 1/s
  var shiftEm = num(o.shift_em, 94 / AE_REF_FONT_PX);       // +0.294 em (from the right)
  var scaleFrom = num(o.scale_from, 0.80);                   // Scale 80 %
  var blurEm = num(o.blur_em, 15 * 0.3 / AE_REF_FONT_PX);   // 0.0141 em sigma
  var chOrigin = o.ch_origin || "50% 80%";                   // ~ baseline centre (AE character anchor)
  var clampSel = o.clamp !== false;                          // selector amount kept in -100..100 %
  var useRange = (o.use_range === true || o.range_mix === true || o.selector === "intersect");
  var SWEEP = 43 / 60;                                       // Range Selector offset key span (s)
  var EASE_HIGH = -100, EASE_LOW = 100;                      // Range Selector Advanced

  var shiftPx = shiftEm * size;
  var blurPx = Math.max(0, blurEm * size);

  // Spring length: first zero crossing of cos() after the envelope drops below 1.5 %
  // (defaults: envelope < 1.5 % at 0.658 s, zero crossing at 0.7 s -> no jump at the end).
  var tEnv = Math.log(Math.max(Math.abs(amp), 1.5) / 1.5) / decay;
  var kz = Math.max(0, Math.ceil((tEnv * 4 * freq - 1) / 2));
  var L = (2 * kz + 1) / (4 * freq);
  if (o.settle_s != null) L = Math.max(0.05, num(o.settle_s, L));

  // ---- units: every .wd (Based On Words; textIndex = 1-based word index over all lines)
  var toArr = function (nl) { return Array.prototype.slice.call(nl || []); };
  var words = toArr(root.querySelectorAll(".wd"));
  if (!words.length) words = toArr(root.querySelectorAll(".ln"));
  if (!words.length) words = [root];
  var n = words.length;

  // Natural IN length: last word (textIndex n) starts at stagger * n, then L of spring.
  var natural = stagger * (n - 1 + indexBase) + L;
  if (useRange) natural = Math.max(natural, SWEEP);
  var budget = Math.min(Math.max(0, num(dur, natural / 0.45)) * 0.45, natural);
  var k = natural > 0 ? Math.max(0.001, Math.min(1, budget / natural)) : 1; // uniform time squeeze

  // AE expression amount (percent) at AE time u after the word's own start
  var sExpr = function (u) {
    var s = amp * Math.cos(freq * u * 2 * Math.PI) / Math.exp(decay * u);
    return clampSel ? (s > 100 ? 100 : (s < -100 ? -100 : s)) : s;
  };
  // Range Selector 1 (only with o.use_range): Ramp Up across the words, eased
  // (Hermite end slopes 1 - ease/100 -> u^2 for Low +100 / High -100), per word =
  // average of the shape over that word's share of the 0-100 % axis.
  var m0 = 1 - EASE_LOW / 100, m1 = 1 - EASE_HIGH / 100;
  var ramp = function (u) {
    if (u <= 0) return 0;
    if (u >= 1) return 1;
    var u2 = u * u, u3 = u2 * u;
    return (-2 * u3 + 3 * u2) + m0 * (u3 - 2 * u2 + u) + m1 * (u3 - u2);
  };
  var rangeSel = function (j, u) {                           // u = AE seconds since t0
    var off = -100 + 200 * Math.min(1, Math.max(0, u / SWEEP));
    var a = 100 * j / n, b = 100 * (j + 1) / n, m = 24, sum = 0;
    for (var q = 0; q < m; q++) sum += ramp((a + (b - a) * (q + 0.5) / m - off) / 100);
    return 100 * sum / m;                                     // Amount 100 %
  };

  if (o.color) gsap.set(root, { color: o.color });

  words.forEach(function (w, j) {
    var delay = stagger * (j + indexBase);                    // AE myDelay = delay * textIndex
    var span = useRange ? Math.max(delay + L, SWEEP) : delay + L; // AE seconds
    var S = function (p) {                                    // selection, percent, p in (0,1)
      var u = p * span;
      var s = u < delay ? 100 : sExpr(u - delay);             // `value` = static Amount 100 %
      return useRange ? s * rangeSel(j, u) / 100 : s;
    };
    var eMove = function (p) { return p <= 0 ? 0 : (p >= 1 ? 1 : 1 - S(p) / 100); };
    var eVis = function (p) { var e = eMove(p); return e < 0 ? 0 : (e > 1 ? 1 : e); };
    var eBlur = function (p) { return p <= 0 ? 0 : (p >= 1 ? 1 : 1 - Math.max(0, S(p)) / 100); };
    var d = k * span;                                         // real seconds on tl

    tl.fromTo(w, { x: shiftPx }, { x: 0, duration: d, ease: eMove, immediateRender: true }, t0);
    tl.fromTo(w, { opacity: 0 }, { opacity: 1, duration: d, ease: eVis, immediateRender: true }, t0);
    if (blurPx > 0) {
      tl.fromTo(w, { filter: "blur(" + blurPx.toFixed(3) + "px)" },
        { filter: "blur(0px)", duration: d, ease: eBlur, immediateRender: true }, t0);
      tl.set(w, { filter: "none" }, t0 + d);
    }
    var chars = toArr(w.querySelectorAll(".ch"));
    var sc = chars.length ? chars : [w];
    tl.fromTo(sc, { scale: scaleFrom, transformOrigin: chOrigin },
      { scale: 1, transformOrigin: chOrigin, duration: d, ease: eMove, immediateRender: true }, t0);
  });
  return tl;
}
