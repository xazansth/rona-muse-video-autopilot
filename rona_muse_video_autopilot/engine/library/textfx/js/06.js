/*
 * ks_06 - "Spring slide-in by word, from the left" (Kenyset free pack, preset 06)
 * Source data: the original preset's decoded numbers
 * (nothing in the original preset was executed).
 *
 * After Effects original (comp 3840x3840 @ 60 fps):
 *   Animator 1 properties (= values AT FULL selection):
 *     Position (-104, 0, 0) px, Scale 80 %, Rotation 0, Opacity 0 %, Blur 15 px
 *   Selector 1: Range Selector (lines, ramp up, offset -100 -> 100 linear in 0.7167 s)
 *   Selector 2: Expression Selector, Based On = Words, Amount =
 *       t = (time - inPoint) - 0.05 * textIndex        // Slider Control = 0.05
 *       t >= 0 ? 150 * cos(2.5 * t * 2PI) / exp(7 t)   // damped cosine, percent
 *              : value (= 100 %)
 *   The expression never reads selectorValue, so in AE its result REPLACES the
 *   range selector above it: the Range Selector has no visible effect.
 *
 * Per word the selection amount a(t) = clamp(s/100, -1, 1) drives (AE linear blend
 * between normal state and the animator value):
 *   x       = shift * a            (a < 0 -> overshoot to the right)
 *   scale   = 1 - 0.2 * a          (per CHARACTER, AE default anchor grouping)
 *   opacity = clamp(1 - a, 0, 1)
 *   blur    = blurMax * max(a, 0)
 * which is a fromTo(affected -> normal) tween with ease(p) = 1 - a(p * L).
 *
 * Interface: ks_06(tl, root, t0, dur, o); GSAP 3 only, all tweens at absolute
 * times on the paused timeline tl (seconds). Deterministic, no randomness, no OUT
 * part (the original has none: the text stays settled until t0 + dur).
 * Optional o (defaults = the preset; the library-wide convention: delay in s, amp in %):
 *   delay 0.05 (s per word = the embedded Slider Control; alias stagger)
 *   amp 150 (% at u = 0; alias amplitude)   freq 2.5 (Hz)   decay 7 (1/s)
 *   spring_s (spring length, s; default = the first zero crossing after the envelope < 1.5 %, 0.7 s)
 *   index_base 1 (AE textIndex is 1-based: word 1 waits one delay; 0 = word 1 kicks at t0)
 *   shift_em -0.325 (x at full selection, - = from the left)   scale_from 0.8 (0..1)
 *   blur_em 0.0141 (CSS blur sigma, em of size_px)   ch_origin "50% 80%" (per-letter pivot)
 * color is set on root when given; accent / align are host styling (the markup carries them).
 * 06 has no Range Selector mode: in AE its range sweep is replaced by the expression.
 */
function ks_06(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { v = +v; return (v === v && v !== Infinity && v !== -Infinity) ? v : d; };
  var size = num(o.size_px, 90);
  // AE reference: 3840 px comp ~ 1080 px target width, text ~ 320 px (= 90 px x 3840/1080)
  var AE_REF_FONT_PX = 320;
  var stagger = Math.max(0, num(o.delay, num(o.stagger, 0.05)));        // Slider Control "Slider"
  var freq = Math.max(0.01, num(o.freq, 2.5));             // Hz
  var amp = num(o.amp, num(o.amplitude, 150));                         // percent
  var decay = Math.max(0.01, num(o.decay, 7.0));           // 1/s
  var indexBase = num(o.index_base, 1);                    // AE textIndex starts at 1
  var shiftEm = num(o.shift_em, -104 / AE_REF_FONT_PX);   // -0.325 em
  var scaleFrom = num(o.scale_from, 0.80);                 // Scale 80 %
  var blurEm = num(o.blur_em, 15 * 0.3 / AE_REF_FONT_PX);  // AE blurriness x 0.3 = CSS sigma
  var chOrigin = o.ch_origin || "50% 80%";                 // ~ baseline centre of each glyph

  var shiftPx = shiftEm * size;
  var blurPx = Math.max(0, blurEm * size);

  // Spring length: first zero crossing of cos() after the envelope drops below 1.5 %
  // (defaults: envelope < 1.5 % at 0.658 s, zero crossing at 0.7 s -> no jump at the end).
  var tEnv = Math.log(Math.max(Math.abs(amp), 1.5) / 1.5) / decay;
  var kz = Math.max(0, Math.ceil((tEnv * 4 * freq - 1) / 2));
  var L = (2 * kz + 1) / (4 * freq);
  if (o.spring_s != null) L = Math.max(0.05, num(o.spring_s, L));

  var toArr = function (nl) { return Array.prototype.slice.call(nl || []); };
  var words = toArr(root.querySelectorAll(".wd"));
  if (!words.length) words = toArr(root.querySelectorAll(".ln"));
  if (!words.length) words = [root];
  var n = words.length;

  // Natural IN length: last word (textIndex n) starts at stagger * n, then L of spring.
  var natural = stagger * (n - 1 + indexBase) + L;
  var budget = Math.min(Math.max(0, num(dur, natural)) * 0.45, natural);
  var k = natural > 0 ? Math.max(0.001, Math.min(1, budget / natural)) : 1; // uniform time squeeze

  var amt = function (t) {           // AE expression amount (fraction), clamped to [-1, 1]
    var s = amp * Math.cos(freq * t * 2 * Math.PI) / Math.exp(decay * t) / 100;
    return s > 1 ? 1 : (s < -1 ? -1 : s);
  };
  var easeMove = function (p) { return p >= 1 ? 1 : 1 - amt((p < 0 ? 0 : p) * L); };
  var easeVis = function (p) { var e = easeMove(p); return e > 1 ? 1 : (e < 0 ? 0 : e); };

  if (o.color) gsap.set(root, { color: o.color });

  words.forEach(function (w, i) {
    var start = t0 + k * stagger * (i + indexBase);
    var d = k * L;
    tl.fromTo(w, { x: shiftPx }, { x: 0, duration: d, ease: easeMove, immediateRender: true }, start);
    tl.fromTo(w, { opacity: 0, filter: "blur(" + blurPx + "px)" },
                 { opacity: 1, filter: "blur(0px)", duration: d, ease: easeVis, immediateRender: true }, start);
    tl.set(w, { filter: "none" }, start + d);
    var chars = toArr(w.querySelectorAll(".ch"));
    var sc = chars.length ? chars : [w];
    tl.fromTo(sc, { scale: scaleFrom, transformOrigin: chOrigin },
                  { scale: 1, transformOrigin: chOrigin, duration: d, ease: easeMove, immediateRender: true }, start);
  });
  return tl;
}
