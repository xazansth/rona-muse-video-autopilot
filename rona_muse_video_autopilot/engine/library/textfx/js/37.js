/* Kenyset text preset 37 - "Blur shrink-in by line, shuffled"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * Structure family G with 35 and 36. A byte diff against 36 (same 41 677 B layout) finds ONE
 * change in the RIFX body:
 *   byte 3312  Range Selector "Based On" (ADBE Text Range Type2) cdat (chunk at 3304) 3.0 (words)
 *              -> 4.0 (LINES); 35 has 1.0 (characters) there
 *   XMP block  save time 00:54:10 (36: 00:52:55, 35: 00:53:39) and document IDs.
 * Everything else (Scale 150, Opacity 0, Blur 59, the 0.666667 s offset sweep, ease 0 / 50,
 * Randomize Order on, seed 1) is byte-identical to 35 and 36. No byte-identical twin.
 *
 * After Effects original (AE 2026, saved from a 1920x1080 comp @ 30 fps), one text animator:
 *   properties = the state AT FULL selection:
 *     Scale (150, 150, 150) %  (z ignored: flat glyphs), Opacity 0 %, Blur (59, 59) px
 *   Selector 1  Range Selector (the only selector, so it IS the visible motion):
 *               Based On LINES, units percent, Start 0, End 100, Amount 100 %, Mode add,
 *               Shape RAMP UP, Ease High 0 / Ease Low 50, RANDOMIZE ORDER ON, Random Seed 1,
 *               Offset -100 -> +100, both keys linear (ldat 1/1), 0 -> 0.666667 s
 *               (20480 ticks / 30720 = 20 frames @ 30 fps). Key 2's 16.67 % out influence is
 *               unused (nothing follows it).
 *
 * Range selection of the line in slot j (0-based, N lines, lottie-web TextSelectorProperty reading):
 *   s = (Start + Offset) / 100, e = (End + Offset) / 100      (fractions of the N slots)
 *   r = ((j + 0.5) / N - s) / (e - s)                          (ramp up, read at the slot centre)
 *   sel = Amount * B(clamp(r, 0, 1)),  B = cubic-bezier from Ease Low / Ease High:
 *     Low  > 0: (x1, y1) = (Low / 100, 0)      Low  <= 0: (0, -Low / 100)
 *     High > 0: (x2, y2) = (1 - High / 100, 1) High <= 0: (1, 1 + High / 100)
 *     Low 50 / High 0 -> B = cubic-bezier(0.5, 0, 1, 1)
 *   Ramp up: slots past End are fully selected, slots before Start are free, so the -100 -> 100
 *   sweep releases the slots in order. Randomize Order shuffles which line sits in which slot.
 *   Each line's own window is half the sweep (0.3333 s); windows open 0.6667 / (2N) s apart.
 *   Seen over time a line's reveal is 1 - B(1 - q) = cubic-bezier(0, 0, 0.5, 1)(q).
 *   One line (N = 1, the usual title): nothing for 0.1667 s, then the line resolves until 0.5 s.
 * Per character of a line (all characters of one line share sel; AE default Anchor Point
 * Grouping "Character": each glyph scales around its own baseline centre, Based On only sets
 * which characters share a selection value):
 *   scale   = 1 + 0.5 * sel
 *   opacity = 1 - sel
 *   blur    = 0.10371 em * sel   (AE 59 px x 0.3 = CSS sigma, lottie-web factor; 1920 comp fitted
 *                                  to a 1080-wide frame, 96 px text reference -> 1 em = 170.67 AE px)
 *
 * Lines = AE's rendered lines. Each .ln is a line; a .ln the browser wraps onto several rows is
 * split into its visual rows (layout offsetTop, measured once at build), like AE box text where
 * Based On Lines counts wrapped lines. o.wrap_lines = false keeps one unit per .ln.
 *
 * Randomize Order: AE's shuffle generator is not documented. The slots are ranked by a seeded
 * 32-bit integer hash of (slot, seed) (Math.imul mixing, same hash as 24 / 28 / 35 / 36, no
 * Math.random), so every render and every seek gives the same order. Seed 1 is the preset value.
 *
 * Interface: ks_37(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o (defaults = the preset): scale_from (1.5), opacity_from (0), blur_em (0.10371),
 * range_s (0.666667), ease_high (0), ease_low (50), randomize (true), seed (1),
 * based_on ("lines" | "words" | "characters" | "characters_excluding_spaces"),
 * wrap_lines (true), count_blank_lines (false), count_breaks (true, characters mode only),
 * sample ("centre" | "coverage"), ease_model ("bezier" = lottie-web | "hermite"),
 * grouping ("character" | "word" | "line" | "all": AE Anchor Point Grouping, a layer setting),
 * ch_origin (CSS transform-origin for every glyph, overrides the measured anchor),
 * trim_lead (false; NOT AE: drop the empty start of the sweep so the first line starts at t0),
 * out (false; NOT in the preset: true plays the sweep backwards so it ends exactly at t0 + dur).
 * color is applied to root when given; accent / align are host styling (nothing animates them).
 * Seek-safe: every value is a pure function of timeline time, computed in a per-tween custom ease
 * (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 * The preset has no OUT part: by default the text holds its rest state until t0 + dur.
 */
function ks_37(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) {
    if (v === undefined || v === null || v === "") return d;
    v = +v;
    return (v === v && v !== Infinity && v !== -Infinity) ? v : d;
  };
  var clamp = function (v, a, b) { return v < a ? a : (v > b ? b : v); };
  if (!tl || !root) return tl;
  t0 = num(t0, 0);
  dur = num(dur, 0);

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var AE_PX_PER_EM = 1920 / 1080 * 96;                  // 170.67 AE px = 1 em of o.size_px
  var SIZE = num(o.size_px, 96);
  if (!(SIZE > 0)) SIZE = 96;
  var SCALE_FROM = num(o.scale_from, 150 / 100);        // Scale 150 % (x = y) at full selection
  var OP_FROM = clamp(num(o.opacity_from, 0), 0, 1);    // Opacity 0 % at full selection
  var BLUR_EM = Math.max(0, num(o.blur_em, 59 * 0.3 / AE_PX_PER_EM)); // 0.10371 em CSS sigma
  var RANGE_S = Math.max(0.001, num(o.range_s, 20480 / 30720)); // Offset key 2: 20 f @ 30 fps
  var EASE_HIGH = clamp(num(o.ease_high, 0), -100, 100);
  var EASE_LOW = clamp(num(o.ease_low, 50), -100, 100);
  var RANDOMIZE = o.randomize !== false;                // Randomize Order = on
  var SEED = Math.round(num(o.seed, 1));                // Random Seed = 1
  var HERMITE = o.ease_model === "hermite";
  var COVERAGE = o.sample === "coverage";
  var BASED_ON = (o.based_on === "words" || o.based_on === "characters" ||
    o.based_on === "characters_excluding_spaces") ? o.based_on : "lines"; // the preset: lines
  var WRAP_LINES = o.wrap_lines !== false;
  var COUNT_BLANK = o.count_blank_lines === true;
  var COUNT_BREAKS = o.count_breaks !== false;
  var GROUPING = (o.grouping === "word" || o.grouping === "line" || o.grouping === "all")
    ? o.grouping : "character";
  var TRIM_LEAD = o.trim_lead === true;
  var OUT = o.out === true;
  var START = 0, END = 100, OFF0 = -100, OFF1 = 100;    // Range Selector Start / End / Offset keys

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- words, grouped into rendered lines -------------------------------------------------------
  // A word = the non-blank glyphs of one .wd (or the .wd itself when it has no .ch split; a .ln
  // without .wd is split into words at whitespace .ch). li = rendered-line index over the root.
  var arr = function (q) { return Array.prototype.slice.call(q); };
  var blank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var lines = arr(root.querySelectorAll(".ln"));
  if (!lines.length) lines = [root];
  var words = [];                                       // {els: [...], li: rendered line}
  var blankLines = [];                                  // li of .ln with nothing visible
  var li = 0;
  lines.forEach(function (ln) {
    var lw = [];
    var wds = arr(ln.querySelectorAll(".wd"));
    if (wds.length) {
      wds.forEach(function (w) {
        if (blank(w)) return;
        var chs = arr(w.querySelectorAll(".ch")).filter(function (c) { return !blank(c); });
        lw.push({ els: chs.length ? chs : [w], box: w });
      });
    } else {
      var chs = arr(ln.querySelectorAll(".ch"));
      if (!chs.length) { if (!blank(ln)) lw.push({ els: [ln] }); }
      else {
        var cur = null;
        chs.forEach(function (c) {
          if (blank(c)) { cur = null; return; }
          if (!cur) { cur = { els: [] }; lw.push(cur); }
          cur.els.push(c);
        });
      }
    }
    if (!lw.length) { blankLines.push(li); li++; return; }
    // rendered rows: a word (its .wd box, else its first glyph) that sits more than half its
    // height below the row's top starts a new row (offsetTop is layout-only: transforms do not
    // disturb it; elements that are not laid out read 0 and stay on one row)
    var rowTop = null;
    lw.forEach(function (w, wi) {
      var el = w.box || w.els[0];
      var top = +el.offsetTop || 0, h = Math.max(1, +el.offsetHeight || 0);
      if (WRAP_LINES && wi > 0 && rowTop !== null && top > rowTop + 0.5 * h) { li++; rowTop = top; }
      if (rowTop === null) rowTop = top;
      w.li = li;
      words.push(w);
    });
    li++;
  });
  if (!words.length) return tl;
  words.forEach(function (w, wi) { w.wi = wi; });

  // ---- units: targets + slot span [x0, x1) on the 0..N axis the range selector divides ----------
  var units = [], N = 0;
  if (BASED_ON === "lines") {                           // the preset: one slot per rendered line
    var byLine = {};
    var lis = [];
    words.forEach(function (w) {
      if (!byLine[w.li]) { byLine[w.li] = { els: [] }; lis.push(w.li); }
      byLine[w.li].els = byLine[w.li].els.concat(w.els);
    });
    if (COUNT_BLANK) blankLines.forEach(function (b) { byLine[b] = { els: [] }; lis.push(b); });
    lis.sort(function (a, b) { return a - b; });
    lis.forEach(function (k) {                          // empty units keep their slot, no tween
      var u = byLine[k];
      u.x0 = N; u.x1 = N + 1; N++;
      units.push(u);
    });
  } else if (BASED_ON === "characters" || BASED_ON === "characters_excluding_spaces") {
    var withSpaces = BASED_ON === "characters";         // a space / line break takes one slot
    words.forEach(function (w, wi) {
      if (withSpaces && wi > 0) {
        if (w.li === words[wi - 1].li) N++;             // the space between two words
        else if (COUNT_BREAKS) N++;                     // the line break / wrap space
      }
      w.els.forEach(function (el) {
        var len = Math.max(1, (el.textContent || "").replace(/\s+/g, "").length); // unsplit word
        units.push({ els: [el], x0: N, x1: N + len });
        N += len;
      });
    });
  } else {                                              // "words"
    words.forEach(function (w, j) { units.push({ els: w.els, x0: j, x1: j + 1 }); });
    N = words.length;
  }

  // ---- Randomize Order: seeded permutation of the N slots (deterministic, no Math.random) ------
  function hash01(j) {                                  // 32-bit integer mix (murmur3 fmix32)
    var x = Math.imul((j + 1) | 0, 0x9E3779B1) ^ Math.imul((SEED | 0) + 0x632BE5AB, 0x85EBCA77);
    x ^= x >>> 16; x = Math.imul(x, 0x85EBCA6B);
    x ^= x >>> 13; x = Math.imul(x, 0xC2B2AE35);
    x ^= x >>> 16;
    return (x >>> 0) / 4294967296;
  }
  if (RANDOMIZE && N > 1) {
    var order = [];
    for (var j = 0; j < N; j++) order.push({ j: j, h: hash01(j) });
    order.sort(function (a, b) { return (a.h - b.h) || (a.j - b.j); });
    var slotOf = [];                                    // slotOf[original slot] = shuffled slot
    for (var q = 0; q < N; q++) slotOf[order[q].j] = q;
    units.forEach(function (u) {                        // a multi-slot unit keeps one slot
      u.x0 = slotOf[Math.floor(u.x0)];
      u.x1 = u.x0 + 1;
    });
  }

  // ---- shape + ease: selection of a point at axis fraction x (0..1) at sweep progress p ---------
  function bezier(x, x1, y1, x2, y2) {                  // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var k = 0; k < 48; k++) {
      var bx = 3 * (1 - s) * (1 - s) * s * x1 + 3 * (1 - s) * s * s * x2 + s * s * s - x;
      if (Math.abs(bx) < 1e-9) break;
      if (bx > 0) hi = s; else lo = s;
      var d = 3 * (1 - s) * (1 - s) * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2);
      var n = (d > 1e-6) ? s - bx / d : (lo + hi) / 2;
      s = (n > lo && n < hi) ? n : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * y1 + 3 * (1 - s) * s * s * y2 + s * s * s;
  }
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  var m0 = 1 - EASE_LOW / 100, m1 = 1 - EASE_HIGH / 100; // Hermite end slopes (alternative model)
  function easeShape(r) {                               // ramp value 0..1 -> eased selection 0..1
    if (r <= 0) return 0;
    if (r >= 1) return 1;
    if (!HERMITE) return bezier(r, bx1, by1, bx2, by2);
    var r2 = r * r, r3 = r2 * r;
    return clamp((-2 * r3 + 3 * r2) + m0 * (r3 - 2 * r2 + r) + m1 * (r3 - r2), 0, 1);
  }
  function selPoint(x, p) {                             // ramp up: below Start 0, past End 1
    var off = OFF0 + (OFF1 - OFF0) * p;                 // Offset keys, linear
    var s = (START + off) / 100, e = (END + off) / 100;
    return easeShape((x - s) / (e - s));
  }
  var SAMPLES = 32;
  function selUnit(u, p) {                              // Amount 100 %, Mode add, single selector
    if (!COVERAGE) return selPoint((u.x0 + u.x1) / 2 / N, p);
    var sum = 0;
    for (var sq = 0; sq < SAMPLES; sq++) sum += selPoint((u.x0 + (u.x1 - u.x0) * (sq + 0.5) / SAMPLES) / N, p);
    return sum / SAMPLES;
  }
  function pAt(x, edge) {                               // sweep progress where End / Start reach x
    return clamp((100 * x - edge - OFF0) / (OFF1 - OFF0), 0, 1);
  }
  function pRest(u) { return pAt(COVERAGE ? u.x1 / N : (u.x0 + u.x1) / 2 / N, START); } // free
  function pLeave(u) { return pAt(COVERAGE ? u.x0 / N : (u.x0 + u.x1) / 2 / N, END); } // starts

  // ---- fit the IN into min(dur * 0.45, natural length): uniform time scale of the sweep --------
  // natural = the moment the last line is released: 0.6667 * (1 + (N - 0.5) / N) / 2
  // (trim_lead, NOT AE: minus the empty start, 0.6667 * 0.5 / (2N), before the first line moves)
  var pMax = 0, lead = 1;
  units.forEach(function (u) {
    u.pr = pRest(u);
    if (u.pr > pMax) pMax = u.pr;
    if (u.els.length) lead = Math.min(lead, pLeave(u));
  });
  lead = TRIM_LEAD ? Math.min(lead, pMax) : 0;
  var natural = RANGE_S * (pMax - lead);
  var W = (dur > 0) ? Math.min(dur * 0.45, natural) : natural;
  var kt = (natural > 1e-9 && natural > W) ? W / natural : 1;
  var SWEEP = kt * RANGE_S;                             // real seconds for Offset -100 -> 100

  // ---- anchors: AE Anchor Point Grouping (default Character), Grouping Alignment 0 / 0 ----------
  // x = horizontal centre of the glyph / word / line / whole text, y = the glyph's baseline.
  // Measured once, before any tween touches the glyphs; written as % of each glyph's own box.
  var allEls = [], wordOf = new Map();
  units.forEach(function (u) { u.els.forEach(function (el) { allEls.push(el); }); });
  words.forEach(function (w) { w.els.forEach(function (el) { wordOf.set(el, w); }); });
  var originOf = new Map();
  if (o.ch_origin) {
    allEls.forEach(function (el) { originOf.set(el, String(o.ch_origin)); });
  } else if (allEls.length) {
    var marks = allEls.map(function (c) {
      var m = document.createElement("span");
      m.style.cssText = "display:inline-block;width:0;height:0;margin:0;padding:0;border:0;vertical-align:baseline";
      c.appendChild(m);
      return m;
    });
    var rects = allEls.map(function (c) { return c.getBoundingClientRect(); });
    var mRects = marks.map(function (m) { return m.getBoundingClientRect(); });
    marks.forEach(function (m) { m.parentNode.removeChild(m); });
    var groupBox = new Map();                           // element -> {l, r} of its anchor group
    if (GROUPING !== "character") {
      var boxes = {};
      allEls.forEach(function (el, i) {
        var w = wordOf.get(el);
        var kk = GROUPING === "all" ? "a" : (GROUPING === "line" ? "l" + (w ? w.li : 0) : "w" + (w ? w.wi : i));
        var b = boxes[kk] || (boxes[kk] = { l: Infinity, r: -Infinity });
        if (rects[i].width > 0) { b.l = Math.min(b.l, rects[i].left); b.r = Math.max(b.r, rects[i].right); }
        groupBox.set(el, b);
      });
    }
    allEls.forEach(function (el, i) {
      var r = rects[i], xPct = 50, yPct = 80;
      if (r.height > 0) {
        var y = 100 * (mRects[i].top - r.top) / r.height;
        if (y > 5 && y <= 100) yPct = y;                // unmeasurable -> typical baseline
      }
      var b = groupBox.get(el);
      if (b && r.width > 0 && b.r > b.l) xPct = 100 * ((b.l + b.r) / 2 - r.left) / r.width;
      originOf.set(el, xPct.toFixed(2) + "% " + yPct.toFixed(2) + "%");
    });
  }

  // ---- tweens: one per line (all its glyphs), from t0 to the line's release time ----------------
  // Before its window a line is fully selected: invisible, 150 % and blurred. scale, opacity and
  // blur are all linear in sel, so one tween with ease = 1 - sel carries the three.
  var blurPx = BLUR_EM * SIZE;
  var blurStr = function (px) { return "blur(" + String(+px.toFixed(3)) + "px)"; }; // no trailing 0s
  var hasBlur = blurPx > 0.001;
  var origin = function (i, el) { return originOf.get(el) || "50% 80%"; };
  units.forEach(function (u) {
    if (!u.els.length) return;                          // a counted blank line: nothing to draw
    var span = Math.max(u.pr - lead, 0);
    var end = Math.max(SWEEP * span, 1e-3);
    var easeIn = function (q) {                         // 1 - selection at tween progress q
      if (q >= 1) return 1;
      if (q <= 0) return 1 - clamp(selUnit(u, lead), 0, 1);
      return 1 - clamp(selUnit(u, lead + q * span), 0, 1);
    };
    var vf = { scale: SCALE_FROM, opacity: OP_FROM, transformOrigin: origin };
    var vt = { scale: 1, opacity: 1, transformOrigin: origin, duration: end, ease: easeIn,
      immediateRender: true };
    if (hasBlur) { vf.filter = blurStr(blurPx); vt.filter = "blur(0px)"; }
    tl.fromTo(u.els, vf, vt, t0);
    if (hasBlur) tl.set(u.els, { filter: "none" }, t0 + end); // drop the filter layer at rest

    if (OUT && dur > 0) {                               // NOT AE: the same sweep, time-reversed
      var easeOut = function (q) {                      // selection at mirrored time (1 - q) * end
        if (q >= 1) return clamp(selUnit(u, lead), 0, 1);
        if (q <= 0) return 0;
        return clamp(selUnit(u, lead + (1 - q) * span), 0, 1);
      };
      var of = { scale: 1, opacity: 1, transformOrigin: origin };
      var ot = { scale: SCALE_FROM, opacity: OP_FROM, transformOrigin: origin, duration: end,
        ease: easeOut, immediateRender: false };
      if (hasBlur) { of.filter = "blur(0px)"; ot.filter = blurStr(blurPx); }
      u.outArgs = [u.els, of, ot, t0 + dur - end];
    }
  });
  // the OUT is added after every IN tween so a backward seek lets the IN win; with W <= 0.45 dur
  // the two never overlap (the OUT occupies at most the last 0.45 dur)
  if (OUT && dur > 0) units.forEach(function (u) { if (u.outArgs) tl.fromTo.apply(tl, u.outArgs); });
  return tl;
}
