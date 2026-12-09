/* Kenyset text preset 16 - "Delay control only, no motion"
 *
 * CONTROL ONLY: this preset animates nothing, by design, and passes nothing on.
 *
 * Rebuilt from the original preset's decoded bytes (nothing executed).
 * A second byte scan of the 6508 B file found no "ADBE Text" property, no lhd3/ldat keyframes and
 * no expression text.
 *
 * After Effects original (AE 2026, saved from a 3840x3840 comp @ 60 fps):
 *   The preset has NO text animator, NO selector, NO keyframe and NO expression.
 *   Its only payload is one effect on the layer's Effect Parade:
 *     "Slider Control" > Slider = 0.08   (static, not keyed; slider UI 0..100, valid -1e6..1e6)
 *   That effect block is byte-identical to the Slider Control inside presets 01, 02, 18 and 31,
 *   which embed the same 0.08.
 *   A Slider Control is an expression control. It renders nothing, so 16 on its own changes no
 *   pixel. It feeds  effect("Slider Control")("Slider") , the delay in seconds per textIndex that
 *   the Expression Selector of the 15 family-B presets (08 09 10 15 17 19 20 22-28 30) reads. In
 *   those files that selector is switched OFF, so as shipped the control changes nothing there either.
 *
 * Rebuild (the cleaner of the two choices): the control is MERGED into the presets that read it.
 *   Every family-B preset defaults o.delay to 0.08 (this Slider value) for its opt-in
 *   o.selector = "expression" / "intersect" modes, so no host ever needs to apply 16 first.
 *   ksfxPlay gives each preset its own copy of o, so a value written here could never reach the
 *   next preset anyway: ks_16 therefore writes nothing. To change the delay, pass o.delay (alias
 *   o.stagger) to the preset itself.
 *   ks_16 schedules no tween and touches no element. The text keeps the normal state the host
 *   renders for the whole of t0 .. t0 + dur. No IN, no OUT: the natural length is 0 s, which meets
 *   the "IN done by min(dur*0.45, natural)" rule. PRESETS["ks16"]["control"] is True: pickers should
 *   skip it (or offer it as "no animation").
 *
 * Interface: ks_16(tl, root, t0, dur, o)
 *   tl = paused GSAP 3 timeline in video seconds (returned untouched), root = .ln > .wd > .ch
 *   (not read), o = {color, accent, size_px, align, ...} (not read, not written).
 *   Optional o: none (the Slider value 0.08 is the default `delay` of the family-B presets).
 *   Seek-safe and deterministic: no timeline entries, no Math.random, no Date, no real time.
 */
function ks_16(tl, root, t0, dur, o) {
  return tl;                                            // nothing animates: AE draws nothing for 16
}
