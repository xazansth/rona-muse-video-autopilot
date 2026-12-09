/* Kenyset text preset 40 - "Random flicker-in by word"
 *
 * Rebuilt from the decoded numbers of
 * the original preset 40. The original preset was only parsed; none of it was executed.
 * Structure family I, shared with 39. A byte compare of the two files (same size, 44 731 B) finds
 * 3 changed bytes before the XMP block, i.e. two values:
 *   byte 6013        Wiggly Selector Mode     cdat f64 0x4018.. = 6 = DIFFERENCE  (39: 3 = intersect)
 *   bytes 6898-6899  Wiggly Selector Based On cdat f64 0x4008.. = 3 = WORDS       (39: 1 = characters)
 * Everything else is equal (plus the XMP save stamps). No byte-identical twin (same_as is empty).
 *
 * After Effects original: AE 2026, saved from a 1920x1080 comp at 30 fps. One text animator.
 *   Property    Opacity, keyframed ON THE ANIMATOR: 0 % at 0 s, then 100 % at 1.033333 s
 *               (31744 ticks / 30720 = frame 31 @ 30 fps). Both keys are linear in and out
 *               (ldat 1/1). Key 2's 16.67 % out influence is never used, because no key follows it.
 *               "Opacity" is the value at FULL selection: a unit's opacity = 100 + (A - 100) * sel.
 *   Selector 1  Range Selector with every value at AE's default: Start 0, End 100, Offset 0, percent,
 *               Based On characters, Mode add, Amount 100, Shape square, Smoothness 100,
 *               Ease 0/0, no randomize. It covers the whole text, so every character is at
 *               sel = 1. Shape, smoothness and ease therefore never show.
 *   Selector 2  Wiggly Selector. Mode DIFFERENCE: the result is |Range - Wiggly| = |1 - w|.
 *               Max Amount +100, Min Amount -100, Based On WORDS, Wiggles/Second 50 (AE default 2),
 *               Correlation 0 % (AE default 50: every word wiggles on its own), Temporal Phase 0,
 *               Spatial Phase 0, Lock Dimensions off (no effect on 1-D Opacity), Random Seed 0.
 *               Nothing on it is keyframed.
 *   No effects, no expressions, no layer transform. The preset holds no pixel values, so nothing
 *   has to be converted to em (o.size_px is not needed).
 *
 * Per word i at layer time tau (seconds since t0):
 *   A(tau)     = clamp(tau / W, 0, 1)                    animator Opacity, linear 0 -> 1
 *   w_i(tau)   = Min + (Max - Min) * (n(x_i, y) + 1) / 2   wiggle, in -1 .. +1
 *                n = 2-D value noise in [-1, 1]: smoothstep-blended seeded lattice values,
 *                    rescaled to the spread of one lattice value and clamped
 *                x_i = slot_i * (1 - Correlation) + SpatialPhase / 360   (slot = word number)
 *                y   = tau_q * WigglesPerSecond + TemporalPhase / 360
 *                tau_q = tau snapped to the 30 fps frame grid of the preset comp (o.noise_fps)
 *   sel_i      = clamp(|Range(=1) - w_i|, -1, 1)         Mode difference
 *              = 1 - max(w_i, 0)                         (w <= 0 gives |1 - w| >= 1, clamped to 1)
 *   opacity_i  = clamp(1 + (A - 1) * sel_i, 0, 1)
 *              = A + (1 - A) * max(w_i, 0)
 * So a word whose wiggle is <= 0 sits exactly on the ramp A. A word whose wiggle is > 0 is lifted
 * from A toward full opacity by its own random amount. At any frame about half the words are on
 * the ramp, the others flash brighter. Every frame (50 wiggles/s sampled at 30 fps = 1.67 noise
 * cells per frame) gives each word a new value. At tau = 0 the ramp is 0, so the words that are on
 * it are invisible. As A climbs to 1 the flashes get smaller, and at tau = W every word is solid
 * and stays solid. (39 is the mirror: opacity = 1 - (1 - A) * max(w, 0), mostly solid with dips.)
 *
 * AE's wiggle noise generator is not documented, so the noise here is a stand-in
 * (spec UNKNOWNS). It is the same generator as ks_39 (so ks_40 with mode "intersect" and
 * based_on "characters" gives ks_39's frames). It is seeded and deterministic: a 32-bit integer
 * hash of (slot, cell, seed) with Math.imul mixing. It never calls Math.random, Date or
 * requestAnimationFrame. So every seek, forwards, backwards or out of order, gives the same frame.
 *
 * Interface: ks_40(tl, root, t0, dur, o). GSAP 3 only. tl = a paused timeline in video seconds.
 * root holds .ln > .wd > .ch spans. o = {color, accent, size_px, align, ...}.
 * Optional o keys (the defaults are the preset's values):
 *   in_s (1.033333)          length of the Opacity 0 -> 100 ramp before fitting
 *   opacity_from (0)         Opacity key 1, in %
 *   wiggles (50)             Wiggles/Second
 *   correlation (0)          in %. 100 = all words flicker together
 *   max_amount (100), min_amount (-100)
 *                            wiggle range in %. min_amount 0 makes every word flash (none sits on
 *                            the ramp); max_amount 0 removes the flicker (a plain fade)
 *   temporal_phase (0), spatial_phase (0)
 *                            in degrees. 360 = one noise cell
 *   seed (0)                 Random Seed. Another seed gives another flicker pattern
 *   mode ("difference" | "intersect" | "add" | "subtract" | "min" | "max")
 *                            how the wiggle combines with the Range Selector. Only difference is
 *                            from the data; the others are AE's mode names with their usual maths
 *   range_amount (100)       the Range Selector's Amount
 *   based_on ("words" | "characters" | "characters_excluding_spaces" | "lines")
 *                            the wiggle unit
 *   noise_fps (30)           frame grid the noise is held on (the preset comp's rate). 0 means
 *                            continuous: a 60 fps render then flickers at 60 Hz
 *   overdrive (false)        NOT the default reading of AE: true drops the -1..1 clamp of the
 *                            combined selection, so |1 - w| up to 2 pushes a word BELOW the ramp
 *                            (opacity = clamp(A + (1 - A) * w, 0, 1)); see spec UNKNOWNS 1
 *   out (false)              NOT in the preset. true plays the same flicker in reverse, with
 *                            Opacity 100 -> 0, ending exactly at t0 + dur
 * color sets root's text colour when given. accent, size_px and align are host styling; nothing
 * here uses them (the preset has no sizes or colours).
 * Timing: the ramp W = min(dur * 0.45, 1.033333 s). The noise keeps its real-time rate when W is
 * compressed. All words start together at t0: there is no stagger (Offset is a static 0).
 * Seek-safe: every value is a pure function of timeline time, computed in a per-tween custom ease.
 * There is no onUpdate, no CSS transition and no real-time clock.
 * Before t0, and at exactly t0, the text is hidden. AE's frame 0 already shows the words whose
 * wiggle is > 0 (at w x 100 %), so the flicker starts one frame later here (spec UNKNOWNS).
 */
function ks_40(tl, root, t0, dur, o) {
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
  var IN_S = Math.max(0.001, num(o.in_s, 31744 / 30720));     // Opacity key 2: frame 31 @ 30 fps
  var OP_FROM = clamp(num(o.opacity_from, 0), 0, 100) / 100;  // Opacity key 1 (0 %)
  var WPS = Math.max(0, num(o.wiggles, 50));                  // Wiggles/Second 50
  var CORR = clamp(num(o.correlation, 0), 0, 100) / 100;      // Correlation 0 %
  var MAX_A = clamp(num(o.max_amount, 100), -100, 100) / 100; // Max Amount +100 %
  var MIN_A = clamp(num(o.min_amount, -100), -100, 100) / 100; // Min Amount -100 %
  var T_PHASE = num(o.temporal_phase, 0) / 360;               // Temporal Phase 0 deg
  var S_PHASE = num(o.spatial_phase, 0) / 360;                // Spatial Phase 0 deg
  var SEED = Math.round(num(o.seed, 0)) | 0;                  // Random Seed 0
  var MODE = String(o.mode || "difference");                  // Wiggly Mode difference (byte 6013)
  var RANGE = clamp(num(o.range_amount, 100), -100, 100) / 100; // untouched Range Selector
  var NOISE_FPS = Math.max(0, num(o.noise_fps, 30));          // the preset comp's frame rate
  var BASED_ON = o.based_on || "words";                       // Wiggly Based On words (byte 6898)
  var OVERDRIVE = o.overdrive === true;
  var OUT = o.out === true;

  if (typeof o.color === "string" && o.color) gsap.set(root, { color: o.color });

  // ---- units ------------------------------------------------------------------------------------
  // Words: every non-blank .wd; its targets are its non-blank .ch spans (all share one value).
  // A word without .ch spans changes as one element. A line without .wd spans is split into words
  // at the whitespace .ch spans.
  var arr = function (q) { return Array.prototype.slice.call(q); };
  var blank = function (el) { return /^\s*$/.test(el.textContent || ""); };
  var lines = arr(root.querySelectorAll(".ln"));
  if (!lines.length) lines = [root];
  var words = [];                                             // {els: [...], li: line index}
  lines.forEach(function (ln, li) {
    var wds = arr(ln.querySelectorAll(".wd"));
    if (wds.length) {
      wds.forEach(function (w) {
        if (blank(w)) return;
        var chs = arr(w.querySelectorAll(".ch")).filter(function (c) { return !blank(c); });
        words.push({ els: chs.length ? chs : [w], li: li });
      });
      return;
    }
    var chs = arr(ln.querySelectorAll(".ch"));
    if (!chs.length) { if (!blank(ln)) words.push({ els: [ln], li: li }); return; }
    var cur = null;
    chs.forEach(function (c) {
      if (blank(c)) { cur = null; return; }
      if (!cur) { cur = { els: [], li: li }; words.push(cur); }
      cur.els.push(c);
    });
  });
  if (!words.length) return tl;

  // Each unit gets its targets and its slot (the wiggle's spatial index). Words (the preset):
  // slot = word number over the whole text, line after line. With "characters", a space or line
  // break between two words takes one slot, as in AE's character count.
  var units = [];
  if (BASED_ON === "lines") {
    var byLine = {}, nl = 0;
    words.forEach(function (w) {
      if (!byLine[w.li]) { byLine[w.li] = { els: [], i: nl++ }; units.push(byLine[w.li]); }
      byLine[w.li].els = byLine[w.li].els.concat(w.els);
    });
  } else if (BASED_ON === "characters" || BASED_ON === "characters_excluding_spaces") {
    var withSpaces = BASED_ON !== "characters_excluding_spaces";
    var slot = 0;
    words.forEach(function (w, wi) {
      if (withSpaces && wi > 0) slot++;                       // the space / break before it
      w.els.forEach(function (el) {
        var len = Math.max(1, (el.textContent || "").replace(/\s+/g, "").length); // unsplit word
        units.push({ els: [el], i: slot });
        slot += len;
      });
    });
  } else {                                                    // words (the preset)
    words.forEach(function (w, j) { units.push({ els: w.els, i: j }); });
  }

  // ---- Wiggly Selector: seeded 2-D value noise (space = slot, time = noise cells) ---------------
  function h01(a, b) {                                        // 32-bit integer mix -> [0, 1)
    var x = Math.imul(a | 0, 0x9E3779B1) ^ Math.imul((b | 0) + 0x632BE5AB, 0x85EBCA77) ^
            Math.imul(SEED + 0x165667B1, 0xC2B2AE3D);
    x ^= x >>> 16; x = Math.imul(x, 0x85EBCA6B);
    x ^= x >>> 13; x = Math.imul(x, 0xC2B2AE35);
    x ^= x >>> 16;
    return (x >>> 0) / 4294967296;
  }
  function lat(ix, iy) { return 2 * h01(ix, iy) - 1; }        // lattice value in [-1, 1)
  function noise2(x, y) {
    var ix = Math.floor(x), iy = Math.floor(y), fx = x - ix, fy = y - iy;
    var sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
    var a = lat(ix, iy), b = (sx > 0) ? lat(ix + 1, iy) : 0;
    var c = (sy > 0) ? lat(ix, iy + 1) : 0, d = (sx > 0 && sy > 0) ? lat(ix + 1, iy + 1) : 0;
    var top = a + (b - a) * sx, bot = c + (d - c) * sx;
    // Rescale to the spread of a single lattice value. Without this, the 50 / 30 = 1.67
    // cells-per-frame sampling would make the whole line dim and brighten in a 10 Hz beat.
    var k = Math.sqrt(((1 - sx) * (1 - sx) + sx * sx) * ((1 - sy) * (1 - sy) + sy * sy));
    return clamp((top + (bot - top) * sy) / k, -1, 1);
  }
  function wiggle(u, tau) {                                   // -1 .. 1 (Min .. Max Amount)
    var tq = NOISE_FPS > 0 ? Math.floor(tau * NOISE_FPS + 1e-3) / NOISE_FPS : tau;
    var n = noise2(u.i * (1 - CORR) + S_PHASE, tq * WPS + T_PHASE);
    return MIN_A + (MAX_A - MIN_A) * (n + 1) / 2;
  }
  function combine(prev, cur) {                               // selector Mode (data: difference)
    switch (MODE) {
      case "add": return prev + cur;
      case "subtract": return prev - cur;
      case "intersect": return prev * cur;
      case "min": return Math.min(prev, cur);
      case "max": return Math.max(prev, cur);
      default: return Math.abs(prev - cur);                   // difference
    }
  }
  function opacityAt(u, tau, a) {                             // a = animator Opacity 0..1 now
    var s = combine(RANGE, wiggle(u, tau));
    if (!OVERDRIVE) s = clamp(s, -1, 1);                      // selection is -100..100 %
    return clamp(1 + (a - 1) * s, 0, 1);                      // = a + (1 - a) * max(w, 0) here
  }

  // ---- fit the IN into min(dur * 0.45, natural length) -----------------------------------------
  var W = (dur > 0) ? Math.min(dur * 0.45, IN_S) : IN_S;
  W = Math.max(W, 1e-3);

  // ---- tweens: one per unit, value = opacity itself (fromTo 0 -> 1, ease returns the opacity) --
  units.forEach(function (u) {
    var easeIn = function (q) {
      if (q <= 0) return 0;                                   // hidden before / at t0
      if (q >= 1) return 1;                                   // A = 100 %: solid for good
      return opacityAt(u, q * W, OP_FROM + (1 - OP_FROM) * q);
    };
    tl.fromTo(u.els, { opacity: 0 }, { opacity: 1, duration: W, ease: easeIn,
      immediateRender: true }, t0);
  });

  // NOT AE: optional OUT = the same flicker with Opacity 100 -> 0 over the last W seconds. It is
  // added after every IN tween, so a backward seek lets the IN win. With W <= 0.45 dur the IN and
  // the OUT never overlap.
  if (OUT && dur > 0) {
    var at = t0 + dur - W;
    units.forEach(function (u) {
      var easeOut = function (q) {
        if (q <= 0) return 1;
        if (q >= 1) return 0;                                 // gone exactly at t0 + dur
        return opacityAt(u, (dur - W) + q * W, 1 - (1 - OP_FROM) * q);
      };
      tl.fromTo(u.els, { opacity: 0 }, { opacity: 1, duration: W, ease: easeOut,
        immediateRender: false }, at);
    });
  }
  return tl;
}
