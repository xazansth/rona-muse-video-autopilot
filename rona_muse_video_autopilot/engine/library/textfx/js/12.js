/* Kenyset text preset 12 - "Elastic twist-drop pop by letter"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).  GSAP 3 only.
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), Animator 1:
 *   properties = the state of a character AT FULL selection:
 *     Position (0, -111, 0) px (above its place), Scale (0, 0, 0) %, Rotation 31 deg (clockwise),
 *     Opacity 0 %, Blur (24, 24)
 *   Selector 1  Range Selector: Based On lines, ramp up, Ease High 50 / Ease Low 100, Start 0 / End 100,
 *               Offset -100 -> 100 linear over 0 -> 0.716667 s (43 frames @ 60 fps), Amount 100 %, mode add
 *   Selector 2  Expression Selector: Based On characters (spaces count; it has NO Mode property), Amount =
 *                 u = (time - inPoint) - Slider * textIndex          (Slider Control "Slider" = 0.03 s)
 *                 u >= 0 ? 150 * cos(2.5 * u * 2PI) / exp(7 u)      : value (the static 100 %)
 *   The expression never reads selectorValue, so its result REPLACES the selection built by the Range
 *   Selector above it: the range sweep has no visible effect (same reading as 01-09).
 *   o.range_mix = true multiplies the range selector back in (the "intersect" reading, see spec UNKNOWNS).
 *
 * Per character, selection a = Amount / 100 (1 before the character's kick; clamped to -1..1):
 *   y        = -0.3469 em * a        (AE -111 px; a < 0 = overshoot BELOW the rest place)
 *   rotation = 31 deg * a            (AE and CSS both: + = clockwise; a < 0 = counter-swing)
 *   scale    = 1 - a                 (AE lerp 100 % -> 0 %; a < 0 = grows past 100 %, peak 141 %)
 *   opacity  = 1 - clamp(a, 0, 1)    blur sigma = 0.0225 em * clamp(a, 0, 1)
 *   AE px -> em: 3840 comp fitted to a 1080-wide frame, 90 px reference text = 320 AE px per em
 *   (same scale as 01/02/05/06/07).  AE blurriness x 0.3 = CSS blur() sigma (lottie-web factor).
 *   Scale and rotation pivot on each character's baseline centre (AE Anchor Point Grouping
 *   "Character", the default; the preset stores no More Options).  The y offset is applied in the
 *   parent frame (GSAP order translate -> rotate -> scale), as AE applies Position.
 *
 * Interface: ks_12(tl, root, t0, dur, o)  - tl = paused GSAP 3 timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o params (defaults = the preset):
 *   delay 0.03 (s per textIndex)   amp 150 (%)   freq 2.5 (Hz)   decay 7 (1/s)
 *   rise_em -0.346875 (y at full selection, - = above)   rotate_deg 31   scale_from 0 (0..1)
 *   opacity 0 (% at full selection)   blur_em 0.0225 (CSS blur sigma at full selection, em of size_px)
 *   ch_origin (CSS transform-origin for every .ch; default = measured baseline centre, fallback "50% 80%")
 *   count_spaces true (Based On "Characters" gives spaces and line breaks a textIndex slot)
 *   index_base 1 (AE textIndex is 1-based: char 1 waits one delay; 0 = char 1 kicks at t0)
 *   clamp true (selection limited to -100..100 %)   min_stagger 0.35 (share of the delay kept
 *   before the spring itself is time-compressed)   range_mix false   ease_high 50   ease_low 100
 *   range_s 0.716667 (range offset sweep length)
 * color is set on root when given; accent / align are host styling (the preset animates no colour).
 *
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * IN animation only: the preset has no OUT part, the text holds its rest state until t0 + dur.
 * Aliases (library-wide option convention): stagger = delay, amplitude = amp (percent),
 * use_range = range_mix = selector "intersect".
 */
function ks_12(tl, root, t0, dur, o) {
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
  var DELAY = Math.max(0, num(o.delay, num(o.stagger, 0.03)));           // Slider Control "Slider", s per textIndex
  var AMP = num(o.amp, num(o.amplitude, 150)) / 100;                       // expression amplitude 150 % -> 1.5
  var FREQ = Math.max(0.01, num(o.freq, 2.5));           // Hz
  var DECAY = Math.max(0, num(o.decay, 7));              // 1/s
  var RISE_EM = num(o.rise_em, -111 / AE_REF_FONT_PX);   // -0.346875 em (AE y -111 px = above)
  var ROT = num(o.rotate_deg, 31);                       // AE Rotation 31 deg
  var SCALE_FROM = num(o.scale_from, 0);                 // AE Scale 0 %
  var OP0 = Math.min(1, Math.max(0, num(o.opacity, 0) / 100));
  var BLUR_EM = Math.max(0, num(o.blur_em, 24 * 0.3 / AE_REF_FONT_PX)); // 0.0225 em sigma
  var COUNT_SPACES = o.count_spaces !== false;
  var BASE = num(o.index_base, 1);
  var CLAMP = o.clamp !== false;
  var MIN_STAGGER = Math.min(1, Math.max(0, num(o.min_stagger, 0.35)));
  var RANGE_MIX = o.range_mix === true || o.use_range === true || o.selector === "intersect";
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.716667));
  var EASE_HIGH = num(o.ease_high, 50), EASE_LOW = num(o.ease_low, 100);

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- spring length: end on a zero crossing of the cosine once the next lobe is < 1 % -----------
  // defaults: lobes at 0.173 s (-40.7 %), 0.373 s (+10.0 %), 0.573 s (-2.5 %); rest at 0.700 s
  var quarter = 1 / (4 * FREQ);
  var T = quarter;
  while (Math.abs(AMP) * Math.exp(-DECAY * (T + quarter)) >= 0.01 && T < 10) T += 2 * quarter;

  // ---- units: AE textIndex over characters (1-based; a space / line break takes a slot) ----------
  var lines = root.querySelectorAll(".ln");
  if (!lines.length) lines = [root];
  // A word boundary or line break with no explicit space span between implies one space / return
  // character; explicit blank .ch (or blank .wd) spans count once each and are never animated.
  var blank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var units = [], idx = 0, first = true, sawSpace = false;
  for (var li = 0; li < lines.length; li++) {
    var words = lines[li].querySelectorAll(".wd");
    if (!words.length) words = [lines[li]];
    for (var wi = 0; wi < words.length; wi++) {
      var chs = words[wi].querySelectorAll(".ch");
      if (!chs.length && blank(words[wi])) {             // a space wrapped as its own .wd
        if (COUNT_SPACES) idx++;
        sawSpace = true;
        continue;
      }
      var leadBlank = chs.length > 0 && blank(chs[0]);
      if (!first && !sawSpace && !leadBlank && COUNT_SPACES) idx++;   // implied space / return
      first = false;
      sawSpace = false;
      if (!chs.length) {                                 // no .ch split: the word is one unit
        units.push({ el: words[wi], i: idx + 1, line: li });
        idx += Math.max(1, (words[wi].textContent || "").length);
        continue;
      }
      for (var ci = 0; ci < chs.length; ci++) {
        if (blank(chs[ci])) {                            // explicit space span: a slot, not animated
          if (COUNT_SPACES) idx++;
          sawSpace = true;
          continue;
        }
        idx++;
        sawSpace = false;
        units.push({ el: chs[ci], i: idx, line: li });
      }
    }
  }
  if (!units.length) return tl;
  var nLines = lines.length;
  var lastK = Math.max(0, units[units.length - 1].i - 1 + BASE);   // delay multiplier of the last char

  // ---- pivot per character: horizontal centre, text baseline (layout values, transform-free) ------
  var origins = [];
  if (o.ch_origin) {
    units.forEach(function () { origins.push(String(o.ch_origin)); });
  } else {
    var probes = units.map(function (u) {
      var m = document.createElement("span");
      m.style.cssText = "display:inline-block;width:0;height:0;margin:0;padding:0;border:0;vertical-align:baseline";
      u.el.appendChild(m);
      return m;
    });
    units.forEach(function (u, j) {
      var m = probes[j], h = u.el.offsetHeight;
      var y = (m.offsetParent === u.el) ? m.offsetTop : m.offsetTop - u.el.offsetTop;
      var pct = h > 0 ? 100 * y / h : 80;
      if (!(pct > 5 && pct <= 100)) pct = 80;            // unmeasurable (hidden, no layout) -> typical
      origins.push("50% " + pct.toFixed(2) + "%");
    });
    probes.forEach(function (m) { if (m.parentNode) m.parentNode.removeChild(m); });
  }

  // ---- fit the IN into min(dur * 0.45, natural length) -------------------------------------------
  // natural = last character's kick + spring.  Too long -> shrink the stagger first (down to
  // MIN_STAGGER of the original), then play stagger and spring faster together.
  var natural = DELAY * lastK + T;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  W = Math.max(W, 1e-3);
  var D = DELAY, kb = 1;
  if (natural > W + 1e-9) {
    var D1 = lastK > 0 ? (W - T) / lastK : -1;
    if (lastK > 0 && DELAY > 0 && D1 >= DELAY * MIN_STAGGER) {
      D = D1;
    } else {
      kb = W / (DELAY * MIN_STAGGER * lastK + T);
      D = DELAY * MIN_STAGGER * kb;
    }
  }
  var kr = Math.min(kb, W / RANGE_S);                    // range sweep time scale (range_mix only)

  // ---- selection helpers (t = seconds after t0, video time) --------------------------------------
  function exprAmount(t, k) {                            // Expression Selector Amount / 100
    var u = (t - D * k) / kb;                            // preset seconds since this char's kick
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
      var n = (dd > 1e-6) ? s - bx / dd : (lo + hi) / 2;
      s = (n > lo && n < hi) ? n : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * y1 + 3 * (1 - s) * s * s * y2 + s * s * s;
  }
  // AE Ease Low / Ease High -> selection bezier (lottie-web mapping): low 100 / high 50 = (1, 0, 0.5, 1)
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  function rangeSel(t, line) {                           // Range Selector 1, lines, ramp up, unit centre
    var p = Math.min(Math.max((t / kr) / RANGE_S, 0), 1);
    var off = -100 + 200 * p;                            // offset keys -100 -> 100, linear
    var r = (line + 0.5) / nLines - off / 100;           // (centre - start) / (end - start)
    return bezier(r < 0 ? 0 : (r > 1 ? 1 : r), bx1, by1, bx2, by2);
  }

  // ---- tweens: two per character, from t0 to the character's rest time ---------------------------
  var riseY = RISE_EM * SIZE;
  var blurPx = Math.round(BLUR_EM * SIZE * 1000) / 1000;   // plain number in the filter string
  units.forEach(function (un, j) {
    var k = un.i - 1 + BASE;                             // AE myDelay multiplier (textIndex)
    var end = Math.max(1e-4, D * k + T * kb);            // seconds after t0 when this char rests
    var A = function (p) {
      var t = p * end;
      var a = exprAmount(t, k);
      return RANGE_MIX ? a * rangeSel(t, un.line) : a;
    };
    var org = origins[j];
    // Position y + Rotation + Scale: linear in the selection (overshoot allowed)
    tl.fromTo(un.el, { y: riseY, rotation: ROT, scale: SCALE_FROM, transformOrigin: org },
      { y: 0, rotation: 0, scale: 1, transformOrigin: org, duration: end, immediateRender: true,
        ease: function (p) { return p >= 1 ? 1 : 1 - A(p); } }, t0);
    // Opacity (clamped 0..100 %) + Blur (never negative): both follow 1 - clamp(a, 0, 1)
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
