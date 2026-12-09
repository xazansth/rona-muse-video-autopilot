/* Kenyset text preset 02 - "Squash-stretch flip pop by word"
 * Rebuilt from the original preset (decoded bytes only).  GSAP 3 only.
 * IN animation only: the preset has no OUT part, so the text simply stays settled until t0 + dur.
 *
 * After Effects original (comp 3840x3840 @ 60 fps), Animator 1:
 *   properties at FULL selection: Scale (-36, 291) %, Opacity 0 %, Blur (20, 20) px, Position 0, Rotation 0
 *   Range Selector 1       based on lines, ramp up, ease high 50 / low 100, Start 0 / End 100,
 *                          Offset -100 -> 100 linear over 0 -> 0.716667 s
 *   Expression Selector 1  based on words, Amount = [s, s] with
 *                            t = time - inPoint - 0.08 * textIndex        (0.08 = effect "Slider Control")
 *                            s = 150 * cos(2.5 * t * 2pi) / exp(7 t)      when t >= 0
 *                            value (= 100 %)                             before the word's start
 *   An Expression Selector has no Mode property: its Amount is the selection that reaches the
 *   properties, and this expression never reads selectorValue, so Range Selector 1 above it has
 *   no visible effect in AE (kept in the spec only).  Same as preset 01 minus its 30 px drop.
 *
 * Per word, a = Amount / 100 (1 before the word starts; limited to the -100..100 % Amount range):
 *   scaleX  = 1 - 1.36 a        scaleY = 1 + 1.91 a     (AE lerps 100 % -> animator value; a < 0 extrapolates)
 *   opacity = 1 - clamp(a, 0, 1)                         blur sigma = clamp(a, 0, 1) * 0.01875 em
 *   Each character scales around its own baseline centre (AE Anchor Point Grouping "Character" default),
 *   while the timing is shared by the word (Based On = Words).
 *
 * Seek-safe: no callbacks, no real time, no randomness.  Every value is a pure function of timeline
 * time, evaluated inside custom ease functions: ease(p) = 1 - a(word start + p * duration).
 *
 * Optional o params (defaults = the preset):
 *   delay 0.08 (s per textIndex)   amp 150 (%)   freq 2.5 (Hz)   decay 7 (1/s)
 *   scale_x -36 / scale_y 291 (% at full selection)   opacity 0 (% at full selection)
 *   blur_em 0.01875 (CSS blur sigma at full selection, in em of o.size_px)
 *   index_base 1 (AE textIndex is 1-based: word 1 waits one delay; 0 = word 1 starts at t0)
 *   ch_origin (CSS transform-origin for every .ch; default = measured baseline centre of each glyph)
 * color / accent / align are host styling: this preset animates none of them.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_02(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { return (typeof v === "number" && isFinite(v)) ? v : d; };
  if (!root) return tl;

  // ---- decoded preset values -------------------------------------------------------
  var AE_REF_FONT_PX = 320;                            // 3840 comp ~ 1080 frame: 90 px text x 3840/1080
  var size = num(o.size_px, 96);
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.08)));         // Slider Control > Slider, s per textIndex
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                     // expression amplitude (percent -> fraction)
  var FREQ = Math.max(0.01, num(o.freq, 2.5));         // Hz
  var DECAY = Math.max(0.01, num(o.decay, 7));         // 1/s
  var SX = num(o.scale_x, -36) / 100;                  // Scale x at full selection (mirrored, 36 % wide)
  var SY = num(o.scale_y, 291) / 100;                  // Scale y at full selection (2.91x tall)
  var OP = Math.min(1, Math.max(0, num(o.opacity, 0) / 100));
  var BLUR = Math.max(0, num(o.blur_em, 20 * 0.3 / AE_REF_FONT_PX) * size);   // CSS sigma px
  if (BLUR < 0.001) BLUR = 0;
  var BASE = num(o.index_base, 1);

  // ---- units: words in reading order across all lines (AE textIndex 1..N, spaces are no words) ----
  var blank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var list = function (nl) { return Array.prototype.slice.call(nl || []); };
  var wds = list(root.querySelectorAll(".wd"));
  if (!wds.length) wds = list(root.querySelectorAll(".ln"));
  if (!wds.length) wds = [root];
  var units = [];
  wds.forEach(function (w) {
    if (blank(w)) return;
    var chs = list(w.querySelectorAll(".ch")).filter(function (c) { return !blank(c); });
    units.push(chs.length ? chs : [w]);
  });
  var N = units.length;
  if (!N) return tl;

  // ---- per-glyph pivot: horizontal centre, text baseline (layout values, unaffected by transforms) ---
  var origin = {};
  var all = [].concat.apply([], units);
  if (o.ch_origin) {
    all.forEach(function (c, j) { origin[j] = String(o.ch_origin); });
  } else {
    var probes = all.map(function (c) {
      var m = document.createElement("span");
      m.style.cssText = "display:inline-block;width:0;height:0;margin:0;padding:0;border:0;vertical-align:baseline";
      c.appendChild(m);
      return m;
    });
    all.forEach(function (c, j) {
      var m = probes[j], h = c.offsetHeight;
      var y = (m.offsetParent === c) ? m.offsetTop : m.offsetTop - c.offsetTop;
      var pct = h > 0 ? 100 * y / h : 80;
      if (!(pct > 5 && pct <= 100)) pct = 80;            // unmeasurable -> typical baseline
      origin[j] = "50% " + pct.toFixed(2) + "%";
    });
    probes.forEach(function (m) { m.parentNode.removeChild(m); });
  }

  // ---- bounce length: first zero crossing of the cosine once the envelope is < 1.5 % (0.7 s) -------
  // cos(2 pi f t) = 0 at t = (2m + 1) / (4 f); ending there means a = 0 exactly, no jump at the cut.
  var q = 1 / (4 * FREQ), T = q;
  while (Math.abs(AMP) * Math.exp(-DECAY * T) > 0.015 && T < 10) T += 2 * q;

  // ---- fit the IN into min(dur * 0.45, natural) ----------------------------------------------------
  // natural = last word's trigger (DELAY * lastIdx) + T.  Too long: shrink the stagger first (down to
  // 30 % of the slider value); if that is still too long, scale stagger and bounce together.
  var lastIdx = Math.max(0, N - 1 + BASE);
  var natural = DELAY * lastIdx + T;
  var W = (dur > 0) ? Math.max(1 / 60, Math.min(dur * 0.45, natural)) : natural;
  var D = DELAY, kb = 1;
  if (natural > W + 1e-9) {
    var dFloor = DELAY * 0.3;
    var d1 = lastIdx > 0 ? (W - T) / lastIdx : -1;
    if (lastIdx > 0 && d1 >= dFloor) {
      D = d1;
    } else {
      kb = W / (dFloor * lastIdx + T);
      D = dFloor * kb;
    }
  }
  var len = T * kb;                                    // timeline seconds of each word's bounce

  // ---- selection a(p) and the two eases ------------------------------------------------------------
  function sel(p) {                                    // p = 0..1 across the word's bounce (tau = p * T)
    if (p >= 1) return 0;
    var tau = (p > 0 ? p : 0) * T;
    var a = AMP * Math.cos(2 * Math.PI * FREQ * tau) * Math.exp(-DECAY * tau);
    return a > 1 ? 1 : (a < -1 ? -1 : a);              // Amount range -100..100 %
  }
  var easeShape = function (p) { return 1 - sel(p); };                                    // scale
  var easeLook = function (p) { var a = sel(p); return 1 - (a > 1 ? 1 : (a < 0 ? 0 : a)); };  // opacity, blur

  // ---- tweens: before its trigger a word is fully selected (invisible mirrored sliver, 2.91x tall) ---
  var oi = 0;
  units.forEach(function (els, i) {
    var at = t0 + D * (i + BASE);
    var org = els.map(function () { return origin[oi++]; });
    var pick = function (k) { return org[k]; };
    tl.fromTo(els,
      { scaleX: SX, scaleY: SY, transformOrigin: pick },
      { scaleX: 1, scaleY: 1, transformOrigin: pick, duration: len, ease: easeShape, immediateRender: true },
      at);
    var vFrom = { opacity: OP }, vTo = { opacity: 1, duration: len, ease: easeLook, immediateRender: true };
    // number -> string WITHOUT trailing zeros: GSAP 3.14 misreads "blur(1.800px)" as 180 px mid-tween
    if (BLUR > 0) { vFrom.filter = "blur(" + String(Math.round(BLUR * 1000) / 1000) + "px)"; vTo.filter = "blur(0px)"; }
    tl.fromTo(els, vFrom, vTo, at);
    if (BLUR > 0) tl.set(els, { filter: "none" }, at + len);   // drop the settled filter layer
  });
  return tl;
}
