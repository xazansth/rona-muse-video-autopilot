/* Kenyset text preset 35 - "Shuffled blur shrink-in by letter"
 *
 * Rebuilt from the original preset's decoded numbers
 * (only parsed; nothing in the original preset was executed).
 * Structure family G, together with 36 and 37. A byte diff 35 <-> 36 (both 41 677 B) finds ONE
 * change inside the RIFX body: the Range Selector "Based On" cdat at byte 3312 (35: 1.0 =
 * characters, 36: 3.0 = words; 37: 4.0 = lines). The rest of the differences are XMP save times.
 * The creator saved 36 (00:52:55), then 35 (00:53:39), then 37 (00:54:10) on 2026-04-20.
 *
 * After Effects original (AE 2026, saved from a 1920x1080 comp @ 30 fps), ONE text animator, no
 * expression, no effect:
 *   properties = the state AT FULL selection:
 *     Scale (150, 150, 150) % (z ignored: flat glyphs), Opacity 0 %, Blur (59, 59)
 *   Range Selector 1: Start 0, End 100, Offset -100 -> 100 LINEAR over 0.666667 s (20 frames @ 30),
 *     Units percent, Based On characters (spaces count), Mode add, Amount 100 %,
 *     Shape ramp up, Ease High 0, Ease Low 50, Randomize Order ON, Random Seed 1.
 *   (The second offset key carries an out-influence of 16.7 % but is linear and the last key, so it
 *   changes nothing.)
 *
 * Selector maths (lottie-web's reading of AE, sampled at each unit's centre):
 *   N = textTotal (character slots, spaces included); r = the unit's place in the sweep (1-based,
 *   shuffled by Randomize Order); x = (r - 0.5) / N
 *   offset(t) = -100 + 200 * t / 0.6667          (linear)
 *   ramp      = clamp(x - offset / 100, 0, 1)    (ramp up: 1 past End, 0 before Start)
 *   a         = B(ramp), B = cubic-bezier(0.5, 0, 1, 1)   (Ease Low 50 -> x1 = 0.5; Ease High 0)
 *   So each unit is released during its own window of 0.3333 s that starts at x * 0.3333 s, and its
 *   visible progress over that window is P(q) = 1 - B(1 - q) = cubic-bezier(0, 0, 0.5, 1)(q):
 *   a fast start and a soft landing (nearest named ease: power1.out / sine.out, max error 0.03).
 * Per unit (AE value = normal + (animator - normal) * a):
 *   scale   = 1 + 0.5 * a          (150 % -> 100 %)
 *   opacity = 1 - a
 *   blur    = 0.10371 em * a       (AE Blur 59 x 0.3 = CSS sigma 17.7 AE px; lottie-web factor)
 *   AE px -> em: the 1920-wide comp fitted to a 1080-wide 1080x1920 frame (x 1080/1920) / 96 px
 *   reference text size = 1 em per 170.67 AE px.
 *
 * Randomize Order: AE's shuffle generator is not documented. Like 24 / 28, the rebuild ranks the
 * slots by a seeded 32-bit integer hash of (slot, seed) (Math.imul mixing, no Math.random), so
 * every render and every seek gives the same order. Seed 1 is the preset value.
 *
 * Interface: ks_35(tl, root, t0, dur, o)  - GSAP 3 only; tl = paused timeline in video seconds;
 * root holds .ln > .wd > .ch spans; o = {color, accent, size_px, align, ...}.
 * Optional o: based_on ("characters" | "characters_excluding_spaces" | "words" | "lines"),
 * randomize (true), seed (1), range_s (0.666667), ease_high (0), ease_low (50),
 * scale_from (1.5), opacity_from (0), blur_em (0.10371), origin ("50% 80%").
 * IN fits min(dur * 0.45, 0.6667 s) by scaling the whole sweep. No OUT part in this preset: the
 * text holds its rest state until t0 + dur.
 * Seek-safe: every value is a pure function of timeline time, computed in a per-tween custom ease
 * function (no onUpdate, no Math.random, no Date, no requestAnimationFrame, no CSS transitions).
 */
function ks_35(tl, root, t0, dur, o) {
  o = o || {};
  var num = function (v, d) { v = +v; return (v === v && v !== Infinity && v !== -Infinity) ? v : d; };
  if (!root || !tl) return tl;
  t0 = num(t0, 0);
  dur = num(dur, 0);

  // ---- decoded preset values (overridable) ------------------------------------------------------
  var AE_PX_PER_EM = 1920 / 1080 * 96;                  // 170.67 AE px = 1 em of o.size_px
  var SIZE = num(o.size_px, 0);
  if (!(SIZE > 0)) {
    try { SIZE = parseFloat(getComputedStyle(root).fontSize); } catch (e) { SIZE = 0; }
    if (!(SIZE > 0)) SIZE = 96;
  }
  var RANGE_S = Math.max(0.001, num(o.range_s, 0.666667)); // offset key 2 (20 frames @ 30 fps)
  var EASE_HIGH = Math.max(-100, Math.min(100, num(o.ease_high, 0)));  // "Ease High" 0
  var EASE_LOW = Math.max(-100, Math.min(100, num(o.ease_low, 50)));   // "Ease Low" 50
  var RANDOMIZE = o.randomize !== false;                // "Randomize Order" = on
  var SEED = Math.round(num(o.seed, 1));                // "Random Seed" = 1
  var SCALE_FROM = num(o.scale_from, 1.5);              // Scale 150 % (x = y)
  var OPAC_FROM = Math.max(0, Math.min(1, num(o.opacity_from, 0)));    // Opacity 0 %
  var BLUR_EM = Math.max(0, num(o.blur_em, 59 * 0.3 / AE_PX_PER_EM));  // Blur 59 -> 0.10371 em
  var ORIGIN = o.origin || "50% 80%";                   // AE per-character anchor ~ baseline centre
  var BASED = o.based_on || "characters";               // "Based On" = Characters (spaces count)

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- units + AE textIndex slots --------------------------------------------------------------
  var lines = root.querySelectorAll(".ln");
  if (!lines.length) lines = [root];
  var units = [], idx = 0;
  if (BASED === "lines") {
    for (var l = 0; l < lines.length; l++) units.push({ el: lines[l], i: ++idx });
  } else if (BASED === "words") {
    for (var lw = 0; lw < lines.length; lw++) {
      var ws = lines[lw].querySelectorAll(".wd");
      if (!ws.length) { units.push({ el: lines[lw], i: ++idx }); continue; }
      for (var w = 0; w < ws.length; w++) units.push({ el: ws[w], i: ++idx });
    }
  } else {
    var COUNT_SPACES = BASED !== "characters_excluding_spaces";
    var started = false, slotOpen = false;              // slotOpen: the last slot was a space
    var space = function () { if (COUNT_SPACES && started && !slotOpen) { idx++; slotOpen = true; } };
    for (var li = 0; li < lines.length; li++) {
      var words = lines[li].querySelectorAll(".wd");
      if (!words.length) words = [lines[li]];
      for (var wi = 0; wi < words.length; wi++) {
        space();                                         // implied space between words / lines
        var chs = words[wi].querySelectorAll(".ch");
        if (!chs.length) {                               // no .ch split: the word is one unit
          units.push({ el: words[wi], i: ++idx });
          started = true; slotOpen = false;
          continue;
        }
        for (var ci = 0; ci < chs.length; ci++) {
          if (/^\s*$/.test(chs[ci].textContent || "")) { space(); continue; } // explicit space span
          units.push({ el: chs[ci], i: ++idx });
          started = true; slotOpen = false;
        }
      }
    }
  }
  if (!units.length) return tl;
  var N = Math.max(idx, units[units.length - 1].i);     // textTotal the range selector divides by

  // ---- Randomize Order: seeded permutation of the slots (deterministic, same hash as 24 / 28) ---
  function hash01(j) {                                   // 32-bit integer mix (murmur3 fmix32)
    var x = Math.imul(j | 0, 0x9E3779B1) ^ Math.imul((SEED | 0) + 0x632BE5AB, 0x85EBCA77);
    x ^= x >>> 16; x = Math.imul(x, 0x85EBCA6B);
    x ^= x >>> 13; x = Math.imul(x, 0xC2B2AE35);
    x ^= x >>> 16;
    return (x >>> 0) / 4294967296;
  }
  var rankOf = [];
  if (RANDOMIZE) {
    var order = [];
    for (var j = 1; j <= N; j++) order.push({ j: j, h: hash01(j) });
    order.sort(function (a, b) { return (a.h - b.h) || (a.j - b.j); });
    for (var q = 0; q < order.length; q++) rankOf[order[q].j] = q + 1;
  }

  // ---- fit: natural IN = the 0.6667 s offset sweep, scaled as a whole into min(dur*0.45, it) -----
  var W = (dur > 0) ? Math.min(dur * 0.45, RANGE_S) : RANGE_S;
  var SWEEP = W;                                         // seconds for offset -100 -> 100
  var WIN = SWEEP / 2;                                   // one unit's window (ramp width 100 %)

  // ---- Ease High / Ease Low -> bezier on the ramp (lottie-web mapping) ---------------------------
  // low 50 / high 0 -> B = cubic-bezier(0.5, 0, 1, 1); seen as reveal over time: (0, 0, 0.5, 1)
  var bx1 = EASE_LOW > 0 ? EASE_LOW / 100 : 0, by1 = EASE_LOW > 0 ? 0 : -EASE_LOW / 100;
  var bx2 = EASE_HIGH > 0 ? 1 - EASE_HIGH / 100 : 1, by2 = EASE_HIGH > 0 ? 1 : 1 + EASE_HIGH / 100;
  function bezier(x) {                                   // cubic-bezier y(x), Newton + bisection
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    var lo = 0, hi = 1, s = x;
    for (var it = 0; it < 40; it++) {
      var bx = 3 * (1 - s) * (1 - s) * s * bx1 + 3 * (1 - s) * s * s * bx2 + s * s * s - x;
      if (Math.abs(bx) < 1e-7) break;
      if (bx > 0) hi = s; else lo = s;
      var d = 3 * (1 - s) * (1 - s) * bx1 + 6 * (1 - s) * s * (bx2 - bx1) + 3 * s * s * (1 - bx2);
      var n = (d > 1e-6) ? s - bx / d : (lo + hi) / 2;
      s = (n > lo && n < hi) ? n : (lo + hi) / 2;
    }
    return 3 * (1 - s) * (1 - s) * s * by1 + 3 * (1 - s) * s * s * by2 + s * s * s;
  }

  // ---- one tween per unit, from t0 to the moment the ramp has fully passed it ------------------
  var blurPx = BLUR_EM * SIZE;
  units.forEach(function (un) {
    var r = RANDOMIZE ? rankOf[un.i] : un.i;             // place along the sweep (1-based)
    var x = (r - 0.5) / N;                               // unit centre, 0..1 of the text
    var start = x * WIN;                                 // ramp top (100 % selected) leaves it
    var end = Math.max(start + WIN, 1e-3);               // ramp foot (0 %) has passed it
    var ease = function (p) {                            // p = (t - t0) / end -> 1 - selection
      if (p >= 1) return 1;
      var t = p * end;
      var off = -1 + 2 * (t / SWEEP);                    // offset / 100, linear
      var ramp = x - off;
      return 1 - bezier(ramp < 0 ? 0 : (ramp > 1 ? 1 : ramp));
    };
    var from = { scale: SCALE_FROM, opacity: OPAC_FROM, transformOrigin: ORIGIN };
    var to = { scale: 1, opacity: 1, transformOrigin: ORIGIN, duration: end, ease: ease,
      immediateRender: true };
    if (blurPx > 0) { from.filter = "blur(" + blurPx.toFixed(3) + "px)"; to.filter = "blur(0px)"; }
    tl.fromTo(un.el, from, to, t0);
    if (blurPx > 0) tl.set(un.el, { filter: "none" }, t0 + end);   // drop the filter layer at rest
  });
  return tl;
}
