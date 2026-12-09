/*
 * ks_18 - "Spring blur drop by word" (Kenyset free pack, preset 18)
 * Source data: the original preset's decoded numbers
 * (nothing in the original preset was executed).
 *
 * After Effects original (comp 3840x3840 @ 60 fps), structure identical to 07:
 *   Animator 1 properties (= values AT FULL selection):
 *     Position (0, -60, 0) px (= 60 px UP), Scale (100, 100, 1111) % (2-D no-op),
 *     Rotation 0, Opacity 0 %, Blur (15, 15)
 *   Selector 1: Range Selector (Based On Words, Ramp Up, Ease High +50 / Low +100,
 *               Amount 100 %, Offset -100 -> 100 linear in 0.7167 s = 43 frames @ 60 fps)
 *   Selector 2: Expression Selector, Based On = Words, Amount =
 *       t = (time - inPoint) - 0.08 * textIndex        // Slider Control = 0.08
 *       t >= 0 ? 150 * cos(2.5 * t * 2PI) / exp(7 t)   // damped cosine, percent
 *              : value (= 100 %)
 *   The Expression Selector has no Mode; its Amount is the selection handed to the
 *   properties, and the chain above it only reaches it through selectorValue, which
 *   this expression never reads. So in AE the Range Selector has no visible effect
 *   (o.use_range = true multiplies it back in, as if the expression returned
 *   selectorValue * s / 100; same reading as 07).
 *
 * Per word, selection a = S/100 (S clamped to -100..100 like a selector amount) blends
 * AE-style between the normal state and the animator values:
 *   y       = drop_em * size * a     (drop_em = -60/320 em; a > 0 above rest, a < 0 overshoot BELOW)
 *   opacity = clamp(1 - a, 0, 1)
 *   blur    = blur_em * size * max(a, 0)
 * Each is a fromTo(full selection -> normal) tween whose ease is e(p) = 1 - a(p*span)
 * (custom ease functions only: pure functions of progress, safe for frame seeking,
 * no onUpdate callbacks, which HyperFrames may suppress while seeking).
 *
 * Interface: ks_18(tl, root, t0, dur, o); GSAP 3 only, every tween at an absolute time
 * on the paused timeline tl (seconds). Deterministic (no randomness, no real time).
 * No OUT part (the original has none): the text stays settled until t0 + dur.
 * Optional o (the library-wide convention: delay in s, amp in %): delay (s per word, 0.08 = the
 * embedded Slider Control; alias stagger), index_base (1), freq (2.5 Hz), amp (150 %; alias
 * amplitude), decay (7 /s), settle_s (0.70), drop_em (-0.1875), shift_em (0), scale_from (1),
 * blur_em (0.01406), ch_origin ("50% 80%"), clamp (true), use_range (false; aliases range_mix: true,
 * selector: "intersect"), ease_high (50), ease_low (100), range_s (0.716667).
 */
function ks_18(tl, root, t0, dur, o) {
  o = o || {};
  if (!root) return tl;
  var num = function (v, d) { v = +v; return (v === v && v !== Infinity && v !== -Infinity) ? v : d; };
  var cssSize = 0;
  try { cssSize = parseFloat(window.getComputedStyle(root).fontSize) || 0; } catch (e) { cssSize = 0; }
  var size = num(o.size_px, cssSize || 90);
  t0 = num(t0, 0);

  // AE px -> em: the 3840 px comp fitted to a 1080 px frame width, AE text taken as
  // 320 px (= 90 px x 3840/1080), same scale as 05 / 06 / 07. AE Blur x 0.3 = CSS sigma.
  var AE_REF_FONT_PX = 320;
  var stagger = Math.max(0, num(o.delay, num(o.stagger, 0.08)));          // Slider Control "Slider" (s per textIndex)
  var indexBase = num(o.index_base, 1);                      // AE textIndex starts at 1
  var freq = Math.max(0.01, num(o.freq, 2.5));               // Hz
  var amp = num(o.amp, num(o.amplitude, 150));                           // percent
  var decay = Math.max(0.01, num(o.decay, 7.0));             // 1/s
  var dropEm = num(o.drop_em, -60 / AE_REF_FONT_PX);        // -0.1875 em (AE y -60 = up)
  var shiftEm = num(o.shift_em, 0);                          // AE Position x 0
  var scaleFrom = num(o.scale_from, 1);                      // AE Scale 100 % (no-op)
  var blurEm = num(o.blur_em, 15 * 0.3 / AE_REF_FONT_PX);   // 0.01406 em sigma
  var chOrigin = o.ch_origin || "50% 80%";                   // ~ baseline centre (AE character anchor)
  var clampSel = o.clamp !== false;                          // selector amount kept in -100..100 %
  var useRange = (o.use_range === true || o.range_mix === true || o.selector === "intersect");
  var SWEEP = Math.max(0.001, num(o.range_s, 43 / 60));      // Range Selector offset key span (s)
  var EASE_HIGH = num(o.ease_high, 50), EASE_LOW = num(o.ease_low, 100); // Range Selector Advanced

  var dropPx = dropEm * size;
  var shiftPx = shiftEm * size;
  var blurPx = Math.max(0, Math.round(blurEm * size * 1000) / 1000);

  // Spring length: first zero crossing of cos() after the envelope drops below 1.5 %
  // (defaults: envelope < 1.5 % at 0.658 s, zero crossing at 0.7 s -> no jump at the end).
  var tEnv = Math.log(Math.max(Math.abs(amp), 1.5) / 1.5) / decay;
  var kz = Math.max(0, Math.ceil((tEnv * 4 * freq - 1) / 2));
  var L = (2 * kz + 1) / (4 * freq);
  if (o.settle_s != null) L = Math.max(0.05, num(o.settle_s, L));

  // ---- units: every .wd (Based On Words; textIndex = 1-based word index over all lines)
  var toArr = function (nl) { return Array.prototype.slice.call(nl || []); };
  var words = toArr(root.querySelectorAll(".wd")).filter(function (w) {
    return /\S/.test(w.textContent || "");                   // a space-only .wd is not an AE word
  });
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

  // Range Selector 1 (only with o.use_range): Ramp Up, Start 0 / End 100, sampled at the
  // word centre, eased with the lottie-web Ease Low/High -> cubic-bezier mapping:
  // Low +100 / High +50 -> cubic-bezier(1, 0, 0.5, 1).
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  var bezier = function (x) {                                // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var q = 0; q < 40; q++) {
      var bx = 3 * (1 - s) * (1 - s) * s * bx1 + 3 * (1 - s) * s * s * bx2 + s * s * s - x;
      if (Math.abs(bx) < 1e-7) break;
      if (bx > 0) hi = s; else lo = s;
      var dd = 3 * (1 - s) * (1 - s) * bx1 + 6 * (1 - s) * s * (bx2 - bx1) + 3 * s * s * (1 - bx2);
      var nx = dd > 1e-6 ? s - bx / dd : (lo + hi) / 2;
      s = (nx > lo && nx < hi) ? nx : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * by1 + 3 * (1 - s) * s * s * by2 + s * s * s;
  };
  var rangeSel = function (j, u) {                           // u = AE seconds since t0; 0..100 %
    var off = -100 + 200 * Math.min(1, Math.max(0, u / SWEEP));
    var r = (j + 0.5) / n - off / 100;                       // (centre - start) / (end - start)
    return 100 * bezier(r < 0 ? 0 : (r > 1 ? 1 : r));        // Amount 100 %
  };

  if (o.color) gsap.set(root, { color: o.color });

  words.forEach(function (w, j) {
    var delay = stagger * (j + indexBase);                    // AE myDelay = delay * textIndex
    var span = useRange ? Math.max(delay + L, SWEEP) : delay + L; // AE seconds
    var S = function (p) {                                    // selection, percent, p in (0,1)
      var u = p * span;
      var s = u < delay ? 100 : (u - delay >= L ? 0 : sExpr(u - delay)); // `value` = static 100 %
      return useRange ? s * rangeSel(j, u) / 100 : s;
    };
    var eMove = function (p) { return p <= 0 ? 0 : (p >= 1 ? 1 : 1 - S(p) / 100); };
    var eVis = function (p) { var e = eMove(p); return e < 0 ? 0 : (e > 1 ? 1 : e); };
    var eBlur = function (p) { return p <= 0 ? 0 : (p >= 1 ? 1 : 1 - Math.max(0, S(p)) / 100); };
    var d = Math.max(0.001, k * span);                        // real seconds on tl

    var from = { y: dropPx }, to = { y: 0 };
    if (shiftPx) { from.x = shiftPx; to.x = 0; }
    to.duration = d; to.ease = eMove; to.immediateRender = true;
    tl.fromTo(w, from, to, t0);
    tl.fromTo(w, { opacity: 0 }, { opacity: 1, duration: d, ease: eVis, immediateRender: true }, t0);
    if (blurPx > 0) {
      tl.fromTo(w, { filter: "blur(" + blurPx + "px)" },
        { filter: "blur(0px)", duration: d, ease: eBlur, immediateRender: true }, t0);
      tl.set(w, { filter: "none" }, t0 + d);                  // drop the filter layer at rest
    }
    if (scaleFrom !== 1) {                                    // AE Scale is 100 % here: off by default
      var chars = toArr(w.querySelectorAll(".ch"));
      var sc = chars.length ? chars : [w];
      tl.fromTo(sc, { scale: scaleFrom, transformOrigin: chOrigin },
        { scale: 1, transformOrigin: chOrigin, duration: d, ease: eMove, immediateRender: true }, t0);
    }
  });
  return tl;
}
