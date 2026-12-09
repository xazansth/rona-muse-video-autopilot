# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The two test shorts of `python -m studio.shorts demo` (our own topics; footage downloaded with studio.rushes, every in-point and
device position picked by looking at frames). Also a worked example of a shorts.json for each format.
  fact        "Why airplane windows have a tiny hole" - edge-tts voice, literal footage per line, ~24 s
  commentary  "Hammer and feather on the Moon" - Apollo 15 (NASA, public domain) clip + VO, ring / arrow / label / emoji, ~21 s
  comm2       "The astronaut who leaned too far" - NASA Apollo film (public domain), VO commentary in the bars layout: opener, text lines,
              freeze + ring + spotlight, reveal, bounce captions, @watermark, loop (sourced with `shorts source`)
  text        "Hammer and feather" text-only commentary: NASA's own Apollo 15 film with its sound, the astronaut's words under the clip
  iss         fact at a MEASURED niche length (34 s from `find "space facts"`): "Astronauts aren't floating, they're falling" - NASA
              public-domain clips from Wikimedia Commons, every landscape clip cover-cropped on its subject ("track"), the hook picked with `hook`, labels + a hand-drawn arrow
  topn        football-style TOP-N countdown with a withheld #1: "the 4 strangest football pitches in Europe" - CC / CC0 Commons photos +
              a CC BY drone flight (no broadcast footage), rank cards, ring / scribble / harrow, "music_stop" on the guess question
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()

FACT_SCRIPT = """# Why airplane windows have a tiny hole (demo)
See that tiny hole in your airplane window? It's not a defect. It keeps the window safe.
Every window has three panes. Up at thirty-five thousand feet, the cabin air pushes out with huge force.
But this little hole lets air reach the middle pane, so only the outer pane takes the pressure.
If that pane ever cracked, the middle one would still hold.
And the hole stops the glass from fogging up, so you keep this view.
"""

FACT = {
    "format": "fact", "caption": "fact", "caption_opts": {"y": 1450}, "music": "gen", "music_db": -19, "drop": "But",
    "watermark": None,
    "emph": ["hole", "defect", "safe", "three", "thirty-five", "thousand", "huge", "force", "middle", "outer", "pressure", "cracked",
             "hold", "fogging", "view"],
    "shots": [
        # hook: the camera pushes in to the hole (moving, the subject in frame 1)
        {"at": "See", "src": "pool/hole_b.mp4", "in": 111.15, "speed": 0.85, "zoom": [1.0, 1.1], "focus": [530, 1040]},
        {"at": "It's", "src": "pool/hole_b.mp4", "in": 121.0, "x": 0.3},
        {"at": "It keeps", "src": "pool/hole_b.mp4", "in": 100.2},
        {"at": "Every", "src": "pool/hole_b.mp4", "in": 114.05},
        {"at": "Up", "src": "pool/flyby.mp4", "in": 0.4, "x": 0.45},
        {"at": "the cabin", "src": "pool/hole_b.mp4", "in": 35.65},
        {"at": "But", "src": "pool/hole_b.mp4", "in": 68.5, "zoom": [1.0, 1.12], "focus": [550, 970]},
        {"at": "so only", "src": "pool/clouds_seat.mp4", "in": 16.0, "x": 0.75},
        {"at": "If", "src": "pool/hole_b.mp4", "in": 90.55, "speed": 0.88, "x": 0.35},
        {"at": "And", "src": "pool/ice_a.mp4", "in": 4.5, "x": 0.5},
        {"at": "so you", "src": "pool/clouds_seat.mp4", "in": 3.0, "x": 0.8, "zoom": [1.0, 1.06]},
    ],
    "devices": [
        {"type": "arrow", "at": "hole", "dur": 1.5, "x": 525, "y": 890, "angle": 90},
        {"type": "label", "at": "three", "dur": 1.4, "text": "3 PANES", "anim": "flash"},
        {"type": "label", "at": "thirty-five", "dur": 1.6, "text": "35,000 FT", "anim": "type"},
        {"type": "punch", "at": "huge", "scale": 1.12},
        {"type": "ring", "at": "hole#2", "dur": 1.9, "x": 551, "y": 972, "r": 175},
        {"type": "punch", "at": "cracked", "scale": 1.1, "shake": True},
        {"type": "punch", "at": "view", "scale": 1.08},
    ],
}

COMMENTARY_SCRIPT = """# Hammer and feather on the Moon (demo, NASA public-domain footage)
In 1971, an astronaut dropped a hammer and a feather on the Moon.
In his left hand, a falcon feather. In his right, a geologist's hammer.
On Earth, the feather would drift down slowly, because air holds it back.
But the Moon has no air at all. Watch.
Both fall at exactly the same speed, and hit the dust together. Galileo was right.
"""

COMMENTARY = {
    "format": "commentary", "caption": "word", "caption_opts": {"y": 1690}, "layout": "blur", "music": "gen", "music_db": -20,
    "drop": "Watch", "watermark": None,
    "emph": ["1971", "hammer", "feather", "Moon", "Earth", "slowly", "air", "same", "speed", "together", "Galileo", "right"],
    "shots": [
        # hook: the drop itself, real speed (works on mute); replayed in slow motion as the payoff
        {"at": "In", "src": "pool/hammer_hd.mp4", "in": 50.9, "fit": "blur", "scale": 1.5, "lock": True, "zoom": [1.0, 1.1], "focus": [620, 900]},
        {"at": "hammer", "src": "pool/hammer_hd.mp4", "in": 33.2, "fit": "blur", "scale": 1.5},
        {"at": "on the Moon", "src": "pool/moon.mp4", "in": 46.0, "fit": "cover", "x": 0.5},
        {"at": "In his", "src": "pool/hammer_hd.mp4", "in": 18.3, "fit": "blur", "scale": 1.5},
        {"at": "In his#2", "src": "pool/hammer_hd.mp4", "in": 28.0, "fit": "blur", "scale": 1.5},
        {"at": "On Earth", "src": "pool/feather_a.mp4", "in": 9.4, "fit": "cover", "x": 0.35},
        {"at": "because", "src": "pool/feather_c.mp4", "in": 30.3, "fit": "cover", "x": 0.4},
        {"at": "But", "src": "pool/moon.mp4", "in": 54.0, "fit": "cover", "x": 0.5},
        {"at": "Watch", "src": "pool/hammer_hd.mp4", "in": 51.5, "fit": "blur", "scale": 1.5, "speed": 0.5, "lock": True,
         "zoom": [1.0, 1.22], "focus": [620, 950]},
    ],
    "devices": [
        {"type": "label", "t": 0.15, "dur": 2.4, "text": "APOLLO 15 · 1971", "anim": "wipe"},
        {"type": "ring", "at": "feather#2", "dur": 1.3, "x": 860, "y": 1030, "r": 110},
        {"type": "arrow", "at": "hammer#2", "dur": 1.3, "x": 330, "y": 900, "angle": 60},
        {"type": "label", "at": "Earth", "dur": 1.8, "text": "ON EARTH", "anim": "flash"},
        {"type": "label", "at": "Moon#2", "dur": 1.5, "text": "NO AIR", "anim": "flash"},
        {"type": "ring", "at": "Both", "dur": 3.1, "x": 640, "y": 860, "r": 210, "dash": True,
         "path": [["Both", 640, 860], ["dust", 630, 1200]]},
        {"type": "emoji", "at": "together", "dur": 1.6, "char": "\U0001F92F", "x": 860, "y": 560, "size": 200},
        {"type": "punch", "at": "together", "scale": 1.1},
    ],
}

# ---------------------------------------------------------------- commentary v2: bars layout + freeze / ring / spotlight (NASA Apollo
# film, public domain; the upload is a raw compilation without added text or music). Shot times = source seconds in src/fall.mp4.
COMM2_SCRIPT = """# The astronaut who leaned too far (demo, NASA Apollo footage - public domain)
This astronaut is leaning so far forward, he should already be face down in the dust. Here's why he isn't.
On the Moon, gravity is six times weaker, so everything falls in slow motion.
And his suit is pumped full of air, so his knees barely bend.
Now look how far he's leaning. There's no coming back from that.
Down he goes, face first. And he wasn't the only one.
Could you stay on your feet up there?
"""

COMM2 = {
    "format": "commentary", "layout": "bars", "caption": "bounce", "music": "gen", "music_db": -21, "drop": "Down he",
    "grade": "crisp", "watermark": "@yourchannel", "opener": True, "cut_fx": "push", "loop": True,
    "emph": ["leaning", "face", "dust", "six", "weaker", "slow", "air", "knees", "first", "only", "feet"],
    "shots": [
        # hook: the lean itself, moving (works on mute); the payoff (the fall) is withheld until "Down"
        {"at": "This", "src": "src/fall.mp4", "in": 16.05, "speed": 0.6, "lock": True, "zoom": [1.0, 1.08], "focus": [600, 900]},
        {"at": "Here's", "src": "src/fall.mp4", "in": 24.05, "speed": 0.85, "lock": True},
        {"at": "so everything", "src": "src/fall.mp4", "in": 35.0, "speed": 0.7, "lock": True},
        {"at": "And his suit", "src": "src/fall.mp4", "in": 28.0, "lock": True},
        {"at": "Now", "src": "src/fall.mp4", "in": 19.2, "lock": True},
        {"at": "Down he", "src": "src/fall.mp4", "in": 20.9, "lock": True},
        {"at": "And he", "src": "src/fall.mp4", "in": 40.4, "lock": True, "zoom": [1.0, 1.1]},
    ],
    "devices": [
        {"type": "text", "t": 0.05, "top": "Wait for it...", "sub": "he's leaning *way* too far", "pos": "top"},
        {"type": "arrow", "at": "astronaut", "dur": 1.8, "x": 790, "y": 820, "angle": 180, "size": 0.75},
        {"type": "text", "at": "gravity", "top": "*1/6* of Earth's gravity", "sub": "everything falls slower", "pos": "top"},
        {"type": "text", "at": "suit", "top": "A suit full of air", "sub": "the knees barely bend", "pos": "top"},
        {"type": "freeze", "at": "leaning#2", "dur": 2.1, "x": 615, "y": 880, "zoom": 1.18, "ring": {"r": 210},
         "spotlight": {"r": 230, "feather": 150, "opacity": 0.72}},
        {"type": "text", "at": "There's", "top": "No way back", "sub": "", "pos": "top"},
        {"type": "reveal", "at": "face", "punch": 1.1},
        {"type": "text", "at": "only", "top": "Not the *only* one", "sub": "", "pos": "top"},
        {"type": "emoji", "at": "feet", "dur": 1.4, "char": "\U0001F605", "x": 900, "y": 690, "size": 150},
    ],
}

# ---------------------------------------------------------------- text-only commentary (no voice): NASA's own Apollo 15 film WITH its
# sound; Dave Scott's words under the clip, yellow / white TEXT lines above, a freeze + spotlight before the drop. Shots = source seconds.
TEXT = {
    "format": "textcomm", "layout": "bars", "box": {"y": 470, "h": 810}, "music": "gen", "music_db": -26, "drop": "How",
    "grade": "crisp", "watermark": "@yourchannel", "opener": True, "cut_fx": "push", "loop": True, "end_pad": 0.4,
    "subs": {"y": 1330, "size": 52, "speakers": {"ASTRONAUT DAVE SCOTT": "#4FD8FF"}, "default": "ASTRONAUT DAVE SCOTT",
             "fix": {"he'll": "they'll", "we": "This", "knew": "proves"}},
    "shots": [
        {"src": "src/hammer.mp4", "in": 22.45, "dur": 4.75, "lock": True, "pre": "crop=iw:ih-8:0:0,", "zoom": [1.0, 1.06]},
        {"src": "src/hammer.mp4", "in": 54.75, "dur": 7.55, "lock": True, "pre": "crop=iw:ih-8:0:0,"},
        {"src": "src/hammer.mp4", "in": 63.2, "dur": 4.4, "lock": True, "pre": "crop=iw:ih-8:0:0,", "zoom": [1.0, 1.08]},
    ],
    "devices": [
        {"type": "text", "t": 0.05, "top": "*Hammer* vs *feather* on the Moon", "sub": "watch which one lands first", "pos": "top"},
        {"type": "freeze", "at": "time@end", "dur": 1.8, "x": 540, "y": 790, "zoom": 1.25, "ring": {"r": 135},
         "spotlight": {"r": 190, "feather": 140, "opacity": 0.72}},
        {"type": "text", "at": "time@end", "top": "No air = nothing slows the *feather*", "sub": "both should land together", "pos": "top"},
        {"type": "reveal", "at": "How", "punch": 1.08},
        {"type": "text", "at": "Galileo", "top": "*Galileo* called it centuries ago", "sub": "Did you expect that?", "pos": "top"},
    ],
}


# ---------------------------------------------------------------- fact with a MEASURED niche length (2026-10-21 test, research/overnight_v3/SHORTS_CORE.md):
# `find "space facts" --slug` -> the median of the niche's outlier shorts = 34 s; NASA public-domain clips from Wikimedia Commons (`commons`), focus-aware cover crops
ISS_SCRIPT = '# Astronauts on the space station are falling (test: fact short, length measured on the "space facts" niche = 34 s)\n# Sources to check: NASA "Ask an astronaut / What is microgravity" (gravity at ISS altitude ~90 %), NASA ISS facts (about 28,000 km/h,\n# one orbit ~90 minutes, 16 sunrises and sunsets a day).\nAstronauts on the space station aren\'t floating. They\'re falling, right now, and they never stop.\nUp there, gravity is still about ninety percent as strong as on the ground.\nSo why don\'t they hit the floor? Because the whole station is falling with them. It\'s called free fall.\nBut it never crashes. It races sideways at about twenty-eight thousand kilometres an hour.\nThat\'s so fast that the Earth curves away before the station can reach it.\nInstead, it falls around the planet, about once every ninety minutes.\nAnd here\'s the best part.\nThe crew gets to see sixteen sunrises every single day.\n'

ISS = {'format': 'fact',
 'topic': 'Astronauts on the ISS are falling',
 'caption': 'fact',
 'layout': 'track',
 'music': 'gen',
 'title': "Astronauts Aren't Floating. They're Falling.",
 'watermark': None,
 'drop': 'sixteen',
 'emph': ['floating',
          'falling',
          'ninety',
          'percent',
          'floor',
          'free',
          'crashes',
          'sideways',
          'twenty-eight',
          'curves',
          'planet',
          'minutes',
          'sixteen',
          'sunrises'],
 'shots': [{'at': 'Astronauts', 'src': 'pool/holiday.mp4', 'in': 193.9, 'lock': True},
           {'at': "They're", 'src': 'pool/flyover.mp4', 'in': 22.0},
           {'at': 'Up', 'src': 'pool/sunrise.mp4', 'in': 9.0},
           {'at': 'So why', 'src': 'pool/exercise.mp4', 'in': 12.0},
           {'at': 'whole', 'src': 'pool/exercise.mp4', 'in': 36.6, 'zoom': [1.0, 1.08], 'lock': True, 'x': 0.53},
           {'at': "It's called", 'src': 'pool/exercise.mp4', 'in': 30.0, 'x': 0.12},
           {'at': 'But', 'src': 'pool/flyover.mp4', 'in': 30.0},
           {'at': 'It races', 'src': 'pool/sunrise.mp4', 'in': 38.0},
           {'at': "That's", 'src': 'pool/sunrise.mp4', 'in': 63.5},
           {'at': 'Instead', 'src': 'pool/orbit5.mp4', 'in': 18.0},
           {'at': "And here's", 'src': 'pool/flyover.mp4', 'in': 10.0},
           {'at': 'The crew', 'src': 'pool/earth2013.mp4', 'in': 35.3, 'lock': True}],
 'devices': [{'type': 'label', 'at': 'ninety', 'dur': 1.8, 'text': 'GRAVITY: 90 %', 'anim': 'flash'},
             {'type': 'harrow',
              'at': 'whole',
              'dur': 1.6,
              'x': 600,
              'y': 1060,
              'angle': 120,
              'color': '#E8141B',
              'len': 230,
              'width': 14},
             {'type': 'label', 'at': 'twenty-eight', 'dur': 1.9, 'text': '28,000 KM/H', 'anim': 'type'},
             {'type': 'label', 'at': 'once', 'dur': 1.5, 'text': '1 LAP = 90 MIN', 'anim': 'flash'},
             {'type': 'label', 'at': 'sixteen', 'dur': 2.1, 'text': '16 SUNRISES A DAY', 'anim': 'flash'}],
 'target_s': 34,
 'target_from': "the median length of 5 outlier shorts seen by find 'space facts' on 2026-10-21 (20-52 s; 7 loops under 12 s left "
                'out)',
 'music_db': -19,
 'caption_opts': {'y': 1300}}

# ---------------------------------------------------------------- topn (football R1 countdown, withheld #1): CC / CC0 Commons photos + a CC BY drone
# flight - no broadcast footage; rank cards (shortdevices), ring / scribble / harrow, the bed stops on the guess question; list fallback length 35 s
TOPN_SCRIPT = '# The 4 strangest football pitches in Europe (test: topn format, CC / public-domain photos + a CC BY drone flight; no niche measured -> list fallback 35 s)\n# Sources to check: Henningsvaer Stadion (Lofoten, Norway, ~68 N), Estadio Municipal de Braga (built in the Monte Castro quarry for Euro 2004,\n# Souto de Moura), Eidi football ground (Eysturoy, Faroe Islands), Ottmar Hitzfeld Stadium in Gspon (~2,000 m, car-free, Staldenried-Gspon cable car).\nThese four football pitches are the strangest in Europe. Number one, you can only reach by cable car.\nNumber four, Henningsvær.\nIn Norway, above the Arctic Circle, this pitch sits on a bare rock island. So if you miss the goal, the ball goes for a swim.\nNumber three, Braga.\nPortugal built this stadium inside an old granite quarry. But behind one goal, there are no seats. Just solid rock.\nNumber two, Eiði.\nOn the Faroe Islands, this pitch sits right on the edge of the North Atlantic. So one wild kick, and the ball is gone.\nNumber one sits two thousand metres up a Swiss mountain. No car can get there, so the players arrive by cable car.\nCan you guess the village? Write it in the comments.\n'

TOPN = {'format': 'topn',
 'topic': 'The 4 strangest football pitches in Europe',
 'caption': 'bounce',
 'layout': 'track',
 'music': 'gen',
 'title': "4 Football Pitches That Shouldn't Exist",
 'watermark': None,
 'drop': None,
 'emph': ['strangest', 'cable', 'Arctic', 'rock', 'swim', 'quarry', 'seats', 'Atlantic', 'gone', 'thousand', 'mountain', 'village'],
 'shots': [{'at': 'These', 'src': 'pool/sdf_fpv.mp4', 'in': 19.6},
           {'at': 'Number', 'src': 'pool/cable.jpg'},
           {'at': 'In Norway', 'src': 'pool/henn_a.jpg'},
           {'at': 'this pitch', 'src': 'pool/henn_d.jpg'},
           {'at': 'So if', 'src': 'pool/henn_c.jpg'},
           {'at': 'Portugal', 'src': 'pool/braga_d.jpg'},
           {'at': 'granite', 'src': 'pool/braga_c.jpg'},
           {'at': 'But', 'src': 'pool/braga_e.jpg', 'pre': 'crop=iw*0.42:ih*0.42:iw*0.3:ih*0.12,'},
           {'at': 'On the Faroe', 'src': 'pool/eidi_b.jpg'},
           {'at': 'this pitch#2', 'src': 'pool/eidi_c.jpg'},
           {'at': 'So one', 'src': 'pool/eidi_a.jpg'},
           {'at': 'two thousand', 'src': 'pool/gspon_d.jpg'},
           {'at': 'No car', 'src': 'pool/gspon_b.jpg'},
           {'at': 'players', 'src': 'pool/cable.jpg', 'zoom': [1.12, 1.25]},
           {'at': 'Can you', 'src': 'pool/gspon_a.jpg', 'zoom': [1.0, 1.1]}],
 'devices': [{'type': 'rankcard', 'at': 'Number#2', 'until': 'In', 'n': 4, 'item': 'Henningsvær', 'of': 4},
             {'type': 'ring', 'at': 'bare', 'dur': 1.2, 'x': 540, 'y': 1150, 'r': 190, 'dash': True},
             {'type': 'rankcard', 'at': 'Number#3', 'until': 'Portugal', 'n': 3, 'item': 'Braga', 'of': 4},
             {'type': 'scribble', 'at': 'Just', 'dur': 1.0, 'x': 330, 'y': 1330, 'rx': 250, 'ry': 140},
             {'type': 'rankcard', 'at': 'Number#4', 'until': 'On', 'n': 2, 'item': 'Eiði', 'of': 4},
             {'type': 'harrow', 'at': 'edge', 'dur': 1.4, 'x': 600, 'y': 1460, 'angle': 90, 'len': 230},
             {'type': 'rankcard', 'at': 'Number#5', 'until': 'two', 'n': 1, 'withheld': True, 'kicker': 'GUESS WHERE?', 'of': 4}],
 'music_db': -18,
 'music_stop': 'Can you'}

DEMOS = {
    "fact": {"slug": "shorts_demo_fact", "script": FACT_SCRIPT, "voice": "en-US-AndrewNeural", "rate": "+0%", "shorts": FACT,
             "films": [("4nGhu6kSt8E", "hole_b"), ("6XOCSyJ2kwA", "flyby"), ("seBFXKn8MyA", "ice_a"), ("TMh9BTBQ8Yc", "clouds_seat")]},
    "commentary": {"slug": "shorts_demo_commentary", "script": COMMENTARY_SCRIPT, "voice": "en-US-AndrewNeural", "rate": "+0%",
                   "shorts": COMMENTARY,
                   "films": [("ldSkYpqiX1s", "hammer_hd"), ("Ilifg26TZrI", "moon"), ("DJwzN5IUztk", "feather_a"), ("6w5nvM4sG60", "feather_c")]},
    "comm2": {"slug": "shorts_demo_comm2", "script": COMM2_SCRIPT, "voice": "en-US-AndrewNeural", "rate": "+0%", "shorts": COMM2,
              "sources": [("fall", "https://www.youtube.com/watch?v=8D1-LEriqPc")]},
    "text": {"slug": "shorts_demo_text", "script": None, "shorts": TEXT,
             "sources": [("hammer", "https://www.youtube.com/watch?v=oYEgdZ3iEKA")]},
    "iss": {"slug": "shorts_demo_iss", "script": ISS_SCRIPT, "voice": "en-US-AndrewNeural", "rate": "+6%", "shorts": ISS,
            "commons": [('orbit5', 'File:Five Minutes in Orbit (154728).webm'),
 ('exercise', 'File:How Do Astronauts Exercise in Space? (jsc2025m000002).webm'),
 ('earth2013', 'File:NASA - Earth from Orbit 2013.webm'),
 ('sunrise', 'File:Sunrise To Sunset Aboard The ISS.ogv'),
 ('flyover', 'File:Time-lapse Earth Flyover from NASA Astronaut in Space.webm'),
 ('holiday', 'File:Space Station Astronauts Offer Holiday Greetings – Monday, December 22, 2025 (jsc2025m000043).webm')]},
    "topn": {"slug": "shorts_demo_topn", "script": TOPN_SCRIPT, "voice": "en-US-AndrewNeural", "rate": "+6%", "shorts": TOPN,
             "commons": [('sdf_fpv', 'File:Stade de France FPV.webm'),
 ('cable', 'File:Luftseilbahn Staldenried-Gspon.jpg'),
 ('henn_a', "File:Stade d'Henningsvær.jpg"),
 ('henn_c', 'File:Henningsvar Stadion, looking north.jpg'),
 ('henn_d', 'File:Henningsvar Stadion, looking from southwest.jpg'),
 ('braga_c', 'File:Estádio Municipal de Braga 2021 (4).jpg'),
 ('braga_d', 'File:Estádio Municipal de Braga 2021 (7).jpg'),
 ('braga_e', 'File:Estádio Municipal de Braga 2021 (3).jpg'),
 ('eidi_a', 'File:Eiði football field.jpg'),
 ('eidi_b', 'File:Isthmus of Eiði, Faroe Islands.JPG'),
 ('eidi_c', 'File:Eiði 2026 08.jpg'),
 ('gspon_a', 'File:Football pitch in Gspon, Staldenried.jpg'),
 ('gspon_b', 'File:Gspon Fussballplatz.jpg'),
 ('gspon_d', 'File:Gspon 2025.jpg')]},
}
