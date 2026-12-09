/* Kenyset text preset 04 - "Elastic blur slide-in by line"
 *
 * Rebuilt from the original preset's decoded numbers (never executed):
 *   Animator 1 properties (= the state at FULL selection):
 *     Position [-104, 0] AE px, Opacity 0 %, Blur [20, 20] AE px,
 *     Scale [100, 100] and Rotation 0 = no-op (Scale z 125 is ignored on 2-D text).
 *   Selector 1  Range Selector, Based On lines, offset -100 -> 100 linear 0.717 s,
 *               ramp up, ease high 50 / low 100.
 *   Selector 2  Expression Selector, Based On lines (it has NO Mode property):
 *               amount = 150 * cos(2.5 * 2PI * u) / exp(7 * u),
 *               u = (time - inPoint) - 0.02 * textIndex   (Slider Control = 0.02 s),
 *               u < 0 -> the static amount 100 (fully selected).
 *   An Expression Selector's Amount replaces the selection built by the selectors
 *   above it (they only reach it through selectorValue, which this expression never
 *   reads), so the Range Selector has no visible effect.  What remains per line:
 *     x       = -0.305 em * sel/100          (slides in from the left, overshoots right)
 *     opacity = clamp(1 - sel/100, 0, 1)
 *     blur    = max(0, sel)/100 * 0.0176 em  (CSS blur sigma)
 *   AE px -> em: x 1080/3840 (3840 comp fit to a 1080-wide frame) / 96 px reference
 *   text size; AE blur -> CSS sigma x 0.3 (lottie-web's blurriness-to-sigma factor).
 *
 * Interface: ks_04(tl, root, t0, dur, o) - tl = paused GSAP 3 timeline in video seconds,
 * root holds .ln > .wd > .ch spans, o = {color, accent, size_px, align, ...}.
 * Optional o params (defaults = the preset): delay (s per line, 0.02), travel_em (-0.305),
 * blur_em (0.0176), amp (150), freq (2.5), decay (7), clamp (true).
 * The motion is the damped cosine itself, written as GSAP custom ease functions, so it
 * is exact at any seek time: no onUpdate, no Math.random, no real time.
 * No OUT part in this preset: the text holds until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_04(tl, root, t0, dur, o) {
  o = o || {};
  var size = +o.size_px > 0 ? +o.size_px : 96;
  var AE_EM = 1080 / 3840 / 96;                       // AE comp px -> em of o.size_px
  var num = function (v, d) { return (v === undefined || v === null || isNaN(+v)) ? d : +v; };

  var travel = num(o.travel_em, -104 * AE_EM) * size; // px, x offset at full selection
  var blurPx = num(o.blur_em, 20 * 0.3 * AE_EM) * size; // px, CSS blur sigma at full selection
  var delay = num(o.delay, num(o.stagger, 0.02));                     // s per line (textIndex is 1-based)
  var amp = num(o.amp, num(o.amplitude, 150));                          // % at u = 0
  var freq = num(o.freq, 2.5);                        // Hz
  var decay = Math.max(0.001, num(o.decay, 7));       // 1/s
  var clampSel = o.clamp !== false;                   // AE keeps a selection inside -100..100 %

  // natural length of one line: until the envelope amp*exp(-decay*u) is under 1 %
  // (ln(150)/7 = 0.716 s - the same 43 frames @ 60 fps as the range selector's key)
  var settle = Math.max(0.05, Math.log(Math.max(Math.abs(amp), 1.01)) / decay);
  var TAU = 2 * Math.PI;
  var raw = function (u) { return amp * Math.cos(freq * TAU * u) * Math.exp(-decay * u); };
  var tail = raw(settle);                             // ~0.26 %, faded out linearly so p = 1 is exact rest

  // selection in % at progress p (0..1) of a line's IN
  var sel = function (p) {
    var s = raw(p * settle) - p * tail;
    return clampSel ? Math.max(-100, Math.min(100, s)) : s;
  };
  // GSAP custom eases: value = from + (to - from) * ease(p)
  var easePos = function (p) { return p >= 1 ? 1 : 1 - sel(p) / 100; };
  var easeOpa = function (p) { return p >= 1 ? 1 : Math.max(0, Math.min(1, 1 - sel(p) / 100)); };
  var easeBlur = function (p) { return p >= 1 ? 1 : 1 - Math.max(0, sel(p)) / 100; };

  var found = root.querySelectorAll('.ln');
  var units = found.length ? Array.prototype.slice.call(found) : [root];
  var n = units.length;

  var natural = delay * n + settle;                   // last line starts at delay * n
  if (!(dur > 0)) dur = natural / 0.45;
  var k = Math.min(1, (dur * 0.45) / natural);        // < 1 = the whole IN plays faster
  var len = settle * k;

  units.forEach(function (el, i) {
    var at = t0 + delay * (i + 1) * k;
    // before `at` the line is fully selected: hidden, -0.305 em left, blurred
    tl.fromTo(el, { x: travel }, { x: 0, duration: len, ease: easePos, immediateRender: true }, at);
    tl.fromTo(el, { opacity: 0 }, { opacity: 1, duration: len, ease: easeOpa, immediateRender: true }, at);
    if (blurPx > 0) {
      tl.fromTo(el, { filter: 'blur(' + blurPx.toFixed(3) + 'px)' },
        { filter: 'blur(0px)', duration: len, ease: easeBlur, immediateRender: true }, at);
      tl.set(el, { filter: 'none' }, at + len);       // drop the filter layer once settled
    }
  });
  return tl;
}
