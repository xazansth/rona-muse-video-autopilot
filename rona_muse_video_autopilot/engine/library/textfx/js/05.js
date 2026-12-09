/*
 * ks_05 - "Spring slide-in by letter, from the left" (Kenyset free pack, preset 05)
 * Source data: the original preset's decoded numbers
 * (nothing in the original preset was executed).
 *
 * After Effects original (comp 3840x3840 @ 60 fps):
 *   Animator 1 properties (= values AT FULL selection):
 *     Position (-104, 0, 0) px, Scale 80 %, Rotation 0, Opacity 0 %, Blur 36 px
 *   Selector 1: Range Selector (Based On Lines, Ramp Up, Ease High -100 / Low +100,
 *               Offset -100 -> 100 linear in 0.7167 s = 43 frames @ 60 fps)
 *   Selector 2: Expression Selector, Based On = Characters (spaces count), Amount =
 *       t = (time - inPoint) - 0.02 * textIndex        // Slider Control = 0.02
 *       t >= 0 ? 150 * cos(2.5 * t * 2PI) / exp(7 t)   // damped cosine, percent
 *              : value (= 100 %)
 *   The expression never reads selectorValue, so in AE its result REPLACES the
 *   chain above it: the Range Selector has no visible effect (o.use_range = true
 *   multiplies it back in, as if the expression returned selectorValue * s / 100).
 *
 * Per character, selection S (percent) blends AE-style between normal state and the
 * animator values:  x = shift * S/100, scale = 1 - 0.2 * S/100,
 * opacity = clamp(1 - S/100, 0, 1), blur = blurMax * max(S, 0)/100.
 * Each is a fromTo(full selection -> normal) tween whose ease is e(p) = 1 - S(p*span)/100
 * (custom ease functions only: pure functions of progress, safe for frame seeking).
 *
 * Interface: ks_05(tl, root, t0, dur, o); GSAP 3 only, every tween at an absolute time
 * on the paused timeline tl (seconds). Deterministic (no randomness, no real time).
 * No OUT part (the original has none): the text stays settled until t0 + dur.
 * Optional o (defaults = the preset; the library-wide convention: delay in s, amp in %):
 *   delay 0.02 (s per textIndex = the embedded Slider Control; alias stagger)
 *   amp 150 (% at u = 0; alias amplitude)   freq 2.5 (Hz)   decay 7 (1/s)
 *   settle_s 0.7 (spring length, s)   shift_em -0.325 (x at full selection, - = from the left)
 *   scale_from 0.8 (0..1)   blur_em 0.03375 (CSS blur sigma, em of size_px)
 *   ch_origin "50% 80%" (per-letter pivot)   count_spaces true (spaces take a textIndex slot)
 *   use_range false (true = multiply the Range Selector back in; aliases range_mix: true,
 *   selector: "intersect")
 * color is set on root when given; accent / align are host styling (the markup carries them).
 */
function ks_05(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { v = +v; return (v === v && v !== Infinity && v !== -Infinity) ? v : d; };
  var cssSize = 0;
  try { cssSize = parseFloat(window.getComputedStyle(root).fontSize) || 0; } catch (e) { cssSize = 0; }
  var size = num(o.size_px, cssSize || 90);

  // AE px -> em: 3840 px comp ~ 1080 px target width, so the AE text is taken as
  // 320 px (= 90 px x 3840/1080). AE Blur (blurriness) x 0.3 = CSS blur() sigma.
  var AE_REF_FONT_PX = 320;
  var stagger = Math.max(0, num(o.delay, num(o.stagger, 0.02)));          // Slider Control "Slider" (s per textIndex)
  var freq = Math.max(0.01, num(o.freq, 2.5));               // Hz
  var amp = num(o.amp, num(o.amplitude, 150));                           // percent
  var decay = Math.max(0.01, num(o.decay, 7.0));             // 1/s
  var settle = Math.max(0.05, num(o.settle_s, 0.7));        // s(0.7) = 0 exactly: zero crossing, envelope 1.1 %
  var shiftEm = num(o.shift_em, -104 / AE_REF_FONT_PX);     // -0.325 em (from the left)
  var scaleFrom = num(o.scale_from, 0.80);                   // Scale 80 %
  var blurEm = num(o.blur_em, 36 * 0.3 / AE_REF_FONT_PX);   // 0.03375 em sigma
  var origin = o.ch_origin || "50% 80%";                     // ~ baseline centre (AE character anchor)
  var countSpaces = o.count_spaces !== false;                // Based On "Characters" counts spaces
  var useRange = (o.use_range === true || o.range_mix === true || o.selector === "intersect");
  var SWEEP = 43 / 60;                                       // Range Selector offset key span (s)
  var EASE_HIGH = -100, EASE_LOW = 100;                      // Range Selector Advanced

  var shiftPx = shiftEm * size;
  var blurPx = Math.max(0, blurEm * size);

  // ---- units: every .ch with its AE textIndex (1-based; spaces / line breaks count)
  var toArr = function (nl) { return Array.prototype.slice.call(nl || []); };
  var isWs = function (el) { return !el || !/\S/.test(el.textContent || ""); };
  var lines = toArr(root.querySelectorAll(".ln"));
  if (!lines.length) lines = [root];
  var units = [];
  var idx = 0;
  var prev = null;                                            // previous .ch element
  lines.forEach(function (ln, li) {
    var chars = toArr(ln.querySelectorAll(".ch"));
    var prevWord = null;
    chars.forEach(function (ch, ci) {
      var word = ch.closest ? ch.closest(".wd") : null;
      if (countSpaces && prev && !isWs(prev) && !isWs(ch)) {
        if (ci === 0 && li > 0) idx += 1;                     // the wrap space / return between lines
        else if (ci > 0 && word !== prevWord) idx += 1;       // the space between words (not a .ch)
      }
      if (countSpaces || !isWs(ch)) idx += 1;
      units.push({ el: ch, idx: Math.max(idx, 1), line: li });
      prevWord = word;
      prev = ch;
    });
  });
  if (!units.length) return tl;
  var idxMax = units[units.length - 1].idx;
  var nLines = lines.length;

  // ---- timing: IN must end by min(dur * 0.45, natural). Squeeze factor k is split:
  // the spring keeps more of its speed (sqrt k) and the cascade gives more, but the
  // cascade never drops below half of a uniform squeeze.
  var cascN = stagger * idxMax;                               // last letter starts here
  var natural = useRange ? Math.max(cascN + settle, SWEEP) : cascN + settle;
  var dd = +dur;
  var budget = (dd > 0 && isFinite(dd)) ? Math.min(dd * 0.45, natural) : natural;
  var k = natural > 0 ? Math.max(0.001, Math.min(1, budget / natural)) : 1;
  var kb = 1, kc = 1;
  if (k < 1) {
    kb = Math.min(Math.sqrt(k), (budget - 0.5 * k * cascN) / settle);
    kb = Math.max(k, kb);
    kc = cascN > 0 ? Math.max(0, (budget - settle * kb) / cascN) : 1;
  }
  var D = settle * kb;                                        // spring length per letter
  var st = stagger * kc;                                      // squeezed stagger
  var sweep = Math.min(SWEEP * kb, budget);                   // only used with o.use_range

  // AE expression on squeezed time (u = original expression time)
  var sExpr = function (t) {
    var u = t / kb;
    return amp * Math.cos(freq * u * 2 * Math.PI) / Math.exp(decay * u);
  };
  // Range Selector 1: Ramp Up, eased (Hermite slopes 1 - ease/100 -> u^2 here),
  // per line = average of the shape over the line's span of the 0-100 % axis.
  var m0 = 1 - EASE_LOW / 100, m1 = 1 - EASE_HIGH / 100;
  var ramp = function (u) {
    if (u <= 0) return 0;
    if (u >= 1) return 1;
    var u2 = u * u, u3 = u2 * u;
    return (-2 * u3 + 3 * u2) + m0 * (u3 - 2 * u2 + u) + m1 * (u3 - u2);
  };
  var rangeSel = function (line, t) {
    var off = -100 + 200 * Math.min(1, Math.max(0, t / sweep));
    var a = 100 * line / nLines, b = 100 * (line + 1) / nLines, n = 24, sum = 0;
    for (var j = 0; j < n; j++) sum += ramp((a + (b - a) * (j + 0.5) / n - off) / 100);
    return 100 * sum / n;                                     // Amount 100 %
  };

  if (o.color) gsap.set(root, { color: o.color });

  units.forEach(function (u) {
    var delay = st * u.idx;
    var span = useRange ? Math.max(delay + D, sweep) : delay + D;
    var S = function (p) {                                    // combined selection, percent
      var t = p * span;
      var s = t < delay ? 100 : sExpr(t - delay);             // `value` = static Amount 100 %
      return useRange ? s * rangeSel(u.line, t) / 100 : s;
    };
    var eMove = function (p) { return p <= 0 ? 0 : (p >= 1 ? 1 : 1 - S(p) / 100); };
    var eVis = function (p) { var e = eMove(p); return e < 0 ? 0 : (e > 1 ? 1 : e); };
    var eBlur = function (p) { return p <= 0 ? 0 : (p >= 1 ? 1 : 1 - Math.max(0, S(p)) / 100); };

    tl.fromTo(u.el, { x: shiftPx, scale: scaleFrom, transformOrigin: origin },
      { x: 0, scale: 1, transformOrigin: origin, duration: span, ease: eMove, immediateRender: true }, t0);
    tl.fromTo(u.el, { opacity: 0 },
      { opacity: 1, duration: span, ease: eVis, immediateRender: true }, t0);
    tl.fromTo(u.el, { filter: "blur(" + blurPx + "px)" },
      { filter: "blur(0px)", duration: span, ease: eBlur, immediateRender: true }, t0);
    tl.set(u.el, { filter: "none" }, t0 + span);
  });
  return tl;
}
