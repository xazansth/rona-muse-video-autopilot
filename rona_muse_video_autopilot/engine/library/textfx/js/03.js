// Kenyset text preset 03 - "Elastic squash pop by letter"
// Rebuilt from the original preset (decoded numbers only).  GSAP 3 only, IN animation only (the preset has no OUT).
//
// AE source (Animator 1):
//   Range Selector 1      lines, ramp up, offset -100 -> 100 linear over 0.716667 s, ease high 50 / low 100
//   Expression Selector 1 characters, Amount = 150*cos(2.5*2pi*t)/exp(7t), t = time - inPoint - 0.04*textIndex,
//                         `value` (100 %) before a character's start
//   properties at full selection: Scale [-36, 291] %, Opacity 0, Blur 20 px; Position 0 and Rotation 0 (no-ops)
// An Expression Selector has no Mode in AE; its Amount is the selection handed to the properties and this
// expression never reads selectorValue, so the Range Selector above it does not change the result.
// o.range_mix = true multiplies the range selector back in (the "intersect" reading, see UNKNOWNS in the spec).
//
// Interface: ks_03(tl, root, t0, dur, o) - tl = paused GSAP 3 timeline in video seconds, root holds .ln > .wd > .ch.
// Optional o (defaults = the preset; same convention as every textfx preset: delay in s, amp and scales in PERCENT):
//   delay 0.04 (s per textIndex = the embedded Slider Control; alias stagger)   amp 150 (%, alias amplitude)
//   freq 2.5 (Hz)   decay 7 (1/s)   scale_x -36 (% at full selection: mirrored)   scale_y 291 (%)
//   blur_em 0.05 (CSS blur sigma at full selection, em of size_px)   origin "50% 80%" (per-letter pivot)
//   count_spaces true (spaces / line breaks take a textIndex slot)
//   range_mix false (true = multiply the Range Selector back in; aliases use_range: true, selector: "intersect")
// color / accent / align are host styling (03 animates no colour; the markup carries them).
//
// Seek-safe: no callbacks, no real time, no randomness.  Every frame value is a pure function of timeline
// time, computed inside per-tween custom ease functions (ease(p) -> 1 - selection at t0 + p*duration).
function ks_03(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { return (typeof v === "number" && isFinite(v)) ? v : d; };
  if (!root || !(dur > 0)) return tl;

  // ---- decoded preset values (overridable) ---------------------------------------------------------
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.04)));  // "Slider Control" > Slider: s per textIndex
  var FREQ = Math.max(0.01, num(o.freq, 2.5));  // expression freq (Hz)
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;  // expression amplitude 150 % -> 1.5
  var DECAY = Math.max(0, num(o.decay, 7.0));   // expression decay (1/s)
  var SX = num(o.scale_x, -36) / 100;           // animator Scale x -36 % at full selection
  var SY = num(o.scale_y, 291) / 100;           // animator Scale y 291 % at full selection
  var BLUR_EM = Math.max(0, num(o.blur_em, 0.05)); // animator Blur 20 px / assumed 400 px font (3840 comp)
  var ORIGIN = o.origin || "50% 80%";           // AE per-character anchor = horizontal centre, baseline
  var SIZE = num(o.size_px, 100);
  var COUNT_SPACES = o.count_spaces !== false;  // Based On "Characters" counts spaces in textIndex
  var RANGE_MIX = o.range_mix === true || o.use_range === true || o.selector === "intersect";
  var RANGE_DUR = 0.716667;                     // range offset key 2 (43 frames @ 60 fps)
  var EASE_LOW = 100, EASE_HIGH = 50;           // range selector Ease Low / Ease High (%)

  // ---- settle time: end on a zero crossing of the cosine once the next lobe is < 1 % ------------------
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (AMP * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;  // 0.7 s for defaults

  // ---- units: AE textIndex over characters (1-based, spaces and line breaks take a slot) -------------
  var lines = root.querySelectorAll(".ln");
  if (!lines.length) lines = [root];
  var units = [], idx = 0, first = true;
  for (var li = 0; li < lines.length; li++) {
    var words = lines[li].querySelectorAll(".wd");
    if (!words.length) words = [lines[li]];
    for (var wi = 0; wi < words.length; wi++) {
      var gap = !first;          // a word boundary (or line break) implies one space character
      first = false;
      var chs = words[wi].querySelectorAll(".ch");
      for (var ci = 0; ci < chs.length; ci++) {
        if (/^\s*$/.test(chs[ci].textContent || "")) {   // explicit space span: counts once, not animated
          if (COUNT_SPACES) idx++;
          gap = false;
          continue;
        }
        if (gap && COUNT_SPACES) idx++;
        gap = false;
        idx++;
        units.push({ el: chs[ci], i: idx, line: li });
      }
    }
  }
  if (!units.length) return tl;
  var nLast = units[units.length - 1].i;

  // ---- fit the IN into min(dur*0.45, natural length) ------------------------------------------------
  // natural = last character's start + settle.  Too long -> shrink the stagger first (down to 35 % of
  // the original), then scale stagger and bounce time together.
  var D = DELAY, kb = 1;
  var natural = DELAY * nLast + T;
  var W = Math.min(dur * 0.45, natural);
  if (natural > W + 1e-9) {
    var D1 = (W - T) / nLast;
    if (D1 >= DELAY * 0.35) {
      D = D1;
    } else {
      kb = W / (DELAY * 0.35 * nLast + T);
      D = DELAY * 0.35 * kb;
    }
  }

  // ---- selection helpers (all in "seconds since t0") -------------------------------------------------
  function exprAmount(t, i) {                     // Expression Selector Amount / 100, per character
    var u = t - D * i;
    if (u < 0) return 1;                           // else { value } -> static Amount 100 %
    var tau = u / kb;                              // back to preset seconds
    if (tau >= T) return 0;
    var a = AMP * Math.cos(2 * Math.PI * FREQ * tau) * Math.exp(-DECAY * tau);
    return a > 1 ? 1 : (a < -1 ? -1 : a);          // Amount valid range -100..100 %
  }
  function bezier(x, x1, y1, x2, y2) {             // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var k = 0; k < 24; k++) {
      var bx = 3 * (1 - s) * (1 - s) * s * x1 + 3 * (1 - s) * s * s * x2 + s * s * s - x;
      if (Math.abs(bx) < 1e-7) break;
      if (bx > 0) hi = s; else lo = s;
      var d = 3 * (1 - s) * (1 - s) * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2);
      var n = (d > 1e-6) ? s - bx / d : (lo + hi) / 2;
      s = (n > lo && n < hi) ? n : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * y1 + 3 * (1 - s) * s * s * y2 + s * s * s;
  }
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  var nLines = lines.length;
  function rangeSel(t, line) {                     // Range Selector 1 (lines, ramp up), sampled at unit centre
    var p = Math.min(Math.max((t / kb) / RANGE_DUR, 0), 1);
    var off = -100 + 200 * p;
    var s = off / 100 * nLines, e = (100 + off) / 100 * nLines;
    var r = (line + 0.5 - s) / (e - s);
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }

  // ---- tweens: three per character, all from t0 to the character's settle time ----------------------
  // plain number string: GSAP mis-tweens "blur(5.600px)" (trailing zeros) by 100x
  var blurPx = Math.round(BLUR_EM * SIZE * 1000) / 1000;
  units.forEach(function (u) {
    var end = D * u.i + T * kb;
    var A = function (p) {
      var t = p * end;
      var a = exprAmount(t, u.i);
      return RANGE_MIX ? a * rangeSel(t, u.line) : a;
    };
    // Scale: AE lerps 100 % -> animator value by the selection (extrapolates for |A| > 1 or A < 0)
    tl.fromTo(u.el, { scaleX: SX, scaleY: SY, transformOrigin: ORIGIN },
      { scaleX: 1, scaleY: 1, transformOrigin: ORIGIN, duration: end, immediateRender: true,
        ease: function (p) { return 1 - A(p); } }, t0);
    // Opacity: 100 % + A * (0 - 100 %), clamped 0..100 %
    tl.fromTo(u.el, { opacity: 0 },
      { opacity: 1, duration: end, immediateRender: true,
        ease: function (p) { var v = 1 - A(p); return v < 0 ? 0 : (v > 1 ? 1 : v); } }, t0);
    // Blur: A * 20 px, never negative
    if (blurPx >= 0.01) {
      tl.fromTo(u.el, { filter: "blur(" + blurPx + "px)" },
        { filter: "blur(0px)", duration: end, immediateRender: true,
          ease: function (p) { var a = A(p); return 1 - (a > 0 ? a : 0); } }, t0);
    }
  });
  return tl;
}
