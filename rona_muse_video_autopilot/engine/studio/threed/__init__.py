# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""3D shorts: script -> AI voice (exact word times) -> 3D scenes (three.js, studio/threed/engine.js) -> captions + sound -> mp4.

  python -m studio.threed render <project_dir>      builds <project_dir>/hf from scene.json (+ voice) and renders out/short.mp4
  python -m studio.threed check <project_dir>       framing check, no render: each shot's subject OFF / HEAD CUT / SIDE CUT / tiny / BLOCKED
  python -m studio.threed preview <project_dir> [4.2,@word,...]   real frames in ~20-40 s (default: middle of every shot) -> out/preview.jpg
  render: headless Chrome x2 capture + encode their share of the frames (capture.js, fast GPU, NVENC / AMF / Quick Sync) + ffmpeg
          joins and mixes the sound (~2-2.5 min for 20 s with motion blur + depth of field);
          THREED_ENGINE=hf = the HyperFrames renderer (also the automatic fallback, ~8 min)

<project_dir>/scene.json:
{
 "duration": 15, "voice": {"text": "...", "voice": "en-US-AndrewNeural", "rate": "+6%"} | {"file": "voice.mp3"}, "end_pad": .25 (cut .25 s after the last word),
           (the member's voice: {"text": "...", "voice": "clone:<id>" | "voicebox:<id>", "speed": 1.0, "max_pause": .35, "language": "en"}
            = their cloned voice via studio.voices.shorts_voice - no edge-tts rate: "speed" / an explicit "rate" sets its pace;
            {"audio": "projects/<request>/audio/own_voice.m4a", "words": "voice_words.json", "text": optional spelling,
            "trim": true} = their own uploaded recording, transcribed once; edge-tts stays the default)
 "world": {"sky": "env/sky.hdr" | "#8fd8f2", "ground": {"texture": "env/ground.jpg", "repeat": 60} | {"color": "#74cbea"},
           "strips": [{"texture": "env/track.jpg", "from": [0, 20], "to": [0, -60], "width": 4}], "grid": 0.5, "fog": {...},
           "sun": 2.4, "sunDir": [6, 12, 7], "exposure": 1.0},
 "actors": [{"id": "man", "model": "human", "height": 1.8, "tint": "#e0a882", "x": 0, "z": 0, "face": 0, "show": 0, "hide": 99,
             "y": 0 (height of its feet: a prop on a table, a hanging car), "rot": [rx, ry, rz] (degrees, YXZ: props only)}],
             ("hideParts": ["Sword", "material"] drops a downloaded model's own sword / shield... by mesh or material name)
 "acts":   [{"actor": "man", "t": 0, "clip": "Sprint_Loop", "to": [0, -30], "dur": 4}],   (t / dur in scene seconds, or "@word";
             "to": [x, y, z] / "path" / "rot" / "turns" / "scale" / "freeze": see ROUND 3 TOOLS)
 "cams":   [{"t": 0, "pos": [2, 1.4, 6] | {"actor": "man", "offset": [1, 1.4, 4]}, "look": {"actor": "man", "y": 1}, "fov": 40,
             "cut": true, "orbit": {"radius": 8, "height": 3, "speed": .4}, "shake": {"amp": .08, "dur": .4}},
            {"t": "@word", "shot": "two" | "ots" | "close" | "medium" | "full" | "wide", "a": id, "b": id, ...}],   (framing by maths: see shots())
 "fx":     [{"type": "outline" | "text3d" | "box" | "ring" | "slowmo", "t": .., "until": .., ...}],
 "sfx":    [{"t": 2.0, "kind": "impact" | "file": "impact-1.wav", "vol": .8}],   (extra / manual sounds)
 "sound":  {"auto": true, "style": "soundreap/sound_map.json"}   auto: whoosh on cuts, punch / body fall / footsteps / blade on
           the acts, explosion on flashes, impact on titles + shakes, riser into slow-motion. style: match a competitor's density
}
MOTION BLUR (on by default): every frame measures how far the picture moves during the shutter (camera turn / travel, actors,
  projectiles); fast frames are drawn as 2-12 averaged sub-frames, still ones once. Captions stay sharp. Off: "motionBlur": false
  (or env THREED_BLUR=0 for a quick test render); tune: "motionBlur": {"shutter": .5, "px": 8, "max": 12, "whipMax": 40, "min": 10}.
WHIP PAN between two setups instead of a hard cut: put "whip" on the NEW setup's key (it lands on its word):
  {"t": "@horse", "shot": "full", "a": "horse", "whip": "left" | "right" | "up" | "down", "dur": .22, "angle": 80}
  the old view swings away over dur/2, the new one swings in from the other side over dur/2 (blurred, up to 40 sub-frames);
  the auto sound puts a whoosh on it (unless RONA_NO_AUTO_SFX). Use 2+ whips per short, never 3 hard cuts in a row.
GRID STUDIO world (the Nolas "infinite studio" for abstract tests: X vs Y, bullet vs Z, crowds):
  "world": {"preset": "studio"}   a seamless cyan cyclorama (floor -> curved cove -> wall all round) with white 1 m grid lines,
  soft studio light + a room environment (metal props reflect), no sky / ground / HDRI needed. Options: "color": "#1fa3dc",
  "deep": "#14609f" (the wall darkens to it with height), "lines": "#ffffff", "lineAlpha": .7, "cell": 1 (m), "radius": 22
  (floor radius; keep the action inside it), "cove": 6, "glow": .18 (self-lit backdrop), "sun": 1.5, "hemi": .7, "envIntensity": .4.
ANIMALS (library/3d/animals) are made matte with less sky reflection and a slightly deeper colour, so they keep their colour
  under any world (they washed out pale before); "natural": false on the actor = the raw model. "tint" still works on top.
PROJECTILES + BULLET CAM:
  {"type": "projectile", "id": "bullet", "shape": "bullet" | "arrow" | (ball), "obj": "<prop actor id>" (a rock / spear flies instead),
   "t": "@fired", "until": "@axe" (= the hit), "from": [x, y, z] | "<actor id>" | {"actor": id, "y": 1.4, "offset": [x, y, z]}, "to": (same),
   "arc": 1.0 (m, thrown things), "spin": 1.5 (turns / s), "stay": 1.0 (s it stays stuck in the target), "radius": .03, "length": .8,
   "dock": {"to": id, "bone": "spine_03", "offset": [0, 0, .16], "rot": [..]} (after arriving it rides that bone until the prop's
   "hide": an amulet set into a chest), "settle": true (the spin slows to 0 over the last 30 % of the flight)}
  "bullet" = a copper-jacketed round (ogive nose, cannelure, boat-tail base) that reflects its surroundings in any world.
  {"t": "@fired", "shot": "follow", "a": "bullet"}   rides behind / beside it (options "back": .55, "side": .4, "up": .12, "stop": 1.5 =
  the camera brakes 1.5 m before the target while the projectile flies on into it, "ahead": 3, "frame": 1 = how far left of centre);
  the last ~45 % of the flight + 0.2 s after the hit play in slow motion (0.3x; "slow": .2 | false on the camera key).
CONTACT PARTICLES (scene time: slow-mo slows them; the auto sound adds metal / impact / thud):
  {"type": "sparks", "t": "@axe", "at": {"actor": "axe", "y": 1.0} | [x, y, z], "dir": [0, .3, 1], "count": 110, "color": "#ffc23a", "speed": 1}
  {"type": "debris", "t": "@axe", "at": ..., "dir": [0, .5, 1], "count": 22, "size": 1, "color": "#7a6a58"}   chunks that bounce + settle (3 s)
  {"type": "dust", "t": "@lands", "at": [x, 0, z], "spread": 1.2, "life": 1.8, "color": "#cdb89a"}   a ring of ground dust
IN-WORLD GRAPHICS (use these instead of big floating text3d titles; points = [x, y, z] | "<actor>" | {"actor", "y", "offset"};
  each pops in on "t", lasts to "until" / "dur" (default 2.5 s), keeps a minimum size on the 9:16 frame, labels slide inside the
  frame; the auto sound adds a soft tick / laser / swoosh / pop; "colors": [{"t": "@word", "color": "#ff3b3b"}] changes colour):
  {"type": "line", "from": .., "to": .., "color": "#ff2e63", "width": .03, "grow": .3, "over": false}   laser / trajectory beam
  {"type": "arrow", "from": .., "to": .., "color": "#39ff7a", "colors": [...], "width": .08}   3D arrow (drawn over the scene)
  {"type": "bracket", "actor": "man", "label": "180lb"} (its height, beside it) | {"a": .., "b": .., "label": "3%"}   measuring
     bracket with end ticks, label over its top / middle ("size": .07 = label height share of the frame, "labelColor")
  {"type": "meter", "at": "bull" | [x, 0, z], "from": 0, "to": 38086, "format": "{n} ft", "dec": 0, "height": 2.5, "fill": 1.5,
     "max": 50000, "color": "#ffd23f"}   a glass bar filling up while the number counts (beside the actor, in the frame column
     that overlaps the fewest actors - never over a big animal's head)
  {"type": "xray", "actor": "bull", "color": "#39ff7a", "opacity": .35}   the actor (+ what it wears) turns see-through glowing
  {"type": "icon", "icon": "⚡" | "💥" | "❌" | "!?", "at": "man" (over its head) | [x, y, z], "size": .1, "color": .., "bob": true}
CROWDS ("1 vs 100", escalation 1 > 10 > 100): on an actor, "crowd": {"n": 100, "spread": [12, 9], "vary": true, "layout": "grid" |
  "line" (a rank with the actor in the middle; "axis": "z" turns it) | "ring", "faceIn": true (ring), "phases": 6, "stagger": .5, "seed": 1}   n = total people incl. the actor itself; the
  copies stand around it (spread = [width, depth] m, ring = diameter) and play ITS acts (moves too); vary = height / shade /
  animation phase + speed differences. "leader": false = only the copies show (a ring of men around a bull standing where
  the actor stands); "converge": {"t": "@pile", "dur": 1.5, "to": .35} = the copies close in to 35 % of their spread;
  "pile": {"t": "@pile", "dur": 1.6, "on": "<target actor>", "radius": 1.5} = a HEAP on the target: three layers (pushing /
  punching at the bottom, crouching / hooking in the middle, bodies lying across the top) that reads as a mound from the side
  and from above (use it instead of "converge" for "pile on"); "gap": 70, "gapDir": 45 = leave 70 degrees open toward that yaw
  (degrees, 0 = +z) so a side camera still sees the target inside. The copies are split into "phases" groups that share one animation each (100 people ~ 6
  animations: a 100-man shot renders at ~0.3 s / frame). Copies near the lens are hidden. Copies wear the actor's outfit + hair
  (hair follows each copy's head) and hold copies of its attached props. check reports "crowd <id>: N in frame", "lens inside
  crowd" and "[subject] BLOCKED by crowd <id>"; follow shots report the projectile's place on the frame.
CAPTIONS: "captions": {"style": "nolas"} (default: 1-2 words, Nunito Black rounded, y 1340) | "zack" (2-4 words, Montserrat
  ExtraBold, smaller, y 1440) | "classic" (old Arial Black, y 1180) | "subtitle" (stunt explainers: up to 5 words, Inter 600,
  54 px, y 1400, thin outline + soft shadow, hard swaps, punctuation kept) | "story" (what-if / lore shorts: 3 words, Open Sans
  700, 66 px, y 1440, sentence starts in lower case, names kept whole + capitalised, "?" / "!" kept); overrides "y", "size",
  "words", "chars", "stroke", "color", "upper", "font" (a file in library/fonts), "weight", "shadow": "hard" | "soft" | "none",
  "anim": "pop" | "cut", "punct": "strip" | "keep" | "q", "lower": "first" | "all", "names": "whole" (a NAME = capitalised
  where it is not a sentence start, or two capitalised words in a row), "phrase": true (break before and / but / or / that /
  so ... once a caption has 2 words). "captions": false = none. The LESSONS2 "simpli" one-word look = {"style": "subtitle",
  "words": 1, "y": 1260, "size": 64}.
DAMAGE THAT STAYS (decals on the hit actor's surface, moving with it; from "t" on, or until "until"):
  {"type": "hole" | "dent" | "crack" | "scorch", "on": "barrel", "t": "@hits", "at": point (default its middle), "from": point
   (direction of the hit, default the camera at that moment), "size": .13, "exit": true (the far side)}
  automatic on a projectile that hits an actor: bullets leave a "hole" (+ "through": true = exit hole), "impact": "dent" |
  "crack" | "scorch" | false on the projectile chooses / switches it off.
DEPTH OF FIELD (on by default): each shot focuses on its subject (the actor(s) its camera looks at; a follow cam on the
  projectile); a camera key with "focus": "<actor>" | [x, y, z] racks focus there over "rack": .4 s (also used to pull focus
  inside one shot: a key with the same pos / look + "focus"). Titles, labels, arrows, brackets stay sharp (overlay pass).
  "dof": false = everything sharp; "dof": {"aperture": .002, "maxblur": .0065} (stronger: .004 / .009), {"actor": id} fixed subject.
FLY-THROUGH (FPV / drone flight, Zack's continuous camera): {"t": "@word", "shot": "fly", "path": [[x, y, z], "<actor>",
  {"actor": id, "y": 1, "offset": [..]}, ...], "look": "ahead" (default: along the path) | "<actor>" | [x, y, z], "dur": 2.5
  (default: until the next key), "fov": 60-80, "ease": "inout" | "linear"}   a smooth curve through the points (actors where they
  stand), motion blur + a whoosh automatic; pass close to an actor and it is hidden as the lens goes through it.
PUSH-THROUGH transition: "push": true on the NEW key (+ "into": "<actor>" | point = what the old view dives into, default its
  look point; "dur": .55; "back": 2.5) - the old camera accelerates into the surface, the picture dips dark, the new setup
  lands with a fast dolly-in; whoosh automatic.
REWIND beat ("most people think... but"): a camera key {"t": "@But", "rewind": 2.0, "dur": .6} - at "But" the whole picture
  (actors, camera, effects) plays BACKWARDS over .6 s to where the story stood 2.0 s earlier, with a VHS look (tracking band,
  colour split, scanlines, "◀◀" badge) + whoosh / tape glitch. Everything written in those 2.0 s before "But" is the MYTH
  and disappears after the rewind; write the REALITY with new acts / camera keys / effects on the words after the rewind
  (they start from the rewound state: the same actors, where they stood). Words inside the .6 s land at its end. Give the key
  a "shot" / "pos" to cut to a new setup right after the rewind. One rewind per short; the voice and captions run on.
BRIGHT MATERIALS: white / pale-gold albedo is capped ("world": {"albedoCap": .5}) and lit highlights roll off softly per
  material ("world": {"highlight": .42} = the knee, 0 = off), so white armour keeps its shading; "natural": false on an actor = raw.
ANY HUMANOID RIG: "retarget": true + "boneMap": {"Joint_00": "pelvis", "Joint_1_3_06": "upperarm_l", ...} maps generic joint
  names to our skeleton (pelvis, spine_01/03, neck_01, head, upperarm/lowerarm/hand_l|r, thigh/calf/foot_l|r), then our 86
  animations play on it - e.g. the rigged gorilla sf:3ff3d131f5264dd295ba2fecc18e8418 (map in projects/3d_show_crowd/scene.json).
CROWD vs LENS: a crowd copy within 1.5 m in front of the camera lifts the camera over the heads; check FAILS such shots
  ("LENS BLOCKED") - move the camera out of the crowd.
RENDER SPEED: each worker captures a contiguous share and encodes it while capturing (a card encoder if any), the segments are
  joined without re-encoding. Round 5: motion-blur sub-frames draw only the 3D scene (DOF / outline / overlay / grade run once
  on their average: ~half the GPU time of a blurred frame); the sound is mixed + mastered WHILE the Chromes capture (the end
  only muxes, 4-7 s); CDN scripts come from a disk cache (%TEMP%/threed-cdn-cache, THREED_CDN_CACHE=0 = off), the page's
  <audio> clips are not loaded in the capture Chromes, Chrome is ended 2 s after the last frame (a graceful close took
  14-60 s). render prints "build / capture" times; out/render.log has chrome up / page / scene / encoder / close per worker.
  ~2-4 min for a 20 s short depending on how busy the PC is.
REVEALS INSIDE THE SHOT (SimpliHow / Zack, research/3d_learn/LESSONS2.md: fewer, moving setups beat many cuts):
  {"type": "section", "on": id, "plane": "x" | "y" | "z" | [nx, ny, nz] (the actor's own axes; "world": true = world axes),
   "offset": 0, "flip": false, "t": "@cut", "until": .., "slide": .6, "cap": "#c8323c" | false}   cut it in half: the plane sweeps
   in over "slide" s, the cut face is a flat colour (works on animated bodies too); "proc:muscle" (+ "tears") shows torn fibres.
  {"type": "window", "on": id, "at": {"bone": "upperarm_l", "to": "lowerarm_l", "k": .5} | point, "radius": .1, "grow": .4,
   "t": .., "until": .., "rim": "#ff7a90", "inside": "#6e1a26"}   a round soft-edged hole in the skin AND the clothes, a glowing rim,
   flesh-coloured inside; attach a prop inside (e.g. a small "proc:muscle" on the bone) to show what is under it.
  {"type": "stream", "path": [[x, y, z], "<actor>", {"actor": id, "y": 1, "offset": [..]}], "style": "mist" | "dashes" | "pulse",
   "color": "#ff2a3c", "speed": 1.3, "count": 300, "width": .13, "streaks": 3, "t": .., "until": ..}   particles flowing along a
   smooth path (blood, air, mist; "pulse" = bright nerve-signal streaks with tails); drawn sharp in the overlay pass.
  {"type": "pulse", "at": point | actor, "color": "#2fe0c8", "every": .45, "count": 4, "max": 1.2, "face": "camera" | "up"}   sonar rings.
FIRST PERSON + BLINK: {"t": 0, "shot": "pov", "a": "M", "look": "ahead" | "down" | "hands" | [x, y, z]}   the lens at the actor's eyes
  (its head and hair are hidden, arms and held props in view - pair with "curl" / "hold_sign" / bow acts); "blink": true (+ "hold": .3)
  on any camera key = eyelids close as an ellipse over .18 s, black hold, open .25 s (the cut happens behind the lids; soft swoosh).
BRANDING: "logo": "MYCHANNEL" | "logo.png" on an actor (+ "logoPart": "chest" | "back", "logoSize": .32, "logoColor") prints the
  member's own channel name / logo on its clothes (rides the spine); or {"type": "print", "on": id, "part": .., "text" | "img": ..}.
CHECK also fails a shot when a spoken word NAMES an actor that is not in frame ("NAMED OFF"): names = the actor's "names" list
  (e.g. "names": ["gorilla", "silverback"]), else its id / animal name. The engine backs the camera out of a subject's body and
  away from its bones (no near-plane slicing in close-ups of wide bodies).
Times may be numbers or "@word" / "@word#2" (the start of that spoken word in the voice-over) - scenes land on the words.
Models: "human" (Quaternius UAL1 mannequin + UAL2 animations), animal names (Bull, Horse, Wolf, ...: library/3d/animals) or a path;
  "proc:bow" (longbow, hold with "attach": {"to": id, "bone": "hand_l", "point": "up"}), "proc:arrow", "proc:target" = drawn in code.
  Archery on any human: acts {"clip": "bow_draw", "dur": .9} (turns side-on to its "face", bow arm to the target, draw hand
  string-to-cheek, the bow's string bends to it with a nocked arrow) then {"clip": "bow_release"} (hand snaps back) - put the
  arrow projectile's "t" on the release word; "base": "<clip>" = the body animation under it (default Idle_Loop).
  More IK acts on any human: {"clip": "hold_sign"} (both hands hold a "proc:sign" up at the chest - attach the sign to "hand_r")
  and {"clip": "curl", "period": 1.5, "both": false} (dumbbell curls; attach "proc:dumbbell" to hand_r / hand_l with "point": "aim").
  "proc:sign": "text": "SUBSCRIBE", "sub": "@yourchannel", "color": "#c8102e", "size": [1.1, .45] (the member's own channel only);
  "proc:dumbbell", "proc:muscle" ("tears": .35 = share of torn fibres; cut it with a "section"). Unsized proc props keep real size.
ANATOMY (round 4, all drawn in code - no meshes to licence; worked example projects/3d_show_explain):
  "proc:muscle": fusiform belly of ~210 striated wet fibres in 7 fascicles, dark core, glossy tendons, fresnel fascia sheath (role
    "sheath"), surface vessels. Actor keys: "tears": .17, "tearSide": [x, 0, z] (tears gather on the side the camera sees),
    "tearAt": "@word" (fibres rip apart + frayed ends glow "tearColor" for "tearGlowFor" s), "swell": {"t", "to": 1.18, "dur",
    "glow": .5} (swells + inflamed red glow), "fibres": 30 per fascicle. Lying down: "height" + "rot": [0, 0, 90].
    LOD: a muscle under 22 % of the frame height draws a coarse fibre mesh (1/5 of the fibres) - scene "muscleLod": .22.
  "proc:cavity" ("length": 7): a dark-red inside-the-body dome set around the action (counts as world, not a subject).
  "proc:brain", "proc:trachea" (windpipe with cartilage rings), "proc:lump" (food, "color").
  {"type": "fade", "on": id, "part": "sheath" (mesh role) | none, "t", "over": .6, "to": 0}   fade an actor / a part.
  {"type": "brain", "on": id, "t", "until", "glow": "#ff5fa0", "radius": .05}   glowing brain in the head + a skull window facing the lens,
    high on the skull ("lift": .9 toward the crown, so it never opens over an eye); the halo is masked to the window ("haloK": 2.6 x radius).
  {"type": "stream", "style": "cells", "width": .05, "spread": .1, "count": 110, ...}   red blood cells (biconcave discs) tumbling along a path.
  stream / pulse / window / push "into" points may ride a bone: {"actor": id, "bone": "upperarm_l", "to": "lowerarm_l", "k": .5,
    "offset": [..]}; window "at": {"bone", "to", "k", "toward": "camera", "depth": .06}; section "out": .5 = sweeps back out.
  attach {"to": id, "bone": "upperarm_l", "span": "lowerarm_l", "k": .5, "fwd": .04} = a prop lying ALONG the bone (a muscle in the
    arm, a windpipe in the neck), centred at k, pushed forward by fwd (m).
  acts: {"clip": "touch", "at": "throat" | "chest" | "belly" | {"bone", "offset"}, "hands": "both" | "l" | "r", "in": .35,
    "lean": 14 (bend forward, degrees), "thrust": {"every": .55, "amp": .07} (quick in-and-up pushes)}; "throat" = the universal
    choking sign: wrists low in front of the collarbones, fingers wrapped round the sides of the neck, chin up "chin": 14 (degrees, 0 = off);
    curl: "arm": "r", "reach": .3 (elbow forward, for POV), "top": 1.8 (rad), "loop": true (in phase with frame 0 at the end).
  POV: "pitch": 30 (degrees down), "yaw": -15, "fwd": .1 (eye ahead of the head), "hole": .3 (hidden head sphere, set a little
    behind the head so hands held in front stay). Fly keys: "dur" = flight time; their push / whip time is "tdur".
COLOUR GRADE (on by default): "grade": {"sat": 1.15, "contrast": 1.07, "warm": .03, "vignette": .3, "bloom": 0, "bloomThreshold": .9,
  "bloomRadius": .45, "ca": 0} | false. "bloom": .6 = everything brighter than the threshold in the linear HDR picture glows (jets,
  rings, beams, sweep edges, glows, sparks; raise the threshold to 1.2-1.3 on the bright studio so the backdrop does not smear);
  "ca": .0015 = chromatic aberration (red / blue split, strongest at the corners). Both 0 by default: old scenes are unchanged.
ROUND 3 TOOLS (research/3d_learn/LESSONS3.md - stunt explainers, what-if power chains, lore chains; worked example
  projects/threed_r5_showcase):
 3D MOTION (acts; any actor or prop, acts without "clip" keep the running animation):
  {"actor": id, "t", "to": [x, y, z], "dur", "ease", "arc": 2.5}   three numbers = y moves too (fly, hang, fall); "arc" = a hop
     that peaks that many metres above the straight line; [x, z] = the old ground move. The camera follows a lifted actor up.
  {"actor", "t", "path": [[x, y, z], ...], "dur", "orient": "path", "up": "y" | "inside" | [x, y, z], "bank": 0}   ride a smooth
     curve from where it is; "orient": "path" faces along it ("inside" = up toward the curve's middle: a car inside a loop)
  {"actor", "t", "rot": [rx, ry, rz], "dur", "ease": "back"}   turn to an orientation (degrees, YXZ) from the current one
  {"actor", "t", "turns": {"axis": "fwd" | "side" | "up" | [x, y, z], "n": 1}, "to": [x, y, z], "arc": 2, "dur", "land": true}
     full flips (kickflip = "fwd") during a hop; "land": true = a dust ring + thud where the act ends ("landSpread": 1)
  {"actor", "t", "clip": "hover", "to": [0, 2.4, 0], "hover": {"amp": .05, "hz": .6}}   a bob while this act is the latest one (one
     continuous phase on the actor's clock; follow / orbit cameras rise with the flight but not with the bob, so it bobs in frame)
  {"actor", "t", "scale": 3, "dur", "ease"}   grow / shrink (feet stay put; held props grow too)
  {"actor", "t", "bone": "head", "scale": 1.35, "dur": .25, "hold": 1.5, "ease": "back"}   a bone swells, holds, goes back
  {"actor", "t", "freeze": true, "until": "@word", "tint": "#9fe8ff", "tintAmount": .35}   the actor's own clock stops (pose,
     place and turn held exactly; a freeze mid-leap hangs it in the air) and runs on from there after "until"; copies of a frozen
     crowd leader freeze with it
  eases: "in" | "out" | "inout" | "linear" | "back" (overshoot) | "drop" (k^2, gravity). Actor "y" / "rot" (static) work as before.
  NOTE: an act's "speed" scales the clip time twice (speed 0.7 plays at 0.49): long-standing, kept so old scenes look the same.
 IK POSES on any human (acts; "dur" = time to get there, "base": "<clip>" under it): "agony" (both hands clutch the head, leaning
  back, a small shake; "lean": 10), "guard" (fists at the chin), "hover" (flying: arms out and back-down, toes down, "spread": 28,
  "back": 22, "lean": 8), "point" ("at": actor | [x, y, z], "arm": "r" | "l"), "laugh" (head back, chest bobbing), "press" ("at": a prop | [x, y, z], "dur":
  .5 = reach over it, then slam the hand down at t + dur: the button beat). Crowd copies
  play the base clip.
 RIGID ATTACH: actor "attach": {"to": "<prop with no skeleton>", "offset": [x, y, z], "rot": [..]} = rides its place and turn.
 BODY-FRAME ATTACH: "attach": {"to": id, "bone": "spine_03" | "Head", "frame": "body", "offset": [x, y, z], "rot": [..]} = offset (m)
  and rot (degrees) in the HOLDER's own axes (x its left, y up, z forward) as it stands in its first animation, then the prop rides
  the bone - wings on the upper back, horns on a helm, no guessing a downloaded rig's bone axes (+ "keepOrigin": true on the prop =
  its own origin sits on that spot). Bone names match in any case ("head" finds "Head"); a missing bone prints a scene warning.
 DRAWN PROPS (round 3 fixer): "model": "proc:heart" (a heart that reads as one: ventricles, atria, aortic arch + branches, coronary
  vessels; ~1 m before "height"; "beat": 1.2 = lub-dub pulses a second, "beatAmp": .07, "color"; a molten dragon's heart = a
  permanent sweep look {"look": "char", "veins": "#ff7a1a", "veinScale": 26}), "proc:horns" (two curled ridged horns, "spread": .1
  half the gap, "color"), "proc:wings" (bat / dragon membrane wings: arm bones, four fingers, scalloped skin; "span": 3.4 m tip to
  tip, "color", "bone" (bone colour); actor "flap": {"hz": .7, "amp": 16, "base": 8} in degrees). Wings / horns: "keepOrigin": true
  + a body-frame attach, revealed with a sweep "mode": "reveal" ("dir": "out" for wings, "up" for horns).
 STUNT TRACK: "model": "proc:track", "shape": "loop" | "ramp" | "straight", "radius": 3, "width": 2.4, "length": 12 (the straights),
  "drift": 2.6 (the loop's exit passes beside its entry), "truss": true, "edge": "#ff4d6a" (glowing edge stripes), "color" - built in
  metres (no "height" sizing), along +z from its spot. Ride it: {"actor": "car", "t", "path": {"on": "<track id>", "from": 0, "to": 1},
  "dur": 2.6, "ease": "inout"} (the car sits on the deck and turns with it: upside down at the top of the loop; "up": "y" = stay upright).
 SPINNING PARTS: actor "spin": [{"part": "wheel" | "*", "axis": "x" | "y" | "z", "rps": 6 | "auto", "radius": .33, "t", "dir": 1}]
  (matched meshes turn about their own centre; "auto" = rolls with the distance the actor travels, so wheels never slide);
  "model": "proc:fan" (+ "length": .9) = a ducted fan (duct, hub, 9 twisted blades) - spin it with {"part": "blades", "axis": "y"}.
 ACTOR "center": "visible" (with "hideParts") | ["Body", "Legs"] = size and centre a downloaded model on those parts only (a sword
  or shield sticking out no longer pushes the body off its spot - orbits and close-ups stay centred).
 {"type": "jet", "on": id, "at": [x, y, z] | [[..], ..] | {"ring": {"n": 10, "radius": .5, "y": .05}}, "bone": "foot_l" | ["foot_l",
  "foot_r"], "dir": [0, -1, 0], "len": .9, "width": .16, "style": "flame" | "air", "color", "core", "gain": 1, "tongue": .8,
  "flicker": .25, "grow": .12, "light": 0, "crowd": true, "t", "until"}   thrust / fire / air cones fixed to an actor ("at" and
  "dir" in the actor's own axes, from the bone when given): boots, a breath of fire from a visor (bone "head", "dir" [0, -.15, 1]),
  flame wings from the shoulders, 10 nozzles under a hover-car; "crowd": true = every copy of the actor's crowd burns too;
  "light" = a flickering point light in the warm CORE colour that lights the body ("lightColor", "lightDist": 2.5 m; keep it at 1 or
  below on bright worlds - an orange light on silver under a cyan sky reads pink). On a BRIGHT backdrop (the cyan / white void,
  a daylight sky, a bright set) a flame jet draws "over": its own orange with a crisp ragged edge (additive orange on cyan clipped
  to white: the showcase's fire read as steam); on dark worlds / night / dark sets it stays additive and blooms. "blend": "add" |
  "normal" forces one (scene "hotBlend" for all); "air" jets stay additive unless "blend": "normal".
 {"type": "rings", "on": id, "bone": "upperarm_r", "to": "hand_r", "count": 3, "r": [.22, .07], "spin": 2, "speed": .6,
  "travel": "down" | "up" | 0, "color", "tube": .07 (band thickness, share of the radius), "blend", "t", "until"}   spell rings
  riding a bone segment (binding rings: "bone": "spine_01", "to": "head", "r": [.75, .55] on a giant); their own colour on a
  bright backdrop, additive x3 ("gain") on a dark one. A ring on an arm needs a close-up to read (15 % of the frame is too small).
 {"type": "sweep", "on": id, "t", "dur": 1.1, "dir": "down" | "up" | [x, y, z] | {"bone": "upperarm_r", "to": "hand_r", "radius":
  .14}, "part": "Shield" (mesh / material name: only that part), "mode": "paint" | "reveal" | "dissolve", "from": <look>, "to":
  <look> | "clean", "edge": "#ff5a1f" | false, "edgeWidth": .08}   a ragged front travels over the body and repaints it ("dir": "out"
  (+ "from": [x, y, z] in its own axes) = a radial front from the actor's origin: wings burning into existence from the shoulders)
  (corruption, heal, turning to stone, a shield burning away, a hood growing with "reveal"). <look> = {"tint", "amount": .9,
  "grime": .6 (dark worn patches), "grimeColor", "metal", "rough", "veins": "#39ff7a" (glowing crack lines), "veinScale": 6,
  "glow": 1} or {"look": "stone" | "gold" | "ice" | "char"} (+ overrides). Before the first sweep an actor shows its "from" look
  (battered armour from frame 0); later sweeps start from the look the last one left; a finished "dissolve" stays gone; a sweep
  with "dur" .05 at t 0 is a permanent look (a molten-rock heart: {"look": "char", "veins": "#ff7a1a", "veinScale": 16}).
  HEAL EVERY DENT: a sweep "to": "clean" (or "heal": true, not limited to a "part") fades the actor's dent / crack / scorch / hole
  decals as its front passes them: put {"type": "dent", "style": "metal", "on": id, "t": 0, "at": {"actor", "bone", "offset"},
  "from": <a point straight in front of it>, "size": .17} + "crack" decals on the body first (flat areas: the decal may be a flat
  quad on retargeted rigs and stick out over a curved edge). "style": "metal" = a dent in plate armour (shadowed upper rim, lit
  lower rim, no outline ring); the default dent look is unchanged.
 {"type": "explosion", "at": point, "t", "size": 3, "count": 36, "dir": [0, 1, 0] | "camera", "smoke": true, "light": 30, "debris": 12}
  a fireball (white -> yellow -> orange -> dark red flames, then grey smoke, a light pulse, flying debris; "dir": "camera" = it
  rolls at the lens and fills the frame - the end of a lore chain); {"type": "fire", "from": point, "to": point, "height": 1.4,
  "light": 25, "t", "until"} = a line of flames (a burning house front, a ring of fire). Both bloom; auto sound explosion / whoosh.
  They read best on dark sets (night / dark / cave: glowing, additive); on a BRIGHT backdrop they draw as solid, saturated
  cartoon flames that shrink away (half-transparent orange over cyan reads pink) and their light drops to 12 % ("blend" forces).
 {"type": "viewport", "t", "dur": 1.7, "dir": "up" | "down" | "left" | "right", "look": "random" | "clay" | "wire" | "normal", "floor":
  "#5b8482", "bg": "#3d3d3d", "seed": 3, "edge": "#ffffff"}   the "it's all CG" ending: the scene drawn as a 3D app's viewport
  (flat pastel / clay / wire materials, no effects, grey backdrop) wipes over the picture; it stays to the end, so "end_pad" cuts
  mid-wipe (stunt explainers). No app chrome, no branding.
 {"type": "flock", "kind": "bat" | "bird" | "moth", "n": 14, "around": actor | [x, y, z], "radius": 1.6, "height": [1, 2.4], "speed": 1,
  "size": 1, "burst": {"from": point, "dur": .8}, "atLens": 3, "color": "#16161c", "t", "until"}   a swarm drawn in code (body + 2
  wings flapping), circling the target ("height" above an actor's feet, or around a point); "burst" pours it out of a point (fear
  made literal: bats bursting from a cape); "atLens" members fly through the camera.
 {"type": "gas", "from": "left" | "right" | [x, y, z], "at": [x, y, z], "color": "#b9d23a", "density": .45, "height": 2.5, "spread": 4,
  "tint": .35, "t", "until"}   a coloured cloud drifting in and gathering at "at"; "tint" washes the frame in its colour.
 PER-SHOT SETS: "sets": {"lab": {"preset": "white"}, "night": {"preset": "night"}, "cave": {"preset": "dark", "lights": [{"at": [2, 1, 0],
  "color": "#ff8a2a", "intensity": 40}]}, "void": {"preset": "studio", "color": "#3aa8ff", "deep": "#3b4fd0", "lineAlpha": 0}} + a
  camera key {"t": "@That's", "set": "lab", "cut": true, ...} (the set holds until a key names another one; before the first,
  "world" shows) + actor "set": "lab" | ["lab", "night"] (only visible there; held props go with it). Presets: studio, white
  (high-key lab), night (dark blue, moonlight, fog), dark (black + rim light: caves, inside the body), blueprint; any studio key
  + "exposure", "hemi", "sun", "sunColor", "fill", "rim", "envIntensity", "fog", "grade": {...} override per set. A NEW SET PER
  SENTENCE is the lore-chain look (recipe M).
 STUDIO FLOOR: "world": {"preset": "studio", "floor": "#3d5675" (its own floor colour), "shafts": {"n": 4, "alpha": .12, "width":
  2.5} (soft light columns on the wall), "markings": [{"from": [x, z], "to": [x, z], "width": .12, "dash": [1.2, .8], "color"}]}
  (lane lines; also on any world; they count as world in check; the world's markings / strips / grid hide while a set is on).
 {"type": "tint", "on": id, "t", "dur": .35, "color": "#ff3030", "amount": .7, "hold": false}   an emissive flash over the actor
  and what it wears ("hold": true = steady between t and "until": a squadron that burns orange).
 GLOW (actor key): "glow": [{"part": "emblem" | "*", "color", "intensity": 3, "pulse": .6 (Hz), "t", "until"} | {"at": {"bone":
  "spine_03", "offset": [0, .03, .17]}, "radius": .05, "halo": 4, "light": 1.2, ...}]   a named part glows, or a glowing disc +
  halo rides a bone (a heart in the chest, two eyes on "head"); "at": {} on a prop = its middle. Put the disc a little in FRONT of
  the surface (a chest plate: "offset" z .24 on spine_03) or the armour hides it. "light" takes a paler, yellower tone of "color"
  ("lightColor", "lightDist": 2 m); on a bright backdrop the core is amber and the halo its own colour (no white additive blob).
 CROWDS in the air: crowd "layout": "v" (two arms of a V behind the leader, spread [width, depth]), "lift": 1.5 | [lo, hi] (copies
  that much above the leader, random per copy), "emerge": {"t", "dur": 1.2, "order": "nearest" | "random", "trail": "#39ff7a"}
  (the copies split off the leader one by one with a flash and glide to their places; on a bright backdrop the flash is a solid
  burst in "trail"), "until": "@word" (they vanish); "regroup": {"t", "dur": .8, "around": id | "at": [x, y, z], "radius": 3.5,
  "lift": [1, 3], "start": 0, "arc": 360, "faceIn": true, "jitter": .15} = the copies glide from their formation into a ring
  round a target ("arc": 300 + "start" = leave the side facing the camera open), facing in; "look": <look> = the copies only
  wear that look (char + veins: a burning squadron). Copies get their own material uniforms: a sweep on the leader paints each
  copy at its own place; jets with "crowd": true flicker per copy.
 BEAMS FROM A SQUADRON: {"type": "line", "from": {"actor": id, "copies": true, "bone": "hand_r" | "y": 1.2, "offset", "leader":
  true}, "to": .., "blend": "normal"} = one beam from the actor and from every visible copy of its crowd ("strike from every
  side"); "blend": "normal" = a solid beam on a bright backdrop (the additive glow turned white there; old scenes unchanged).
 CAMERA: "roll": 25 (Dutch tilt, degrees, eased between keys like fov), "handheld": .03 (a smooth drift in metres on a key or the
  whole scene, never a shake), "orbit": {"from": 210, "to": 25, "radius": [2.6, 2.1], "height": [1.45, 1.35], "relative": true,
  "ease"} = degrees around the look point across the key's span (0 = +z; "relative" = from the looked-at actor's front: 180 = its
  back), radius / height may be [start, end]; an orbit key needs no "pos" but a "cut" (or a pos where the orbit starts).
  "detail": true on a key = a close-up on a part on purpose (the shield, the boots, the casting arm): check reports "detail"
  instead of HEAD CUT / SIDE CUT / tiny / EMPTY FRAME for that shot (OFF still fails).
 ENDING: "end": {"type": "lunge", "actor": id, "by": "camera" | "actor", "dur": .4, "black": .12} (the camera dives at the actor
  / the actor rushes the lens, then black) | {"type": "black", "fade": .15}; auto whoosh + impact on the last word.
 SOUND: "sound": {"auto": true, "cuts": false, "whips": false} = no whoosh on hard cuts (and on whips / flights): effects on
  actions only (formats with few cuts). New automatic events: jet -> airy whoosh, sweep -> riser (long) / sizzle (short), rings ->
  swoosh, freeze -> magic shine, growing -> riser, flips -> swoosh, fast 3D moves -> whoosh (measured from where the act starts;
  a track ride uses the track's length), "land" -> thud, crowd "emerge" -> swoosh + shine, "regroup" -> whoosh. Two hits on one
  frame keep the stronger; a riser never cancels a hit (the giant's landing thud). "sound": false on any act / effect = no
  automatic sound for it; manual sfx take "match": ["boom", "low"] (file names inside the kind).
 CHECK (round 3 fixer): NAMED CUT = a spoken name whose actor is in frame but cut by the frame SIDE (under 55 % of its width in);
  CAPTION ON FACE = the captions cover the subject's face (the pixel pass measures the real eyes, pose included); orbit keys are
  sampled; FOREGROUND BLOCK only counts actors in FRONT of the subject; LOOP MISMATCH compares the shapes too (what is not
  backdrop, captions left out: under 55 % overlap fails) - a mostly-cyan frame passed any mean difference.
 TYPOS: build prints "[threed] WARNING scene.fx[3]: unknown key ..." for every key no code reads and every unknown effect type;
  preview / check / render print the engine's scene warnings (a jet / rings / attach bone that does not exist, a sweep "part" that
  matches no mesh - with the names that do exist).
 DEBUG: node studio/threed/capture.js <project>/hf <out dir> eval 4.2,7.9 "<js expression>" prints the value at each time
  (window.__threed = the engine: A = actors, cam, FX ...): positions, bones, clip times.
SIGNS + LOGOS: "sub" / "logo" / print "text" placeholders ("@mychannel", "MYCHANNEL", empty) become the member's channel (scene
  "channel", else job.json options.channel) or are dropped; check fails "SIGN IN HOOK" (board in the first 35 % / 4.5 s).
SOUND MIX: voice + effects -> a wav, mastered to -14 LUFS +/- .15 (numpy: BS.1770 loudness, gain stepped by the measured slope
  into a look-ahead true-peak limiter at -1.6 dBTP) and checked on the final AAC file (<= -1 dBTP, else mastered again lower;
  render prints "sound: -14.0 LUFS, true peak -1.6 dBTP"). The old one-pass loudnorm + limiter landed at -15.2..-15.4.
Captions are made from the voice words automatically (1-2 words at a time, like the reference shorts)."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, os, re, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
LIB3D = os.path.join(REPO, "library", "3d")
SFX = os.path.join(REPO, "library", "sfx")
THREE = "https://cdn.jsdelivr.net/npm/three@0.170.0/"


def _model(name):
    """model name -> (model file, [extra animation files]) inside library/3d; "ph:<id>" is downloaded on first use"""
    if name.startswith("proc:"):                                       # drawn in code by the engine (proc:bow / arrow / target)
        return name, []
    if name.startswith(("ph:", "sf:")):
        from studio.threed import models
        return models.get(name), []
    ual = [os.path.join(LIB3D, "human", "human.glb"), os.path.join(LIB3D, "human", "human2.glb")]
    chars = {"man": "Superhero_Male_FullBody.gltf", "woman": "Superhero_Female_FullBody.gltf"}   # textured, same rig as the mannequin
    if name in chars:
        return os.path.join(LIB3D, "characters", "ubc", chars[name]), ual
    if name.startswith("hair:"):                                       # hair:Buzzed / Long / Buns / SimpleParted / Beard ...
        return os.path.join(LIB3D, "characters", "hair", f"Hair_{name[5:]}.gltf"), []
    if name.startswith("outfit:"):                                     # outfit:Male_Peasant / Female_Ranger ... (worn on man / woman)
        return os.path.join(LIB3D, "characters", "outfits", f"{name[7:]}.gltf"), []
    if name == "human":
        return os.path.join(LIB3D, "human", "human.glb"), [os.path.join(LIB3D, "human", "human2.glb")]
    for d in ("animals", "models"):
        for ext in (".glb", ".gltf"):
            p = os.path.join(LIB3D, d, name + ext)
            if os.path.exists(p):
                return p, []
    return (name if os.path.isabs(name) else os.path.join(REPO, name)), []


# ------------------------------------------------------------------ voice with exact word times (edge-tts word boundaries)
def voice(text, out_mp3, name="en-US-AndrewNeural", rate="+6%"):
    """the free voice (edge-tts) -> out_mp3 + its words [{"w", "s", "e"}] in the script's own spelling and punctuation - what
    3D shorts, 3D Doc Studio (studio.doc3d voice) and Stickman Studio time their pictures and captions on. 2026-11-22 (bug
    mwobt28v, the path its fix missed): through studio.voices.edge_timed - a text that fits in one part (900 characters: a 3D
    short's 45-105 words) is still ONE request (its mp3 as the service sends it), an 8-15 min script is spoken in checked parts
    joined to the sample, its word times running on across them; a request cut short, refused or hung is asked again. Every
    word, or a VoiceError naming the part."""
    from studio import voices as V
    many = len(V.edge_parts(text)) > 1

    def say(pct, msg):                     # a long script: a line a part; a short one: only a request asked again
        if many or "asked again" in msg:
            print(f"[threed] voice {pct:3.0f}% {msg}", flush=True)
    marks, notes = V.edge_timed(text, name, rate, out_mp3, progress=say)
    for n in notes:
        print(f"[threed] voice note: {n}", flush=True)
    # the end = the start + the mark's duration in whole 100-ns ticks: a short's words exactly as the one request always gave them
    words = [{"w": w, "s": round(s, 3), "e": round(s + round((e - s) * 1e7) / 1e7, 3)} for s, e, w in marks]
    # the voice reports words without punctuation: take each word's spelling + punctuation back from the script
    toks = text.split(); j = 0
    for w in words:
        key = re.sub(r"\W", "", w["w"]).lower()
        for k in range(j, min(j + 4, len(toks))):
            if re.sub(r"\W", "", toks[k]).lower() == key:
                w["w"] = toks[k]; j = k + 1; break
    return words


def voice_whole(words, text):
    """a SAVED free voice-over's words -> do they hold all of `text`? (the coverage studio.voices._edge_check uses: their letters
    >= 97% of the script's). Before 2026-11-22 the one request could come back cut short and was cached all the same (bug
    mwobt28v): such a voice is spoken again. No last-word test on purpose: a whole voice is never voiced again, so its renders
    stay identical"""
    from studio.voices import _wnorm
    return (isinstance(words, list) and bool(words)
            and sum(len(_wnorm(w.get("w", ""))) for w in words if isinstance(w, dict)) >= 0.97 * len(_wnorm(text)))


def _req_language(pdir):
    """the language of the Shorts Studio request this project belongs to (projects/<request>_N -> <request>/job.json), or None"""
    base = os.path.basename(os.path.normpath(pdir))
    for s in [base] + ([re.sub(r"_\d+$", "", base)] if re.search(r"_\d+$", base) else []):
        p = os.path.join(os.path.dirname(os.path.normpath(pdir)), s, "job.json")
        try:
            j = json.load(open(p, encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        if j.get("kind") == "shorts":
            return (j.get("options") or {}).get("language") or None
    return None


def _cloned_voice(pdir, v, vname, vmp3):
    """scene "voice": {"text", "voice": "clone:<id>" | "voicebox:<id>"} -> the member's cloned voice (My voices) or a Voicebox
    voice through the shorts engines' shared path (studio.voices.shorts_voice: the script's own words forced-aligned, pauses >
    "max_pause" (.35) tightened, the measured words/s printed). A cloned voice has no edge-tts rate: "speed" (atempo, pitch
    kept) sets its pace and an explicit "rate" ("+15%") becomes that speed. "language" = the script's language (default: the
    Shorts Studio request's language, else the voice's own). Cached in .voice/ like the free voice."""
    import hashlib
    rate, speed, mp = v.get("rate"), v.get("speed"), float(v.get("max_pause", .35))
    lang = v.get("language") or _req_language(pdir)      # no "language" key: the Shorts Studio request's (as studio.shorts voice)
    key = hashlib.sha1(json.dumps([v["text"], vname, rate, speed, mp, lang]).encode()).hexdigest()[:12]
    cache = os.path.join(pdir, ".voice"); cmp3, cjs = os.path.join(cache, key + ".mp3"), os.path.join(cache, key + ".json")
    if os.path.exists(cmp3) and os.path.exists(cjs):
        shutil.copy(cmp3, vmp3)
        return json.load(open(cjs, encoding="utf-8"))
    from studio import voices as V

    def prog(pct, msg):
        if pct is not None:
            print(f"[threed] voice {pct:3.0f}% {msg}", flush=True)
    print(f"[threed] voice: {vname} (the member's choice; a cloned voice is slow on a CPU / hot GPU)", flush=True)
    try:
        r = V.shorts_voice(v["text"], vname, vmp3, rate=rate, speed=speed, language=lang, max_pause=mp, progress=prog)
    except V.VoiceError as e:
        raise SystemExit(f"[threed] the voice-over with {vname} failed: {e}")
    print(f"[threed] voice: {r['engine']}, {len(r['words'])} words, {r['wps']:.2f} words/s (speed x{r['speed']:.2f}), "
          f"first word at {r['words'][0]['s']:.2f} s")
    for n in r["notes"]:
        print(f"[threed] voice note: {n}")
    ws = [{**w, "s": float(w["s"]), "e": float(w["e"])} for w in r["words"]]   # plain floats as the cached reload (numpy kills json.dumps)
    os.makedirs(cache, exist_ok=True); shutil.copy(vmp3, cmp3); json.dump(ws, open(cjs, "w", encoding="utf-8"), default=_jsn)
    return ws


def _own_voice(pdir, v, vmp3):
    """scene "voice": {"audio": "<the member's recording>", "words": "<word times file>"} -> assets/voice.mp3 + word times: the
    "words" file when it exists (a list, or {"words": [...]}; one this build wrote is redone when the audio changed), else the
    recording transcribed with WhisperX (cached by the audio's hash) and saved there (default voice_words.json). "text" = the
    member's script for the caption spelling (studio.voices.spell_fix: matching words + 1:1 mishearings take its spelling,
    every word they said stays; a changed "text" is re-applied without a 2nd transcription). "audio" = a path in the project, absolute, or
    repo-relative (projects/<request>/audio/own_voice.m4a). Silence before the first word is cut to 0.1 s ("trim": false keeps it)."""
    a = str(v["audio"])
    src = next((c for c in ([a] if os.path.isabs(a) else [os.path.join(pdir, a), os.path.join(REPO, a)]) if os.path.exists(c)), None)
    if not src:
        raise SystemExit(f"[threed] voice audio not found: {a} (a file in the project, or repo-relative like projects/<request>/audio/own_voice.m4a)")
    from studio import transcribe as T
    wf = os.path.join(pdir, v.get("words") or "voice_words.json")
    sha = T.audio_hash(src)
    d = json.load(open(wf, encoding="utf-8")) if os.path.exists(wf) else None
    text = str(v.get("text") or "").strip()
    if isinstance(d, dict):                    # this build's file: redone when the recording OR the spelling "text" changed
        ws = d.get("words") if d.get("audio_sha") in (None, sha) and (d.get("audio_sha") is None or d.get("text", "") == text) else None
    else:
        ws = d
    if not ws:
        asr = d.get("asr") if isinstance(d, dict) and d.get("audio_sha") == sha else None    # same recording: no 2nd transcription
        if not asr:
            print(f"[threed] transcribing the member's recording {os.path.relpath(src, REPO)} (WhisperX)", flush=True)
            asr = T.words(src)["words"]
        if not asr:
            raise SystemExit(f"[threed] no words found in {a} - is it a voice recording?")
        ws = asr
        if text:                               # their script = the captions' spelling (as written); every word they said is kept
            from studio import voices as V
            ws, nfix = V.spell_fix(asr, text)
            print(f"[threed] own voice: captions spelled like \"text\" ({nfix} misheard word(s) fixed, every spoken word kept)")
        json.dump({"audio": os.path.relpath(src, REPO).replace("\\", "/"), "audio_sha": sha, "text": text, "asr": asr, "words": ws},
                  open(wf, "w", encoding="utf-8"), indent=0, ensure_ascii=False)
    lead = round(ws[0]["s"] - .1, 3) if v.get("trim", True) and ws[0]["s"] > .15 else 0.0
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-ss", f"{lead:.3f}", "-vn", "-ac", "1", "-ar", "48000", "-b:a", "192k", vmp3], check=True)
    if lead:
        print(f"[threed] own voice: {lead:.2f} s of silence before the first word cut (\"trim\": false keeps it)")
    print(f"[threed] own voice: {len(ws)} words, {len(ws) / max(.1, ws[-1]['e'] - ws[0]['s']):.2f} words/s")
    # float(): a numpy float from WhisperX leaks into the scene (duration, "out" = np.bool_) and json.dumps dies on the cold run
    return [{"w": str(w["w"]), "s": float(round(max(0.0, w["s"] - lead), 3)), "e": float(round(max(0.02, w["e"] - lead), 3))} for w in ws]


def _jsn(o):
    """json.dumps default=: one stray numpy scalar (np.float64 / np.bool_) never kills a render"""
    if hasattr(o, "tolist"):                                       # numpy scalar -> plain value, an array -> a list
        return o.tolist()
    raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")


def _resolve_t(v, words):
    """number, or "@word" / "@word#2" -> start of that spoken word"""
    if not isinstance(v, str) or not v.startswith("@"):
        return v
    w, _, n = v[1:].partition("#"); n = int(n or 1)
    hits = [x for x in words if re.sub(r"\W", "", x["w"]).lower() == re.sub(r"\W", "", w).lower()]
    if len(hits) < n:
        raise SystemExit(f"word not in the voice-over: {v}")
    return hits[n - 1]["s"]


# caption presets (references: research/3d_learn/LESSONS.md patterns 17-18). Fonts are OFL files in library/fonts.
CAPTION_STYLES = {
    "nolas": {"words": 2, "chars": 12, "y": 1340, "font": "Nunito-VF.ttf", "weight": 900, "size": 100, "stroke": 13, "upper": False},
    "zack": {"words": 4, "chars": 24, "y": 1440, "font": "Montserrat-ExtraBold.ttf", "weight": 800, "size": 66, "stroke": 9, "upper": False},
    "classic": {"words": 2, "chars": 12, "y": 1180, "font": None, "weight": 900, "size": 92, "stroke": 10, "upper": False},
    # round 3 (research/3d_learn/LESSONS3.md): small humanist subtitles, hard swaps, no pop
    "subtitle": {"words": 5, "chars": 28, "y": 1400, "font": "Inter.ttf", "weight": 600, "size": 54, "stroke": 4, "upper": False,
                 "shadow": "soft", "anim": "cut", "punct": "keep", "phrase": True},
    "story": {"words": 3, "chars": 20, "y": 1440, "font": "OpenSans.ttf", "weight": 700, "size": 66, "stroke": 4, "upper": False,
              "shadow": "soft", "anim": "cut", "punct": "q", "lower": "first", "names": "whole", "phrase": True},
}


def caption_style(sc):
    """scene "captions": {"style": "nolas" | "zack" | "classic" | "subtitle" | "story", "y": .., "size": .., "words": ..} -> the
    preset with overrides ("font": a file in library/fonts, "weight", "shadow": "hard" | "soft" | "none", "anim": "pop" | "cut",
    "punct": "strip" | "keep" | "q", "lower": "first" | "all", "names": "whole", "phrase": true)"""
    c = sc.get("captions")
    c = c if isinstance(c, dict) else {}
    st = dict(CAPTION_STYLES.get(c.get("style", "nolas"), CAPTION_STYLES["nolas"]))
    if sc.get("caption_y"):
        st["y"] = sc["caption_y"]
    st.update({k: c[k] for k in ("y", "size", "words", "chars", "stroke", "upper", "color", "font", "weight", "shadow", "anim",
                                 "punct", "lower", "names", "phrase") if k in c})
    return st


CONNECT = {"and", "but", "or", "that", "so", "because", "when", "until", "while", "then", "if"}


def _names(words):
    """NAME words of the script: capitalised where they are NOT the first word of a sentence (or two capitalised words in a
    row) - "What if Iron Man" -> Iron, Man. "I" is never a name. -> set of word indexes"""
    clean = lambda w: re.sub(r"[^\w'-]", "", w)
    init = [i == 0 or bool(re.search(r"[.!?]$", words[i - 1]["w"])) for i in range(len(words))]
    cap = [bool(re.match(r"[A-Z]", clean(w["w"]))) and clean(w["w"]) not in ("I", "I'm", "I'll", "I've", "I'd") for w in words]
    keys = {clean(w["w"]).lower() for i, w in enumerate(words) if cap[i] and not init[i]}
    out = {i for i, w in enumerate(words) if cap[i] and clean(w["w"]).lower() in keys}
    for i in range(len(words) - 1):                         # two capitalised words in a row ("Iron Man" opening a sentence)
        if cap[i] and cap[i + 1] and not re.search(r"[.,!?;:]$", words[i]["w"]):
            out |= {i, i + 1}
    return out


def captions(words, max_chars=12, max_words=2, opt=None):
    """max_words words per caption (1-2 Nolas, 2-4 Zack), each held until the next one starts.
    opt (subtitle / story presets): "punct" keep | q (keep ? and !, drop the rest) | strip (default: end punctuation off),
    "lower": "first" (sentence starts in lower case) | "all", names stay capitalised; "names": "whole" (a name is never split
    over two captions); "phrase": break before and / but / or / that / so ... once a caption has 2+ words"""
    opt = opt or {}
    names = _names(words) if (opt.get("names") or opt.get("lower")) else set()
    idx = {id(w): i for i, w in enumerate(words)}
    groups, cur, allow = [], [], 0
    bare = lambda x: re.sub(r"\W", "", x["w"]).lower()
    for i, w in enumerate(words):
        run = 0
        if opt.get("names") == "whole" and i in names:      # the length of the name run starting here
            while i + run in names:
                run += 1
        inside = opt.get("names") == "whole" and i in names and i - 1 in names and cur and not re.search(r"[.,!?;:]$", cur[-1]["w"])
        brk = cur and (len(" ".join(x["w"] for x in cur + [w])) > max_chars + 6 * allow or (len(cur) >= max_words + allow if allow else len(cur) == max_words) or re.search(r"[.,!?]$", cur[-1]["w"]))
        if inside:
            brk = bool(re.search(r"[.,!?]$", cur[-1]["w"])) or len(cur) > max_words
        elif cur and run > 1 and i - 1 not in names and len(cur) + run > max_words + 1:
            brk = True                                      # the whole name goes on the next caption
        if not brk and cur and opt.get("phrase") and len(cur) >= 2 and bare(w) in CONNECT:
            brk = True                                      # a new clause starts: break before its connector word
        carry = []
        if brk and opt.get("phrase"):                       # never end on "a" / "the" / "of" / "in" ...: those words open the next
            while len(cur) - len(carry) >= 2 and bare(cur[-1 - len(carry)]) in FUNC_WORDS and not re.search(r"[.,!?;:]$", cur[-1 - len(carry)]["w"]):
                carry.insert(0, cur[-1 - len(carry)])        # caption ("freezing enemies / in place"), which may run one word longer
            if carry:
                cur = cur[:len(cur) - len(carry)]
        if brk:
            groups.append(cur); cur = list(carry); allow = 1 if carry else 0
        cur.append(w)
    if cur:
        groups.append(cur)
    i = 0                                                  # a caption shorter than .25 s flickers: merge it into the next one
    while i + 1 < len(groups):
        if (groups[i + 1][0]["s"] - groups[i][0]["s"] < .25 and not re.search(r"[.!?]$", groups[i][-1]["w"])
                and len(groups[i]) + len(groups[i + 1]) <= max_words + 1):
            groups[i] = groups[i] + groups.pop(i + 1)
        else:
            i += 1
    out = []
    starts = {i for i in range(len(words)) if i == 0 or re.search(r"[.!?]$", words[i - 1]["w"])}
    def word(x):
        i, s = idx[id(x)], x["w"]
        if opt.get("lower") and i not in names and re.sub(r"[^\w']", "", s) not in ("I", "I'm", "I'll", "I've", "I'd") and (opt["lower"] == "all" or i in starts):
            s = s[:1].lower() + s[1:] if s[:1].isupper() else s
        return s
    for i, g in enumerate(groups):
        end = groups[i + 1][0]["s"] if i + 1 < len(groups) else g[-1]["e"] + .4
        txt = " ".join(word(x) for x in g)
        p = opt.get("punct", "strip")
        if p == "q":
            txt = re.sub(r"[.,;:]+(?=\s|$)", "", txt)                     # keep ? and !, drop the rest
        elif p != "keep":
            txt = re.sub(r"[.,!?;:]+$", "", txt)
        out.append({"id": f"#cap{i}", "text": txt, "t": g[0]["s"], "until": end})
    return out


def _rewind_prepare(sc):
    """camera key {"t": "@But", "rewind": 1.5, "dur": .6} -> {"T", "N", "D"} (video seconds): at T the picture runs backwards
    over D seconds to where the story stood N seconds earlier, then the story goes on from there with the acts / cameras /
    effects written after the rewind (everything written in the N seconds before T is the "myth" and is dropped after it)"""
    keys = [c for c in sc.get("cams", []) if c.get("rewind")]
    if not keys:
        return None
    k = keys[0]; rw = {"T": float(k["t"]), "N": float(k["rewind"]), "D": float(k.get("dur", .6))}
    if not any(x in k for x in ("pos", "shot", "path")):
        sc["cams"].remove(k)                                   # a pure marker: the camera simply plays backwards
    else:
        k.pop("rewind"); k.pop("dur", None); k["t"] = rw["T"] + rw["D"]; k["cut"] = True    # a new setup right after the rewind
    return rw


def _rewind_apply(sc, rw):
    """every act / camera key / effect / show-hide time -> story time + phase (0 both, 1 before the rewind, 2 after)"""
    T, N, D = rw["T"], rw["N"], rw["D"]
    ph = lambda x: 1 if T - N < x < T else 2 if x >= T else 0
    tr = lambda x: x if x < T else max(x, T + D) - D - N
    for key in ("acts", "cams", "fx"):
        for x in sc.get(key, []):
            p = ph(x["t"]); x["tv"] = x["t"]
            if p:
                x["ph"] = p
            x["t"] = round(tr(x["t"]), 3)
            if "until" in x and p != 1 and x["until"] >= T:
                x["until"] = round(tr(x["until"]), 3)
            for c in x.get("colors", []):
                if p == 2:
                    c["t"] = round(tr(c["t"]), 3)
    for a in sc["actors"]:
        for k in ("show", "hide"):
            if isinstance(a.get(k), (int, float)) and a[k] >= T:
                a[k] = round(tr(a[k]), 3)
    sc["rewind"] = rw


def _follow_slowmo(sc):
    """a "follow" camera on a projectile: the projectile runs in scene time and, unless the key says "slow": false, the last
    ~45 % of its flight (+0.2 s after the hit) plays in slow motion (rate "slow" or 0.3) - the bullet-cam look"""
    fx = sc.setdefault("fx", [])
    for c in sc.get("cams", []):
        if c.get("shot") != "follow":
            continue
        f = next((x for x in fx if x.get("type") == "projectile" and x.get("id") == c.get("a")), None)
        if not f:
            raise SystemExit(f'[threed] follow camera: no projectile fx with "id": "{c.get("a")}"')
        f["scene"] = True; c["cut"] = c.get("cut", True)
        if c.get("slow", True) is False or f.get("_slowed"):
            continue
        fl = f["until"] - f["t"]; s0 = max(f["t"], f["until"] - max(.25, .45 * fl)); e0 = f["until"] + .2
        if not any(x.get("type") == "slowmo" and x["t"] < e0 and x["until"] > s0 for x in fx):
            rate = c["slow"] if isinstance(c.get("slow"), (int, float)) and not isinstance(c.get("slow"), bool) else .3
            fx.append({"type": "slowmo", "t": round(s0, 3), "until": round(e0, 3), "rate": rate, "auto": True})
        f["_slowed"] = True


def _impact_decals(sc):
    """a projectile that hits an actor leaves its mark: bullets a hole ("through": true = an exit hole on the far side too),
    "impact": "dent" | "crack" | "scorch" | "hole" | false on any projectile chooses / switches it off"""
    fx = sc.setdefault("fx", [])
    for f in list(fx):
        if f.get("type") != "projectile" or f.get("_decal"):
            continue
        tgt = f.get("to"); tid = tgt if isinstance(tgt, str) else tgt.get("actor") if isinstance(tgt, dict) else None
        kind = f.get("impact", "hole" if f.get("shape") == "bullet" else None)
        if not tid or not kind:
            continue
        f["_decal"] = True
        d = {"type": kind, "on": tid, "t": f["until"], "at": tgt, "from": f.get("from"), "auto": True}
        for k in ("ph",):
            if k in f:
                d[k] = f[k]
        fx.append(d)
        if f.get("through"):
            fx.append(dict(d, exit=True))


def _sfx_file(e):
    if e.get("file"):
        return e["file"]
    idx = json.load(open(os.path.join(SFX, "INDEX.json"), encoding="utf-8"))
    pool = idx.get(e.get("kind", "impact"), idx["impact"])
    if e.get("match"):                                             # a narrower sound inside the family ("air" whooshes, "braam" risers)
        pool = [f for f in pool if any(m in f for m in e["match"])] or pool
    if e.get("maxdur"):                                            # e.g. short whooshes on fast cuts
        meta = json.load(open(os.path.join(SFX, "INDEX_META.json"), encoding="utf-8"))
        pool = [f for f in pool if (meta.get(f, {}).get("dur") or 9) <= e["maxdur"]] or pool
    return pool[int(e["t"] * 7) % len(pool)]                       # stable but varied pick per moment


# ------------------------------------------------------------------ automatic sound design: every action gets its sound
HIT = {"Punch_Jab": .18, "Punch_Cross": .28, "Melee_Hook": .32, "Sword_Attack": .3, "Sword_Regular_A": .3, "Sword_Regular_B": .3,
       "Hit_Chest": .02, "Hit_Head": .02, "Hit_Knockback": .02, "Kick": .3}
FALL = {"Death01": 1.0, "Death02": 1.0, "Hit_Knockback": .7, "Death": .9}
STEP = {"Sprint": .32, "Run": .34, "Jog": .4, "Walk": .55, "Gallop": .45}       # one sound per stride, not per foot
LONG_SFX = {"riser"}                                                             # build-ups that ride under a hit, never replace it
FUNC_WORDS = {"a", "an", "the", "of", "in", "into", "onto", "with", "his", "her", "its", "their", "my", "your", "our", "every", "from", "at",
              "to", "on", "for", "by", "as", "than"}                               # a caption never ends on one of these (story / subtitle)


def _scene_time(t, slow):
    st, last = 0.0, 0.0
    for s in slow:
        if t <= s["t"]:
            break
        st += s["t"] - last; inside = min(t, s["until"]) - s["t"]; st += inside * s.get("rate", .25); last = s["until"]
        if t < s["until"]:
            return st
    return st + (t - last)


def _video_time(st, slow):                                         # inverse of the engine's slow-motion remap
    lo, hi = 0.0, 600.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if _scene_time(mid, slow) < st else (lo, mid)
    return lo


def _refs(v):                                                     # actors a camera point follows: {"actor"} or a two-shot's {"actors"}
    return (v.get("actors") or [v.get("actor")]) if isinstance(v, dict) else []


def auto_sfx(sc, style=None):
    """sounds for cuts, punches, falls, footsteps, gunshots, titles, slow-motion - each placed on its frame.
    style = a Sound Reaper sound_map.json: copy how dense the competitor's effects are and whether they hit the cuts."""
    slow = sorted([f for f in sc.get("fx", []) if f.get("type") == "slowmo"], key=lambda f: f["t"])
    cams = sorted(sc.get("cams", []), key=lambda c: c["t"])
    def cam_at(t):
        return ([c for c in cams if c["t"] <= t] or cams[:1] or [{}])[-1]
    def on_cam(aid, t):                                            # the camera follows / looks at this actor, or it is a fixed wide shot
        c = cam_at(t); refs = [r for v in (c.get("pos"), c.get("look")) for r in _refs(v)]
        return not refs or aid in refs
    def subject(aid, act):
        return any(aid in _refs(v) for c in cams for v in (c.get("pos"), c.get("look"))) or             not any(isinstance(v, dict) for c in cams for v in (c.get("pos"), c.get("look")))
    ev = []                                                        # (priority, event)
    add = lambda pr, t, kind, vol, **k: ev.append((pr, dict(t=round(max(0, t), 3), kind=kind, vol=vol, auto=True, **k)))
    mstate = [None]                                                # where actors stand (built once, on the first 3D move)
    snd = sc.get("sound") if isinstance(sc.get("sound"), dict) else {}
    cuts_on, whips_on = snd.get("cuts", True) is not False, snd.get("whips", True) is not False   # "cuts": false = effects on actions only
    for c in sc.get("cams", []):
        td = lambda d0: c.get("tdur") or (None if c.get("shot") == "fly" else c.get("dur")) or d0   # fly: "dur" = flight time
        if c.get("whip") and c["t"] > .1:                          # whip pan: the whoosh rides the swing (starts dur/2 before the key)
            if whips_on:
                add(3, c["t"] - td(.22) / 2 - .06, "whoosh", .5, maxdur=.8)
        elif c.get("blink") and c["t"] > .2:                        # eye-blink: a soft swoosh as the lids close
            add(2, c["t"] - .2, "swoosh", .3, maxdur=.8)
        elif c.get("push") and c["t"] > .2:                         # push-through: whoosh into the surface
            add(3, c["t"] - td(.55) * .6, "whoosh", .55, maxdur=1.2)
        elif c.get("shot") == "fly" and c["t"] > .2:
            if whips_on:
                add(2, c["t"], "whoosh", .35, maxdur=1.5)
        elif c.get("cut") and c["t"] > .2:
            if cuts_on:
                add(2, c["t"] - .12, "whoosh", .35, maxdur=.9)
        if c.get("shake"):
            add(3, c["t"], "impact", .55)
    for a in sc.get("acts", []):
        if a.get("sound") is False:                                # "sound": false on an act / effect = no automatic sound for it
            continue
        clip, t0, sp = a.get("clip", ""), a["t"], a.get("speed", 1)
        st0 = _scene_time(t0, slow)
        at = lambda off: _video_time(st0 + off / sp, slow)
        base = re.sub(r"_?Loop$", "", clip)
        if (clip in HIT or base.startswith("Punch")) and not clip.startswith("Sword"):
            add(5, at(HIT.get(clip, .25)), "punch", .8)
        if clip == "bow_release":
            add(5, at(0), "whoosh", .45, maxdur=.7)
        elif clip == "bow_draw":
            add(2, at(0), "cloth", .3, maxdur=1.2)
        if clip in FALL or clip.startswith("Death"):
            add(4, at(FALL.get(clip, .9)), "bodyfall", .75)
        # round 3 motion: fast 3D moves / flights whoosh, flips swoosh, growing = a riser into the size, a freeze = a magic shine
        to3 = a.get("to") if isinstance(a.get("to"), list) and len(a["to"]) == 3 else None
        if (to3 or a.get("path")) and a.get("dur"):
            act0 = next((x for x in sc.get("actors", []) if x["id"] == a.get("actor")), {})
            p0 = [act0.get("x", 0), act0.get("y", 0), act0.get("z", 0)]
            try:                                                   # from where the actor IS when the act starts (not its spawn point)
                mstate[0] = mstate[0] or _motion(sc)[0]; P0 = mstate[0](a["actor"], a["t"]); p0 = [P0[0], P0.y, P0[1]]
            except Exception:
                pass
            pth = a.get("path")
            if isinstance(pth, dict) and pth.get("on"):             # a ride on a proc:track: its length from the track's shape
                tk = next((x for x in sc.get("actors", []) if x["id"] == pth["on"]), {}); L_, R_ = tk.get("length", 12), tk.get("radius", 3)
                full = {"straight": L_, "ramp": L_ + R_}.get(tk.get("shape", "loop"), L_ + 2 * math.pi * R_ + tk.get("drift", 2.6))
                dist = full * abs(pth.get("to", 1) - pth.get("from", 0))
            else:
                pts = [p0] + ([to3] if to3 else [q for q in (pth or []) if isinstance(q, list)])
                dist = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
            if dist / max(.05, a["dur"]) > 8 or (a.get("arc") or 0) > 1:
                add(3, at(0), "whoosh", .45, maxdur=.9)
        if a.get("turns"):
            add(2, at(0), "swoosh", .35, maxdur=1.2)
        if "scale" in a and not a.get("bone") and a["scale"] > 1:
            add(4, at((a.get("dur") or 1)) - 1.6, "riser", .5, match=["sudden-riser", "riser-riser", "sci-fi-riser", "short-3", "equip"])
        if a.get("freeze"):
            add(3, at(0), "ding", .4, match=["shine", "magic", "glisten"])
        if clip.startswith("Sword") and clip not in ("Sword_Idle", "Sword_Block"):    # the swing (several for a combo)
            for off in ((.3, .85, 1.45) if "Combo" in clip else (HIT.get(clip, .3),)):
                add(4, at(off), "blade", .6)
        key = next((k for k in STEP if base.startswith(k)), None)
        act = next((x for x in sc.get("actors", []) if x["id"] == a.get("actor")), {})
        if key and not subject(a.get("actor"), act):
            key = None                                             # footsteps only for the runner the camera is on
        if key:
            end = a.get("until") or (a["t"] + a["dur"] if a.get("dur") else None)
            nxt = [b["t"] for b in sc["acts"] if b.get("actor") == a.get("actor") and b["t"] > a["t"]]
            end = min([x for x in [end, min(nxt) if nxt else None, sc.get("duration")] if x] or [a["t"] + 3])
            k = 0
            while True:
                t = at(k * STEP[key] / 1.0)
                if t >= end or k > 60:
                    break
                if act.get("show", 0) <= t < act.get("hide", 1e9) and on_cam(a.get("actor"), t):
                    add(1, t, "footstep", .22 if key != "Gallop" else .3)
                k += 1
    for f in sc.get("fx", []):
        ty = f.get("type")
        if f.get("sound") is False:
            continue
        if ty == "flash":
            add(6, f["t"], "explosion", .8)
        elif ty == "text3d":
            add(3, f["t"], "impact", .5)
        elif ty == "slowmo":
            add(4, f["t"] - 1.2, "riser", .45)
        elif ty == "ring":
            add(2, f["t"], "swoosh", .3)
        elif ty in ("stream", "pulse", "window", "section"):          # reveals inside the shot: a low impact / soft tick
            add(2, f["t"], {"stream": "swoosh", "pulse": "ding", "window": "impact", "section": "impact"}[ty], {"impact": .4}.get(
                {"stream": "swoosh", "pulse": "ding", "window": "impact", "section": "impact"}[ty], .25), maxdur=1.5)
        elif ty in ("line", "arrow", "bracket", "meter", "xray", "icon"):   # a soft tick on every graphic appearing
            add(2, f["t"], {"line": "laser", "arrow": "swoosh", "xray": "glitch", "icon": "pop"}.get(ty, "click"), .3, maxdur=1.2)
            if ty == "meter":
                add(2, f["t"] + (f.get("fill") or min(1.5, f.get("until", f["t"] + 2.5) - f["t"] - .2)) + .15, "ding", .3)
        elif ty == "sparks":
            add(5, f["t"], "metal", .55)
        elif ty == "debris":
            add(5, f["t"], "impact", .6)
        elif ty == "dust":
            add(3, f["t"], "thud", .45)
        elif ty == "projectile" and f.get("shape") in ("bullet", "arrow"):
            add(3, f["t"], "swoosh", .4, maxdur=.8)
        elif ty == "jet":                                          # an air / thrust burst as the jets light (no "air" family yet: airy whooshes)
            add(3, f["t"], "whoosh", .4, maxdur=2.0, match=["air", "wind", "gust", "breath"])
        elif ty == "sweep":                                        # a big transformation: a riser into it; a short one: a sizzle
            if (f.get("until", f["t"] + 1.1) - f["t"]) >= 1.5:
                add(3, f["t"] - .4, "riser", .4, match=["sudden-riser", "sci-fi-riser", "riser-riser", "short-3"])
            else:
                add(2, f["t"], "whoosh", .35, maxdur=2.0, match=["air", "breath", "vacuum", "wind"])
        elif ty == "rings":
            add(2, f["t"], "swoosh", .35, maxdur=1.5)
        elif ty == "explosion":
            add(6, f["t"], "explosion", .8)
        elif ty == "fire":                                         # flames catching (no fire family yet: a breathy whoosh)
            add(2, f["t"], "whoosh", .35, maxdur=2.0, match=["breath", "gust", "big"])
        elif ty == "viewport":                                     # the wipe into the 3D app look: a swoosh
            add(3, f["t"], "swoosh", .4, maxdur=2.0)
        elif ty == "flock":                                        # wings: the flutter whooshes
            add(3, f["t"], "whoosh", .45, maxdur=6.0, match=["flutter"])
        elif ty == "gas":                                          # a low hiss of gas rolling in
            add(2, f["t"], "whoosh", .3, maxdur=4.0, match=["wind", "gust", "vacuum"])
    for a in sc.get("actors", []):                                 # crowds in the air: copies splitting off / regrouping
        cr = a.get("crowd") if isinstance(a.get("crowd"), dict) else {}
        em, rg = cr.get("emerge"), cr.get("regroup")
        if isinstance(em, dict) and isinstance(em.get("t"), (int, float)) and em.get("sound") is not False:
            add(3, em["t"], "swoosh", .45, maxdur=1.5)             # they split off: a swoosh + a magic shine as they spread
            add(2, em["t"] + min(.6, (em.get("dur") or 1.2) / 2), "ding", .3, match=["shine", "magic", "glisten"])
        if isinstance(rg, dict) and isinstance(rg.get("t"), (int, float)) and rg.get("sound") is not False:
            add(3, rg["t"], "whoosh", .4, maxdur=1.2)
    end = sc.get("end") if isinstance(sc.get("end"), dict) else None
    if end and end.get("type") == "lunge" and sc.get("duration"):   # the ending lunge: a whoosh into it + an impact on the last word
        D = sc["duration"]; add(4, D - (end.get("dur") or .4) - .15, "whoosh", .5, maxdur=1.0)
        add(5, D - (sc.get("end_pad") or .3) - .25, "impact", .6, match=["boom", "low-boom", "dark-slam"])
    if style:
        dens = len(style.get("events", [])) / max(1, style.get("duration", 1))
        on_cut = sum(e.get("on_cut", False) for e in style.get("events", [])) / max(1, len(style.get("events", [])))
        if on_cut < .25:
            ev = [x for x in ev if x[1]["kind"] != "whoosh"]
        cap = max(4, int(dens * sc.get("duration", 10) * 1.6)) + sum(1 for x in ev if x[1]["kind"] == "footstep")
        ev = sorted(ev, key=lambda x: -x[0])[:cap]
    ev.sort(key=lambda x: (x[1]["t"], -x[0]))
    out, last = [], {}
    for pr, e in ev:                                               # two hits on one frame: keep the more important one. A long
        k = e["kind"]                                              # build-up (riser) never cancels a hit (the giant's landing thud
        cls = "foot" if k == "footstep" else ("long:" + k) if k in LONG_SFX else "hit"   # lost to a sweep's riser 0.06 s before it)
        j = last.get(cls)
        if cls != "foot" and j is not None and e["t"] - out[j][1]["t"] < .12:
            if pr > out[j][0]:
                out[j] = (pr, e)
            continue
        out.append((pr, e)); last[cls] = len(out) - 1
    return [e for _, e in out]


# ------------------------------------------------------------------ where every actor stands / faces at a video time (like the engine, no easing)
def _motion(sc, ph=1):
    """ph = the story phase around a rewind (1 = before it + the rewind, 2 = after it): elements of the other phase are left out"""
    import math
    keep = lambda x: x.get("ph", 0) in (0, ph)
    slow = sorted([f for f in sc.get("fx", []) if f.get("type") == "slowmo" and keep(f)], key=lambda f: f["t"])
    A = {a["id"]: a for a in sc["actors"]}; acts = {}; frz = {}
    for c in sc.get("acts", []):
        if isinstance(c.get("t"), (int, float)) and keep(c):
            st = _scene_time(c["t"], slow)
            if c.get("freeze"):                            # the actor's own clock stops until "until"
                u = c.get("until") if isinstance(c.get("until"), (int, float)) else c["t"] + (c.get("dur") or 1)
                frz.setdefault(c["actor"], []).append((st, _scene_time(u, slow)))
            elif not (c.get("bone") and "scale" in c):     # a bone swell does not move the actor
                acts.setdefault(c["actor"], []).append(dict(c, st=st))

    def local(aid, st):
        s = 0.0
        for a0, b0 in sorted(frz.get(aid, [])):
            if st <= a0:
                break
            s += min(st, b0) - a0
        return st - s
    for aid, v in acts.items():
        for c in v:
            c["lt"] = local(aid, c["st"])
        v.sort(key=lambda c: c["st"])

    def state(aid, t):
        """-> (P, face): P = [x, z] with .y (feet height) and .s (scale over time)"""
        a = A[aid]; p = [a.get("x", 0), a.get("z", 0)]; y = a.get("y", 0); s = 1.0; f = a.get("face", 0)
        st = local(aid, _scene_time(t, slow))
        for c in acts.get(aid, []):
            if st < c["lt"]:
                break
            k = min(1, (st - c["lt"]) / max(.01, c.get("dur") or 1)); to = c.get("to")
            spin = c.get("rot") or c.get("orient") or c.get("turns")
            if to and len(to) == 3:                       # a 3D move (+ "arc" hop)
                fr = p; p = [p[0] + (to[0] - p[0]) * k, p[1] + (to[2] - p[1]) * k]
                y = y + (to[1] - y) * k + 4 * (c.get("arc") or 0) * k * (1 - k)
                if "face" in c:
                    f = c["face"]
                elif not spin and (to[0], to[2]) != tuple(fr):
                    f = math.atan2(to[0] - fr[0], to[2] - fr[1])
            elif to:
                fr = p
                p = [p[0] + (to[0] - p[0]) * k, p[1] + (to[1] - p[1]) * k]
                f = c.get("face", math.atan2(to[0] - fr[0], to[1] - fr[1]) if (to[0], to[1]) != tuple(fr) else f)
            elif c.get("path"):                           # straight segments through the points (the engine draws a curve)
                pts = [[p[0], y, p[1]]] + [q for q in c["path"] if isinstance(q, list) and len(q) == 3]
                seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]; L = sum(seg) or 1; d = k * L
                for i, sl in enumerate(seg):
                    if d <= sl or i == len(seg) - 1:
                        u = min(1, d / sl) if sl else 1; q0, q1 = pts[i], pts[i + 1]
                        p = [q0[0] + (q1[0] - q0[0]) * u, q0[2] + (q1[2] - q0[2]) * u]; y = q0[1] + (q1[1] - q0[1]) * u
                        if not spin and (q1[0], q1[2]) != (q0[0], q0[2]):
                            f = math.atan2(q1[0] - q0[0], q1[2] - q0[2])
                        break
                    d -= sl
            elif "face" in c:
                f = c["face"]
            if c.get("lookAt"):
                f = math.atan2(c["lookAt"][0] - p[0], c["lookAt"][1] - p[1])
            if "scale" in c:
                s = s + (c["scale"] - s) * k
        P = _P(p); P.y = y; P.s = s
        return P, f
    return state, A


class _P(list):
    """an actor's ground spot [x, z] + .y (height of its feet: flying, hanging) + .s (its scale over time)"""
    y = 0.0
    s = 1.0


# ------------------------------------------------------------------ camera helpers: framing done by maths, not by guessing numbers
SHOT_V = {"close": (.42, .9), "medium": (.8, .72), "full": (1.3, .52), "wide": (2.6, .45)}   # frame height / actor height, look height / actor height


def shots(sc):
    """camera keys with "shot" get pos + look computed from where the actors stand at that moment (9:16, any fov):
      {"t": .., "shot": "two", "a": "L", "b": "S"}       both in frame side by side, 3/4 angle ("angle": 90 = side-on), lit side
      {"t": .., "shot": "ots", "a": "L", "b": "S"}       over A's shoulder onto B (B big, A's shoulder on the frame edge)
      {"t": .., "shot": "close|medium|full|wide", "a": "L"}   one actor; "side": "front|back|left|right" or degrees (0 = front)
    options: "low": true (hero angle from below), "dist": m (override), "fill": 0.5-1 (two-shot: share of the frame width used),
    "turn": deg (swing the camera around the subject), "width": m (an animal's length seen from the side: keeps it all in)."""
    import math
    cams = sc.get("cams", [])
    if not any(c.get("shot") for c in cams):
        return
    st1, A = _motion(sc, 1); st2 = _motion(sc, 2)[0] if sc.get("rewind") else st1
    sun = (sc.get("world") or {}).get("sunDir") or [6, 12, 7]
    H = lambda aid: A[aid].get("height") or 1.8
    for c in cams:
        kind = c.get("shot")
        if not kind or "pos" in c and "look" in c:
            continue
        fov = c.get("fov") or sc.get("fov") or 42; c["fov"] = fov
        state = st2 if c.get("ph") == 2 else st1
        tv = math.tan(math.radians(fov) / 2); th = tv * 9 / 16
        t = c["t"] if isinstance(c["t"], (int, float)) else 0
        if kind == "two":
            (pa, _), (pb, _) = state(c["a"], t), state(c["b"], t)
            dx, dz = pb[0] - pa[0], pb[1] - pa[1]; s = math.hypot(dx, dz) or .01; ux, uz = dx / s, dz / s
            nx, nz = -uz, ux                                                     # perpendicular to the A-B line
            if nx * sun[0] + nz * sun[2] < 0 and not c.get("flip"):
                nx, nz = -nx, -nz                                                # stand on the sun's side: faces lit, no silhouettes
            ang = math.radians(c.get("angle", 70)); sgn = 1 if c.get("toward", "a") == "a" else -1
            vx, vz = nx * math.sin(ang) - sgn * ux * math.cos(ang), nz * math.sin(ang) - sgn * uz * math.cos(ang)
            hm = max(H(c["a"]) * getattr(pa, "s", 1), H(c["b"]) * getattr(pb, "s", 1))
            hw = .35 * hm / 1.8 + (c.get("width") or 0) / 2; fill = c.get("fill", .82)

            def fits(d):                                   # perspective: at a 3/4 angle the nearer subject sits further out
                cx, cz = vx * d, vz * d                    # camera, relative to the midpoint; it looks at the midpoint
                fx_, fz_ = -vx, -vz; rx, rz = -fz_, fx_
                for px, pz in ((-ux * s / 2, -uz * s / 2), (ux * s / 2, uz * s / 2)):
                    dep = (px - cx) * fx_ + (pz - cz) * fz_; lat = (px - cx) * rx + (pz - cz) * rz
                    if dep < .5 or (abs(lat) + hw) / dep > th * fill or hm * 1.15 / dep > 2 * tv:
                        return False
                return True
            d = c.get("dist") or next((x / 10 for x in range(10, 400) if fits(x / 10)), 40)
            cy = hm * (.35 if c.get("low") else .62); ly = hm * (.62 if c.get("low") else .5)
            c["pos"] = {"actors": [c["a"], c["b"]], "offset": [vx * d, cy, vz * d]}
            c["look"] = {"actors": [c["a"], c["b"]], "y": ly}
        elif kind == "ots":
            (pa, _), (pb, _) = state(c["a"], t), state(c["b"], t)
            dx, dz = pb[0] - pa[0], pb[1] - pa[1]; s = math.hypot(dx, dz) or .01; ux, uz = dx / s, dz / s
            side = -1 if c.get("side") == "left" else 1; ha, hb = H(c["a"]) * getattr(pa, "s", 1), H(c["b"]) * getattr(pb, "s", 1)
            wa = A[c["a"]].get("length") or c.get("width") or 0                 # an animal in front: beside its head, not over its back
            # A stays a sliver on the frame edge (<= ~15% of the width): 1.9 m behind, and far enough to the side that A's
            # near edge (body + arm, hwa) lands at x = +-0.7 on the frame; the line of sight to B then clears A by itself
            back = c.get("dist") or 1.9 * ha / 1.8 + wa * .15; hwa = max(.3 * ha / 1.8, wa * .3)
            lat = (c.get("edge", .7) * back * th + hwa) * (s + back) / s * side
            cy = ha * (.93 if hb > ha * .7 else .8)                             # a much smaller B (an animal): drop to shoulder height
            c["pos"] = {"actor": c["a"], "offset": [-ux * back + uz * lat, cy, -uz * back - ux * lat]}
            c["look"] = {"actor": c["b"], "y": hb * (.62 if hb < 2.2 else .45)}
        elif kind in SHOT_V:
            p, f = state(c["a"], t); h = H(c["a"]) * getattr(p, "s", 1); vf, ly = SHOT_V[kind]   # a grown / shrunk actor: its size then
            side = {"front": 0, "back": 180, "left": 90, "right": -90}.get(c.get("side", "front"), c.get("side", 0))
            a = f + math.radians((side if isinstance(side, (int, float)) else 0) + c.get("turn", 25))
            wd = c.get("width") or 0
            d = c.get("dist") or max(vf * h / (2 * tv), (wd / 2 + .2) / (th * .85) if kind != "close" else wd * .5 / (2 * th))
            cy = h * ly - (h * .3 if c.get("low") else 0)
            fw = (c.get("width") or 0) * (.4 if kind == "close" else 0)      # an animal's close-up: on its head, not its back
            hx, hz = math.sin(f) * fw, math.cos(f) * fw
            c["pos"] = {"actor": c["a"], "offset": [hx + math.sin(a) * d, cy, hz + math.cos(a) * d]}
            c["look"] = {"actor": c["a"], "offset": [hx, 0, hz], "y": h * ly + (h * .08 if c.get("low") else 0)}
        elif kind == "pov":                                              # first person through the actor's eyes
            lk = c.get("look", "ahead")
            c["pos"] = {"pov": c["a"], "role": "pos"}; c["look"] = {"pov": c["a"], "role": "look", "look": lk, **{k: c[k] for k in ("pitch", "yaw") if k in c}}
            for k in ("fwd", "hole"):                                   # eye forward of the head, size of the hidden head / shoulders
                if k in c:
                    c["pos"][k] = c["look"][k] = c[k]
        elif kind == "fly":                                              # spline fly-through: "path" points, look ahead or at "look"
            path = [p if not isinstance(p, str) else {"actor": p, "y": H(p) * .6} for p in c["path"]]
            c["pos"] = {"path": path, "role": "pos"}
            lk = c.get("look", "ahead")
            c["look"] = ({"path": path, "role": "ahead"} if lk == "ahead" else {"actor": lk, "y": H(lk) * .6} if isinstance(lk, str) else lk)
        elif kind == "follow":                                           # ride behind / beside a projectile fx (by its "id")
            o = {k: c[k] for k in ("back", "side", "up", "stop", "ahead", "target", "frame") if k in c}
            c["pos"] = {"follow": c["a"], "role": "pos", **o}; c["look"] = {"follow": c["a"], "role": "look", **o}
        else:
            raise SystemExit(f'[threed] unknown shot "{kind}" (two / ots / close / medium / full / wide / follow)')


# ------------------------------------------------------------------ build the HyperFrames page
PLACEHOLDER = re.compile(r"^\s*@?\s*((my|your|the)[\s_-]*(channel|handle|name)?|channel|handle|username|yourname|channelname|name)\s*$", re.I)


def channel_name(pdir, sc):
    """the member's channel name for signs / logos: scene "channel", else job.json options.channel (this project or the
    request it belongs to: projects/<slug>_2 -> projects/<slug>). "" = none (signs show no handle, logos are skipped)"""
    if sc.get("channel") is not None:
        return str(sc["channel"]).strip()
    base = os.path.basename(os.path.normpath(pdir))
    for d in (pdir, os.path.join(os.path.dirname(os.path.normpath(pdir)), re.sub(r"_\d+$", "", base))):
        try:
            o = json.load(open(os.path.join(d, "job.json"), encoding="utf-8-sig")).get("options") or {}
            if str(o.get("channel") or "").strip():
                return str(o["channel"]).strip()
        except (OSError, ValueError):
            pass
    return ""


def _brand(pdir, sc):
    """never ship a placeholder handle: sign "sub", actor "logo" and print "text" that are empty / "@mychannel" / "MYCHANNEL"
    become the member's channel (channel_name) or are dropped"""
    ch = channel_name(pdir, sc); notes = []
    for a in sc.get("actors", []):
        if str(a.get("model", "")).startswith("proc:sign"):
            sub = a.get("sub")
            if sub is None or PLACEHOLDER.match(str(sub)):
                if ch:
                    a["sub"] = ch if ch.startswith("@") or " " in ch else "@" + ch
                else:
                    a.pop("sub", None)
                if sub:
                    notes.append(f"sign {a['id']}: placeholder \"{sub}\" -> " + (f"\"{a.get('sub')}\"" if ch else "no handle (no channel name)"))
        if a.get("logo") and PLACEHOLDER.match(str(a["logo"])):
            notes.append(f"logo on {a['id']}: placeholder \"{a['logo']}\" -> " + (f"\"{ch}\"" if ch else "skipped (no channel name)"))
            if ch:
                a["logo"] = ch.lstrip("@").upper()
            else:
                a.pop("logo")
    keep = []
    for f in sc.get("fx", []):
        if f.get("type") == "print" and f.get("text") is not None and PLACEHOLDER.match(str(f["text"])):
            notes.append(f"print on {f.get('on')}: placeholder \"{f['text']}\" -> " + (f"\"{ch}\"" if ch else "skipped (no channel name)"))
            if not ch:
                continue
            f["text"] = ch.lstrip("@").upper()
        keep.append(f)
    if "fx" in sc:
        sc["fx"] = keep
    for n in notes:
        print(f"[threed] {n}")
    return notes


_KNOWN = {}


def _lint(sc):
    """a typo in scene.json fails silently (an unknown effect type or key simply does nothing): print a WARNING for every effect
    type the engine does not draw and every key that no line of the engine / this file reads"""
    if not _KNOWN:
        src = open(os.path.join(HERE, "engine.js"), encoding="utf-8").read() + open(os.path.abspath(__file__), encoding="utf-8").read()
        _KNOWN["words"] = set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", src))
        _KNOWN["types"] = set(re.findall(r'type === "(\w+)"', src)) | {"outline", "slowmo", "hole", "dent", "crack", "scorch", "line", "arrow", "bracket",
                                                                       "meter", "xray", "icon", "print", "sparks", "debris", "dust", "smoke", "flash"}
    out = []
    for i, f in enumerate(sc.get("fx") or []):
        if isinstance(f, dict) and f.get("type") not in _KNOWN["types"]:
            out.append(f'fx #{i}: unknown effect type "{f.get("type")}" - it does nothing')
    def walk(v, path):
        if isinstance(v, list):
            for j, x in enumerate(v):
                walk(x, f"{path}[{j}]")
        elif isinstance(v, dict):
            for k, x in v.items():
                if path.endswith(("boneMap", ".sets")):          # free names (bones, set names): only their contents are keys
                    walk(x, f"{path}.{k}"); continue
                if k not in _KNOWN["words"]:
                    out.append(f'{path}: unknown key "{k}" - nothing reads it (typo?)')
                walk(x, f"{path}.{k}")
    walk(sc, "scene")
    for w in out[:12]:
        print(f"[threed] WARNING {w}")
    if len(out) > 12:
        print(f"[threed] WARNING ... {len(out) - 12} more unknown keys / types")
    return out


def build(pdir):
    sc = json.load(open(os.path.join(pdir, "scene.json"), encoding="utf-8"))
    _lint(sc)
    _brand(pdir, sc)
    hf = os.path.join(pdir, "hf"); assets = os.path.join(hf, "assets")
    os.makedirs(assets, exist_ok=True)
    for f in ("hyperframes.json", "meta.json", "package.json"):
        shutil.copy(os.path.join(REPO, "studio", "hf_scaffold", f), hf)
    shutil.copy(os.path.join(HERE, "engine.js"), hf)
    # voice
    v = sc.get("voice") or {}
    words = []
    vname = str(v.get("voice") or "en-US-AndrewNeural")
    if v.get("audio") or (v.get("text") and vname.startswith(("clone:", "voicebox:"))):
        # the member's own recording (Shorts Studio upload, transcribed) or their cloned / Voicebox voice (studio.voices.shorts_voice)
        words = _own_voice(pdir, v, os.path.join(assets, "voice.mp3")) if v.get("audio") else _cloned_voice(pdir, v, vname, os.path.join(assets, "voice.mp3"))
        json.dump(words, open(os.path.join(pdir, "words.json"), "w"), indent=0)
        sc["duration"] = round(words[-1]["e"] + sc["end_pad"], 2) if "end_pad" in sc else max(sc.get("duration", 0), round(words[-1]["e"] + .8, 2))
    elif v.get("text"):
        vmp3 = os.path.join(hf, "assets", "voice.mp3")
        # same text + voice + rate -> reuse the last voice-over (check / preview / render rebuild in seconds, offline)
        import hashlib
        key = hashlib.sha1(f'{v["text"]}|{v.get("voice", "en-US-AndrewNeural")}|{v.get("rate", "+6%")}'.encode()).hexdigest()[:12]
        cache = os.path.join(pdir, ".voice"); cmp3, cjs = os.path.join(cache, key + ".mp3"), os.path.join(cache, key + ".json")
        saved = json.load(open(cjs, encoding="utf-8")) if os.path.exists(cmp3) and os.path.exists(cjs) else None
        if saved is not None and voice_whole(saved, v["text"]):
            shutil.copy(cmp3, vmp3); words = saved
        else:
            if saved is not None:                              # an old answer cut short, cached as if whole (bug mwobt28v)
                print("[threed] voice: the saved voice-over holds only part of the script (cut short before the free voice was "
                      "checked) - speaking it again", flush=True)
            try:                                               # voice() asks a request cut short, refused or hung again itself
                words = voice(v["text"], vmp3, v.get("voice", "en-US-AndrewNeural"), v.get("rate", "+6%"))
            except Exception as e:                             # (studio.voices: EDGE_TRIES requests, then why - never a cut voice)
                raise SystemExit(f"[threed] the AI voice failed: {str(e)[:400] or type(e).__name__}")
            os.makedirs(cache, exist_ok=True); shutil.copy(vmp3, cmp3); json.dump(words, open(cjs, "w", encoding="utf-8"))
        json.dump(words, open(os.path.join(pdir, "words.json"), "w"), indent=0)
        # "end_pad": .25 = cut that long after the last word (Nolas loop ending); default: at least 0.8 s after it
        sc["duration"] = round(words[-1]["e"] + sc["end_pad"], 2) if "end_pad" in sc else max(sc.get("duration", 0), round(words[-1]["e"] + .8, 2))
    elif v.get("file"):
        shutil.copy(os.path.join(pdir, v["file"]), os.path.join(assets, "voice.mp3"))
        words = json.load(open(os.path.join(pdir, "words.json"))) if os.path.exists(os.path.join(pdir, "words.json")) else []
    # word-anchored times
    for key in ("acts", "cams", "fx", "sfx"):
        for x in sc.get(key, []):
            for k in ("t", "until"):
                if k in x:
                    x[k] = _resolve_t(x[k], words)
            if key == "fx" and "dur" in x and x.get("type") != "viewport":   # an effect may last "dur" seconds instead of ending on a word
                x["until"] = x["t"] + x["dur"]
            for c in x.get("colors", []) if key == "fx" else []:   # colour changes of an arrow / bracket on their words
                c["t"] = _resolve_t(c["t"], words)
    for a in sc["actors"]:                                     # actors can appear / vanish on a word too
        for k in ("show", "hide", "tearAt"):
            if k in a:
                a[k] = _resolve_t(a[k], words)
        if isinstance(a.get("swell"), dict) and "t" in a["swell"]:
            a["swell"]["t"] = _resolve_t(a["swell"]["t"], words)
        for ck in ("converge", "pile", "emerge", "regroup"):
            if isinstance((a.get("crowd") or {}).get(ck), dict) and "t" in a["crowd"][ck]:
                a["crowd"][ck]["t"] = _resolve_t(a["crowd"][ck]["t"], words)
        if isinstance(a.get("crowd"), dict) and "until" in a["crowd"]:
            a["crowd"]["until"] = _resolve_t(a["crowd"]["until"], words)
        for sp in a.get("spin") or [] if isinstance(a.get("spin"), list) else [a["spin"]] if isinstance(a.get("spin"), dict) else []:
            if "t" in sp:
                sp["t"] = _resolve_t(sp["t"], words)
        for g in a.get("glow") or []:                          # part glow on its words
            for k in ("t", "until"):
                if k in g:
                    g[k] = _resolve_t(g[k], words)
            if "dur" in g and "t" in g:
                g["until"] = g["t"] + g["dur"]
    for c in list(sc.get("acts", [])):                         # "land": true = a dust ring where the act ends (+ a thud from the auto sound)
        if c.get("land") and isinstance(c.get("to"), list) and isinstance(c.get("t"), (int, float)):
            to = c["to"]; x, z = (to[0], to[2]) if len(to) == 3 else (to[0], to[1])
            sc.setdefault("fx", []).append({"type": "dust", "t": round(c["t"] + (c.get("dur") or 1), 3), "at": [x, 0, z],
                                            "spread": c.get("landSpread", 1.0), "auto": True, **({"ph": c["ph"]} if "ph" in c else {})})
    for c in sc.get("acts", []):                               # "loop": true on a looping act (curl...) = in phase with frame 0 at the end
        if c.get("loop") and c.get("period"):
            c["phase"] = round((-(sc["duration"] - c["t"])) % c["period"], 4)
    for c in sc.get("cams", []):
        if c.get("whip") or c.get("push") or c.get("blink"):
            c["cut"] = True                                    # a whip pan replaces the cut: the new setup starts on its word
    for a in sc["actors"]:                                     # "logo": the member's channel name / logo printed on the actor
        if a.get("logo"):
            lg = a["logo"]; img = lg if str(lg).lower().endswith((".png", ".jpg", ".jpeg", ".webp")) else None
            sc.setdefault("fx", []).append({"type": "print", "on": a["id"], "t": 0, "part": a.get("logoPart", "chest"),
                                            "size": a.get("logoSize", .22), **({"img": img} if img else {"text": str(lg)}),
                                            **({"color": a["logoColor"]} if a.get("logoColor") else {})})
    rw = _rewind_prepare(sc)
    _follow_slowmo(sc)
    _impact_decals(sc)
    snd = sc.get("sound", {}); auto_on = snd.get("auto", not sc.get("sfx")) and not os.environ.get("RONA_NO_AUTO_SFX")
    if rw:                                                     # sounds in video time first, then everything moves to story time
        if auto_on:
            style = json.load(open(os.path.join(pdir, snd["style"]), encoding="utf-8")) if snd.get("style") else None
            sc["sfx"] = sc.get("sfx", []) + auto_sfx(sc, style) + [
                {"t": round(rw["T"] - .05, 3), "kind": "whoosh", "vol": .6, "maxdur": 1.2, "auto": True},
                {"t": round(rw["T"], 3), "kind": "glitch", "vol": .35, "maxdur": rw["D"] + .3, "auto": True}]
            auto_on = False
        _rewind_apply(sc, rw)
    if os.environ.get("THREED_BLUR") == "0":
        sc["motionBlur"] = False                               # quick test renders without motion blur
    shots(sc)                                                  # "shot": "two" / "ots" / "close" ... -> camera pos + look
    for i in range(1, len(sc.get("cams", []))):          # a small word ("@a", "@the") resolving to an earlier one breaks the cut order
        if sc["cams"][i].get("tv", sc["cams"][i]["t"]) < sc["cams"][i - 1].get("tv", sc["cams"][i - 1]["t"]):
            print(f"[threed] WARNING camera key {i} jumps back in time ({sc['cams'][i]['t']:.2f} s) - check a repeated word, use @word#2")
    sc["cams"] = sorted(sc.get("cams", []), key=lambda c: c["t"])
    # assets: models, sky, textures, font
    def put(src):
        dst = os.path.join(assets, os.path.basename(src))
        if not os.path.exists(dst):
            shutil.copy(src, dst)
        return "assets/" + os.path.basename(src)
    def put_model(src):
        if src.lower().endswith(".gltf") and os.path.basename(os.path.dirname(src)) not in ("animals", "human"):
            d = os.path.dirname(src); dst = os.path.join(assets, os.path.basename(d))      # gltf + .bin + textures/ travel together
            if not os.path.exists(dst):
                shutil.copytree(d, dst)
            _slim(dst)
            return f"assets/{os.path.basename(d)}/{os.path.basename(src)}"
        return put(src)
    sex = {a["id"]: {"man": "Male", "woman": "Female"}.get(a["model"]) for a in sc["actors"]}
    for a in sc["actors"]:                                     # props drawn in code keep their natural size unless sized
        m_ = str(a.get("model", ""))
        if m_.startswith("proc:") and not (a.get("height") or a.get("length")):
            if m_ == "proc:sign":
                a["height"] = (a.get("size") or [1.1, .45])[1]
            else:
                a.update({"proc:dumbbell": {"length": .42}, "proc:muscle": {"length": 1.2}, "proc:bow": {"height": 1.5}, "proc:brain": {"length": .17}, "proc:cavity": {"length": 6}, "proc:trachea": {"height": .12}, "proc:lump": {"height": .03},
                          "proc:arrow": {"length": .85}, "proc:target": {"height": 2.0}, "proc:fan": {"length": 1.1}}.get(m_, {}))
    for a in sc["actors"]:
        if a["model"].startswith("outfit:") and "_" not in a["model"] and a.get("wear"):
            a["model"] = f"outfit:{sex.get(a['wear']['on']) or 'Male'}_{a['model'][7:]}"     # outfit:Peasant -> Male_/Female_ from the body
        m, extra = _model(a["model"])
        if os.path.basename(os.path.dirname(m)) == "animals":
            a["animal"] = True                                          # engine: matte fur, keeps its colour under any light
        if a.get("retarget") and not extra:                             # UE-rigged model: play our human animations on it
            extra = _model("man")[1]
        a["model"] = m if m.startswith("proc:") else put_model(m); a["anims"] = [put(x) for x in extra]
    W = sc.setdefault("world", {})
    if W.get("preset") == "studio":
        W.setdefault("fill", .45); W.setdefault("rim", .5)                # the studio is lit evenly already
    for k in ("sky",):
        if isinstance(W.get(k), str) and not W[k].startswith("#"):
            W[k] = put(os.path.join(LIB3D, W[k]))
    for g in [W.get("ground") or {}] + W.get("strips", []):
        if g.get("texture"):
            g["texture"] = put(os.path.join(LIB3D, g["texture"]))
    if isinstance(W.get("sky"), str) and W["sky"].startswith("#"):
        W["sky"] = int(W["sky"][1:], 16)
    for k in ("color", "deep", "lines"):                              # studio colours as "#rrggbb"
        if isinstance(W.get(k), str) and W[k].startswith("#"):
            W[k] = int(W[k][1:], 16)
    sc["font"] = put(os.path.join(LIB3D, "fonts", "helvetiker_bold.typeface.json"))
    for f in sc.get("fx", []):                                 # a logo picture printed on clothes / props travels with the page
        if f.get("type") == "print" and f.get("img") and not str(f["img"]).startswith("assets/"):
            src = f["img"] if os.path.isabs(f["img"]) else os.path.join(pdir, f["img"])
            f["img"] = put(src if os.path.exists(src) else os.path.join(REPO, f["img"]))
    credits = sorted({open(os.path.join(assets, d, "CREDITS.txt"), encoding="utf-8").read().strip()
                      for d in os.listdir(assets) if os.path.exists(os.path.join(assets, d, "CREDITS.txt"))})
    if credits:                                         # CC-BY models: these lines go in the video description
        open(os.path.join(pdir, "credits.txt"), "w", encoding="utf-8").write("3D models:\n" + "\n".join(credits) + "\n")
    cst = caption_style(sc)
    caps = captions(words, cst["chars"], cst["words"], cst) if words and sc.get("captions", True) is not False else []
    if cst.get("anim") == "cut":
        sc["captionAnim"] = "cut"
    cfont = ""
    if cst.get("font"):
        put(os.path.join(REPO, "library", "fonts", cst["font"]))
        cfont = f"@font-face{{font-family:CapFont;src:url(assets/{cst['font']});font-weight:100 1000}}"
    sc["captions"] = [{k: c[k] for k in ("id", "t", "until")} for c in caps]
    dur = sc["duration"]
    cap_html = "\n".join(f'  <div id="{c["id"][1:]}" class="clip cap" data-start="0" data-duration="{dur}" data-track-index="{3 + i % 2}">{c["text"]}</div>'
                         for i, c in enumerate(caps))
    aud = []
    if words or v.get("file") or v.get("audio"):
        aud.append(f'  <audio class="clip" data-start="0" data-duration="{dur}" data-track-index="20" src="assets/voice.mp3" data-volume="1"></audio>')
    if auto_on:                     # scenes with hand-placed sounds keep only those unless auto: true
        style = json.load(open(os.path.join(pdir, snd["style"]), encoding="utf-8")) if snd.get("style") else None
        sc["sfx"] = sc.get("sfx", []) + auto_sfx(sc, style)
    for i, e in enumerate(sc.get("sfx", [])):
        f = _sfx_file(e); put(os.path.join(SFX, f))
        aud.append(f'  <audio class="clip" data-start="{e["t"]:.3f}" data-duration="3" data-track-index="{21 + i % 8}" src="assets/{f}" data-volume="{e.get("vol", .6)}"></audio>')
    cshadow = {"soft": "0 2px 8px rgba(0,0,0,.6),0 0 2px rgba(0,0,0,.9)", "none": "none"}.get(
        cst.get("shadow"), "0 5px 0 rgba(8,12,20,.55),0 10px 28px rgba(0,0,0,.55),0 0 2px rgba(0,0,0,.9)")
    page = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width=1080, height=1920" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<script type="importmap">{{"imports":{{"three":"{THREE}build/three.module.js","three/addons/":"{THREE}examples/jsm/"}}}}</script>
<style>
html,body{{margin:0;width:1080px;height:1920px;overflow:hidden;background:#000}}
#root{{position:relative;width:1080px;height:1920px}} #c{{position:absolute;inset:0;width:1080px;height:1920px}}
{cfont}
.cap{{position:absolute;left:40px;right:40px;top:{cst['y']}px;text-align:center;font:{cst['weight']} {cst['size']}px/1.05 {'CapFont,' if cst.get('font') else ''}'Arial Black',Arial,sans-serif;
  color:{cst.get('color', '#fff')};{'text-transform:uppercase;' if cst.get('upper') else ''}letter-spacing:.5px;
  -webkit-text-stroke:{cst['stroke']}px rgba(8,12,20,.92);paint-order:stroke fill;
  text-shadow:{cshadow};opacity:0}}
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="1080" data-height="1920">
  <div class="clip" data-start="0" data-duration="{dur}" data-track-index="1"><canvas id="c" width="1080" height="1920"></canvas></div>
{cap_html}
{chr(10).join(aud)}
</div>
<script>window.SCENE = {json.dumps(sc, default=_jsn)};</script>
<script type="module" src="engine.js"></script>
</body></html>"""
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(page)
    print(f"[threed] {len(sc['actors'])} actors, {len(sc.get('acts', []))} acts, {len(sc.get('cams', []))} camera keys, "
          f"{len(sc.get('fx', []))} fx, {len(caps)} captions, {len(sc.get('sfx', []))} sfx, {dur:.1f} s -> {hf}")
    return hf, dur


def _slim(d, color=2048, data=1024):
    """downloaded models ship 4K textures (a 4096 PNG takes ~1 s to decode, per render worker): shrink the project copy to
    2K colour / 1K normal + roughness maps - same file names and formats, no visible change on a 1080x1920 short"""
    flag = os.path.join(d, ".slim")
    if os.path.exists(flag):
        return
    from PIL import Image
    n = 0
    for r, _, fs in os.walk(d):
        for f in fs:
            if not f.lower().endswith((".png", ".jpg", ".jpeg")):
                continue
            p = os.path.join(r, f); lim = data if re.search(r"normal|rough|metal|orm|occlusion|spec", f, re.I) else color
            try:
                im = Image.open(p)
                if max(im.size) <= lim:
                    continue
                im = im.resize((max(1, im.width * lim // max(im.size)), max(1, im.height * lim // max(im.size))), Image.LANCZOS)
                im.save(p, **({"quality": 90} if f.lower().endswith((".jpg", ".jpeg")) else {"optimize": False, "compress_level": 3})); n += 1
            except Exception:
                pass
    open(flag, "w").write(f"{n} textures shrunk\n")


def _black(mp4):
    """stretches of black frames (a render worker that started before the 3D scene finished loading) -> [(start, end)]"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", mp4, "-vf", "blackdetect=d=0.2:pix_th=0.04", "-an", "-f", "null", "-"],
                       capture_output=True, text=True)
    return [(float(x), float(y)) for x, y in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]


def _loud(p):
    """integrated loudness (LUFS) + true peak (dBTP) of a file's audio"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr); pk = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", r.stderr)
    return (float(i[-1]) if i else None), (float(pk[-1]) if pk and pk[-1] != "-inf" else None)


def _np_read(p):
    """wav -> float64 (samples x channels), sample rate (numpy + soundfile only: scipy took 20 s to import on a busy PC)"""
    import soundfile as sf
    return sf.read(p, always_2d=True, dtype="float64")


def _kweight_np(x, sr):
    """BS.1770 K-weighting (shelf + high-pass) applied in the frequency domain (magnitude of the two biquads)"""
    import numpy as np
    b1, a1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1, -1.69065929318241, .73248077421585]
    b2, a2 = [1.0, -2.0, 1.0], [1, -1.99004745483398, .99007225036621]
    n = len(x); N = 1 << (n - 1).bit_length()
    z = np.exp(-1j * np.pi * np.fft.rfftfreq(N, 1 / sr) / (sr / 2) * 1)  # e^{-jw}
    H = lambda b, a: (b[0] + b[1] * z + b[2] * z * z) / (a[0] + a[1] * z + a[2] * z * z)


    h = np.abs(H(b1, a1) * H(b2, a2))
    return np.fft.irfft(np.fft.rfft(x, N, axis=0) * h[:, None], N, axis=0)[:n]


def _lufs_np(x, sr):
    """BS.1770-4 integrated loudness: K-weighting, 400 ms blocks (75 % overlap), -70 LUFS + -10 LU gates"""
    import numpy as np
    y = _kweight_np(x, sr); n = int(.4 * sr); hop = n // 4
    if len(y) < n:
        return None
    p = np.cumsum(np.concatenate([np.zeros((1, y.shape[1])), y * y]), axis=0)
    st = np.arange(0, len(y) - n + 1, hop); zs = ((p[st + n] - p[st]) / n).sum(1)
    lk = -.691 + 10 * np.log10(np.maximum(zs, 1e-12)); g = zs[lk > -70]
    if not len(g):
        return None
    g2 = zs[(lk > -70) & (lk > -.691 + 10 * np.log10(g.mean()) - 10)]
    return float(-.691 + 10 * np.log10(g2.mean()))


def _up4_peak(x):
    """per-sample peak of the 4x oversampled signal (3 windowed-sinc fractional-delay filters between the samples),
    max over channels"""
    import numpy as np
    k = np.arange(-12, 13); pk = np.abs(x).max(1)
    for fr in (.25, .5, .75):
        h = np.sinc(k - fr) * np.kaiser(len(k), 8); h /= h.sum()
        for ch in range(x.shape[1]):
            pk = np.maximum(pk, np.abs(np.convolve(x[:, ch], h[::-1], "same")))
    return pk


def _runmax(v, w):
    """running maximum over a centred window of w samples (log-step doubling, no scipy)"""
    import numpy as np
    m = v.copy(); r = 1
    while r < w:
        s = min(r, w - r); a = m.copy()
        a[:-s] = np.maximum(m[:-s], m[s:]); m = a; r += s
    h = w // 2
    return np.concatenate([m[:0], np.full(h, m[0]), m])[:len(v)] if h else m   # shift so the window is centred


def _box(v, w):
    import numpy as np
    c = np.cumsum(np.concatenate([[0.0], v])); h = w // 2
    i = np.clip(np.arange(len(v)) - h, 0, len(v)); j = np.clip(np.arange(len(v)) - h + w, 0, len(v))
    return (c[j] - c[i]) / np.maximum(j - i, 1)


def _limit_np(x, ceil_db, sr=48000):
    """look-ahead true-peak limiter: gain reduction needed under the ceiling (4x oversampled peaks), held + smoothed over
    3 ms (it starts falling before the peak), then a 60 ms release; never less reduction than a peak needs"""
    import numpy as np
    c = 10 ** (ceil_db / 20); pk = _up4_peak(x)
    L = max(8, int(.0015 * sr)) * 2 + 1
    gr = 1 - np.minimum(1.0, c / np.maximum(pk, 1e-9))                # reduction needed at each sample
    gr = _box(_runmax(gr, 2 * L), L)                                   # attack: held + smoothed around the peak
    R = int(.06 * sr) | 1
    gr = np.maximum(gr, _box(_runmax(gr, 2 * R), R) * .6)              # release tail (softer, smaller)
    return x * (1 - gr)[:, None]


_MASTER_NP_MAX_S = 300      # a longer mix (a 3D documentary) is mastered by ffmpeg: the numpy master below holds the whole mix in float64
                            # several times over (a 12-min mix peaked at ~4.8 GB of RAM); 3D shorts (60-90 s) keep the numpy master


def _master_ff(raw, out, target=-14.0, tp_max=-1.0):
    """two-pass ffmpeg loudnorm (it streams: flat memory at any length) -> out (wav 48 kHz, 24-bit) at target LUFS, true peak under
    tp_max - .6; measured afterwards. -> (LUFS, true peak) | None when ffmpeg failed (the caller falls back to the numpy master)"""
    tp = tp_max - .6
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", raw, "-af", f"loudnorm=I={target}:TP={tp:.2f}:LRA=11:print_format=json",
                            "-f", "null", "-"], capture_output=True, text=True, timeout=1800)
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr or "")
        if r.returncode or not m:
            return None
        js = json.loads(m.group(0))
        if str(js.get("input_i")) in ("-inf", "inf", "nan"):            # silent: copied as it is (like the numpy master)
            shutil.copy(raw, out); return None, None
        af = (f"loudnorm=I={target}:TP={tp:.2f}:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
              f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true,aresample=48000")
        r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", raw, "-af", af, "-c:a", "pcm_s24le", out],
                           capture_output=True, text=True, timeout=1800)
        if r.returncode or not os.path.exists(out):
            return None
    except (subprocess.TimeoutExpired, ValueError, KeyError, OSError):
        return None
    li, pk = _loud(out)
    return (round(li, 2) if li is not None else None), (round(pk, 2) if pk is not None else None)


def _master(raw, out, target=-14.0, tp_max=-1.0):
    """raw mix (wav) -> out (wav) at target LUFS +/- .15 with the true peak under tp_max - .45 (headroom for AAC): gain +
    a look-ahead true-peak limiter, measured and corrected (one-pass loudnorm + a limiter landed at -15.2..-15.4 LUFS).
    Mixes over _MASTER_NP_MAX_S: the two-pass ffmpeg master (_master_ff), the numpy one only if ffmpeg fails."""
    import numpy as np, soundfile as sf
    try:
        inf = sf.info(raw); secs = inf.frames / float(inf.samplerate or 1)
    except Exception:
        secs = 0.0
    if secs > _MASTER_NP_MAX_S:
        r = _master_ff(raw, out, target, tp_max)
        if r is not None:
            return r
    x, sr = _np_read(raw)
    i0 = _lufs_np(x, sr)
    if i0 is None:
        sf.write(out, x, sr, subtype="PCM_24"); return None, None
    g, ceil, i, tp, y, last = target - i0, tp_max - .6, None, None, x, None
    for _ in range(5):
        y = _limit_np(x * 10 ** (g / 20), ceil, sr); i, tp = _lufs_np(y, sr), 20 * np.log10(max(_up4_peak(y).max(), 1e-9))
        if abs(i - target) <= .15 and tp <= tp_max - .45:
            break
        if tp > tp_max - .45:
            ceil -= tp - (tp_max - .5)
        # the limiter eats part of every dB added: step by the measured slope (secant), not 1:1
        slope = min(1.0, max(.25, (i - last[1]) / (g - last[0]))) if last and abs(g - last[0]) > .05 else .7
        last = (g, i); g += (target - i) / slope
    sf.write(out, y, sr, subtype="PCM_24")
    return round(i, 2), round(float(tp), 2)


def _frames(path):
    """the samples (frames) in a wav, 0 when it is missing or unreadable"""
    try:
        import soundfile as sf
        return int(sf.info(path).frames)
    except Exception:                                        # noqa: BLE001
        return 0


def _sound(hf, dur, tmp, tp_max=-1.0):
    """the page's own audio clips (voice + timed sound effects; a 3D documentary: voice + its ambient bed / music; same volumes)
    -> one wav exactly `dur` long, mastered to -14 LUFS (over _MASTER_NP_MAX_S: two-pass ffmpeg loudnorm). The ONE mix of every
    3D render: threed.render (shorts) and studio.doc3d.render (via _mix_and_encode); the HyperFrames fallback premixes the same
    clips with ffmix.hf_premix instead. Runs while the Chromes capture (it needs no frames).
    -> (master wav | None when the page has no audio clips, LUFS, true peak, error - never empty when the mix failed)"""
    html = open(os.path.join(hf, "index.html"), encoding="utf-8").read()
    clips = [(float(a), float(b), src, float(v)) for a, b, src, v in re.findall(
        r'<audio class="clip" data-start="([\d.]+)" data-duration="([\d.]+)"[^>]*src="([^"]+)" data-volume="([\d.]+)"', html)]
    if not clips:
        return None, None, None, ""
    os.makedirs(tmp, exist_ok=True)
    raw, mast = os.path.join(tmp, "raw.wav"), os.path.join(tmp, "master.wav")
    if not os.path.exists(raw):
        # ONE mix path for every 3D render - the 3D shorts and the 3D documentaries (studio.doc3d renders through _mix_and_encode):
        # - the safe mix (studio/ffmix.py): on ffmpeg 7+ the graph comes from a file with every short effect opened inside it (one
        #   -i per sound could freeze near the end - and this runs in a thread the render waits for); the voice and a long bed /
        #   music (FM.LONG_S+) stay normal inputs; ffmpeg 5 / 6 keep this one command. A mix whose output stops moving for 2 min is
        #   stopped and run once more the other way (the watchdog: never a fixed time limit that a slow PC's long documentary could hit)
        # - the length comes from a silent source exactly `dur` long inside the graph (duration=longest), never from apad: an
        #   endless apad spun ffmpeg 9.x forever, and apad=whole_dur was seen ignored ~1 run in 5 (the mix then ended at the last
        #   clip, short of the video). The silence adds 0 to every sample: the same mix, sample for sample
        # - never fall through to a silent video: a failed / stuck mix, or one that still comes out short, is an error with a
        #   message, and its half-written raw.wav is deleted (a rerun must never reuse it)
        # - ONE length for the silence, the cut and the check: `dur` to the millisecond (a scene.json "duration" like 21.4754 is cut at
        #   21.475 - measuring the mix against the unrounded 21.4754 called a correct mix 19 samples short)
        D = f"{dur:.3f}"
        cmd, parts, sounds, spans = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"], [], [], {}
        for i, (st, d, src, v) in enumerate(clips):
            cmd += ["-i", os.path.join(hf, src)]
            parts.append(f"[{i}:a]atrim=0:{d:.3f},asetpts=PTS-STARTPTS,aresample=48000,volume={v},adelay={int(st * 1000)}:all=1[a{i}]")
            if not os.path.basename(src).lower().startswith("voice") and d < FM.LONG_S:   # a short effect: opened inside the graph
                sounds.append(i); spans[f"a{i}"] = (int(st * 1000) / 1000.0, 0.0, d, os.path.join(hf, src))
        parts.append(f"anullsrc=r=48000:cl=stereo:d={D}[a_len]")
        parts.append("".join(f"[a{i}]" for i in range(len(clips))) + f"[a_len]amix=inputs={len(clips) + 1}:normalize=0:dropout_transition=0:"
                     f"duration=longest,atrim=0:{D}[aout]")
        args, want, err = cmd + ["-filter_complex", ";".join(parts), "-map", "[aout]", "-c:a", "pcm_s24le", raw], int(round(float(D) * 48000)), ""
        other = "one" if FM.graph_first() and len(subprocess.list2cmdline(args)) <= FM.CMD_MAX else "graph"
        for k in range(2):
            try:                                             # 2nd try (the 1st came out short): the other way
                FM.mix(args, sounds, os.path.join(tmp, "mix_graph.txt"), tag="[threed]", spans=spans, forced=other if k else None)
            except FM.MixError as e:
                err = (str(e) if e.stuck else e.err.strip()[-800:]) or f"audio mix failed (ffmpeg exit {e.rc})"
                break
            got = _frames(raw)
            if got >= want - 2:
                err = ""
                break
            err = f"audio mix came out short ({got / 48000:.3f} s of {D} s)"
            print(f"[threed] {err}" + (" - mixing again (the other way)" if not k else " again"))
            if os.path.exists(raw):
                os.remove(raw)
        if err:
            if os.path.exists(raw):
                os.remove(raw)                               # a half-written / short raw.wav must not be reused by the next run
            return None, None, None, err
    li, tp = _master(raw, mast, tp_max=tp_max)
    return mast, li, tp, ""


def _mix_and_encode(hf, frames, fps, dur, mp4, segments=None, pre=None):
    """frames (f00000.jpg ...) or already-encoded video segments (concatenated, not re-encoded) + the mastered sound
    (pre = a finished _sound() result, else made here) -> mp4. The delivered file is measured: a true peak over -1 dBTP after
    AAC masters the sound again with a lower ceiling."""
    if segments:
        lst = os.path.join(os.path.dirname(segments[0]), "segments.txt")
        open(lst, "w", encoding="utf-8").write("".join(f"file '{os.path.basename(x)}'\n" for x in segments))
        vin = ["-f", "concat", "-safe", "0", "-i", lst]
    else:
        vin = ["-framerate", str(fps), "-i", os.path.join(frames, "f%05d.jpg")]
    vcodec = ["-c:v", "copy"] if segments else ["-vf", "scale=out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                                                "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-color_range", "tv", "-r", str(fps)]
    tmp = os.path.join(os.path.dirname(mp4), "_mix")
    mast, li, tp, err = pre or _sound(hf, dur, tmp)
    if err:
        return False, err
    if not mast:
        r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + vin + vcodec + ["-t", f"{dur:.3f}", "-movflags", "+faststart", mp4],
                           capture_output=True, text=True)
        return r.returncode == 0 and os.path.exists(mp4), r.stderr[-800:]
    ok, tp_max = False, -1.0
    for k in range(2):
        if k:
            mast, li, tp, err = _sound(hf, dur, tmp, tp_max)
        r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + vin + ["-i", mast, "-map", "0:v", "-map", "1:a"] + vcodec +
                           ["-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.3f}", "-movflags", "+faststart", mp4], capture_output=True, text=True)
        ok, err = r.returncode == 0 and os.path.exists(mp4), r.stderr[-800:]
        if not ok or li is None:
            break
        fi, ftp = _loud(mp4)                                 # AAC can lift the true peak: measure the delivered file
        print(f"[threed] sound: {fi} LUFS, true peak {ftp} dBTP (master {li} / {tp})")
        if ftp is None or ftp <= -1.0:
            break
        tp_max -= (ftp + 1.0) + .2
    shutil.rmtree(tmp, ignore_errors=True)
    return ok, err


def _venc():
    """capture.js's segment encoder: "nvenc" / "amf" / "qsv" when this PC cuts clips on that graphics card (studio.enc - member
    report 2026-11-11: a Radeon PC encoded on the processor), else "x264" """
    try:
        return _enc.hw() or "x264"
    except Exception:
        return "x264"


def render(pdir, workers=None, engine=None):
    """fast path (default): N headless Chromes capture the frames straight from the page (capture.js), ffmpeg mixes the
    voice + effects and encodes. engine="hf" (or THREED_ENGINE=hf) = the HyperFrames renderer, also the automatic fallback."""
    import time as _t
    pdir = os.path.abspath(pdir); t0 = _t.time()
    hf, dur = build(pdir)
    out = os.path.join(pdir, "out"); os.makedirs(out, exist_ok=True)
    mp4 = os.path.join(out, "short.mp4"); log = os.path.join(out, "render.log")
    if (engine or os.environ.get("THREED_ENGINE", "fast")) != "hf":
        fps = 30; n = int(round(dur * fps)); nw = max(1, int(workers or 2)); frames = os.path.join(out, "frames")
        # each worker captures a contiguous share and encodes it while capturing (the card's encoder if any): no JPEG files,
        # no separate encode pass; the segments are joined without re-encoding
        segs = [os.path.join(frames, f"seg{k}.mp4") for k in range(nw)]
        env = dict(os.environ)
        venc0 = _venc()                              # one encoder for every segment (they are joined without re-encoding)
        from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
        # the sound (mix + master, 10-40 s on a busy PC) is made WHILE the Chromes capture: the end only muxes
        import threading
        pre = {}; shutil.rmtree(os.path.join(out, "_mix"), ignore_errors=True)   # never reuse an old render's raw mix
        th = threading.Thread(target=lambda: pre.setdefault("r", _sound(hf, dur, os.path.join(out, "_mix"))), daemon=True); th.start()
        got = 0
        # the card's encoder failing IN the capture (stuck / exited / a failed segment - 2026-11-11 review: its tiny test can pass while
        # the 1080x1920 capture fails) = the card off for enc (no re-test: tried again after 10 min) and ONE more capture on the
        # processor, before the HyperFrames fallback (~4x slower) - every later 3D short then starts on the processor too
        for venc in [venc0] + (["x264"] if venc0 != "x264" else []):
            shutil.rmtree(frames, ignore_errors=True); os.makedirs(frames)
            env["THREED_VENC"] = venc
            t_cap = _t.time()
            ps = [subprocess.Popen(["node", os.path.join(HERE, "capture.js"), hf, frames, "segment", str(fps), str(n), str(k), str(nw), segs[k]],
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env) for k in range(nw)]
            logs = []
            for p in ps:
                o, _ = p.communicate(); logs.append(o)
                print("\n".join(l for l in o.splitlines() if "loaded" in l or "done" in l or "capture]" in l))
            open(log, "w", encoding="utf-8").write("\n".join(logs))
            print(f"[threed] build {t_cap - t0:.0f} s, capture {_t.time() - t_cap:.0f} s (wall, {nw} Chromes, {venc})")
            th.join()
            got = n if all(os.path.exists(x) and os.path.getsize(x) > 1000 for x in segs) else 0
            if all(p.returncode == 0 for p in ps) and got == n:
                if os.path.exists(mp4):
                    os.remove(mp4)
                t_enc = _t.time(); ok, err = _mix_and_encode(hf, frames, fps, dur, mp4, segs, pre.get("r"))
                print(f"[threed] joined {nw} segments + sound in {_t.time() - t_enc:.0f} s ({venc})")
                if ok:
                    shutil.rmtree(frames, ignore_errors=True)
                    print(f"[threed] rendered {mp4} in {_t.time() - t0:.0f} s ({n} frames, {nw} workers)")
                    return True
                print("[threed] encode failed:", err)
                break                                # (the join / mix failed - not the card: no second capture)
            said = "\n".join(logs)
            card = venc != "x264" and re.search(r"segment encoder \(\w+\) (?:stuck|exited)|segment encode failed", said)
            if not card:
                break                                # (a page / Chrome problem: the processor would not help)
            try:
                from studio import enc as _enc
                if venc in _enc.HW and _enc.on(venc):
                    _enc._off(venc, "a 3D capture failed on it")
                    _enc._say_off(venc, "failed in a 3D short's capture" + (" (stuck)" if "stuck" in said else ""))
            except Exception:                            # noqa: BLE001 - the second capture runs anyway
                pass
            print(f"[threed] the {venc} encoder failed in the capture - capturing again on the processor (x264)")
        print(f"[threed] fast render failed ({got}/{n} frames) - falling back to the HyperFrames renderer")
    npx = "npx.cmd" if os.name == "nt" else "npx"
    FM.hf_premix(hf, tag="[threed]")                     # voice + sound effects -> one premixed track (studio/ffmix.py)
    # heavy scenes (characters + HDRI) can take > 45 s to load on a busy PC: give each worker 3 min before it starts capturing
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    for attempt, w in enumerate([workers or "auto", 1]):
        if os.path.exists(mp4):
            os.remove(mp4)                                 # never mistake the last render for this one
        r = subprocess.run([npx, "--prefix", REPO, "hyperframes", "render", "-o", mp4, "-q", "standard", "--sdr", "-w", str(w),
                            "--player-ready-timeout", "180000"], cwd=hf, capture_output=True, text=True)
        open(log, "w", encoding="utf-8").write(r.stdout + "\n" + r.stderr)
        ok = os.path.exists(mp4)
        bad = [b for b in _black(mp4) if b[1] - b[0] > .3] if ok else []
        if ok and not bad:
            break
        if bad:
            print(f"[threed] black frames at {', '.join(f'{x:.1f}-{y:.1f} s' for x, y in bad)} - " +
                  ("rendering again with 1 worker" if attempt == 0 else "still black: check the scene loads (models / sky)"))
    wk = re.findall(r'Reduced auto worker count[^\n]*?"to":(\d+)', r.stdout + r.stderr)
    print("[threed]", "rendered" if ok and not bad else "render FAILED" if not ok else "rendered WITH BLACK FRAMES", mp4,
          f"in {_t.time() - t0:.0f} s" + (f" (renderer cut to {wk[-1]} worker(s) - heavy frames)" if wk else ""))
    if not ok:
        print(r.stdout[-1500:], r.stderr[-800:])
    return ok and not bad


# ------------------------------------------------------------------ framing check (no render): who is in each shot, cut off, too close
def check(pdir, opt=None):
    """build, then for every camera shot sample its start / middle / end: each visible actor's place on the 9:16 frame.
    The shot's subject [id] (the actor the camera looks at, else the one nearest the target) is flagged OFF (not in frame),
    HEAD CUT, SIDE CUT (off-centre and cut by the frame side) or tiny (< 8 % of the frame height); other actors only say "in frame".
    Feet cut = a normal close-up. Standing height is assumed: an actor lying / crouching (Death, Crouch) sits lower than flagged.
    Then one headless Chrome measures every sample's real pixels (~30 s; "fast" as 2nd argument or THREED_CHECK_FAST=1 skips it):
    EMPTY FRAME = more than 70 % of the frame is floor / backdrop / sky (actors, props and effects cover < 30 %) and the
    subject is not a whole figure filling 45-110 % of the frame height (a full shot of one person on the studio passes);
    first-person shots need 15 % (the hands + what they hold). Transitions (push / whip / blink) are not judged.
    Also: SIGN IN HOOK (a proc:sign board showing in the first 35 % / 4.5 s), LOOP MISMATCH (scenes with "end_pad" = loop
    endings: the last frame must look like frame 0; mean pixel difference > 14 %)."""
    import math
    pdir = os.path.abspath(pdir); hf, dur = build(pdir)
    html = open(os.path.join(hf, "index.html"), encoding="utf-8").read()
    S = json.loads(re.search(r"window\.SCENE = (\{.*?\});</script>", html, re.S).group(1))
    state, A = _motion(S)
    pos = lambda aid, t: state(aid, t)[0]

    def proj(fid, t):                                  # where a followed projectile is (straight line + arc, video time)
        f = next(x for x in S["fx"] if x.get("type") == "projectile" and x.get("id") == fid)
        def end(v, tt):
            if isinstance(v, list):
                return v
            aid = v if isinstance(v, str) else v.get("actor"); g = pos(aid, tt); h = A[aid].get("height") or 1.8
            o = (v.get("offset") if isinstance(v, dict) else None) or [0, 0, 0]
            return [g[0] + o[0], (v.get("y", h * .55) if isinstance(v, dict) else h * .55) + o[1], g[1] + o[2]]
        a, b = end(f["from"], f["t"]), end(f["to"], f["until"])
        k = min(1, max(0, (t - f["t"]) / max(1e-4, f["until"] - f["t"])))
        q = [a[i] + (b[i] - a[i]) * k for i in range(3)]; q[1] += 4 * f.get("arc", 0) * k * (1 - k)
        d = [b[i] - a[i] for i in range(3)]; n = math.sqrt(sum(x * x for x in d)) or 1
        return q, [x / n for x in d]

    def pt(v, t):
        if isinstance(v, list):
            return v
        if v.get("pov"):                                # first person: the eyes of the actor, looking ahead / down
            g = pos(v["pov"], t); f_ = state(v["pov"], t)[1]; h = A[v["pov"]].get("height") or 1.8
            eye = [g[0] + math.sin(f_) * .1, h * .97, g[1] + math.cos(f_) * .1]
            if v.get("role") != "look":
                return eye
            lk = v.get("look", "ahead")
            if isinstance(lk, list):
                return lk
            dy = {"down": -1.2, "hands": -.75}.get(lk, -.35); dd = {"down": .9, "hands": .7}.get(lk, 3)
            if v.get("pitch") is not None:
                dy, dd = -math.sin(math.radians(v["pitch"])) * 2, math.cos(math.radians(v["pitch"])) * 2; f_ += math.radians(v.get("yaw", 0))
            return [eye[0] + math.sin(f_) * dd, eye[1] + dy, eye[2] + math.cos(f_) * dd]
        if v.get("path"):                               # fly key: straight segments between its points
            ps = [pt(x, t) if not isinstance(x, list) else x for x in v["path"]]
            if len(ps) == 1:
                return ps[0]
            u = min(1, max(0, (t - v.get("_t0", 0)) / max(.05, v.get("_dur", 1))))
            if v.get("role") == "ahead":
                u = min(1, u + .08)
            x = u * (len(ps) - 1); j = min(int(x), len(ps) - 2); f_ = x - j
            q = [ps[j][i] + (ps[j + 1][i] - ps[j][i]) * f_ for i in range(3)]
            if v.get("role") == "ahead":
                d = [ps[j + 1][i] - ps[j][i] for i in range(3)]; n = math.sqrt(sum(z * z for z in d)) or 1
                q = [q[i] + d[i] / n * 3 for i in range(3)]
            return q
        if v.get("follow"):                             # same maths as the engine: braked camera behind / beside, looking through it
            q, d = proj(v["follow"], t); f_ = next(x for x in S["fx"] if x.get("id") == v["follow"])
            a0, _ = proj(v["follow"], f_["t"]); b0, _ = proj(v["follow"], f_["until"])
            ln = math.dist(a0, b0) or .01; kc = max(0, 1 - v.get("stop", 1.5) / ln)
            k_ = min(1, max(0, (t - f_["t"]) / max(1e-4, f_["until"] - f_["t"])))
            qc = proj(v["follow"], f_["t"] + min(k_, kc) * (f_["until"] - f_["t"]))[0]
            r_ = [d[2], 0, -d[0]]; nr = math.hypot(r_[0], r_[2]) or 1; r_ = [-x / nr for x in r_]
            u_ = [r_[1] * d[2] - r_[2] * d[1], r_[2] * d[0] - r_[0] * d[2], r_[0] * d[1] - r_[1] * d[0]]
            C = [qc[i] - d[i] * v.get("back", .55) + r_[i] * v.get("side", .4) + u_[i] * v.get("up", .12) for i in range(3)]
            if v.get("role") != "look":
                return C
            pc = [q[i] - C[i] for i in range(3)]; n_ = math.sqrt(sum(x * x for x in pc)) or 1; ah = v.get("ahead", 3)
            return [q[i] + pc[i] / n_ * ah + r_[i] * ah * .09 * v.get("frame", 1) for i in range(3)]
        ids = v.get("actors") or [v["actor"]]; ps = [pos(i, t) for i in ids]
        q = [sum(x[0] for x in ps) / len(ps), sum(x[1] for x in ps) / len(ps)]; o = v.get("offset", [0, 0, 0])
        rise = sum(getattr(x, "y", 0) - (A[i].get("y") or 0) for x, i in zip(ps, ids)) / len(ps)   # a flying actor takes its camera up
        return [q[0] + o[0], v.get("y", 0) + o[1] + rise, q[1] + o[2]]

    K = S["cams"]; rows = []; samples = []
    def set_at(t):                                     # the per-shot set on at story time t ("set" on a camera key holds until the next)
        cur = None
        for k in K:
            if k["t"] > t:
                break
            if "set" in k:
                cur = k["set"]
        return cur
    for i, k in enumerate(K):                              # fly keys: when their path starts and how long it takes
        for v in (k.get("pos"), k.get("look")):
            if isinstance(v, dict) and v.get("path"):
                v["_t0"] = k["t"]; v["_dur"] = k.get("dur") or ((K[i + 1]["t"] if i + 1 < len(K) else dur) - k["t"])
    sub = lambda u, v: [u[i] - v[i] for i in range(3)]
    dot = lambda u, v: sum(u[i] * v[i] for i in range(3))
    norm = lambda u: [x / (math.sqrt(dot(u, u)) or 1) for x in u]
    cross = lambda u, v: [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
    rw = S.get("rewind"); segs = []                       # a rewind splits the story: before it (1) and after it (2)
    for ph, KK, lo, hi in ([(1, K, 0, dur)] if not rw else [(1, [c for c in K if c.get("ph", 0) != 2], 0, rw["T"]),
                                                          (2, [c for c in K if c.get("ph", 0) != 1], rw["T"] - rw["N"], dur - rw["D"] - rw["N"])]):
        for j, a in enumerate(KK):
            e = min(KK[j + 1]["t"] if j + 1 < len(KK) else hi, hi); s0 = max(a["t"], lo)
            if e - s0 < .05:
                continue
            segs.append((K.index(a), a, KK[j + 1] if j + 1 < len(KK) and not KK[j + 1].get("cut") else a, s0, e, ph))
    def ease(k, e):                                    # the engine's eases
        return (k * k if e in ("in", "drop") else 1 - (1 - k) ** 2 if e == "out" else k if e == "linear" else
                1 + 2.70158 * (k - 1) ** 3 + 1.70158 * (k - 1) ** 2 if e == "back" else 2 * k * k if k < .5 else 1 - (-2 * k + 2) ** 2 / 2)
    def orbit_pos(a, t):                               # an orbit key places the camera itself (degrees around the look point)
        ob = a["orbit"]; c = pt(a["look"], t); j = K.index(a)
        span = max(.05, K[j + 1]["t"] - a["t"]) if j + 1 < len(K) else max(.05, ob.get("dur") or 2)
        u = ease(min(1, max(0, (t - a["t"]) / span)), ob.get("ease", "inout"))
        pr = lambda v: v[0] + (v[1] - v[0]) * u if isinstance(v, list) else v
        lid = (a["look"].get("actors") or [a["look"].get("actor")])[0] if isinstance(a.get("look"), dict) else None
        ang = math.radians(ob["from"] + (ob.get("to", ob["from"]) - ob["from"]) * u) if "from" in ob else ob.get("start", 0) + (t - a["t"]) * ob.get("speed", 0)
        if ob.get("relative") and lid in A:
            ang += state(lid, t)[1]
        rise = getattr(pos(lid, t), "y", 0) - (A[lid].get("y") or 0) if "from" in ob and lid in A else 0
        R = pr(ob.get("radius", 6)); return [c[0] + math.sin(ang) * R, pr(ob.get("height", 2)) + rise, c[2] + math.cos(ang) * R]
    sc0 = json.load(open(os.path.join(pdir, "scene.json"), encoding="utf-8")); cst = caption_style(sc0); sc_cap = sc0.get("captions", True) is not False
    capon = lambda tv: any(c["t"] <= tv < c["until"] for c in S.get("captions") or [])
    capface = lambda hx, hy, hr: abs(hx - 540) < 420 and hy - .4 * hr < cst["y"] + 1.25 * cst["size"] and hy + .8 * hr > cst["y"] - .2 * cst["size"]   # eyes..chin x caption
    capest = {}                                        # row -> (actor, eyes y) where the maths says the captions cover the eyes
    # words that NAME an actor ("gorilla" -> the gorilla): that actor must be in frame while the word is spoken.
    # names = the actor's "names" list, else its id + the animal / model file name (Bull, Wolf ...)
    wl = json.load(open(os.path.join(pdir, "words.json"))) if os.path.exists(os.path.join(pdir, "words.json")) else []
    norm_w = lambda w: re.sub(r"(?<=[a-z]{3})s$", "", re.sub(r"\W", "", w).lower())
    NAMES = {}
    for aid, ac in A.items():
        if ac.get("wear") or ac.get("attach"):
            continue
        nm = ac.get("names") or [aid] + ([os.path.splitext(os.path.basename(ac.get("model", "")))[0]] if "animals" in str(ac.get("model", "")) or "/" not in str(ac.get("model", "")) and ac.get("model", "")[:1].isupper() else [])
        for n in nm:
            if len(n) > 2:
                NAMES.setdefault(norm_w(n), []).append(aid)
    def story(tv):                                     # video time of a word -> story time (after a rewind) or None inside it
        if not rw or tv < rw["T"]:
            return tv
        return None if tv < rw["T"] + rw["D"] else tv - rw["D"] - rw["N"]
    cur_ph = 1
    for i, a, b, st0, end, ph in segs:
        if ph != cur_ph:
            state, A = _motion(S, ph); cur_ph = ph
        named = []
        for w in wl:
            st = story(w["s"] + .05)
            if st is not None and st0 <= st < end and norm_w(w["w"]) in NAMES and (not rw or (ph == 1) == (w["s"] < rw["T"])):
                named.append((st, w["w"], NAMES[norm_w(w["w"])]))
        for t, nword, nids in [(st0 + (end - st0) * fr, None, None) for fr in (0.05, 0.5, 0.95)] + named:
            k = 0 if b is a else (t - a["t"]) / max(.01, b["t"] - a["t"])
            P = orbit_pos(a, t) if a.get("orbit") else [x + (y - x) * k for x, y in zip(pt(a.get("pos"), t), pt(b.get("pos") or a.get("pos"), t))]
            L = [x + (y - x) * k for x, y in zip(pt(a["look"], t), pt(b["look"], t))]
            fov = (a.get("fov") or 42) + ((b.get("fov") or 42) - (a.get("fov") or 42)) * k
            f = norm(sub(L, P)); r = norm(cross(f, [0, 1, 0])); u = cross(r, f); th = math.tan(math.radians(fov) / 2); tw = th * 1080 / 1920
            look = a["look"] if isinstance(a["look"], dict) else None    # the shot's subject: the actor the camera looks at, else the nearest to the target
            vis = [aid for aid, ac in A.items() if not ac.get("wear") and not ac.get("attach") and ac.get("show", 0) <= t < ac.get("hide", 1e9)
                   and not str(ac.get("model", "")).startswith(("proc:cavity", "proc:track"))   # a cavity / a stunt track is a set, not a subject
                   and (not ac.get("set") or set_at(t) in ([ac["set"]] if isinstance(ac["set"], str) else ac["set"]))]   # per-shot sets
            subjs = [q for q in (look.get("actors") or [look.get("actor")]) if q in vis] if look else []
            subj = subjs[0] if subjs else min(vis, key=lambda q: (pos(q, t)[0] - L[0]) ** 2 + (pos(q, t)[1] - L[2]) ** 2, default=None)
            seen = []; box = {}; fg = {}; inframe = {}; share = {}; head = {}
            for aid in vis:
                ac = A[aid]; g = pos(aid, t); h = (ac.get("height") or ac.get("length") or 1.8) * getattr(g, "s", 1); gy = getattr(g, "y", ac.get("y", 0))
                d0 = sub([g[0], gy, g[1]], P); d1 = sub([g[0], gy + h, g[1]], P)
                if ac.get("rot"):                          # a rotated prop (a muscle lying on its side): its real middle, ~half as thick
                    rx, ry, rz = [math.radians(v) for v in ac["rot"]]
                    ux, uy = -math.sin(rz), math.cos(rz); uy, uz = uy * math.cos(rx), uy * math.sin(rx)
                    ux, uz = ux * math.cos(ry) + uz * math.sin(ry), -ux * math.sin(ry) + uz * math.cos(ry)
                    c_ = [g[0] + ux * h / 2, gy + uy * h / 2, g[1] + uz * h / 2]
                    d0 = sub([c_[0], c_[1] - h * .22, c_[2]], P); d1 = sub([c_[0], c_[1] + h * .22, c_[2]], P)
                z0, z1 = dot(d0, f), dot(d1, f)
                if isinstance(a.get("pos"), dict) and a.get("pos").get("pov") == aid:
                    flag = "first person (the lens is its eyes)"
                elif min(z0, z1) < .1:
                    flag = "OFF (behind camera)"
                else:
                    y0, y1 = dot(d0, u) / z0 / th, dot(d1, u) / z1 / th; cx = (dot(d0, r) / z0 + dot(d1, r) / z1) / 2 / tw
                    hw = .28 * h / ((z0 + z1) / 2) / tw; span = (y1 - y0) / 2
                    flag = ("OFF" if abs(cx) > 1 + hw or y1 < -1 or y0 > 1 else "HEAD CUT" if y1 > 1.02 else
                            "SIDE CUT" if abs(cx) > .6 and abs(cx) + hw > 1.02 else "tiny" if span < .08 else "ok") + f" {span * 100:.0f}% tall x={cx:+.2f}"
                    share[aid] = max(0, min(1, cx + hw) - max(-1, cx - hw)) / max(1e-6, 2 * hw)   # how much of its width is in the frame
                    if not ac.get("length") and not ac.get("rot"):     # where its eyes are on the 1920 px frame (CAPTION ON FACE)
                        de = sub([g[0], gy + h * .9, g[1]], P); ze = dot(de, f)
                        if ze > .1:
                            head[aid] = ((1 + dot(de, r) / ze / tw) / 2 * 1080, (1 - dot(de, u) / ze / th) / 2 * 1920, h * .13 / ze / th * 960)
                    if a.get("detail") and (aid == subj or aid in subjs) and flag.startswith(("HEAD", "SIDE", "tiny")):
                        flag = "detail " + re.sub(r"^(HEAD CUT|SIDE CUT|tiny) ", "", flag)   # "detail": true = a close-up on a part, on purpose"
                    if not ac.get("length"):
                        fg[aid] = (cx - hw * .6, cx + hw * .6, y0, y1, (z0 + z1) / 2)
                        bw = hw * .6                       # body width without the arms out
                        box[aid] = (cx - bw, cx + bw, y0, y1, (z0 + z1) / 2)
                inframe[aid] = flag
                if aid == subj or aid in subjs:
                    seen.insert(0, f"[{aid}] {flag}")
                elif flag.startswith(("ok", "SIDE", "HEAD")):
                    seen.append(f"{aid}: in frame")
            for o in vis if not (isinstance(a.get("pos"), dict) and a.get("pos").get("pov")) else []:   # the lens inside a body (not first-person shots)
                g = pos(o, t); ho = (A[o].get("height") or 1.8) * getattr(g, "s", 1); gy = getattr(g, "y", 0)
                if not A[o].get("length") and math.hypot(g[0] - P[0], g[1] - P[2]) < .35 * ho / 1.8 and (P[1] < ho if gy == (A[o].get("y") or 0) else gy < P[1] < gy + ho) and seen:
                    seen[0] = seen[0].split("]")[0] + f"] BLOCKED: camera inside {o}"; break
            for o, (ol, orr, o0, o1, do) in fg.items():    # a non-subject actor (an OTS shoulder) eating the frame - IN FRONT of the
                if o not in [subj] + subjs and seen and (subj not in fg or do < fg[subj][4]):   # subject (a body behind it is a backdrop)
                    cov = max(0, min(1, orr) - max(-1, ol)) * max(0, min(1, o1) - max(-1, o0)) / 4
                    if cov > .3:
                        seen[0] = seen[0].split("]")[0] + f"] FOREGROUND BLOCK: {o} covers {cov * 100:.0f}% of the frame"; break
            for q in [subj] + subjs:                       # someone standing between the lens and the subject hides it
                if q not in box or not seen or "BLOCKED" in " ".join(seen):
                    continue
                l, rr, b0, b1, dq = box[q]; l, rr = max(l, -1), min(rr, 1); b0 = max(b0 + (b1 - b0) * .35, -1); b1 = min(b1, 1)
                for o, (ol, orr, o0, o1, do) in box.items():
                    if o == q or do > dq - .4:
                        continue
                    cov = max(0, min(rr, orr) - max(l, ol)) * max(0, min(b1, o1) - max(b0, o0)) / max(1e-6, (rr - l) * (b1 - b0))
                    if cov > .45:
                        k_ = next(j for j, x in enumerate(seen) if x.startswith(f"[{q}]"))
                        seen[k_] = f"[{q}] BLOCKED by {o} ({cov * 100:.0f}% hidden)"; break
            fol = a.get("pos").get("follow") if isinstance(a.get("pos"), dict) else None
            if fol:                                        # a projectile-follow shot: its subject is the projectile
                q, _ = proj(fol, t); dq = sub(q, P); zq = dot(dq, f)
                if zq < .05:
                    seen.insert(0, f"[{fol}] OFF (behind camera)")
                else:
                    qx, qy = dot(dq, r) / zq / tw, dot(dq, u) / zq / th
                    seen.insert(0, f"[{fol}] {'OFF' if abs(qx) > .95 or abs(qy) > .95 else 'ok'} projectile x={qx:+.2f} y={qy:+.2f}")
                seen = [x for x in seen if not x.startswith("[") or x.startswith(f"[{fol}]")]
            for cid, ca in A.items():                      # crowds: where the copies stand (the actor's spot + "spread")
                cr = ca.get("crowd")
                if not cr or not (ca.get("show", 0) <= t < ca.get("hide", 1e9)):
                    continue
                em = cr.get("emerge") if isinstance(cr.get("emerge"), dict) else {}
                if (isinstance(em.get("t"), (int, float)) and t < em["t"]) or (isinstance(cr.get("until"), (int, float)) and t >= cr["until"]):
                    continue                               # the copies are not there yet / any more
                g = pos(cid, t); sp = cr.get("spread", 8); sp = sp if isinstance(sp, list) else [sp, sp]
                if cr.get("layout") == "line" and cr.get("axis") == "z":
                    sp = [sp[1], sp[0]]                    # a rank along z
                cv = cr.get("converge"); sq = 1.0                # how far the copies have closed in (video time, no slow-mo)
                if isinstance(cv, dict) and isinstance(cv.get("t"), (int, float)):
                    u = min(1, max(0, (t - cv["t"]) / max(.05, cv.get("dur", 1.5)))); u = u * u * (3 - 2 * u)
                    sq = 1 + (cv.get("to", .35) - 1) * u
                dxg, dzg = P[0] - g[0], P[2] - g[1]
                gy = getattr(g, "y", 0); lift = max([0] + [x for x in ([cr["lift"]] if isinstance(cr.get("lift"), (int, float)) else cr.get("lift") or [])])
                if cr.get("layout") == "v":
                    dzg += sp[1] / 2                       # a V trails behind its leader (-z)
                if cr.get("layout") == "ring":
                    rr = sp[0] / 2 * sq; inside = abs(math.hypot(dxg, dzg) - rr) < 1.4
                else:
                    inside = abs(dxg) < sp[0] * sq / 2 + .7 and abs(dzg) < sp[1] * sq / 2 + .7
                if inside and gy - .3 < P[1] < gy + 2.0 + lift and seen:     # bodies a metre from the lens fill the frame: a fail, not a note
                    seen[0] = seen[0].split("]")[0] + f"] LENS BLOCKED: camera among the copies of crowd {cid} (lifted over the heads in the render; move it out)"
                dg = sub([g[0], gy + 1, g[1]], P); zg = dot(dg, f)
                if zg > .3 and abs(dot(dg, r) / zg / tw) < 1.2:
                    seen.append(f"crowd {cid}: {cr.get('n', 10)} in frame")
                for q_ in [subj] + subjs:                  # the crowd stands between the lens and the subject
                    if q_ and q_ != cid and q_ in A and seen and not seen[0].startswith(f"[{q_}] BLOCKED"):
                        gs = pos(q_, t); ds = math.dist([gs[0], gs[1]], [P[0], P[2]]); dc = math.dist([g[0], g[1]], [P[0], P[2]])
                        to_s = [gs[0] - P[0], gs[1] - P[2]]; to_c = [g[0] - P[0], g[1] - P[2]]
                        lat = abs(to_s[0] * to_c[1] - to_s[1] * to_c[0]) / (math.hypot(*to_s) or 1)
                        if dc + max(sp) / 2 < ds - .5 and lat < max(sp) / 2 and seen and seen[0].startswith(f"[{q_}]"):
                            seen[0] = f"[{q_}] BLOCKED by crowd {cid}"
            if nword:                                      # the word names an actor: is it on screen - and not half out of it?
                if not any(inframe.get(q, "OFF").startswith(("ok", "SIDE", "HEAD", "tiny", "detail")) for q in nids):
                    rows.append(f"shot {i} @{t:5.2f}s  [{nids[0]}] NAMED OFF: \"{nword}\" is spoken but {nids[0]} is not in frame")
                elif not a.get("detail") and max(share.get(q, 1) for q in nids) < .55:
                    q = max(nids, key=lambda x: share.get(x, 1))
                    rows.append(f"shot {i} @{t:5.2f}s  [{q}] NAMED CUT: \"{nword}\" is spoken but only {share[q] * 100:.0f}% of {q}'s width is in frame "
                                f"(the frame side cuts it) - a two-shot (\"shot\": \"two\") or pull back")
                continue
            cf = None                                      # the subtitle band over the subject's eyes (estimate; the pixel pass measures the pose)
            if sc_cap and capon(t if not rw or ph == 1 else t + rw["D"] + rw["N"]) and not (isinstance(a.get("pos"), dict) and a.get("pos").get("pov")):
                for q in [subj] + subjs:
                    if q in head and inframe.get(q, "").startswith(("ok", "HEAD", "SIDE", "detail")) and capface(*head[q]):
                        cf = (q, head[q][1]); break
            rows.append(f"shot {i} @{t:5.2f}s  " + " | ".join(seen)); samples.append((len(rows) - 1, ph, t, (seen[0] if seen else "") + (" <pov>" if isinstance(a.get("pos"), dict) and a.get("pos").get("pov") else "")
                                                                                        + (" <detail>" if a.get("detail") else "")))
            if cf:
                capest[len(rows) - 1] = cf
    for a in S["actors"]:                                  # the subscribe board belongs after the hook has paid off (or at the end)
        if str(a.get("model", "")).startswith("proc:sign") and a.get("show", 0) < max(4.5, .35 * dur):
            rows.append(f"sign {a['id']} @{a.get('show', 0):5.2f}s  [{a['id']}] SIGN IN HOOK: the board shows in the first 35 % - move it near the end")
        if str(a.get("model", "")).startswith("proc:sign") and PLACEHOLDER.match(str(a.get("sub", "x"))):
            rows.append(f"sign {a['id']}  [{a['id']}] PLACEHOLDER: \"{a.get('sub')}\" on the board")
    capmsg = lambda q, y: f" | [{q}] CAPTION ON FACE: the captions (y {cst['y']} px) cover its face (eyes at y {y:.0f} px) - frame the head higher (look y lower) or move the captions"
    heads = _check_pixels(pdir, hf, S, dur, rows, samples) if not (opt == "fast" or os.environ.get("THREED_CHECK_FAST") == "1") else None
    for ri, ph, t, subj in samples:                    # CAPTION ON FACE: the real eyes (pixel pass) when measured, else the estimate
        tv = t if not rw or ph == 1 else t + rw["D"] + rw["N"]
        hm = heads.get(round(min(max(0, tv), dur - .04), 3)) if heads else None
        q = re.match(r"\[(\w+)\]", subj); q = q.group(1) if q else None
        if hm is not None:
            if q in hm and sc_cap and capon(tv) and "<pov>" not in subj and capface(*hm[q]):
                rows[ri] += capmsg(q, hm[q][1])
        elif ri in capest:
            rows[ri] += capmsg(*capest[ri])
    print("\n".join(rows))
    bad = [r for r in rows if re.search(r"\] (OFF|HEAD CUT|SIDE CUT|tiny|BLOCKED|FOREGROUND|LENS BLOCKED|NAMED OFF|NAMED CUT|CAPTION ON FACE|SIGN IN HOOK|PLACEHOLDER)|EMPTY FRAME|LOOP MISMATCH", r)]
    print(f"[threed] check: {len(bad)} problems (OFF / HEAD CUT / SIDE CUT / tiny / BLOCKED / FOREGROUND BLOCK / EMPTY FRAME / ...) in {len(rows)} samples"
          + (" - fix those cameras before rendering" if bad else " - framing looks fine"))
    return bad


def _check_pixels(pdir, hf, S, dur, rows, samples):
    """real pixels for check: coverage of every sample (EMPTY FRAME) + frame 0 vs the last frame (LOOP MISMATCH)"""
    rw = S.get("rewind")
    def video_t(t, ph):                                    # sample times are story times; the page seeks video time
        return t if not rw or ph == 1 else t + rw["D"] + rw["N"]
    ts = [round(min(max(0, video_t(t, ph)), dur - .04), 3) for _, ph, t, _ in samples]
    loop = "end_pad" in S or S.get("loop")
    last = dur - 1 / 30
    if isinstance(S.get("end"), dict):                     # a lunge / fade to black: compare the frame just before it
        last = dur - (S["end"].get("dur") or S["end"].get("fade") or .4) - .1
    shots_ = [0.0, round(last, 3)] if loop else []
    od = os.path.join(pdir, "out", "check"); shutil.rmtree(od, ignore_errors=True)
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    r = subprocess.run(["node", os.path.join(HERE, "capture.js"), hf, od, "coverage", ",".join(f"{x:.3f}" for x in ts), ",".join(f"{x:.3f}" for x in shots_)],
                       capture_output=True, text=True)
    cov = {}
    for l in r.stdout.splitlines():
        if l.startswith("cov "):
            _, t, v = l.split(); cov[round(float(t), 3)] = float(v)
    heads = {}
    for l in r.stdout.splitlines():
        if l.startswith("head "):
            _, t, js = l.split(" ", 2); heads[round(float(t), 3)] = json.loads(js)
    if r.returncode or not cov:
        print("[threed] check: pixel pass failed (framing rows only): " + (r.stderr or r.stdout)[-600:]); return None
    trans = []                                             # transitions are dark / blurred on purpose: not judged
    for k in S.get("cams", []):
        kt = k.get("tv", k["t"]); fly = isinstance(k.get("pos"), dict) and k["pos"].get("path")
        td = lambda d0: k.get("tdur") or (None if fly else k.get("dur")) or d0      # a fly key's "dur" is its flight
        if k.get("push"):
            trans.append((kt - td(.55) * .6 - .12, kt + td(.55) * .4 + .05))
        if k.get("whip"):
            trans.append((kt - td(.22) / 2 - .02, kt + td(.22) / 2 + .02))
        if k.get("blink"):
            trans.append((kt - .2, kt + k.get("hold", .3) + .27))
    if isinstance(S.get("end"), dict):                     # the ending lunge / fade to black is dark on purpose
        trans.append((dur - (S["end"].get("dur") or S["end"].get("fade") or .4) - .05, dur + 1))
    for (ri, ph, t, subj), tv in zip(samples, ts):
        c = cov.get(tv)
        if c is None or any(a <= tv <= b for a, b in trans):
            continue
        m = re.search(r"\] ok (\d+)% tall", subj)
        figure = m and 45 <= int(m.group(1)) <= 110
        rows[ri] += f" | {c * 100:.0f}% content"
        if c < (.15 if "<pov>" in subj else .30) and not figure and "<detail>" not in subj:   # first person: hands + held object need 15 %
            rows[ri] += f" | EMPTY FRAME: {100 - c * 100:.0f}% of the frame is floor / backdrop - frame the subject bigger or add what is said"
    files = [l.strip() for l in r.stdout.splitlines() if l.strip().endswith(".jpg")]
    if loop and len(files) == 2:
        from PIL import Image, ImageChops, ImageStat
        a, b = [Image.open(f).convert("RGB").resize((108, 192)) for f in files]
        d = sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3 / 255
        import numpy as np                                  # a mostly-cyan frame passes ANY mean difference: compare the shapes too -
        def mask(im):                                       # what is not backdrop (each row's colour at the frame sides), captions left out
            x = np.asarray(im).astype(np.int32); bg = np.median(np.concatenate([x[:, :6], x[:, -6:]], 1), axis=1)[:, None, :]
            m = np.abs(x - bg).sum(2) > 60; m[125:165] = False; return m
        A_, B_ = mask(a), mask(b); un = (A_ | B_).sum(); iou = (A_ & B_).sum() / un if un > 20 else 1.0
        rows.append(f"loop  frame 0 vs last frame: {d * 100:.0f}% different, shapes {iou * 100:.0f}% overlap"
                    + ("  LOOP MISMATCH: the end does not land on a frame like frame 0 (same setup + pose)" if iou < .55 or (d > .14 and iou < .6) else " (loops)"))
    return heads


# ------------------------------------------------------------------ preview: a few real frames in ~30 s instead of a full render
def preview(pdir, times=None):
    """build, then one headless Chrome loads the scene once and saves the frames at `times` (seconds or "@word", comma
    separated; default: the middle of every camera shot) -> out/preview/t*.jpg + out/preview.jpg (one labelled sheet)."""
    import time as _t
    from PIL import Image, ImageDraw, ImageFont
    pdir = os.path.abspath(pdir); t0 = _t.time(); hf, dur = build(pdir)
    words = json.load(open(os.path.join(pdir, "words.json"))) if os.path.exists(os.path.join(pdir, "words.json")) else []
    if times:
        ts = [float(_resolve_t(x.strip(), words)) + (.15 if x.strip().startswith("@") else 0) for x in str(times).split(",") if x.strip()]
    else:
        html = open(os.path.join(hf, "index.html"), encoding="utf-8").read()
        K = json.loads(re.search(r"window\.SCENE = (\{.*?\});</script>", html, re.S).group(1))["cams"]
        K = sorted(K, key=lambda k: k.get("tv", k["t"]))      # video times (story times differ after a rewind)
        ends = [k.get("tv", k["t"]) for k in K[1:]] + [dur]
        ts = [round((k.get("tv", k["t"]) + e) / 2, 2) for k, e in zip(K, ends) if e - k.get("tv", k["t"]) > .1][:12]
    ts = [min(max(0, x), dur - .05) for x in ts]
    od = os.path.join(pdir, "out", "preview"); shutil.rmtree(od, ignore_errors=True)
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    r = subprocess.run(["node", os.path.join(HERE, "capture.js"), hf, od, "times", ",".join(f"{x:.3f}" for x in ts)], capture_output=True, text=True)
    files = [l.strip() for l in r.stdout.splitlines() if l.strip().endswith(".jpg")]
    if r.returncode or not files:
        raise SystemExit("[threed] preview failed: " + (r.stderr or r.stdout)[-1200:])
    if r.stderr.strip():
        print(r.stderr.strip()[-800:])
    w = 270; ims = [Image.open(f).resize((w, w * 16 // 9)) for f in files]; cols = min(6, len(ims)); rows = -(-len(ims) // cols)
    sheet = Image.new("RGB", (cols * w, rows * w * 16 // 9), "black"); d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arialbd.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    for i, (im, x) in enumerate(zip(ims, ts)):
        X, Y = i % cols * w, i // cols * w * 16 // 9; sheet.paste(im, (X, Y))
        d.rectangle([X, Y, X + 84, Y + 28], fill="black"); d.text((X + 6, Y + 3), f"{x:.2f}s", fill="#ffd23f", font=font)
    out = os.path.join(pdir, "out", "preview.jpg"); sheet.save(out, quality=85)
    print(f"[threed] preview: {len(files)} frames in {_t.time() - t0:.0f} s -> {out}")
    return out


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    {"build": build, "render": render, "check": check, "preview": preview}[a[0]](*a[1:3])
