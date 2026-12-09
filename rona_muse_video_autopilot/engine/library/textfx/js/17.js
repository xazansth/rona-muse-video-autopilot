/* Kenyset text preset 17 - "Eased tilt-drop grow-in by word"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).  GSAP 3 only.
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), Animator 1:
 *   properties = the state of a word's characters AT FULL selection:
 *     Position (0, -40, 0) px (above its place), Scale (54, 54, 98.18) %, Rotation -34 deg
 *     (counter-clockwise), Opacity 0 %, Blur (22, 22)
 *   Selector 1  Range Selector: Based On words, ramp up, Ease High 50 / Ease Low 100, Start 0 / End 100,
 *               Offset -100 -> 100 linear over 0 -> 0.716667 s (43 frames @ 60 fps), Amount 100 %, mode add
 *   Selector 2  Expression Selector (SWITCHED OFF, see below): Based On words (it has NO Mode property), Amount =
 *                 u = (time - inPoint) - Slider * textIndex          (Slider Control "Slider")
 *                 u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)      : value (the static 100 %)
 *               17 does NOT ship the Slider Control; the pack's companion preset 16 adds it with
 *               Slider = 0.08 s, used here as the default delay.
 *   SWITCHED OFF in the file: the Expression Selector's group tdsb flag word is 00000000 (enabled
 *   bit clear; json "enabled": false). AE does not render a switched-off selector, so preset 17
 *   plays Range Selector 1 ALONE: an eased sweep, no spring, no overshoot. That is the default
 *   here (o.selector "range"). Decoder confidence: "tdsb bit 0x1 = enabled" is a strong
 *   inference (aep_parser's TdsbChunk layout), not checked against an AE render.
 *   The spring is kept as an OPT-IN only (in AE it needs preset 16's Slider and the selector
 *   switched back on): o.selector = "expression" (the expression never reads selectorValue, so
 *   its result replaces the range selection) or "intersect" (expression x range; alias
 *   range_mix / use_range = true). Which of the two AE would do is not verified.
 *
 * Per word, selection a = the Range Selector's 0..1 by default (word w of n moves from
 * (w - 0.5) / n x 0.358 s for 0.358 s on cubic-bezier(0.5, 0, 0, 1) over time: no overshoot); in the
 * opt-in expression modes a = Amount / 100 (1 before the word's kick; clamped to -1..1). Every
 * character of the word gets the same a:
 *   y        = -0.125 em * a         (AE -40 px; a < 0 = overshoot BELOW the rest place)
 *   rotation = -34 deg * a           (AE and CSS both: + = clockwise; a < 0 = tips clockwise past rest)
 *   scale    = 1 - 0.46 * a          (AE lerp 100 % -> 54 %; a < 0 = grows past 100 %, peak 118.7 %)
 *   opacity  = 1 - clamp(a, 0, 1)    blur sigma = 0.020625 em * clamp(a, 0, 1)
 *   AE px -> em: 3840 comp fitted to a 1080-wide frame, 90 px reference text = 320 AE px per em
 *   (same scale as 01/02/05/06/07/12).  AE blurriness x 0.3 = CSS blur() sigma (lottie-web factor).
 *   Scale and rotation pivot on each CHARACTER's baseline centre (AE Anchor Point Grouping "Character",
 *   the default; the preset stores no More Options): the letters of a word tilt and shrink each in
 *   place, not as one rigid block.  o.grouping = "word" pivots the whole word instead.
 *   The y offset is applied in the parent frame (GSAP order translate -> rotate -> scale), as AE
 *   applies Position after the anchor-relative scale / rotation.
 *
 * Interface: ks_17(tl, root, t0, dur, o)  - tl = paused GSAP 3 timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o params (defaults = the preset):
 *   selector "range" (= the AE look) | "expression" | "intersect" (opt-in spring modes)
 *   opt-in expression modes only: delay 0.08 (s per textIndex, Slider Control from preset 16)
 *   amp 150 (%)   freq 2.5 (Hz)   decay 7 (1/s)
 *   always:   rise_em -0.125 (y at full selection, - = above)   rotate_deg -34
 *   scale_from 0.54 (0..1)   opacity 0 (% at full selection)
 *   blur_em 0.020625 (CSS blur sigma at full selection, em of size_px; 0 = no filter)
 *   grouping "character" | "word" (pivot of scale / rotation)
 *   ch_origin (CSS transform-origin for every pivot element; default = measured baseline centre,
 *   fallback "50% 80%")   index_base 1 (AE textIndex is 1-based: word 1 waits one delay; 0 = word 1
 *   kicks at t0)   clamp true (selection limited to -100..100 %)   min_stagger 0.35 (share of the
 *   delay kept before the spring itself is time-compressed)   range_mix false   ease_high 50
 *   ease_low 100   range_s 0.716667 (range offset sweep length)
 * color is set on root when given; accent / align are host styling (the preset animates no colour).
 *
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * IN animation only: the preset has no OUT part, the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_17(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) {
    if (v === undefined || v === null || v === "") return d;
    v = +v;
    return (v === v && v !== Infinity && v !== -Infinity) ? v : d;
  };
  if (!tl || !root) return tl;
  t0 = num(t0, 0);

  // ---- decoded preset values (overridable) --------------------------------------------------------
  var AE_REF_FONT_PX = 320;                              // 90 px text x 3840/1080
  var cssSize = 0;
  try { cssSize = parseFloat(window.getComputedStyle(root).fontSize) || 0; } catch (e) { cssSize = 0; }
  var SIZE = num(o.size_px, cssSize || 90);
  if (!(SIZE > 0)) SIZE = 90;
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.08)));           // Slider Control "Slider" (preset 16), s per word
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                       // expression amplitude 150 % -> 1.5
  var FREQ = Math.max(0.01, num(o.freq, 2.5));           // Hz
  var DECAY = Math.max(0, num(o.decay, 7));              // 1/s
  var RISE_EM = num(o.rise_em, -40 / AE_REF_FONT_PX);    // -0.125 em (AE y -40 px = above)
  var ROT = num(o.rotate_deg, -34);                      // AE Rotation -34 deg (counter-clockwise)
  var SCALE_FROM = num(o.scale_from, 0.54);              // AE Scale 54 %
  var OP0 = Math.min(1, Math.max(0, num(o.opacity, 0) / 100));
  var BLUR_EM = Math.max(0, num(o.blur_em, 22 * 0.3 / AE_REF_FONT_PX)); // 0.020625 em sigma
  var BY_WORD = o.grouping === "word";
  var BASE = num(o.index_base, 1);
  var CLAMP = o.clamp !== false;
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var MODE = o.selector === "expression" ? "expression"   // opt-in: the switched-off spring
    : ((o.selector === "intersect" || o.range_mix === true || o.use_range === true) ? "intersect" : "range");
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.716667));
  var EASE_HIGH = num(o.ease_high, 50), EASE_LOW = num(o.ease_low, 100);

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- spring length: end on a zero crossing of the cosine once the next lobe is < 1 % -----------
  // defaults: lobes at 0.173 s (-40.7 %), 0.373 s (+10.0 %), 0.573 s (-2.5 %); rest at 0.700 s
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (Math.abs(AMP) * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;

  // ---- units: AE Based On words -> textIndex = 1-based word count over all lines ------------------
  var arr = function (nl) { return Array.prototype.slice.call(nl || []); };
  var blank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var words = arr(root.querySelectorAll(".wd")).filter(function (w) { return !blank(w); });
  if (!words.length) words = arr(root.querySelectorAll(".ln")).filter(function (w) { return !blank(w); });
  if (!words.length) words = [root];
  var n = words.length;
  var lastK = Math.max(0, n - 1 + BASE);                 // delay multiplier of the last word

  // scale / rotation pivots: every visible .ch of the word (AE Anchor Point Grouping = Character)
  var units = words.map(function (w, j) {
    var piv = BY_WORD ? [] : arr(w.querySelectorAll(".ch")).filter(function (c) { return !blank(c); });
    if (!piv.length) piv = [w];
    return { el: w, j: j, piv: piv };
  });

  // ---- pivot origin: horizontal centre, text baseline (layout values, transform-free) ------------
  var originOf = function (el) {
    if (o.ch_origin) return String(o.ch_origin);
    var m = document.createElement("span");
    m.style.cssText = "display:inline-block;width:0;height:0;margin:0;padding:0;border:0;vertical-align:baseline";
    el.appendChild(m);
    var h = el.offsetHeight;
    var y = (m.offsetParent === el) ? m.offsetTop : m.offsetTop - el.offsetTop;
    if (m.parentNode) m.parentNode.removeChild(m);
    var pct = h > 0 ? 100 * y / h : 80;
    if (!(pct > 5 && pct <= 100)) pct = 80;              // unmeasurable (hidden, no layout) -> typical
    return "50% " + pct.toFixed(2) + "%";
  };
  units.forEach(function (u) { u.org = u.piv.map(originOf); });

  // ---- fit the IN into min(dur * 0.45, natural length) -------------------------------------------
  // natural = last word's kick + spring.  Too long -> shrink the stagger first (down to
  // MIN_STAGGER of the original), then play stagger and spring faster together.
  // range (default): natural = the moment the sweep has released the last word; too long -> the
  // whole sweep plays faster (kr).
  var natRange = RANGE_S * (1 + (n - 0.5) / n) / 2;
  var natural = MODE === "range" ? natRange : DELAY * lastK + T;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  W = Math.max(W, 1e-3);
  var D = DELAY, kb = 1;
  if (MODE !== "range" && natural > W + 1e-9) {
    var D1 = lastK > 0 ? (W - T) / lastK : -1;
    if (lastK > 0 && DELAY > 0 && D1 >= DELAY * MIN_STAGGER) {
      D = D1;
    } else {
      kb = W / (DELAY * MIN_STAGGER * lastK + T);
      D = DELAY * MIN_STAGGER * kb;
    }
  }
  var kr = Math.min(MODE === "range" ? 1 : kb, W / natRange); // range sweep time scale

  // ---- selection helpers (t = seconds after t0, video time) --------------------------------------
  function exprAmount(t, k) {                            // Expression Selector Amount / 100
    var u = (t - D * k) / kb;                            // preset seconds since this word's kick
    if (u < 0) return 1;                                 // else { value } -> static 100 %
    if (u >= T) return 0;
    var a = AMP * Math.cos(2 * Math.PI * FREQ * u) * Math.exp(-DECAY * u);
    return CLAMP ? (a > 1 ? 1 : (a < -1 ? -1 : a)) : a;
  }
  function bezier(x, x1, y1, x2, y2) {                   // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var it = 0; it < 40; it++) {
      var bx = 3 * (1 - s) * (1 - s) * s * x1 + 3 * (1 - s) * s * s * x2 + s * s * s - x;
      if (Math.abs(bx) < 1e-7) break;
      if (bx > 0) hi = s; else lo = s;
      var dd = 3 * (1 - s) * (1 - s) * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2);
      var nx = (dd > 1e-6) ? s - bx / dd : (lo + hi) / 2;
      s = (nx > lo && nx < hi) ? nx : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * y1 + 3 * (1 - s) * s * s * y2 + s * s * s;
  }
  // AE Ease Low / Ease High -> selection bezier (lottie-web mapping): low 100 / high 50 = (1, 0, 0.5, 1)
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  function rangeSel(t, j) {                              // Range Selector 1, words, ramp up, unit centre
    var p = Math.min(Math.max((t / kr) / RANGE_S, 0), 1);
    var off = -100 + 200 * p;                            // offset keys -100 -> 100, linear
    var r = (j + 0.5) / n - off / 100;                   // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }

  // ---- tweens: per word, from t0 to the word's rest time -----------------------------------------
  var riseY = RISE_EM * SIZE;
  var blurPx = Math.round(BLUR_EM * SIZE * 1000) / 1000;   // plain number in the filter string
  units.forEach(function (un) {
    var k = un.j + BASE;                                 // AE myDelay multiplier (textIndex)
    var endR = kr * RANGE_S * (1 + (un.j + 0.5) / n) / 2; // the ramp has passed this word
    var endE = D * k + T * kb;                           // the spring has settled (opt-in modes)
    var end = Math.max(1e-4, MODE === "range" ? endR : (MODE === "intersect" ? Math.min(endE, endR) : endE));
    var A = function (p) {
      var t = p * end;
      if (MODE === "range") return rangeSel(t, un.j);
      var a = exprAmount(t, k);
      return MODE === "intersect" ? a * rangeSel(t, un.j) : a;
    };
    var eMove = function (p) { return p >= 1 ? 1 : 1 - A(p); };
    // Position y + Rotation + Scale on every pivot: linear in the selection (overshoot allowed)
    un.piv.forEach(function (el, c) {
      var org = un.org[c];
      tl.fromTo(el, { y: riseY, rotation: ROT, scale: SCALE_FROM, transformOrigin: org },
        { y: 0, rotation: 0, scale: 1, transformOrigin: org, duration: end, immediateRender: true,
          ease: eMove }, t0);
    });
    // Opacity (clamped 0..100 %) + Blur (never negative) on the word: both follow 1 - clamp(a, 0, 1)
    var vf = { opacity: OP0 }, vt = { opacity: 1 };
    if (blurPx > 0) { vf.filter = "blur(" + blurPx + "px)"; vt.filter = "blur(0px)"; }
    vt.duration = end;
    vt.immediateRender = true;
    vt.ease = function (p) {
      if (p >= 1) return 1;
      var a = A(p);
      return 1 - (a > 1 ? 1 : (a < 0 ? 0 : a));
    };
    tl.fromTo(un.el, vf, vt, t0);
    if (blurPx > 0) tl.set(un.el, { filter: "none" }, t0 + end);   // drop the filter layer at rest
  });
  return tl;
}
