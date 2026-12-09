/* Kenyset text preset 41 - "Slow-fast-slow type-on with tight tracking"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * Structure family H, together with 38 and 42 (same 41 677 B layout; they differ in the Start keys,
 * the Tracking Amount and the fps). Its bytes are unique (same_as is empty), so ks_41 is
 * self-contained (it does not call ks_38).
 *
 * After Effects original (AE 2026, saved from a 1920x1080 comp @ 60 fps), ONE text animator, no
 * expression, no effect, no layer transform:
 *   properties = the state AT FULL selection:
 *     Opacity 0 %, Tracking Type 1 (= Before & After), Tracking Amount -100
 *   Range Selector 1: START 0 -> 100 over 1.133333 s (34 816 ticks / 30 720 = frame 68 @ 60 fps),
 *     End 100, Offset 0, Units percent, Based On characters (spaces count), Mode add, Amount 100 %,
 *     Shape SQUARE, Smoothness 100 %, Ease High 0, Ease Low 0, Randomize Order off.
 *   Start keys: both bezier. Key 1 out: speed -0.000198, influence 86.544061 %. Key 2 in: speed
 *   -0.00018, influence 81.623628 %.
 *     -> Start(tau) = 100 * B(tau / 1.133333), B = cubic-bezier(0.865441, 0, 0.183764, 1)
 *     (x1 = out influence, y1 = out speed * out influence * dt / dv = -1.9e-6 ~ 0,
 *      x2 = 1 - in influence, y2 = 1 - in speed * in influence * dt / dv = 1 + 1.7e-6 ~ 1).
 *     A hard ease-in-out: Start is at 10 % after 0.40 s, 50 % at 0.59 s, 90 % at 0.76 s.
 *     No named GSAP ease is close (best: power4.inOut, max error 0.106), so B is solved here.
 *
 * Selector maths (square shape; Smoothness 100 % = coverage of each unit's slot, lottie-web reading):
 *   N = textTotal (unit slots); s = Start / 100 * N, e = End / 100 * N = N
 *   a_u = clamp(min(e, u + 1) - max(s, u), 0, 1)        u = 0-based unit index
 *   So at Start 0 every slot is fully selected (hidden and squeezed); as Start sweeps right, slot u
 *   fades in linearly while s crosses [u, u + 1]: one letter at a time, left to right. Because B is a
 *   hard in-out, the first and the last slot each take 0.26-0.43 s (26 to 8 slots), the middle ones
 *   about 0.18 s / N.
 * Per unit (AE value = normal + (animator - normal) * a):
 *   opacity  = 1 - a
 *   tracking = -0.1 em * a per character (AE Tracking Amount is in 1/1000 em, like the Character
 *              panel; Before & After = half the space before the glyph, half after it). Spaces are
 *              characters too and take tracking. The line is re-aligned (AE lays tracking out), so on
 *              centred text the visible letters drift left by 0.05 em per slot still hidden.
 *   Tracking is in em of the text, so the 1920x1080 comp size does not enter (no px conversion).
 *   The port moves each .ch with a GSAP x transform that reproduces the re-aligned layout
 *   (dx_k = sum of tracking before it in its line + half its own - align * line total), so layout
 *   itself is never touched.
 *
 * Interface: ks_41(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: based_on ("characters" | "characters_excluding_spaces" | "words" | "lines"),
 * range_s (1.133333), start_bezier ([0.865441, 0, 0.183764, 1]), smoothness (100), ease_high (0),
 * ease_low (0), opacity_from (0), track_em (-0.1), track_type ("before_and_after" | "before" |
 * "after"), realign (true), count_breaks (true).
 * IN fits min(dur * 0.45, 1.133333 s) by scaling the whole Start sweep. No OUT part in this preset:
 * the text holds its rest state until t0 + dur.
 * Seek-safe: every value is a pure function of timeline time, computed in per-tween custom ease
 * functions (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 */
function ks_41(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { v = +v; return (v === v && v !== Infinity && v !== -Infinity) ? v : d; };
  var clamp = function (v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); };
  if (!root || !tl) return tl;
  t0 = num(t0, 0);
  dur = num(dur, 0);

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var SIZE = num(o.size_px, 0);
  if (!(SIZE > 0)) {
    try { SIZE = parseFloat(getComputedStyle(root).fontSize); } catch (e) { SIZE = 0; }
    if (!(SIZE > 0)) SIZE = 96;
  }
  var RANGE_S = Math.max(0.001, num(o.range_s, 34816 / 30720));   // Start key 2 = 1.133333 s
  var BZ = (o.start_bezier && o.start_bezier.length === 4) ? o.start_bezier
    : [0.865441, 0, 0.183764, 1];                                 // key 1 out 86.54 %, key 2 in 81.62 %
  var bx1 = clamp(num(BZ[0], 0.865441), 0, 1), by1 = num(BZ[1], 0);
  var bx2 = clamp(num(BZ[2], 0.183764), 0, 1), by2 = num(BZ[3], 1);
  var START_FROM = 0, START_TO = 100, END = 100, OFFSET = 0, AMOUNT = 1;   // Range Selector 1
  var SMOOTH = clamp(num(o.smoothness, 100), 0, 100) / 100;       // Smoothness 100 % (square only)
  var EASE_HIGH = clamp(num(o.ease_high, 0), -100, 100);          // Ease High 0
  var EASE_LOW = clamp(num(o.ease_low, 0), -100, 100);            // Ease Low 0
  var OPAC_FROM = clamp(num(o.opacity_from, 0), 0, 1);            // Opacity 0 %
  var TRACK_EM = num(o.track_em, -100 / 1000);                    // Tracking Amount -100 (1/1000 em)
  var TT = o.track_type || "before_and_after";                    // Tracking Type 1 = Before & After
  var SELF_W = TT === "before" ? 1 : (TT === "after" ? 0 : 0.5);
  var BASED = o.based_on || "characters";                         // Based On = Characters
  var COUNT_BREAKS = o.count_breaks !== false;                    // a line break takes one slot
  var REALIGN = o.realign !== false;

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- line anchor: where the line is pinned when its width changes ----------------------------
  var lines = root.querySelectorAll(".ln");
  if (!lines.length) lines = [root];
  var AL = (typeof o.align === "string" && o.align) ? o.align.toLowerCase() : "";
  var RTL = false;
  if (!AL) {
    try {
      var cs = getComputedStyle(lines[0]);
      AL = String(cs.textAlign || "").toLowerCase();
      RTL = cs.direction === "rtl";
    } catch (e2) { AL = ""; }
  }
  var F = 0;                                                       // 0 left, 0.5 centre, 1 right
  if (AL === "center" || AL === "centre" || AL === "middle" || AL === "-webkit-center") F = 0.5;
  else if (AL === "right" || AL === "-webkit-right") F = 1;
  else if (AL === "end") F = RTL ? 0 : 1;
  else if (AL === "start") F = RTL ? 1 : 0;
  if (!REALIGN) F = 0;

  // ---- character slots (AE textIndex) -----------------------------------------------------------
  // kind: "ch" (a glyph element), "space" (gap inside a line), "break" (gap between lines)
  var slots = [], wordIdx = -1;
  var isBlank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var gap = function (kind, li) {
    if (!slots.length || slots[slots.length - 1].kind !== "ch") return;   // collapse / no lead
    if (kind === "break" && !COUNT_BREAKS) return;
    slots.push({ kind: kind, line: li, el: null, word: -1 });
  };
  for (var li = 0; li < lines.length; li++) {
    var words = lines[li].querySelectorAll(".wd");
    if (!words.length) words = [lines[li]];
    for (var wi = 0; wi < words.length; wi++) {
      var chs = words[wi].querySelectorAll(".ch");
      var whole = (!chs.length && !isBlank(words[wi])) ? words[wi] : null;  // no .ch split
      var hasGlyph = !!whole;
      for (var cj = 0; cj < chs.length && !hasGlyph; cj++) if (!isBlank(chs[cj])) hasGlyph = true;
      gap(wi === 0 && li > 0 ? "break" : "space", li);            // implied space / line break
      if (!hasGlyph) continue;                                     // blank word = just a gap
      wordIdx++;
      if (whole) { slots.push({ kind: "ch", line: li, el: whole, word: wordIdx }); continue; }
      for (var ci = 0; ci < chs.length; ci++) {
        if (isBlank(chs[ci])) { gap("space", li); continue; }      // explicit space span
        slots.push({ kind: "ch", line: li, el: chs[ci], word: wordIdx });
      }
    }
  }
  if (!slots.length) return tl;
  if (slots[slots.length - 1].kind !== "ch") slots.pop();          // no trailing gap

  // ---- unit index per slot (Based On) -----------------------------------------------------------
  var N = 0;
  if (BASED === "words") {
    slots.forEach(function (sl) { sl.u = sl.kind === "ch" ? sl.word : -1; });
    N = wordIdx + 1;
  } else if (BASED === "lines") {
    var lineU = {}, nl = 0;
    slots.forEach(function (sl) {
      if (sl.kind === "break") { sl.u = -1; return; }
      if (!(sl.line in lineU)) lineU[sl.line] = nl++;
      sl.u = lineU[sl.line];
    });
    N = nl;
  } else if (BASED === "characters_excluding_spaces") {
    slots.forEach(function (sl) { sl.u = sl.kind === "ch" ? N++ : -1; });
  } else {
    slots.forEach(function (sl) { sl.u = N++; });
  }
  if (!(N > 0)) return tl;

  // ---- per-line slot lists (tracking is laid out per line; break gaps belong to no line) --------
  var lineSlots = [];
  slots.forEach(function (sl) {
    if (sl.kind === "break") return;
    (lineSlots[sl.line] = lineSlots[sl.line] || []).push(sl);
  });

  // ---- curves -----------------------------------------------------------------------------------
  function cubicY(x, x1, y1, x2, y2) {                          // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var it = 0; it < 60; it++) {
      var bx = 3 * (1 - s) * (1 - s) * s * x1 + 3 * (1 - s) * s * s * x2 + s * s * s - x;
      if (Math.abs(bx) < 1e-10) break;
      if (bx > 0) hi = s; else lo = s;
      var d = 3 * (1 - s) * (1 - s) * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2);
      var n = (d > 1e-6) ? s - bx / d : (lo + hi) / 2;
      s = (n > lo && n < hi) ? n : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * y1 + 3 * (1 - s) * s * s * y2 + s * s * s;
  }
  // Ease High / Low on the selection (lottie-web mapping; identity at 0 / 0)
  var ex1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, ey1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var ex2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, ey2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  var EASED = EASE_HIGH !== 0 || EASE_LOW !== 0;
  function select(u, sPct) {                                    // square shape, one unit
    if (u < 0) return 0;
    var s = (sPct + OFFSET) / 100 * N, e = (END + OFFSET) / 100 * N;
    if (s > e) { var tmp = s; s = e; e = tmp; }
    var m = clamp(Math.min(e, u + 1) - Math.max(s, u), 0, 1);  // coverage of the slot
    if (EASED) m = cubicY(m, ex1, ey1, ex2, ey2);
    if (SMOOTH < 1) {                                           // lottie-web smoothness threshold
      var sm = SMOOTH > 0 ? SMOOTH : 1e-8, th = 0.5 - sm * 0.5;
      m = m < th ? 0 : Math.min(1, (m - th) / sm);
    }
    return m * AMOUNT;
  }

  // ---- fit: natural IN = the 1.1333 s Start sweep, scaled as a whole into min(dur*0.45, it) -----
  var W = (dur > 0) ? Math.min(dur * 0.45, RANGE_S) : RANGE_S;
  var TRACK_PX = TRACK_EM * SIZE;

  // line state at tween progress p (shared by every glyph of the line; pure function of p)
  var cache = [];
  function lineState(li, p) {
    var c = cache[li];
    if (c && c.p === p) return c;
    var sPct = START_FROM + (START_TO - START_FROM) * cubicY(p, bx1, by1, bx2, by2);
    var list = lineSlots[li], tot = 0, a = [], dx = [];
    for (var k = 0; k < list.length; k++) { a[k] = select(list[k].u, sPct); tot += TRACK_PX * a[k]; }
    var run = 0;
    for (var k2 = 0; k2 < list.length; k2++) {
      var ck = TRACK_PX * a[k2];
      dx[k2] = run + SELF_W * ck - F * tot;
      run += ck;
    }
    c = cache[li] = { p: p, a: a, dx: dx };
    return c;
  }

  // ---- two tweens per glyph: opacity and tracking shift, t0 -> t0 + W ----------------------------
  lineSlots.forEach(function (list, li) {
    if (!list) return;
    list.forEach(function (sl, k) {
      if (sl.kind !== "ch") return;
      var st0 = lineState(li, 0);
      var op0 = 1 - (1 - OPAC_FROM) * st0.a[k];
      var x0 = st0.dx[k];
      // values are "from + (to - from) * ease": to = from + 1 unit, ease returns the exact offset,
      // so a glyph whose start and end value coincide (x0 = 0) still follows the curve
      tl.fromTo(sl.el, { opacity: op0 }, {
        opacity: op0 + 1, duration: W, immediateRender: true,
        ease: function (p) {
          var st = lineState(li, p >= 1 ? 1 : (p <= 0 ? 0 : p));
          return (1 - (1 - OPAC_FROM) * st.a[k]) - op0;
        }
      }, t0);
      if (TRACK_PX !== 0) {
        tl.fromTo(sl.el, { x: x0 }, {
          x: x0 + SIZE, duration: W, immediateRender: true,
          ease: function (p) {
            var st = lineState(li, p >= 1 ? 1 : (p <= 0 ? 0 : p));
            return (st.dx[k] - x0) / SIZE;
          }
        }, t0);
      }
    });
  });
  return tl;
}
