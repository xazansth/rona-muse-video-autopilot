/* Kenyset text preset 42 - "Tracking type-on, ease in-out"
 * Rebuilt from the original preset (decoded numbers only).  GSAP 3 only.
 * IN animation only: the preset has no OUT part, the text stays settled until t0 + dur.
 *
 * After Effects original (comp 1920x1080 @ 30 fps), Animator 1, one Range Selector, nothing else:
 *   Based On characters (spaces count; a line break takes one slot too, the library-wide reading, see
 *   count_breaks), units percent, End 100, Offset 0,
 *   Start keyed 0 (0 s) -> 100 (1.3 s = 39 frames), bezier/bezier: key 1 out influence 86.544 %, key 2 in
 *   influence 81.624 %, both speeds ~0  ->  Start(t) = 100 * cubic-bezier(0.86544, 0, 0.18376, 1)(t / 1.3).
 *   Mode add, Amount 100 %, Shape Square, Smoothness 100 %, Ease High 0, Ease Low 0, randomize off.
 *   Properties at FULL selection: Opacity 0 %, Tracking Type 1 (Before & After), Tracking Amount 100.
 *
 * Selection of character g (0-based over the whole text, N characters), as in Skottie's RangeSelector:
 *   r0 = N (Start + Offset) / 100, r1 = N (End + Offset) / 100, c = g + 0.5 (unit centre),
 *   Square + Smoothness s (0..1): a = clamp(min(c - (r0 - s/2), (r1 + s/2) - c) / s, 0, 1)
 *   -> here a = clamp(g + 1 - r0, 0, 1): character g fades in while r0 crosses [g, g + 1].
 * Tracking (Skottie TextAdapter, the balanced Before & After split): tr = 100 AE px * a per character,
 *   half before, half after; no "before" on the first glyph of a line, no "after" on the last one.
 *   x_k = acc_k + before_k (acc = sum of earlier befores + afters on the line), line extra width
 *   W = acc after the last glyph, and the line is re-aligned: x_k -= W * align (0 left, .5 centre, 1 right).
 *   Opacity = 1 - a.  100 AE px -> 0.625 em (160 AE px = 1 em, same rule as 34).
 *
 * Seek-safe: no callbacks, no real time, no randomness.  Each glyph gets two fromTo tweens (x, opacity)
 * whose custom ease returns (value(p) - value(0)) for a +1 change, so ease(0) = 0 and every frame is the
 * exact model value.  The per-frame layout of all glyphs is computed once per p (pure memo of p).
 *
 * Optional o params (defaults = the preset): based_on ("characters" | "characters_excluding_spaces" |
 * "words" | "lines"), ref_px (160), tracking_em (100 / ref_px = 0.625), tracking_type ("before_and_after" |
 * "before" | "after"), opacity (0 %), sweep_s (1.3), start_from (0), start_to (100), end (100), offset (0),
 * amount (100), smoothness (100), ease_high (0), ease_low (0), sweep_bezier ([0.86544061, 0, 0.18376372, 1]),
 * line_anchor (null = follow o.align; 0..100 % overrides the re-alignment factor), virtual_spaces (true:
 * a space between two .wd spans counts as a character even when it has no .ch), count_breaks (true: in "characters"
 * a line break takes one slot that draws nothing, as in every other preset of this library; false = the lottie-web /
 * Skottie reading, where a line break is not counted - which one AE uses is not verified), fit (true: NOT in AE - scale the
 * tracking down only when the fully tracked line would leave the frame), fit_px (frame width, default the page
 * width), fit_margin (0.04 of it per side).  color / accent / size_px / align are host styling; align (or the root's
 * computed text-align) decides which way the line glides.
 */
function ks_42(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { return (typeof v === "number" && isFinite(v)) ? v : d; };
  var clamp = function (v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); };
  if (!tl || !root || !(dur > 0)) return tl;
  t0 = num(t0, 0);

  // ---- decoded preset values ----------------------------------------------------------------------
  var REF = Math.max(1, num(o.ref_px, 160));          // 90 px text in a 1080 frame x 1920/1080 (comp width)
  var size = num(o.size_px, 96);
  var TRK = num(o.tracking_em, 100 / REF) * size;     // px at full selection (AE Tracking Amount 100 px)
  var ttype = String(o.tracking_type || "before_and_after");
  var WB = ttype === "before" ? 1 : (ttype === "after" ? 0 : 0.5), WA = 1 - WB;
  var OP = clamp(num(o.opacity, 0), 0, 100) / 100;    // AE Opacity 0 % at full selection
  var T = Math.max(1e-3, num(o.sweep_s, 1.3));        // Start key 1 -> key 2 (39 frames @ 30 fps)
  var ST0 = num(o.start_from, 0), ST1 = num(o.start_to, 100);
  var END = num(o.end, 100), OFS = num(o.offset, 0);
  var AMT = clamp(num(o.amount, 100) / 100, -1, 1);
  var SM = clamp(num(o.smoothness, 100), 0, 100) / 100;
  var EH = clamp(num(o.ease_high, 0), -100, 100) / 100;
  var EL = clamp(num(o.ease_low, 0), -100, 100) / 100;
  var BZ = (o.sweep_bezier && o.sweep_bezier.length === 4) ? o.sweep_bezier.map(Number)
         : [0.86544061, 0, 0.18376372, 1];             // AE temporal ease of the Start keys
  var basedOn = String(o.based_on || "characters");

  // ---- alignment factor (which way the line re-centres while tracking shrinks) -----------------------
  var alignF;
  if (typeof o.line_anchor === "number" && isFinite(o.line_anchor)) {
    alignF = clamp(o.line_anchor, 0, 100) / 100;
  } else {
    var al = String(o.align || "");
    if (!al) { try { al = String(window.getComputedStyle(root).textAlign || ""); } catch (e) { al = ""; } }
    al = al.toLowerCase();
    alignF = /right|end/.test(al) ? 1 : (/left|start|justify/.test(al) ? 0 : 0.5);
  }

  // ---- cubic bezier helper (x monotone: x1, x2 clamped to [0, 1]) ----------------------------------
  var cubic = function (x1, y1, x2, y2) {
    x1 = clamp(x1, 0, 1); x2 = clamp(x2, 0, 1);
    if (x1 === y1 && x2 === y2) return function (x) { return clamp(x, 0, 1); };
    var bx = function (u) { var s = 1 - u; return 3 * s * s * u * x1 + 3 * s * u * u * x2 + u * u * u; };
    var by = function (u) { var s = 1 - u; return 3 * s * s * u * y1 + 3 * s * u * u * y2 + u * u * u; };
    return function (x) {
      if (x <= 0) return 0;
      if (x >= 1) return 1;
      var lo = 0, hi = 1;
      for (var k = 0; k < 50; k++) { var m = 0.5 * (lo + hi); if (bx(m) < x) lo = m; else hi = m; }
      return by(0.5 * (lo + hi));
    };
  };
  var sweep = cubic(BZ[0], BZ[1], BZ[2], BZ[3]);
  // Skottie / lottie Ease Low / Ease High mapper over the selector shape (identity for 0 / 0)
  var shapeEase = cubic(EL > 0 ? EL : 0, EL > 0 ? 0 : -EL, EH > 0 ? 1 - EH : 1, EH > 0 ? 1 : 1 + EH);

  // ---- glyphs per line (characters incl. spaces, in reading order) ---------------------------------
  var arr = function (nl) { return Array.prototype.slice.call(nl); };
  var blank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var lineEls = arr(root.querySelectorAll(".ln"));
  if (!lineEls.length) lineEls = [root];
  var glyphs = [];                                    // {el, space, line}
  var lines = [];                                     // [first glyph index, count]
  lineEls.forEach(function (ln, li) {
    var first = glyphs.length;
    var push = function (el, space) { glyphs.push({ el: el, space: space, line: li }); };
    var chs = arr(ln.querySelectorAll(".ch"));
    var src = chs.length ? chs : arr(ln.querySelectorAll(".wd"));
    if (!src.length) src = [ln];
    var prevWd = null, lastSpace = true;
    src.forEach(function (el) {
      var sp = blank(el);
      var wd = chs.length ? (el.closest ? el.closest(".wd") : null) : el;
      if (wd && !ln.contains(wd)) wd = null;
      if (!sp && o.virtual_spaces !== false && wd && prevWd && wd !== prevWd && !lastSpace) push(null, true);
      push(el, sp);
      if (!sp && wd) prevWd = wd;
      lastSpace = sp;
    });
    lines.push([first, glyphs.length - first]);
  });
  var NG = glyphs.length;
  if (!NG) return tl;

  // ---- selector domain: units -> glyph indexes --------------------------------------------------
  var units = [];
  if (basedOn === "lines") {
    lines.forEach(function (L) { var u = []; for (var g = L[0]; g < L[0] + L[1]; g++) u.push(g); if (u.length) units.push(u); });
  } else if (basedOn === "words") {
    lines.forEach(function (L) {
      var u = [];
      for (var g = L[0]; g < L[0] + L[1]; g++) {
        if (glyphs[g].space) { if (u.length) units.push(u); u = []; } else u.push(g);
      }
      if (u.length) units.push(u);
    });
  } else {
    var excl = basedOn === "characters_excluding_spaces";
    var breakAt = {};                                 // first glyph of every line after the first
    if (!excl && o.count_breaks !== false) lines.forEach(function (L, li) { if (li > 0 && L[1]) breakAt[L[0]] = true; });
    for (var g0 = 0; g0 < NG; g0++) {
      // the line break (AE "\r") takes one slot and draws nothing; a space right before it already holds that slot
      if (breakAt[g0] && !(g0 > 0 && glyphs[g0 - 1].space)) units.push([]);
      if (!excl || !glyphs[g0].space) units.push([g0]);
    }
  }
  var ND = units.length;

  // ---- layout at preset progress p (0..1 of the played sweep) ------------------------------------
  var memoP = NaN, memoX = new Array(NG), memoO = new Array(NG), sel = new Array(NG);
  var layout = function (p) {
    if (p === memoP) return;
    memoP = p;
    var S = ST0 + (ST1 - ST0) * sweep(clamp(p, 0, 1));
    var a0 = ND * (S + OFS) / 100, a1 = ND * (END + OFS) / 100;
    var r0 = Math.min(a0, a1), r1 = Math.max(a0, a1);
    var g, k;
    for (g = 0; g < NG; g++) sel[g] = 0;
    for (k = 0; k < ND; k++) {
      var c = k + 0.5, a;
      if (SM <= 1e-9) a = (c >= r0 && c < r1) ? 1 : 0;
      else a = clamp(Math.min(c - (r0 - SM / 2), (r1 + SM / 2) - c) / SM, 0, 1);
      a = clamp(shapeEase(a) * AMT, -1, 1);           // one selector, Mode add onto 0
      for (var j = 0; j < units[k].length; j++) sel[units[k][j]] = a;
    }
    for (var li = 0; li < lines.length; li++) {
      var f = lines[li][0], n = lines[li][1], acc = 0;
      for (g = f; g < f + n; g++) {
        var tr = TRK * sel[g];
        var before = g > f ? tr * WB : 0, after = g < f + n - 1 ? tr * WA : 0;
        memoX[g] = acc + before;
        acc += before + after;
      }
      for (g = f; g < f + n; g++) memoX[g] -= acc * alignF;
    }
    for (g = 0; g < NG; g++) memoO[g] = clamp(1 - (1 - OP) * sel[g], 0, 1);
  };

  // ---- frame fit (NOT in AE, where the comp simply crops): the fully tracked line is TRK x (n - 1) wider, and the
  // re-alignment pushes the first visible letters that far x align out. On long lines (the preset is made for 4-10
  // characters) they started up to 270 px off-frame, so TRK is scaled down just enough that the widest line stays
  // inside the frame (o.fit_px, default the page width, minus o.fit_margin 4 % per side). Short lines are untouched.
  if (o.fit !== false && TRK > 0) {
    var de = document.documentElement;
    var vw = num(o.fit_px, (de && de.clientWidth) || window.innerWidth || 0);
    var mg = num(o.fit_margin, 0.04) * vw, kfit = 1;
    if (vw > 0) lines.forEach(function (L) {
      var f = L[0], n = L[1], lft = Infinity, rgt = -Infinity;
      if (n < 2) return;
      for (var g = f; g < f + n; g++) {
        if (!glyphs[g].el) continue;
        var b = glyphs[g].el.getBoundingClientRect();
        if (b.width > 0) { lft = Math.min(lft, b.left); rgt = Math.max(rgt, b.right); }
      }
      if (!(rgt > lft)) return;
      var extra = TRK * (n - 1);
      var roomL = alignF > 0 ? (lft - mg) / alignF : Infinity, roomR = alignF < 1 ? (vw - mg - rgt) / (1 - alignF) : Infinity;
      var room = Math.max(0, Math.min(roomL, roomR));
      if (extra > room) kfit = Math.min(kfit, room / extra);
    });
    TRK *= kfit;
  }

  // ---- tweens ---------------------------------------------------------------------------------
  var Win = Math.max(1 / 240, Math.min(dur * 0.45, T));   // IN must end by min(dur * 0.45, natural 1.3 s)
  layout(0);
  var X0 = memoX.slice(), O0 = memoO.slice();
  glyphs.forEach(function (gl, g) {
    if (!gl.el) return;                               // virtual space: counts, nothing to draw
    tl.fromTo(gl.el, { x: X0[g] }, {
      x: X0[g] + 1, duration: Win, immediateRender: true,
      ease: function (p) { layout(p); return memoX[g] - X0[g]; }
    }, t0);
    tl.fromTo(gl.el, { opacity: O0[g] }, {
      opacity: O0[g] + 1, duration: Win, immediateRender: true,
      ease: function (p) { layout(p); return memoO[g] - O0[g]; }
    }, t0);
  });
  return tl;
}
