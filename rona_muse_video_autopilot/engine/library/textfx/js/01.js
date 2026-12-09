/* Kenyset text preset 01 - "Jelly flip-stretch pop by word"
 * Rebuilt from the original preset (decoded numbers only).  GSAP 3 only.
 * IN animation only: the preset has no OUT part, the text stays settled until t0 + dur.
 *
 * After Effects original (comp 3840x3840 @ 60 fps), Animator 1:
 *   Range Selector 1       lines, ramp up, ease high 50 / low 100, offset -100 -> 100 linear, 0 -> 0.716667 s
 *   Expression Selector 1  words, Amount = 150*cos(2.5*2pi*t)/exp(7t) with t = time - inPoint - 0.08*textIndex
 *                          (0.08 = effect "Slider Control" > Slider), `value` = 100 % before a word's start
 *   properties at full selection: Position (0, 30) px, Scale (-36, 291) %, Rotation 0, Opacity 0 %, Blur 20 px
 * An Expression Selector has no Mode: its Amount is what reaches the properties, and this expression never
 * reads selectorValue, so Range Selector 1 above it has no visible effect (kept in the spec only).
 *
 * Per word, with a = selection (Amount / 100; 1 before the word starts, clamped to -1..1):
 *   scaleX = 1 - 1.36 a      scaleY = 1 + 1.91 a      (AE lerps 100 % -> animator value, extrapolates for a < 0)
 *   y      = a * 0.09375 em  (30 AE px / 320 px reference text)
 *   opacity = 1 - clamp(a, 0, 1)       blur sigma = clamp(a, 0, 1) * 0.01875 em (20 px x 0.3 / 320)
 * Each character transforms around its own baseline centre (AE Anchor Point Grouping "Character").
 *
 * Seek-safe: no callbacks, no real time, no randomness.  Every value is a pure function of timeline time,
 * computed in custom ease functions (ease(p) = 1 - a at the word's start + p * duration).
 *
 * Optional o params (defaults = the preset): delay (0.08 s per word), amp (150), freq (2.5), decay (7),
 * scale_x (-36), scale_y (291), rise_em (0.09375), blur_em (0.01875, CSS sigma at full selection),
 * opacity (0 %), rotate_deg (0), clamp (true: Amount limited to -100..100 %), ch_origin (CSS
 * transform-origin of every .ch; default = measured baseline centre).  color / accent / align are not
 * animated by this preset (host styling).
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_01(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { return (typeof v === "number" && isFinite(v)) ? v : d; };
  if (!root || !(dur > 0)) return tl;

  // ---- decoded preset values ----------------------------------------------------------------------
  var AE_REF_FONT_PX = 320;                          // 3840 comp ~ 1080 frame: 90 px text x 3840/1080
  var size = num(o.size_px, 96);
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.08)));       // s per textIndex (Slider Control)
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                   // expression amplitude 150 % -> 1.5
  var FREQ = Math.max(0.01, num(o.freq, 2.5));       // Hz
  var DECAY = Math.max(0, num(o.decay, 7));          // 1/s
  var SX = num(o.scale_x, -36) / 100;                // Scale x at full selection (mirrored, 36 %)
  var SY = num(o.scale_y, 291) / 100;                // Scale y at full selection
  var riseY = num(o.rise_em, 30 / AE_REF_FONT_PX) * size;            // px, + = down
  var blurPx = Math.max(0, num(o.blur_em, 20 * 0.3 / AE_REF_FONT_PX) * size);  // CSS blur sigma, px
  var OP0 = Math.min(1, Math.max(0, num(o.opacity, 0) / 100));
  var ROT = num(o.rotate_deg, 0);
  var CLAMP = o.clamp !== false;

  // ---- units = words in reading order (textIndex 1..N across all lines) ---------------------------
  var isBlank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var wds = root.querySelectorAll(".wd");
  if (!wds.length) wds = root.querySelectorAll(".ln");
  if (!wds.length) wds = [root];
  var units = [];
  for (var wi = 0; wi < wds.length; wi++) {
    if (isBlank(wds[wi])) continue;                  // spaces are not words in AE
    var chs = wds[wi].querySelectorAll(".ch"), els = [];
    for (var ci = 0; ci < chs.length; ci++) if (!isBlank(chs[ci])) els.push(chs[ci]);
    if (!chs.length) els.push(wds[wi]);
    if (els.length) units.push(els);
  }
  var N = units.length;
  if (!N) return tl;

  // ---- per-character anchor: horizontal centre, baseline (measured once, before any transform) ----
  var allCh = [].concat.apply([], units), origins = [];
  if (o.ch_origin) {
    for (var k = 0; k < allCh.length; k++) origins.push(String(o.ch_origin));
  } else {
    var marks = allCh.map(function (c) {
      var m = document.createElement("span");
      m.style.cssText = "display:inline-block;width:0;height:0;margin:0;padding:0;border:0;vertical-align:baseline";
      c.appendChild(m);
      return m;
    });
    allCh.forEach(function (c, j) {
      var m = marks[j], h = c.offsetHeight;
      var y = (m.offsetParent === c) ? m.offsetTop : m.offsetTop - c.offsetTop;
      var pct = h > 0 ? 100 * y / h : 80;
      if (!(pct > 5 && pct <= 100)) pct = 80;        // unmeasurable -> typical baseline
      origins.push("50% " + pct.toFixed(2) + "%");
    });
    marks.forEach(function (m) { m.parentNode.removeChild(m); });
  }

  // ---- settle: end on the zero crossing of the cosine where the envelope is ~1 % (0.7 s) -----------
  var quarter = 1 / (4 * FREQ), T = quarter;
  while (AMP * Math.exp(-DECAY * T) > 0.0125 && T < 10) T += 2 * quarter;

  // ---- fit the IN into min(dur*0.45, natural) -------------------------------------------------------
  // natural = last word's start (DELAY*N) + T.  Too long -> shrink the stagger first (down to 30 %),
  // then speed the bounce up too; the stagger never takes more than half of the window.
  var natural = DELAY * N + T;
  var W = Math.max(1 / 60, Math.min(dur * 0.45, natural));
  var D = DELAY, kb = 1;
  if (natural > W + 1e-9) {
    D = Math.max(DELAY * 0.3, (W - T) / N);
    if (D * N + T > W + 1e-9) {
      D = Math.min(D, 0.5 * W / N);
      kb = (W - D * N) / T;
    }
  }
  var len = T * kb;                                  // seconds each word takes on the timeline

  // ---- selection and eases --------------------------------------------------------------------------
  function sel(p) {                                  // a at preset time tau = p * T after the word's start
    if (p >= 1) return 0;
    var tau = (p < 0 ? 0 : p) * T;
    var a = AMP * Math.cos(2 * Math.PI * FREQ * tau) * Math.exp(-DECAY * tau);
    return CLAMP ? (a > 1 ? 1 : (a < -1 ? -1 : a)) : a;
  }
  var easeMove = function (p) { return 1 - sel(p); };                          // scale, y, rotation
  var easeVis = function (p) { var a = sel(p); return 1 - (a > 1 ? 1 : (a < 0 ? 0 : a)); };  // opacity, blur

  // ---- tweens ---------------------------------------------------------------------------------------
  // Before `at` a word is fully selected (a = 1): invisible, mirrored thin sliver 2.91x tall, 0.094 em low.
  var oi = 0;
  units.forEach(function (els, i) {
    var at = t0 + D * (i + 1);                       // textIndex is 1-based
    var groups = {}, order = [];                     // one transform tween per distinct origin
    els.forEach(function (c) {
      var org = origins[oi++];
      if (!groups[org]) { groups[org] = []; order.push(org); }
      groups[org].push(c);
    });
    order.forEach(function (org) {
      var from = { scaleX: SX, scaleY: SY, y: riseY, transformOrigin: org };
      var to = { scaleX: 1, scaleY: 1, y: 0, transformOrigin: org,
        duration: len, ease: easeMove, immediateRender: true };
      if (ROT) { from.rotation = ROT; to.rotation = 0; }
      tl.fromTo(groups[org], from, to, at);
    });
    var vFrom = { opacity: OP0 }, vTo = { opacity: 1, duration: len, ease: easeVis, immediateRender: true };
    // String(+x.toFixed(3)): GSAP 3.14 misreads trailing zeros in a filter string ("blur(1.800px)" tweens
    // like 180 px), so the number is written without them ("blur(1.8px)").
    if (blurPx > 0) { vFrom.filter = "blur(" + String(+blurPx.toFixed(3)) + "px)"; vTo.filter = "blur(0px)"; }
    tl.fromTo(els, vFrom, vTo, at);
  });
  return tl;
}
