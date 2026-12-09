# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""doc3d - cinematic 3D documentary style (16:9): calm narration over miniature dioramas, map tables with routes that draw,
hero objects in a soft void, faceless mannequin figures in hard light, slow camera moves, depth of field, volumetric light and
dust, a film grade and clean lower-third text. A member's script + voice-over (words.json) drive every cut and every label.

  python -m studio.doc3d new <slug> [--title "..."]           projects/<slug>/doc.json skeleton + script.txt
  python -m studio.doc3d voice <slug> [--voice en-GB-RyanNeural] [--rate -4%]   the free voice (edge-tts) -> voice.mp3 + words.json
  python -m studio.doc3d voice <slug> --voice clone:<id> | fish:<id> | voicebox:<id> [--language French]   the member's cloned voice
                                                              (reads the script in the request's language - job.json options.language)
  python -m studio.doc3d voice <slug> --audio <their recording>              their own voice-over (WhisperX words -> words.json)
  python -m studio.doc3d voice <slug> --estimate [--wps 2.55]  offline: ESTIMATED word times to time the edit (provisional, no audio)
  python -m studio.doc3d build <slug>                         doc.json + words.json -> projects/<slug>/hf (page, engine, assets)
  python -m studio.doc3d preview <slug> [t1,t2,...|shots]     stills (default: the middle of every shot) -> out/preview.jpg
  python -m studio.doc3d render <slug> [--workers 2] [--fps 24]   -> out/video.mp4 (voice + the ambient bed; doc.json "size" sets 1920x1080,
                                                                     "fps" 24 = the film rate documentaries use)
  python -m studio.doc3d sheet <slug> [video]                 a contact sheet of the render: every shot's middle -> out/sheet.jpg
  then the sound pass: python -m studio.sounddesign auto <slug> projects/<slug>/out/video.mp4 -> out/video_sd.mp4

doc.json (the edit, written by Claude from the script - times are seconds or "@word" / "@word#2" = when that word is spoken):
{
 "title": "...", "theme": "<look id>" (optional: a 3D Doc Studio look - "casefile", "diorama" or a reaped look in user_styles/<id>/
          theme.json; its look / 2D palette + fonts / set templates / people defaults go UNDER this file's own keys: studio/doc3d/looks.py), "voice": {"voice": "en-GB-RyanNeural", "rate": "-4%"}, "end_pad": 1.5, "size": [1920, 1080],
 "look": {"bg": ["#2a3038", "#0d0f12"], "exposure": 1.0, "drift": .012 (the breathing camera, m),
          "grade": {"sat": .88, "contrast": 1.06, "shadows": "#1d2a33", "highlights": "#ffe9cf", "split": .18, "vignette": .38,
                    "grain": .045, "ca": .0012, "lift": [0,0,0], "gamma": [1,1,1], "gain": [1,1,1], "bars": 0},
          "bloom": {"strength": .22, "radius": .55, "threshold": .82}, "ao": true | false | {"strength": 1, "radius": .6},
          "dof": {"aperture": 1.2, "maxblur": 9}, "light": {"key": "#ffe6c4", "keyInt": 2.4, "keyDir": [-6, 10, 5], "fill": ...}},
 "sets": {
   "<id>": {"type": "diorama", "size": [16, 10], "thick": 2.2, "land": [[[x, z], ...], ...] (coast polygons; none = all land),
            "water": {"level": 0, "color": "#3d5c66"}, "terrain": {"height": .5, "rough": .35, "seed": 4, "hills": [{"at": [x, z], "r": 2, "h": 1}]},
            "colors": {"grass", "grass2", "sand", "rock", "bed"}, "strata": ["#6b5642", ...], "paint": [{"poly": [[x, z]...], "color", "k"}],
            "roads": [{"path": [[x, z]...], "width": .25, "rail": false}], "items": [ITEM...], "scatter": [{"kind": "tree", "n": 40, "area": [x0, z0, x1, z1]}],
            "effects": [{"type": "explosion" | "smoke" | "fire", "at": [x, y, z], "t": "@word", ...}], "acts": [ACT...],
            "beams": [{"from": [x, y, z], "to": [x, y, z], "radius", "alpha"}], "dust": {...} | false, "dof": {"tilt": .75} (miniature band)},
   "<id>": {"type": "map", "geo": {"bounds": [lon0, lat0, lon1, lat1], "countries": ["CAN", ...] | "all", "polys": [{"ring": [[lon, lat]...], "hi": true}],
            "points": [{"id": "halifax", "at": [lon, lat]}]}, "size": [30, 20], "land", "sea", "highlight", "relief": .12,
            "routes": [{"id": "r1", "path": ["halifax", [lon, lat] or anchor ids...], "color", "width", "dash", "arc": .2}],
            "pins": [{"id", "at": "<point id>", "color", "pulse": t}], "areas": [{"id", "at": "<point id>", "circle": r (map units), "color"}], "acts": [...]},
   "<id>": {"type": "studio", "items": [...], "plinth": {"r": 1.6}, "spotFrom": [0, 9, 1], "cone": true, "bg": [...]},
   "<id>": {"type": "room", "size": [8, 6, 3.2], "window": {"at": 0, "w": 1.4, "h": 1.6, "sill": 1.0}, "items": [...]}
 },
 ITEM: {"id": "imo", "kind": "ship" | "house" | "block" | "church" | "factory" | "warehouse" | "pier" | "tree" | "lighthouse" | "crate" |
        "barrel" | "locomotive" | "wagon" | "lamp" | "fence" | "cannon" | "telegraph" | "paper" | "sign" | "flag" | "person" | "box" | "model",
        "at": [x, z] (on the terrain) | [x, y, z], "rot": deg, "scale": 1, + the kind's own keys (studio/doc3d/props.js)},
 ACT:  {"target": "<item id>", "do": "move" (path [[x, z]...]) | "show" | "hide" | "draw" (a route) | "rise" | "sink" | "spin" | "glow" | "tilt",
        "t": "@word", "until": "@word" | "dur": s, "ease": "inOut"},
 "shots": [{"t": "@word", "set": "<id>", "in": {"type": "cut" | "dissolve" | "dip" | "flash", "dur": 1.0},
            "cam": {"from": {"target": [x, y, z] | "<anchor>", "dist": 12, "elev": 25, "az": 30, "fov": 30} | {"pos": [..], "look": [..]},
                    "to": {...}, "ease": "sine", "drift": .012}, "focus": "<anchor>" | [x, y, z] | "look", "dof": {"tilt": .7} | {"aperture": 1.6}}],
 "texts": [{"t": "@word", "until": "@word", "type": "lower" (title + sub) | "title" (kicker + text) | "date" | "label" (at: anchor) |
            "chapter" (n + text) | "quote" (text + who) | "count" (value + suffix + label), ...}],
 "flashes": [{"t": "@word", "dur": .5, "amount": .85}]
}

CASE FILE look (2026-10-25: true-crime / heist / spy docs - lamp-lit night interiors, faceless people in suits, hero objects in close-up,
a 2D case-file layer; worked sample research/doc3d/samples/dbcooper_1971, every device: research/doc3d/samples/casefile_lab):
 * BRIGHTNESS (part 2, measured against the reference channels): "look": {"preset": "casefile"} = the CASE FILE look (LOOK_PRESETS
   below: 3D shots ~.20 mean luma like Blackfiles / Shortary / VZION, deep blacks kept); any look key you add goes on top. The keys:
     "exposure", "tonemap": "aces" (default) | "agx" | "neutral", "grade": {"curve": "film" (an S-curve around "pivot": .2 - lifts the
     mids, never clips shadows like the plain "contrast" did), "pivot", "contrast", "lift": [-.025 x3] (= a black point), "vignette",
     "vigEdge": [.45, 1.2] (where it starts / ends), "split" (with "film": tints keep brightness), sat, shadows, highlights, grain, ca},
     "relight": {"practical": 1 (spot / point lights x), "glow": 1.25 (emissive x), "fill": 2 (hemisphere x), "fillAdd", "moon", "env":
     1.4 (image light x), "bounce": 1 (a soft fill light under every spot's pool: albedo x intensity, the light the pool sends back up),
     "bounceMax": 12, "cam": {"int": .4} (a weak light on the camera)} (a set's own "relight" goes on top; "relight": false = none),
     "meter": {"key": .042, "strength": .5, "min": .85, "max": 2} = every shot's exposure set once from its middle frame (dark shots come
     up more than bright ones; strength < 1 keeps a night a night); a shot's "expose": 1.2 multiplies it ("meter": false on the shot =
     only "expose"). "nanGuard": false = no NaN / Inf clean-up before depth of field + bloom (one broken vertex no longer paints a box).
 * REFLECTIONS: a set's "mirror": true | {"strength", "f0", "blur", "distort", "puddles": 0..1, "puddleScale", "stretch" (wet streaks),
   "res": .5, "merge": .2 (floors closer than this share one mirror), "planes": [y, ...] (only those heights reflect: a road strip at
   .03 m, not the verge beside it), "passes": 2 (blur passes; more = a smoother wet streak), "spread", "wetDark", "blurMax"} = its floor /
   street ground / sidewalks reflect for real (a planar mirror: off-screen lamps too; Fresnel, the floor's roughness = blur, its normal
   map = ripples, puddles = wet / dry patches); kinds: street (wet asphalt: strength .85, blur 1.6, puddles .7, stretch 8), floor
   (polished: 2.2; marble 2.6), desk (1.6). It works on "street" sets and the realistic rooms (a "room" with interior keys, below) - not
   on studios, cabins or the old sunlit room (the build warns). An item's "mirror": true | {"strength"} = a desk / table / counter top
   reflects (any set). A shot's "mirror": false skips it. Cost: +10-25 % GPU time per frame (~5 % of the wall time: the screenshots
   dominate). look "mirror" = every set.
 * RENDER COST: a CASE FILE doc (realistic people, mirrors, pines) needs ~1.8 GB of video memory per worker: on a 4 GB GPU keep
   render --workers 2 (D.B. Cooper: 3.2 GB peak with 2 workers, ~5.5 min for 75 s on an RTX 3050).
 * a shot can use "set": "black" (nothing 3D: a full-screen graphic below). Light cones, dust, rain and fire now render (layer 1).
 * "room" + any of these keys = the realistic interior (studio/doc3d/interior.js); without them the old sunlit room is unchanged:
     "floor" / "wall" / "ceiling": "#hex" | "<Poly Haven texture id>" | {"tex", "size": metres per tile, "color": tint, "rough", "normal"},
     "walls": ["back", "left", "right", "front"], "wainscot": {"h": 1.0, "tex"}, "night": true, "haze": .03, "fill": .05, "env": .16,
     "windows": [{"wall": "back", "at": 1.9, "w": 1.3, "h": 1.5, "sill": 1.0, "blinds": .45, "glowInt": .5, "city": true}] (night panes),
     "doors": [{"wall", "at", "w", "h"}], "moon": {"int", "color", "dir"} (cold light through the windows),
     "lamps": [{"kind": "pendant", "at": [x, z], "drop": .9, "int": 14, "cone": .1, "bounce": .5} | {"kind": "spot", "at": [x, y, z], "to": [x, y, z], "angle"}]
   "shape": "cabin" = a real narrow-body airliner cabin at night (studio/doc3d/cabin.js: curved sidewall panels with deep window
     reveals + shades, reading-light strip, closed bins, cove-lit ceiling, aisle runner, 1970s triple seats with head-rest covers, trays
     and pockets): "rows": {"n", "from", "pitch", "color", "cover", "skip": [i], "fabric" (seat cloth: texture / colour, default Poly
     Haven poly_wool_herringbone), "coverTex" (default rough_linen), "shell", "arm", "pocket", "recline"}, "lamps": [{"at": [x, z]}]
     (reading lights), "aft": {"open": true, "stairs": deg} = the rear door + airstair (item "stairs": act "rotate"), the upswept tail
     cone + hull for exterior shots ("hull": false / "tail": false), "cabinLight", "coveGlow", "windowGlow", "shades": 0..1 (share drawn),
     "bins": "closed" | false, "panel" (sidewall colour), "carpet" (aisle runner colours), "bulkhead": {"curtain": true}, "aisle".
     "style": "tube" = the first (cylinder) cabin.
 * "street" = a night exterior: "ground" (texture) | false (in the air: no ground), "wet": .42 (roughness), "groundTint", "fog",
   "fogColor", "sky": [top, bottom], "rain": {"n", "area": [x0, y0, z0, x1, y1, z1], "alpha", "speed", "wind"} (brighter near lamps),
   "moon", "fill", "sidewalks": [{"z" | "x", "w", "h", "from", "to", "tex", "cast", "wet" (roughness), "color" (tint), "size", "normal"}]
   (a 3 cm "sidewalk" along x = a road strip: "tex": "asphalt_02", a dark "color", "wet": .3 + mirror "planes": [.03] = a wet road),
   "buildings": [{"at": [x, z], "rot", "w", "h", "d", "tex", "tint", "stone", "size", "ground": "terminal" | "glass" | "door" | "shops" |
   "none", "sign": "TEXT" | {...}, "floors", "bays", "lit": .3, "columns": 6, "colH", "inscription": "TEXT"}] = facades WITH DEPTH
   (studio/doc3d/facades.js: a wall slab with the window openings cut through it, frames, sills, heads, lit rooms behind the glass that
   shift with the camera (parallax), string courses, cornice, parapet, roof units). "style": "brick" (storefronts: lit display windows,
   awnings, generic sign boards - "storefronts": [{"text": "DINER", "lit": 1.2}], "awning", "arches") | "modern" (1960s terminal: fins,
   ribbon windows, a lit glass hall with counters + seats, canopy downlights, roof letters; "fins", "hallDepth") | "classical" (ashlar
   stone, fluted columns, entablature, pediment, bronze doors, uplights) | "flat" (the first painted box); default by the keys ("columns"
   = classical, "ground": terminal / glass = modern, else brick); also "reveal" (window depth, m), "cornice", "roofUnits",
   "interiors": false, "winW", "winH", "litColor", "litInt", "upInt": 45 (classical: the uplights on the columns), "hallDepth": 9
   (modern: the lit hall behind the glass - put people in it: "at": [x, .26, z] behind the glass line). "scatter" (e.g. pines).
 * new item kinds (studio/doc3d/kit.js): banker (green banker's lamp + its light), pendant, streetlamp, floodlight, spot (a bare light
   "at" -> "to"), desk, counter (+ "sign"), table, seats, ph ({"kind": "ph", "id": "<Poly Haven model id>", "h": height}), box (+ "tex",
   "rough", "metal"), docs (+ "folder": {"label", "sub", "stamp"}), contract (paper + red wax seal), chips (poker chip stacks),
   badge (ID card on a lanyard: "org", "name", "number"), phone (rotary; "offhook"), handcuffs, cash (studio/doc3d/money.js: stacks of
   single invented notes, never a real banknote design: grey-green paper, dense engraved line fields, a dark hatched oval (abstract, never
   a portrait): "rows", "cols", "layers", "loose", "pile", "notes" (curled single notes), "aged": 0..1 (stained bills found years later),
   "value", "word", "series" ("SERIES 1969"), "band", "bandColor", "seed"), briefcase ("open": deg, "content": "bomb" |
   "cash" | "papers"), moneybag (money.js: a canvas bank bag - Poly Haven "rough_linen" weave dyed "color" (default #958c6c), pleats,
   a twisted fibre cord + knot, a stencilled generic mark "text": "BANK" | ["BANK", "No. 4"] | false, "sub", "cord", "size", "seed", "full":
   false = no notes at its mouth, "peek", "tex", "pleats": 11, "lean": .018 (the crown's tilt)), tie (rigid: lay it fully on a surface),
   note (handwritten), ticket ("name", "fields"), filebox, seal (a GENERIC emblem,
   never a real agency's), heightchart (lineup wall),
   pine (studio/doc3d/trees.js: a Pacific-Northwest conifer from needle cards drawn in code + Poly Haven "pine_bark": "h", "style":
   "fir" | "pine" | "cone" (the first faceted cones), "color", "bark", "seed"),
   airliner (studio/doc3d/airliner.js: a GENERIC rear-engined 1960s tri-jet at real size, no livery / logo / registration: "gear":
   true | false (in flight), "stairs": 0..1 (the ventral aft airstair: 0 closed, 1 down), "stairAngle": 40, "lit": .8 (cabin windows),
   "colors": {"top", "belly", "stripe", "wing", "tail", "engines"}, "beacon", "doorLight"; nose = -z, origin on the ground under the
   wing; its part "<id>.stairs" takes acts ({"target": "jet.stairs", "do": "rotate", "axis": "x", "from": 0, "to": 34}), anchors
   "<id>.door" / ".stairsFoot" / ".nose" / ".tail" for cameras / focus),
   car (studio/doc3d/cars.js: a GENERIC 1960s-70s full-size sedan, no make / badge: "style": "sedan" | "wagon" | "taxi", "color",
   "roof": "vinyl", "whitewalls" (a narrow band on a black tyre), "lights": true (headlamps = real spot lights + cones, tail lamps lit),
   "lightInt", "brake", "plate" (generic text), tinted see-through glass over a dark interior (dash, wheel, bench seats: "glass",
   "glassOpacity": .55, "interior"), a taxi's lit roof sign "sign": "TAXI" (never a company name); front = -z).
   Any item with "parts" / "anchors" (airliner): acts target "<id>.<part>", cameras use "<id>.<anchor>".
   Any item: "on": "<item id>" = stands on that item's top, "at" [dx, dz] in its frame; "tilt" / "roll" degrees.
 * "person" + "outfit": "suit" | "coat" | "shirt" | "skirt" | "casual" (+ "sex": "male" | "female"; "dress" = skirt, "blouse" = a woman's
   shirt) = a REALISTIC FACELESS person (2026-10-25): a MakeHuman CC0 body with real modelled clothes (suit + tie, overcoat, shirt,
   skirt suit, trouser suit, sweater), real hair and shoes, believable proportions, real hands and a smooth blank face (studio/doc3d/
   people.py builds them offline; library/3d/people/<look>.glb are in git and copied into hf/assets/people). "look": "<id>" picks one:
   suit_m, suit2_m (navy suit, red tie), coat_m, shirt_m, casual_m, skirt_f (hair pulled back), suit_f, shirt_f, coat_f, casual_f (python -m
   studio.doc3d.people list). "colors": {"jacket", "pants" (trousers or the skirt), "shirt", "tie"} recolour those garment regions
   keeping the cloth's own folds and weave; "tie": false = no tie (shirt-coloured), "tie": true on a look without one (shirt) = a tie
   drawn down the shirt; "skin": light | medium | tan | dark | "#hex" (or colors.skin); "hair": "#hex" (tints the real hair) | false
   (hidden); "h": height in m (default the body's own: 1.75 / 1.60). "pose" takes the 86 UAL 1 + 2 animations (Sitting_Talking_Loop,
   Idle_TalkingPhone_Loop, Walk_Formal_Loop ...), "poseAt", "anim": speed = it moves over time (walk with a "move" act), "point":
   [x, y, z] = right arm points there. Standing idles (Idle_*) get straight legs, feet "stance": .24 m apart, toes a little out
   ("stance": false = the clip's wide stance); a "...Phone..." pose holds a 1970s handset at the ear, the hand off the hair
   ("phone": false = no handset; "handset": false = the hand at the ear without one; "phoneAt": {"hand": [.05, -.1, .02]} = the wrist
   offset from the ear, m). HANDS: the clips' fingers splay on this body, so the fingers take a pose of their own: "hands": "relaxed"
   (default) | "open" | "grip" | "fist" | "point" | false (the clip's own) | {"l": ..., "r": ...}; a "point" person's right hand points
   with the index finger (the hand turns in line with the arm), the phone hand grips the handset. "lookAt": [x, y, z] (world) = the
   head turns to face that point (spread over the upper spine, neck and head; at most ~60 degrees). "arms": 7 = degrees the upper arms
   come in on standing idles (the UAL idles hold them out; 0 = the clip's). Skin: a subsurface-like wrapped diffuse ("sss": [.32, .17, .1]
   = how far red / green / blue light wraps round the terminator); hair: the strand texture as coverage (4x MSAA), a dim anisotropic
   sheen in the hair's colour, "hairShells": 2 (thin strand shells over it, 0 = none); cloth: a wool / cotton sheen ("sheen": .45);
   "flat": {"shirt": .85} = a region's print / stripes mostly flattened (shirt_m does this by default); "colors": {"shoes": "#hex"}
   recolours the shoes (shirt_m: dark brown by default). doc.json "people": "mannequin" (or a person's "rig": "mannequin") = the earlier look: the CC0
   mannequin with clothes painted per pixel (its extra keys: colors.shoes / colors.hair / colors.skin, "cloth"); a person without an
   outfit / look is the plain mannequin as before (dioramas, Halifax). A dressed person that falls back to the mannequin (unknown look,
   missing .glb, "rig": "mannequin") without "h" stands 1.75 m (1.6 m a woman), never the 30 cm diorama figure. Never a real person's
   likeness.
 * ROUND 2 (2026-10-25, measured against Shortary / VZION frames) - people, cars, sets:
   - HAIR: real strand-card hair grown in code (studio/doc3d/hair.py: ~2-3 thousand thin cards, our own strand texture with ragged
     tapered tips, combed by a direction field, lying on the head with volume, a soft hairline: short sparse fading cards + the scalp
     painted in the hair's colour just past them). Cuts: "side" (1970s side part, suit_m), "side_r" (coat_m), "seventies" (longer, over
     the ears, suit2_m / casual_m), "crop" (short textured, shirt_m), "bob" (swept off the face, ends curled under: shirt_f, coat_f),
     "bun" (pulled back into a low bun: skirt_f, suit_f), "long" (casual_f). A person's "hair": "#hex" tints it; "hairGain": 1.6 = how
     far dark hair is lifted off black. (people.py LOOKS "hair": "<cut>" | {"style": "<cut>", ...keys}; an old MakeHuman hair name
     still builds the shell hair.)
   - FACES: the blank face is smoothed with the jaw / chin / under-chin band (no crease in a close-up; people.py face keys "taubin",
     "mu", "chinCut", "nsmooth"); skin gets a tiling pore / fine-crease normal map drawn here ("pores": .16 on a person, 0 = off).
   - BODIES: slimmer, longer-legged adults at a normal stature (1.78 m men / 1.65 m women; people.py BODY macros + "stature"); a
     sweater stands off the trousers ("inflate"); the overcoat skirt has a lapped front edge and a wide wool (no seam repeats); white
     shirts / blouses are never paper-white (albedo compressed over .7: no glowing collars).
   - ACTING (studio/doc3d/acting.js, on top of the 86 UAL clips): every realistic person breathes, sways and moves the head a little
     ("idle": false = a statue); "talk": {"t": "@word", "until": "@word", "hand": "r" | "l" | "both", "energy": 1} = talking hands on the
     voice (the build writes "_beats" = the stressed words' starts and "_rest" = pauses > .9 s from words.json: the hands beat, open on
     some words, the other hand joins now and then, the head nods; they drop in the pauses); "gestures": [{"t", "until" | "dur", "do":
     "open" | "present" | "count" (+ "n": the fingers count 1..n) | "shrug" | "stop" | "chest" | "explain" | "nod" | "shake", "hand": "r" |
     "l" | "both"}]; "hold": "briefcase" | "folder" | "papers" | "cup" | {"kind", "hand", "label", ...} = a prop in the hand (a briefcase
     hangs from the gripping hand - walking people carry it; a folder held against the chest; papers held up to read); "flutter": 0..1
     = an overcoat's skirt moves in the wind; hand poses "one" .. "five" (counting) join relaxed / open / grip / fist / point.
   - STAIRS: act {"target": "<person>", "do": "stairs", "on": "<id>.stairs" (a part with treads: the airliner's airstair), "from": [x,
     y, z] (the door sill), "first": 0, "last": 5, "t", "until", "lift": .07, "gauge": .2} = he steps DOWN one tread at a time (the
     stance foot planted, the other swung onto the next tread, the body dropping per step, legs reached onto the treads) instead of
     gliding; the treads are read live, so a stair still swinging down works. Use a walking pose ("Walk_Formal_Loop") for the arms.
   - CARS (cars.js): lathed tyres with a shoulder + tread, domed ribbed hubcaps with lug nuts, drums behind, arch liners (no black bar
     across the wheel), panel lines in the paint (hood, trunk, fender seams), a chrome drip rail, a door mirror, an aerial, a plain
     hood fin (no brand), amber parking lamps, red side markers, a headliner seen through glass that shows from both sides.
   - CLUTTER (studio/doc3d/clutter.js + clutter.py): a room's "clutter": {"type": "office" | "lobby" | "counter" | "interrogation",
     "density": .7, "seed", "walls", "keep": [[x0, z0, x1, z1]], "decor", "tops", "floor", "posters", "signs": ["TEXT" | {"text",
     "wall", "at", "y", "arrow", "w"}], "board", "rows", "boardAt", "month"} = bookcases of binders, steel filing cabinets, archive
     boxes, a coat rack (coat + hat), potted plants (Poly Haven CC0 potted_plant_02 / _04) along the walls; framed prints (travel /
     map / chart / notice / safety, generic text), a cork board, a calendar, one clock, lit wall signs; on every desk / table / counter:
     papers, folder stacks, in-out trays, cups / mugs, pen cups, a typewriter, a desk plant (hero objects keep a clear berth); bins,
     suitcases, rope stanchions on the floor; "counter" adds a flip departures board. Placed by the build (it prints how many); never
     across windows / doors / people. The kinds also work by hand: cup, papers, folders, tray, pencup, typewriter, bookcase, cabinet,
     coatrack, bin, poster, wallsign, corkboard, boxes, board, suitcase, clock, calendar, stanchion.
 * ROUND 3 (2026-10-26, after the round-2 review):
   - "show" / "hide" FADE every object now (a person, a car, a prop - not only beams / areas): over "dur" its materials go transparent
     (they used to stay solid for the whole "dur", then vanish in one frame - Cooper "popped" off the airstair).
   - act "jump": {"target": "<person>", "do": "jump", "t": "@jumped", "v": [up, forward] m/s (1.8, 3.0), "wind": [x, y, z] m/s2 (default
     2 the way he leaps), "g": 9.8, "crouch": .14 s, "tumble": 70 deg/s} = he LEAVES: a crouch, a spring, arms out, legs trailing,
     gravity takes him out of frame (put it after a "stairs" act: it starts where the stairs left him; end with a short "hide" for
     whatever is left in frame). The airstair beat: the stair finishes swinging down BEFORE his first step (sample: stairs rotate
     "@lowered-1.2" .. "@lowered+0.05", steps "@lowered+0.15" .. "@jumped-0.15" over 3 treads, jump "@jumped").
   - HAIR seen from behind / over the shoulder: no more glowing squares at the nape / ears (real tangents + a clamped hair light);
     look "nanGuard": {"max": 1000} caps any runaway pixel before DOF + bloom (was 6e4). Men's cuts stop above the ears and at the nape
     (no strands over the ear), "side" is less slick (sweeps across, more lift), new cut "fringe" (casual_m: combed forward).
   - FACES / NECKS: the chin is a rounded mannequin chin (no shelf, no crease under it); the neck grows out to the collar (no dark gap);
     softer suit shoulders (people.py "pads": .55); the overcoat starts at the waist under a belt, hangs straighter, is cut below the
     knee and has a back vent (people.py coat keys "vent", "ventW", "belt", "beltColor"); skin has no red rim at a backlit silhouette;
     the scalp under the hair is matte (no glint through a parting); cloth shades smoothly across its UV seams (no hard panels).
   - HANDS: talking / gesture hands ease over ~.5 s (no 1-2 frame flips; the wrist limit is soft), the fingers open with the palm,
     talkers rest in a soft curled pose (hand pose "curled"); counting eases from one finger to the next.
   - CARS: deeper rounded body edges, painted wheel-arch lips, chrome door handles + key locks, a rocker strip, both mirrors, domed
     headlamp lenses, chrome tail-lamp bezels with ribs, reversing lamps.
   - CLUTTER: filing cabinets differ (2-4 drawers, steel colours, an open drawer of files, boxes / papers / a lamp on top), hero objects
     ashtray (with butts), desklamp ("on": true = lit), rings (coffee rings on a table) - one hero per room on its first table; the
     counter front has ticket positions (inset panels, brass numbers, a foot rail; "stations": false = the plain front); handcuffs are
     real steel cuffs (flat bands, toothed jaws, lock + keyhole, chain).
   - DAYLIGHT (a sunlit reaped look): a room's "sun": {"int": 3.2, "color", "dir", "shafts": .06, "shaftLen", "softness"} = a warm sun
     through the windows (hard frame / blind shadows on the floor) + light shafts; its windows show a daylight pane (window keys:
     "day": true, "top" / "bottom" (sky colours), "sunAt", "trees": false, "roofs": false, "glowInt"; night panes keep "city", "top",
     "bottom", "glow", "glowInt", "blinds"); a street's "sun": {"int", "color", "dir"} replaces the moon (a low golden-hour key with
     shadows; with "wet": .85 = dry, a warm "sky" + "fog").
 * acts: {"do": "rotate", "axis": "x", "from": deg, "to": deg} (doors, stairs, lids).
 * texts (the 2D CASE FILE layer, studio/doc3d/casefile.py - its docstring lists every key): "stamp" (date / place, bottom-left),
   "pill" (green / red / amber / white tag over anything, "count" counts up; a pill / stamp "anim": "type" = its box, then its text
   types in letter by letter, no pop; a look's casefile "pill_anim" / "stamp_anim" for every tag), "board" (dark green case board: nodes + dashed links with a
   travelling icon + pills + notes + list), "timeline" (icons, dates, progress), "clipping" (an INVENTED newspaper: [[highlighter]],
   ((red circle)) on "marks" times), "corkboard" (photos = "snap" stills of the video's own sets, sticky notes, index cards, red string),
   "terminal" (green text typing out, windowed or full screen). Full-screen ones push in slowly ("push", "pan") with grain + vignette.
 * 3D Doc Studio (BETA, 2026-10-25): "theme" (above) + a set {"like": "<template of the look>", ...its own keys, "add": [items]};
   items from studio/doc3d/extras.js (loaded before engine.js, registered into the kit): monitor ("style": crt | flat | laptop, "screen":
   {"mode": text | graph | folders | blank | off, "lines", "fg", "bg", "title"}, "light" = the glow it throws on a face), rack (server
   rack with LEDs), videowall (rows x cols of screens on a wall), keyboard, cctvcam (a wall camera), piece (a toy token for sand-table
   maps: "shape": jet | prop | car | tank | marker | chute, "color", "len"; nose = +z), trail (a flat line on the ground that draws
   itself with act "draw": "points": [[x, z], ...], "closed", "color", "width", "lift"); texts "cctv" (a security-camera
   frame over the shot: corners, REC, "cam", "date", a running "clock") - casefile.py. A cloned voice: voice --voice clone:<id> |
   fish:<id> | voicebox:<id> (studio.voices, pauses kept up to .9 s).
 * assets: Poly Haven CC0 textures + models named in doc.json are downloaded once per PC (studio/doc3d/assets.py, library/3d/textures,
   library/3d/models) and copied into hf/assets; library/3d/CREDITS lists every id the CASE FILE kit uses. The build prints
   "Textures & models: Poly Haven (polyhaven.com, CC0)"; a download that fails says which id and why (no internet / a wrong id), and an
   interrupted one is fetched again next time (a set is complete only once its licence.txt is written).
Every pixel is drawn in code (props, terrain, maps from Natural Earth / the script's own coordinates) or comes from Poly Haven (CC0); the
mannequin is Quaternius CC0 (library/3d/human); the realistic people are built from MakeHuman / MPFB2 CC0 data (library/3d/people,
licence.txt there); fonts are OFL (library/fonts). Render: studio/threed/capture.js at 1920x1080
(CAPTURE_W / CAPTURE_H), three.js from node_modules (no CDN), THREED_ANGLE=swiftshader on a machine without a GPU.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import hashlib, html as _html, json, math, os, re, shutil, subprocess, sys, time
from studio.doc3d import casefile as CF, assets as AS, looks as LK

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
PROJ = os.path.join(ROOT, "projects")
FONTS = os.path.join(ROOT, "library", "fonts")
GEO = os.path.join(ROOT, "library", "maps", "geo", "countries50m.geojson")
THREE_NM = os.path.join(ROOT, "node_modules", "three")
THREE_CDN = "https://cdn.jsdelivr.net/npm/three@0.170.0/"
DEFAULT_VOICE, DEFAULT_RATE = "en-GB-RyanNeural", "-4%"          # calm, low documentary narrator (the free voice)
FONT_FILES = {"Inter Tight": "InterTight-400.ttf", "Inter Tight SemiBold": "InterTight-600.ttf", "Newsreader": "Newsreader-400.ttf",
              "Newsreader Italic": "Newsreader-400i.ttf", "Special Elite": "SpecialElite.ttf", "JetBrains Mono": "JetBrainsMono.ttf",
              # the CASE FILE layer (casefile.py) + hand-written / typed props (kit.js): all SIL OFL 1.1 (library/fonts/LICENSES.md)
              "Inter Tight ExtraBold": "InterTight-800.ttf", "Caveat": "Caveat-500.ttf", "Playfair Display Black": "PlayfairDisplay-900.ttf",
              "Source Serif": "SourceSerif4-400.ttf", "Libre Caslon": "LibreCaslonDisplay-400.ttf"}


def P(slug, *a):
    return os.path.join(PROJ, slug, *a)


def _j(p, d=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return d


def _w(p, o):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    json.dump(o, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    os.replace(tmp, p)


# ------------------------------------------------------------------ words -> times
def _key(w):
    return re.sub(r"[^\w']", "", (w or "").lower()).strip("'")


def resolve(v, words, ctx=""):
    """a number, or "@word" / "@word#2" (the 2nd time it is spoken) / "@word+0.4" (an offset) -> seconds"""
    if v is None or isinstance(v, (int, float)):
        return v
    s = str(v)
    if not s.startswith("@"):
        try:
            return float(s)
        except ValueError:
            raise SystemExit(f"{ctx}: not a time: {v!r} (a number or \"@word\")")
    m = re.match(r"@(.+?)(?:#(\d+))?([+\-]\d[\d.]*)?$", s)        # "@Mont-Blanc-0.4" = the word "Mont-Blanc", 0.4 s before
    if not m:
        raise SystemExit(f"{ctx}: not a word time: {v!r} (\"@word\", \"@word#2\", \"@word+0.5\")")
    w, n, off = _key(m.group(1)), int(m.group(2) or 1), float(m.group(3) or 0)
    hits = [x for x in words if _key(x["w"]) == w]
    if len(hits) < n:
        raise SystemExit(f"{ctx}: the word \"{m.group(1)}\" is not spoken {'that often' if hits else 'in the voice-over'} ({v})")
    return round(hits[n - 1]["s"] + off, 3)


def _walk_times(o, words, path=""):
    """every "t" / "until" / "from" (in acts, effects, texts, shots, pins...) resolved in place"""
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k in ("t", "until") or (k == "pulse" and isinstance(v, str)):
                o[k] = resolve(v, words, f"{path}.{k}")
            else:
                _walk_times(v, words, f"{path}.{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            _walk_times(v, words, f"{path}[{i}]")


def _talk_beats(d, words):
    """a person's "talk": {"t", "until"} -> "_beats" (the starts of the longer / stressed words, >= .32 s apart) + "_rest" (pauses
    over .9 s, where the hands drop) from words.json - acting.js moves the hands on them"""
    for st in (d.get("sets") or {}).values():
        for it in st.get("items") or []:
            tk = it.get("talk")
            if it.get("kind") != "person" or not tk:
                continue
            if tk is True:
                tk = it["talk"] = {}
            t0 = tk.get("t", 0) or 0; t1 = tk.get("until", 1e9) or 1e9
            ws = [w for w in words if t0 - .05 <= w["s"] <= t1]
            beats, last = [], -9
            for w in ws:
                key = _key(w.get("w"))
                if (len(key) >= 4 or key.isdigit()) and w["s"] - last >= .32:
                    beats.append(round(w["s"], 3)); last = w["s"]
            tk["_beats"] = beats
            tk["_rest"] = [[round(a["e"], 3), round(b["s"], 3)] for a, b in zip(ws, ws[1:]) if b["s"] - a["e"] > .9]


# ------------------------------------------------------------------ maps: Natural Earth / the script's own polygons -> table units
def _proj(bounds, size):
    lon0, lat0, lon1, lat1 = bounds
    latc = math.radians((lat0 + lat1) / 2)
    gw, gh = (lon1 - lon0) * math.cos(latc), (lat1 - lat0)
    k = min(size[0] / gw, size[1] / gh)
    cx, cy = (lon0 + lon1) / 2, (lat0 + lat1) / 2
    return lambda lon, lat: [round((lon - cx) * math.cos(latc) * k, 4), round(-(lat - cy) * k, 4)]


def _clip_ring(ring, b, pad=.3):
    lo0, la0, lo1, la1 = b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad
    return [[min(max(x, lo0), lo1), min(max(y, la0), la1)] for x, y in ring]


def geo_for(spec):
    g = spec.get("geo") or {}
    b = g.get("bounds") or [-10, -10, 10, 10]
    size = spec.get("size") or [30, 20]
    pr = (lambda x, z: [x, z]) if g.get("local") else _proj(b, size)       # "local": the shapes are in table units already (a diorama's own)
    land, lines, pts = [], [], []
    want = g.get("countries")
    if want:
        fc = _j(GEO, {}) or {}
        for f in fc.get("features") or []:
            pr_ = f.get("properties") or {}
            iso = pr_.get("ADM0_A3") or pr_.get("ISO_A3") or pr_.get("iso_a3")
            if want != "all" and iso not in want:
                continue
            gm = f.get("geometry") or {}
            polys = gm.get("coordinates") if gm.get("type") == "MultiPolygon" else [gm.get("coordinates") or []]
            for poly in polys:
                if not poly:
                    continue
                outer = poly[0]
                if not any(b[0] - 2 <= x <= b[2] + 2 and b[1] - 2 <= y <= b[3] + 2 for x, y in outer):
                    continue
                ring = [pr(x, y) for x, y in _clip_ring(outer, b)]
                if len(ring) >= 4:
                    land.append({"ring": ring, "holes": [[pr(x, y) for x, y in _clip_ring(h, b)] for h in poly[1:]], "hi": iso in (g.get("highlight") or [])})
                    lines.append(ring)
    for poly in g.get("polys") or []:                                # the script's own coast / land shapes in lon / lat
        ring = [pr(x, y) for x, y in poly["ring"]]
        land.append({"ring": ring, "holes": [[pr(x, y) for x, y in h] for h in poly.get("holes") or []], "hi": bool(poly.get("hi"))})
        lines.append(ring + [ring[0]])
    for p in g.get("points") or []:
        x, z = pr(*p["at"]); pts.append({"id": p["id"], "x": x, "z": z})
    # routes / pins / areas written in lon / lat -> table units (anchor ids stay ids)
    conv = lambda q: q if isinstance(q, str) else pr(q[0], q[1])
    for r in spec.get("routes") or []:
        r["path"] = [conv(q) for q in r["path"]]
    for p in spec.get("pins") or []:
        p["at"] = conv(p["at"])
    for a in spec.get("areas") or []:
        if a.get("at") is not None:
            a["at"] = conv(a["at"])
        if a.get("km"):                                               # a radius in km -> table units
            latc = math.radians((b[1] + b[3]) / 2); k = min(size[0] / ((b[2] - b[0]) * math.cos(latc)), size[1] / (b[3] - b[1]))
            a["circle"] = round(a["km"] / 111.32 * k, 4)
    return {"land": land, "lines": lines, "points": pts, "size": size}


# ------------------------------------------------------------------ text overlays (crisp HTML over the 3D)
def text_html(x, W=1920, H=1080):
    cf = CF.html(x, W, H)                                             # the CASE FILE graphic layer (casefile.py)
    if cf is not None:
        return cf
    e = lambda s: _html.escape(str(s or ""))
    ty = x.get("type", "lower")
    if ty == "lower":
        return (f'<div class="k">{e(x.get("kicker"))}</div>' if x.get("kicker") else "") + f'<div class="rule"></div><div class="h">{e(x.get("title"))}</div>' + \
               (f'<div class="s">{e(x.get("sub"))}</div>' if x.get("sub") else "")
    if ty == "title":
        return (f'<div class="k">{e(x.get("kicker"))}</div>' if x.get("kicker") else "") + f'<div class="h">{e(x.get("text"))}</div>' + \
               (f'<div class="s">{e(x.get("sub"))}</div>' if x.get("sub") else "")
    if ty == "chapter":
        return f'<div class="n">{e(x.get("n"))}</div><div class="rule"></div><div class="h">{e(x.get("text"))}</div>'
    if ty == "date":
        return f'<span class="dot"></span>{e(x.get("text"))}'
    if ty == "label":
        return f'<span class="pin"></span><span class="lead"></span><span class="lt">{e(x.get("text"))}</span>' + (f'<span class="ls">{e(x.get("sub"))}</span>' if x.get("sub") else "")
    if ty == "quote":
        return f'<div class="q">&ldquo;{e(x.get("text"))}&rdquo;</div>' + (f'<div class="s">{e(x.get("who"))}</div>' if x.get("who") else "")
    if ty == "count":
        return (f'<div class="h"><span data-count="{float(x.get("value") or 0)}" data-suffix="{e(x.get("suffix"))}">0</span></div>'
                f'<div class="rule"></div><div class="s">{e(x.get("label"))}</div>')
    return e(x.get("text"))


CSS = """
html,body{margin:0;width:%(w)dpx;height:%(h)dpx;overflow:hidden;background:#000}
#stage,#overlay{position:absolute;inset:0;width:%(w)dpx;height:%(h)dpx} #overlay{pointer-events:none}
canvas{display:block}
.tx{position:absolute;opacity:0;color:#f3efe6;font-family:'Inter Tight',sans-serif;text-shadow:0 2px 18px rgba(0,0,0,.45);will-change:transform,opacity}
.tx .rule{height:2px;background:linear-gradient(90deg,#e9c27a,rgba(233,194,122,0));transform-origin:0 50%%;margin:10px 0 12px}
.tx-lower{left:%(m)dpx;bottom:%(b)dpx;max-width:900px}
.tx-lower .k{font:600 15px 'Inter Tight SemiBold';letter-spacing:.28em;text-transform:uppercase;color:#e9c27a}
.tx-lower .h{font:400 44px/1.1 'Newsreader',serif;letter-spacing:.005em}
.tx-lower .s{font:400 19px 'Inter Tight';letter-spacing:.12em;text-transform:uppercase;color:#cfc8ba;margin-top:8px}
.tx-title{left:0;right:0;top:0;bottom:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.tx-title .k{font:600 16px 'Inter Tight SemiBold';letter-spacing:.42em;text-transform:uppercase;color:#e9c27a;margin-bottom:18px}
.tx-title .h{font:400 92px/1.02 'Newsreader',serif;max-width:1400px}
.tx-title .s{font:400 22px 'Inter Tight';letter-spacing:.2em;text-transform:uppercase;color:#cfc8ba;margin-top:22px}
.tx-chapter{left:%(m)dpx;top:50%%;margin-top:-80px}
.tx-chapter .n{font:600 16px 'Inter Tight SemiBold';letter-spacing:.42em;text-transform:uppercase;color:#e9c27a}
.tx-chapter .rule{width:120px}
.tx-chapter .h{font:400 72px/1.05 'Newsreader',serif}
.tx-date{left:%(m)dpx;top:%(m2)dpx;font:400 18px 'JetBrains Mono',monospace;letter-spacing:.14em;text-transform:uppercase;color:#e8e1d2;display:flex;align-items:center;gap:12px}
.tx-date .dot{width:8px;height:8px;border-radius:50%%;background:#e05a47;box-shadow:0 0 12px #e05a47}
.tx-label{left:0;top:0;display:flex;align-items:center;gap:0;white-space:nowrap}
.tx-label .pin{width:10px;height:10px;border-radius:50%%;background:#f3efe6;box-shadow:0 0 0 4px rgba(243,239,230,.18);margin-left:-5px;margin-top:-5px;position:absolute;left:0;top:0}
.tx-label .lead{position:absolute;left:4px;top:-1px;width:56px;height:1px;background:rgba(243,239,230,.8)}
.tx-label .lt{position:absolute;left:68px;top:-14px;font:600 20px 'Inter Tight SemiBold';letter-spacing:.16em;text-transform:uppercase}
.tx-label .ls{position:absolute;left:68px;top:12px;font:400 15px 'Inter Tight';letter-spacing:.1em;color:#cfc8ba;text-transform:uppercase}
.tx-label.left .lead{left:auto;right:4px} .tx-label.left .lt,.tx-label.left .ls{left:auto;right:68px;text-align:right}
.tx-quote{left:50%%;top:50%%;width:1200px;margin-left:-600px;margin-top:-90px;text-align:center}
.tx-quote .q{font:400 54px/1.2 'Newsreader Italic',serif} .tx-quote .s{font:400 18px 'Inter Tight';letter-spacing:.2em;text-transform:uppercase;color:#cfc8ba;margin-top:18px}
.tx-count{left:%(m)dpx;bottom:%(b)dpx}
.tx-count .h{font:400 110px/1 'Newsreader',serif} .tx-count .rule{width:280px} .tx-count .s{font:600 18px 'Inter Tight SemiBold';letter-spacing:.24em;text-transform:uppercase;color:#e9c27a}
"""


def _fonts_css(hf, extra=None):
    out = []
    os.makedirs(os.path.join(hf, "fonts"), exist_ok=True)
    for fam, f in {**FONT_FILES, **(extra or {})}.items():            # extra = a 3D Doc Studio look's own fonts (looks.fonts_of)
        src = os.path.join(FONTS, f)
        if os.path.exists(src):
            shutil.copy(src, os.path.join(hf, "fonts", f))
            out.append(f"@font-face{{font-family:'{fam}';src:url(fonts/{f})" + (";font-weight:100 800" if fam == "JetBrains Mono" else "") + "}")
    return "\n".join(out)


def _vendor(hf):
    """three.js from node_modules (served by the page itself: no CDN), else the CDN as before"""
    if os.path.exists(os.path.join(THREE_NM, "build", "three.module.js")):
        dst = os.path.join(hf, "vendor", "three")
        if not os.path.exists(os.path.join(dst, "three.module.js")):
            os.makedirs(dst, exist_ok=True)
            shutil.copy(os.path.join(THREE_NM, "build", "three.module.js"), dst)
            shutil.copy(os.path.join(THREE_NM, "build", "three.core.js"), dst) if os.path.exists(os.path.join(THREE_NM, "build", "three.core.js")) else None
            shutil.copytree(os.path.join(THREE_NM, "examples", "jsm"), os.path.join(dst, "addons"), dirs_exist_ok=True)
        return "./vendor/three/three.module.js", "./vendor/three/addons/"
    return THREE_CDN + "build/three.module.js", THREE_CDN + "examples/jsm/"


def _dur(p):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip())
    except Exception:
        return None


def load_doc(path):
    """doc.json, tolerant of the numbers people write in edits (.45, -.3: JSON wants 0.45); a broken file says where"""
    if not os.path.exists(path):
        raise SystemExit(f"{path} is missing - python -m studio.doc3d new <slug>")
    txt = open(path, encoding="utf-8").read()
    try:
        return json.loads(txt)
    except json.JSONDecodeError:
        fixed = re.sub(r'(?<=[:\[,\s])(-?)\.(\d)', r'\g<1>0.\2', txt)
        try:
            return json.loads(fixed)
        except json.JSONDecodeError as e:
            raise SystemExit(f"{path} is not valid JSON: {e.msg} at line {e.lineno}, column {e.colno}")


def ambient_bed(path, dur, words, stops=(), seed=7, sr=48000):
    """an original ambient bed for a calm documentary (no outside music needed): a slow minor drone + soft air, ducked under the
    narrator, a slow swell into each stop (the explosion), silence on the stop, then a darker drone fades back. -> a 16-bit wav"""
    import numpy as np, wave
    n = int(dur * sr); t = np.arange(n) / sr; R = np.random.default_rng(seed)
    lfo = lambda per, ph: .5 + .5 * np.sin(2 * np.pi * t / per + ph)
    y = np.zeros(n)
    for f, a, per in ((55.0, .5, 11.0), (82.41, .32, 13.0), (110.0, .26, 9.0), (130.81, .14, 15.0), (164.81, .07, 7.0)):
        for det in (-.15, .15):                                        # detuned pairs: a slow chorus
            ph = R.uniform(0, 6.28)
            y += a * (np.sin(2 * np.pi * (f + det) * t + ph) + .3 * np.sin(4 * np.pi * (f + det) * t + ph) + .1 * np.sin(6 * np.pi * (f + det) * t)) * (.55 + .45 * lfo(per, ph))
    air = R.standard_normal(n)                                          # air: noise low-passed at ~420 Hz (2 poles, in the frequency domain)
    fr = np.fft.rfftfreq(n, 1 / sr)
    air = np.fft.irfft(np.fft.rfft(air) / (1 + (fr / 420.0) ** 2), n)
    y = y / np.max(np.abs(y)) + .9 * air / (np.max(np.abs(air)) + 1e-9) * (.4 + .6 * lfo(17.0, 1.0))
    g = np.ones(n)
    for st in stops:                                                    # swell into it, silence on it, a darker bed comes back
        a0, a1 = max(0, int((st - 6) * sr)), int(st * sr)
        if a1 <= 0 or a0 >= n:
            continue
        g[a0:a1] *= np.linspace(1, 1.8, a1 - a0)
        b1 = min(n, int((st + 2.6) * sr)); g[a1:b1] = 0
        b2 = min(n, int((st + 7) * sr))
        if b2 > b1:
            g[b1:b2] *= np.linspace(0, .8, b2 - b1)
        if b2 < n:
            g[b2:] *= .8
    voc = np.zeros(n)                                                   # duck ~5 dB under the narrator
    for w in words:
        voc[max(0, int((w["s"] - .1) * sr)):min(n, int((w["e"] + .15) * sr))] = 1
    k = int(.3 * sr); c = np.concatenate([[0.0], np.cumsum(voc)])     # a 0.3 s moving average (running sum: a convolution this long took minutes)
    voc = (c[np.clip(np.arange(n) + k // 2, 0, n)] - c[np.clip(np.arange(n) - k // 2, 0, n)]) / k
    g *= 1 - .45 * voc
    fi, fo = int(2.5 * sr), int(3.5 * sr)
    g[:fi] *= np.linspace(0, 1, fi); g[-fo:] *= np.linspace(1, 0, fo)
    y = y * g
    y = (y / (np.max(np.abs(y)) + 1e-9) * .5 * 32767).astype("<i2")
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(y.tobytes())
    return path


# look presets: doc.json "look": {"preset": "casefile", ...} = these keys, the doc's own look keys on top (grade / bloom / relight /
# meter merge key by key). "casefile" = the CASE FILE brightness (2026-10-25, measured against Blackfiles / Shortary / VZION: 3D shots
# mean luma ~.20 with p05 ~.02, i.e. brighter mids, the noir blacks kept): ACES at exposure 1.4, the "film" S-curve around .2 instead
# of a contrast that clipped the shadows, a black point (lift -.025), a softer / wider vignette, practicals glow x1.25, fill x2,
# image light x1.4, a one-bounce fill under every spot's pool, and each shot metered once (dark shots come up more than bright ones).
LOOK_PRESETS = {
    "casefile": {"exposure": 1.4, "drift": .01, "env": .2,
                 "grade": {"curve": "film", "pivot": .2, "contrast": 1.18, "sat": .86, "shadows": "#151b20", "highlights": "#ffdcb4", "split": .22,
                           "vignette": .36, "vigEdge": [.45, 1.2], "lift": [-.025, -.025, -.025], "grain": .055, "ca": .001},
                 "bloom": {"strength": .32, "radius": .6, "threshold": .82},
                 "relight": {"glow": 1.25, "bounce": 1.0, "fill": 2, "env": 1.4},
                 "meter": {"key": .042, "strength": .5, "min": .85, "max": 2.0, "hi": .35}},
}


def _merge(a, b):
    for k, v in b.items():
        a[k] = _merge(dict(a[k]), v) if isinstance(v, dict) and isinstance(a.get(k), dict) else v
    return a


def resolve_look(look):
    """a look with "preset": the preset's keys + the doc's own on top (a dict key such as "grade" merges key by key)"""
    look = dict(look or {})
    p = look.pop("preset", None)
    if not p:
        return look
    if p not in LOOK_PRESETS:
        raise SystemExit(f"unknown look preset \"{p}\" ({', '.join(LOOK_PRESETS)})")
    return _merge(json.loads(json.dumps(LOOK_PRESETS[p])), look)


def _people(d, hf):
    """every "person" with an "outfit" (or a "look") becomes a realistic faceless person: its look (studio/doc3d/people.py LOOKS, by
    outfit + sex) is written as "_look" and library/3d/people/<look>.glb is copied into hf/assets/people/. doc.json "people":
    "mannequin" (or a person's "rig": "mannequin") keeps the CC0 mannequin with painted clothes; a person without an outfit is the
    mannequin as before (dioramas)."""
    from studio.doc3d import people as PE
    dflt, used = d.get("people") or "mh", set()
    def life_size(it):                                                # a dressed person on the mannequin keeps a real height (the
        if "h" not in it:                                             # mannequin's own default is the 30 cm diorama figure)
            it["h"] = 1.6 if (it.get("sex") == "female" or it.get("outfit") in PE.FEMALE or str(it.get("look", "")).endswith("_f")) else 1.75
        return it["h"]
    for st in (d.get("sets") or {}).values():
        its = list(st.get("items") or []) + [sc["item"] for sc in st.get("scatter") or [] if isinstance(sc.get("item"), dict)]
        for it in its:
            if it.get("kind") != "person":
                continue
            if (it.get("rig") or dflt) == "mannequin":
                if it.get("outfit") or it.get("look"):
                    life_size(it)
                continue
            lid = PE.look_for(it)
            if it.get("look") and not lid:
                print(f"[doc3d] WARNING: unknown person look \"{it['look']}\" ({', '.join(PE.LOOKS)}) - the mannequin is used, "
                      f"{life_size(it):.2f} m tall")
            if not lid:
                continue
            if not os.path.exists(PE.glb_path(lid)):
                print(f"[doc3d] WARNING: library/3d/people/{lid}.glb is missing - the mannequin is used, {life_size(it):.2f} m tall "
                      f"(python -m studio.doc3d.people build {lid})")
                continue
            it["_look"] = lid; used.add(lid)
    if used:
        os.makedirs(os.path.join(hf, "assets", "people"), exist_ok=True)
    for lid in used:
        src, dst = PE.glb_path(lid), os.path.join(hf, "assets", "people", lid + ".glb")
        if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src) or os.path.getmtime(dst) < os.path.getmtime(src):
            shutil.copy2(src, dst)
    return sorted(used)


def build(slug):
    pdir = P(slug)
    doc = load_doc(os.path.join(pdir, "doc.json"))
    words = _j(os.path.join(pdir, "words.json"), [])
    words = words.get("words", words) if isinstance(words, dict) else words
    if not words and any("@" in json.dumps(x) for x in (doc.get("shots") or [])):
        raise SystemExit(f"no words.json yet - make the voice-over first: python -m studio.doc3d voice {slug}")
    if os.path.exists(os.path.join(pdir, "words.PROVISIONAL")):
        print(f"[doc3d] WARNING: the word times are ESTIMATED (no voice-over yet) - make it before the final render: python -m studio.doc3d voice {slug}")
    hf = os.path.join(pdir, "hf"); os.makedirs(hf, exist_ok=True)
    d = json.loads(json.dumps(doc))
    d, lx = LK.apply(d)                                                # "theme": a 3D Doc Studio look under the doc's own keys
    if lx:
        print(f"[doc3d] look: {lx['id']}" + (f" (2D palette + {len(lx['fonts'])} font(s))" if lx.get("palette") or lx.get("fonts") else ""))
    d["look"] = resolve_look(d.get("look"))                            # "preset": "casefile" -> the measured CASE FILE look
    _walk_times(d, words, "doc")
    _talk_beats(d, words)                                              # "talk" people: their hands move on the stressed words
    vo = os.path.join(pdir, "voice.mp3")
    vdur = _dur(vo) if os.path.exists(vo) else None
    end = max([w["e"] for w in words] or [0])
    d["duration"] = round(float(doc.get("duration") or ((end or vdur or 30) + float(doc.get("end_pad", 1.5)))), 3)
    authored = [s.get("t") for s in (doc.get("shots") or [])]           # an "@word" that lands earlier than meant (the 1st "a", not the
    for i, s in enumerate(d.get("shots") or []):                       # one in the line) silently moved the shot into another scene
        if i and isinstance(s.get("t"), (int, float)) and s["t"] < d["shots"][i - 1].get("t", 0):
            a = authored[i] if i < len(authored) else s["t"]
            m = re.match(r"@(.+?)(?:#(\d+))?([+\-]\d[\d.]*)?$", str(a))
            hint = f' - use "@{m.group(1)}#{int(m.group(2) or 1) + 1}{m.group(3) or ""}" (a later time it is spoken)' if m else ""
            print(f"[doc3d] WARNING shot {i} ({a!r}, set {s.get('set')!r}) lands at {s['t']:.2f}s, BEFORE shot {i - 1} "
                  f"({authored[i - 1]!r} = {d['shots'][i - 1]['t']:.2f}s): the shots are sorted by time, so it moves{hint}")
    d["shots"] = sorted(d.get("shots") or [], key=lambda s: s["t"])
    if not d["shots"]:
        raise SystemExit("doc.json has no shots")
    d["shots"][0]["t"] = 0
    d["geo"] = {sid: geo_for(s) for sid, s in (d.get("sets") or {}).items() if s.get("type") == "map"}
    for sid, s in (d.get("sets") or {}).items():
        if s.get("type") == "map":
            s.pop("geo", None)
    w, h = (d.get("size") or [1920, 1080])
    near = lambda t: next((s for s in d["shots"] if t is not None and abs(s["t"] - t) < .06), None)
    for x in d.get("texts") or []:                                    # full-screen graphics follow the shot transitions they sit on:
        if x.get("type") not in CF.FULL or ("bg" in x and not x["bg"]):    # a cut = appear / leave on the cut (a fade there showed
            continue                                                  # the black set below as a flash), a dissolve = crossfade over it
        s0, s1 = near(x.get("t")), near(x.get("until"))
        if s0 is not None and "fadeIn" not in x:
            tr = s0.get("in") or {}
            x["fadeIn"] = float(tr.get("dur", 1.0)) if tr.get("type") == "dissolve" else float(tr.get("dur", .8)) / 2 if tr.get("type") == "dip" else .001
        if s1 is not None and s1 is not s0 and "fadeOut" not in x:
            tr = s1.get("in") or {}
            if tr.get("type") == "dissolve":
                x["until"] = round(x["until"] + float(tr.get("dur", 1.0)), 3); x["fadeOut"] = float(tr.get("dur", 1.0))
            else:
                x["fadeOut"] = float(tr.get("dur", .8)) / 2 if tr.get("type") == "dip" else .001
    for i, x in enumerate(d.get("texts") or []):
        x["i"] = i
        CF.defaults(x)
        x["html"] = text_html(x, w, h)
    unknown = sorted({s.get("set") for s in d["shots"]} - set((d.get("sets") or {}).keys()) - {"black"})
    if unknown:
        raise SystemExit(f"shots use sets that are not defined: {', '.join(map(str, unknown))}")
    INTERIOR = ("lamps", "windows", "night", "walls", "ceiling", "wainscot")
    for sid, s in (d.get("sets") or {}).items():                      # "mirror" only reflects on streets and the realistic rooms
        if not s.get("mirror"):
            continue
        real_room = s.get("type") == "room" and s.get("shape") != "cabin" and (any(s.get(k) for k in INTERIOR) or isinstance(s.get("floor"), dict)
                                                                             or isinstance(s.get("wall"), dict))
        if s.get("type") != "street" and not real_room:
            print(f"[doc3d] WARNING: set \"{sid}\": \"mirror\" does nothing on a {s.get('shape') or s.get('type')} set (only streets and realistic "
                  f"rooms have a reflecting floor) - an item's \"mirror\": true makes a desk / table / counter top reflect")
    from studio.doc3d import clutter as CL                             # round 2: a set's "clutter" -> real items (before the asset fetch)
    for sid, s in (d.get("sets") or {}).items():
        n = CL.expand(sid, s)
        if n:
            print(f"[doc3d] set \"{sid}\": {n} clutter props ({(s.get('clutter') or {}).get('type', 'office') if isinstance(s.get('clutter'), dict) else 'office'})")
    os.makedirs(os.path.join(hf, "assets"), exist_ok=True)
    d["assets"] = AS.need(d, hf)                                       # Poly Haven CC0 textures / models the doc names (fetched once per PC)
    _people(d, hf)                                                    # the realistic faceless people (library/3d/people, in git)
    for it in [i for s in (d.get("sets") or {}).values() for i in s.get("items") or [] if i.get("kind") == "model"]:
        # (2026-11-15, report mwdw5fcr) each .glb is copied BEFORE hf/doc.json is written (the page kept its old name: a 404 on
        # assets/models/x/model.glb, then a crash), under a name no other model can take (a short hash of where it comes from: two
        # model.glb in two folders stay two files); a model found nowhere stops here instead of being left out without a word
        f = str(it.get("file") or "")
        src = next((p for p in (os.path.join(pdir, f), os.path.join(ROOT, f)) if f and os.path.isfile(p)), None)
        own = f.replace("\\", "/")                                    # (2026-11-15) human.glb, human2.glb or people/<look>.glb: the
        lib = (os.path.join(ROOT, "library", "3d", "human", own) if own in ("human.glb", "human2.glb")   # build copies that file into
               else os.path.join(ROOT, "library", "3d", "people", own[7:]) if re.fullmatch(r"people/[\w-]+\.glb", own) else "")
        if not src and lib and os.path.isfile(lib):                   # hf/assets itself (the mannequin, a person look). It keeps
            dst = os.path.join(hf, "assets", *own.split("/"))         # that name, as before the fix above: the page loads the file
            if not os.path.isfile(dst) or os.path.getsize(dst) != os.path.getsize(lib):     # once, also for the people who use it
                os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(lib, dst)
            it["file"] = own
            continue
        if not src:
            raise SystemExit(f"[doc3d] model file not found: {f or '(none)'} (looked in the project folder and the tool folder)")
        name = hashlib.sha1(os.path.normcase(os.path.abspath(src)).encode("utf-8")).hexdigest()[:8] + "_" + os.path.basename(src)
        shutil.copy(src, os.path.join(hf, "assets", name)); it["file"] = name
    _w(os.path.join(hf, "doc.json"), d)
    for f in ("engine.js", "sets.js", "props.js", "dof.js", "kit.js", "interior.js", "money.js", "airliner.js", "cabin.js", "cars.js", "facades.js", "trees.js",
              "acting.js", "clutter.js", "extras.js"):
        shutil.copy(os.path.join(HERE, f), os.path.join(hf, f))
    for g in ("human.glb", "human2.glb"):                              # the CC0 mannequin + the 2nd animation library (same skeleton)
        hum = os.path.join(ROOT, "library", "3d", "human", g)
        if os.path.exists(hum) and not os.path.exists(os.path.join(hf, "assets", g)):
            shutil.copy(hum, os.path.join(hf, "assets", g))
    three, addons = _vendor(hf)
    css = LK.themed_css(CSS % {"w": w, "h": h, "m": round(w * .065), "m2": round(h * .07), "b": round(h * .12)}
                        + CF.CSS % {"w": w, "h": h, "m": round(w * .045), "m2": round(h * .06), "b2": round(h * .07)}, lx)
    lfonts = (lx or {}).get("fonts") or {}
    audio = ""
    if os.path.exists(vo):
        shutil.copy(vo, os.path.join(hf, "voice.mp3"))
        audio = f'<audio class="clip" data-start="0" data-duration="{d["duration"]:.3f}" data-track-index="2" src="voice.mp3" data-volume="1"></audio>'
    mus = d.get("music", "ambient")                                   # "ambient" (default) = our own bed | a file | false
    if mus:
        if mus == "ambient":
            stops = sorted(e["t"] for st in (d.get("sets") or {}).values() for e in st.get("effects") or []
                           if e.get("type") == "explosion" and isinstance(e.get("t"), (int, float)))
            key = json.dumps([d["duration"], stops, len(words), words[-1]["e"] if words else 0])
            bp = os.path.join(hf, "bed.wav")
            if not (os.path.exists(bp) and os.path.exists(bp + ".key") and open(bp + ".key").read() == key):
                ambient_bed(bp, d["duration"], words, stops)
                open(bp + ".key", "w").write(key)
            src = "bed.wav"
        else:
            mp = os.path.join(pdir, mus) if os.path.exists(os.path.join(pdir, mus)) else os.path.join(ROOT, mus)
            if not os.path.exists(mp):
                raise SystemExit(f"music file not found: {mus}")
            src = "music" + os.path.splitext(mp)[1]; shutil.copy(mp, os.path.join(hf, src))
        audio += f'<audio class="clip" data-start="0" data-duration="{d["duration"]:.3f}" data-track-index="3" src="{src}" data-volume="{float(d.get("music_volume", .14)):.3f}"></audio>'
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width={w}, height={h}">
<style>{_fonts_css(hf, lfonts)}{css}</style>
<script type="importmap">{{"imports":{{"three":"{three}","three/addons/":"{addons}"}}}}</script></head>
<body><div id="stage"></div><div id="overlay"></div>{audio}
<script type="module">await document.fonts.ready; await Promise.all({json.dumps(["'" + f + "'" for f in [*FONT_FILES, *lfonts]])}.map(f => document.fonts.load("40px " + f)));
await import("./extras.js"); import("./engine.js").catch(e => {{ console.error(e); throw e; }});</script></body></html>"""
    open(os.path.join(hf, "index.html"), "w", encoding="utf-8").write(page)
    print(f"[doc3d] built {hf}: {len(d['shots'])} shots, {len(d.get('sets') or {})} sets, {d['duration']:.1f} s")
    return hf, d


# ------------------------------------------------------------------ capture (studio/threed/capture.js at 16:9)
def _capture_env(d):
    w, h = d.get("size") or [1920, 1080]
    env = dict(os.environ, CAPTURE_W=str(w), CAPTURE_H=str(h))
    return env


def preview(slug, times=None):
    hf, d = build(slug)
    shots = d["shots"]
    if not times or times == "shots":
        ts = []
        for i, s in enumerate(shots):
            t1 = shots[i + 1]["t"] if i + 1 < len(shots) else d["duration"]
            ts.append(round((s["t"] + t1) / 2, 2))
    else:
        wl = _j(P(slug, "words.json"), []) or []
        wl = wl.get("words", []) if isinstance(wl, dict) else wl                  # an older own-recording words.json is a dict
        ts = [resolve(x, wl, "preview") if str(x).startswith("@") else float(x) for x in str(times).split(",")]
    out = P(slug, "out", "preview"); shutil.rmtree(out, ignore_errors=True); os.makedirs(out, exist_ok=True)
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    r = subprocess.run(["node", os.path.join(ROOT, "studio", "threed", "capture.js"), hf, out, "times", ",".join(f"{t:.3f}" for t in ts)],
                       capture_output=True, text=True, env=_capture_env(d))
    if r.returncode:
        raise SystemExit("[doc3d] preview failed:\n" + (r.stderr or r.stdout)[-2500:])
    errs = [l for l in r.stderr.splitlines() if "error" in l.lower() or "warn" in l.lower()]
    if errs:
        print("\n".join(errs[:12]))
    frames = sorted(f for f in os.listdir(out) if f.endswith(".jpg"))
    sheet = P(slug, "out", "preview.jpg")
    _tile([os.path.join(out, f) for f in frames], sheet, [f"{float(f[1:-4]):.1f}s" for f in frames])
    print(f"[doc3d] preview {sheet} ({len(frames)} stills)")
    return sheet


def _tile(paths, out, labels=None, cols=4, tw=640):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    ims = [Image.open(p).convert("RGB") for p in paths]
    if not ims:
        return None
    th = round(tw * ims[0].height / ims[0].width)
    rows = (len(ims) + cols - 1) // cols
    sh = Image.new("RGB", (cols * tw, rows * th), (8, 8, 10))
    dr = ImageDraw.Draw(sh)
    for i, im in enumerate(ims):
        x, y = (i % cols) * tw, (i // cols) * th
        sh.paste(im.resize((tw, th)), (x, y))
        if labels:
            dr.rectangle([x, y, x + 70, y + 20], fill=(0, 0, 0)); dr.text((x + 5, y + 4), labels[i], fill=(255, 210, 63))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sh.save(out, quality=88)
    return out


_FRAME_RE = re.compile(r"\[render (\d+)/(\d+)\] (\d+)/(\d+) frames")


def _render_progress(slug, pct, detail):
    """the render's share on the page: stage "render" of a 3D Doc Studio request (job.json kind doc3d) - never breaks the render"""
    p = P(slug, "job.json")
    if not os.path.exists(p):
        return
    tmp = f"{p}.{os.getpid()}.tmp"
    try:
        j = json.load(open(p, encoding="utf-8-sig"))
        st = (j.get("stages") or {}).get("render")
        if j.get("kind") != "doc3d" or not isinstance(st, dict) or j.get("status") == "done":
            return
        keys = list(j["stages"])
        for k in keys[:keys.index("render")]:                          # the steps before the render are finished
            if isinstance(j["stages"][k], dict):
                j["stages"][k].update(status="done", pct=100)
        st.update(status="done" if pct >= 100 else "running", pct=int(pct), detail=detail)
        j["stage"], j["status"] = "render", "running"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(j, f, indent=1, ensure_ascii=False)
        os.replace(tmp, p)
    except Exception:                                                  # the page reading it right now (Windows) = skip this one
        try:
            os.remove(tmp)
        except OSError:
            pass


def _run_capture(cmds, n, slug=None, env=None):
    """runs the capture workers at once and reads every worker's output AS IT COMES (one thread each): read one after the other, a
    full Windows pipe (~4 KB) froze the 2nd worker until the 1st ended (a 10-min video took ~25 % longer). The frame counts become
    `[progress] render NN%` lines (every 2 %) + the page's render bar. -> (logs, return codes)"""
    import threading
    t0, nw = time.time(), len(cmds)
    ps = [subprocess.Popen(c, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", env=env)
          for c in cmds]
    logs, done, lock, last = [[] for _ in ps], [0] * nw, threading.Lock(), [-1]
    print(f"[progress] render 0% (0/{n} frames, {nw} worker{'s' if nw > 1 else ''})", flush=True)
    if slug:
        _render_progress(slug, 0, f"0/{n} frames")

    def report():
        k_done = min(n, sum(done)); pct = min(99, int(100 * k_done / max(1, n)))
        if pct < last[0] + 2:                                          # one line every 2 %: ~50 lines for any length
            return
        last[0] = pct
        left = f", ~{max(1, round((time.time() - t0) / max(1, k_done) * (n - k_done) / 60))} min left" if k_done else ""
        print(f"[progress] render {pct}% ({k_done}/{n} frames{left})", flush=True)
        if slug:
            _render_progress(slug, pct, f"{k_done}/{n} frames{left}")

    def drain(k, p):
        for line in iter(p.stdout.readline, ""):                       # keeps reading whatever happens below (a stopped reader = a stall)
            logs[k].append(line)
            try:
                m = _FRAME_RE.search(line)
                with lock:
                    if m:
                        done[k] = int(m.group(3)); report()
                    elif line.strip():
                        print(line.rstrip().encode("ascii", "replace").decode(), flush=True)   # chrome up / scene loaded / errors
            except Exception:
                pass

    ths = [threading.Thread(target=drain, args=(k, p), daemon=True) for k, p in enumerate(ps)]
    for th in ths:
        th.start()
    while any(th.is_alive() for th in ths):                            # (short joins: Ctrl+C still works)
        for th in ths:
            th.join(.5)
    for p in ps:
        p.wait()
    return ["".join(l) for l in logs], [p.returncode for p in ps]


def render(slug, workers=2, fps=None):
    # (2026-11-27, the renderer review) a repair of the renderer that runs is waited for first, as studio.render_parts' renders wait:
    # capture.js loads puppeteer-core from node_modules (npm ci empties it before it installs) - a 3D Doc rendered at once and failed.
    # The renderer's headless Chrome alone never holds one back - capture.js renders with an installed Chrome / Edge then: a missing
    # or failed Chrome is not waited for, and a wait that ends with only the Chrome missing goes on
    try:
        from studio import renderer as RR
        st_ = RR.status()
        why = (None if st_["state"] in ("ok", "off") or (st_["state"] != "running" and st_.get("what") == ["chrome"]) else
               RR.wait(say=lambda m: print("[doc3d]", m, flush=True), why="doc3d " + slug))
        if why and RR.status().get("what") == ["chrome"]:
            why = None
    except Exception:                                   # noqa: BLE001 - a check that cannot run never stops a render
        why = None
    if why:
        raise SystemExit("[doc3d] render STOPPED: " + why)
    from studio.threed import _mix_and_encode
    hf, d = build(slug)
    fps = int(fps or d.get("fps") or 24)
    dur = d["duration"]; n = int(round(dur * fps)); nw = max(1, int(workers))
    out = P(slug, "out"); frames = os.path.join(out, "frames"); shutil.rmtree(frames, ignore_errors=True); os.makedirs(frames)
    shutil.rmtree(os.path.join(out, "_mix"), ignore_errors=True)       # never reuse an interrupted render's raw mix (old voice / short)
    segs = [os.path.join(frames, f"seg{k}.mp4") for k in range(nw)]
    env = _capture_env(d); env.setdefault("THREED_VENC", "x264")
    t0 = time.time()
    from studio import vendor; vendor.localize(hf)   # GSAP from this PC, not the CDN: renders work offline (studio/vendor.py)
    logs, rcs = _run_capture([["node", os.path.join(ROOT, "studio", "threed", "capture.js"), hf, frames, "segment", str(fps), str(n), str(k),
                               str(nw), segs[k]] for k in range(nw)], n, slug, env)
    open(os.path.join(out, "render.log"), "w", encoding="utf-8").write("\n".join(logs))
    if any(rcs) or not all(os.path.exists(s) and os.path.getsize(s) > 1000 for s in segs):
        raise SystemExit("[doc3d] render failed - see " + os.path.join(out, "render.log") + "\n" + "\n".join(l[-1200:] for l in logs))
    print(f"[progress] render 99% ({n}/{n} frames captured) - mixing the sound + joining", flush=True)
    mp4 = os.path.join(out, "video.mp4")
    ok, err = _mix_and_encode(hf, frames, fps, dur, mp4, segs)
    if not ok:
        raise SystemExit("[doc3d] encode failed: " + err)
    shutil.rmtree(frames, ignore_errors=True)
    _render_progress(slug, 100, f"out/video.mp4 ({dur:.0f} s) rendered in {round((time.time() - t0) / 60, 1)} min")
    print(f"[doc3d] rendered {mp4} ({n} frames, {dur:.1f} s) in {time.time() - t0:.0f} s")
    return mp4


def sheet(slug, video=None, cols=5):
    """every shot's middle frame from the rendered video -> out/sheet.jpg (labelled with the time)"""
    video = video or (P(slug, "out", "video_sd.mp4") if os.path.exists(P(slug, "out", "video_sd.mp4")) else P(slug, "out", "video.mp4"))
    d = _j(P(slug, "hf", "doc.json"))
    ts = []
    for i, s in enumerate(d["shots"]):
        t1 = d["shots"][i + 1]["t"] if i + 1 < len(d["shots"]) else d["duration"]
        ts.append((s["t"] + t1) / 2)
    tmp = P(slug, "out", "_sheet"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    paths = []
    for i, t in enumerate(ts):
        f = os.path.join(tmp, f"s{i:03d}.jpg")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-q:v", "3", f], capture_output=True)
        if os.path.exists(f):
            paths.append(f)
    out = _tile(paths, P(slug, "out", "sheet.jpg"), [f"{t:.1f}s" for t in ts[:len(paths)]], cols=cols, tw=480)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"[doc3d] sheet {out}")
    return out


# ------------------------------------------------------------------ voice
def _syll(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    return max(1, len(re.findall(r"[aeiouy]+", w)) - (1 if w.endswith("e") and len(w) > 3 and not w.endswith("le") else 0))


def estimate(slug, wps=2.55):
    """NO voice yet (offline): word times ESTIMATED from the script (syllables + pauses at punctuation) so the edit can be timed;
    marked provisional - the build warns until the real voice-over replaces it (voice <slug>)"""
    txt = open(P(slug, "script.txt"), encoding="utf-8").read()
    toks = " ".join(l for l in txt.splitlines() if not l.startswith("#")).split()
    syl = sum(_syll(t) for t in toks)
    gap = lambda tok: .55 if re.search(r"[.!?]$", tok) else .28 if re.search(r"[,;:]$", tok) else .04
    per = max(.08, (len(toks) / wps - sum(gap(t) for t in toks)) / max(1, syl))   # the pace counts the pauses too (a narrator's w/s)
    t, words = .35, []
    for tok in toks:
        d = _syll(tok) * per
        words.append({"w": tok, "s": round(t, 3), "e": round(t + d, 3)})
        t += d + gap(tok)
    _w(P(slug, "words.json"), words)
    open(P(slug, "words.PROVISIONAL"), "w").write("estimated word times - replace with: python -m studio.doc3d voice " + slug + "\n")
    print(f"[doc3d] ESTIMATED words.json ({len(words)} words, {words[-1]['e']:.1f} s at {wps} w/s) - provisional, no audio")
    return words


def voice_spec(doc):
    """the voice a doc speaks with: its own "voice" wins, else the look's (theme) voice + pace; the skeleton an older `new` wrote
    ({"voice": Ryan, "rate": "-4%"}: not a choice) no longer overrides the look's voice / rate"""
    tv = (LK.get(str(doc.get("theme") or "")) or {}).get("voice") or {}
    dv = doc.get("voice") or {}
    if dv == {"voice": DEFAULT_VOICE, "rate": DEFAULT_RATE} and tv:
        dv = {}
    return dict(tv, **dv) if dv.get("voice") in (None, tv.get("voice")) else dv


def _own_voice(slug, audio):
    """their own recording -> voice.mp3 (48 kHz) + words.json (WhisperX word times of voice.mp3 itself, the plain word list the other
    voice paths write). An earlier take's / `--estimate`'s words.json + words.PROVISIONAL go first: nothing stale is ever kept."""
    pdir = P(slug)
    src = os.path.abspath(audio if os.path.isabs(audio) or os.path.exists(audio) else os.path.join(ROOT, audio))
    if not os.path.isfile(src):
        raise SystemExit(f"[doc3d] no such recording: {audio}")
    os.makedirs(pdir, exist_ok=True)
    for f in ("words.json", "words.PROVISIONAL"):
        if os.path.exists(os.path.join(pdir, f)):
            os.remove(os.path.join(pdir, f))
    vo, ext = os.path.join(pdir, "voice.mp3"), os.path.splitext(src)[1].lower()
    keep = os.path.join(pdir, "voice" + ext)
    if ext != ".mp3" and os.path.abspath(keep) != src:                   # the original file too (voice.wav ...)
        shutil.copy(src, keep)
    tmp = os.path.join(pdir, "voice.tmp.mp3")                          # never ffmpeg in == out (a recording already at voice.mp3)
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vn", "-ar", "48000", tmp], capture_output=True, text=True)
    if r.returncode or not os.path.exists(tmp):
        raise SystemExit(f"[doc3d] the recording could not be read: {(r.stderr or '').strip()[-300:]}")
    os.replace(tmp, vo)
    try:
        from studio.transcribe import words as _wx_words
        d = _wx_words(vo)
    except Exception as e:
        raise SystemExit(f"[doc3d] transcription failed: {str(e)[:300]}")
    words = [{"w": w["w"], "s": round(float(w["s"]), 3), "e": round(float(w["e"]), 3)} for w in (d.get("words") or []) if w.get("w")]
    if not words:
        raise SystemExit(f"[doc3d] no words were heard in {audio} - is it the voice-over?")
    fixed = ""
    try:                                                               # their script.txt = only the spelling of names / numbers
        txt = open(os.path.join(pdir, "script.txt"), encoding="utf-8").read() if os.path.exists(os.path.join(pdir, "script.txt")) else ""
        txt = "\n".join(l for l in txt.splitlines() if not l.startswith("#")).strip()
        if txt:
            from studio.voices import spell_fix
            words, nfix = spell_fix(words, txt)
            fixed = f", spelled like their script ({nfix} misheard word(s) fixed; every word they said is kept)"
    except Exception:
        pass
    _w(os.path.join(pdir, "words.json"), words)
    print(f"[doc3d] their recording -> voice.mp3 + words.json (WhisperX): {len(words)} words, {words[-1]['e']:.1f} s{fixed}")
    return words


def _req_language(slug):
    """the language the member picked on the 3D Doc Studio form (job.json options.language), or None"""
    return ((_j(P(slug, "job.json"), {}) or {}).get("options") or {}).get("language") or None


def voice(slug, name=None, rate=None, audio=None, language=None):
    pdir = P(slug)
    if audio:                                                          # their own recording: WhisperX words
        return _own_voice(slug, audio)
    txt = open(os.path.join(pdir, "script.txt"), encoding="utf-8").read()
    txt = "\n".join(l for l in txt.splitlines() if not l.startswith("#")).strip()
    doc = load_doc(os.path.join(pdir, "doc.json")) if os.path.exists(os.path.join(pdir, "doc.json")) else {}
    v = voice_spec(doc)
    nm = name or v.get("voice") or DEFAULT_VOICE
    if re.match(r"(clone|fish|voicebox):", str(nm)):                  # the member's cloned voice (My voices / Fish / Voicebox)
        from studio import voices as VO
        lang = language or v.get("language") or _req_language(slug)   # the script's language (the request's), else the voice's own
        try:
            r = VO.shorts_voice(txt, nm, os.path.join(pdir, "voice.mp3"), rate=rate if rate else None, speed=v.get("speed"),
                                language=lang, max_pause=float(v.get("max_pause", .9)))
        except Exception as e:
            raise SystemExit(f"the voice {nm} could not speak the script: {str(e)[:300]}")
        words = [{"w": w.get("w") or w.get("word") or "", "s": round(float(w["s"]), 3), "e": round(float(w["e"]), 3)} for w in r.get("words") or []]
        _w(os.path.join(pdir, "words.json"), words)
        if os.path.exists(os.path.join(pdir, "words.PROVISIONAL")):
            os.remove(os.path.join(pdir, "words.PROVISIONAL"))
        print(f"[doc3d] voice.mp3 + words.json ({r.get('label') or nm}): {len(words)} words, {r.get('duration') or 0:.1f} s, {r.get('wps') or 0} w/s")
        return words
    from studio.threed import voice as tts
    from studio.voices import VoiceError
    try:                                                               # the whole script in checked parts (studio.voices.edge_timed)
        words = tts(txt, os.path.join(pdir, "voice.mp3"), nm, rate or v.get("rate") or DEFAULT_RATE)
    except Exception as e:
        own = f", or record the voice-over yourself and run: python -m studio.doc3d voice {slug} --audio <file>"
        if isinstance(e, VoiceError):                                  # every part asked again first: never a voice-over cut short
            raise SystemExit(f"The free voice (edge-tts) could not speak the whole script: {e} - then run the same command again{own}")
        raise SystemExit(f"The free voice (edge-tts) could not be reached: {str(e)[:200]} - check the internet connection{own}")
    _w(os.path.join(pdir, "words.json"), words)
    if os.path.exists(os.path.join(pdir, "words.PROVISIONAL")):
        os.remove(os.path.join(pdir, "words.PROVISIONAL"))
    print(f"[doc3d] voice.mp3 + words.json: {len(words)} words, {words[-1]['e']:.1f} s" if words else "[doc3d] no words")
    return words


def new(slug, title=None):
    pdir = P(slug)
    if os.path.exists(os.path.join(pdir, "doc.json")):
        raise SystemExit(f"projects/{slug}/doc.json exists already")
    os.makedirs(pdir, exist_ok=True)
    if not os.path.exists(os.path.join(pdir, "script.txt")):           # a 3D Doc Studio request may already hold the member's script
        open(os.path.join(pdir, "script.txt"), "w", encoding="utf-8").write("# write the narration here: calm, one idea per sentence\n")
    _w(os.path.join(pdir, "doc.json"), {"title": title or slug, "look": {}, "sets": {}, "shots": [], "texts": []})   # no "voice": the look's
    # voice + pace apply (theme), else the free narrator; a "voice" written here would override the look's
    print(f"projects/{slug}: script.txt + doc.json")


def main(a):
    if not a or a[0] in ("-h", "--help"):
        print(__doc__); return
    opt = lambda k, dflt=None: a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else dflt
    cmd, slug = a[0], (a[1] if len(a) > 1 else None)
    if not slug:
        raise SystemExit("which project? python -m studio.doc3d " + cmd + " <slug>")
    if cmd == "new":
        new(slug, opt("--title"))
    elif cmd == "voice" and "--estimate" in a:
        estimate(slug, float(opt("--wps", 2.55)))
    elif cmd == "voice":
        voice(slug, opt("--voice"), opt("--rate"), opt("--audio"), opt("--language"))
    elif cmd == "build":
        build(slug)
    elif cmd == "preview":
        preview(slug, a[2] if len(a) > 2 and not a[2].startswith("--") else None)
    elif cmd == "render":
        render(slug, int(opt("--workers", 2)), int(opt("--fps", 0)) or None)
    elif cmd == "sheet":
        sheet(slug, a[2] if len(a) > 2 else None)
    else:
        print(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
