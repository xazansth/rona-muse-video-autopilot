# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Stickman shorts: script -> AI voice (exact word times) -> stick-figure beats (canvas, studio/stickman/engine.js) -> captions + sound -> mp4.

QUALITY CHECKLIST (every stickman short; from 8 viral references + 3 review rounds - research/stick_learn/LESSONS.md)
 1. Run `python -m studio.stickman check <dir>` and fix EVERY warning before rendering (text shrunk too far, figures / props cut,
    a spoken noun not shown, furniture left out). Then `npx hyperframes snapshot` at the key words and LOOK; render; LOOK at a 2 fps sheet.
 2. Literal: every beat SHOWS what its words name (guitar -> a guitar, phone -> the phone, money -> coins / bills) from the moment it is
    said; never another prop as a stand-in. The build warns for the props it knows.
 3. Readable: no text under 34 px on screen, 40 px from every edge (auto-fit), never over a head, a body, a bubble or another text
    (auto-avoid; if it had to shrink a lot, move it yourself). Titles above the heads, captions on the floor band.
 4. The hero keeps one look everywhere (same cap colour, same size class); it is drawn on ("in": "draw") only the FIRST time.
 5. No empty frames: a panel appears with its content, a beat opens on its subject (the figure / the prop), not on a bare set.
 6. Clean sets: figures never cross furniture (the build leaves crossing furniture out); one floor / caption band colour all video.
 7. One idea per beat, one accent colour = the hero / the good outcome, red = the bad one; max ~1 number per beat.
 8. Loops (POV shorts): the last frame returns to the first framing. Narrated shorts end 0.5 s after the last word, on the payoff.
 9. Sound: render with RONA_NO_AUTO_SFX=1, then the sound pass (`studio.sounddesign brief / gaps / check / apply`); a sound for every
    cut, text, number and action, one bed, density checked (or, when the request's SOUND block says Without sound effects: no "sfx"
    cues in scene.json and ONE command, `python -m studio.sounddesign auto <slug> <video> --no-sfx`).

  python -m studio.stickman render <project_dir>     builds <project_dir>/hf from scene.json (+ voice) and renders out/short.mp4
  python -m studio.stickman build <project_dir>      page only (preview: cd <project_dir>/hf && npx hyperframes preview)
  python -m studio.stickman render <project_dir> [--part-s 60] [--only 2,3] [--jobs 1]   a 16:9 scene: parts -> out/video.mp4

LONG-FORM 16:9 (V3.5; "aspect": "16:9"; examples projects/stick_long_demo_classic, stick_long_demo_cozy)
- Canvas 1920x1080; the SAME world (sets, props, ground ~1400-1560 from the theme) seen wider: zoom 1 = 2560 x 1440 world px
  ("world_scale": .75), centre x 540 -> x -740..1820, y = ground - 1120 .. ground + 320 (default camera y = ground - 400, "cam_dy").
  Sets paint 1000 px further each side. Figures h 700-820; text beside the figure (x 1100-1500) or above the heads; subtitles
  (caption_style "sub", y 1000, ~3/4 of the theme's size) unless the scene says otherwise.
- Chapter cards: beat "chapter": "Title" | {"n", "kicker", "title", "sub", "layout": "full" | "side", "bg", "y", "size"}; the look
  comes from the theme's "chapter" dict (themes.py), a scene "chapter_style" dict overrides it.
- Render: build once -> parts of ~"part_s" (60) s cut on beat cuts -> each part = its own page with "part": {"t0", "dur"} (video only)
  -> concat (stream copy) -> ONE ffmpeg audio mix of every sound (voice + music + sfx) -> out/video.mp4. --only re-renders those
  parts and re-joins; --jobs N renders N parts at once (each already uses RONA_WORKERS Chrome workers).
- Voice: {"text"} edge-tts | {"text", "voice": "clone:<id>" | "voicebox:<id>" | "fish:<id>"} the member's voice (studio.voices) |
  {"audio": "<recording>"} transcribed | {"file": "voice.mp3"} + words.json (list or studio.transcribe's dict).

<project_dir>/scene.json (1080x1920; x 0-1080, y 0-1920). Layout that reads like the viral ones: figures BIG (h 700-900 =
40-55 % of the frame, feet on the ground y 1400, x 200-880), titles / numbers above the heads (y 180-480), captions under
the ground (caption_y 1600), a push-in on the key beats (the "shop" set's awning fills y 300-455: numbers there go lower or
on "wall"; `check` warns for text on a set's awning / furniture):
{
 "voice": {"text": "...", "voice": "en-US-AndrewNeural", "rate": "+8%"} | {"file": "voice.mp3"},   (+ words.json)
 "accent": "#17a34a", "bg": "#f7f2e8", "caption_y": 1600, "ground": 1400,
 "beats": [                                    one beat = one shot; it lasts until the next beat (hard cut + whoosh + snap zoom)
  {"t": 0 | "@word", "set": "street"|"office"|"bank"|"home"|"shop"|"phone" (line-art background, kept until another beat names one;
   "phone" = a phone screen close-up, use "ground": false, "app": "MY BANK"), "cam": {"x": 540, "y": 960, "zoom": 1, "to": {"zoom": 1.15, "y": 900}},
   "ground": 1400 | false,
   "shakes": ["@word"], "bg": "#fff", "smooth": true (no snap),
   "items": [
    {"type": "fig", "id": "bob", "x": 540, "h": 800, "face": 1 | -1, "cap": "accent" | "red" | "#hex", "hair": true, "color": "ink", "label": "YOU",
     "acts": [{"t": "@word", "act": "walk", "to": 800 | [800, 1300], "dur": 1.2}, {"t": "@broke", "act": "sad", "mood": "sad"},
              {"t": "@look", "act": "point", "at": [800, 500]}]},
    {"type": "text", "text": "90%", "x": 540, "y": 420, "size": 220, "color": "accent", "box": "red", "t": "@ninety", "until": "@word"},
    {"type": "counter", "value": 4000, "start": 0, "prefix": "$", "suffix": "/mo", "dur": 1},
    {"type": "arrow", "from": [x, y] | "bob", "to": [x, y] | "bob", "bend": .2, "color": "red"},   ("bob" = that figure's head)
    {"type": "graph", "points": [.2, .5, .9], "w": 640, "h": 420, "label": "SAVINGS"},  {"type": "bars", "values": [1, 3], "labels": [..], "tags": [..]},
    {"type": "coin"|"bill"|"stack"|"phone"|"house"|"clock"|"box"|"cross"|"check"|"ring"|"line"|"rain", ...},   (props: "size" in px, not w/h;
     x/y = the prop's centre: a house's base is y + 0.45 size, a car's wheels ~y + 0.2 size -> house on the ground: y = ground - 0.45 size)
    {"type": "bubble", "on": "bob", "text": "?", "think": true}   ("on" + "at": "head"(above) | "hand" | "side" sticks to a figure)
   ]}
 ],
 "sfx": [{"t": "@word", "kind": "cash", "vol": .6}],  "sound": {"auto": true}
}
acts: stand walk run point think celebrate sad shrug shock hold wave facepalm smug sit fall lie (each has its face; override
with "mood": smile happy sad o (shocked) smug angry flat x). Figures breathe, blink, squash on landings and pop in when they
appear mid-beat; a fall needs ~0.9 h of room behind the figure.
Any item: "t"/"until" (default = the beat), "in": "pop"|"fade"|"slide"|"none", "scale", "rot", "float", "pulse",
"move": {"to": [x, y], "t": .., "dur": .6}. Colours: "accent", "red", "gold", "ink", "white" or #hex.
Times may be numbers or "@word" / "@word#2" (start of that spoken word). Captions (1-2 words) come from the voice words;
the short ends 0.5 s after the last word. Auto sound: whoosh on cuts, pop on pop-ins, cha-ching on money, ding on checks,
impact on crosses / shakes, body fall on falls, swoosh on arrows.

From the 1M+ view study (research/stick_learn/LESSONS.md - recipes per format there; tests projects/stick_up_*):
- "theme": "night"  dark stage, white line figures, the line-art sets inverted + dimmed ("set_dim": .55), neon bloom
  ("glow_amount": .5, "glow_blur": 16; "glow": true adds the bloom on the day theme). Figure "glow": "accent" = coloured halo,
  "color": "accent" = a coloured hero among grey figures.  Example: projects/stick_up_night.
- "header": {"text": "Most people *rent out* their time.|Few *buy it back.*", "style": "card" (white plate, heavy serif) |
  "band" (black band, white italic caps) | "plain", "hot": "red", "size": 62, "y": .., "h": .., "kicker": "Part 1 of 3"}
  = a title fixed for the whole short (*x* = hot colour, | = line break). "footer": "TEXT *HOT*" or {text, y, size}.
- "window": {} (or {"x": 40, "y": 430, "w": 1000, "h": 1220, "r": 44, "border": false}) = the world drawn inside a rounded
  panel on a black "page" (the POV-loop layout: header above, footer / captions under it).
- "cam": {"x": 300, "y": 1020, "zoom": 1.35, "keys": [{"t": 1.6, "x": 540, "zoom": .92, "dur": 1.6, "ease": "io"|"out"|"linear"},
  {"t": 6.8, "x": 300, "zoom": 1.35}]} = several camera moves inside one beat (reveal, then back to the first framing = loop).
- {"type": "crowd", "id": "c", "x": 640, "y": 1400, "n": 6, "rows": 2, "gap": 160, "h": 500, "row_scale": .82, "row_dy": 70,
   "color": "grey", "noface": true, "skip": [3], "acts": [{"t": 0, "act": "walk", "dx": 420, "dur": 9}]}  = grey copies
  (back rows smaller, height + timing jitter; "dx" = walk that far). Expanded into figures at build time.
- {"type": "fig", ..., "in": "draw", "draw": .9}  line art draws itself on (head, body, legs, arms), then face + colour.
  Items: "in": "write" | "wipe" (revealed left to right; text width is measured, else "w"), "font": "hand" (Kalam) |
  "serif" (Merriweather), "text": "TWO|LINES".  Example: projects/stick_up_draw.
- {"type": "window", "x": 540, "y": 470, "w": 900, "h": 560, "tag": "DAY 1", "fill": "white"} = a comic panel drawn on,
  with a hand-written tag box (Sprouts-style panels; put figures / numbers inside it).
- {"type": "icons", "on": "bob" | "x"/"y", "names": ["bottle", "gamepad", "burger", "tv"], "size": 110, "gap": 140,
   "stagger": .14 (or the spoken gap, e.g. .75), "cross": true (red strike after the last one), "colors": [..]}
  {"type": "icon", "name": "moneybag", "size": 220}. Names: bulb target dumbbell book heart gamepad bottle coffee skull flag gradcap
  bolt star trophy hourglass fire lock moneybag burger tv clock phone (drawn in code, no emoji art). Example: stick_up_icons.
- "caption_style": "pop" (1-2 word Anton, default) | "sub" (small white sentence subtitles, dialogue / POV) | "none";
  "caption_y", "caption_size". Example: projects/stick_up_header.
- Layout safety (automatic, page side): text / counters / icons / bubbles / boxes / bars / graphs shrink and slide to stay
  40 px inside the frame (or the window, under the header, above the captions) at every camera zoom ("margin", "fit": false on
  an item to opt out); text is never drawn under 34 px on screen ("min_text"); text / icons / boxes step off the figures and off
  tanks / bars / graphs / houses / text placed before them (computed once, at the moment they finish popping in; "avoid": false).
  Crowds keep heads apart (gap >= 0.4 h, back rows 0.3 h higher). A drawn panel starts 0.1 s after the first thing inside it
  (never an empty panel) and draw-ons inside it run fast. `python -m studio.stickman check <dir>` = build + every WARNING
  (text that would be shrunk too far, figures / props the camera cuts).
- "grade": "drained" | "grey" | "noir" | "sepia" | "warm" | "cold" | "danger" | "vivid" | "none" | any CSS filter, or
  {"t": "@word", "look": "drained", "dur": .3, "amount": .6} or a list of those (beat or scene level; header / captions stay
  ungraded) = the colour drains / shifts on the punch word.
- "wobble": 2.5 (scene or beat) = hand-drawn line art: every line and circle is split and nudged, re-drawn 8 times a second.
- {"type": "pipe", "path": [[390, 1330], [450, 1330], [450, 960]], "width": 40, "flow": "coin" | "bill" | "dot", "n": 4,
   "speed": 260, "draw": .5}  (path = world points);  {"type": "tank", "x", "y", "w": 240, "h": 320, "level": .2, "to": .9,
   "delay": 0, "dur": 1.5, "label": "BOSS", "color": "gold"};  {"type": "arm", "x": 150, "y": 520 (ceiling mount),
   "target": "hero" | "at": [x, y], "tdx", "tdy", "carry": "bulb", "reach": .6, "hold": .3, "back": .7, "every": 0 (repeat)}
  = the "system" metaphors (money flowing up, a robot arm taking your idea). Example: projects/stick_show_night.
- No voice: "duration": 9 + "music": {"file": "bed.mp3", "vol": .8} (project folder, repo path or library/music; only music
  the member owns or a free bed from `studio.sounddesign music`).

THEMES ("theme": "<id>", 2026-10-21; looks studied from kaomei/stickman-video-director (MIT, credit in studio/stickman/LICENSES-third-party.md),
rebuilt as code that draws every pixel; specs research/stickman_vd/style_*.md; `python -m studio.stickman themes` lists them). A theme sets
scene defaults (bg, ink, fonts, captions, ground, texture, palette) + the default figure; any scene / beat / item key still wins. "day" (no
theme) and "night" are unchanged. Showcases: projects/stick_vd_<id> (scene.json = a worked example of every key below; out/short.mp4
+ out/sheet2fps.jpg; 9-15 s each, rendered in 1.3-2.6 min with 2 workers, classic_dark 5.4 min - a frame-filling tangle is the costliest fx).
- history      Historical Cartoon (Style 5): white-headed figures in era costume (kimono + hakama, collar top + wrap skirt, tunic, toga,
               armour) inside painted, sunlit places; Lilita One captions, era kicker (Cormorant / Cinzel). "era": "edo" | "egypt" | "rome"
               adds the era palette (kimono, hakama, obi, merchant, turquoise, linen, roman, bronze ...). Sets edo_castle, edo_street,
               shoji_room, classroom, rice_shop, desk_close, egypt_court, temple_niche, roman_camp, forum. Niche: history / daily life in the past.
- classic      Classic Light (Style 1A): black filled-head stick figures on #efefef paper, one red accent, monumental metaphors (hall of
               columns, wire_room cage, ornate frame, gavel, brush ring), small Barlow Condensed caps subtitles. Psychology / philosophy.
- classic_dark Classic Dark (Style 1B): white line figures (hollow head) in a #05030a void, violet = thoughts, red = rejection, gold =
               action: tangle, thought disc ("inset"), slanted triptych ("split"), cage, beam, shockwave; Inter Tight subtitles. Variant
               body = cast {"limbs": "tube", "hollow": false, "noface": false, "fstyle": {"eyes": "line"}} (the README look). Anxiety / dark psychology.
- cozy         Cozy Story (Style 4): white slim torso + navy limbs, hatch shading, freckles, colour places (cafe_terrace, metro_platform
               with a passing train, desk_close inserts with a navy hand), coral alert fx only; Nunito captions. Everyday stories / habits.
- prehistoric  Prehistoric Comedy (Style 3): egg heads with heavy-lidded pupil eyes, stubble, messy hair, spotted hides, paper texture +
               wobble, cave_interior / rocky_plain, fire, boulders, spears; hand-font subtitles, marker kicker. Satire "how X was invented".
- journey      Cinematic Journey (Style 2B, our own mascot colours): beanie + tee + backpack hero, mountain_vista / canyon_path / summit,
               glowing steps (glowpath + ripple), light rays, tracking shots (cam "follow"); Anton captions. Motivation / growth.
- tech         Tech Studio (Style 2A, our own mascot colours): white studio with ledges (tech_studio "ledges"), light pen, glass bridge
               that solidifies, check rings, puffs, bursts; Plus Jakarta subtitles. AI tools / productivity methods.

New keys (all optional; old scenes build unchanged):
- Scene: "theme", "era", "cast": {"<id>": {look keys}} (a figure with that id - or "cast": "<id>" on a fig / crowd - gets the card; a look key
  typed in a beat that differs from its card = WARNING), "palette": {"name": "#hex"} (colour names usable anywhere), "light": 1 | -1
  (shading side), "texture": "grain" | "paper" | "mottle", "floor": false | "#hex", "floor_line": false, "caption_font" / "caption_weight" /
  "caption_color" / "caption_stroke" (false = none) / "caption_case" / "caption_size" / "caption_y", "kicker_font", "item_in": "fade",
  "dark": true (night colour logic without the night sets). Fonts ("font" on text items too): anton serif hand lilita cinzel shippori
  (Cormorant 700 stand-in) nunito caveat marker grotesk (Inter Tight 800) condensed (Barlow Condensed) jakarta montserrat inter, "kicker".
- Figure look (fig / cast card): "build": std | classic | history | cozy | cave | journey | mascot, "head" (diameter / h), "lw" / "ol" (limb /
  outline width / h), "hollow", "shadow": false | {"color"}, "hands": glove | dot | mitt | fist | bare, "feet": sandal | round | boot |
  tick | bare, "torso": "slim" + "torso_fill", "limbs": "tube", "face": {"eyes": solid | oval | dot | pupil | line, "catch", "freckles",
  "blush", "lids": 0-.6, "bags", "stubble", "wrinkles", "scar", "brows": always | thick | none, "gap"} ("face": 1 / -1 is still the facing),
  "ears", "hair": {"kind": topknot | crop | bob | bald | bun | messy | tuft | long, "color"}, "hat": {"kind": hachimaki | headband | helmet
  | beanie | bone, "color", "crest"}, "outfit": {"top": kimono | tunic | tee | hide | collar_top | toga | armor | robe, "bottom": hakama |
  wrap | skirt | segmented | shorts | hide | robe, "sleeve": wide | short | long | none, "pattern": stripes | spots, "crest": true,
  "c": {"top", "bottom", "trim", "belt", "collar", "sleeve", "spots", "stripe"}} (garments are rebuilt from the skeleton every frame, so
  they follow walk / seiza / bow), "carry": [{"kind": katana | backpack | teeth}], "shade": cel | hatch, "head_shape": "egg".
  Moods add cry, content, wink, tired, grimace, worried. A crowd without "cast" takes the theme body but never the hero's costume.
- Acts: seiza cross kneel bow give (aims at "at") write pet carry clutch brace lift push tremble phone drink climb reach talk offer chair
  (on a chair, feet on the floor) scatter (falls apart into its lines) / assemble; an act's "legs": "<act>" keeps that act's legs (write
  while kneeling: {"act": "write", "legs": "seiza"}).
- Sets: "set": "<name>" or {"name", "time": day | dusk | night | interior | warm | storm, "w": world width for pans / "follow", + per-set
  options (edo_castle castle_x / castle_s, edo_street vp / cart, shoji_room wall_base / wall: "fusuma", desk_close top / wood / wall,
  egypt_court opening / niche / mat / jars, metro_platform train {speed, dir} | false, hall vp / dz, wire_room back / bars, cave_interior
  mouth_x / paint_x, tech_studio ledges [{x0, x1, top}])}; beat "time" = shortcut. A beat without "set" keeps the previous place (+ options).
- Props (item types, "size" in px, x / y = centre; "on" + "at": "hand" carries one, "follow": "arm" turns it with the forearm, "drop":
  {"t", "to": [x, y] | "<fig id>", "dur", "arc"} hands it over = release -> travel -> receive, one id per object): katana (drawn) abacus
  scroll (abstract strokes, never glyphs) brush sack fan (open) lantern (lit) mummy jar gladius shield desk cart mug notebook pen table chair
  cage (close {t, dur}, twist) envelope document stamp_fist frame gavel (swing {t, from, to, dur}) paper_stack spear spears club meat bone
  boulder (roll) strawbed torch fire lightpen glass (solidify {t, dur}) cat (act sit | walk | rub) hand (big insert hand: holds, glove,
  color, sleeve, angle, draw {path, dur, color, width, line: false}); phone "down": true | "down_t": "@word", cross / ring "style": "brush",
  check "ring" / "float", bubble "style": "flat". Item "glow", "blur", "in": "focus" (blur -> sharp + rise).
- Era pack (2026-11-22, from a member's fix; every option in .claude/skills/stickman/packs.md): figure "beard": full | long | goatee |
  mustache (or {"kind", "color", "len", "square", "curls", "droop", "mustache": false}), "cape": "<colour>" | {"color", "trim"}; hat kinds
  crown turban fur headcloth phrygian laurel conehelm bork fedora stahlhelm m1 fieldcap peaked; carry kinds spear sword scimitar shield
  scroll book bow quiver axe rifle (held / worn by the figure - not item types; "carry" is a list: [{"kind": "spear"}, {"kind": "shield",
  "emblem": "star"}] - one thing alone, {"kind": "spear"} or "spear", is read as that list, also when a cast card and a beat compare their
  looks; an unknown kind warns); props horse (gallop, armor, flip; a rider = a fig with act "sit" after it in "items")
  throne peacock_throne carpet cylinder old_coin ("coin" stays the money coin) yurt tug skulls cauldron (beat); sets persepolis
  persian_city mosque_square palace_hall yurt_camp desert steppe throne_room yurt_inside library garden bazaar theatre; item "move" "ease":
  "linear" (a constant speed: a horse moving with its rider).
- Ocean pack (2026-11-22, from a member's fix: drawn sea-life looks, laid out for 16:9; every option in .claude/skills/stickman/packs.md):
  sets ocean (tint blue | deep | dark | green | red | abyss | night, rays, surface, floor none | silt | sponges | reef, school, bokeh) shore
  coast - painted in frame px; item "creature" (kind shark orca ichthyo whale armored longfish ammonite school sperm diver; size = length,
  dir, vx, mouth "open" | {"t", "dur"}, eye "glow", sil, flat, colors), crown (a gold badge, not the hat kind) xmark hring ship; screen
  overlays (OVERLAYS: frame px over the world, never moved by the camera; "screen": true optional) namelabel sizebar kw (key words on
  their spoken words, *hot*; y 940 - with captions on, no "y" and the caption block over the rows it covers there: just above them, kw_y)
  period score tracker verdict depth map dial + look 2 (Archivo Black caps) title2 chip options pie doc statbox grid stamp; beat "footage":
  {"src", "from", "crop": "crop=W:H[:X:Y]"} = a real clip under the canvas (only overlays + captions drawn on it; a "from" past the end of
  its video warns and starts at 0, a clip shorter than its beat warns - its last frame holds).
- Effects: {"type": "fx", "kind": ...} (or the kind as the type; its "dur" is the animation, not the item's life): rays glow shaft tangle
  (fill_t, fly) vines beam shockwave burst spiral treadmill shatter debris cracks puff ripple glowpath (steps [[x0, y0, x1, y1], ...])
  alert steam halo smoke embers lines shiver lightning sparkle speedlines whiteout splash dots.
- Panels: {"type": "inset", "x", "y", "r", "shape": circle | rect, "rim", "palette": "day", "dots_to": "<fig>", "ground", "view", "items"}
  = a clipped mini scene (thought disc); {"type": "split", "n": 3, "angle": 5, "dir": "h" | "v", "line", "panels": [{"t", "bg", "items"}]}.
- Transitions (beat): "in": "fill" + "from": "<item id>" (the camera dives into it, the next beat opens inside), "dissolve" (+ "in_dur"),
  "wipe" + "wipe": {"shape": pillar | leaves | shard | katana | door | passerby | black | white | post, "dir": lr | rl, "dur"},
  "whip": "left" | "right"; cam "follow": "<fig id>" (+ "lead") = tracking shot.

STORYBOARD METHOD (topic -> script -> shot-by-shot storyboard -> scene.json; adapted from their director's method, our words)
1. Gate: topic + checkable facts, length (measured outlier length; showcases 8-15 s), theme from the niche lines above, the member's rules.
   Never pick a theme the niche does not list without saying so.
2. Script: one narrator, 2.4-2.8 words / s (calm themes; commas instead of full stops - edge-tts holds ~1.5 s on every full stop), hook in
   the first 2-5 s. Explainers: hook -> the belief -> the hidden mechanism -> the truth -> a line that makes people take sides. Story
   themes (history, prehistoric, cozy): setup -> escalation -> ironic or quiet payoff; a 0.5-1.5 s reaction hold can be the payoff. The
   voice states the facts, the cartoon only illustrates them - never invent facts, quotes or numbers; original lines, never a reference's.
3. Storyboard (write it before the JSON): one row per ~10 s, each = 3 timed beats (0-3 s set up / inherit, 3-7 s transform by a physical
   action, 7-10 s climax + hand-off) with >= 4 devices (an act, a prop / metaphor, the place changing, light / particles, a camera move,
   a wipe / match cut, a second figure). A visible change every 2-3 s. Columns: time | spoken words | set + camera | figures + acts |
   props / fx | transition | sound. Every row ends on something the next one inherits (pose, prop, direction, a frame-filling shape) or
   on a planned jump (new place, day -> dusk). Cast cards (two non-colour differences between roles) and one prop list (who holds what
   when) come first.
4. scene.json: each storyboard beat = a beat or an act on its word ("t": "@word", "@word#2"). Wide = zoom 1 (landmark in the upper 60 %,
   hero big in front), medium = zoom 1.4-1.7, close = zoom 1.9-2.4 on the head, insert = "desk_close" set + a prop at size 600-900 + the
   "hand" prop. Plain cuts ("smooth" is a theme default) or the transitions above. No text inside the picture (scrolls, screens, letters,
   signs = abstract marks); overlays (text / counter / icons) <= 1 per ~8 s, figures, sets and literal props don't count.
5. Sound cues: `studio.sounddesign brief` reads the beats (cuts), every act (actions) and every item with its own "t" (texts, numbers, fx),
   so give each audible moment its own act or item time; impacts go in "shakes". The director's intent goes in beat "sound": ["what",
   {"t": "@word", "what": "..."}] -> build writes sound/intent.md (+ the theme's music bed hint). Render with RONA_NO_AUTO_SFX=1, then the
   sound agent: "read projects/<slug>/sound/brief.md and sound/intent.md and follow them" -> gaps -> check -> apply.
6. Check: `python -m studio.stickman check <dir>` (fix every WARNING), snapshots at the key words, render, LOOK at a 2 fps sheet against the
   theme's acceptance list (`python -m studio.stickman themes`): same costume per role in every beat, eyes as specified, one copy of each
   prop, no letters in the picture, garments following the limbs when sitting / walking, nothing cut by the frame."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import base64, json, math, os, re, shutil, subprocess, sys
from studio.threed import voice, voice_whole, captions, _resolve_t, _sfx_file, _own_voice, _cloned_voice
from studio.stickman import themes as THEMES_MOD

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.dirname(os.path.abspath(__file__))
SFX = os.path.join(REPO, "library", "sfx")
FONT = os.path.join(REPO, "library", "fonts", "Anton-Regular.ttf")     # SIL OFL - free for commercial use
EXTRA_FONTS = {"HeadSerif": "Merriweather-900.ttf", "Hand": "Kalam-700.ttf"}   # header card serif + handwritten labels (both SIL OFL)
# font registry ("font" / "caption_font" / "kicker_font" names) -> (CSS family in engine.js FAMS, file(s) in library/fonts; first found wins)
FONTS = {"serif": ("HeadSerif", ["Merriweather-900.ttf"]), "hand": ("Hand", ["Kalam-700.ttf"]), "kalam": ("Hand", ["Kalam-700.ttf"]),
         "lilita": ("Lilita", ["LilitaOne-Regular.ttf"]), "cinzel": ("CinzelX", ["Cinzel.ttf"]),
         "shippori": ("Shippori", ["ShipporiMinchoB1-800.ttf", "Cormorant-700.ttf"]),      # Shippori Mincho B1 (OFL) when present, else Cormorant 700
         "nunito": ("NunitoX", ["Nunito-VF.ttf"]), "caveat": ("CaveatX", ["Caveat-700.ttf"]), "marker": ("MarkerX", ["PermanentMarker-400.ttf"]),
         "grotesk": ("InterTightX", ["InterTight-800.ttf"]), "condensed": ("BarlowCX", ["BarlowCondensed-Bold.ttf"]),
         "jakarta": ("JakartaX", ["PlusJakartaSans-800.ttf"]), "montserrat": ("MontX", ["Montserrat-ExtraBold.ttf"]), "inter": ("InterX", ["Inter.ttf"]),
         "raleway": ("RalewayX", ["Raleway-VF.ttf"]), "archivo": ("ArchivoBlackX", ["ArchivoBlack-Regular.ttf"])}
FONT_DESC = {"NunitoX": {"weight": "200 1000"}, "InterX": {"weight": "100 900"}, "RalewayX": {"weight": "100 900", "featureSettings": "\"onum\" 1"}}   # variable fonts: the weight range they cover
INCLUDES = ("vd_figure.js", "vd_sets.js", "vd_props.js")    # theme modules inlined into hf/engine.js at build time (one module scope)
FX_KINDS = {"rays", "glow", "shaft", "tangle", "vines", "beam", "shockwave", "burst", "spiral", "treadmill", "shatter", "debris", "cracks", "puff",
            "ripple", "glowpath", "alert", "steam", "halo", "smoke", "embers", "lines", "shiver", "lightning", "sparkle", "speedlines", "whiteout",
            "splash", "dots"}
LOOK_VD = ("build", "head", "lw", "ol", "hollow", "shadow", "hands", "feet", "torso", "limbs", "fstyle", "ears", "hat", "outfit", "carry", "shade",
           "head_shape", "torso_fill", "beard", "cape")
# ocean pack (vd_props.js): the screen overlay types (OVER - frame px over the world, the only items a footage beat draws) and the
# creature kinds; the overlays' fonts (Raleway + Montserrat, Archivo Black for look 2's heavy caps) are embedded only when used
OVERLAYS = ("namelabel", "sizebar", "kw", "period", "score", "tracker", "verdict", "depth", "map", "dial",
            "title2", "chip", "options", "pie", "doc", "statbox", "grid", "stamp")
CREATURES = ("shark", "orca", "ichthyo", "whale", "armored", "longfish", "ammonite", "school", "sperm", "diver")
RW_TYPES = {"kw", "namelabel", "sizebar", "period", "score", "tracker", "verdict", "depth", "map", "dial", "crown"}
AB_TYPES = {"title2", "chip", "options", "pie", "doc", "statbox", "grid", "stamp", "sizebar/dim"}
CROP_RE = re.compile(r"crop=[0-9]+:[0-9]+(?::[0-9]+:[0-9]+)?")    # a footage beat's "crop": ffmpeg's crop=W:H[:X:Y], whole pixels only
# (ASCII digits: "\d" also takes fullwidth / Arabic-Indic ones, which ffmpeg's crop does not read - the build stopped there)
# a figure's "carry" kinds (vd_figure.js carryVD + carryPersia + carryEra2 - held / worn by the figure, never item types)
CARRY_KINDS = ("katana", "backpack", "teeth", "spear", "sword", "scimitar", "shield", "scroll", "book", "bow", "quiver", "axe", "rifle")
KW_Y, KW_GAP = 940, 24          # vd_props.js OVER.kw's own default y (frame px); the clear band a moved kw keeps above the captions
KW_REACH = .66                  # how far a kw's glyphs reach above and below its y, x its size (Raleway: the *hot* caps at 1.4 x size
                                # .64 above, the descenders + shadow ~.6 below - drawn with the baseline at y + .35 x size)


def engine_source():
    """engine.js with the theme modules inlined (vd_figure.js / vd_sets.js / vd_props.js share its module scope)"""
    src = open(os.path.join(HERE, "engine.js"), encoding="utf-8").read()
    for f in INCLUDES:
        src = src.replace(f"/*@include {f}*/", open(os.path.join(HERE, f), encoding="utf-8").read())
    return src


def engine_check(hf):
    """node --check on the inlined engine (a module: top-level await): a syntax slip in a vd_*.js file shows here, not as a black render"""
    import tempfile
    if not shutil.which("node"):
        return True
    fd, tmp = tempfile.mkstemp(suffix=".mjs"); os.close(fd)
    try:
        shutil.copy(os.path.join(hf, "engine.js"), tmp)
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True, errors="replace", timeout=60)
        if r.returncode:
            raise SystemExit("[stickman] engine.js does not parse (studio/stickman/engine.js + vd_*.js):\n" + r.stderr[-1200:].replace(tmp, "engine.js"))
        return True
    except subprocess.TimeoutExpired:
        return True
    finally:
        os.remove(tmp)


def _font_names(sc):
    js = json.dumps(sc)
    names = set(re.findall(r'"(?:font|caption_font|kicker_font)":\s*"(\w+)"', js))
    if '"font": "kicker"' in js or '"font":"kicker"' in js:
        names.add(sc.get("kicker_font") or "serif")
    if sc.get("header") or sc.get("footer") or "hand" in js or "serif" in js:
        names.update(("serif", "hand"))
    types = _item_types(sc)
    if types & RW_TYPES:                                           # ocean pack overlays + crown badge (vd_props.js RW / MW)
        names.update(("raleway", "montserrat"))
    if types & AB_TYPES:                                           # ocean pack look 2 (heavy caps, vd_props.js AB)
        names.add("archivo")
    return {n for n in names if n in FONTS}


def _item_types(o, out=None):
    """every item "type" anywhere in the scene (beats, insets, split panels), plus "sizebar/dim" for a look-2 size bar"""
    out = set() if out is None else out
    if isinstance(o, dict):
        if isinstance(o.get("type"), str):
            out.add(o["type"])
            if o["type"] == "sizebar" and o.get("style") == "dim":
                out.add("sizebar/dim")
        for v in o.values():
            _item_types(v, out)
    elif isinstance(o, list):
        for v in o:
            _item_types(v, out)
    return out


def _carry(v):
    """a figure's "carry" is a list ([{"kind": "spear"}, "shield"]); ONE thing alone - {"kind": "spear"} or "spear" - is that one-item
    list (vd_figure.js carryVD() loops over it: an object stopped the frame there, a string drew nothing); false / none stay none"""
    if isinstance(v, dict):
        return [v] if v else []                                    # {} is true in JS, and no list either
    return [v] if isinstance(v, str) and v else v


def _carry_look(v):
    """a "carry" as vd_figure.js draws it, for the cast-look compare: carryVD reads each entry as c.kind || c, so "spear", ["spear"],
    {"kind": "spear"} and [{"kind": "spear"}] are the same spear (a kind name = {"kind": name}, its options kept); nothing, an empty list
    and anything that is no list (left out below) = []; a null entry is left out as _look leaves it out"""
    v = _carry(v)
    return [{"kind": x} if isinstance(x, str) else x for x in v if isinstance(x, (dict, str))] if isinstance(v, list) else []


def _look(p, figdef, cast, warns, where):
    """theme figure < cast card < the item's own keys; a look key typed in a beat that differs from the cast card is a WARNING"""
    for d in (p, ):
        if isinstance(d.get("face"), (dict, str)):
            d["fstyle"] = d.pop("face")
    cid = p.get("cast") or p.get("id")
    card = dict(cast.get(cid) or {})
    if p.get("_crowd") and not p.get("cast"):                      # a crowd without a cast card: the theme's body, never the hero's costume
        figdef = {k: v for k, v in figdef.items() if k not in ("outfit", "hat", "carry", "hair", "cap", "glow", "torso_fill", "beard", "cape")}
    if isinstance(card.get("face"), (dict, str)):
        card["fstyle"] = card.pop("face")
    for d in (p, card):                                            # one carried thing alone = a one-item list (before the look compare)
        if "carry" in d:
            d["carry"] = _carry(d["carry"])
    if card and not p.get("_crowd"):
        for k in THEMES_MOD.LOOK + ("fstyle",):                    # "carry": the kinds as drawn, never the way they were typed
            if k in p and k in card and (_carry_look(p[k]) != _carry_look(card[k]) if k == "carry" else p[k] != card[k]):
                warns.append(f"{where} figure '{p.get('id')}' changes its cast look '{k}' ({card[k]} -> {p[k]}) - keep one look per role")
    merged = {**figdef, **card, **p}
    p.clear(); p.update(merged)
    if "carry" in p:                                               # the theme's figure too
        c = p["carry"] = _carry(p["carry"])
        if c and not isinstance(c, list):                          # true / a number: the engine cannot loop over it (the frame stopped)
            warns.append(f"{where} figure '{p.get('id')}': \"carry\" {c!r} is not a list - left out")
            p["carry"] = []
        for x in p["carry"] or []:
            k = x.get("kind") if isinstance(x, dict) else x
            m = f"carry kind {k!r} does not exist - nothing is drawn for it (kinds: {', '.join(CARRY_KINDS)})"
            if not (isinstance(k, str) and k in CARRY_KINDS) and not any(w.endswith(m) for w in warns):
                warns.append(f"{where} figure '{p.get('id')}': {m}")
        if any(not isinstance(x, (dict, str)) for x in p["carry"] or []):   # a null in the list stopped the frame too (c.kind)
            p["carry"] = [x for x in p["carry"] if isinstance(x, (dict, str))]
    if any(k in p for k in LOOK_VD) or isinstance(p.get("hair"), dict):
        p["_vd"] = True


def sub_captions(words, max_words=6, max_chars=34):
    """sentence-chunk subtitles (caption_style "sub"): up to ~6 words, broken at punctuation, held until the next chunk"""
    groups, cur = [], []
    for w in words:
        if cur and (len(cur) >= max_words or len(" ".join(x["w"] for x in cur + [w])) > max_chars or re.search(r"[.,!?;:]$", cur[-1]["w"])):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    return [{"text": re.sub(r"[.,;:]+$", "", " ".join(x["w"] for x in gr)), "t": gr[0]["s"],
             "until": groups[i + 1][0]["s"] if i + 1 < len(groups) else gr[-1]["e"] + .4} for i, gr in enumerate(groups)]


def _num(v, default=None):
    """a number in scene.json as engine.js computes with it: a number, or a numeric string ("46" - JS turns it into 46 wherever it does
    arithmetic); anything else (a word, true, null, a list, NaN / infinity) = default"""
    try:
        v = float(v) if isinstance(v, str) else v
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else default
    except (ValueError, OverflowError):                            # not a number / an integer too big for a float
        return default


def cap_block(sc):
    """(top, bottom) frame px of the rows the scene's captions cover, worked out like engine.js captionsDraw: their line = caption_y, else
    under the window / CAPY (985 on 16:9, 1600 on 9:16); their size = caption_size, else 54 sub / 112 pop (a pop overshoots 3 %); glyphs
    + outline reach <= .75 x size above and below that line. Each value read as engine.js reads it (_num: "46" = 46; 0 or a word = the
    default, as JS's `|| default`), so a numeric string never stops the build."""
    win, land = sc.get("window"), sc.get("aspect") == "16:9"
    if isinstance(win, (dict, list)) or win:                       # engine.js WIN: any window value JS takes for true, its defaults under it
        w = win if isinstance(win, dict) else {}
        line = min((1080 if land else 1920) - 80, _num(w.get("y"), 430) + _num(w.get("h"), 1220) + 110)
    else:
        line = 985 if land else 1600
    sub = (sc.get("caption_style") or "pop") == "sub"
    size = _num(sc.get("caption_size")) or 0
    half = .75 * (size if size > 0 else 54 if sub else 112) * (1 if sub else 1.03)
    y = _num(sc.get("caption_y")) or line
    return y - half, y + half


def kw_y(sc, p):
    """where a "kw" key-word overlay without a "y" goes when the scene shows captions: vd_props.js draws it at y 940 (frame px), on 16:9
    right on the subtitle line (caption_y 1000 / CAPY 985), repeating the same words. It covers ~KW_REACH x its size above and below its
    y (the *hot* caps; the descenders + shadow). KW_Y (940, it stays) when the caption block (cap_block) clears those rows at 940 - also
    when the captions sit higher (caption_y 700: moving it would only put it over the subject, or off the frame); else the y that puts its
    lowest pixel KW_GAP px above the block; None when that would put its top above the frame (the build keeps 940 and warns)."""
    top, bottom = cap_block(sc)
    size = _num(p.get("size")) or 0
    reach = KW_REACH * (size if size > 0 else 62)
    if top >= KW_Y + reach or bottom <= KW_Y - reach:               # no overlap: 940 is already clear of them
        return KW_Y
    y = round(top - KW_GAP - reach)
    return y if y - reach >= 0 else None


def expand_crowds(items):
    """a "crowd" item -> many plain figures (back rows smaller + higher, slight height / timing jitter so they never move in lockstep)"""
    out = []
    for p in items:
        if p.get("type") != "crowd":
            out.append(p); continue
        n, rows = int(p.get("n", 8)), int(p.get("rows", 1))
        gap = max(p.get("gap", 0), .4 * p.get("h", 420))                   # heads (0.3 h wide) never touch
        skip = set(p.get("skip", []))
        for r in reversed(range(rows)):                                   # back rows first (drawn behind)
            sc = p.get("row_scale", .82) ** r
            for i in range(n):
                k = r * n + i
                if k in skip:
                    continue
                j = ((k * 7919) % 97) / 97 - .5                            # stable pseudo-random -0.5..0.5
                x = p.get("x", 540) + (i - (n - 1) / 2) * gap * sc + r * p.get("row_dx", gap * .5) * sc
                f = {k2: v for k2, v in p.items() if k2 not in ("type", "id", "n", "rows", "gap", "row_scale", "row_dx", "row_dy", "skip", "acts", "jitter", "dx")}
                f.update(type="fig", id=f"{p.get('id', 'crowd')}{k}", x=round(x, 1), h=round(p.get("h", 420) * sc * (1 + p.get("jitter", .06) * j), 1),
                         color=p.get("color", "grey"), noface=p.get("noface", True), _crowd=True)
                f["y"] = p.get("y", 1400) - r * max(p.get("row_dy", 0), .3 * p.get("h", 420))   # back-row heads sit above the front row
                acts = []
                for a in p.get("acts", [{"act": p.get("act", "stand")}]):
                    a = dict(a)
                    if isinstance(a.get("t"), (int, float)):
                        a["t"] = a["t"] + abs(j) * p.get("lag", .25)
                    if "dx" in a:
                        a["to"] = round(x + a.pop("dx"), 1)
                    acts.append(a)
                f["acts"] = acts
                out.append(f)
    return out


def _times(o, words):
    """resolve every "t" / "until" (and move.t) in the tree; "dur" on items becomes until"""
    if isinstance(o, list):
        for x in o:
            _times(x, words)
    elif isinstance(o, dict):
        for k in [k for k in o if k in ("t", "until") or k.endswith("_t")]:
            o[k] = _resolve_t(o[k], words)
        if isinstance(o.get("shakes"), list):
            o["shakes"] = [_resolve_t(s, words) for s in o["shakes"]]
        for k, v in o.items():
            if isinstance(v, (list, dict)) and k != "shakes":
                _times(v, words)


MONEY = {"coin", "bill", "stack", "rain", "counter"}


def auto_sfx(sc):
    """a sound for every visible event, placed on its frame; one effect per ~.12 s, pops thinned to stay clean"""
    ev = []
    add = lambda pr, t, kind, vol: ev.append((pr, dict(t=round(max(0, t), 3), kind=kind, vol=vol, auto=True)))
    for i, b in enumerate(sc["beats"]):
        if i and b["t"] > .2:
            add(3, b["t"] - .08, "whoosh", .32)
        for s in b.get("shakes", []):
            add(5, s, "impact", .6)
        for p in b["items"]:
            ty, t = p["type"], p["t"]
            if ty == "fig":
                if p.get("in") == "draw" and t > b["t"] + .05:
                    add(2, t, "swoosh", .3)
                for a in p.get("acts", []):
                    if a.get("act") == "fall":
                        add(5, a["t"] + .45, "bodyfall", .7)
                    elif a.get("act") in ("celebrate", "jump"):
                        add(2, a["t"], "bubble", .35)
                    elif a.get("act") == "shock":
                        add(3, a["t"], "riser" if a.get("riser") else "impact", .4)
                continue
            kind = p.get("kind") if ty == "fx" else ty
            if kind in AMBIENT_FX or ty in ("inset", "split") and t <= b["t"] + .05:
                continue                                           # light / steam / smoke: no pop (the sound pass may add a bed)
            if kind in HIT_FX:
                add(5, t, "impact", .5); continue
            if t <= b["t"] + .05 and ty not in MONEY | {"cross", "check"}:
                continue                                           # things already there at the cut ride the whoosh
            if ty in MONEY:
                add(4, t, "cash", .5)
            elif ty == "cross":
                add(5, t, "impact", .6)
            elif ty == "check":
                add(5, t, "ding", .55)
            elif p.get("in") in ("write", "wipe"):
                add(1, t, "click", .35)
            elif ty == "arm":
                add(2, t + p.get("reach", .7) * .3, "laser" if sc.get("theme") == "night" else "swoosh", .3)
            elif ty == "icons":
                for k in range(len(p.get("names", []))):
                    add(1, t + k * p.get("stagger", .14), "pop", .3)
            elif ty in ("arrow", "line", "ring", "graph", "window"):
                add(2, t, "swoosh", .35)
            elif p.get("in", "pop") != "none":
                add(1, t, "bubble", .4)
    ev.sort(key=lambda x: (x[1]["t"], -x[0]))
    out = []
    for pr, e in ev:
        gap = .3 if e["kind"] == "bubble" else .12
        if out and e["t"] - out[-1][1]["t"] < gap:
            if pr > out[-1][0]:
                out[-1] = (pr, e)
            continue
        out.append((pr, e))
    return [e for _, e in out]


def _norm_set(b, prev=None):
    """"set": {"name": "edo_street", "time": "dusk", "w": 2400, ...} -> b["set"] = name + b["set_opts"]; a beat without "set" keeps the
    previous beat's place (and its options); beat "time" is a shortcut for the set's time of day"""
    s = b.get("set")
    if isinstance(s, dict):
        s = dict(s); b["set"] = s.pop("name", None) or (prev or {}).get("set"); b["set_opts"] = {**s, **(b.get("set_opts") or {})}
    elif "set" not in b and prev and prev.get("set"):
        b["set"] = prev["set"]
        if "set_opts" not in b and prev.get("set_opts"):
            b["set_opts"] = dict(prev["set_opts"])
    if b.get("time"):
        b.setdefault("set_opts", {})["time"] = b["time"]


def _prep_nested(p, gy, figdef, cast, warns, where):
    """items inside an "inset" disc / "split" panels: their own times (default = the container's), crowds expanded, theme / cast looks"""
    groups = [(p, p.get("items"))] if p.get("type") == "inset" else [(pn, pn.get("items")) for pn in p.get("panels", [])]
    if p.get("palette") == "day":                                   # a day-palette disc inverts the colours: its figures are ink lines
        figdef = {**figdef, "color": "ink", **({"fill": "#ffffff"} if figdef.get("fill") and not figdef.get("hollow") else {})}
    for owner, items in groups:
        if not items:
            continue
        owner["items"] = items = expand_crowds(items)
        t0 = max(p["t"], owner.get("t", p["t"]) if owner is not p else p["t"])
        for q in items:
            q.setdefault("t", t0); q.setdefault("until", p["until"])
            q["t"] = max(q["t"], p["t"]); q["until"] = min(q["until"], p["until"])
            q["out"] = q["until"] < p["until"] - .01; q["fade"] = q["t"] > t0 + .01
            if q.get("type") == "fig":
                _look(q, figdef, cast, warns, where)
                q.setdefault("h", 300); q.setdefault("y", p.get("ground") if p.get("ground") not in (None, False) else gy); q.setdefault("x", 540)
                for a in q.setdefault("acts", [{"act": q.get("act", "stand")}]):
                    a.setdefault("t", q["t"])
                q["acts"].sort(key=lambda a: a["t"])


def write_intent(pdir, sc, beats):
    """beat "sound": ["katana click", {"t": "@draw", "what": "blade rings"}] + the theme's music hint -> <project>/sound/intent.md
    (the sound-design agent reads it next to sound/brief.md: what the director wants heard, on which word)"""
    rows = []
    for i, b in enumerate(beats):
        for s in b.get("sound") or []:
            s = {"what": s} if isinstance(s, str) else s
            rows.append(f"- {float(s.get('t', b['t'])):.2f} s  beat {i + 1} ({b.get('set') or 'no set'}): {s.get('what', '?')}"
                        + (f"  [vol {s['vol']}]" if s.get("vol") else ""))
    th = THEMES_MOD.get(sc.get("theme")) or {}
    if not rows and not th:
        return
    os.makedirs(os.path.join(pdir, "sound"), exist_ok=True)
    head = [f"# Sound intent ({th.get('name', sc.get('theme', 'stickman'))})", "",
            f"Music bed: {sc.get('music_hint') or ((th.get('eras') or {}).get(sc.get('era')) or {}).get('music') or th.get('music') or 'one calm bed under the voice'}"
            " (one bed, -20..-25 dB under the voice; `python -m studio.sounddesign music \"<mood>\"`).",
            "One SFX family for the whole short; a sound only where the picture shows its cause (cut, act, prop, effect).", ""]
    open(os.path.join(pdir, "sound", "intent.md"), "w", encoding="utf-8").write("\n".join(head + (["## Director's cues"] + rows if rows else [])) + "\n")


AMBIENT_FX = {"rays", "glow", "shaft", "steam", "smoke", "embers", "sparkle", "halo", "treadmill", "speedlines", "ripple", "glowpath", "dots"}
HIT_FX = {"shockwave", "burst", "shatter", "debris", "cracks", "lightning", "splash", "whiteout"}


def build(pdir):
    sc = json.load(open(os.path.join(pdir, "scene.json"), encoding="utf-8"))
    hf = os.path.join(pdir, "hf"); assets = os.path.join(hf, "assets")
    os.makedirs(assets, exist_ok=True)
    for f in ("hyperframes.json", "meta.json", "package.json"):
        shutil.copy(os.path.join(REPO, "studio", "hf_scaffold", f), hf)
    open(os.path.join(hf, "engine.js"), "w", encoding="utf-8").write(engine_source())   # engine + theme modules (vd_*.js) in one file
    engine_check(hf)
    figdef = THEMES_MOD.apply(sc)                                  # "theme": scene defaults + the theme's default figure (cast base)
    if sc.get("theme") and not THEMES_MOD.get(sc["theme"]) and sc["theme"] not in ("night", "day"):
        print(f"[stickman] WARNING unknown theme '{sc['theme']}' - themes: night, " + ", ".join(list(THEMES_MOD.THEMES) + list(THEMES_MOD.user_themes())))
    cast, warns = sc.get("cast") or {}, []
    font = base64.b64encode(open(FONT, "rb").read()).decode()       # inline: a font request can stall the renderer
    fonts = {}
    for n in sorted(_font_names(sc)):                              # the registry fonts this scene uses, embedded like Anton
        fam, files = FONTS[n]
        src = next((os.path.join(REPO, "library", "fonts", f) for f in files if os.path.exists(os.path.join(REPO, "library", "fonts", f))), None)
        if src and fam not in fonts:
            fonts[fam] = base64.b64encode(open(src, "rb").read()).decode()
        elif not src:
            print(f"[stickman] WARNING font '{n}' not found in library/fonts ({', '.join(files)}) - the fallback family is used")
    v = sc.get("voice") or {}; words = []
    vmp3 = os.path.join(assets, "voice.mp3")
    vname = str(v.get("voice") or "")
    if v.get("audio") or (v.get("text") and vname.startswith(("clone:", "voicebox:", "fish:", "ai33:"))):
        # the member's own recording ("audio": path, transcribed, "text" = caption spelling only) or their cloned / Voicebox / Fish voice
        # (studio.voices.shorts_voice via the 3D engine's helpers: the script's own words forced-aligned; long-form: "max_pause": .6)
        words = _own_voice(pdir, v, vmp3) if v.get("audio") else _cloned_voice(pdir, v, vname, vmp3)
        json.dump(words, open(os.path.join(pdir, "words.json"), "w"), indent=0)
    elif v.get("text"):
        cache = os.path.join(pdir, "words.json"), os.path.join(pdir, "voice.cache.json")
        key = json.dumps([v["text"], v.get("voice"), v.get("rate")])
        same = os.path.exists(cache[1]) and os.path.exists(vmp3) and json.load(open(cache[1]))["key"] == key
        saved = json.load(open(cache[0])) if same and os.path.exists(cache[0]) else None
        if saved is not None and voice_whole(saved, v["text"]):
            words = saved                                      # same script: keep the voice (renders stay identical)
        else:
            if saved is not None:                              # an old answer cut short, saved as if whole (bug mwobt28v)
                print("[stickman] voice: the saved voice-over holds only part of the script (cut short before the free voice was "
                      "checked) - speaking it again", flush=True)
            from studio.voices import VoiceError
            try:                                               # the free voice: a long-form script in checked parts (studio.threed voice)
                words = voice(v["text"], vmp3, v.get("voice", "en-US-AndrewNeural"), v.get("rate", "+8%"))
            except VoiceError as e:                            # every part asked again first: never a voice-over cut short
                raise SystemExit(f"[stickman] the AI voice failed: {e} - then run the same command again")
            json.dump(words, open(cache[0], "w"), indent=0); json.dump({"key": key}, open(cache[1], "w"))
    elif v.get("file"):
        shutil.copy(os.path.join(pdir, v["file"]), vmp3)              # a page upload / studio.voices voiceover: words.json next to it
        words = json.load(open(os.path.join(pdir, v.get("words", "words.json")), encoding="utf-8"))
        if isinstance(words, dict):                                   # studio.transcribe / voices: {"audio", "duration", "words": [...]}
            words = words["words"]
    dur = round(words[-1]["e"] + .5, 2) if words else sc.get("duration", 10)
    sc["duration"] = dur
    _times(sc["beats"], words); _times(sc.get("sfx", []), words)
    for b in sc["beats"]:
        b["items"] = expand_crowds(b.get("items", []))
    beats = sc["beats"]
    for i, b in enumerate(beats):
        if i and b["t"] < beats[i - 1]["t"]:
            print(f"[stickman] WARNING beat {i} starts before beat {i - 1} ({b['t']:.2f} s) - a repeated word? use @word#2")
    beats.sort(key=lambda b: b["t"])
    G = sc.get("ground", 1400)
    for i, b in enumerate(beats):
        b["until"] = beats[i + 1]["t"] if i + 1 < len(beats) else dur
        b.setdefault("ground", G)
        _norm_set(b, beats[i - 1] if i else None)                   # same place until a beat names another
        gy = b["ground"] if b["ground"] is not False else G
        for p in b["items"]:
            if p["type"] == "fx" and not p.get("kind"):
                print(f"[stickman] WARNING beat {i}: fx item without a \"kind\" (kinds: {', '.join(sorted(FX_KINDS))})")
            if p["type"] == "creature" and p.get("kind", "shark") not in CREATURES:
                print(f"[stickman] WARNING beat {i}: creature kind '{p.get('kind')}' does not exist - a shark is drawn (kinds: {', '.join(CREATURES)})")
            p.setdefault("t", b["t"]); p.setdefault("until", b["until"])
            if p["type"] == "kw" and words and "wt" not in p:          # ocean pack key-word caption: each word shows on its spoken word
                i0 = next((j for j, w in enumerate(words) if w["s"] >= p["t"] - .05), None)
                n = len(str(p.get("text", "")).split())
                if i0 is not None and i0 + n <= len(words):
                    p["wt"] = [round(words[i0 + j]["s"], 3) for j in range(n)]
            if p["type"] == "pipe":
                p.setdefault("x", 0); p.setdefault("y", 0)                 # pipe "path" points are world coordinates
            p["t"] = max(p["t"], b["t"]); p["until"] = min(p["until"], b["until"])
            if "dur" in p and p["type"] not in ("counter", "stack", "tank", "fx") and p["type"] not in FX_KINDS:   # fx "dur" = its animation
                p["until"] = min(b["until"], p["t"] + p["dur"])
            p["out"] = p["until"] < b["until"] - .01                 # leaves before the cut: shrink + fade out
            p["fade"] = p["t"] > b["t"] + .01                         # figures already there at the cut don't fade in
            if p["type"] == "fig":
                _look(p, figdef, cast, warns, f"beat {i}")         # theme figure < cast card < the item's own keys
                p.setdefault("h", 800); p.setdefault("y", gy); p.setdefault("x", 540)
                for a in p.setdefault("acts", [{"act": p.get("act", "stand")}]):
                    a.setdefault("t", p["t"])
                p["acts"].sort(key=lambda a: a["t"])
                if not ((-640 < p["x"] < 1720) if sc.get("aspect") == "16:9" else (100 < p["x"] < 980)) and not p.get("_crowd"):
                    print(f"[stickman] WARNING figure {p.get('id')} at x={p['x']} is near the frame edge")
            elif p["type"] in ("inset", "split"):
                _prep_nested(p, gy, figdef, cast, warns, f"beat {i} {p['type']}")
    for w in warns:
        print("[stickman] WARNING", w)
    _footage(pdir, assets, sc, beats)
    cs = sc.get("caption_style", "pop")
    seen = set()
    for i, b in enumerate(beats):
        for p in b["items"]:                                              # a character drawn on once keeps its full look afterwards
            if p["type"] == "fig" and p.get("in") == "draw" and p.get("id") in seen and not p.get("redraw"):
                p["in"] = "pop"; print(f"[stickman] beat {i}: '{p['id']}' was already drawn on in an earlier beat - pops in with its look")
        seen.update(p.get("id") for p in b["items"] if p["type"] == "fig")
        panel_content(b)
        clear_furniture(b, i)
    lit = literal_check(sc, words) if _speaks_english(pdir, sc) else []   # PROP_WORDS is English: "en train de" is not a train
    for w in layout_check(sc) + lit + set_text_check(sc):
        print("[stickman] WARNING", w)
    caps = [] if not words or sc.get("captions", True) is False or cs == "none" else (sub_captions(words) if cs == "sub" else captions(words))
    sc["captions"] = [{"text": c["text"], "t": c["t"], "until": min(c["until"], dur)} for c in caps]
    for i, b in enumerate(beats if sc["captions"] else []):        # captions on: a kw without "y" that 940 puts over them goes just above
        for p in (p for p in b["items"] if p["type"] == "kw" and p.get("y") is None):
            y = kw_y(sc, p)
            if y is None:                                          # never above the frame: it stays, and says so once
                top, bottom = cap_block(sc)
                print(f"[stickman] WARNING beat {i}: the kw {str(p.get('text', ''))!r} sits on the captions (y {top:.0f}-{bottom:.0f}) and has "
                      f"no room above them in the frame - it stays at y {KW_Y}; give it its own \"y\" or move the captions (\"caption_y\")")
            elif y != KW_Y:
                p["y"] = y
    write_intent(pdir, sc, beats)
    snd = sc.get("sound", {})
    if snd.get("auto", True):
        sc["sfx"] = sc.get("sfx", []) + ([] if os.environ.get("RONA_NO_AUTO_SFX") else auto_sfx(sc))
    aud = []                                                       # every sound of the timeline (the 9:16 page plays them; long-form parts mix them with ffmpeg)
    if words:
        aud.append({"src": "assets/voice.mp3", "t": 0, "dur": dur, "vol": 1, "track": 20})
    mu = sc.get("music")
    if mu:                                                         # a music bed (POV / no-voice formats); file in the project or library/music
        mu = {"file": mu} if isinstance(mu, str) else mu
        src = next((q for q in (os.path.join(pdir, mu["file"]), os.path.join(REPO, mu["file"]), os.path.join(REPO, "library", "music", mu["file"])) if os.path.exists(q)), None)
        if src:
            shutil.copy(src, os.path.join(assets, "music" + os.path.splitext(src)[1]))
            aud.append({"src": f"assets/music{os.path.splitext(src)[1]}", "t": 0, "dur": dur, "vol": mu.get("vol", .35 if words else .8), "track": 19})
        else:
            print(f"[stickman] WARNING music file not found: {mu['file']}")
    for i, e in enumerate(sc.get("sfx", [])):
        f = _sfx_file(e); dst = os.path.join(assets, f)
        if not os.path.exists(dst):
            shutil.copy(os.path.join(SFX, f), dst)
        aud.append({"src": f"assets/{f}", "t": round(e["t"], 3), "dur": round(min(3, max(.3, dur - e["t"])), 2), "vol": e.get("vol", .5), "track": 21 + i % 8})
    W, H = (1920, 1080) if sc.get("aspect") == "16:9" else (1080, 1920)
    page = _page(sc, dur, W, H, font, fonts, aud)
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(page)
    from studio.threed import _jsn
    js = json.dumps({"scene": sc, "dur": dur, "W": W, "H": H, "aud": aud, "fonts": sorted(fonts)}, default=_jsn)   # dumped first: a failure never leaves a half-written built.json
    open(os.path.join(hf, "built.json"), "w", encoding="utf-8").write(js)
    n = sum(len(b["items"]) for b in beats)
    nsfx = len(sc.get("sfx") or [])                                # "sound": {"auto": false} and no "sfx" list: none (was a KeyError here)
    print(f"[stickman] {len(beats)} beats, {n} items, {len(caps)} captions, {nsfx} sfx, {dur:.1f} s, {W}x{H} -> {hf}")
    return hf, dur


def _footage(pdir, assets, sc, beats):
    """real-footage shots (2026-11-18, the ocean pack's drawn looks with real clips): a beat {"footage": {"src": "<file in the project or a
    path>", "from": <s in the file>, "crop": "crop=W:H[:X:Y]" (optional, whole pixels)}} plays that clip full frame under the canvas - the
    engine draws nothing of the set / world on that beat, only its screen overlays (OVERLAYS: labels, key-word captions), the captions and
    the transitions. Each clip is cut ONCE to the frame size, 30 fps, no sound, by the studio's own ffmpeg (studio.enc.ffmpeg_exe: PATH,
    else the WinGet folder) -> hf/assets/foot_NNN.mp4 (its .cachekey file skips the cut when nothing changed). Any other "crop" is
    ignored with a WARNING: it goes into ffmpeg's filter graph, where only a plain crop belongs. The clip's video length (ffprobe,
    _clip_len) is checked first: a "from" past its end = a WARNING and the clip from 0 (ffmpeg cut it to a 0-frame mp4 without a word, and
    that was cached), a clip shorter than its beat = a WARNING; a cut is cached only with frames in it - a cut without any stops the build
    in one line that names what was measured."""
    from studio import enc as ENC
    W, H = (1920, 1080) if sc.get("aspect") == "16:9" else (1080, 1920)
    for i, b in enumerate(beats):
        fo = b.get("footage")
        if not fo:
            continue
        fo = {"src": fo} if isinstance(fo, str) else fo
        src = next((q for q in (os.path.join(pdir, fo["src"]), fo["src"]) if os.path.exists(q)), None)
        if not src:
            raise SystemExit(f"[stickman] beat {i}: footage file not found: {fo['src']}")
        crop = str(fo.get("crop") or "").strip()
        if crop and not CROP_RE.fullmatch(crop):
            print(f"[stickman] WARNING beat {i}: footage \"crop\" {crop!r} is ignored - only crop=W:H or crop=W:H:X:Y (whole pixels)")
            crop = ""
        try:
            start = max(0.0, float(fo.get("from") or 0))
        except (TypeError, ValueError):
            print(f"[stickman] WARNING beat {i}: footage \"from\" {fo.get('from')!r} is not a number of seconds - the clip starts at 0")
            start = 0.0
        (length, how), beat = _clip_len(src) or (None, ""), b["until"] - b["t"]   # None: ffprobe could not tell (the cut is still checked)
        if length is not None and start and start >= length - 1 / 30:
            print(f"[stickman] WARNING beat {i}: footage \"from\" {start:g} s is past the end of {fo['src']} ({length:.2f} s long) - "
                  "the clip starts at 0")
            start = 0.0
        if length is not None and length - start < beat - .05:
            print(f"[stickman] WARNING beat {i}: footage {fo['src']} has {length - start:.2f} s from {start:g} s on, its beat lasts {beat:.2f} s - "
                  f"{FOOT_AFTER} for the last {beat - length + start:.2f} s (an earlier \"from\", a longer clip or a shorter beat)")
        hidden = sorted({p["type"] for p in b["items"] if p["type"] not in OVERLAYS})
        if hidden:
            print(f"[stickman] WARNING beat {i}: a footage beat shows the clip and its screen overlays only - not drawn: {', '.join(hidden)}")
        name, d = f"foot_{i:03d}.mp4", round(b["until"] - b["t"] + .5, 3)
        dst = os.path.join(assets, name); mark = dst + ".cachekey"
        key = f"{os.path.abspath(src)}|{os.path.getmtime(src)}|{start:.3f}|{d}|{crop}|{W}x{H}"
        if not (os.path.exists(dst) and os.path.exists(mark) and open(mark, encoding="utf-8").read() == key):
            if os.path.exists(mark):
                os.remove(mark)                                    # a cut that fails half way is never taken for a finished one
            vf = (crop + "," if crop else "") + f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=30"
            r = subprocess.run([ENC.ffmpeg_exe(), "-y", "-v", "error", "-ss", f"{start:.3f}", "-i", src, "-t", str(d), "-an", "-vf", vf,
                                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", dst],
                               capture_output=True, text=True, errors="replace")
            if r.returncode or not os.path.exists(dst):
                raise SystemExit(f"[stickman] beat {i}: ffmpeg could not cut the footage {src}: {r.stderr.strip()[-600:]}")
            if _frames(dst) == 0:                                  # ffmpeg exits 0 on a cut with nothing in it: never cached
                os.remove(dst)
                raise SystemExit(f"[stickman] beat {i}: the footage cut of {fo['src']} has no frames - the clip "
                                 + (f"measured {length:.2f} s ({how})" if length is not None else "is of a length ffprobe cannot read")
                                 + f", \"from\" {start:g} s")
            open(mark, "w", encoding="utf-8").write(key)
        b["_foot"] = "assets/" + name


# what a footage beat shows once its clip has ended (checked 2026-11-23: a 1.5 s clip under a 3 s beat - the rendered mp4 holds the clip's
# last frame to the cut, only the overlays still move)
FOOT_AFTER = "its last frame stays on screen"


def _probe(path, *args):
    """the studio's own ffprobe (studio.enc.ffmpeg_exe: PATH, else the WinGet folder) -> its output; None when it cannot run"""
    from studio import enc as ENC
    try:
        return subprocess.run([ENC.ffmpeg_exe("ffprobe"), "-v", "error", *args, "-of", "csv=p=0", path], capture_output=True, text=True,
                              errors="replace", timeout=120).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None


def _clip_len(path):
    """a footage clip's length -> (seconds, what measured it); None when ffprobe cannot tell. The VIDEO's own length first: its stream
    duration (mp4 / mov), else its frames counted (-count_packets) over its frame rate (a Matroska / WebM file keeps no stream duration),
    else the file's duration - its longest stream, which may be a longer sound track (a 3 s video with 10 s of audio: 10 s)"""
    def num(*what):                                                # a length > 0 ffprobe printed, else None ("N/A": none kept)
        try:
            s = float((_probe(path, *what) or "").split()[0].strip(","))
        except (ValueError, IndexError):
            return None
        return s if 0 < s < math.inf else None
    s = num("-select_streams", "v:0", "-show_entries", "stream=duration")
    if s is not None:
        return s, "its video stream's duration"
    n, fps = _frames(path), _fps(path)
    if n and fps:
        return n / fps, f"its video's {n} frames at {fps:g} fps"
    s = num("-show_entries", "format=duration")
    return (s, "the file's duration = its longest stream; ffprobe read no length of the video itself") if s is not None else None


def _fps(path):
    """the video stream's frame rate (avg_frame_rate, else r_frame_rate: "30000/1001" -> 29.97); None when ffprobe gives none"""
    for what in ("stream=avg_frame_rate", "stream=r_frame_rate"):
        num, _, den = (_probe(path, "-select_streams", "v:0", "-show_entries", what) or "").split(",")[0].strip().partition("/")
        try:
            f = float(num) / float(den or 1)
        except (ValueError, ZeroDivisionError):
            continue
        if f > 0 and math.isfinite(f):
            return f
    return None


def _frames(path):
    """how many video frames a cut holds (its packets counted, nothing decoded): 0 = no video in it; None when ffprobe cannot tell"""
    out = _probe(path, "-select_streams", "v:0", "-count_packets", "-show_entries", "stream=nb_read_packets")
    if not out:
        return None if out is None else 0
    try:
        return int(out.split()[0].strip(","))
    except ValueError:
        return None


def _footage_tags(sc, dur):
    """the <video> clips of the footage beats (under the canvas, track 0), shifted into a render part's own clock"""
    t0 = (sc.get("part") or {}).get("t0", 0)
    out = []
    for b in sc.get("beats", []):
        if not b.get("_foot"):
            continue
        a, z = max(b["t"], t0), min(b["until"], t0 + dur)
        if z - a < .01:
            continue
        out.append(f'  <video class="clip foot" data-start="{a - t0:.3f}" data-duration="{z - a:.3f}" data-track-index="0" '
                   f'data-media-start="{a - b["t"]:.3f}" data-volume="0" muted playsinline src="{b["_foot"]}"></video>')
    return "\n".join(out)


def _page(sc, dur, W, H, font, fonts, aud):
    """the HyperFrames page: one canvas clip (engine.js draws every frame) + the audio clips (none for a long-form part)"""
    from studio.threed import _jsn                                 # numpy scalar -> .item(): one stray np.bool_ never kills a render
    tags = "\n".join(f'  <audio class="clip" data-start="{a["t"]:.3f}" data-duration="{a["dur"]:.2f}" data-track-index="{a["track"]}" '
                     f'src="{a["src"]}" data-volume="{a["vol"]}"></audio>' for a in aud)
    foot = _footage_tags(sc, dur)                                   # footage beats only: no video tag / CSS on a page without one
    foot_css = f"\nvideo.foot{{position:absolute;inset:0;width:{W}px;height:{H}px;object-fit:cover}}" if foot else ""
    foot_tags = foot + "\n" if foot else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8" /><meta name="viewport" content="width={W}, height={H}" />
<script src="https://cdn.jsdelivr.net/npm/gsap@3.14.2/dist/gsap.min.js"></script>
<style>
html,body{{margin:0;width:{W}px;height:{H}px;overflow:hidden;background:{sc.get('bg', '#f7f2e8')}}}
#root{{position:relative;width:{W}px;height:{H}px}} #c{{position:absolute;inset:0;width:{W}px;height:{H}px}}{foot_css}
</style></head>
<body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="{W}" data-height="{H}">
{foot_tags}  <div class="clip" data-start="0" data-duration="{dur}" data-track-index="1"><canvas id="c" width="{W}" height="{H}"></canvas></div>
{tags}
</div>
<script>window.SCENE = {json.dumps(sc, default=_jsn)}; window.FONT_B64 = "{font}"; window.FONTS = {json.dumps(fonts)}; window.FONT_DESC = {json.dumps(FONT_DESC)};</script>
<script type="module" src="engine.js"></script>
</body></html>"""


def _hf_render(hf, out_mp4, workers=None):
    from studio.shorts import hf_cmd, hf_enc_args                  # node + the repo's HyperFrames (npx: ~4 s), NVENC encode when there
    from studio import ffmix as FM
    FM.hf_premix(hf, tag="[stickman]")                             # voice + music + sound effects -> one premixed track (studio/ffmix.py)
    w = workers or os.environ.get("RONA_WORKERS")
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    gpu = hf_enc_args()
    r = subprocess.run(hf_cmd() + ["render", "-o", out_mp4, "-q", "standard", "--sdr"] + (["--workers", str(w)] if w else [])
                       + gpu, cwd=hf, capture_output=True, text=True, errors="replace")
    ok = r.returncode == 0 and os.path.exists(out_mp4)
    if not ok:
        print(r.stdout[-1500:], r.stderr[-800:])
        if gpu:                                                    # the card's encoder failed: switched off, so the next render
            from studio.render_parts import card_off               # (and the clip cuts) go to the processor (overheat Ship A,
            card_off(r.stdout + r.stderr)                          # 2026-11-12)
    return ok


def render(pdir, only=None, jobs=None, part_s=None):
    """9:16 short: one composition -> out/short.mp4 (unchanged). 16:9 long-form ("aspect": "16:9"): render_long (parts -> join)"""
    pdir = os.path.abspath(pdir)
    # (2026-11-27, the renderer review) a repair of the renderer that runs is waited for first, as studio.render_parts' renders wait
    # - a long Stickman video (Claude's, or Autopilot's stickman looks) rendered at once: it failed, or ran an unpinned npx download
    try:
        from studio import renderer as RR
        why = None if RR.status()["state"] in ("ok", "off") else RR.wait(say=lambda m: print("[stickman]", m, flush=True),
                                                                         why="stickman " + os.path.basename(pdir))
    except Exception:                                              # noqa: BLE001 - a check that cannot run never stops a render
        why = None
    if why:                                                        # (before the build and the 16:9 hand-off: both kinds wait)
        print("[stickman] render STOPPED:", why, flush=True)
        return False
    sc0 = json.load(open(os.path.join(pdir, "scene.json"), encoding="utf-8"))
    if sc0.get("aspect") == "16:9" or sc0.get("parts"):
        return render_long(pdir, only=only, jobs=jobs, part_s=part_s)
    hf, dur = build(pdir)
    out = os.path.join(pdir, "out"); os.makedirs(out, exist_ok=True)
    ok = _hf_render(hf, os.path.join(out, "short.mp4"))
    if ok:                                                         # an NVENC render: the bt709 colour tags libx264's carry, by a
        from studio.render_parts import tag_colour                 # stream copy (2026-11-23)
        tag_colour(os.path.join(out, "short.mp4"))
    print("[stickman]", "rendered" if ok else "render FAILED", os.path.join(out, "short.mp4"))
    return ok


# ------------------------------------------------------------------ long-form: render in parts, join, one audio mix (studio.render_parts pattern)
FPS = 30


def split_parts(beats, dur, part_s=60.0):
    """part boundaries on beat cuts (frame-exact): about part_s seconds each, never a part under 40 % of part_s (merged)"""
    cuts = sorted({round(b["t"] * FPS) / FPS for b in beats if 0 < b["t"] < dur})
    edges, last = [0.0], 0.0
    while dur - last > part_s * 1.4:
        want = last + part_s
        c = min((x for x in cuts if x > last + part_s * .4), key=lambda x: abs(x - want), default=None)
        if c is None or dur - c < part_s * .4:
            break
        edges.append(c); last = c
    edges.append(round(dur * FPS) / FPS)
    return [(edges[i], edges[i + 1]) for i in range(len(edges) - 1)]


def mix_audio(hf, aud, dur, out_wav):
    """the whole timeline's sound in one pass (voice + music + every sfx at its time and volume) - parts carry no audio, so a
    10-minute video never puts hundreds of audio clips in one composition and the joins have no audio seams"""
    if not aud:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo", "-t", f"{dur:.3f}", out_wav], check=True)
        return out_wav
    srcs = list(dict.fromkeys(a["src"] for a in aud))            # one input per file (a sound used 40 times = one -i + asplit)
    ins, fl = [], []
    for j, f in enumerate(srcs):
        ins += ["-i", os.path.join(hf, f)]
        n = sum(a["src"] == f for a in aud)
        fl.append(f"[{j}:a]aresample=48000,aformat=channel_layouts=stereo" + (f",asplit={n}" if n > 1 else "") + "".join(f"[s{j}_{k}]" for k in range(n)))
    used = {}
    for i, a in enumerate(aud):
        j = srcs.index(a["src"]); k = used.get(j, 0); used[j] = k + 1
        d = int(round(a["t"] * 1000))
        fl.append(f"[s{j}_{k}]atrim=0:{a['dur']:.3f},volume={a['vol']},adelay={d}|{d}[a{i}]")
    fl.append("".join(f"[a{i}]" for i in range(len(aud))) + f"amix=inputs={len(aud)}:normalize=0:dropout_transition=0,atrim=0:{dur:.3f},apad=whole_dur={dur:.3f}[out]")
    script = out_wav + ".filter.txt"
    open(script, "w", encoding="utf-8").write(";\n".join(fl))
    # the safe mix (studio/ffmix.py): ffmpeg 5 / 6 run this command (-filter_complex_script); on ffmpeg 7+ every effect file is
    # opened inside the graph (one -i per file could freeze near the end), the effects are added up in sub-mixes; a mix that
    # stops moving is stopped and run the other way
    from studio import ffmix as FM
    sfx_file = lambda f: all(a.get("track", 21 if a["dur"] <= 3.0 else 0) >= 21 for a in aud if a["src"] == f)   # voice 20, music 19
    sounds = [j for j, f in enumerate(srcs) if sfx_file(f)]
    spans = {f"a{i}": (int(round(a["t"] * 1000)) / 1000.0, 0.0, float(a["dur"]), os.path.join(hf, a["src"]))
             for i, a in enumerate(aud) if sfx_file(a["src"])}
    try:
        FM.mix(["ffmpeg", "-y", "-v", "error"] + ins + FM.graph_opt(script) + ["-map", "[out]", "-ar", "48000", out_wav], sounds,
               out_wav + ".graph.txt", tag="[stickman]", spans=spans)
    except FM.MixError as e:
        raise SystemExit("[stickman] audio mix failed: " + (str(e) if e.stuck else e.err[-800:]))
    return out_wav


def render_long(pdir, only=None, jobs=None, part_s=None):
    """16:9 long-form (5-15 min): build once, cut the timeline into parts on beat cuts (~60 s each, "part_s" / --part-s), render each
    part as its own small page (video only, the same scene with "part": {t0, dur}), join them with ffmpeg (stream copy), then lay ONE
    audio mix (voice + music + sfx) under the joined picture -> out/video.mp4. `only` = re-render just those part numbers (1-based) and
    re-join; jobs = parts rendered at once (default 1: each part already uses RONA_WORKERS Chrome workers)."""
    import time
    from concurrent.futures import ThreadPoolExecutor
    pdir = os.path.abspath(pdir)
    hf, dur = build(pdir)
    B = json.load(open(os.path.join(hf, "built.json"), encoding="utf-8"))
    sc, W, H = B["scene"], B["W"], B["H"]
    part_s = float(part_s or sc.get("part_s") or os.environ.get("RONA_PART_S") or 60)
    parts = split_parts(sc["beats"], dur, part_s)
    out = os.path.join(pdir, "out"); pdir_parts = os.path.join(out, "parts"); os.makedirs(pdir_parts, exist_ok=True)
    font = base64.b64encode(open(FONT, "rb").read()).decode()
    fonts = {}
    for fam in B["fonts"]:
        files = next((v[1] for v in FONTS.values() if v[0] == fam), [])
        src = next((os.path.join(REPO, "library", "fonts", f) for f in files if os.path.exists(os.path.join(REPO, "library", "fonts", f))), None)
        if src:
            fonts[fam] = base64.b64encode(open(src, "rb").read()).decode()
    print(f"[stickman] long-form {W}x{H}, {dur:.1f} s -> {len(parts)} part(s): " + ", ".join(f"{a:.1f}-{b:.1f}" for a, b in parts))
    todo = []
    for k, (t0, t1) in enumerate(parts, 1):
        ph = os.path.join(pdir, "hf_parts", f"p{k:02d}"); os.makedirs(ph, exist_ok=True)
        for f in ("hyperframes.json", "meta.json", "package.json", "engine.js"):
            shutil.copy(os.path.join(hf, f), ph)
        for b in sc["beats"]:                                    # the footage clips this part plays (real-footage beats)
            if b.get("_foot") and b["t"] < t1 and b["until"] > t0:
                os.makedirs(os.path.join(ph, "assets"), exist_ok=True); shutil.copy(os.path.join(hf, b["_foot"]), os.path.join(ph, b["_foot"]))
        pdur = round(t1 - t0, 4)                             # t0 / t1 sit on the 30 fps grid: each part = exactly its frames (checked: 1040 + 1035 = 2075)
        psc = dict(sc); psc["part"] = {"t0": round(t0, 4), "dur": pdur}
        open(os.path.join(ph, "index.html"), "w", encoding="utf-8").write(_page(psc, pdur, W, H, font, fonts, []))
        mp4 = os.path.join(pdir_parts, f"part_{k:02d}.mp4")
        if only and k not in only and os.path.exists(mp4):
            continue
        todo.append((k, ph, mp4, t1 - t0))
    t_start = time.time()

    def one(job):
        k, ph, mp4, d = job
        t = time.time(); ok = _hf_render(ph, mp4)
        print(f"[stickman] part {k}/{len(parts)} ({d:.1f} s) {'rendered' if ok else 'render FAILED'} in {time.time() - t:.0f} s", flush=True)
        return ok
    with ThreadPoolExecutor(max_workers=max(1, int(jobs or os.environ.get("RONA_JOBS") or 1))) as ex:
        oks = list(ex.map(one, todo))
    if not all(oks):
        print("[stickman] render FAILED (a part) - fix and run again with --only <part numbers>")
        return False
    lst = os.path.join(pdir_parts, "concat.txt")
    open(lst, "w", encoding="utf-8").write("".join(f"file 'part_{k:02d}.mp4'\n" for k in range(1, len(parts) + 1)))
    silent = os.path.join(pdir_parts, "joined.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-an", "-c", "copy", silent], check=True)
    nf = int(subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v", "-show_entries", "stream=nb_read_packets", "-of", "csv=p=0", silent],
                            capture_output=True, text=True).stdout.strip().strip(",") or 0)
    want = sum(round((b - a) * FPS) for a, b in parts)
    if nf != want:                                                   # a part one frame long / short = picture and voice drift after it
        print(f"[stickman] WARNING the joined picture has {nf} frames, the parts should give {want} - check the part edges")
    wav = mix_audio(hf, B["aud"], dur, os.path.join(pdir_parts, "mix.wav"))
    final = os.path.join(out, "video.mp4")
    from studio.render_parts import colour_args, video_stream     # NVENC parts: the bt709 colour tags libx264's carry (2026-11-23)
    tag = colour_args([video_stream(os.path.join(pdir_parts, f"part_{k:02d}.mp4")) for k in range(1, len(parts) + 1)])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                    *tag, "-t", f"{dur:.3f}", final], check=True)
    vd = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", final], capture_output=True, text=True).stdout or 0)
    if todo:                                                         # a re-join only (--only 0) keeps the last real timing
        json.dump({"render_s": round(time.time() - t_start, 1), "parts": parts, "parts_rendered": len(todo), "dur": dur}, open(os.path.join(out, "render_time.json"), "w"))
    print(f"[stickman] rendered {final} ({vd:.2f} s, timeline {dur:.2f} s, {len(todo)} part(s) rendered in {time.time() - t_start:.0f} s)")
    return True


# ------------------------------------------------------------------ layout check (build + `check` print it; the page auto-fits text at render)
CHAR = {"anton": .47, "hand": .52, "serif": .6}
MARGIN, MINPX = 40, 34


def _land(sc):
    """16:9 long-form: (canvas w, h, world scale) - zoom 1 shows 2560 x 1440 world px (engine.js LAND / KS)"""
    return (1920, 1080, sc.get("world_scale", .75)) if sc.get("aspect") == "16:9" else None


def _cam_y0(sc, b):
    """default camera y: 960 at 9:16; at 16:9 the ground sits at ~78 % of the frame (engine.js camY0)"""
    if not _land(sc):
        return 960
    g = b.get("ground") if isinstance(b.get("ground"), (int, float)) and not isinstance(b.get("ground"), bool) else sc.get("ground", 1400)
    return g - sc.get("cam_dy", 400)


def _cams(b, sc=None):
    """every camera framing a beat passes through (start, end / keys), with the cut snap"""
    c = b.get("cam") or {}
    c0 = {"x": 540, "y": _cam_y0(sc or {}, b), "zoom": 1, **{k: c[k] for k in ("x", "y", "zoom") if k in c}}
    out = [c0]
    if c.get("keys"):
        cur = dict(c0)
        for k in c["keys"]:
            cur = {q: k.get(q, cur[q]) for q in ("x", "y", "zoom")}
            out.append(dict(cur))
    else:
        out.append({**c0, "zoom": c0["zoom"] * 1.05, **{k: v for k, v in (c.get("to") or {}).items() if k in ("x", "y", "zoom")}})
    return out


def _view(sc, cam):
    """world rect visible on screen (inside the window when there is one), minus the margin"""
    win, L = sc.get("window"), _land(sc)
    if win is not None:
        w = {"x": 40, "y": 430, "w": 1000, "h": 1220, **win}
        s = (L[2] * w["w"] / L[0] if L else w["w"] / 1080) * cam["zoom"]
        hw, hh = (w["w"] / 2 - MARGIN * .6) / s, (w["h"] / 2 - MARGIN * .6) / s
    elif L:
        hw, hh = (L[0] / 2 - MARGIN) / (L[2] * cam["zoom"]), (L[1] / 2 - MARGIN) / (L[2] * cam["zoom"])
    else:
        hw, hh = (540 - MARGIN) / cam["zoom"], (960 - MARGIN) / cam["zoom"]
    return cam["x"] - hw, cam["y"] - hh, cam["x"] + hw, cam["y"] + hh


def _text_w(p):
    if p["type"] == "counter":
        v = max(abs(p.get("value", 0)), abs(p.get("start", 0)))
        s = f"{p.get('prefix', '')}{v:,.{p.get('decimals', 0)}f}{p.get('suffix', '')}"; size = p.get("size", 150)
    else:
        s = max(str(p.get("text", "")).split("|"), key=len); size = p.get("size", 120)
    return len(s) * size * CHAR.get(p.get("font") or "anton", .47) + size * (.6 if p.get("box") else .2), size


def layout_check(sc):
    """warnings for what would still clip or be unreadable after the page's auto-fit"""
    warn, ks = [], (_land(sc) or (0, 0, 1))[2]
    for i, b in enumerate(sc["beats"]):
        cams = _cams(b, sc); zmax = max(c["zoom"] for c in cams) * 1.06
        if b.get("chapter") and (not isinstance(b["chapter"], dict) or b["chapter"].get("layout", "full") == "full"):
            continue                                                   # a full chapter card draws no set / items
        for p in b["items"]:
            ty, name = p["type"], p.get("id") or p.get("text") or p.get("name") or p["type"]
            if ty in ("text", "counter"):
                w, size = _text_w(p); vw = (_view(sc, cams[0])[2] - _view(sc, cams[0])[0])
                if w * (p.get("scale", 1)) > vw:
                    f = vw / (w * p.get("scale", 1)); px = size * p.get("scale", 1) * f * zmax * ks * (1000 / 1080 if sc.get("window") is not None else 1)
                    if px < MINPX:
                        warn.append(f"beat {i} '{name}': too long for the frame - auto-fit would make it {px:.0f} px (< {MINPX}); shorten it or split it with |")
                    else:
                        warn.append(f"beat {i} '{name}': auto-fit shrinks it to {f:.0%} to stay inside the frame")
                elif size * p.get("scale", 1) * ks * min(c["zoom"] for c in cams) < MINPX:
                    warn.append(f"beat {i} '{name}': {size}px text is too small to read on a phone (min {MINPX})")
            elif ty == "fig" and not p.get("_crowd"):
                xs = [p["x"]] + [a["to"] if isinstance(a.get("to"), (int, float)) else a["to"][0] for a in p.get("acts", []) if a.get("to") is not None]
                if (b.get("cam") or {}).get("follow") == p.get("id"):
                    xs = [cams[0]["x"]]                                # a tracking shot keeps its walker framed
                hw, top = .17 * p["h"], p["y"] - 1.02 * p["h"]
                for c in cams:
                    v = _view(sc, c)
                    if min(xs) - hw < v[0] or max(xs) + hw > v[2] or top < v[1]:
                        warn.append(f"beat {i} figure '{name}' is cut by the frame at camera {c} (x {min(xs)}-{max(xs)}, head top {top:.0f})"); break
            elif ty in ("house", "car", "phone", "coin", "clock", "stack", "window", "tank") and "x" in p:
                s = p.get("size", 260) if ty != "window" else max(p.get("w", 600), p.get("h", 420)) / 2
                for c in cams:
                    v = _view(sc, c)
                    if p["x"] - s / 2 < v[0] - MARGIN or p["x"] + s / 2 > v[2] + MARGIN:
                        warn.append(f"beat {i} {ty} '{name}' is cut by the frame at camera {c}"); break
    return warn


def panel_content(b):
    """a drawn panel never sits empty: it starts with the first thing drawn inside it (within 0.25 s)"""
    for w in b["items"]:
        if w["type"] != "window":
            continue
        x0, x1 = w.get("x", 540) - w.get("w", 600) / 2, w.get("x", 540) + w.get("w", 600) / 2
        y0, y1 = w.get("y", 960) - w.get("h", 420) / 2, w.get("y", 960) + w.get("h", 420) / 2
        inside = [p for p in b["items"] if p is not w and p["type"] != "window" and x0 <= p.get("x", -1) <= x1
                  and y0 - 10 <= (p.get("y", -1) - (p.get("h", 0) * .5 if p["type"] == "fig" else 0)) <= y1 + 10]
        if not inside:
            print(f"[stickman] WARNING panel '{w.get('tag', '')}' has nothing inside it"); continue
        first = min(p["t"] for p in inside)
        if abs(first + .1 - w["t"]) > .05:                                # the panel draws around content that is already drawing
            print(f"[stickman] panel '{w.get('tag', '')}' moved to {first + .1:.2f} s (its content starts at {first:.2f} s)")
            w["t"] = round(first + .1, 3)
        for p in inside:                                                  # what draws itself inside a panel draws fast
            if p.get("in") == "draw" and p["t"] - w["t"] < .3:
                p["draw"] = min(p.get("draw", .9), .55)


# ------------------------------------------------------------------ literal props + furniture
# a spoken noun -> what on screen counts as showing it (item types, or icon names)
PROP_WORDS = {"guitar": {"guitar"}, "phone": {"phone"}, "phones": {"phone"}, "car": {"car"}, "cars": {"car"}, "house": {"house"},
              "coin": {"coin", "stack", "rain", "old_coin"}, "coins": {"coin", "stack", "rain", "old_coin"},
              "cash": {"bill", "stack", "rain", "coin", "moneybag"},
              "clock": {"clock"}, "book": {"book"}, "books": {"book"}, "burger": {"burger"}, "trophy": {"trophy"}, "bottle": {"bottle"},
              "beer": {"bottle"}, "tv": {"tv"}, "television": {"tv"}, "game": {"gamepad"}, "games": {"gamepad"}, "gym": {"dumbbell"},
              "target": {"target"}, "goal": {"target", "flag"}, "goals": {"target", "flag"}, "idea": {"bulb"}, "ideas": {"bulb"},
              "skull": {"skull"}, "fire": {"fire", "torch"}, "coffee": {"coffee", "mug"}, "latte": {"coffee", "mug"}, "cup": {"coffee", "mug"},
              "graph": {"graph"}, "chart": {"graph", "bars"},
              # theme props (vd_props.js): era + everyday props drawn in code
              "katana": {"katana"}, "sword": {"katana", "gladius", "sword", "scimitar"}, "swords": {"katana", "gladius", "sword", "scimitar"},
              "abacus": {"abacus"},     # (sword / scimitar = a figure's "carry" kinds, vd_figure.js - never an item type)
              "scroll": {"scroll"}, "scrolls": {"scroll"}, "brush": {"brush", "hand"}, "lantern": {"lantern"}, "lanterns": {"lantern"},
              "cat": {"cat"}, "cats": {"cat"}, "shield": {"shield"}, "shields": {"shield"}, "spear": {"spear", "spears"},
              "spears": {"spears", "spear"}, "rice": {"sack"}, "fan": {"fan"}, "jar": {"jar"}, "jars": {"jar"}, "mummy": {"mummy"},
              "notebook": {"notebook"}, "mug": {"mug"}, "envelope": {"envelope"}, "letter": {"envelope", "document"},
              "cage": {"cage"}, "torch": {"torch"}, "meat": {"meat"}, "boulder": {"boulder"}, "train": {"metro_platform"}}


# bands of a set that are always drawn (never hidden): text placed on them reads as a mess (member sim 2026-10-21: "$1,800/yr" on the awning)
SET_BANDS = {"shop": [("awning", 300, 455)]}


def set_text_check(sc):
    """a title / number / counter drawn over a set's fixed band (the shop awning) or a furniture piece that stays in the beat"""
    out = []
    for i, b in enumerate(sc["beats"]):
        bands = list(SET_BANDS.get(b.get("set"), []))
        bands += [(k, z[1], z[3]) for k, z in FURNITURE.get(b.get("set"), {}).items() if z[1] > 0 and k not in b.get("hide", [])]
        for p in b["items"]:
            if p["type"] not in ("text", "counter") or p.get("avoid") is False and p.get("fit") is False:
                continue
            y, sz = float(p.get("y", 400)), float(p.get("size", 120))
            lines = str(p.get("text", "")).count("|") + 1
            a, z = y - sz * 0.55 * lines, y + sz * 0.55 * lines
            for name, b0, b1 in bands:
                if a < b1 and z > b0:
                    out.append(f"beat {i}: {p['type']} '{p.get('text', p.get('value', ''))}' (y {a:.0f}-{z:.0f}) sits on the {b.get('set')} {name} "
                               f"(y {b0}-{b1}) - move it (e.g. y {b1 + sz * 0.6 * lines:.0f}) or use set \"wall\"")
    return out


def _speaks_english(pdir, sc):
    """PROP_WORDS is English: the script's language = scene "language" / voice "language" > the request's job.json options.language
    (this project or its parent <request>_N, any kind) > the edge-tts voice's locale; unknown = English (bug report 2026-10: French "en train de")"""
    v = sc.get("voice") or {}
    lang = sc.get("language") or v.get("language")
    base = os.path.basename(os.path.normpath(pdir))
    for s in ([] if lang else [base] + ([re.sub(r"_\d+$", "", base)] if re.search(r"_\d+$", base) else [])):
        try:
            lang = ((json.load(open(os.path.join(os.path.dirname(os.path.normpath(pdir)), s, "job.json"), encoding="utf-8-sig")).get("options") or {}).get("language"))
        except (OSError, ValueError, AttributeError):
            continue
        if lang:
            break
    if not lang and re.match(r"[a-z]{2,3}-[A-Z]{2}-", str(v.get("voice") or "")):
        lang = v["voice"]                                          # "fr-FR-HenriNeural" -> fr
    return not lang or str(lang).strip().lower().startswith("en")   # "English" / "en" / "en-US"


def literal_check(sc, words):
    """a beat whose words name a thing the engine can draw, but which doesn't show it (English words: build skips it for other languages)"""
    out = []
    for i, b in enumerate(sc["beats"]):
        shown = {b.get("set")}
        allp = list(b["items"])
        for p in b["items"]:                                       # what an inset disc / split panel shows counts too
            allp += p.get("items", []) if p["type"] == "inset" else [q for pn in p.get("panels", []) for q in pn.get("items", [])] if p["type"] == "split" else []
        for p in allp:
            shown.add(p["type"])
            if p["type"] == "fx":
                shown.add(p.get("kind"))
            if p["type"] == "fig":
                shown.update((c.get("kind") if isinstance(c, dict) else c) for c in p.get("carry") or [])
            if p.get("holds"):
                shown.add(p["holds"])
            if p["type"] == "icon":
                shown.add(p.get("name"))
            if p["type"] == "icons":
                shown.update(p.get("names", []))
            if p["type"] == "bubble" and p.get("icon"):
                shown.add(p["icon"])
            if p["type"] == "rain":
                shown.add(p.get("icon", "bill"))
        for w in words:
            if not (b["t"] - .05 <= w["s"] < b["until"]):
                continue
            k = re.sub(r"\W", "", w["w"]).lower()
            if k in PROP_WORDS and not (PROP_WORDS[k] & shown):
                out.append(f"beat {i} says '{k}' at {w['s']:.1f} s but shows no {'/'.join(sorted(PROP_WORDS[k]))} - show the thing that is named")
    return out


FURNITURE = {"home": {"window": (40, 390, 440, 830), "picture": (700, 400, 950, 580), "sofa": (520, -250, 1060, 0)},
             "office": {"window": (80, 360, 420, 790), "clock": (960, 700, 1060, 800), "desk": (600, -580, 1120, 0)},
             "street": {"lamp": (890, -700, 1010, 0)},
             "shop": {"shelves": (560, 560, 1060, 1180), "sign": (100, 490, 360, 630)}}


def clear_furniture(b, i):
    """set furniture that would cross a figure's head or body is left out of that beat ("hide"); y < 1 = relative to the ground"""
    zones = FURNITURE.get(b.get("set"), {})
    G = b["ground"] if b.get("ground") not in (None, False) else 1400
    hide = set(b.get("hide", []))
    for p in b["items"]:
        if p["type"] != "fig" or p.get("_crowd"):
            continue
        xs = [p["x"]] + [a["to"] if isinstance(a.get("to"), (int, float)) else a["to"][0] for a in p.get("acts", []) if a.get("to") is not None]
        sits = any(a.get("act") in ("sit", "lie") for a in p.get("acts", []))
        fb = (min(xs) - .22 * p["h"], p["y"] - 1.05 * p["h"], max(xs) + .22 * p["h"], p["y"])
        for n, z in zones.items():
            if n in hide or (n == "sofa" and sits):
                continue
            zz = (z[0], z[1] + G if z[1] <= 0 else z[1], z[2], z[3] + G if z[3] <= 0 else z[3])
            if fb[0] < zz[2] + 10 and fb[2] > zz[0] - 10 and fb[1] < zz[3] + 10 and fb[3] > zz[1] - 10:
                hide.add(n)
                print(f"[stickman] beat {i}: the {b['set']} {n} would cross figure '{p.get('id')}' - left out of this beat")
    if hide:
        b["hide"] = sorted(hide)
