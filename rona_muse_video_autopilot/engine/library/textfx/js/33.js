/* Kenyset text preset 33 - "Eased blur rise by word"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).  GSAP 3 only.
 * Same 41 680 B structure as 32 (family E); the only decoded difference is Ease High (32: -100, 33: 50).
 *
 * After Effects original (saved from a 3840x3840 comp @ 60 fps), one text animator, ONE selector:
 *   properties = the state of a word AT FULL selection:
 *     Position (0, 60, 0) px (60 px BELOW rest; AE y grows downward), Opacity 0 %, Blur (10, 10).
 *     Rotation 0 deg is in the animator but equals the normal state, so it does nothing.
 *   Range Selector 1: Based On WORDS, Shape RAMP UP, Ease High 50 / Ease Low 100, Start 0 / End 100,
 *     Offset keyed -100 % (0 s) -> +100 % (0.666667 s = 40 frames @ 60 fps), both keys linear,
 *     Amount 100 %, Mode add, Randomize Order off, Units percent.
 *   No Expression or Wiggly selector: the range sweep IS the animation.
 *
 * Range Selector maths (lottie-web's reconstruction of AE, the same one used for 01-30):
 *   N = word count over all lines; word j (0-based) has centre c = j + 0.5.
 *   s = (Start + Offset) / 100 * N,  e = (End + Offset) / 100 * N
 *   ramp up: r = clamp((c - s) / (e - s), 0, 1)   (0 before Start = normal, 1 after End = full)
 *   selection a = Amount * bezier(r),  bezier = cubic-bezier(x1, y1, x2, y2) from the eases:
 *     x1 = low/100 if low > 0 else 0, y1 = low > 0 ? 0 : -low/100,
 *     x2 = high > 0 ? 1 - high/100 : 1, y2 = high > 0 ? 1 : 1 + high/100
 *     -> Ease Low 100 / Ease High 50 = cubic-bezier(1, 0, 0.5, 1)
 *   With Start 0 / End 100 and a linear Offset, r of word j falls 1 -> 0 linearly between
 *     a_j = S/2 * c/N  and  b_j = a_j + S/2   (S = 0.666667 s offset sweep),
 *   so every word moves for exactly S/2 = 0.3333 s, the starts are S/(2N) apart, and the reveal
 *   seen over time is v(p) = 1 - bezier(1 - p) = cubic-bezier(0.5, 0, 0, 1)(p).
 *
 * Per word (all its letters share a):
 *   y        = +0.17578 em * a        (AE 60 px; below rest, the word rises into place)
 *   opacity  = 1 - a                  (AE Opacity 0 % at full selection)
 *   blur     = 0.0087891 em * a       (CSS blur() sigma; AE blurriness 10 x 0.3, lottie-web factor)
 *   AE px -> em: 3840 comp fitted to a 1080-wide 1080x1920 frame (x 1080/3840) / 96 px reference
 *   text size = 1 em per 341.33 AE px (same scale as 25 / 29 / 30, which share these 60 px / 10 values).
 *
 * Interface: ks_33(tl, root, t0, dur, o)  - tl = paused GSAP 3 timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o params (defaults = the preset):
 *   rise_em 0.17578 (y at full selection, + = below)   shift_em 0 (x at full selection)
 *   rotate_deg 0   origin "50% 80%" (pivot, only used when rotate_deg != 0)
 *   opacity 0 (% at full selection)   blur_em 0.0087891 (0 = no filter)
 *   sweep_s 0.666667 (offset -100 -> 100 time)   ease_high 50   ease_low 100   amount 100 (0..100)
 *   based_on "words" | "characters" | "characters_excluding_spaces" | "lines"
 *   randomize false + seed 0 (AE Randomize Order, deterministic hash permutation)
 *   trim_lead false (true = drop the dead time before the first unit starts to move)
 * color is set on root when given; accent / align are host styling (the preset animates no colour).
 *
 * Fit: the IN ends at t0 + min(dur * 0.45, natural), natural = S * (1 - 0.25 / N) (0.5 s for one word,
 * 0.625 s for 4, -> 0.667 s); a shorter budget time-scales the whole sweep (like moving the second
 * Offset key closer in AE).  No OUT part: the text holds its rest state until t0 + dur.
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 */
function ks_33(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) {
    if (v === undefined || v === null || v === "") return d;
    v = +v;
    return (v === v && v !== Infinity && v !== -Infinity) ? v : d;
  };
  var clamp = function (v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); };
  if (!tl || !root) return tl;
  t0 = num(t0, 0);
  dur = num(dur, 0);

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var AE_PX_PER_EM = 3840 / 1080 * 96;                  // 341.33 AE px = 1 em of o.size_px
  var cssSize = 0;
  try { cssSize = parseFloat(window.getComputedStyle(root).fontSize) || 0; } catch (e) { cssSize = 0; }
  var SIZE = num(o.size_px, cssSize || 96);
  if (!(SIZE > 0)) SIZE = 96;
  var RISE_EM = num(o.rise_em, 60 / AE_PX_PER_EM);      // Position y +60 px (below) = 0.17578 em
  var SHIFT_EM = num(o.shift_em, 0 / AE_PX_PER_EM);     // Position x 0 px
  var ROT = num(o.rotate_deg, 0);                       // Rotation 0 deg (no-op in the preset)
  var ORIGIN = o.origin || "50% 80%";                   // ~ baseline centre (only with rotate_deg)
  var OP_FULL = clamp(num(o.opacity, 0), 0, 100) / 100; // Opacity 0 % at full selection
  var BLUR_EM = Math.max(0, num(o.blur_em, 10 * 0.3 / AE_PX_PER_EM)); // 0.0087891 em CSS sigma
  var SWEEP = Math.max(0.001, num(o.sweep_s, 0.666667)); // Offset key 2 (40 frames @ 60 fps)
  var EASE_HIGH = clamp(num(o.ease_high, 50), -100, 100);
  var EASE_LOW = clamp(num(o.ease_low, 100), -100, 100);
  var AMOUNT = clamp(num(o.amount, 100), 0, 100) / 100;
  var BASED = String(o.based_on || "words");
  if (!/^(words|characters|characters_excluding_spaces|lines)$/.test(BASED)) BASED = "words";
  var RANDOM = o.randomize === true;
  var SEED = num(o.seed, 0) | 0;
  var TRIM_LEAD = o.trim_lead === true;

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- units -------------------------------------------------------------------------------------
  // Each unit = {els: [elements to animate], c: centre in unit slots}.  A phantom unit (els = [])
  // holds a slot that has no visible element (a space or line break in "characters").
  var slice = function (q) { return Array.prototype.slice.call(q || []); };
  var isBlank = function (el) { return !/\S/.test(el.textContent || ""); };
  var lines = slice(root.querySelectorAll(".ln"));
  if (!lines.length) lines = [root];
  var units = [], slot = 0;
  function push(els, width) {                           // a unit taking `width` slots
    var w = Math.max(1, width || 1);
    units.push({ els: els, c: slot + w / 2 });
    slot += w;
  }
  var trimLen = function (el) { return (el.textContent || "").replace(/^\s+|\s+$/g, "").length; };

  if (BASED === "lines") {                              // AE Based On Lines: one unit per line
    lines.forEach(function (ln) { if (!isBlank(ln)) push([ln], 1); });
  } else if (BASED === "words") {                       // AE Based On Words: index over all lines
    lines.forEach(function (ln) {
      var wds = slice(ln.querySelectorAll(".wd")).filter(function (w) { return !isBlank(w); });
      if (wds.length) { wds.forEach(function (w) { push([w], 1); }); return; }
      var chs = slice(ln.querySelectorAll(".ch"));
      if (chs.length) {                                 // .ch without .wd: whitespace splits words
        var cur = [];
        chs.forEach(function (ch) {
          if (isBlank(ch)) { if (cur.length) push(cur, 1); cur = []; } else cur.push(ch);
        });
        if (cur.length) push(cur, 1);
      } else if (!isBlank(ln)) push([ln], 1);
    });
  } else {                                              // characters (+ spaces) / excluding spaces
    var SPACES = BASED === "characters";
    var open = false, started = false;                  // collapse runs of whitespace to one slot
    var gap = function () { if (SPACES && started && !open) { push([], 1); open = true; } };
    var glyph = function (els, width) { push(els, width); started = true; open = false; };
    lines.forEach(function (ln, li) {
      if (li > 0) gap();                                // the line break (AE "\r")
      var wds = slice(ln.querySelectorAll(".wd"));
      var parts = wds.length ? wds : [ln];
      var firstWord = true;
      parts.forEach(function (w) {
        if (isBlank(w)) { gap(); return; }
        if (wds.length && !firstWord) gap();            // implied space between .wd spans
        firstWord = false;
        var chs = slice(w.querySelectorAll(".ch"));
        if (!chs.length) { glyph([w], trimLen(w)); return; }   // unsplit word = one block
        chs.forEach(function (ch) { if (isBlank(ch)) gap(); else glyph([ch], 1); });
      });
    });
  }
  // a trailing phantom slot (space at the very end) is not part of the text total
  while (units.length && !units[units.length - 1].els.length) { units.pop(); slot -= 1; }
  if (!units.length) return tl;
  var N = Math.max(1, slot);                            // AE textTotal for this Based On

  // ---- Randomize Order (off in the preset): deterministic permutation of the slot centres --------
  if (RANDOM && units.length > 1) {
    var hash = function (i) {                           // integer hash -> [0, 1)
      var h = Math.imul((i + 1) ^ Math.imul(SEED + 1, 0x27d4eb2d), 0x9e3779b1);
      h ^= h >>> 15; h = Math.imul(h, 0x85ebca77);
      h ^= h >>> 13; h = Math.imul(h, 0xc2b2ae35);
      h ^= h >>> 16;
      return (h >>> 0) / 4294967296;
    };
    var cs = units.map(function (u) { return u.c; });
    var order = units.map(function (u, i) { return i; });
    order.sort(function (p, q) { return (hash(p) - hash(q)) || (p - q); });
    order.forEach(function (ui, k) { units[ui].c = cs[k]; });
  }

  // ---- timing in preset seconds -------------------------------------------------------------------
  // r(t) = c/N + 1 - 2t/S  ->  starts leaving full selection at a = S/2 * c/N, rests at a + S/2.
  var HALF = SWEEP / 2;
  var vis = units.filter(function (u) { return u.els.length; });
  var aOf = function (u) { return HALF * clamp(u.c / N, 0, 1); };
  var lead = TRIM_LEAD ? Math.min.apply(null, vis.map(aOf)) : 0;
  var natural = Math.max.apply(null, vis.map(aOf)) + HALF - lead;
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  W = Math.max(W, 1e-3);
  var k = W / natural;                                  // <= 1: time-scales the whole sweep

  // ---- selection shape: ramp up eased by cubic-bezier(x1, y1, x2, y2) ---------------------------
  function bezier(x, x1, y1, x2, y2) {                  // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var q = 0; q < 40; q++) {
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
  // GSAP ease over one unit's window: p = 0 -> r = 1 (full selection), p = 1 -> r = 0 (rest).
  // tween value = FULL + (REST - FULL) * e, so e = 1 - a = 1 - Amount * bezier(1 - p).
  var ease = function (p) {
    if (p >= 1) return 1;
    if (p <= 0) return 1 - AMOUNT;
    return 1 - AMOUNT * bezier(1 - p, bx1, by1, bx2, by2);
  };

  // ---- targets (an inline .wd / .ln ignores transforms: animate its letters instead) -------------
  var isInline = function (el) {
    try { return window.getComputedStyle(el).display === "inline"; } catch (e) { return false; }
  };
  var risePx = RISE_EM * SIZE;
  var shiftPx = SHIFT_EM * SIZE;
  var blurPx = Math.round(BLUR_EM * SIZE * 1000) / 1000; // plain number in the filter string
  var useBlur = blurPx > 0.001;

  vis.forEach(function (u) {
    var start = t0 + k * (aOf(u) - lead);
    var len = Math.max(1e-4, k * HALF);
    var els = [];
    u.els.forEach(function (el) {
      var chs = (el !== root && isInline(el)) ? slice(el.querySelectorAll(".ch")) : [];
      chs = chs.filter(function (c) { return !isBlank(c); });
      if (chs.length) els = els.concat(chs); else els.push(el);
    });
    els.forEach(function (el) {
      var from = { opacity: OP_FULL, y: risePx }, to = { opacity: 1, y: 0 };
      if (shiftPx) { from.x = shiftPx; to.x = 0; }
      if (ROT) { from.rotation = ROT; to.rotation = 0; from.transformOrigin = ORIGIN; to.transformOrigin = ORIGIN; }
      if (useBlur) { from.filter = "blur(" + blurPx + "px)"; to.filter = "blur(0px)"; }
      to.duration = len;
      to.ease = ease;
      to.immediateRender = true;
      tl.fromTo(el, from, to, start);
      if (useBlur) tl.set(el, { filter: "none" }, start + len);   // drop the filter layer at rest
    });
  });
  return tl;
}
