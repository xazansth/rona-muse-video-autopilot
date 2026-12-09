# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Photo treatments ("photo fx", 2026-12-03): the geometry, the stylesheet and the drawing (the chooser is studio/photofx.py).

A treatment is a designed way of showing ONE photo for the length of its shot instead of the plain full-frame picture with its
move: frame (a framed card on a dark grid, a short caption under it), print (a paper print over the photo's own blurred copy),
twoup (this photo beside the previous shot's on a tinted grid, a label each), nametag (a portrait in a rounded frame with the
spoken name on a tag), bignum (one huge spoken number over the dimmed, still moving photo), stack (2-3 tilted cards: this photo
on the photos of the shots before it), spot (the still moving photo dimmed but for a soft circle on its one face) and circle (a
round crop on the face over a two-tone background of the plan's own colours). Three small see-through types sit on the photo
that keeps its move: chip (a plate in a top corner with the spoken number and its unit), title (1-3 heavy words low-left beside
an accent bar) and namebar (the spoken name on a plate that opens from an accent spine, low on the portrait). The cards on the
grid (frame, twoup, stack, circle) may stand on another STAGE made from the plan's own colours (light paper, a tinted grid), and
a twoup may be two tilted prints. Everything else stays PLAIN.

WHAT IS READ (nothing is written to plan.json here):
  plan["photofx"] = {"v": 1, "seed", "profile": "lite" | "full"}   the record plan_gemini.finish writes; no profile = lite
  shot["photofx"] = {"type", "by", "fit", "v": {"tilt", "enter"}, "text": {...}, "pair": {"id", "file"}}   the chooser's pick
      (v2: stack "v": {"tilt"} + "pile": [{"id", "file"}, ...] oldest first; circle "v": {"lean"}; a spot reads shot["movement"];
      v3: chip "v": {"corner": "tr" | "tl"}; namebar "v": {"side": "l" | "r"}; twoup "v": {"style": "prints"}; frame / twoup /
      stack / circle "v": {"stage": "paper" | "tint"}; a chip, a title and a name bar read shot["movement"] over a face)
      text: frame / print / circle {"cap"}; twoup {"l", "r"}; nametag / namebar {"name", "at"}; bignum / chip {"num", "unit", "at"};
      title {"cap", "at"} (at = seconds from the shot's start). Text is shown UPPERCASE through html.escape with dir="auto" - never
      made up, never cut here.
  plan["da"] accent / background / text (# + 3 / 6 / 8 hex, else #F5A524 / #0B1220 / #FFFFFF) -> --pa / --pb / --pt.
      A card on a stage carries the stage's accent / ground / ink in the same three, + its grid lines (--pl, --pm) and vignette
      (--pw); a chip, a title and a name bar add their plate and its hairline (--pk, --ph), their ink (--pi, --pj), the accent made
      readable on the plate (--ps) and the type's shadow (--pd).

  layout(pick, info, info_b=None, text_ok=True, move=None, dur=4.0) -> the boxes, sizes and crop positions (pure numbers; the chooser's dry draw)
  draw(ctx, t0, dur, shot, entry, root, plan)   -> the type drawn: ONE wrapper <div id="phx<id>" class="clip tpl phx phx-<type>">
      on track 12 over the untouched base still, its timeline calls, its own small pictures hf/media/phx<id><tag>.jpg
  THEME = {"css", "faces"}                       the sheet hf_build puts on a page once (mctx.borrowed), only when one was drawn
  stages(plan), tag_fit(info)                    for the chooser: the stages a plan's colours carry (dark first) / a face the
      name-tag card shows well

THE NUMBERS (1920x1080; no text or box edge below y 860: the subtitles; 40 px from every side):
  frame    card of the picture's aspect (1.2-2.1) inside 1240x698, centre (960, 440) with a caption / (960, 500) without, border
           3 px, radius 6, tilt +-1.2; in 0.5 s power3.out from the left / right / below; caption at y 812 (44 px) 0.35 s later
  print    paper #f4f1ea, 16 px margin (64 px under a caption), the picture WHOLE in 560x700 / 720x640 / 980x620 by its aspect,
           centre (960, 452), tilt +-2.5, falls in 0.6 s back.out(1.4); the caption (34 px) is part of the paper
  twoup    two 820x512 cards, centres (500, 440) and (1420, 440), -1 / +1 degree, a 2x420 accent divider at x 959, labels at y 730
  nametag  frame 560x640, radius 24, centre (960, 420), the biggest face 243 px high with its centre at (280, 280); the name on an
           accent tag at y 740-812 that opens 0.2 s before the name is said
  bignum   scrim rgba(5,8,15,.62), the number at y 430 (300 / 240 / 190 px by its length), the unit at y 610 (64 px), 0.25 s
           before the number is said; no card, no picture of its own, the same on both profiles
  stack    the top card 900x562 at (1080, 480) tilted +-2 over one card 800x500 at (640, 400) turned 4.5 the other way - or at
           (960, 480) over two 760x476 cards at (560, 400) / (1360, 390) turned -5 / +4 (all mirrored with the tilt's sign); the
           under cards slide in from their side (0.4 s power3.out, 0.22-0.25 s apart), the top one drops on last (0.45 s back.out)
  spot     a scrim rgba(5,8,15,.66) that never moves, with a round hole on the face: its radius = 0.62 x the subject box at its
           largest + half the way the photo's own move carries it, an 80 px soft edge, a 3 px accent ring; it closes on the face
           0.35 s in (0.5 s). Refused when that move carries the face more than 40 px or grows it more than 12 % (a drifting
           push, a tilt, a pan, no still move), or the hole is under 180 / over 400 px; no picture of its own, both profiles alike
  circle   a 640 px disc at (960, 420) with a caption / (960, 450) without, cropped square on the face (3.4 x its height, the
           centre a quarter face lower), a 6 px accent ring 672 px wide; the stage = the plan's background and the same colour moved
           20 % toward its accent, split on a line leaning +-10 degrees; in 0.5 s back.out(1.4), the ring 0.2 s later
  chip     a plate in a slot 72 px from the top and 96 px from its side (top right; "corner": "tl" = top left), 168 px wide at
           least: the number in 'Mont' 900 at 96 / 80 / 64 px (to 4 / 6 / 9 characters; past 340 px: refused), a 4 px accent rule
           and the unit ('Mono' 700, 24 px) under it. The plate slides into its slot 0.2 s before the number is said (0.34 s
           expo.out), the number rises in its mask 0.1 s later, then the rule and the unit; no picture of its own
  title    1-3 words in 'Mont' 900 at 104 px (88 px when the line would pass 880 px; still wider: refused), from x 124, the
           baseline on y 840, an 8 px accent bar as high as a capital at x 96, over a shade that darkens the lower third (from
           y 720, no edge); the shade comes 0.4 s before the first word is said, each word rises out of its mask 0.067 s after
           the one before (0.42 s expo.out); no picture of its own
  namebar  a 10x100 accent spine at x 96, y 740 ("side": "r" = at x 1814) and beside it an 88 px plate as wide as the name
           ('Mont' 800 at 56 / 48 / 40 px - the first that fits 760 px; none: refused): the spine grows 0.25 s before the name
           is said, the plate slides out of it, the name rises in its mask. Refused unless the picture has exactly one face and
           that face stays in the frame and 24 px clear of the bar through the photo's own move (a tilt, a pan, no still move:
           refused); no picture of its own
  A chip and a title on a picture with a face are refused the same way when a face would come within 24 px of them.
  stages   "v": {"stage"} on a frame / twoup / stack / circle. paper: the ground = the plan's text colour moved 6 % toward its
           accent and 10 % toward its background, the ink = its background (grid lines of 96 and 24 px in 12 % / 5 % ink), the
           card's border and its flat shadow in ink; tint: the ground = the plan's background moved 24 / 18 / 12 % toward its
           accent (the most whose text still reads 7:1). On either the accent is moved toward the ink until it reads 3:1 on the
           ground, and a two-up has no tint layer of its own. A stage the colours cannot carry (stages()), any other value: the
           dark grid, byte for byte as without the key
  prints   a twoup with "v": {"style": "prints"}: each picture WHOLE inside 800x500 on its own #f4f1ea paper (16 px margin),
           64 px apart about x 960, centres at y 428 / 452, turned -3.2 / +2 degrees; the left one falls in first (0.5 s), the
           right one 0.3 s later (0.6 s back.out(1.4)); no divider; a label at y 772 under each paper, never wider than the two
           centres are apart less 40 px
  A picture is never drawn above stillmotion.MAX_UP (1.15 x its own pixels) at its largest scale, the hold included.
  A card is made a little smaller than its box when its tilt and its hold would carry a corner past y 860 or the 40 px margin.

THE TYPE: the family every motion page already declares - 'Mont' (motion.font_css(): the bundled Montserrat files, weights
500-900), first in both stacks, so a treatment looks the same on every PC and on a cloud box; no face of its own is declared
(THEME["faces"] is empty: a family named 'Montserrat' would also change the base subtitle font on the pages that drew one).

PROFILES: lite (8 GB PC, no NVIDIA) = no hold tween at all and flat shadows - after its entrance the frame is still, so Fast
export stores one picture; full = soft shadows and a slow linear hold to the cut (card x1.035, print x1.03 + 0.8 degree,
two-up and stack x1.025, name frame and circle x1.03, the print's backdrop x1.08). The geometry is the same on both. The
see-through types (bignum, spot, chip, title, namebar) have no hold and are drawn the same on both.

SEEK-SAFE: only tl.to / tl.fromTo with literal numbers, selectors by id; no stagger, repeat, delay, onUpdate, CSS animation,
blur or blend rule, no clock, no random. The blurred backdrop is a small pre-made JPEG. No exit: it holds to its cut. A plate, a
number or a word that slides in later stands at opacity 1 outside its slot / mask (xPercent / yPercent) from its first tween on
and its markup hides it before (opacity:0): a seek to any frame shows the right picture.

THE SKIN (generation 4, 2026-12-06): a pick may carry "v": {"skin"} - the member's own colours, written by photofx._skin_of
when the image engine is on (this module reads no switch: it draws what the pick's keys ask for). Its keys, every colour
"#rrggbb": ground (the ground a card stands on, kept as the style has it; the bed's wash), ink (text on it), accent ("" = the
style has none: the ink plays its part), tint ("" or the second stage), paper / paper_ink (a print and its caption), plate /
plate_ink (a chip, a name bar, the title's shade), dim / dim_a / dim_ink (the big number's scrim, its alpha, the number; the
spot's scrim), shade (every drop shadow, the stack's veil), and only where the style's own stage shows one: grid (px),
vignette (1), offset (the name tag's hard offset shadow). _skin(pick) checks it and re-measures its texts (4.5:1; through a
plate or a scrim over a black and over a white pixel; a title's words through its shade, 3:1): one that fails is refused
(PhotoFxSkip), in layout already. A title's words are the lighter of plate / plate_ink, its shade the darker. It is drawn
with inline values and the wrapper's --pa / --pb / --pt only - static, so seek-safe - and the sheet has no rule for it: a pick
without the key is drawn exactly as shipped. A face of a pick may now be the page's own 'Mont' at the style's weight.
One refusal reads the plan's record, not a pick: in a video generation 4 picked ("gen" 4 or more) a shot the page builder
marked "_held" - an earlier template stays on over it - draws no treatment, so the two never share the same seconds.

THE FRAME'S OWN LOOKS (release 1.1, 2026-12-06): a frame may carry "v": {"dress"}, "side" or "tone" (DRESS); a pick without
it, or with another value, is laid out and drawn exactly as shipped. SIDE: the photo as a panel that bleeds off the top and one
side (v.enter "right": the right, else the left), 1114 x 830 with a caption and 1344 x 830 without, cut to its aspect around the
subject (refused where the subject box or a face would be cut, or pushed out of view at the look's largest scale - REPAIR 1),
a 6 px seam in the accent made readable on the ground, the frame's own stage beside and under it, the caption in up to three
lines in the free column. It slides in from its side (from above in a drop style; an ease of its own that never overshoots, so
its bleeding edges never show the ground); on the full profile its picture pushes in to x1.035 inside it. TONE: the photo full
screen, cut around its subject as the side panel's is (at x1.06), made once as a JPEG in the stage's own colours (its darker
end moved toward black, then its lighter one toward white, until they read 7:1) - never on a picture with a face.
Bare, the whole screen is toned and the subtitles sit on it as on any photo; with a caption it fades into the ground from half
its height (solid from 70 %, the caption on that ground where a frame's is), and it is refused when the photo's subject would
reach the fade. It settles from x1.06 to x1.035; on the full profile it pulls back to x1.0. (Round 3) A toned photo only where
it takes nothing away: a picture with little colour of its own (colour_of under TONE_GREY - an archive print); a colour photo is
never toned (draw refuses it too). BED (round 3): the whole photo, sharp, straight and borderless, at most BED_WIDE px wide and
never enlarged past its own pixels, a little above the centre, lying on a soft copy of itself that fills the screen (made once as
a JPEG: blurred, then mixed toward the stage's ground - a dark bed in a dark style, a light one in a light style); a hairline in
the accent made readable on that ground runs round it, the caption sits where a frame's does. The bed is there at the cut and
the photo comes in on it as a frame does, never turned; on the full profile the bed drifts slowly sideways while the photo
stands. ROOM (release 1.3, 2026-12-07): the whole screen is ONE picture made once (_room_pic): the stage's ground, the room's
four edges in its ink and, on a dark ground only, a fine floor grid in it, fading away from the screen (ROOM_FADE; repair 4: a
light ground's floor stays clean, its dark ink draws no floor lines - ROOM_LINE), the screen's own light soft on the floor under
it (ROOM_SPILL: a blurred mirror of the picture's lowest strip, so every room carries its own photo's colours; on a light ground
it mostly reads as a soft shade), the photo as the room's back wall turned ROOM_YAW degrees (its near side: v.enter "right", else
the left), a hairline in the ink, a foot line in the accent made readable, a vignette only where the style's own stage shows one.
The screen takes the photo's own shape between ROOM_A's two numbers. Refused: a caption, a face, a picture
taller than ROOM_TALL, one enlarged past MAX_UP at ROOM_IN, a cut that would not hold the subject. At the cut the photo fills the
frame: the picture is drawn at the layout's "from" scale (ROOM_FILL over the exact cover) and pulls back to ROOM_HOLD in ROOM_T s
with an ease of its own (a style's spring would show the wrapper); full: the pull-back goes on to 1.0 until the cut; lite: it
stands. The picture is made at ROOM_IN, the scale the sharpness rule reads: the page enlarges it only while the entrance moves.
Every look uses inline values only: no rule in the sheet, no filter, no blend.

TEXT BEATS (release 2.0, 2026-12-07): a pick of a shipped type may carry "beats" = {"v": 1, "kind", "verb", "list": [{"r",
"i", "w", "t", "e"}, ...], "out"} - 2 to 6 spoken words, each with its word index and its start and end from the shot's start,
and "out", when the text leaves (null: with the cut). Two kinds, one row each of BEAT_TABLE (its type, verbs, roles, layout,
markup and timeline): a numeral (type chip: a big number in the style's display face that counts onto its word - or slides,
or fades in whole - its unit in OUTLINE letters, the letters' outer edge drawn through an SVG mask in one ink, their inside
filled with the other ink at UNIT_FILL, over a flat dim in the dark ink) and a stamp (type title: the date's words step onto a
plate in the accent, the place is typed onto a strip letter by letter, a cursor at its end). The numeral stands low in a
corner (the less covered by the picture's subject; a face refuses a zone and sends it up), the stamp high on the left (low on
the left when a face is there). (repair 2) A unit beside its number stands on the number's baseline; a light number drawn
straight on the photo has a soft dark edge (NUM_EDGE); nothing scales a letter (a wipe moves a holder and its cell against
each other). Each word arrives on its own word (an entrance starts BEAT_LEAD before it;
a count ENDS on it; a typed letter starts on it) and the text LEAVES at "out" (BEAT_EXIT). A line is cut into CELLS that
stand side by side at measured places (_cells): one element a word or a letter, numbered ids phx<id><letter><n>. Each element
has at most ONE fromTo (its entrance); an exit and a blink are a tl.to, never before that element's entrance; the group and
the last cursor carry opacity:1 and only tl.to. Lite and full are the same page text. beat_calls is the timeline as data: the
drawer writes it, the timing report reads it. A pick WITHOUT the key is laid out and drawn by the shipped branches, byte for
byte; a "beats" that is not as above is refused ("the text beats cannot be read").
THE SWITCH: RONA_PHOTOFX (studio/flags.py photofx(), default ON); off = draw refuses and the page is today's.
FALLBACK: layout and draw raise PhotoFxSkip (.plain = one plain sentence); draw turns every other error into it, appends nothing
and removes the pictures it made. hf_build then leaves the plain photo with its move, and notes the skip in hf/photofx.json."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import html, math, os, re, unicodedata

W, H = 1920, 1080
SAFE_Y = 860                      # no treatment text or box edge under this line (the subtitles: .cap bottom 92 px, 78 px type)
MARGIN = 40                       # px kept free on every side
TYPES = ("frame", "print", "twoup", "nametag", "bignum", "stack", "spot", "circle", "chip", "title", "namebar")
OPAQUE = ("frame", "print", "twoup", "nametag", "stack", "circle")   # the cards: an opaque stage to the cut (the others are see-through)
STAGED = ("frame", "twoup", "stack", "circle")                       # the cards whose stage a pick may change (v.stage: paper / tint)
VEIL = '<div style="position:absolute;inset:0;background:rgba(8,10,14,.24)"></div>'    # over a pile's lower cards: a flat veil, no filter
ACCENT, BACK, TEXT = "#F5A524", "#0B1220", "#FFFFFF"       # when plan["da"] has no valid colour
HOLD = {"frame": 1.035, "print": 1.03, "twoup": 1.025, "nametag": 1.03, "bignum": 1.0,   # the largest drawn scale (full profile)
        "stack": 1.025, "spot": 1.0, "circle": 1.03, "chip": 1.0, "title": 1.0, "namebar": 1.0}
SPOT_DRIFT, SPOT_GROW = 40.0, 1.12   # a spot never moves: the photo's own move may carry the face this many px / grow it this much
SPOT_PAD, SPOT_R, SPOT_FEATHER = 0.62, (180, 400), 80   # the hole's radius / the subject box's side, its limits (px), its soft edge
DISC = 640                        # px: the circle's diameter
FACE_PAD = 24.0                   # px a face stays away from a chip / title / name bar through the photo's own move
PRINT_TURN = 0.8                  # degrees the print turns on during its hold (full profile)
DRESS = ("side", "tone", "bed", "room")   # (2026-12-06, release 1.1) a frame's own looks, v["dress"]: any other value is the
#                                   shipped frame. (2026-12-07, release 1.3) "room": a photo in a drawn room
SIDE_W = {True: 1114, False: 1344}   # the side panel's width with / without a caption (58 % / 70 % of the width: the column
#                                      beside it holds the caption in up to three lines, or shows the stage)
SIDE_H = 830                      # its height from the top edge: it bleeds off the top and one side; the stage under it keeps the
#                                   subtitles' band (nothing in it scales: its picture pushes in INSIDE it)
SIDE_PAD, SIDE_LH, SIDE_LINES = 64, 56, 3   # the caption column: 64 px from the seam, lines 56 px apart, at most 3 of them
SEAM_W = 6                        # the accent seam on the panel's inner edge (px)
TONE_IN = 1.06                    # the toned photo comes in at this scale (its largest), rests at HOLD["frame"]
TONE_FADE = (0.50, 0.70)          # a captioned toned photo's ground: none above 50 % of its height, solid from 70 % (under the
#                                   caption at any scale: 216 + (756 - 216) x 1.06 = 788 < 812)
TONE_CUT, TONE_FLOOR = 1, 7.0     # autocontrast's cut (% each end); its darkest and lightest ends at least this contrast
TONE_GREY = 25.0                  # (round 3) a toned photo only on a picture whose colourfulness (colour_of) is at most this. WHY: the
#                                   tone redraws a picture in two or three colours - right for an archive print, a filter on a colour
#                                   photo (the owner's sheet: a blue sky with red flags and a blue sea became one gold wash). Settled
#                                   on the test video's own pictures: its archive harbour print 17.8, an aged painted print 23.1 -
#                                   toned; a faded colour photo of a deck 27.2, its rigging under a blue sky 39.9, a figurehead 40.2,
#                                   a blue sea 70.6 - never (Hasler and Suesstrunk call under 15 "not colourful", 15-33 "slightly")
BED_WIDE = 1440                   # (round 3) the bed's photo: at most 3/4 of the screen's width, the whole picture (it never crops)
BED_BAND = {False: (60, 850), True: (60, 780)}   # the band the photo is centred in and stays inside, top to bottom: bare, 60 px
#                                   under the top to 10 px over the subtitles' line (SAFE_Y) - a little above the screen's centre
#                                   (at 40 px the photo read as pushed against the top); with a caption, down to 32 px over the
#                                   frame's caption line (y 812)
BED_UP = 1.0                      # its photo is never drawn larger than its own pixels: a sharp photo on a soft bed is the look - an
#                                   enlarged one would read as soft as its bed (the picture is too small: the plain frame keeps it)
BED_PX, BED_BLUR, BED_COLOUR, BED_MIX = (480, 270), 14, 0.9, 0.55   # the bed's picture: the photo fitted to 480 x 270 (shown at
#                                   2112 x 1188, a soft picture needs no more), its colour x0.9, blurred (radius 14 px there - about
#                                   60 on the screen: no edge of the photo is left in it, so the subtitles' band stays calm), then 55 %
#                                   of the way to the stage's ground: the sharp photo stands clear of it, and it still reads as the
#                                   photo's own colours (at 62 % and x0.85 it read as a grey gradient on the test video)
BED_LINE = 2                      # px: the hairline round the photo
BED_DRIFT = 40                    # px the bed drifts sideways over the shot on the full profile (.phx-bed overhangs 96 px a side)
ROOM_YAW = 14.0                   # (2026-12-07, release 1.3) a photo in a drawn room - the degrees the camera is turned from the back
#                                   wall: channel E's own number. At 20 a level line slopes 3.2 degrees and a face would be squeezed
#                                   20 %; at 8 the far side is 92 % of the near one and the shape reads as a mistake. At 14 the far
#                                   side is 0.855-0.888 of the near one and a level line slopes 2.3 degrees
ROOM_DEPTH = 2400.0               # units: the camera's distance from the back wall, and the pinhole's focal length (the mock's room)
ROOM_WALL = 790.0                 # units: the back wall's height; its width is this x the screen's aspect
ROOM_A = (1.45, 1.90)             # the screen's aspect is the picture's own inside this range (no forced crop): 1.45 keeps a 3:2
#                                   photo and a 1.468 one whole, 1.90 is the mock's wall
ROOM_TALL = 1.30                  # a picture taller than this is refused; between it and ROOM_A[0] at most 10.3 % of its height is cut
ROOM_W = 1400                     # px: the widest screen's width (aspect 1.90). At 1440 its foot line would fall under y 860 at rest
ROOM_CY = 452                     # px: the eye line - the screen's upright centre and the origin of every scale. The widest screen
#                                   then stands between y 55.1 and 855.1 at ROOM_HOLD (40 px under the top, over the subtitles' 860)
ROOM_IN = 1.10                    # the scale the picture is MADE at, and the scale the sharpness rule reads (_up_check): the room
#                                   rests at ROOM_HOLD or under it, so the page never enlarges the picture while it rests or drifts.
#                                   In the first third of a second of the entrance the page DOES enlarge it (1.5 to 1.67 times at the
#                                   cut) while it moves fast: intended
ROOM_HOLD = 1.03                  # the scale the room RESTS at when its entrance ends: lite stands there, full pulls back on to 1.0,
#                                   slow and linear, ending on the cut (one move that never turns, as the toned photo's). The
#                                   layout's bounds are taken at this scale
ROOM_FILL = 1.02                  # the margin over the exact cover scale at the cut: no ground, line or hairline in the first frame,
#                                   whatever the rounding
ROOM_T = 0.8                      # s: the entrance - the photo fills the frame at the cut, then the view pulls back and the room
#                                   appears round it (channel K's shrink from the full frame, made of the ONE picture)
ROOM_RAYS = 19                    # floor lines from the screen's lower edge toward the viewer: 20 equal parts of the wall's width.
#                                   (Repair 2, 2026-12-07) 9 -> 19: a fine grid reads as a texture of the stage (the study's channel K:
#                                   a fine, dim grid); the built 9 with 3 cross lines read as the big tiles of a showroom on every sheet
ROOM_RINGS, ROOM_STEP = 7, 130.0  # cross lines on the floor, ROOM_STEP units apart from the wall. (Repair 2, 2026-12-07) 3 at 300 ->
#                                   7 at 130: as close as the rays, so the cells stay near square; the seventh crosses the frame's
#                                   lower edge at the near side
ROOM_LINE = (0.14, 0.0)           # the floor lines' share of the ink: a light ink (on a dark ground), a dark ink. A light line on dark
#                                   reads stronger than a dark line on light, so two numbers (the mock's 0.32 / 0.28 was the loudest
#                                   thing in the frame). Repair 1 took the dark ink one step down (0.24 -> 0.20) and the floor still
#                                   read as tiles: the cause was the grid's SIZE (9 x 3 big cells, 3 px lines), not its strength.
#                                   (Repair 2, 2026-12-07) 0.18 / 0.20 -> 0.14 / 0.16: more lines, so each is dimmer.
#                                   (Repair 4, 2026-12-07) a dark ink 0.16 -> 0: on a light ground the same fine grid in a dark ink
#                                   read as tile grout on every sheet (a tiled showroom; a cardboard box with a tiled floor), and at
#                                   7 % too. A light studio carries no floor pattern: a soft shade grounds the picture. So a dark ink
#                                   draws no floor lines (the loops are skipped) and keeps the room's four edges, the hairline, the
#                                   foot line and the screen's own shade on the floor. On a dark ground the grid reads as a stage
ROOM_EDGE = (0.30, 0.34)          # the room's four edges (where two walls meet), the same order: a little stronger than the floor.
#                                   Repair 1: the dark ink 0.44 -> 0.40 with the floor (not the cure, as above). (Repair 2,
#                                   2026-12-07) 0.34 / 0.40 -> 0.30 / 0.34: still a step over the dimmer floor
ROOM_HAIR = 0.55                  # the hairline's share of the ink: a pale photo edge never melts into a light wall
ROOM_PX = (2, 2, 6)               # px: a floor line or a room edge, the hairline, the foot line in the accent (the side panel's
#                                   SEAM_W). (Repair 2, 2026-12-07) a line 3 -> 2 px: 3 px is too heavy for a fine grid; drawn at
#                                   twice the size and reduced, at 14-16 % of the ink a 2 px line does not crawl
ROOM_FADE = (520.0, 0.12, 1.5)    # (repair 2, 2026-12-07) the floor's lines and the room's edges fall away from the screen: a line d
#                                   px from the screen's box (grown by 12 px) keeps fmin + (1 - fmin) x max(0, 1 - d / D) ** g of
#                                   its strength - (D, fmin, g). Near the screen the grid is there, toward the frame's edges it is a
#                                   texture only; the hairline lies inside the grown box and keeps its full strength
ROOM_SPILL = (0.26, 0.18)         # (repair 2, 2026-12-07) the screen's own light on the floor under its foot, its strongest share: a
#                                   light ink (on a dark ground), a dark ink. The room is lit by its screen, so every room carries its
#                                   own photo's colours on its floor (two rooms in one video are no longer the same box)
ROOM_SPILL_D, ROOM_SPILL_B = 240, 44   # (repair 2, 2026-12-07) px (screen px; x ROOM_IN in the picture): how far that light reaches
#                                   under the foot, and its blur's radius - soft, a light and never a mirror
ROOM_VIG = 0.30                  # the corners' share toward the shade - only where a vignette is drawn (the house; a skin with one)
ROOM_SS = 2                       # the line masks and the screen's mask are drawn at twice the size and reduced (PIL draws no smooth
#                                   line)
# (2026-12-07, release 2.0) TEXT BEATS: words that come on the narrator's words and leave with their sentence (a pick's "beats")
BEAT_V = 1                        # the format's version (photofx writes the same number)
BEAT_EXIT = 0.20                  # s: every exit's length (the mock; the study's exits run 0.15-0.3 s). photofx reads PD.BEAT_EXIT
BEAT_LEAD = 0.08                  # s: an entrance starts this long before its word, so most of its move is done ON the word
BEAT_SYNC = 0.10                  # s: the report's limit between a beat and its word; a typed word that would start later than this
#                                   after its own word is not typed: the strip steps on word by word
BEAT_CALLS = 72                   # the most timeline calls of one beat pick (a 30-character strip, 3 plate words, cursor, exit: 39)
NUM_PX = (200, 168, 136)          # px: the number's size for up to 4 / 6 / 9 characters (x the face's factor): 2.1 x the chip's
NUM_ROOM = 860                    # px: the numeral's widest block - 45 % of the frame, the chip's own share doubled
UNIT_K = (0.50, 0.44)             # the unit's size as a share of the number's: beside it / under it (the mock: 100 and 88 px at 200)
RING_PX = (6.5, 4.0)              # px: the unit's outline ring at 100 px of unit size (scaled with it), and its least: under 4 px a
#                                   ring breaks up. In the ink colour: the judges called a thin outline in the accent the muddy half
UNIT_FILL = 0.6                   # (repair 1) the unit's letters filled with the OTHER ink at this opacity, under the ring: a ring
#                                   alone (light, hollow) was lost on white cloud and on a light style's washed water. The storyboards
#                                   the judges scored fill them (the own: a dark shade through the letters; the light: a black ring,
#                                   white letters); the photo still shows through at 40 %
UNIT_TRACK = 0.08                 # (repair 1) the unit's tracking (em): the storyboards' number. At 0.02 em the rings of
#                                   neighbouring letters ran into one sticker-like outline on the frames (T into O, O into N);
#                                   the build looked worse than the storyboard there, so its number wins
NUM_EDGE = ((0, 0, 3, 0.75), (0, 4, 24, 0.70))   # (repair 2) the light number's dark edge in the bar and under forms: shadows
#                                   (x px, y px, blur px, the dark ink's alpha) - a tight one that draws its rim, a soft one round
#                                   it, as the storyboard the judges scored shades its white number. Seen on the owner's sheet: the
#                                   white number over pale haze read late even under the 0.45 dim. A shadow, not a box: no stroke,
#                                   no filter. Drawn on a still copy of the final number under the digits (_page_numeral). On the
#                                   frames a first try at alphas .55 / .60 (blur 4 / 22) still left the rim faint on the bright
#                                   photo's cloud; .75 / .70 draws it and stays a soft shade on dark water
EDGE_IN = 0.15                    # s: (repair 2b, the reader) a count's soft edge comes in over the count's last EDGE_IN s only,
#                                   power2.in, full on the word. Brought in over the whole count, its dark copy of the FINAL
#                                   digits stood under white ones still rolling past it - a doubled, smeared number on a bright
#                                   photo. GSAP's power2 is a cube: the copy's opacity x the farthest column's distance from its
#                                   digit peaked near 37 px over the whole second; over the last 0.15 s it stays under 0.2 px
INK_SLACK = 0.02                  # em: (repair 2c, the reader's C1 and the sweep) how far a digit that can ROLL, or the number's own
#                                   ink, may pass the line the box measures from before the box takes it. Old-style figures pass it
#                                   (Cormorant's 3, 4, 5, 7, 9 hang 0.26-0.28 em under the baseline and its 6 and 8 rise over the
#                                   cap line; Playfair's tails 0.14 em): the box of the final number alone let a rolling tail pass
#                                   under y 860, into the subtitles. A lining face's digits differ by their overshoot only (Inter
#                                   0.001 em, Bangers 0.014 em): under the slack its box is the one it had, to the pixel.
#                                   (repair 2d) The same slack for a digit past its mask's window (_lay_numeral's "wpad")
DIM_A = (0.25, 0.30, 0.45)       # the numeral's flat dim: on a dark picture (doc.dark >= 0.60) / else / on a bright one (doc.white
#                                   >= 0.25) - the judges' 25-35 %: the photo stays the picture. (repair 1, the plan's risk 6) the
#                                   bright step 0.35 -> 0.45: white words on white cloud under the own style's dim read 2.3:1 at
#                                   0.35 and 3.0:1 at 0.45 (study 2's D12 gives 0.52; 0.45 is the least that reaches 3:1 and keeps
#                                   more of the photo)
DIM_IN = (0.45, 0.25)             # s: the dim's linear ramp - with a count (study 2, D12) / before a whole or a sliding number
COUNT_S = 1.00                    # s: the count's length; it ENDS on the number's word
COUNT_EASE = "power2.out"         # (repair 1) the count's ease: power3.out left under 0.4 % of the roll for its last 0.25 s, so
#                                   the number stood still about 0.2 s BEFORE its word (seen on the frames). power2.out still rolls
#                                   visibly 0.2 s before the word and settles within a pixel about 0.06 s before it
ROLL_MAX = 12                     # the most digits one column passes
FACE_GAP = 60                     # px: a face keeps this far from a text beat's block through the photo's own move (addendum S2: a
#                                   face refuses a zone; the subject only chooses between the zones it leaves)
PLATE_PX = (64, 52)               # px: the stamp's plate (the date) in the display face, and its smaller step past PLATE_ROOM
STRIP_PX = (40, 34)               # px: the stamp's strip (the place) in the text face, and its smaller step past STRIP_ROOM. 40 px is
#                                   3.7 % of the height, over the study's smallest label: never under the smaller step
PLATE_ROOM, STRIP_ROOM = 700, 900  # px: the widest date and place line at the larger step
STRIP_APART = 48                  # (repair 1) the least difference in some channel (0-255) between the strip's ground and the
#                                   plate's: under it the two lines read as one block (the paper style: both its tan)
STAMP_CHARS = (30, 20)            # the most characters of the place and of the date as shown (spaces and commas counted): the
#                                   chooser's STAMP_CHARS4, held here too so a hand-made pick cannot pass them (plan 8.2 B8)
TYPE_CPS = (14.0, 28.0)           # letters a second: the study's typing band (the timing report's check)
TYPE_STEP = (0.036, 0.071)        # s: a typed letter's step, held inside that band at 3 decimals (the check's M5): 27.8 - 14.1 a second
CURSOR = (4, 0.33)                # the cursor: px wide, and s between its blinks (the sighting: 0.33 s on, 0.33 s off)
STEP_S = 0.034                    # s: a letter's own tween and a blink's - one frame at 30 fps and a hair: at most one frame shows a
#                                   letter half in (seen on the frames: the cursor before it half covered - one frame, not seen at speed)
# (2026-12-04, round three) a style's own look - read only from a pick's NEW "v" keys (shape, move, turn, face, ink, own):
CORNER = {"card": (0, 6, 20), "paper": (0, 2, 10), "face": (0, 24, 44), "tag": (0, 12, 36), "slot": (0, 14, 30), "plate": (0, 6, 44)}
PACE = {"brisk": 0.75, "even": 1.0, "slow": 1.3}  # a move's pace: every entrance's length and its offset from its anchor x this
EASE = {"snap": "expo.out", "smooth": "power3.out", "spring": "back.out(1.4)"}   # a move's ease, for the house entrance eases:
ENTRY = ("power2.out", "power3.out", "expo.out", "back.out(1.3)", "back.out(1.4)", "back.out(1.5)")
LOUD = re.compile(r"animation|transition|@keyframes|filter|mix-blend-mode|will-change", re.I)   # a stage rule that moves: "busy"
ADV_DISPLAY, ADV_TEXT = 0.80, 0.80   # a capital's advance / its size (Montserrat 600-900 as the page declares it: 'Mont' - on the wide side)
_HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})")
_SID = re.compile(r"[A-Za-z0-9_-]+")
_DISPLAY = "font-family:'Mont','Montserrat','Arial Black',sans-serif"   # 'Mont' = the family motion.font_css() declares on every page
_TEXT = "font-family:'Mont','Inter','Segoe UI',Arial,sans-serif"        # (weight 600 = Montserrat-SemiBold)

CSS = (
    ".phx{overflow:hidden}"
    ".phx div,.phx img,.phx span,.phx i,.phx b{box-sizing:border-box}"
    + ",".join(".phx-" + t for t in OPAQUE) + "{background:var(--pb)}"
    ".phx-grid{position:absolute;inset:0;background-color:var(--pb);"
    "background-image:radial-gradient(ellipse at 50% 45%,transparent 40%,rgba(0,0,0,.55) 100%),"
    "linear-gradient(rgba(255,255,255,.07) 2px,transparent 2px),linear-gradient(90deg,rgba(255,255,255,.07) 2px,transparent 2px);"
    "background-size:100% 100%,96px 96px,96px 96px;background-position:0 0,-1px 11px,-1px 11px}"
    ".phx-tint{position:absolute;inset:0;background:var(--pa);opacity:.08}"
    ".phx-bed{position:absolute;inset:-5%;background-color:var(--pb);background-size:100% 100%,cover;"
    "background-position:50% 50%;background-repeat:no-repeat;transform-origin:50% 50%}"
    ".phx-card{position:absolute;overflow:hidden;border:3px solid rgba(255,255,255,.9);border-radius:6px;background:#0a0d14;"
    "transform-origin:50% 50%}"
    ".phx-card img,.phx-face img{display:block;width:100%;height:100%;object-fit:cover}"
    ".phx-cap{position:absolute;left:0;top:812px;width:1920px;height:44px;display:flex;justify-content:center;align-items:center;"
    "gap:18px;" + _DISPLAY + ";font-weight:800;font-size:44px;line-height:44px;letter-spacing:.04em;color:var(--pt);"
    "white-space:nowrap}"
    ".phx-cap i{display:block;flex:none;width:6px;height:44px;background:var(--pa)}"
    ".phx-paper{position:absolute;padding:16px;background:#f4f1ea;border-radius:2px;transform-origin:50% 50%}"
    ".phx-paper img{display:block;object-fit:contain;background:#e7e3d9}"
    ".phx-pcap{position:absolute;left:16px;right:16px;bottom:0;height:64px;display:flex;justify-content:center;align-items:center;"
    + _TEXT + ";font-weight:600;font-size:34px;line-height:34px;letter-spacing:.02em;color:#222;white-space:nowrap}"
    ".phx-grp{position:absolute;inset:0;transform-origin:960px 440px}"
    ".phx-div{position:absolute;left:959px;top:230px;width:2px;height:420px;background:var(--pa);transform-origin:50% 0}"
    ".phx-lab{position:absolute;top:730px;width:820px;height:36px;display:flex;justify-content:center;align-items:center;"
    + _DISPLAY + ";font-weight:800;font-size:36px;line-height:36px;letter-spacing:.04em;color:var(--pt);white-space:nowrap}"
    ".phx-face{position:absolute;overflow:hidden;border-radius:24px;background:#0a0d14;box-shadow:8px 8px 0 var(--pa);"
    "transform-origin:50% 50%}"
    ".phx-face b{position:absolute;inset:0;border:4px solid rgba(255,255,255,.9);border-radius:24px}"
    ".phx-row{position:absolute;left:0;width:1920px;display:flex;justify-content:center;align-items:center}"
    ".phx-tag{flex:none;height:72px;padding:0 34px;border-radius:12px;background:var(--pa);display:flex;align-items:center;"
    "transform-origin:0 50%}"
    ".phx-tag span{" + _DISPLAY + ";font-weight:900;font-size:46px;line-height:46px;letter-spacing:.02em;white-space:nowrap}"
    ".phx-duo,.phx-dim{position:absolute;inset:0}"
    ".phx-disc{position:absolute;overflow:hidden;border-radius:50%;background:#0a0d14;transform-origin:50% 50%}"
    ".phx-disc img{display:block;width:100%;height:100%;object-fit:cover}"
    ".phx-ring{position:absolute;border:3px solid var(--pa);border-radius:50%;transform-origin:50% 50%}"
    ".phx-scrim{position:absolute;inset:0;background:rgba(5,8,15,.62)}"
    ".phx-num{flex:none;" + _DISPLAY + ";font-weight:900;line-height:1;letter-spacing:-.01em;color:var(--pt);white-space:nowrap;"
    "text-shadow:0 6px 0 rgba(0,0,0,.35);transform-origin:50% 50%}"
    ".phx-unit{flex:none;" + _DISPLAY + ";font-weight:800;font-size:64px;line-height:64px;letter-spacing:.06em;color:var(--pa);"
    "white-space:nowrap;text-shadow:0 3px 0 rgba(0,0,0,.35)}"
    ".phx-sp{background-image:radial-gradient(ellipse at 50% 45%,transparent 40%,var(--pw) 100%),"     # v3: the paper stage's grid
    "linear-gradient(var(--pl) 2px,transparent 2px),linear-gradient(90deg,var(--pl) 2px,transparent 2px),"
    "linear-gradient(var(--pm) 1px,transparent 1px),linear-gradient(90deg,var(--pm) 1px,transparent 1px);"
    "background-size:100% 100%,96px 96px,96px 96px,24px 24px,24px 24px;"
    "background-position:0 0,-1px 11px,-1px 11px,-1px 11px,-1px 11px}"
    ".phx-st{background-image:radial-gradient(ellipse at 50% 45%,transparent 40%,var(--pw) 100%),"     # the tinted stage's grid
    "linear-gradient(var(--pl) 2px,transparent 2px),linear-gradient(90deg,var(--pl) 2px,transparent 2px)}"
    ".phx-slot{position:absolute;overflow:hidden}"
    ".phx-plate{position:absolute;inset:0;background:var(--pk);border:1.5px solid var(--ph)}"
    ".phx-mask{position:absolute;overflow:hidden}"
    ".phx-cn{position:absolute;left:0;" + _DISPLAY + ";font-weight:900;line-height:.72em;letter-spacing:-.01em;color:var(--pi);"
    "white-space:nowrap;font-kerning:none}"
    ".phx-rule{position:absolute;height:4px;background:var(--ps);transform-origin:0 50%}"
    ".phx-cu{position:absolute;font-family:'Mono','JetBrains Mono',Consolas,monospace;font-weight:700;font-size:24px;"
    "line-height:24px;letter-spacing:.14em;color:var(--pj);white-space:nowrap}"
    ".phx-shade{position:absolute;left:0;top:720px;width:1920px;height:360px}"
    ".phx-bar{position:absolute;width:8px;background:var(--ps);transform-origin:50% 100%}"
    ".phx-tl{position:absolute;display:flex;gap:.285em;" + _DISPLAY + ";font-weight:900;line-height:1;letter-spacing:-.015em;"
    "color:var(--pi);white-space:nowrap;font-kerning:none;text-shadow:0 3px 0 var(--pd)}"
    ".phx-tm{display:block;flex:none;overflow:hidden;padding:.14em .1em;margin:0 -.1em}"     # (.1em each side: a letter's tip that
    ".phx-tm b{display:block;font-weight:900}"             # hangs over its word's box is not cut; the margin keeps every word in place)
    ".phx-spine{position:absolute;width:10px;background:var(--ps);transform-origin:50% 100%}"
    ".phx-nn{position:absolute;left:0;" + _DISPLAY + ";font-weight:800;line-height:1;letter-spacing:.01em;color:var(--pi);"
    "white-space:nowrap;font-kerning:none}\n"
)
CSS += (                                                # (2026-12-04, round three) only a pick with "face" / "own" carries these classes
    ".phx-sf .phx-num,.phx-sf .phx-unit,.phx-sf .phx-cn,.phx-sf .phx-tl,.phx-sf .phx-tm b,.phx-sf .phx-nn,.phx-sf .phx-tag span"
    "{font-family:var(--pfd),'Mont',sans-serif;font-weight:var(--pfdw);font-kerning:none;font-variant-ligatures:none;"
    "font-synthesis:none;font-optical-sizing:none}"
    ".phx-sf .phx-cap,.phx-sf .phx-lab,.phx-sf .phx-pcap,.phx-sf .phx-cu"
    "{font-family:var(--pft),'Mont',sans-serif;font-weight:var(--pftw);font-kerning:none;font-variant-ligatures:none;"
    "font-synthesis:none;font-optical-sizing:none}"
    ".phx.phx-on{background:transparent}")
THEME = {"css": CSS, "faces": []}


class PhotoFxSkip(ValueError):
    """this treatment is not drawn (the plain photo with its move stays); .plain = why, one plain sentence"""

    def __init__(self, plain="the photo treatment could not be drawn"):
        self.plain = " ".join(str(plain).split()) or "the photo treatment could not be drawn"
        super().__init__(self.plain)


# ------------------------------------------------------------------ small helpers
def _num(v, d=None):
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else d


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _faces(info):
    """the picture's face boxes that can be used: [x, y, w, h] in source px, four numbers, a size above 0"""
    return [f for f in ((info.get("faces") if isinstance(info, dict) else None) or []) if isinstance(f, (list, tuple)) and len(f) == 4
            and all(_num(x) is not None for x in f) and f[2] > 0 and f[3] > 0]


def _size(info, what="the picture"):
    w, h = (_num(info.get("w"), 0.0), _num(info.get("h"), 0.0)) if isinstance(info, dict) else (0.0, 0.0)
    if w < 1 or h < 1:
        raise PhotoFxSkip(f"{what} could not be read")
    return w, h


def _max_up():
    from studio import stillmotion as SM
    return float(SM.MAX_UP)


def _pos(info):
    """the crop position: stillmotion.anchor as object-position percentages, else the centre"""
    from studio import stillmotion as SM
    try:
        a = SM.anchor(info)
    except Exception:                                  # noqa: BLE001 - an info without a subject box: the centre
        a = None
    if not a or _num(a[0]) is None or _num(a[1]) is None:
        return [50.0, 50.0]
    return [round(_clamp(a[0], 0.0, 1.0) * 100, 1), round(_clamp(a[1], 0.0, 1.0) * 100, 1)]


def _half(w, h, deg, scale=1.0):
    """half the width / height a w x h box covers when it is turned deg degrees and scaled"""
    a = math.radians(abs(deg))
    return (w * math.cos(a) + h * math.sin(a)) / 2 * scale, (h * math.cos(a) + w * math.sin(a)) / 2 * scale


def _bounds(cx, cy, w, h, deg=0.0, scale=1.0, about=None, gscale=1.0):
    """[x0, y0, x1, y1] of a box at its largest: turned, scaled, then scaled with its group about a point"""
    hw, hh = _half(w, h, deg, scale)
    b = [cx - hw, cy - hh, cx + hw, cy + hh]
    if about:
        b = [about[0] + (b[0] - about[0]) * gscale, about[1] + (b[1] - about[1]) * gscale,
             about[0] + (b[2] - about[0]) * gscale, about[1] + (b[3] - about[1]) * gscale]
    return [round(v, 1) for v in b]


def _line(text, cx, top, size, adv, extra=0.0):
    """a one-line text box (its width is an estimate on the wide side: the page centres the real line)"""
    w = len(text) * size * adv + extra
    return {"text": text, "x": round(cx - w / 2, 1), "y": top, "w": round(w, 1), "h": size, "size": size}


# A character's advance in 1/1000 em, without kerning (the three small types set font-kerning:none), of the two faces they are
# set in: 'Mont' 900 = Montserrat-Black.ttf, 'Mont' 800 = Montserrat-ExtraBold.ttf (motion.font_css()). Pinned here, so a pick is
# laid out the same on every PC without opening a font; tools/photofx_selftest.py compares every entry with the bundled files.
_M9 = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", (
    806, 773, 744, 826, 673, 644, 769, 804, 350, 574, 765, 617, 954, 804, 848, 743, 848, 745, 657, 654, 784, 786, 1206, 762, 710, 687,
    692, 418, 608, 614, 712, 619, 661, 645, 678, 661)))
_M9.update({" ": 300, "!": 314, '"': 489, "#": 740, "$": 657, "%": 917, "&": 777, "'": 254, "(": 381, ")": 381, "+": 620, ",": 304,
            "-": 390, ".": 304, "/": 440, ":": 304, "<": 620, ">": 620, "?": 606, chr(0xA3): 694, chr(0x2013): 500,
            chr(0x2014): 1000, chr(0x2019): 304, chr(0x20AC): 835})
_M8 = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", (
    786, 769, 738, 826, 672, 642, 770, 806, 339, 557, 752, 610, 954, 806, 846, 737, 846, 740, 647, 635, 786, 766, 1184, 737, 693, 679,
    685, 405, 599, 603, 700, 607, 649, 632, 669, 649)))
_M8.update({" ": 291, "!": 301, '"': 462, "#": 730, "$": 647, "%": 897, "&": 752, "'": 242, "(": 369, ")": 369, "+": 609, ",": 283,
            "-": 388, ".": 283, "/": 415, ":": 283, "<": 609, ">": 609, "?": 597, chr(0xA3): 681, chr(0x2013): 500,
            chr(0x2014): 1000, chr(0x2019): 283, chr(0x20AC): 827})


_CYR = "".join(chr(c_) for c_ in range(0x410, 0x430))  # the Cyrillic capitals, and seven Latin letters with no base letter
_LAT = chr(0x152) + chr(0xC6) + chr(0xD8) + chr(0x141) + chr(0x110) + chr(0xD0) + chr(0xDE)
_M9.update(zip(_CYR + _LAT, (
    850, 745, 743, 611, 864, 678, 1140, 672, 819, 819, 765, 807, 963, 814, 836, 801, 737, 737, 674, 764, 980, 789, 857, 765, 1101, 1141,
    865, 1070, 731, 723, 1133, 738, 1149, 1119, 848, 637, 846, 846, 743)))
_M8.update(zip(_CYR + _LAT, (
    824, 741, 744, 602, 847, 675, 1109, 664, 820, 820, 750, 803, 963, 816, 839, 807, 730, 731, 655, 743, 965, 755, 849, 757, 1099, 1135,
    855, 1049, 726, 718, 1123, 736, 1142, 1099, 846, 627, 843, 843, 737)))


def _unsure(text, heavy=True):
    """how many characters of a text have no pinned advance, not even their base letter: their width is a guess (_mont counts
    such a one as a wide letter). One stays inside every room; a text with two or more is not laid out"""
    tab = _M9 if heavy else _M8
    return sum(1 for ch in text if ch not in tab and unicodedata.normalize("NFD", ch)[:1] not in tab)


def _mont(text, size, heavy=True, track=0.0):
    """the width in px of a one-line text in 'Mont' 900 (heavy) / 800 at this size, `track` em of letter-spacing a character:
    the pinned advances, no kerning. A letter with an accent counts as its base letter, an unknown character as a wide one."""
    tab, w = (_M9 if heavy else _M8), 0.0
    for ch in text:
        a = tab.get(ch)
        w += a if a is not None else tab.get(unicodedata.normalize("NFD", ch)[:1], 800)
    return w * size / 1000.0 + track * size * len(text)


def _words(pick, key, text_ok=True):
    """the pick's own text, as shown: one line, UPPERCASE ('' = none)"""
    t = pick.get("text") if isinstance(pick.get("text"), dict) else {}
    v = t.get(key)
    if not text_ok or not isinstance(v, str):
        return ""
    return " ".join(v.split()).upper()


def _at(pick):
    t = pick.get("text") if isinstance(pick.get("text"), dict) else {}
    return max(0.0, _num(t.get("at"), 0.0))


def _up_check(up, what):
    if up > _max_up() + 1e-6:
        raise PhotoFxSkip(f"{what} is too small for this treatment (it would be enlarged {up:.2f}x, past {_max_up():.2f}x)")
    return round(up, 4)


def _wide_check(line, room, what):
    if line["w"] > room + 1e-6:
        raise PhotoFxSkip(f"{what} is too long for its line (about {line['w']:.0f} px of {room:.0f})")
    return line


def _finish(out):
    """the lowest drawn edge, and the two frame rules every type keeps: nothing under y 860, 40 px from every side"""
    rects = list(out["bounds"].values()) + [[t["x"], t["y"], t["x"] + t["w"], t["y"] + t["h"]] for t in out["texts"].values()]
    out["bottom"] = round(max([r[3] for r in rects] or [0.0]), 1)
    for r in rects:
        if r[0] < MARGIN - 0.5 or r[1] < MARGIN - 0.5 or r[2] > W - MARGIN + 0.5 or r[3] > SAFE_Y + 0.5:
            raise PhotoFxSkip("the treatment would not stay inside the frame above the subtitles")
    return out


# ------------------------------------------------------------------ a style's own type faces (v4, 2026-12-04: a pick with "face")
# A text in a style's own face is measured in its file, never guessed: a width is the sum of each character's own advance at 1000 px
# (PIL opens the file's bytes; its basic layout would kern a run, the page sets font-kerning:none), the baseline's place is the
# file's own metrics (_vm) and every character must have a glyph (_covered). A face that cannot be measured is never used: the
# chooser keeps the studio's type for the whole video, a pick that carries one anyway is refused.
_FC = {}                          # (what, file, weight[, character]) -> the answer (library/fonts does not change while it runs)
_FAM = re.compile(r"[A-Za-z0-9 _-]{1,40}")           # a family / a file a page's CSS can carry as it is
_FILE = re.compile(r"[A-Za-z0-9._-]+\.(?:ttf|otf)", re.I)


def _vm(file):
    """a font file's vertical metrics as every browser places a baseline in a line box -> (A, D): its ascent and descent per em -
    OS/2's typo metrics when it sets USE_TYPO_METRICS, else hhea's, and then only when the Windows metrics (usWin) put the baseline
    within 0.01 em of them; None: no such file, tables it cannot read, platforms that disagree"""
    key = ("vm", file)
    if key not in _FC:
        _FC[key] = None
        try:
            import struct
            from studio import motion
            with open(os.path.join(motion.FONTS, file), "rb") as fh:
                data = fh.read()
            tabs = {}
            for k in range(struct.unpack(">H", data[4:6])[0]):
                tag, _sum, off, _len = struct.unpack(">4sIII", data[12 + 16 * k:28 + 16 * k])
                tabs[tag] = off
            hd, hh, o2 = tabs[b"head"], tabs[b"hhea"], tabs[b"OS/2"]
            upm = struct.unpack(">H", data[hd + 18:hd + 20])[0]
            asc, desc = struct.unpack(">hh", data[hh + 4:hh + 8])
            sel = struct.unpack(">H", data[o2 + 62:o2 + 64])[0]
            tasc, tdesc = struct.unpack(">hh", data[o2 + 68:o2 + 72])
            wasc, wdesc = struct.unpack(">HH", data[o2 + 74:o2 + 78])
            a, d = (tasc, -tdesc) if sel & 0x80 else (asc, -desc)
            if upm >= 16 and a > 0 and d >= 0 and (sel & 0x80 or abs((wasc - wdesc) - (a - d)) <= 0.02 * upm):
                _FC[key] = (a / upm, d / upm)
        except Exception:                              # noqa: BLE001 - not a font file this can read: not used
            pass
    return _FC[key]


def _pf(file, wt):
    """the font file at 1000 px (PIL, from its bytes); a variable face at weight wt (the axis whose name holds "weight", clamped to
    its range; every other axis at its default) -> the font, or None"""
    key = ("pf", file, wt)
    if key not in _FC:
        _FC[key] = None
        try:
            import io
            from PIL import ImageFont
            from studio import motion
            with open(os.path.join(motion.FONTS, file), "rb") as fh:
                font = ImageFont.truetype(io.BytesIO(fh.read()), 1000)
            try:
                axes = font.get_variation_axes()
            except Exception:                          # noqa: BLE001 - not a variable face
                axes = None
            name = lambda ax: ax.get("name").decode("latin-1") if isinstance(ax.get("name"), bytes) else str(ax.get("name"))
            if axes:
                font.set_variation_by_axes([_clamp(float(wt), ax["minimum"], ax["maximum"]) if "weight" in name(ax).lower()
                                            else ax["default"] for ax in axes])
            _FC[key] = font
        except Exception:                              # noqa: BLE001 - PIL cannot open it: not used
            pass
    return _FC[key]


def _covered(text, F):
    """every character of text (but a space) has a glyph in face F - one drawn as the face's own 'missing' box (the size and the
    bytes of U+FFFF's mask) has none"""
    font = _pf(F["file"], F["wt"])
    if font is None:
        return False
    miss = ("m", F["file"], F["wt"], None)
    if miss not in _FC:
        m = font.getmask(chr(0xFFFF))
        _FC[miss] = (m.size, bytes(m))
    for ch in text:
        key = ("m", F["file"], F["wt"], ch)
        if not ch.isspace() and key not in _FC:
            m = font.getmask(ch)
            _FC[key] = m.size != _FC[miss][0] or bytes(m) != _FC[miss][1]
        if not ch.isspace() and not _FC[key]:
            return False
    return True


def _role(r):
    """one role of a style's face, {"fam", "wt", "file"}, measured -> + "A", "D" (_vm), "C" (a capital's height per em) and "f" (its
    size factor 0.70 / C, kept to 0.85-1.25: a size step of the house type x f) - or None: a name a page cannot carry, a weight that
    is not 1-1000, a file that fails _vm's gate, PIL cannot open or that has no H"""
    if not isinstance(r, dict):
        return None
    fam, file, wt = r.get("fam"), r.get("file"), r.get("wt")
    if not (isinstance(fam, str) and _FAM.fullmatch(fam) and isinstance(file, str) and _FILE.fullmatch(file)
            and isinstance(wt, int) and not isinstance(wt, bool) and 1 <= wt <= 1000):
        return None
    key = ("role", fam, file, wt)
    if key not in _FC:
        _FC[key] = None
        vm, font = _vm(file), _pf(file, wt)
        try:
            c = -font.getbbox("H", anchor="ls")[1] / 1000.0 if vm and font is not None else 0.0
            if c > 0.2 and _covered("H", {"file": file, "wt": wt}):
                _FC[key] = {"fam": fam, "wt": wt, "file": file, "A": vm[0], "D": vm[1], "C": c, "f": _clamp(0.70 / c, 0.85, 1.25)}
        except Exception:                              # noqa: BLE001 - it cannot be measured: not used
            pass
    return dict(_FC[key]) if _FC[key] else None


def face_ok(face):
    """a style's type faces can be used ("v": {"face"} = {"d": {"fam", "wt", "file"}, "t": {...}}; one {"fam", "wt", "file"}: that
    face for both roles): for each, a family and a file name a page can carry, the file in motion.FONTS, PIL opens it at 1000 px,
    it has an H and its metrics pass _vm's gate"""
    try:
        roles = [face["d"], face["t"]] if "d" in face or "t" in face else [face]
        return all(_role(r) is not None for r in roles)
    except Exception:                                  # noqa: BLE001 - not a face: no
        return False


def _face(pick, role):
    """the measured face of a pick's role ("d": its display face, "t": its text face) - None: the pick has none, or it fails"""
    v = pick.get("v") if isinstance(pick, dict) and isinstance(pick.get("v"), dict) else {}
    return _role(v["face"].get(role)) if isinstance(v.get("face"), dict) else None


def _type2(pick):
    """(display, text) of a pick that carries its style's faces - None: the house type. Raises PhotoFxSkip when it carries faces
    that cannot be measured here"""
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    if "face" not in v:
        return None
    fd, ft_ = _face(pick, "d"), _face(pick, "t")
    if fd is None or ft_ is None:
        raise PhotoFxSkip("its style's type face cannot be measured here")
    return fd, ft_


def _sw(text, F, size, track=0.0):
    """the width in px of a one-line text in face F at this size, `track` em of letter-spacing a character: each character's own
    advance (no kerning, no ligature: the page sets both off)"""
    font, w = _pf(F["file"], F["wt"]), 0.0
    for ch in text:
        key = ("w", F["file"], F["wt"], ch)
        if key not in _FC:
            _FC[key] = float(font.getlength(ch))
        w += _FC[key]
    return w / 1000.0 * size + track * size * len(text)


def _inkbox(text, F):
    """(top, bottom) per em of a text's ink in face F: its highest point over the baseline, its lowest under it (0 or more)"""
    font, top, bot = _pf(F["file"], F["wt"]), None, 0.0
    for ch in text:
        key = ("b", F["file"], F["wt"], ch)
        if key not in _FC:
            _FC[key] = tuple(font.getbbox(ch, anchor="ls"))
        bb = _FC[key]
        top, bot = max(-bb[1] / 1000.0, top if top is not None else -1e9), max(bot, bb[3] / 1000.0)
    return (top or 0.0), bot


def _cover(text, F):
    bad = next((ch for ch in text if not ch.isspace() and not _covered(ch, F)), None)
    if bad is not None:
        raise PhotoFxSkip(f"the style's type face has no {bad}")


def _declared(ctx):
    """the font families a page declares: its theme's own faces + every page's (motion.font_css)"""
    from studio import motion
    try:
        own = {str(f[0]) for f in ctx.theme.get("faces") or [] if isinstance(f, (list, tuple)) and f}
    except Exception:                                  # noqa: BLE001 - a theme without faces
        own = set()
    return own | set(re.findall(r"font-family:'([^']+)'", motion.font_css()))


def _fline(text, cx, top, lh, size, F, track, room, what, extra=0.0, lead=0.0):
    """a one-line text in face F that no mask cuts: its element keeps the house box (a line box lh px high from `top`, centred on cx
    with `extra` px of its own beside the text, which starts `lead` px into it) -> (that box's left, the text's width, its ink
    [x0, y0, x1, y1]). Refused: a character the face has not, wider than its room (+3 % and 2 px), ink under y 858"""
    _cover(text, F)
    w = _sw(text, F, size, track)
    if w * 1.03 + 2 + extra > room + 1e-6:
        raise PhotoFxSkip(f"{what} is too long for its line (about {w + extra:.0f} px of {room:.0f})")
    b = top + lh / 2 + (F["A"] - F["D"]) / 2 * size  # the baseline: the face's content box centred in its line box
    it, ib = _inkbox(text, F)
    x0 = cx - (w + extra) / 2
    ink = [round(x0 + lead, 1), round(b - it * size, 1), round(x0 + lead + w, 1), round(b + ib * size, 1)]
    if ink[3] > SAFE_Y - 2 + 1e-6:
        raise PhotoFxSkip(f"{what} would come down to the subtitles in its style's type face")
    return round(x0, 1), w, ink


def _ftext(out, tag, text, cx, top, lh, size, F, track, room, what, extra=0.0, lead=0.0, box=None):
    """_fline's text into out["texts"][tag] (box = (top, height) of the house's own text box, else its line box) and its ink into
    out["bounds"][tag + "i"]: _finish keeps that inside the frame too"""
    x0, w, ink = _fline(text, cx, top, lh, size, F, track, room, what, extra, lead)
    y, h = box or (top, lh)
    out["texts"][tag] = {"text": text, "x": x0, "y": y, "w": round(w + extra, 1), "h": h, "size": size}
    out["bounds"][tag + "i"] = ink


def _turn(pick):
    """(v4) a pick's tilt factor ("v": {"turn"}: 0 = none, 1.6 = loose; else 1) - for every rotation its own angles do not carry"""
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    return _clamp(_num(v.get("turn"), 1.0), 0.0, 2.0)


# ------------------------------------------------------------------ layout: pure geometry
def layout(pick, info, info_b=None, text_ok=True, move=None, dur=4.0):
    """the geometry of a pick on the 1920x1080 frame (no file is read, nothing is written):
      {"type", "boxes": {tag: [x, y, w, h] at rest, not turned}, "bounds": {tag: [x0, y0, x1, y1] at its largest - tilt, hold and
       group scale included}, "texts": {tag: {"text" (as shown), "x", "y", "w", "h", "size"}}, "pics": {tag: {"w", "h" (the box
       the picture fills, px), "k" (its largest drawn scale), "up" (drawn px per source px at that scale), "pos": [x %, y %],
       "fit": cover | contain | crop, "crop": [x, y, w, h] source px (nametag)}}, "bottom" (the lowest edge), + the type's own
       values (tilt, enter, sign, foot, at, scale, size, corner, rule, words, side, plate, style, room, quad, wall, from)}
    tag = the element id's last letter (phx<id>c ...). info = picture_info of the shot's own picture; info_b = of the PREVIOUS
    shot's picture (twoup's left card; a stack: the list of its pile's pictures, oldest first). move, dur = the shot's own
    "movement" and length (a spot: its hole has to hold the face through the photo's own move; a chip / title / name bar: no face may
    come under it during that move). text_ok=False = no text may be shown: a frame / print is laid out without its caption, a
    twoup without labels, and a nametag / bignum / chip / title / namebar - nothing without their text - refuse.
    Raises PhotoFxSkip: unknown type, missing info / text / pair, a picture that would be drawn above stillmotion.MAX_UP at its
    largest scale (hold included, on both profiles: a pick is the same on every PC), a line too long for its place."""
    if not isinstance(pick, dict):
        raise PhotoFxSkip("the shot has no photo treatment")
    typ = pick.get("type")
    fn = {"frame": _lay_frame, "print": _lay_print, "twoup": _lay_twoup, "nametag": _lay_nametag, "bignum": _lay_bignum,
          "stack": _lay_stack, "spot": _lay_spot, "circle": _lay_circle, "chip": _lay_chip, "title": _lay_title,
          "namebar": _lay_namebar}.get(typ if isinstance(typ, str) else None)
    if fn is None:
        raise PhotoFxSkip(f"unknown photo treatment {str(typ)[:40]!r}")
    _skin(pick)                                        # (gen 4, 2026-12-06) a skin whose texts would not read is refused at pick time: the next option, then plain
    if isinstance(pick.get("beats"), dict):            # (2026-12-07, release 2.0) text beats: their own layout. A pick without
        out = _lay_beats(pick, info, move, dur, text_ok)   # the key never enters this line and is laid out below, as shipped
        out["type"] = typ
        return _finish(out)
    if fn is _lay_spot:
        out = _lay_spot(pick, info, move, dur)
    elif fn in (_lay_chip, _lay_title, _lay_namebar):  # (see-through, on the moving photo: they read the move too)
        out = fn(pick, info, move, dur, text_ok)
    else:
        out = fn(pick, info, info_b, text_ok)
    out["type"] = typ
    return _finish(out)


def _lay_frame(pick, info, info_b, text_ok):
    sw, sh = _size(info)
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    tilt = _clamp(_num(v.get("tilt"), 1.2), -4.0, 4.0)
    enter = v.get("enter") if v.get("enter") in ("left", "right", "rise") else "rise"
    cap = _words(pick, "cap", text_ok)
    if v.get("dress") in DRESS:                        # (2026-12-06, release 1.1) a frame's own look: its own geometry. A pick
        return _lay_dress(pick, info, sw, sh, v["dress"], enter, cap)   # without the key is laid out below, as shipped
    a = _clamp(sw / sh, 1.2, 2.1)
    cw = min(1240.0, 698.0 * a)
    ch = cw / a
    room = 360.0                                       # half the height the card may cover: (440 + 360 = 800 over the caption,
    hh = _half(cw, ch, tilt, HOLD["frame"])[1]         #  500 + 360 = 860 without one) - tilt and hold included
    if hh > room:
        cw, ch = cw * room / hh, ch * room / hh
    cw, ch = int(cw) // 2 * 2, int(ch) // 2 * 2
    cx, cy = 960, (440 if cap else 500)
    up = _up_check(max(cw / sw, ch / sh) * HOLD["frame"], "the picture")
    out = {"tilt": tilt, "enter": enter, "boxes": {"c": [cx - cw // 2, cy - ch // 2, cw, ch]},
           "bounds": {"c": _bounds(cx, cy, cw, ch, tilt, HOLD["frame"])}, "texts": {},
           "pics": {"c": {"w": cw, "h": ch, "k": HOLD["frame"], "up": up, "pos": _pos(info), "fit": "cover"}}}
    T2 = _type2(pick) if cap else None
    if T2:                                             # (v4) the caption in its style's text face, measured
        _ftext(out, "t", cap, 960, 812, 44, round(44 * T2[1]["f"]), T2[1], 0.04, W - 2 * MARGIN, "the caption", 24.0, 24.0)
    elif cap:
        out["texts"]["t"] = _wide_check(_line(cap, 960, 812, 44, ADV_DISPLAY, 24.0), W - 2 * MARGIN, "the caption")
    return out


def _subject(info, sw, sh):
    """(2026-12-06, release 1.1) the picture's subject box [x, y, w, h] in source px, cut to the picture - None: the finder found
    none (subject_by "centre")"""
    sub = info.get("subject") if info.get("subject_by") in ("face", "energy") else None
    if not (isinstance(sub, (list, tuple)) and len(sub) == 4 and all(_num(x) is not None for x in sub) and sub[2] > 0 and sub[3] > 0):
        return None
    x0, y0 = _clamp(sub[0], 0.0, sw), _clamp(sub[1], 0.0, sh)
    return [x0, y0, min(sub[0] + sub[2], sw) - x0, min(sub[1] + sub[3], sh) - y0]


def _crop_on(info, sw, sh, cw, ch, s, what):
    """(2026-12-06, release 1.1) a cut of cw x ch source px that keeps the picture's subject: centred on its subject box (none: on
    the picture's centre), pushed back inside the picture -> ([x, y, w, h] source px, [ox %, oy %]: the subject's place in the cut,
    0.2-0.8, the origin of the push and the settle). Refused when the subject box or a face would not lie wholly in the part of
    the cut that stays in view at s, the largest scale it is drawn at about that origin: a look that crops keeps the picture.
    (REPAIR 1: the check was made on the whole cut, but the side panel pushes its picture to HOLD["frame"] inside a card that
    clips, and the toned photo comes in at TONE_IN on a screen that clips - a face wholly in the cut but near its edge was shaved)"""
    cw, ch = min(cw, sw), min(ch, sh)
    sub = _subject(info, sw, sh)
    cx, cy = (sub[0] + sub[2] / 2, sub[1] + sub[3] / 2) if sub else (sw / 2, sh / 2)
    x0, y0 = _clamp(cx - cw / 2, 0.0, sw - cw), _clamp(cy - ch / 2, 0.0, sh - ch)
    org = [round(_clamp((cx - x0) / cw, 0.2, 0.8) * 100, 1), round(_clamp((cy - y0) / ch, 0.2, 0.8) * 100, 1)]
    off = 1.0 - 1.0 / s                                # (the share of the cut a scale of s pushes out of view, split by the origin:
    ox, oy = org[0] / 100.0, org[1] / 100.0            #  ox of it on the left, the rest on the right - the same in y)
    lo_x, hi_x = x0 + ox * cw * off, x0 + cw - (1.0 - ox) * cw * off
    lo_y, hi_y = y0 + oy * ch * off, y0 + ch - (1.0 - oy) * ch * off
    for b in ([sub] if sub else []) + _faces(info):
        if b[0] < lo_x - 0.5 or b[1] < lo_y - 0.5 or b[0] + b[2] > hi_x + 0.5 or b[1] + b[3] > hi_y + 0.5:
            raise PhotoFxSkip(f"{what} would cut the photo's subject")
    return [round(x0, 2), round(y0, 2), round(cw, 2), round(ch, 2)], org


def _side_lines(out, pick, cap, side, seam):
    """(2026-12-06, release 1.1) a side panel's caption in the free column: wrapped in up to SIDE_LINES lines, each measured as its
    line will be checked (a style face: _fline's own +3 % and 2 px; the house: the frame's own estimate), the last line's box
    ending with the panel (y 830), starting SIDE_PAD px from the seam (a left panel) or ending there (a right one). Refused: a
    word wider than the column, more lines than SIDE_LINES - the captioned frame keeps those words"""
    room = (W - SIDE_W[True]) - 2 * SIDE_PAD
    T2 = _type2(pick)
    size = round(44 * T2[1]["f"]) if T2 else 44
    if T2:
        wide = lambda s_: _sw(s_, T2[1], size, 0.04)
        fits = lambda s_: wide(s_) * 1.03 + 2 <= room + 1e-6
    else:
        wide = lambda s_: len(s_) * 44 * ADV_DISPLAY
        fits = lambda s_: wide(s_) <= room + 1e-6
    lines = []
    for word in cap.split():
        if lines and fits(lines[-1] + " " + word):
            lines[-1] += " " + word
        else:
            lines.append(word)
    if len(lines) > SIDE_LINES or not all(fits(s_) for s_ in lines):
        raise PhotoFxSkip("the caption is too long for the side column")
    for m, line in enumerate(lines):
        tag, top, w = "tuv"[m], SIDE_H - 44 - SIDE_LH * (len(lines) - 1 - m), wide(line)
        cx = seam + SIDE_PAD + w / 2 if side == "left" else seam - SIDE_PAD - w / 2
        if T2:
            _ftext(out, tag, line, cx, top, 44, size, T2[1], 0.04, room, "the caption")
        else:
            out["texts"][tag] = _wide_check(_line(line, cx, top, 44, ADV_DISPLAY, 0.0), room, "the caption")


def _lay_dress(pick, info, sw, sh, dr, enter, cap):
    """(2026-12-06, release 1.1) the geometry of a frame's own look (v.dress in DRESS; the module note, THE FRAME'S OWN LOOKS):
    SIDE - the panel's box at rest (it bleeds: its bound is clamped to the margin on its two outer sides, its seam and its lower
    edge are real), its cut around the subject, its caption lines; TONE - the full screen, its cut, the frame's own caption.
    ROOM - release 1.3 (2026-12-07): _lay_room"""
    if dr == "side":
        side = "right" if enter == "right" else "left"
        pw, ph = SIDE_W[bool(cap)], SIDE_H
        k = max(pw / sw, ph / sh)
        up = _up_check(k * HOLD["frame"], "the picture")
        crop, org = _crop_on(info, sw, sh, pw / k, ph / k, HOLD["frame"], "the side panel")   # (its push, full profile)
        x0 = 0 if side == "left" else W - pw
        out = {"tilt": 0.0, "enter": enter, "side": side, "dress": "side", "boxes": {"c": [x0, 0, pw, ph]},
               "bounds": {"c": [max(x0, MARGIN), MARGIN, min(x0 + pw, W - MARGIN), ph]}, "texts": {},
               "pics": {"c": {"w": pw, "h": ph, "k": HOLD["frame"], "up": up, "pos": org, "fit": "crop", "crop": crop}}}
        if cap:
            _side_lines(out, pick, cap, side, pw if side == "left" else W - pw)
        return out
    if dr == "bed":
        return _lay_bed(pick, info, sw, sh, enter, cap)
    if dr == "room":                                   # (2026-12-07, release 1.3) a photo in a drawn room
        return _lay_room(pick, info, sw, sh, enter, cap)
    if info.get("subject_by") == "face" or _faces(info):
        raise PhotoFxSkip("a toned photo never recolours a face")
    k = max(W / sw, H / sh)
    up = _up_check(k * TONE_IN, "the picture")
    crop, org = _crop_on(info, sw, sh, W / k, H / k, TONE_IN, "the toned photo")   # (its entrance: its largest scale)
    out = {"tilt": 0.0, "enter": enter, "dress": "tone", "fade": bool(cap), "boxes": {"c": [0, 0, W, H]}, "bounds": {},
           "texts": {}, "pics": {"c": {"w": W, "h": H, "k": TONE_IN, "up": up, "pos": org, "fit": "crop", "crop": crop}}}
    if not cap:
        return out                                     # (bare: no ground of its own - the whole screen is the toned picture)
    sub = _subject(info, sw, sh) or [0.0, 0.0, sw, sh]  # (no subject found: the whole picture is the subject)
    oy = org[1] / 100.0 * H
    low = oy + ((sub[1] + sub[3] - crop[1]) * k - oy) * TONE_IN    # its lowest point on screen at the largest scale
    if low > TONE_FADE[0] * H + 0.5:
        raise PhotoFxSkip("the caption's ground would cover the photo's subject")
    T2 = _type2(pick)
    if T2:                                             # (the frame's own caption, the same two branches)
        _ftext(out, "t", cap, 960, 812, 44, round(44 * T2[1]["f"]), T2[1], 0.04, W - 2 * MARGIN, "the caption", 24.0, 24.0)
    else:
        out["texts"]["t"] = _wide_check(_line(cap, 960, 812, 44, ADV_DISPLAY, 24.0), W - 2 * MARGIN, "the caption")
    return out


def _room_geo(a_s, side):
    """(2026-12-07, release 1.3) the room's camera, for the layout and the picture alike: a pinhole ROOM_DEPTH units from the back
    wall and turned ROOM_YAW degrees, its picture scaled by one number for every wall (the widest, ROOM_A[1], is ROOM_W px wide), the
    wall's centre on the frame's centre line and on the eye line ROOM_CY. a_s = the screen's aspect, side = "left" / "right" (the
    near, taller side) -> (px(x, y, z): a point of the room in units - x to the right, y down, z away from the camera, the back wall
    at z = ROOM_DEPTH centred on x = 0, y = 0 - to screen px; wu: the wall's width in units; near: the screen px one unit along the
    wall takes at its near side, the largest scale anywhere on the screen)"""
    t = math.radians(ROOM_YAW)
    ct, st = math.cos(t), math.sin(t)

    def pr(x, y, z):                                   # (the turned pinhole: a point in units -> its place on the picture plane)
        zr = x * st + z * ct
        return ROOM_DEPTH * (x * ct - z * st) / zr, ROOM_DEPTH * y / zr

    wmax = ROOM_WALL * ROOM_A[1]
    k = ROOM_W / (pr(wmax / 2, 0, ROOM_DEPTH)[0] - pr(-wmax / 2, 0, ROOM_DEPTH)[0])   # (px a unit: a narrower wall is a narrower
    wu = ROOM_WALL * a_s                                                              #  screen in the same room)
    mid = (pr(-wu / 2, 0, ROOM_DEPTH)[0] + pr(wu / 2, 0, ROOM_DEPTH)[0]) / 2
    near = k * (ROOM_DEPTH / (ROOM_DEPTH * ct - wu / 2 * st)) ** 2

    def px(x, y, z):                                   # (a right near side is the left one mirrored)
        u, v = pr(x, y, z)
        sx = W / 2 + k * (u - mid)
        if side == "left":
            return sx, ROOM_CY + k * v
        return W - sx, ROOM_CY + k * v

    return px, wu, near


def _room_quad(px, wu, side):
    """(2026-12-07, release 1.3) the screen's four corners in screen order (top-left, top-right, lower-right, lower-left), not
    rounded: the four corners of the back wall through _room_geo's px. With the near side on the right the same four calls give
    top-right, top-left, lower-left, lower-right"""
    hw = ROOM_WALL / 2
    c = [px(-wu / 2, -hw, ROOM_DEPTH), px(wu / 2, -hw, ROOM_DEPTH), px(wu / 2, hw, ROOM_DEPTH), px(-wu / 2, hw, ROOM_DEPTH)]
    if side == "right":
        c = [c[1], c[0], c[3], c[2]]
    return c


def _lay_bed(pick, info, sw, sh, enter, cap):
    """(2026-12-06, release 1.1, round 3) the bed's geometry: the WHOLE photo (never a crop), as wide as BED_WIDE and its band
    allow, centred in its band (BED_BAND: bare or captioned), straight; the bed itself is the screen (no bound). Refused where the
    photo would be drawn larger than its own pixels (BED_UP: it would not stand sharp on its soft bed - the plain frame keeps it)"""
    top, low = BED_BAND[bool(cap)]
    a = sw / sh
    bw = int(min(float(BED_WIDE), (low - top) * a)) // 2 * 2
    bh = int(bw / a) // 2 * 2                          # (from the width as drawn: the box keeps the picture's own shape)
    cy = (top + low) // 2
    up = max(bw / sw, bh / sh)
    if up > BED_UP + 1e-6:
        raise PhotoFxSkip(f"the picture is too small to stand sharp on its bed (it would be enlarged {up:.2f}x)")
    out = {"tilt": 0.0, "enter": enter, "dress": "bed", "boxes": {"c": [960 - bw // 2, cy - bh // 2, bw, bh]},
           "bounds": {"c": _bounds(960, cy, bw, bh)}, "texts": {},
           "pics": {"c": {"w": bw, "h": bh, "k": 1.0, "up": round(up, 4), "pos": [50.0, 50.0], "fit": "cover"}}}
    T2 = _type2(pick) if cap else None
    if T2:                                             # (the frame's own caption, the same two branches)
        _ftext(out, "t", cap, 960, 812, 44, round(44 * T2[1]["f"]), T2[1], 0.04, W - 2 * MARGIN, "the caption", 24.0, 24.0)
    elif cap:
        out["texts"]["t"] = _wide_check(_line(cap, 960, 812, 44, ADV_DISPLAY, 24.0), W - 2 * MARGIN, "the caption")
    return out


def _lay_room(pick, info, sw, sh, enter, cap):
    """(2026-12-07, release 1.3) a photo in a drawn room's geometry: the whole screen is its one picture (box c); "wall" = the
    screen's aspect (the picture's own inside ROOM_A), "quad" = the screen's four corners at rest (screen px, top-left, top-right,
    lower-right, lower-left), "side" = its near side, "from" = the scale and the y shift the entrance starts from (the photo fills
    the frame: ROOM_FILL over the exact cover), the bound = the screen with its foot line at ROOM_HOLD about the eye line.
    Refused: words, a face (the turn would bend it), a picture taller than ROOM_TALL, a cut that would not hold the subject (only
    a picture outside ROOM_A is cut), a picture enlarged past MAX_UP at ROOM_IN (the scale it is made at)"""
    if cap:
        raise PhotoFxSkip("a photo in the room carries no words")
    if info.get("subject_by") == "face" or _faces(info):
        raise PhotoFxSkip("a photo in the room never bends a face")
    a = sw / sh
    if a < ROOM_TALL - 1e-9:
        raise PhotoFxSkip("the picture is too tall for the room's screen")
    wall = _clamp(a, ROOM_A[0], ROOM_A[1])
    if a < wall:                                       # (taller than the screen: a strip of its height goes)
        cw, ch = sw, sw / wall
    else:                                              # (inside ROOM_A the whole picture; wider: a strip of its width goes)
        cw, ch = sh * wall, sh
    crop, _org = _crop_on(info, sw, sh, cw, ch, 1.0, "the room's screen")   # (scale 1: the whole cut is in view on the screen)
    side = "right" if enter == "right" else "left"
    px, wu, near = _room_geo(wall, side)
    quad = [[round(x, 2), round(y, 2)] for x, y in _room_quad(px, wu, side)]
    up = _up_check(near * ROOM_IN * ROOM_WALL / ch, "the picture")   # (along the wall at its near side, at the scale it is made at)
    xs, ys = [p_[0] for p_ in quad], [p_[1] for p_ in quad]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys) + ROOM_PX[2]  # (the foot line under the lower edge)
    b = [round(W / 2 + (x0 - W / 2) * ROOM_HOLD, 1), round(ROOM_CY + (y0 - ROOM_CY) * ROOM_HOLD, 1),
         round(W / 2 + (x1 - W / 2) * ROOM_HOLD, 1), round(ROOM_CY + (y1 - ROOM_CY) * ROOM_HOLD, 1)]
    halfw = (x1 - x0) / 2
    farh = min(quad[3][1] - quad[0][1], quad[2][1] - quad[1][1]) / 2   # (half the shorter upright side: the far one)
    frm = {"scale": round(ROOM_FILL * max(W / 2 / halfw, H / 2 / farh), 3), "y": round(H / 2 - ROOM_CY, 1)}
    return {"tilt": 0.0, "enter": enter, "side": side, "dress": "room", "wall": wall, "quad": quad, "from": frm,
            "boxes": {"c": [0, 0, W, H]}, "bounds": {"c": b}, "texts": {},
            "pics": {"c": {"w": W, "h": H, "k": ROOM_IN, "up": up, "pos": [50.0, round(ROOM_CY / H * 100, 1)], "fit": "crop",
                           "crop": crop}}}


def _lay_print(pick, info, info_b, text_ok):
    sw, sh = _size(info)
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    tilt = _clamp(_num(v.get("tilt"), 2.5), -6.0, 6.0)
    sign = -1.0 if tilt < 0 else 1.0
    cap = _words(pick, "cap", text_ok)
    a = sw / sh
    bw, bh = (560.0, 700.0) if a < 1.0 else ((720.0, 640.0) if a <= 1.3 else (980.0, 620.0))
    pw = min(bw, bh * a)
    ph = pw / a
    foot = 64 if cap else 16
    cx, cy = 960, 452
    room = min(SAFE_Y - cy, cy - MARGIN)               # 408: the paper's half height at its largest (tilt + turn, hold)
    for _ in range(8):                                 # (the margins do not shrink with the picture: a few rounds settle it)
        hh = _half(pw + 32, ph + 16 + foot, abs(tilt) + PRINT_TURN * _turn(pick), HOLD["print"])[1]
        if hh <= room:
            break
        f = room / hh * 0.999
        pw, ph = pw * f, ph * f
    pw, ph = max(2, int(pw) // 2 * 2), max(2, int(ph) // 2 * 2)
    qw, qh = pw + 32, ph + 16 + foot
    up = _up_check(max(pw / sw, ph / sh) * HOLD["print"], "the picture")
    out = {"tilt": tilt, "sign": sign, "foot": foot, "boxes": {"c": [cx - qw // 2, cy - qh // 2, qw, qh]},
           "bounds": {"c": _bounds(cx, cy, qw, qh, abs(tilt) + PRINT_TURN * _turn(pick), HOLD["print"])}, "texts": {},
           "pics": {"c": {"w": pw, "h": ph, "k": HOLD["print"], "up": up, "pos": [50.0, 50.0], "fit": "contain"}}}
    T2 = _type2(pick) if cap else None
    if T2:                                             # (v4) the caption in its style's text face, measured
        _ftext(out, "t", cap, 960, cy - qh // 2 + qh - 64 + 15, 34, round(34 * T2[1]["f"]), T2[1], 0.02, pw, "the caption")
    elif cap:
        out["texts"]["t"] = _wide_check(_line(cap, 960, cy - qh // 2 + qh - 64 + 15, 34, ADV_TEXT), pw, "the caption")
    return out


def _lay_twoup(pick, info, info_b, text_ok):
    pair = pick.get("pair")
    if not isinstance(pair, dict) or not isinstance(pair.get("file"), str) or not pair["file"].strip():
        raise PhotoFxSkip("the two-up has no second picture")
    rw, rh = _size(info)
    lw, lh = _size(info_b, "the second picture")
    cw, ch, cy, g = 820, 512, 440, HOLD["twoup"]
    left, right = _words(pick, "l", text_ok), _words(pick, "r", text_ok)
    if not (left and right):                           # both labels or none
        left = right = ""
    about = (960.0, 440.0)
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    tn = _turn(pick)                                   # (v4) the style's tilt factor: the rest turns of the cards / papers
    if v.get("style") == "prints":                     # two tilted white-border prints: each picture WHOLE on its own paper
        kl, kr = min(800 / lw, 500 / lh), min(800 / rw, 500 / rh)
        pwl, phl, pwr, phr = round(lw * kl), round(lh * kl), round(rw * kr), round(rh * kr)
        if min(pwl, phl, pwr, phr) < 300:
            raise PhotoFxSkip("a picture is too narrow for a pair of prints")
        wl, hl, wr, hr = pwl + 32, phl + 32, pwr + 32, phr + 32            # the papers: 16 px of margin on every side
        x0 = 960 - (wl + 64 + wr) / 2                                      # side by side, 64 px between them
        cxl, cxr = x0 + wl / 2, x0 + wl + 64 + wr / 2
        room = min(820.0, cxr - cxl - 40)                                  # a label's room: the two never touch
        out = {"style": "prints", "room": room,
               "boxes": {"l": [x0, 428 - hl / 2, wl, hl], "r": [cxr - wr / 2, 452 - hr / 2, wr, hr]},
               "bounds": {"l": _bounds(cxl, 428, wl, hl, 3.2 * tn, 1.0, about, g), "r": _bounds(cxr, 452, wr, hr, 2.0 * tn, 1.0, about,
                                                                                                       g)},
               "texts": {},
               "pics": {"l": {"w": pwl, "h": phl, "k": g, "up": _up_check(kl * g, "the second picture"), "pos": [50.0, 50.0], "fit": "contain"},
                        "r": {"w": pwr, "h": phr, "k": g, "up": _up_check(kr * g, "the picture"), "pos": [50.0, 50.0], "fit": "contain"}}}
        T2 = _type2(pick) if left else None
        if T2:                                         # (v4) the labels in its style's text face, measured
            _ftext(out, "t", left, cxl, 772, 36, round(36 * T2[1]["f"]), T2[1], 0.04, room, "the left label")
            _ftext(out, "u", right, cxr, 772, 36, round(36 * T2[1]["f"]), T2[1], 0.04, room, "the right label")
        elif left:
            out["texts"]["t"] = _wide_check(_line(left, cxl, 772, 36, ADV_DISPLAY), room, "the left label")
            out["texts"]["u"] = _wide_check(_line(right, cxr, 772, 36, ADV_DISPLAY), room, "the right label")
        return out
    out = {"boxes": {"l": [500 - cw // 2, cy - ch // 2, cw, ch], "r": [1420 - cw // 2, cy - ch // 2, cw, ch], "d": [959, 230, 2, 420]},
           "bounds": {"l": _bounds(500, cy, cw, ch, 1.0 * tn, 1.0, about, g), "r": _bounds(1420, cy, cw, ch, 1.0 * tn, 1.0, about, g),
                      "d": _bounds(960, 440, 2, 420, 0.0, 1.0, about, g)}, "texts": {},
           "pics": {"l": {"w": cw, "h": ch, "k": g, "up": _up_check(max(cw / lw, ch / lh) * g, "the second picture"),
                          "pos": _pos(info_b), "fit": "cover"},
                    "r": {"w": cw, "h": ch, "k": g, "up": _up_check(max(cw / rw, ch / rh) * g, "the picture"),
                          "pos": _pos(info), "fit": "cover"}}}
    T2 = _type2(pick) if left else None
    if T2:                                             # (v4) the labels in its style's text face, measured
        _ftext(out, "t", left, 500, 730, 36, round(36 * T2[1]["f"]), T2[1], 0.04, cw, "the left label")
        _ftext(out, "u", right, 1420, 730, 36, round(36 * T2[1]["f"]), T2[1], 0.04, cw, "the right label")
    elif left:
        out["texts"]["t"] = _wide_check(_line(left, 500, 730, 36, ADV_DISPLAY), cw, "the left label")
        out["texts"]["u"] = _wide_check(_line(right, 1420, 730, 36, ADV_DISPLAY), cw, "the right label")
    return out


def _lay_nametag(pick, info, info_b, text_ok):
    sw, sh = _size(info)
    name = _words(pick, "name", text_ok)
    if not name:
        raise PhotoFxSkip("the name tag has no name")
    faces = [f for f in (info.get("faces") or []) if isinstance(f, (list, tuple)) and len(f) == 4
             and all(_num(x) is not None for x in f) and f[2] > 0 and f[3] > 0]
    if not faces:
        raise PhotoFxSkip("the name tag needs a face in the picture")
    fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
    fw_, fh_, g = 560, 640, HOLD["nametag"]
    cov = max(fw_ / sw, fh_ / sh)                      # the factor that just covers the frame
    top = _max_up() / g                                # the picture's own pixels x 1.15 at the end of the hold
    if cov > top + 1e-6:
        raise PhotoFxSkip(f"the picture is too small for a name tag (it would be enlarged {cov * g:.2f}x, past {_max_up():.2f}x)")
    k = _clamp(243.0 / fh, cov, max(cov, top))
    left = _clamp(280.0 - (fx + fw / 2) * k, fw_ - sw * k, 0.0)      # the face's centre at (280, 280), the frame kept covered
    upper = _clamp(280.0 - (fy + fh / 2) * k, fh_ - sh * k, 0.0)
    crop = [round(-left / k, 2), round(-upper / k, 2), round(fw_ / k, 2), round(fh_ / k, 2)]
    cx, cy = 960, 420
    tag = _line(name, 960, 740, 72, ADV_DISPLAY * 46 / 72, 68.0)     # the pill: its text (46 px) + 34 px each side, 72 px high
    T2, ink = _type2(pick), None
    if T2:                                             # (v4) the name in its style's display face, measured: the pill follows it
        x0, w, ink = _fline(name, 960, 753, 46, round(46 * T2[0]["f"]), T2[0], 0.02, W - 2 * MARGIN, "the name", 68.0, 34.0)
        tag = {"text": name, "x": x0, "y": 740, "w": round(w + 68.0, 1), "h": 72, "size": round(46 * T2[0]["f"])}
    out = {"at": _at(pick), "scale": round(k, 4),
           "boxes": {"c": [cx - fw_ // 2, cy - fh_ // 2, fw_, fh_], "t": [tag["x"], 740, tag["w"], 72]},
           "bounds": {"c": [round(cx - fw_ / 2 * g, 1), round(cy - fh_ / 2 * g, 1), round(cx + fw_ / 2 * g + 8, 1), round(cy + fh_ / 2 * g + 8, 1)]},
           "texts": {"u": _wide_check(tag, W - 2 * MARGIN, "the name")},
           "pics": {"c": {"w": fw_, "h": fh_, "k": g, "up": _up_check(k * g, "the picture"), "pos": [50.0, 50.0], "fit": "crop",
                          "crop": crop}}}
    if ink:
        out["bounds"]["ui"] = ink
    return out


def _lay_bignum(pick, info, info_b, text_ok):
    num, unit = _words(pick, "num", text_ok), _words(pick, "unit", text_ok)
    if not num:
        raise PhotoFxSkip("the big number has no number")
    if len(num) > 9:
        raise PhotoFxSkip("the number is too long for a big number")
    size = 300 if len(num) <= 4 else (240 if len(num) <= 6 else 190)
    T2 = _type2(pick)
    if T2:                                             # (v4) in its style's display face, measured: each size step x its factor
        s = round(size * T2[0]["f"])
        out = {"at": _at(pick), "size": s, "boxes": {"z": [0, 0, W, H]}, "bounds": {}, "pics": {}, "texts": {}}
        _ftext(out, "t", num, 960, 430 - s // 2, s, s, T2[0], -0.01, W - 2 * MARGIN, "the number")
        if unit:
            _ftext(out, "u", unit, 960, 578, 64, round(64 * T2[0]["f"]), T2[0], 0.06, W - 2 * MARGIN, "the unit")
            if out["bounds"]["ui"][1] - out["bounds"]["ti"][3] < 8:   # (.phx-num's 6 px shadow + 2: old-style figures hang low)
                raise PhotoFxSkip("the number would run into its unit in its style's type face")
        return out
    out = {"at": _at(pick), "size": size, "boxes": {"z": [0, 0, W, H]}, "bounds": {}, "pics": {},
           "texts": {"t": _wide_check(_line(num, 960, 430 - size // 2, size, ADV_DISPLAY), W - 2 * MARGIN, "the number")}}
    if unit:
        out["texts"]["u"] = _wide_check(_line(unit, 960, 610 - 32, 64, ADV_DISPLAY + 0.06), W - 2 * MARGIN, "the unit")
    return out


def _lay_stack(pick, info, info_b, text_ok):
    pile = pick.get("pile")
    if (not isinstance(pile, (list, tuple)) or not 1 <= len(pile) <= 2
            or not all(isinstance(p, dict) and isinstance(p.get("file"), str) and p["file"].strip() for p in pile)):
        raise PhotoFxSkip("the stack has no picture under its own")
    under = [info_b] if isinstance(info_b, dict) else (list(info_b) if isinstance(info_b, (list, tuple)) else [])
    if len(under) != len(pile):
        raise PhotoFxSkip("a picture of the stack could not be read")
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    tilt = _clamp(_num(v.get("tilt"), 2.0), -4.0, 4.0)
    sg = -1 if tilt < 0 else 1                         # the side the pile leans to: everything is mirrored with the tilt
    g, about = HOLD["stack"], (960.0, 440.0)
    tn = _turn(pick)                                   # (v4) the under cards' turns x the style's tilt factor
    if len(pile) == 2:                                 # (tag, its picture, w, h, its centre, its turn): oldest first, this shot's last
        cards = [("a", under[0], 760, 476, 960 - 400 * sg, 400, -5.0 * sg * tn),
                 ("b", under[1], 760, 476, 960 + 400 * sg, 390, 4.0 * sg * tn), ("c", info, 900, 562, 960, 480, tilt)]
    else:
        cards = [("a", under[0], 800, 500, 960 - 320 * sg, 400, -4.5 * sg * tn), ("c", info, 900, 562, 960 + 120 * sg, 480, tilt)]
    out = {"tilt": tilt, "sign": sg, "n": len(cards), "rots": {}, "boxes": {}, "bounds": {}, "texts": {}, "pics": {}}
    for tag, inf, cw, ch, cx, cy, rot in cards:
        what = "the picture" if tag == "c" else "a picture of the stack"
        sw, sh = _size(inf, what)
        out["rots"][tag] = rot
        out["boxes"][tag] = [cx - cw // 2, cy - ch // 2, cw, ch]
        out["bounds"][tag] = _bounds(cx, cy, cw, ch, rot, 1.0, about, g)
        out["pics"][tag] = {"w": cw, "h": ch, "k": g, "up": _up_check(max(cw / sw, ch / sh) * g, what), "pos": _pos(inf), "fit": "cover"}
    return out


def _lay_spot(pick, info, move, dur):
    from studio import stillmotion as SM
    sw, sh = _size(info)
    if info.get("subject_by") != "face" or len(_faces(info)) != 1:
        raise PhotoFxSkip("a spotlight needs exactly one face in the picture")
    sub = info.get("subject")
    if not (isinstance(sub, (list, tuple)) and len(sub) == 4 and all(_num(n) is not None for n in sub) and sub[2] > 0 and sub[3] > 0):
        raise PhotoFxSkip("the picture has no subject box for a spotlight")
    mv = SM.norm(move)
    if mv is None:
        raise PhotoFxSkip("the photo has no still move a spotlight can sit on")
    try:
        R = SM.resolve(mv, 0.0, max(_num(dur, 4.0), 1.0), (sw, sh))
    except Exception as e:                             # noqa: BLE001 - a movement that cannot be read: no spotlight
        raise PhotoFxSkip("the photo's own move could not be read for a spotlight") from e
    if R["move"] in SM.PANS or R.get("box"):
        raise PhotoFxSkip("the photo tilts or pans under it: a spotlight that stays still would lose the face")
    f = SM.cover((sw, sh))                             # the page's own transform of the base still: cover at the centre, scaled about
    x, y, w, h = (float(n) for n in sub)               # its origin (a point of the frame), its offsets in % of the frame
    c0 = ((x + w / 2 - sw / 2) * f + W / 2, (y + h / 2 - sh / 2) * f + H / 2)
    side0 = max(w, h) * f
    ox, oy = R["origin"][0] * W, R["origin"][1] * H
    xs, ys, sides = [], [], []
    for _a, _d, sc, xp, yp, _e in R["segs"]:           # both ends of every segment (each carries the face along a straight line)
        for k in (0, 1):
            xs.append(ox + sc[k] * (c0[0] - ox) + xp[k] / 100 * W)
            ys.append(oy + sc[k] * (c0[1] - oy) + yp[k] / 100 * H)
            sides.append(side0 * sc[k])
    travel = math.hypot(max(xs) - min(xs), max(ys) - min(ys))
    if travel > SPOT_DRIFT:
        raise PhotoFxSkip(f"the photo's own move carries the face {travel:.0f} px: too far for a spotlight that stays still")
    if min(sides) <= 0 or max(sides) / min(sides) > SPOT_GROW + 1e-9:
        raise PhotoFxSkip("the photo's own move grows the face too much for a spotlight that stays still")
    cx, cy = round((max(xs) + min(xs)) / 2, 1), round((max(ys) + min(ys)) / 2, 1)
    rh = int(round(SPOT_PAD * max(sides) + travel / 2))
    if not SPOT_R[0] <= rh <= SPOT_R[1]:
        raise PhotoFxSkip(f"the face is too {'small' if rh < SPOT_R[0] else 'big'} in the frame for a spotlight")
    ring = [round(cx - rh - 3, 1), round(cy - rh - 3, 1), 2 * rh + 6, 2 * rh + 6]
    return {"hole": [cx, cy, rh], "feather": SPOT_FEATHER, "travel": round(travel, 1), "boxes": {"z": [0, 0, W, H], "c": ring},
            "bounds": {"c": [ring[0], ring[1], round(ring[0] + ring[2], 1), round(ring[1] + ring[3], 1)]}, "texts": {}, "pics": {}}


def _lay_circle(pick, info, info_b, text_ok):
    sw, sh = _size(info)
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    lean = _clamp(_num(v.get("lean"), 10.0), -20.0, 20.0)
    cap = _words(pick, "cap", text_ok)
    g = HOLD["circle"]
    cx, cy = 960, (420 if cap else 450)
    faces = _faces(info)
    sub = info.get("subject") if info.get("subject_by") in ("face", "energy") else None
    if faces:                                          # head and shoulders: 3.4 x the face's height, its centre a quarter face lower
        fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
        px, py, q = fx + fw / 2, fy + fh / 2 + 0.25 * fh, 3.4 * fh
    elif isinstance(sub, (list, tuple)) and len(sub) == 4 and all(_num(n) is not None for n in sub):
        px, py, q = sub[0] + sub[2] / 2, sub[1] + sub[3] / 2, min(sw, sh)       # (a hand pick: the biggest square on the subject)
    else:
        px, py, q = sw / 2, sh / 2, min(sw, sh)
    q = min(max(q, DISC * g / _max_up()), min(sw, sh))  # never a crop the disc would enlarge past 1.15x, never past the picture
    up = _up_check(DISC / q * g, "the picture")
    crop = [round(_clamp(px - q / 2, 0.0, sw - q), 2), round(_clamp(py - q / 2, 0.0, sh - q), 2), round(q, 2), round(q, 2)]
    r = DISC // 2 + 16                                 # the ring: 16 px outside the disc
    out = {"lean": lean, "centre": [cx, cy], "boxes": {"c": [cx - DISC // 2, cy - DISC // 2, DISC, DISC], "d": [cx - r, cy - r, 2 * r, 2 * r]},
           "bounds": {"d": [round(cx - r * g, 1), round(cy - r * g, 1), round(cx + r * g, 1), round(cy + r * g, 1)]}, "texts": {},
           "pics": {"c": {"w": DISC, "h": DISC, "k": g, "up": up, "pos": [50.0, 50.0], "fit": "crop", "crop": crop}}}
    T2 = _type2(pick) if cap else None
    if T2:                                             # (v4) the caption in its style's text face, measured
        _ftext(out, "t", cap, 960, 812, 44, round(44 * T2[1]["f"]), T2[1], 0.04, W - 2 * MARGIN, "the caption", 24.0, 24.0)
    elif cap:
        out["texts"]["t"] = _wide_check(_line(cap, 960, 812, 44, ADV_DISPLAY, 24.0), W - 2 * MARGIN, "the caption")
    return out


def _face_zone(info, move, dur, zone, inside=False):
    """refuse when a face comes within FACE_PAD px of zone [x0, y0, x1, y1] at any time of the photo's own move (inside=True:
    also when the face leaves the frame). A picture with no face: nothing to check."""
    from studio import stillmotion as SM
    faces = _faces(info)
    if not faces:
        return
    sw, sh = _size(info)
    mv = SM.norm(move)
    if mv is None:
        raise PhotoFxSkip("the photo has no still move that says where its face goes")
    try:
        R = SM.resolve(mv, 0.0, max(_num(dur, 4.0), 1.0), (sw, sh))
    except Exception as e:                             # noqa: BLE001 - a movement that cannot be read: no text over a face
        raise PhotoFxSkip("the photo's own move could not be read") from e
    if R["move"] in SM.PANS or R.get("box"):
        raise PhotoFxSkip("the photo tilts or pans: a face would pass under the text")
    f = SM.cover((sw, sh))                             # (the page's own transform of the base still, as a spot reads it)
    ox, oy = R["origin"][0] * W, R["origin"][1] * H
    for fx, fy, fw, fh in faces:
        xs, ys = [], []
        for _a, _d, sc, xp, yp, _e in R["segs"]:       # both corners of the face at both ends of every segment
            for k in (0, 1):
                for px, py in ((fx, fy), (fx + fw, fy + fh)):
                    xs.append(ox + sc[k] * ((px - sw / 2) * f + W / 2 - ox) + xp[k] / 100 * W)
                    ys.append(oy + sc[k] * ((py - sh / 2) * f + H / 2 - oy) + yp[k] / 100 * H)
        if inside and (min(xs) < 0 or min(ys) < 0 or max(xs) > W or max(ys) > H):
            raise PhotoFxSkip("the face leaves the frame during the photo's move")
        if (min(xs) - FACE_PAD < zone[2] and max(xs) + FACE_PAD > zone[0]
                and min(ys) - FACE_PAD < zone[3] and max(ys) + FACE_PAD > zone[1]):
            raise PhotoFxSkip("a face would sit under the text")


def tag_fit(info):
    """the name-tag card shows this picture's face well (_lay_nametag's own numbers: the face 200-400 px high, its centre
    within 60 / 70 px of its place in the frame) - when it does not, the chooser lets the name bar lead"""
    try:
        sw, sh = _size(info)
        fx, fy, fw, fh = max(_faces(info), key=lambda f: f[2] * f[3])
    except Exception:                                  # noqa: BLE001 - no size, no face: the card cannot show it
        return False
    g = HOLD["nametag"]
    cov, top = max(560 / sw, 640 / sh), _max_up() / g
    if cov > top + 1e-6:
        return False
    k = _clamp(243.0 / fh, cov, max(cov, top))
    left = _clamp(280.0 - (fx + fw / 2) * k, 560 - sw * k, 0.0)
    upper = _clamp(280.0 - (fy + fh / 2) * k, 640 - sh * k, 0.0)
    return 200 <= fh * k <= 400 and abs(left + (fx + fw / 2) * k - 280) <= 60 and abs(upper + (fy + fh / 2) * k - 280) <= 70


def _lay_chip(pick, info, move, dur, text_ok):
    num, unit = _words(pick, "num", text_ok), _words(pick, "unit", text_ok)
    if not num:
        raise PhotoFxSkip("the chip has no number")
    if len(num) > 9:
        raise PhotoFxSkip("the number is too long for a chip")
    T2 = _type2(pick)
    if T2:                                             # (v4) in its style's faces, measured
        return _lay_chip_f(pick, info, move, dur, num, unit, T2)
    if _unsure(num) > 1:
        raise PhotoFxSkip("the number has signs a chip cannot measure")
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    corner = "tl" if v.get("corner") == "tl" else "tr"
    size = 96 if len(num) <= 4 else (80 if len(num) <= 6 else 64)
    wn = _mont(num, size, True, -0.01)
    if wn > 340:
        raise PhotoFxSkip(f"the number is too wide for a chip (about {wn:.0f} px of 340)")
    rule = {96: 44, 80: 37, 64: 29}[size]              # the accent rule under the number
    wu = 17.76 * len(unit)                             # the unit: 'Mono' 700 at 24 px, .14em apart
    nh = 0.72 * size                                   # the number's own height (its line box is cut to the digits)
    w = math.ceil(max(168.0, 60 + max(wn, wu, rule)))
    h = {96: 173, 80: 162, 64: 150}[size] - (0 if unit else 38)
    x = 96 if corner == "tl" else 1824 - w
    _face_zone(info, move, dur, [x, 72, x + w, 72 + h])
    out = {"at": _at(pick), "size": size, "corner": corner, "rule": rule, "boxes": {"c": [x, 72, w, h]},
           "bounds": {"c": [x, 72, x + w, 72 + h]}, "pics": {},
           "texts": {"t": {"text": num, "x": x + 30, "y": 98, "w": round(wn, 1), "h": round(nh, 2), "size": size}}}
    if unit:
        out["texts"]["u"] = {"text": unit, "x": x + 30, "y": round(98 + nh + 30, 2), "w": round(wu, 1), "h": 24, "size": 24}
    return out


def _lay_title(pick, info, move, dur, text_ok):
    cap = _words(pick, "cap", text_ok)
    if not cap:
        raise PhotoFxSkip("the title has no words")
    words = cap.split()
    if len(words) > 3:
        raise PhotoFxSkip("a title is three words at most")
    T2 = _type2(pick)
    if T2:                                             # (v4) in its style's display face, measured
        return _lay_title_f(pick, info, move, dur, cap, words, T2[0])
    if _unsure(cap) > 1:
        raise PhotoFxSkip("the title has letters it cannot measure")
    size = 104 if _mont(cap, 104, True, -0.015) <= 880 else 88
    wt = _mont(cap, size, True, -0.015)
    if wt > 880:
        raise PhotoFxSkip(f"the title is too long for its line (about {wt:.0f} px of 880)")
    top = 840 - 0.8585 * size                          # its line box (line-height 1): the baseline sits on y 840
    _face_zone(info, move, dur, [96, top, 124 + wt, 840])
    bar = round(840 - 0.70 * size, 2)                  # the accent bar beside it: as high as a capital
    return {"at": _at(pick), "size": size, "words": words, "boxes": {"z": [0, 720, W, 360], "l": [96, bar, 8, round(0.70 * size, 2)]},
            "bounds": {"l": [96, bar, 104, 840]}, "pics": {},
            "texts": {"t": {"text": cap, "x": 124, "y": round(top, 2), "w": round(wt, 1), "h": size, "size": size}}}


def _lay_namebar(pick, info, move, dur, text_ok):
    name = _words(pick, "name", text_ok)
    if not name:
        raise PhotoFxSkip("the name bar has no name")
    if len(_faces(info)) != 1:
        raise PhotoFxSkip("a name bar needs exactly one face in the picture")
    T2 = _type2(pick)
    if T2:                                             # (v4) in its style's display face, measured
        return _lay_namebar_f(pick, info, move, dur, name, T2[0])
    if _unsure(name, False) > 1:
        raise PhotoFxSkip("the name has letters a name bar cannot measure")
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    side = "r" if v.get("side") == "r" else "l"
    size = next((s for s in (56, 48, 40) if _mont(name, s, False, 0.01) <= 760), None)
    if size is None:
        raise PhotoFxSkip("the name is too long for a name bar")
    wn = _mont(name, size, False, 0.01)
    pw = math.ceil(28 + wn + 36)                       # the plate: 28 px before the name (beside the spine), 36 px after it
    if side == "l":
        spine, slot, tx = [96, 740, 10, 100], [106, 752, pw, 88], 134
    else:
        spine, slot, tx = [1814, 740, 10, 100], [1814 - pw, 752, pw, 88], 1814 - pw + 36
    zone = [min(spine[0], slot[0]), 740, max(spine[0] + 10, slot[0] + pw), 840]
    _face_zone(info, move, dur, zone, inside=True)
    return {"at": _at(pick), "size": size, "side": side, "plate": pw, "boxes": {"l": spine, "c": slot},
            "bounds": {"l": [spine[0], 740, spine[0] + 10, 840], "c": [slot[0], 752, slot[0] + pw, 840]}, "pics": {},
            "texts": {"t": {"text": name, "x": tx, "y": 752 + (88 - size) / 2, "w": round(wn, 1), "h": size, "size": size}}}


def _lay_chip_f(pick, info, move, dur, num, unit, T2):
    """(v4) the chip in its style's faces (the number: its display face, the unit: its text face), measured: the number's capitals
    start 26 px into the chip (lower when an accent stands above them), its mask is its own ink + 0.14 em above and under it (its
    line box (A + D) em: the baseline where the face puts it), the rule 14 px and the unit 30 px under its baseline"""
    Fd, Ft = T2
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    corner = "tl" if v.get("corner") == "tl" else "tr"
    step = 96 if len(num) <= 4 else (80 if len(num) <= 6 else 64)
    s, su = round(step * Fd["f"]), round(24 * Ft["f"])
    _cover(num, Fd)
    wn = _sw(num, Fd, s, -0.01)
    if wn * 1.03 + 2 > 340:
        raise PhotoFxSkip(f"the number is too wide for a chip (about {wn:.0f} px of 340)")
    if unit:
        _cover(unit, Ft)
    wu = _sw(unit, Ft, su, 0.14) if unit else 0.0
    rule = round({96: 44, 80: 37, 64: 29}[step] * Fd["f"])
    it, ib = _inkbox(num, Fd)
    if ib * s > 12:                                    # (v4: the rule lies 14 px under the baseline - old-style figures hang into it)
        raise PhotoFxSkip("the number would run into its rule in its style's type face")
    it, m = max(Fd["C"], it), 0.14 * s
    b = max(26 + Fd["C"] * s, it * s + m)              # the number's baseline in the chip (its mask never leaves the chip's top)
    mt = b - it * s - m
    w = math.ceil(max(168.0, 60 + max(wn, wu, rule)))
    h = math.ceil(b + (78 if unit else 40))
    x = 96 if corner == "tl" else 1824 - w
    _face_zone(info, move, dur, [x, 72, x + w, 72 + h])
    out = {"at": _at(pick), "size": s, "corner": corner, "rule": rule, "boxes": {"c": [x, 72, w, h]},
           "bounds": {"c": [x, 72, x + w, 72 + h]}, "pics": {},
           "fz": {"mask": [round(mt, 2), round((it + ib) * s + 2 * m, 2)], "top": round(b - Fd["A"] * s - mt, 2),
                  "lh": round((Fd["A"] + Fd["D"]) * s, 2), "rule": round(b + 14, 2), "unit": round(b + 30, 2)},
           "texts": {"t": {"text": num, "x": x + 30, "y": round(72 + b - it * s, 2), "w": round(wn, 1), "h": round((it + ib) * s, 2),
                           "size": s}}}
    if unit:
        ub = 72 + b + 30 + 12 + (Ft["A"] - Ft["D"]) / 2 * su   # the unit's baseline: its 24 px line box, b + 30 down
        ut, ubt = _inkbox(unit, Ft)
        out["texts"]["u"] = {"text": unit, "x": x + 30, "y": round(72 + b + 30, 2), "w": round(wu, 1), "h": 24, "size": su}
        out["bounds"]["ui"] = [x + 30, round(ub - ut * su, 1), round(x + 30 + wu, 1), round(ub + ubt * su, 1)]
    return out


def _lay_title_f(pick, info, move, dur, cap, words, F):
    """(v4) the title in its style's display face, measured: 104 px x its factor (88 x it when that line would pass 880 px); the
    baseline on y 840, higher when its lowest ink would pass y 858; each word's mask 0.14 em over and under its line box ((A + D)
    em); the bar as high as a capital"""
    _cover(cap, F)
    width = lambda s_: sum(_sw(wd, F, s_, -0.015) for wd in words) + 0.285 * s_ * (len(words) - 1)
    s = round(104 * F["f"]) if width(round(104 * F["f"])) * 1.03 + 2 <= 880 else round(88 * F["f"])
    wt = width(s)
    if wt * 1.03 + 2 > 880:
        raise PhotoFxSkip(f"the title is too long for its line (about {wt:.0f} px of 880)")
    it, ib = _inkbox(cap, F)
    if it > F["A"] + 0.14 or ib > F["D"] + 0.14:
        raise PhotoFxSkip("the title's letters would reach out of their line in its style's type face")
    b = min(840.0, 858.0 - ib * s)
    _face_zone(info, move, dur, [96, b - it * s - 0.14 * s, 124 + wt, b + ib * s])
    bar = round(b - F["C"] * s, 2)
    return {"at": _at(pick), "size": s, "words": words, "boxes": {"z": [0, 720, W, 360], "l": [96, bar, 8, round(F["C"] * s, 2)]},
            "bounds": {"l": [96, bar, 104, round(b, 2)]}, "pics": {},
            "fz": {"top": round(b - F["A"] * s - 0.14 * s, 2), "lh": round((F["A"] + F["D"]) * s, 2)},
            "texts": {"t": {"text": cap, "x": 124, "y": round(b - it * s, 2), "w": round(wt, 1), "h": round((it + ib) * s, 2), "size": s}}}


def _lay_namebar_f(pick, info, move, dur, name, F):
    """(v4) the name bar in its style's display face, measured: 56 / 48 / 40 px x its factor - the first whose name fits 760 px and
    whose ink stays inside the 88 px plate with its capitals centred on it (none: refused); its mask (A + D + 0.28) em"""
    _cover(name, F)
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    side = "r" if v.get("side") == "r" else "l"
    it, ib = _inkbox(name, F)
    if it > F["A"] + 0.14 or ib > F["D"] + 0.14:
        raise PhotoFxSkip("the name's letters would reach out of their line in its style's type face")
    fit = [(s, 44 + F["C"] * s / 2) for s in (round(56 * F["f"]), round(48 * F["f"]), round(40 * F["f"]))]
    size, b = next(((s, b_) for s, b_ in fit if b_ - it * s >= 0 and b_ + ib * s <= 88 and _sw(name, F, s, 0.01) * 1.03 + 2 <= 760),
                   (None, None))
    if size is None:
        raise PhotoFxSkip("the name is too long for a name bar")
    wn = _sw(name, F, size, 0.01)
    pw = math.ceil(28 + wn + 36)                       # the plate: 28 px before the name (beside the spine), 36 px after it
    if side == "l":
        spine, slot, tx = [96, 740, 10, 100], [106, 752, pw, 88], 134
    else:
        spine, slot, tx = [1814, 740, 10, 100], [1814 - pw, 752, pw, 88], 1814 - pw + 36
    zone = [min(spine[0], slot[0]), 740, max(spine[0] + 10, slot[0] + pw), 840]
    _face_zone(info, move, dur, zone, inside=True)
    return {"at": _at(pick), "size": size, "side": side, "plate": pw, "boxes": {"l": spine, "c": slot},
            "bounds": {"l": [spine[0], 740, spine[0] + 10, 840], "c": [slot[0], 752, slot[0] + pw, 840]}, "pics": {},
            "fz": {"mask": [round(b - F["A"] * size - 0.14 * size, 2), round((F["A"] + F["D"] + 0.28) * size, 2)],
                   "top": round(0.14 * size, 2), "lh": round((F["A"] + F["D"]) * size, 2)},
            "texts": {"t": {"text": name, "x": tx, "y": round(752 + b - it * size, 2), "w": round(wn, 1), "h": round((it + ib) * size, 2),
                            "size": size}}}


# ------------------------------------------------------------------ (2026-12-07, release 2.0) text beats: the checks and the layout
def _whole(n):
    return isinstance(n, int) and not isinstance(n, bool)


def _beats_ok(pick, dur):
    """a pick's "beats" read as plan 3.1 writes it -> its kind's row of BEAT_TABLE. Anything else is refused with ONE plain
    sentence, so the timing report can call it too: not a dict, a version that is not BEAT_V, a kind or a verb its row does not
    hold, a pick whose type is not the kind's, a list that is not the row's number of dicts, a beat without its role / index /
    word / start / end, a role out of order, a start that does not rise or lies outside [0, dur), an end before its start,
    "out" missing or neither null nor a moment after the last start whose exit ends inside dur, a text the kind keeps in the
    pick's "text" too (the numeral's number and unit: an older build draws them) that differs from its beat"""
    bad = "the text beats cannot be read"
    b = pick.get("beats") if isinstance(pick, dict) else None
    row = BEAT_TABLE.get(b.get("kind")) if isinstance(b, dict) and isinstance(b.get("kind"), str) else None
    if row is None or not _whole(b.get("v")) or b["v"] != BEAT_V or b.get("verb") not in row["verbs"]:
        raise PhotoFxSkip(bad)
    lst = b.get("list")
    if pick.get("type") != row["type"] or not isinstance(lst, list) or not row["n"][0] <= len(lst) <= row["n"][1]:
        raise PhotoFxSkip(bad)
    last = -1.0
    for x in lst:
        t, e = (_num(x.get("t")), _num(x.get("e"))) if isinstance(x, dict) else (None, None)
        if t is None or e is None or x.get("r") not in row["roles"] or not _whole(x.get("i")) or x["i"] < 0:
            raise PhotoFxSkip(bad)
        if not isinstance(x.get("w"), str) or not x["w"].strip() or not last < t < dur or t < 0 or e < t:
            raise PhotoFxSkip(bad)
        last = t
    roles = [x["r"] for x in lst]
    runs = [r for n, r in enumerate(roles) if n == 0 or roles[n - 1] != r]
    if (roles != list(row["roles"])) if row["exact"] else (len(runs) != len(set(runs)) or row["need"] not in roles):
        raise PhotoFxSkip(bad)
    out = b.get("out", False)
    if out is not None and (_num(out) is None or not last < out or out + BEAT_EXIT > dur + 1e-6):
        raise PhotoFxSkip(bad)
    text = pick.get("text") if isinstance(pick.get("text"), dict) else {}
    for role, key in row["text"]:
        w = next(x["w"] for x in lst if x["r"] == role)
        if " ".join(str(text.get(key)).split()) != " ".join(w.split()):
            raise PhotoFxSkip(bad)
    return row


def _lay_beats(pick, info, move, dur, text_ok):
    """a beat pick's geometry: the format checked, the style's measured faces (a text beat is never laid out in the house's
    estimates: its cells stand at measured places), then its kind's own layout (BEAT_TABLE)"""
    row = _beats_ok(pick, dur)
    if not text_ok:
        raise PhotoFxSkip("text beats show the narrator's words, and no words may be shown here")
    T2 = _type2(pick)
    if T2 is None:
        raise PhotoFxSkip("text beats need the style's measured type")
    out = row["lay"](pick, info, move, dur, T2)
    out["at"] = _at(pick)
    return out


def _swept(info, move, dur, box):
    """where a box [x, y, w, h] of the SOURCE picture lies on the frame through the photo's own move -> [x0, y0, x1, y1]: the
    page's cover transform, both corners at both ends of every segment (_face_zone's arithmetic, for one box). A move that cannot
    be read, a tilt or a pan (its picture is a box of its own size): the box at rest under the cover transform"""
    from studio import stillmotion as SM
    sw, sh = _size(info)
    f = SM.cover((sw, sh))
    x, y, w, h = box
    rest = [(x - sw / 2) * f + W / 2, (y - sh / 2) * f + H / 2, (x + w - sw / 2) * f + W / 2, (y + h - sh / 2) * f + H / 2]
    try:
        mv = SM.norm(move)
        R = SM.resolve(mv, 0.0, max(_num(dur, 4.0), 1.0), (sw, sh)) if mv is not None else None
    except Exception:                                  # noqa: BLE001 - a move that cannot be read: the box at rest
        R = None
    if R is None or R["move"] in SM.PANS or R.get("box"):
        return rest
    ox, oy = R["origin"][0] * W, R["origin"][1] * H
    xs, ys = [], []
    for _a, _d, sc, xp, yp, _e in R["segs"]:
        for k in (0, 1):
            for px, py in ((x, y), (x + w, y + h)):
                xs.append(ox + sc[k] * ((px - sw / 2) * f + W / 2 - ox) + xp[k] / 100 * W)
                ys.append(oy + sc[k] * ((py - sh / 2) * f + H / 2 - oy) + yp[k] / 100 * H)
    return [min(xs), min(ys), max(xs), max(ys)]


def _zone(info, move, dur, tiers):
    """the place of a text beat's block -> (its name, its box [x0, y0, x1, y1], the subject's share of each zone tried).
    tiers = [[(name, box), ...], ...], tried in order. A FACE refuses a zone: the block grown by FACE_GAP px against every face
    through the photo's own move (_face_zone, which also refuses a photo with a face that tilts or pans). Of a tier's zones the
    faces leave, the one the picture's subject covers least wins (_swept: the subject box through the move; a tie: the first).
    The subject never refuses a zone (addendum S2: the study's box is a coarse "energy" box; the flat dim makes the block read).
    No zone of any tier left: refused"""
    g = FACE_GAP - FACE_PAD
    sw, sh = _size(info)
    sub = _subject(info, sw, sh)
    S = _swept(info, move, dur, sub) if sub else None
    share = {}
    for tier in tiers:
        free = []
        for name, z in tier:
            try:
                _face_zone(info, move, dur, [z[0] - g, z[1] - g, z[2] + g, z[3] + g])
            except PhotoFxSkip:
                continue
            o = 0.0
            if S:
                ix, iy = max(0.0, min(z[2], S[2]) - max(z[0], S[0])), max(0.0, min(z[3], S[3]) - max(z[1], S[1]))
                o = ix * iy / max(1.0, (z[2] - z[0]) * (z[3] - z[1]))
            share[name] = round(o, 3)
            free.append((name, z, o))
        if free:
            best = free[0]
            for c in free[1:]:
                if c[2] < best[2] - 1e-9:
                    best = c
            return best[0], best[1], share
    raise PhotoFxSkip("a face would sit under the text")


def _cells(units, F, size, track, pad, cap):
    """a line cut into CELLS that stand side by side at measured places: units = [(its beat's index, its text), ...] in order,
    a text that starts with a space when one stands before it. Cell k reaches from L_k to R_k + cap, with R_k = pad + the
    advances of cells 0..k (letter-spacing included) and L_k = R_(k-1), L_0 = 0; both rounded to whole px after summing (no
    hairline between two cells). Its text starts `pad` px in for k = 0 and 0 px in otherwise. A later cell lies over the end
    cap of the one before it, so the line is always its text and one end cap -> [{"text", "beat", "x" (L_k), "w" (its OUTER
    width: R_k + cap - L_k, + "over"), "pad", "end" (R_k: where its text ends, from the line's left), "over" (only where it is
    not 0)}, ...]
    (2026-12-07, release 2.0, repair 2e: the reader's finding) A slanted or script face's last letter reaches past its advance -
    Fraunces italic's T 7 px at 64 px, Playfair Display italic's 10, Caveat's 12, Bangers' 2-4 - and the next cell's background
    covered that ink on a straight vertical edge for as long as the stamp stood. So a cell measures "over": how far the ink of
    its letters passes R_k, as the page sets them (its text from x + pad, each character after the advances and letter-spacing
    of those before it); 0 when it passes by 0.5 px or less (the anti-aliasing), else whole px rounded up, and for every cell
    but the last held to the next cell's advance (that cell must still cover this one's end cap). The cell's OUTER width grows
    by it - its end cap moves right by as much and lies under that ink in the line's colour - and the next cell's background
    starts that many px in (_page_stamp). No letter moves; a cell after a cell with over 0 is drawn as it was"""
    out, acc, left = [], float(pad), 0
    for k, (beat, text) in enumerate(units):
        acc += _sw(text, F, size, track)
        right = int(round(acc))
        out.append({"text": text, "beat": beat, "x": left, "w": right + cap - left, "pad": pad if k == 0 else 0, "end": right})
        left = right
    for k, c in enumerate(out):
        ink = None
        for i, ch in enumerate(c["text"]):
            if not ch.isspace():
                reach = c["x"] + c["pad"] + _sw(c["text"][:i], F, size, track) + _inkx(ch, F)[1] * size
                ink = reach if ink is None else max(ink, reach)
        over = math.ceil(ink - c["end"]) if ink is not None and ink - c["end"] > 0.5 else 0
        if k + 1 < len(out):
            over = min(over, out[k + 1]["end"] - c["end"])
        if over > 0:
            c["w"] += over
            c["over"] = over
    return out


def _inkx(ch, F):
    """(repair 2c) (left, right) per em of one character's ink from its origin - the box _inkbox caches"""
    key = ("b", F["file"], F["wt"], ch)
    if key not in _FC:
        _FC[key] = tuple(_pf(F["file"], F["wt"]).getbbox(ch, anchor="ls"))
    return _FC[key][0] / 1000.0, _FC[key][2] / 1000.0


def _shown(x):
    """a beat's word as it is shown: one line, capitals (as _words shows a pick's text)"""
    return " ".join(x["w"].split()).upper()


def _lay_numeral(pick, info, move, dur, T2):
    """a big number in the style's display face that arrives on its word, its unit in outline letters: (in the block) the
    number's cap line at y 0 and its left at x 0 while it is built, then the whole block moved to its zone. The unit beside the
    number, its letters' foot on the number's baseline (round(0.12 x size) px apart), or - when the block would pass
    NUM_ROOM - under it at UNIT_K[1] of its size, clear of the number's lowest ink (a comma's tail, a figure's tail in a face
    whose figures descend). The form by the style's
    shape: a bar before the number (no shape), a rule under the unit (border "none"), a hard comic shadow (border "accent"), an
    opaque plate (border "paper" / "hairline"). In the bar and under forms the light number has a soft dark edge (NUM_EDGE)"""
    Fd = T2[0]
    b = pick["beats"]
    num, unit, verb = _shown(b["list"][0]), _shown(b["list"][1]), b["verb"]
    if len(num) > 9:
        raise PhotoFxSkip("the number is too long for a numeral")
    if verb == "count" and not re.fullmatch(r"\d{2,4}|\d,\d{3}", num):
        raise PhotoFxSkip("only a whole number of 2 to 4 digits is counted")
    _cover(num, Fd)
    _cover(unit, Fd)
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    sh = v["shape"] if isinstance(v.get("shape"), dict) else None
    form = "bar" if sh is None else {"none": "under", "accent": "comic", "paper": "plate", "hairline": "plate"}.get(
        str(sh.get("border")), "bar")
    s = round(NUM_PX[0 if len(num) <= 4 else (1 if len(num) <= 6 else 2)] * Fd["f"])
    cap = Fd["C"] * s
    it, ib = _inkbox(num, Fd)
    m = 0.14 * s                                        # (a mask's room over and under the ink: the chip's)
    cells = []
    if verb == "count":                                 # one cell a character at its own advance (plan risk 8, seen on the first
        dw = max(_sw(d, Fd, s) for d in "0123456789")   # frame: a "1" centred in the widest digit's cell stood apart); a digit's
        #                                                 mask is the widest digit wide, centred on its cell (the rolling digits)
        dt_, db_ = _inkbox("0123456789", Fd)
        mh = (dt_ + db_) * s + 2 * m
        top = cap - dt_ * s - m
        dy = dt_ * s + m - (mh / 2 + (Fd["A"] - Fd["D"]) / 2 * s)    # (the strip's line box puts the baseline there)
        n_dig, big = sum(ch.isdigit() for ch in num), int(num.replace(",", ""))
        x, j = 0.0, n_dig
        for k, ch in enumerate(num):
            if ch.isdigit():
                j -= 1
                lo, hi = (big // 3) // 10 ** j, big // 10 ** j
                lines = ["" if u == 0 and j > 0 else str(u % 10) for u in range(max(lo, hi - ROLL_MAX), hi + 1)]
                cw = _sw(ch, Fd, s)
                cells.append({"id": f"n{k}", "text": ch, "x": round(x, 2), "w": round(cw, 2), "mw": round(dw, 2), "lines": lines})
                x += cw
            else:
                cw = _sw(ch, Fd, s)
                cells.append({"id": f"n{k}", "text": ch, "x": round(x, 2), "w": round(cw, 2)})
                x += cw
        wn = x
        nbox = {"top": round(top, 2), "h": round(mh, 2), "dy": round(dy, 2)}
    else:                                               # one element: the number whole, the chip's letter-spacing
        wn = _sw(num, Fd, s, -0.01)
        mh = (it + ib) * s + 2 * m
        top = cap - it * s - m
        nbox = {"top": round(top, 2), "h": round(mh, 2), "dy": round(it * s + m - (mh / 2 + (Fd["A"] - Fd["D"]) / 2 * s), 2)}
    shx, shy = {"comic": (6, 6), "bar": (0, 5), "under": (0, 5)}.get(form, (0, 0))
    if form in ("bar", "under") and sh and sh.get("shadow") == "none":
        shx, shy = 0, 0
    # (repair 2, the owner's sheet: a white number on pale haze read late) the bar and under forms draw the light number straight
    # on the photo: it gets the soft dark edge, where its style has a shadow at all. Their 5 px above is that edge's room now
    edge = form in ("bar", "under") and bool(shx or shy)
    boxes = {"n": [0.0, cap - it * s, wn + shx, cap + ib * s + shy]}        # (the number's ink with its shadow)
    if verb == "count":                                 # (repair 2c, the reader's C1) a count's columns roll every digit of
        xs = []                                         # their lines through the number's place, each centred on its column:
        for c in cells:                                 # where those digits' ink passes the FINAL number's box by more than
            for d in sorted({x for x in c.get("lines", []) if x}):      # INK_SLACK em - over, under or beside it - the block
                dx = c["x"] - (c["mw"] - c["w"]) / 2 + (c["mw"] - _sw(d, Fd, s)) / 2    # holds them too (box "nr"): the
                l_, r_ = _inkx(d, Fd)                   # number stands higher and the block's lowest edge is still on y 820
                xs += [dx + l_ * s, dx + r_ * s]        # (M6). A rolling tail of Cormorant's passed under y 860 by 13 px at
        roll = [min(xs) if xs and -min(xs) > INK_SLACK * s else 0.0,                         # its row, its window by 45; a
                cap - (dt_ if dt_ - it > INK_SLACK else it) * s,                              # wide digit rolling through a
                max(xs) + shx if xs and max(xs) - wn > INK_SLACK * s else wn + shx,           # narrow one's column passed the
                cap + (db_ if db_ - ib > INK_SLACK else ib) * s + shy]                        # box's side by up to 28 px
        if roll != boxes["n"]:
            boxes["nr"] = roll
    # (repair 2d, the reader) the masks were sized from ADVANCES: a count's column window is the widest digit's advance wide
    # (and shx more for the comic shadow), each digit centred in it; a slide's window starts at the number's origin, its
    # advance + shx + 8 px wide. Where a face's figures lean or swash past their advance (italics, scripts, Bangers) a window
    # cut its digit on a straight edge - at rest Caveat 700's 1, 2 and 0 by 13-16 px, EB Garamond italic's 7 by 23, Playfair
    # Display italic's 3 by 17 (49 face-weights, scripts up to 39 px), and rolling digits by as much. Where the ink of a digit
    # a window holds (at rest or rolling) passes it by more than INK_SLACK em, THAT window grows by "wpad" = [left, right] px
    # - room for the ink of every digit it holds and for the comic shadow - and its strip stands wpad[0] px in: no digit
    # moves. Each column its own: one pad for the whole number would have widened the owner's comic "2" (its ink 2.6 px past,
    # slack 3.8) for the rolling 8 in the next column (7.2 px) and shown its cut shadow - a moved frame. Under the slack nothing
    # changes. (repair 2e, the owner's reviewer) In the comic form the window holds the digit's hard shadow as it holds its
    # ink: the shadow's right (the ink's + shx) is measured against the window's right, so a window grows where its shadow
    # passes it by more than the slack - the owner's comic "2" kept its ink but lost 8.6 px of its shadow on a straight edge.
    # shx is 0 in every other form: their windows are as they were
    wpad = None
    if verb == "count":
        for c in cells:
            if "lines" not in c:
                continue
            a_ = c["x"] - (c["mw"] - c["w"]) / 2       # (the window's left; its right a_ + mw, and shx more for the shadow)
            cut, need_l, need_r = 0.0, 0.0, 0.0
            for d in sorted({x for x in c["lines"] if x}):
                o_ = a_ + (c["mw"] - _sw(d, Fd, s)) / 2
                l_, r_ = _inkx(d, Fd)
                need_l = max(need_l, a_ - (o_ + l_ * s))
                need_r = max(need_r, o_ + r_ * s - (a_ + c["mw"]))
                cut = max(cut, need_l, need_r)          # (repair 2e: need_r is the shadow's pass; the ink's is need_r - shx)
            if cut > INK_SLACK * s:
                c["wpad"] = [math.ceil(need_l), math.ceil(need_r)]
    else:                                               # (a slide's one window and a whole number: the glyphs at their
        i0, i1, o_ = 0.0, wn, 0.0                       #  places with the chip's letter-spacing, the ink's extremes)
        for ch in num:
            l_, r_ = _inkx(ch, Fd)
            if r_ > l_:
                i0, i1 = min(i0, o_ + l_ * s), max(i1, o_ + r_ * s)
            o_ += _sw(ch, Fd, s, -0.01)
        if verb == "slide" and max(-i0, i1 - (wn + 8)) > INK_SLACK * s:     # (repair 2e: the comic shadow's pass, i1 + shx)
            wpad = [math.ceil(-i0), math.ceil(max(0.0, i1 - wn - 8))]
        if -i0 > INK_SLACK * s:                         # (repair 2d) the box holds the number's own ink past its
            boxes["n"][0] = i0                          # advances - an italic's swash before its origin (Playfair
        if i1 - wn > INK_SLACK * s:                     # Display italic's 3: 17 px), a script's last figure past its
            boxes["n"][2] = i1 + shx                    # end (Caveat's 0: 19 px) - only past INK_SLACK em: a lining
        #                                                 number's box as it was (a count's box "nr" above holds its digits)
    # (repair 2, the owner's sheet: a four-digit number's comma ran into the unit under it) how far the number's ink reaches
    # under a round digit's foot - a comma's tail. The unit under it starts this much lower in the block; the block's lowest
    # edge still stands on y 820 (M6), so the number moves up, never the unit down. (repair 2b, the reader) Measured against
    # the "0", which sits on the baseline in every face (its overshoot is inside the round(0.14 x size) gap), not against the
    # face's lowest digit: where the figures descend (old-style: Playfair Display's 3, 5, 7, 9 reach 0.15 em under the
    # baseline, Cormorant's 0.28 em) the lowest digit IS a tail, so the drop was 0 and the tails ran into the unit's ring.
    # In a lining face the "0" is the lowest digit or within 0.001 em of it (Inter's 9): the same distances, or 1 px
    drop = math.ceil(max(0.0, ib - _inkbox("0", Fd)[1]) * s)
    if form == "bar":
        boxes["b"] = [-28.0, 0.0, -18.0, cap]
    ut, ubt = _inkbox(unit, Fd)
    lay = None
    for su_k, side in ((UNIT_K[0], True), (UNIT_K[1], False)):
        su = round(su_k * s)
        wu = _sw(unit, Fd, su, UNIT_TRACK)
        rg = max(RING_PX[1], RING_PX[0] * su / 100)
        if side:                                        # beside: its letters' foot on the number's baseline, as the storyboards
            ux, uy = wn + round(0.12 * s), cap - Fd["C"] * su   # set it - number and unit read as one phrase. (repair 1 did it
            #                                             for the plate only; repair 2, the owner's sheet: hung from the cap
            #                                             line in the bar and comic forms it read as a footnote mark.) Its ring
            #                                             reaches under the baseline by its own width
        else:                                           # under: left-aligned under the number, its capitals' top round(0.14 x
            ux, uy = 0.0, cap + round(0.14 * s) + drop  # size) px under the number's baseline - and (repair 2) under a comma's
            #                                             tail by as much: the same clear gap under the number's lowest ink
        ub = uy + Fd["C"] * su                          # (its baseline)
        ink = [ux, ub - ut * su - rg, ux + wu + 2 * rg, ub + ubt * su + rg]     # (the ring lies OUTSIDE the letters: _page_numeral)
        bx = dict(boxes, u=ink)
        if form == "plate":                             # (seen on the paper style's frame: a ring in the plate's light colour
            nq = boxes.get("nr", boxes["n"])            # did not read on a bright photo - the plate holds the number AND the
            #                                             unit, the ring in the number's ink). (repair 2c, the reader and the
            #                                             sweep) It holds the number's box on every side: a comma's tail, a
            #                                             figure's tail or a currency sign passed its edge by up to 37 px (the
            #                                             hookdoc face's comma by 1-2). Over the cap line and under the baseline
            #                                             only past INK_SLACK em - a lining number's plate as it was
            bx["p"] = [min(-28.0, nq[0] - 28), min(-18.0, nq[1] - 18) if nq[1] < -INK_SLACK * s else -18.0,
                       max(nq[2], ink[2]) + 28, max(cap, ink[3], nq[3] if nq[3] - cap > INK_SLACK * s else cap) + 18]
        if form == "under":                             # (a rule in the accent 14 px under the unit's baseline, as wide as it)
            bx["r"] = [ux + rg, ub + 14, ux + rg + wu, ub + 22]
        x0, y0 = min(q[0] for q in bx.values()), min(q[1] for q in bx.values())
        x1, y1 = max(q[2] for q in bx.values()), max(q[3] for q in bx.values())
        if x1 - x0 <= NUM_ROOM:
            lay = (su, wu, rg, ux, uy, ub, bx, x0, y0, x1, y1, side)
            break
    if lay is None:
        raise PhotoFxSkip("the number is too wide for its place")
    su, wu, rg, ux, uy, ub, bx, x0, y0, x1, y1, side = lay
    bw, bh = math.ceil(x1 - x0), math.ceil(y1 - y0)
    capy = -y0                                          # (the number's cap line inside the block)
    tiers = [[("bl", [96, 820 - bh, 96 + bw, 820]), ("br", [1824 - bw, 820 - bh, 1824, 820])],     # (M6: the low zones by the
             [("tl", [96, 112 - capy, 96 + bw, 112 - capy + bh]),                                  #  block's lowest edge; the
              ("tr", [1824 - bw, 112 - capy, 1824, 112 - capy + bh])]]                             #  top ones by its cap line)
    zone, z, share = _zone(info, move, dur, tiers)
    gx, gy = z[0], z[1]
    rel = lambda q: [round(q[0] - x0, 2), round(q[1] - y0, 2), round(q[2] - x0, 2), round(q[3] - y0, 2)]    # noqa: E731
    absb = lambda q: [round(gx + q[0] - x0, 1), round(gy + q[1] - y0, 1), round(gx + q[2] - x0, 1), round(gy + q[3] - y0, 1)]   # noqa: E731
    doc = info.get("doc") if isinstance(info.get("doc"), dict) else {}
    dim = DIM_A[0] if _num(doc.get("dark"), 0.0) >= 0.60 else (DIM_A[2] if _num(doc.get("white"), 0.0) >= 0.25 else DIM_A[1])
    out = {"boxes": {"g": [gx, gy, bw, bh]},
           "bounds": {"g": [gx, gy, gx + bw, gy + bh], "ni": absb(bx["n"]), "ui": absb(bx["u"])},
           "pics": {},
           "texts": {"t": {"text": num, "x": round(gx - x0, 1), "y": round(gy - y0, 1), "w": round(wn, 1), "h": round(cap, 1), "size": s},
                     "u": {"text": unit, "x": round(gx + ux - x0, 1), "y": round(gy + uy - y0, 1), "w": round(wu + 2 * rg, 1),
                           "h": round(Fd["C"] * su, 1), "size": su}},
           "beat": {"kind": "numeral", "verb": verb, "zone": zone, "share": share, "form": form, "dim": dim, "s": s, "su": su,
                    "ring": round(rg, 2), "beside": side, "num": num, "unit": unit, "x0": round(-x0, 2), "capy": round(capy, 2),
                    "nbox": nbox, "wn": round(wn, 2), "shadow": [shx, shy], "edge": edge, "cells": cells,
                    "u": {"x": round(ux - x0, 2), "top": round(uy - y0, 2), "base": round(ub - y0, 2), "w": round(wu, 2)},
                    "parts": {k: rel(q) for k, q in bx.items() if k in ("b", "p", "r")},
                    "times": {"list": [[x["t"], x["e"]] for x in b["list"]], "out": b.get("out")}}}
    if wpad:                                            # (repair 2d) the slide window's pads (a count's: its cells' own)
        out["beat"]["wpad"] = wpad
    # (repair 2e, the owner's reviewer) the unit's ring is a mask and a rect that ended at the SVG's box (_page_numeral: the
    # letters' advance and the ring's width on each side, from the cap line less the ring down to 0.3 em and the ring under
    # the baseline): a round letter's overshoot over the cap line (Inter 0.6-0.9 px) and a first letter whose ink starts
    # before its origin (Montserrat Black 2.7 px, ExtraBold 2.0) were cut flat. "grow" = how far the ring passes that box on
    # each side (left, top, right, bottom), whole px rounded up, held where the grown box would reach the number's box at rest
    # (the unit beside it: on its left; under it: over its top) or pass the block - there the ring stays cut. At rest: the unit
    # comes on its own word, after a count has landed, so the room its rolling digits pass through ("nr") is empty by then.
    # The page draws the mask and the rect that far out; the SVG and its letters stay where they are. Kept only where not 0
    lo_, hi_ = None, None
    for i, ch in enumerate(unit):
        l_, r_ = _inkx(ch, Fd)
        if r_ > l_:
            o_ = rg + _sw(unit[:i], Fd, su, UNIT_TRACK)
            lo_ = o_ + l_ * su - rg if lo_ is None else min(lo_, o_ + l_ * su - rg)
            hi_ = o_ + r_ * su + rg if hi_ is None else max(hi_, o_ + r_ * su + rg)
    nq = bx["n"]
    reach = (-lo_ if lo_ is not None else 0.0, (ut - Fd["C"]) * su, (hi_ if hi_ is not None else 0.0) - (wu + 2 * rg),
             (ubt - 0.3) * su)
    room = (ux - (nq[2] if side else x0), (uy - rg) - (y0 if side else nq[3]), x1 - (ux + wu + 2 * rg),
            y1 - (ub + 0.3 * su + rg))
    grow = [min(math.ceil(a), max(0, math.floor(b))) if a > 0.05 else 0 for a, b in zip(reach, room)]
    if any(grow):
        out["beat"]["u"]["grow"] = grow
    return out


def _lay_stamp(pick, info, move, dur, T2):
    """a where-and-when stamp: the PLATE (the date's words, the display face, one cell a word) over the STRIP (the place, the
    text face, one cell a letter - typed), 6 px apart, both left edges on the block's; high on the left, or low on the left
    when a face is there. The typing clock: each place word's letters start on its word, one every
    min(the word's time to the next place word, its length + 0.10 s) / its letters, held to TYPE_STEP; a word starts when the
    one before is done. If that would start a word more than BEAT_SYNC after its own word, the strip is not typed: it steps on
    word by word, each on its word ("typed": False)"""
    Fd, Ft = T2
    b = pick["beats"]
    lst = b["list"]
    v = pick.get("v") if isinstance(pick.get("v"), dict) else {}
    sh = v["shape"] if isinstance(v.get("shape"), dict) else {}
    edge = 3 if sh.get("border") == "accent" else 0     # (the comic shape: a 3 px border and a hard shadow round every cell)
    rad = CORNER["tag"][("square", "soft", "round").index(sh["corner"])] if sh.get("corner") in ("square", "soft", "round") else 6
    dates = [(n, _shown(x)) for n, x in enumerate(lst) if x["r"] == "date"]
    places = [(n, _shown(x)) for n, x in enumerate(lst) if x["r"] == "place"]
    plate, hp, sp = [], 0, 0
    if dates:
        line = " ".join(w for _n, w in dates)
        if len(line) > STAMP_CHARS[1]:
            raise PhotoFxSkip("the date is too long for its plate")
        _cover(line, Fd)
        sp = round(PLATE_PX[0] * Fd["f"])
        if _sw(line, Fd, sp, 0.01) > PLATE_ROOM:
            sp = round(PLATE_PX[1] * Fd["f"])
        if _sw(line, Fd, sp, 0.01) > PLATE_ROOM:
            raise PhotoFxSkip("the date is too long for its plate")
        hp = round(Fd["C"] * sp + 0.72 * sp)
        plate = _cells([(n, (" " if k else "") + w) for k, (n, w) in enumerate(dates)], Fd, sp, 0.01, 22, 22)
        for k, c in enumerate(plate):
            c["id"], c["t"] = f"p{k}", round(max(0.034, lst[c["beat"]]["t"] - BEAT_LEAD), 3)
    line = " ".join(w for _n, w in places)
    if len(line) > STAMP_CHARS[0]:
        raise PhotoFxSkip("the place is too long for its strip")
    _cover(line, Ft)
    ss = round(STRIP_PX[0] * Ft["f"])
    if _sw(line, Ft, ss, 0.04) > STRIP_ROOM:
        ss = round(STRIP_PX[1] * Ft["f"])
    if _sw(line, Ft, ss, 0.04) > STRIP_ROOM:
        raise PhotoFxSkip("the place is too long for its strip")
    hs = round(Ft["C"] * ss + 0.80 * ss)
    letters, clock, free, typed = [], [], -1.0, True
    for k, (n, w) in enumerate(places):                 # (one cell a letter; a word's leading space in its first letter's cell)
        word = [(" " if k and j == 0 else "") + ch for j, ch in enumerate(w)]
        t, e = lst[n]["t"], lst[n]["e"]
        nxt = lst[places[k + 1][0]]["t"] if k + 1 < len(places) else None
        span = min(nxt - t, e - t + 0.10) if nxt is not None else e - t + 0.10
        step = round(_clamp(span / len(word), TYPE_STEP[0], TYPE_STEP[1]), 3)
        start = round(max(t, free), 3)
        if start - t > BEAT_SYNC + 1e-9:
            typed = False
        clock += [round(start + j * step, 3) for j in range(len(word))]
        letters += [(n, x) for x in word]
        free = round(start + len(word) * step, 3)
    if typed:
        strip = _cells(letters, Ft, ss, 0.04, 16, 16)
        for k, c in enumerate(strip):
            c["t"] = clock[k]
    else:                                               # (too fast to type: one cell a word, each on its own word)
        strip = _cells([(n, (" " if k else "") + w) for k, (n, w) in enumerate(places)], Ft, ss, 0.04, 16, 16)
        for c in strip:
            c["t"] = round(lst[c["beat"]]["t"], 3)
    for k, c in enumerate(strip):
        c["id"] = f"k{k}"
    sy = hp + 6 if plate else 0                         # (the strip 6 px under the plate)
    shd = 4 if edge else 0                              # (the comic shadow's reach)
    # (repair 2, the owner's sheet: the wipe drew the plate's first word narrow for two or three frames - a scaleX tween) a wipe
    # reveals and never changes a letter's width: the first plate cell stands in a holder of its rest size (and its comic
    # shadow's reach) that hides what lies outside it; holder and cell move against each other (_calls_stamp)
    hold = [plate[0]["w"] + shd, hp + shd] if plate and b["verb"] == "wipe" else None
    bw = max([c["x"] + c["w"] for c in plate + strip]) + shd
    bh = sy + hs + shd
    # (repair 1, seen on a forced frame) top left first, low left only when a face refuses it: one tier [bl, tl] chose by the
    # subject's share, and the subject box is a coarse "energy" box - it left a second person's head and hand at the bottom left
    # uncovered (no face was found there), and the strip lay across them. Top left is clear of the subtitles too, and the three
    # stamps of the test video stood there already
    tiers = [[("tl", [96, 96, 96 + bw, 96 + bh])], [("bl", [96, 820 - bh, 96 + bw, 820])]]
    zone, z, share = _zone(info, move, dur, tiers)
    gx, gy = z[0], z[1]
    texts = {}
    if plate:
        texts["t"] = {"text": "".join(c["text"] for c in plate), "x": gx, "y": gy, "w": plate[-1]["x"] + plate[-1]["w"], "h": hp,
                      "size": sp}
    texts["u" if plate else "t"] = {"text": "".join(c["text"] for c in strip), "x": gx, "y": gy + sy,
                                    "w": strip[-1]["x"] + strip[-1]["w"], "h": hs, "size": ss}
    return {"boxes": {"g": [gx, gy, bw, bh]}, "bounds": {"g": [gx, gy, gx + bw, gy + bh]}, "pics": {}, "texts": texts,
            "beat": {"kind": "stamp", "verb": b["verb"], "zone": zone, "share": share, "typed": typed, "edge": edge,
                     "radius": min(rad, 16), "plate": plate, "strip": strip, "hp": hp, "sp": sp, "hs": hs, "ss": ss, "sy": sy,
                     "hold": hold,
                     "times": {"list": [[x["t"], x["e"]] for x in lst], "out": b.get("out")}}}


# ------------------------------------------------------------------ the pictures a treatment shows (its own small copies)
def _load(path, need, crop=None):
    """the picture as the page shows it (EXIF turned, RGB), decoded no bigger than it is drawn: need(w, h) -> the share of its
    size the drawing uses (a JPEG is opened reduced - one small decode a treated shot, the 8 GB PC); crop = [x, y, w, h] source
    px, cut out first -> (the picture, the share still to resize by)"""
    from PIL import Image, ImageOps
    src = Image.open(path)
    try:
        w0, h0 = src.size
        turned = (src.getexif() or {}).get(274) in (5, 6, 7, 8)
        ow, oh = (h0, w0) if turned else (w0, h0)
        if ow < 1 or oh < 1:
            raise PhotoFxSkip("the picture could not be read")
        cw, ch = (max(1.0, float(crop[2])), max(1.0, float(crop[3]))) if crop else (ow, oh)
        f = min(1.0, max(1e-4, float(need(cw, ch))))
        if f < 1.0 and (src.format or "").upper() in ("JPEG", "MPO"):
            src.draft("RGB", (max(1, math.ceil(w0 * f)), max(1, math.ceil(h0 * f))))
        im = ImageOps.exif_transpose(src).convert("RGB")
    finally:
        src.close()
    r = im.width / ow                                  # (a reduced decode: the crop box and the factor follow it)
    if crop:
        x0, y0 = _clamp(int(round(crop[0] * r)), 0, im.width - 1), _clamp(int(round(crop[1] * r)), 0, im.height - 1)
        x1 = _clamp(int(round((crop[0] + crop[2]) * r)), x0 + 1, im.width)
        y1 = _clamp(int(round((crop[1] + crop[3]) * r)), y0 + 1, im.height)
        im = im.crop((x0, y0, x1, y1))
    return im, f / r


def _save(ctx, im, name, quality):
    d = os.path.join(ctx.hf, "media")
    os.makedirs(d, exist_ok=True)
    im.save(os.path.join(d, name), "JPEG", quality=quality)
    return "media/" + name


def _pic(ctx, sid, tag, path, bw, bh, k, crop=None):
    """the treatment's own copy of a picture: resized DOWN (LANCZOS, never up) so it just covers bw*k x bh*k (k = the largest
    drawn scale), saved as hf/media/phx<id><tag>.jpg quality 90 -> "media/phx<id><tag>.jpg" (never a ctx.media copy)"""
    from PIL import Image
    tw, th = max(1.0, bw * k), max(1.0, bh * k)
    im, g = _load(path, lambda w, h: max(tw / w, th / h), crop)
    if g < 1.0 - 1e-6:
        size = (max(1, min(im.width, int(math.ceil(im.width * g - 1e-6)))), max(1, min(im.height, int(math.ceil(im.height * g - 1e-6)))))
        if size != im.size:
            im = im.resize(size, getattr(Image, "Resampling", Image).LANCZOS)
    return _save(ctx, im, f"phx{sid}{tag}.jpg", 90)


def _bed(ctx, sid, path, wash=None):
    """the blurred backdrop, made once as a small picture (no blur rule on the page): fitted to 480x270, GaussianBlur(10),
    brightness x0.34, colour x0.8 -> "media/phx<id>z.jpg" (quality 85), shown as a background-size:cover div.
    wash (gen 4, 2026-12-06: the skin's ground, "#rrggbb"): colour x0.8, then 60 % of that ground over it instead of the
    brightness cut - a pale bed on a light style, a dark one on a dark style; the same file, size and quality"""
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    im, _g = _load(path, lambda w, h: max(480.0 / w, 270.0 / h))
    im = ImageOps.fit(im, (480, 270), getattr(Image, "Resampling", Image).LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(10))
    if wash:                                           # (the house's third brightness is a house value: a light style's print lay on a black bed)
        im = ImageEnhance.Color(im.convert("RGB")).enhance(0.8)
        im = Image.blend(im, Image.new("RGB", im.size, tuple(int(wash[i:i + 2], 16) for i in (1, 3, 5))), 0.6)
    else:
        im = ImageEnhance.Color(ImageEnhance.Brightness(im).enhance(0.34)).enhance(0.8)
    return _save(ctx, im, f"phx{sid}z.jpg", 85)


def _tone_pic(ctx, sid, path, bw, bh, k, crop, dark, mid, light, ground=None):
    """(2026-12-06, release 1.1) a toned photo's picture, made once (no filter rule on the page): cut and resized as _pic does (DOWN
    only, LANCZOS, just covering bw*k x bh*k), its grey levels stretched (autocontrast, TONE_CUT % each end) and redrawn from dark
    through mid to light; ground ("#rrggbb", a captioned one): it fades into that ground from TONE_FADE[0] of its height, solid
    from TONE_FADE[1] -> "media/phx<id>c.jpg" (quality 90: the frame's own file name, one picture)"""
    from PIL import Image, ImageOps
    tw, th = max(1.0, bw * k), max(1.0, bh * k)
    im, g = _load(path, lambda w, h: max(tw / w, th / h), crop)
    if g < 1.0 - 1e-6:
        size = (max(1, min(im.width, int(math.ceil(im.width * g - 1e-6)))), max(1, min(im.height, int(math.ceil(im.height * g - 1e-6)))))
        if size != im.size:
            im = im.resize(size, getattr(Image, "Resampling", Image).LANCZOS)
    im = ImageOps.colorize(ImageOps.autocontrast(ImageOps.grayscale(im), cutoff=TONE_CUT), black=dark, white=light, mid=mid)
    if ground:
        a, b = TONE_FADE[0] * im.height, TONE_FADE[1] * im.height
        col = Image.new("L", (1, im.height))
        col.putdata([0 if y < a else (255 if y >= b else int(round(255 * (y - a) / (b - a)))) for y in range(im.height)])
        im = Image.composite(Image.new("RGB", im.size, ground), im, col.resize(im.size))
    return _save(ctx, im, f"phx{sid}c.jpg", 90)


_CO = {}                          # (round 3) (file, size, time) -> its colourfulness: a picture is measured once


def colour_of(path):
    """(2026-12-06, release 1.1, round 3) how much colour of its own a picture has: the colourfulness of Hasler and Suesstrunk
    (2003) - the spread of the opponent colours rg = r - g and yb = (r + g) / 2 - b, plus 0.3 x the length of their mean - on a 64
    x 64 copy (a JPEG decoded reduced; PIL and plain sums only, so the same number on every PC). A grey or toned print scores low
    whatever its tint (its colours do not spread); a blue sky over red flags scores high -> 0 .. about 110 (TONE_GREY reads it).
    Kept by file, size and time. Raises OSError / PIL's errors on a picture that cannot be read (the caller: not grey)"""
    from PIL import Image
    st = os.stat(path)
    key = (os.path.normcase(os.path.abspath(path)), st.st_size, int(st.st_mtime))
    if key not in _CO:
        with Image.open(path) as src:
            if (src.format or "").upper() in ("JPEG", "MPO"):
                src.draft("RGB", (256, 256))
            im = src.convert("RGB")
        px = im.resize((64, 64), getattr(Image, "Resampling", Image).BOX).tobytes()
        n = len(px) // 3
        rg = [px[k] - px[k + 1] for k in range(0, 3 * n, 3)]
        yb = [(px[k] + px[k + 1]) / 2.0 - px[k + 2] for k in range(0, 3 * n, 3)]
        ma, mb = sum(rg) / n, sum(yb) / n
        spread = math.sqrt(sum((x - ma) ** 2 for x in rg) / n + sum((x - mb) ** 2 for x in yb) / n)
        _CO[key] = round(spread + 0.3 * math.sqrt(ma * ma + mb * mb), 2)
    return _CO[key]


def _bed_pic(ctx, sid, path, ground):
    """(2026-12-06, release 1.1, round 3) the bed's picture, made once (no blur rule on the page), as the print's bed is: the photo
    fitted to BED_PX, its colour x BED_COLOUR, blurred (BED_BLUR), then BED_MIX of the way to the stage's ground ("#rrggbb": the
    member's skin's ground, the style's own stage's or the house's) - a dark bed in a dark style, a light one in a light style
    -> "media/phx<id>z.jpg" (quality 85, the print's bed's own name and size)"""
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps
    im, _g = _load(path, lambda w, h: max(BED_PX[0] / w, BED_PX[1] / h))
    im = ImageOps.fit(im, BED_PX, getattr(Image, "Resampling", Image).LANCZOS)
    im = ImageEnhance.Color(im).enhance(BED_COLOUR).filter(ImageFilter.GaussianBlur(BED_BLUR))
    g = _mix(ground, ground, 0.0)                      # (any # hex the stage carries, as "#rrggbb")
    im = Image.blend(im, Image.new("RGB", im.size, tuple(int(g[i:i + 2], 16) for i in (1, 3, 5))), BED_MIX)
    return _save(ctx, im, f"phx{sid}z.jpg", 85)


def _solve8(rows, rhs):
    """(2026-12-07, release 1.3) the linear system rows . x = rhs (8 x 8) by Gauss with a pivot search - plain Python, so the eight
    numbers of the room's perspective are the same on every PC (the file imports nothing for algebra) -> the eight numbers"""
    a = [[float(x) for x in row] + [float(r)] for row, r in zip(rows, rhs)]
    n = len(a)
    for c in range(n):
        p = c
        for r in range(c + 1, n):                      # (the largest pivot: the system stays well behaved)
            if abs(a[r][c]) > abs(a[p][c]):
                p = r
        if abs(a[p][c]) < 1e-12:
            raise PhotoFxSkip("the room's screen could not be drawn")
        a[c], a[p] = a[p], a[c]
        for r in range(c + 1, n):
            f = a[r][c] / a[c][c]
            for j in range(c, n + 1):
                a[r][j] -= f * a[c][j]
    x = [0.0] * n
    for r in range(n - 1, -1, -1):
        s = a[r][n]
        for j in range(r + 1, n):
            s -= a[r][j] * x[j]
        x[r] = s / a[r][r]
    return x


def _room_pic(ctx, sid, path, crop, wall, side, ground, ink, hair, shade):
    """(2026-12-07, release 1.3) a photo in a drawn room's picture, made once with PIL (no transform, filter or blend on the page):
    the whole screen at ROOM_IN - the stage's ground; a vignette toward shade ("#rrggbb", None: none); the screen's own light on the
    floor under its foot (repair 2: a soft mirror of the picture's lowest strip, fading away from the foot, only on the floor;
    repair 3: each column mirrored about its own foot, so the light follows the turned wall's slanted foot; on a light ground it
    mostly reads as a soft shade); the photo (cut to crop, made DOWN only) warped onto the room's turned back wall; the room's four
    edges in ink and, where the ink is light (a dark ground), a fine floor grid and its cross lines - a dark ink draws no floor
    lines (repair 4) - never on the photo, falling away from the screen (repair 2); a hairline in ink round the screen; the foot
    line in hair (the accent made readable) under its lower edge -> "media/phx<id>c.jpg" (quality 90: the frame's own file name,
    one picture)"""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    rs = getattr(Image, "Resampling", Image)
    rgb_ = lambda c_: tuple(int(c_[i:i + 2], 16) for i in (1, 3, 5))   # noqa: E731 - "#rrggbb" -> (r, g, b)
    ground, ink, hair = _mix(ground, ground, 0.0), _mix(ink, ink, 0.0), _mix(hair, hair, 0.0)   # (any # hex a stage carries)
    pw, ph_ = round(W * ROOM_IN), round(H * ROOM_IN)
    s = ROOM_IN                                        # (screen px -> picture px)
    im = Image.new("RGB", (pw, ph_), rgb_(ground))
    if shade:                                          # (a soft fall to the shade in the corners, only where the style shows one)
        cells = Image.new("L", (96, 54))
        vals = []
        for j in range(54):
            for i in range(96):
                d = math.hypot((i + 0.5 - 48) / 48, (j + 0.5 - 27) / 27) / math.sqrt(2)
                vals.append(round(255 * ROOM_VIG * min(1.0, max(0.0, (d - 0.55) / 0.45)) ** 2))
        cells.putdata(vals)
        im.paste(rgb_(_mix(shade, shade, 0.0)), (0, 0, pw, ph_), cells.resize((pw, ph_), rs.BICUBIC))
    px, wu, near = _room_geo(wall, side)
    quad = [(x * s, y * s) for x, y in _room_quad(px, wu, side)]   # (the TRUE corners, picture px, not rounded)
    # the photo: made at the near side's scale (the largest on the screen), then warped onto the four corners pushed 1.5 px out
    # (the mask's edge then never samples outside the photo)
    tw, th = wu * near * s, ROOM_WALL * near * s
    pho, g = _load(path, lambda w, h: max(tw / w, th / h), crop)
    if g < 1.0 - 1e-6:
        size = (max(1, min(pho.width, int(math.ceil(pho.width * g - 1e-6)))), max(1, min(pho.height, int(math.ceil(pho.height * g - 1e-6)))))
        if size != pho.size:
            pho = pho.resize(size, rs.LANCZOS)
    mx, my = sum(x for x, _y in quad) / 4, sum(y for _x, y in quad) / 4
    out = []
    for x, y in quad:
        d = math.hypot(x - mx, y - my)
        out.append((x + (x - mx) / d * 1.5, y + (y - my) / d * 1.5))
    ox, oy = int(math.floor(min(x for x, _y in out))), int(math.floor(min(y for _x, y in out)))
    bw, bh = int(math.ceil(max(x for x, _y in out))) - ox, int(math.ceil(max(y for _x, y in out))) - oy
    rows, rhs = [], []
    for (X, Y), (x, y) in zip(out, ((0, 0), (pho.width, 0), (pho.width, pho.height), (0, pho.height))):
        X, Y = X - ox, Y - oy                          # (PIL maps an OUTPUT point to its source point)
        rows += [[X, Y, 1, 0, 0, 0, -x * X, -x * Y], [0, 0, 0, X, Y, 1, -y * X, -y * Y]]
        rhs += [x, y]
    warped = pho.transform((bw, bh), getattr(Image, "Transform", Image).PERSPECTIVE, _solve8(rows, rhs), rs.BICUBIC)
    m = Image.new("L", (bw * ROOM_SS, bh * ROOM_SS), 0)
    ImageDraw.Draw(m).polygon([((x - ox) * ROOM_SS, (y - oy) * ROOM_SS) for x, y in quad], fill=255)
    msk = m.resize((bw, bh), rs.LANCZOS)
    n = 0 if _luminance(ink) > _luminance(ground) else 1   # (0: a light ink on a dark ground, 1: a dark ink)
    vp = px(0, 0, ROOM_DEPTH)                          # (every line that runs in depth points at the wall's centre)
    cs = _room_quad(px, wu, side)                      # (the same corners in screen px)
    # (repair 2, 2026-12-07) the screen's own light on the floor: the strip of the picture over the foot, as it stands with the
    # photo on it (its ground, a vignette), turned upside down under the foot and blurred; its share falls as (1 - j / depth) ** 1.6,
    # j the distance under the foot, and it is held to the floor between the two lower room edges. Pasted BEFORE the photo, so no
    # light lies on the photo. (repair 3, 2026-12-07) The foot slants - the wall is turned, its lower edge falls 48 picture px from
    # end to end on a 3:2 screen - and a strip cut level at the foot's mean height left the floor under the foot's higher half
    # bare: a thin wedge closed by a level edge. So the strip follows the foot: the picture is sheared (an affine map) until the
    # foot lies level, the strip is cut, turned and blurred there, then sheared back. Every column is mirrored about its own foot,
    # and the light starts right under the foot, the same under both its ends
    ll, lr = quad[3], quad[2]
    sl = (lr[1] - ll[1]) / (lr[0] - ll[0])             # (the foot's slope: in column x the foot lies at f0 + sl * x, picture px)
    f0 = ll[1] - sl * ll[0]
    dep = int(ROOM_SPILL_D * s)
    top = int(math.floor(min(f0, f0 + sl * pw))) - 1   # (the foot's highest and lowest rows over the picture's whole width: the
    low = int(math.ceil(max(f0, f0 + sl * pw))) + 1    #  strip's source is whole in every column, so its blur never reads a gap)
    aff, flip = getattr(Image, "Transform", Image).AFFINE, getattr(Image, "Transpose", Image).FLIP_TOP_BOTTOM
    y0 = top - dep - 1                                 # (the source's first row)
    src = im.crop((0, y0, pw, low + 1))
    src.paste(warped, (ox, oy - y0), msk)
    sm = Image.new("L", src.size, 0)                   # (the light comes from the photo only: the screen's own mask, turned too)
    sm.paste(msk, (ox, oy - y0))
    up = (1, 0, 0, sl, 1, f0 - dep - y0)               # (PIL maps an output point to its source: the strip's row r in column x
    #                                                    is the picture's row dep - r over that column's foot)
    lay = src.transform((pw, dep), aff, up, rs.BILINEAR).transpose(flip).filter(ImageFilter.GaussianBlur(ROOM_SPILL_B * s))
    al = sm.transform((pw, dep), aff, up, rs.BILINEAR).transpose(flip)
    del src, sm                                        # (freed at once: the ink's large masks come next, and a member's PC may be
    #                                                    short of memory)
    ramp = Image.new("L", (1, dep))
    ramp.putdata([round(255 * ROOM_SPILL[n] * (1 - j / dep) ** 1.6) for j in range(dep)])
    al = ImageChops.multiply(al, ramp.resize((pw, dep), rs.NEAREST))
    al = al.filter(ImageFilter.GaussianBlur(ROOM_SPILL_B * s * 0.6))
    down = (1, 0, 0, -sl, 1, top - f0)                 # (back: the band's row r in column x is the strip's row top + r - foot;
    tall = low - top + dep                             #  over the foot, outside the strip, the band is 0: no light)
    lay = lay.transform((pw, tall), aff, down, rs.BILINEAR)
    al = al.transform((pw, tall), aff, down, rs.BILINEAR)

    def far(p_):                                       # (a lower room edge's far end, 3000 picture px out: PIL clips it)
        dx, dy = p_[0] * s - vp[0] * s, p_[1] * s - vp[1] * s
        ln = math.hypot(dx, dy)
        return p_[0] * s + dx / ln * 3000, p_[1] * s + dy / ln * 3000

    fl = Image.new("L", (pw, ph_), 0)                  # (the floor: no light on the walls, its own edge softened)
    ImageDraw.Draw(fl).polygon([ll, lr, far(cs[2]), far(cs[3])], fill=255)
    fl = fl.filter(ImageFilter.GaussianBlur(3)).crop((0, top, pw, top + tall))
    im.paste(lay, (0, top), ImageChops.multiply(al, fl))
    del lay, al, fl                                    # (repair 3: the light's working pictures, freed before the ink's masks)
    im.paste(warped, (ox, oy), msk)
    # the ink: one mask at ROOM_SS times the size, reduced, the ink pasted through it
    k2 = s * ROOM_SS
    at = lambda p_: (p_[0] * k2, p_[1] * k2)           # noqa: E731 - screen px -> the mask's px
    lw = round(ROOM_PX[0] * ROOM_IN * ROOM_SS)
    m = Image.new("L", (pw * ROOM_SS, ph_ * ROOM_SS), 0)
    dr = ImageDraw.Draw(m)

    def ray(p_, fill):                                 # (from a point away from the vanishing point, 3000 px: PIL clips it)
        dx, dy = p_[0] - vp[0], p_[1] - vp[1]
        ln = math.hypot(dx, dy)
        dr.line([at(p_), at((p_[0] + dx / ln * 3000, p_[1] + dy / ln * 3000))], fill=fill, width=lw)

    floor = round(255 * ROOM_LINE[n])
    if floor > 0:                                      # (repair 4, 2026-12-07) a dark ink's share is 0 (ROOM_LINE): its floor
        #                                                stays clean, so the two loops are skipped - no line is drawn with fill 0
        for i in range(1, ROOM_RAYS + 1):              # the floor's lines, from the screen's lower edge toward the viewer
            ray(px(-wu / 2 + i * wu / (ROOM_RAYS + 1), ROOM_WALL / 2, ROOM_DEPTH), floor)
        for j in range(1, ROOM_RINGS + 1):             # its cross lines, wider apart toward the viewer
            z = ROOM_DEPTH - j * ROOM_STEP
            dr.line([at(px(-wu / 2, ROOM_WALL / 2, z)), at(px(wu / 2, ROOM_WALL / 2, z))], fill=floor, width=lw)
    for c_ in cs:                                      # the room's four edges, where two walls meet
        ray(c_, round(255 * ROOM_EDGE[n]))
    scr = [(x * ROOM_SS, y * ROOM_SS) for x, y in quad]
    dr.polygon(scr, fill=0)                            # (no line lies on the photo)
    dr.line([scr[3], scr[0], scr[1], scr[2]], fill=round(255 * ROOM_HAIR), width=round(ROOM_PX[1] * ROOM_IN * ROOM_SS), joint="curve")
    # (repair 2, 2026-12-07) the fade (ROOM_FADE = (D, fmin, g)): a 192 x 108 grid of values, one a 10 px cell (plain Python, as
    # the vignette's cells), from each cell's distance to the screen's box grown by 12 px - the hairline lies more than a cell
    # inside it, so it keeps its full strength - enlarged BICUBIC and multiplied into the reduced mask
    bx0, bx1 = min(x for x, _y in cs) - 12, max(x for x, _y in cs) + 12
    by0, by1 = min(y for _x, y in cs) - 12, max(y for _x, y in cs) + 12
    cells = Image.new("L", (192, 108))
    vals = []
    for j in range(108):
        for i in range(192):
            X, Y = (i + 0.5) * W / 192, (j + 0.5) * H / 108
            d = math.hypot(max(bx0 - X, 0, X - bx1), max(by0 - Y, 0, Y - by1))
            vals.append(round(255 * (ROOM_FADE[1] + (1 - ROOM_FADE[1]) * max(0.0, 1 - d / ROOM_FADE[0]) ** ROOM_FADE[2])))
    cells.putdata(vals)
    mk = ImageChops.multiply(m.resize((pw, ph_), rs.LANCZOS), cells.resize((pw, ph_), rs.BICUBIC))
    im.paste(rgb_(ink), (0, 0, pw, ph_), mk)
    # the foot line: the accent made readable, ROOM_PX[2] px under the screen's lower edge (it covers the photo's lower seam)
    foot = ROOM_PX[2] * s
    m = Image.new("L", (pw * ROOM_SS, ph_ * ROOM_SS), 0)
    ImageDraw.Draw(m).polygon([(ll[0] * ROOM_SS, ll[1] * ROOM_SS), (lr[0] * ROOM_SS, lr[1] * ROOM_SS),
                               (lr[0] * ROOM_SS, (lr[1] + foot) * ROOM_SS), (ll[0] * ROOM_SS, (ll[1] + foot) * ROOM_SS)], fill=255)
    im.paste(rgb_(hair), (0, 0, pw, ph_), m.resize((pw, ph_), rs.LANCZOS))
    return _save(ctx, im, f"phx{sid}c.jpg", 90)


# ------------------------------------------------------------------ the timeline (literal numbers, 3 decimals, ids only)
def _f(v):
    s = f"{float(v):.3f}"
    return "0.000" if s == "-0.000" else s


def _vars(d):
    return "{" + ",".join(f'{k}:"{v}"' if isinstance(v, str) else f"{k}:{_f(v)}" for k, v in d.items()) + "}"


def _from_to(eid, a, b, d, ease, at):
    return f'tl.fromTo("#{eid}",{_vars(a)},{_vars({**b, "duration": d, "ease": ease})},{_f(at)});'


def _to(eid, b, d, ease, at):
    return f'tl.to("#{eid}",{_vars({**b, "duration": d, "ease": ease})},{_f(at)});'


def _calls_numeral(L, t0, dur, e):
    """the numeral's timeline (plan 5.7): a count ENDS on the number's word, every other entrance starts BEAT_LEAD before
    its word; the dim comes with the number; the exit at "out" takes the group and the dim"""
    B = L["beat"]
    (tn, _en), (tu, _eu) = B["times"]["list"]
    out, verb, calls = B["times"]["out"], B["verb"], []
    if verb == "count":
        a0 = t0 + tn - COUNT_S
        for c in B["cells"]:
            if "lines" in c:
                r = len(c["lines"]) - 1
                calls.append((e + c["id"], "in", 0, {"yPercent": 0, "opacity": 0}, {"yPercent": -100.0 * r / (r + 1), "opacity": 1},
                              COUNT_S, COUNT_EASE, a0))
            else:
                calls.append((e + c["id"], "in", 0, {"opacity": 0}, {"opacity": 1}, 0.30, "power2.out", a0))
        calls.append((e + "z", "in", 0, {"opacity": 0}, {"opacity": 1}, DIM_IN[0], "none", a0))
    else:
        a0 = t0 + max(0.034, tn - BEAT_LEAD)
        if verb == "slide":
            calls.append((e + "n", "in", 0, {"yPercent": 110, "opacity": 1}, {"yPercent": 0, "opacity": 1}, 0.36, "expo.out", a0))
        else:
            calls.append((e + "n", "in", 0, {"y": 24, "opacity": 0}, {"y": 0, "opacity": 1}, 0.30, "power3.out", a0))
        calls.append((e + "z", "in", 0, {"opacity": 0}, {"opacity": 1}, DIM_IN[1], "none", t0 + max(0.034, tn - BEAT_LEAD - 0.19)))
    if B["edge"]:                                       # (repair 2) the number's soft edge, a still copy under it: it comes in
        if verb == "whole":                             # with the number - rising with it when it comes in whole, firming up
            calls.append((e + "h", "in", 0, {"y": 24, "opacity": 0}, {"y": 0, "opacity": 1}, 0.30, "power3.out", a0))
        elif verb == "slide":                           # through the slide, full when the number stands
            calls.append((e + "h", "in", 0, {"opacity": 0}, {"opacity": 1}, 0.36, "power2.in", a0))
        else:                                           # (repair 2b, the reader) and over a count's last EDGE_IN s only, as
            #                                             its columns come to rest: over the whole count a dark copy of the
            #                                             FINAL digits stood under the white ones still rolling past it
            calls.append((e + "h", "in", 0, {"opacity": 0}, {"opacity": 1}, EDGE_IN, "power2.in", a0 + COUNT_S - EDGE_IN))

    if B["form"] == "bar":
        calls.append((e + "b", "in", 0, {"scaleY": 0, "opacity": 1}, {"scaleY": 1, "opacity": 1}, 0.26, "power3.out", a0))
    if B["form"] == "plate":
        calls.append((e + "p", "in", 0, {"opacity": 0}, {"opacity": 1}, 0.20, "power2.out", a0))
    au = t0 + max(0.034, tu - BEAT_LEAD)
    calls.append((e + "u", "in", 1, {"y": 12, "opacity": 0}, {"y": 0, "opacity": 1}, 0.25, "power2.out", au))
    if B["form"] == "under":
        calls.append((e + "b", "in", 1, {"scaleX": 0, "opacity": 1}, {"scaleX": 1, "opacity": 1}, 0.28, "power3.out", au + 0.10))
    if out is not None:
        calls.append((e + "g", "out", None, None, {"opacity": 0}, BEAT_EXIT, "power2.in", t0 + out))
        calls.append((e + "z", "out", None, None, {"opacity": 0}, BEAT_EXIT, "none", t0 + out))
    return calls


def _calls_stamp(L, t0, dur, e):
    """the stamp's timeline (plan 5.7): the plate's first word by the verb and its later words by opacity, each BEAT_LEAD
    before its word; every strip cell on its own time (a letter's own tween, STEP_S); the last cursor blinks twice after the
    last letter (a blink that would start later than "out" - 0.05, or end after the cut, is left out with the ones after
    it); the exit at "out" takes the group"""
    B = L["beat"]
    out, calls = B["times"]["out"], []
    first = {"drop": ({"y": -18, "opacity": 0}, {"y": 0, "opacity": 1}, 0.25, "power3.out"),
             "slide": ({"x": -24, "opacity": 0}, {"x": 0, "opacity": 1}, 0.25, "power3.out")}
    for k, c in enumerate(B["plate"]):
        # (repair 2, the owner's sheet: a scaleX tween drew the first word narrow) the wipe: the holder moves in from the left
        # and the cell inside it out by as much, with one ease - the letters stand still at their rest width while the holder's
        # edge passes over them
        if k == 0 and B["hold"]:
            hw = B["hold"][0]
            calls.append((e + "w", "in", c["beat"], {"x": -hw, "opacity": 1}, {"x": 0, "opacity": 1}, 0.20, "power2.out",
                          t0 + c["t"]))
            a, b, d, ease = {"x": hw, "opacity": 1}, {"x": 0, "opacity": 1}, 0.20, "power2.out"
        elif k == 0:
            a, b, d, ease = first[B["verb"]]
        else:
            a, b, d, ease = {"opacity": 0}, {"opacity": 1}, 0.10, "power2.out"
        calls.append((e + c["id"], "in", c["beat"], a, b, d, ease, t0 + c["t"]))
    for c in B["strip"]:
        calls.append((e + c["id"], "in", c["beat"], {"opacity": 0}, {"opacity": 1}, STEP_S, "none", t0 + c["t"]))
    last = B["strip"][-1]["t"] + STEP_S
    for n, op in enumerate((0, 1, 0)):
        at = t0 + last + CURSOR[1] * (n + 1)
        if (out is not None and at > t0 + out - 0.05) or at + STEP_S > t0 + dur:
            break
        calls.append((e + "c", "blink", None, None, {"opacity": op}, STEP_S, "none", at))
    if out is not None:
        calls.append((e + "g", "out", None, None, {"opacity": 0}, BEAT_EXIT, "power2.in", t0 + out))
    return calls


def beat_calls(L, t0, dur, e=""):
    """(2026-12-07, release 2.0) the timeline of a laid-out beat pick (layout()'s result with "beat") as data -> [(id, kind,
    beat, a, b, d, ease, at), ...]: id = e + the element's own letters (e = "phx<shot id>"; "" gives them bare); kind "in"
    (a fromTo from a to b), "out" or "blink" (a to b); beat = the index of the beat in the pick's list it belongs to, or None;
    d its length, at the video second (t0 = the shot's start). The drawer writes these calls in this order; the timing report
    reads the same list. Refused (PhotoFxSkip): more than BEAT_CALLS calls; an entrance that starts before t0 + 0.034 or a call
    that ends after t0 + dur; an element with two entrances, or a to on an element before its entrance has ended (the
    seek-safe rule of plan 5.3)"""
    row = BEAT_TABLE[L["beat"]["kind"]]
    t0, dur = float(t0), float(dur)
    calls = [(i, k, n, a, b, round(d, 3), ease, round(at, 3)) for i, k, n, a, b, d, ease, at in row["calls"](L, t0, dur, e)]
    if len(calls) > BEAT_CALLS:
        raise PhotoFxSkip("too many text beats for one photo")
    ends = {}
    for i, k, _n, _a, _b, d, _ease, at in calls:
        if at + d > t0 + dur + 1e-6 or (k == "in" and at < t0 + 0.034 - 1e-6):
            raise PhotoFxSkip("the text beats would run outside their shot")
        if k == "in":
            if i in ends:
                raise PhotoFxSkip("the text beats cannot be read")
            ends[i] = at + d
    for i, k, _n, _a, _b, _d, _ease, at in calls:
        if k != "in" and at < ends.get(i, -1.0) - 1e-6:
            raise PhotoFxSkip("the text beats cannot be read")
    return calls


def _colour(v, d):
    return v if isinstance(v, str) and _HEX.fullmatch(v) else d


def _luminance(hexc):
    """the relative luminance (0-1) of a # + 3 / 6 / 8 hex colour"""
    h = hexc.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]


def _mix(a, b, t):
    """colour a moved the share t toward colour b (# + 3 / 6 / 8 hex each, an alpha left out) -> "#rrggbb" """
    rgb = []
    for c in (a, b):
        h = c.lstrip("#")
        if len(h) == 3:
            h = "".join(x * 2 for x in h)
        rgb.append([int(h[i:i + 2], 16) for i in (0, 2, 4)])
    return "#" + "".join(f"{int(round(x + (y - x) * t)):02x}" for x, y in zip(*rgb))


def _contrast(a, b):
    """the contrast ratio (1-21) of two colours"""
    la, lb = _luminance(a), _luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _tone2(ground, accent, ink):
    """the circle's second tone: the accent, darkened until the ink reads on it (7:1) while it still stands apart from the ground
    (1.35:1) - the first of eight shades that does both. None does (a light stage, an accent that is the ground's own colour):
    the ground moved a fifth toward the accent"""
    for s in (0.68, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0):
        tone = _mix(accent, "#000000", s)
        if _contrast(tone, ground) >= 1.35 and _contrast(ink, tone) >= 7.0:
            return tone
    return _mix(ground, accent, 0.20)


def _rgba(hexc, a):
    """a # + 3 / 6 / 8 hex colour (its own alpha left out) at the alpha a -> "rgba(r,g,b,a)", a written like .9 / .16 / 0"""
    h = hexc.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    al = f"{a:.2f}".rstrip("0").rstrip(".")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{al[1:] if al.startswith('0.') else al})"


def _toward(c, goal, ground, need=3.0):
    """colour c moved toward `goal` in steps of 10 % until it reads on `ground` (a contrast of `need`) -> "#rrggbb" """
    for k in range(11):
        m = _mix(c, goal, k / 10)
        if _contrast(m, ground) >= need:
            return m
    return _mix(goal, goal, 0.0)


def _plate(pa, pb, pt):
    """the colours of a chip / title / name bar from the plan's own three -> (dk: the plate and the shade - the darker of its
    background and text, 35 % toward black; light: the ink on it; stroke: the accent, moved toward the ink until it reads 3:1)"""
    dark, light = (pb, pt) if _luminance(pb) <= _luminance(pt) else (pt, pb)
    dk = _mix(dark, "#000000", 0.35)
    if _contrast("#ffffff", dk) < 7.0:
        dk = "#0b0f16"
    light = _mix(light, light, 0.0)
    if _contrast(light, dk) < 7.0:
        light = "#ffffff"
    return dk, light, _toward(pa, light, dk)


def _stage(name, pa, pb, pt):
    """the colours of a card's stage from the plan's own three -> {"ground", "ink", "accent", "border", "vars" (the grid's
    lines, for the wrapper's style), "flat" / "soft" (its shadows, None = the dark grid's own), "key" (a hairline round a white
    print)} - or None when the palette cannot carry the stage (its text would not read 7:1, or it is too close to the dark grid):
      paper   the plan's text colour, 6 % toward its accent and 10 % toward its background; the ink = its background
      tint    the plan's background moved 24 / 18 / 12 % toward its accent (the most that still reads)"""
    if name == "paper":
        ground = _mix(_mix(pt, pa, 0.06), pb, 0.10)
        ink = _mix(pb, pb, 0.0) if _contrast(pb, ground) >= 7.0 else next((c for c in ("#0b0f16", "#ffffff") if _contrast(c, ground) >= 7.0), None)
        if ink is None or _contrast(ground, pb) < 3.0:
            return None
        return {"ground": ground, "ink": ink, "accent": _toward(pa, ink, ground), "border": _rgba(ink, .88),
                "vars": f";--pl:{_rgba(ink, .12)};--pm:{_rgba(ink, .05)};--pw:{_rgba(ink, .14)}",
                "flat": f"0 10px 0 {_rgba(ink, .16)}", "soft": f"0 26px 54px {_rgba(ink, .3)}", "key": _rgba(ink, .55)}
    if name == "tint":
        for t in (0.24, 0.18, 0.12):
            ground = _mix(pb, pa, t)
            if _contrast(pt, ground) >= 7.0 and _contrast(ground, pb) >= 1.25:
                return {"ground": ground, "ink": _mix(pt, pt, 0.0), "accent": _toward(pa, pt, ground), "border": _rgba(pt, .9),
                        "vars": f";--pl:{_rgba(pt, .08)};--pw:rgba(0,0,0,.5)", "flat": None, "soft": None, "key": None}
    return None


def stages(plan):
    """("dark",) + the stages this plan's colours carry, in the order paper, tint (the chooser gives each section of a video one)"""
    da = plan.get("da") if isinstance(plan, dict) and isinstance(plan.get("da"), dict) else {}
    three = (_colour(da.get("accent"), ACCENT), _colour(da.get("background"), BACK), _colour(da.get("text"), TEXT))
    return ("dark",) + tuple(n for n in ("paper", "tint") if _stage(n, *three))


def _own_stage(plan):
    """(v4) the style's OWN stage rule a card stands on ("v": {"own": 1}) -> {"name": its class, "kids": its empty children's classes,
    "colour": its ground (reapdesign.stage_of), "busy": a rule of it or of a child moves or filters (LOUD: on lite it is not drawn)}
    - None: the theme has no stage rule (a template or a helper draws a member's: not ours to draw), or it cannot be read"""
    try:
        from studio import animcolor as AC, motion, reapdesign as RD
        theme = plan.get("theme") if isinstance(plan, dict) else None
        if not isinstance(theme, str) or not theme:
            return None
        if theme in motion.BUILTIN_THEMES:
            own, src = motion.THEMES[theme], ""
            cls = RD.stage_rule(own)[0]
            kids = RD._stage_kids(own, cls) if cls else []
        else:
            st = RD.own_stage(theme)
            if not isinstance(st, dict) or st.get("how") != "rule":
                return None
            cls, kids = st.get("name"), st.get("kids") or []
            th = getattr(RD._style_mod(theme), "THEME", None)
            own = th._own if hasattr(th, "_own") else th
            try:                                       # (its theme.py's text: own_stage picks its rule by it - so does the colour)
                from studio import user_styles as US
                with open(US.path(theme, "theme.py"), encoding="utf-8", errors="replace") as fh:
                    src = fh.read()
            except OSError:
                src = ""
        names = [cls] + [t for k in kids for t in str(k).split()]
        if not isinstance(own, dict) or not all(isinstance(c, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_-]*", c) for c in names):
            return None
        colour = _colour(RD.stage_of(own, src)[0], None) if RD.stage_rule(own, src)[0] == cls else None   # (the drawn rule's)
        if colour is None:
            return None
        busy = any(LOUD.search(body) for head, body in AC.rules(str(own.get("css") or ""))
                   if any(re.search(r"\.%s(?:[\s:.>#\[]|$)" % re.escape(c), s) for c in names for s in head.split(",")))
        return {"name": cls, "kids": [str(k) for k in kids], "colour": colour, "busy": busy}
    except Exception:                                  # noqa: BLE001 - a stage that cannot be read: none
        return None


def _on_own(col, pa, pb, pt):
    """(v4) a card's colours on the style's own stage (its ground col, never recoloured): the ink = the plan's text, else its
    background - the first that reads 4.5:1 on it; on a light ground the border and the shadows in that ink (as the paper stage),
    on a dark one the dark grid's"""
    ink = pt if _contrast(pt, col) >= 4.5 else (pb if _contrast(pb, col) >= 4.5 else None)
    if ink is None:
        raise PhotoFxSkip("no ink reads on the style's own stage")
    if _luminance(col) > 0.42:
        return {"ground": col, "ink": ink, "accent": _toward(pa, ink, col), "border": _rgba(ink, .88), "vars": "",
                "flat": f"0 10px 0 {_rgba(ink, .16)}", "soft": f"0 26px 54px {_rgba(ink, .3)}", "key": _rgba(ink, .55)}
    return {"ground": col, "ink": ink, "accent": _toward(pa, ink, col), "border": "rgba(255,255,255,.9)", "vars": "", "flat": None,
            "soft": None, "key": None}


def stages_for(ink, light_style):
    """(v4) the stages a style's own ink [accent, dark, light] carries, for the chooser's cycle: a light style ("paper",) - ("dark",)
    when it cannot carry paper; a dark one ("dark",) + "tint" when it can carry that"""
    a, d, l_ = ink
    if light_style:
        return ("paper",) if _stage("paper", a, d, l_) else ("dark",)
    return ("dark",) + (("tint",) if _stage("tint", a, d, l_) else ())


# ------------------------------------------------------------------ the member's skin (generation 4, 2026-12-06: a pick with "skin")
# A pick that carries "v": {"skin"} is drawn in the member's own colours: its ground kept as it is, its ink, its paper, its plate
# and its scrim, and a grid / a vignette / an offset shadow only where its own stage shows one. Every value goes inline (a style
# attribute) or through the wrapper's --pa / --pb / --pt: the sheet has no rule for it, a pick without the key is drawn as shipped.
PLATE_A = 0.9                     # the alpha of a chip's / a name bar's plate: its ink has to read through it over any photo pixel
TITLE_A = 0.62                    # (the repair, 2026-12-06) the alpha of a title's shade behind its words: the stop at 18 % of the
#                                   lower third, a quarter of the way down the capitals of the tallest size (their top edge
#                                   stands on .5). A title has no plate, so PLATE_A never measured it
SKIN_HEX = ("ground", "ink", "paper", "paper_ink", "plate", "plate_ink", "dim", "dim_ink", "shade")   # a skin's colours, each "#rrggbb"
_HEX6 = re.compile(r"#[0-9a-fA-F]{6}")


def _worst(ink, dim, a):
    """the contrast of a text of colour ink over a see-through layer (colour dim, alpha a) at its worst: the layer over a black
    pixel of the photo and over a white one"""
    return min(_contrast(ink, _mix("#000000", dim, a)), _contrast(ink, _mix("#ffffff", dim, a)))


def _title_pair(sk):
    """(gen 4, the repair 2026-12-06) a title's two colours in the member's skin -> (its words, its shade). A title has no plate:
    its words stand on the photo itself over a soft shade, and the chooser offers one only on a photo that is not bright. So the
    words are the LIGHTER of the skin's plate / plate_ink and the shade the darker one. On a light style that turns the plate's
    pair round: its dark ink over a pale shade did not read on a dark photo"""
    if _luminance(sk["plate"]) >= _luminance(sk["plate_ink"]):
        return sk["plate"], sk["plate_ink"]
    return sk["plate_ink"], sk["plate"]


def _skin_shape(sk):
    """a skin is a skin: a dict whose SKIN_HEX keys are "#rrggbb", accent / tint "" or "#rrggbb", dim_a a number 0.5-0.9, and -
    only when they are there - grid a whole number 16-200, vignette 1, offset "#rrggbb" """
    if not isinstance(sk, dict):
        return False
    hexok = lambda c: isinstance(c, str) and _HEX6.fullmatch(c) is not None    # noqa: E731
    whole = lambda n: isinstance(n, int) and not isinstance(n, bool)           # noqa: E731
    if not all(hexok(sk.get(k)) for k in SKIN_HEX):
        return False
    if not all(sk.get(k) == "" or hexok(sk.get(k)) for k in ("accent", "tint")):
        return False
    if _num(sk.get("dim_a")) is None or not 0.5 <= sk["dim_a"] <= 0.9:
        return False
    if "grid" in sk and not (whole(sk["grid"]) and 16 <= sk["grid"] <= 200):
        return False
    if "vignette" in sk and not (whole(sk["vignette"]) and sk["vignette"] == 1):
        return False
    if "offset" in sk and not hexok(sk["offset"]):
        return False
    return True


def _skin(pick):
    """(gen 4) the member's skin a pick carries ("v": {"skin"}, written by photofx._skin_of) -> the dict, checked - None: the pick
    has none (it is drawn as shipped). Raises PhotoFxSkip for a skin that is not one (_skin_shape) and for one whose texts would
    not read: its ink on its ground, its ink on its tint, its paper_ink on its paper (4.5:1), its plate_ink through the plate
    and its dim_ink through the scrim (4.5:1 over a black and over a white pixel). The reader resolved every pair with these
    same helpers; this is the second measure, so a skin written by hand or by a later reader cannot draw unreadable text.
    A pick of type "title" has one more floor (the repair, 2026-12-06): its words through its shade at TITLE_A, 3:1 over a black
    and over a white pixel (big heavy words; _title_pair). A style whose two plate colours are too close for that - a mid-tone
    ground - gets no title: the chooser takes the next option or leaves the photo plain"""
    v = pick.get("v") if isinstance(pick, dict) and isinstance(pick.get("v"), dict) else {}
    if "skin" not in v:
        return None
    sk = v["skin"]
    if not _skin_shape(sk):
        raise PhotoFxSkip("its style's skin cannot be read")
    floors = [_contrast(sk["ink"], sk["ground"]), _contrast(sk["paper_ink"], sk["paper"]),
              _worst(sk["plate_ink"], sk["plate"], PLATE_A), _worst(sk["dim_ink"], sk["dim"], sk["dim_a"])]
    if sk["tint"]:
        floors.append(_contrast(sk["ink"], sk["tint"]))
    if min(floors) < 4.5:
        raise PhotoFxSkip("its style's colours would not read here")
    # (2026-12-07, release 2.0) a stamp - a title with "beats" - has no shade: its words stand on the plate's and the strip's own
    # opaque grounds, which _page_stamp holds at 4.5:1. The title's floor below is not its floor (on the paper style it refused
    # every stamp). (repair 1) Only a beat LIST lifts it: a title whose "beats" is None or not a dict (a hand pick's) is drawn
    # as a plain title, so it keeps the plain title's floor
    if pick.get("type") == "title" and not isinstance(pick.get("beats"), dict):    # (the repair, 2026-12-06) the title's pair
        words, shade = _title_pair(sk)
        if _worst(words, shade, TITLE_A) < 3.0:
            raise PhotoFxSkip("a title would not read in its style's colours")
    return sk


def _skin_stage(sk, st, col=None):
    """(gen 4) a staged card's colours in the member's skin -> _stage's dict. The ground: the style's OWN stage colour col when
    the card stands on that stage (never recoloured), else the skin's tint on a "tint" section when it has one, else its ground.
    The ink: the skin's; on its own stage the first of its ink / its ground that reads 4.5:1 there (none: refused, as _on_own).
    The accent moved toward the ink until it reads 3:1 on that ground (no accent: the ink). The border: its paper at .9 on a dark
    ground, its ink at .88 on a light one; both shadows in its shade; "key" = a hairline in its ink round a print whose paper is
    within 1.3:1 of the ground; no grid variables (the grid is _skin_grid's, inline)"""
    ground, ink = (sk["tint"] if st == "tint" and sk["tint"] else sk["ground"]), sk["ink"]
    if col:
        ground = col
        ink = next((c for c in (sk["ink"], sk["ground"]) if _contrast(c, col) >= 4.5), None)
        if ink is None:
            raise PhotoFxSkip("no ink reads on the style's own stage")
    dark = _luminance(ground) <= 0.42
    return {"ground": ground, "ink": ink, "accent": _toward(sk["accent"], ink, ground) if sk["accent"] else ink,
            "border": _rgba(sk["paper"], .9) if dark else _rgba(ink, .88), "vars": "",
            "flat": f"0 14px 0 {_rgba(sk['shade'], .35 if dark else .16)}",
            "soft": f"0 30px 60px {_rgba(sk['shade'], .45 if dark else .3)}",
            "key": _rgba(ink, .55) if _contrast(sk["paper"], ground) < 1.3 else None}


def _skin_grid(sk):
    """(gen 4) the layer under a staged card in the member's skin: "" (the wrapper's flat ground - the house grid and its
    vignette are house values) unless its own stage shows a grid (lines in its ink at .08, 2 px, every N px, centred on the frame
    as the house grid is) and / or a vignette (to its shade at .55) - then ONE .phx-grid div whose inline values replace the
    sheet's, holding only what the style shows"""
    img, size, pos = [], [], []
    if "vignette" in sk:
        img.append(f"radial-gradient(ellipse at 50% 45%,transparent 40%,{_rgba(sk['shade'], .55)} 100%)")
        size.append("100% 100%")
        pos.append("0 0")
    if "grid" in sk:
        n, line = sk["grid"], _rgba(sk["ink"], .08)
        at = f"{(W % n) // 2 - 1}px {(H % n) // 2 - 1}px"
        img += [f"linear-gradient({line} 2px,transparent 2px)", f"linear-gradient(90deg,{line} 2px,transparent 2px)"]
        size += [f"{n}px {n}px", f"{n}px {n}px"]
        pos += [at, at]
    if not img:
        return ""
    return (f'<div class="phx-grid" style="background-image:{",".join(img)};background-size:{",".join(size)};'
            f'background-position:{",".join(pos)}"></div>')


def _esc(s):
    return html.escape(str(s), quote=True)


def _px(v):
    return f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def _box(b):
    return f"left:{_px(b[0])}px;top:{_px(b[1])}px;width:{_px(b[2])}px;height:{_px(b[3])}px"


def _bed_div(eid, rel, sk=None):
    if sk and "vignette" in sk:                        # (gen 4, 2026-12-06) the member's stage shows a vignette: the bed's in its shade
        return (f'<div id="{eid}" class="phx-bed" style="background-image:radial-gradient(ellipse at 50% 45%,transparent 35%,'
                f"{_rgba(sk['shade'], .5)} 100%),url('{rel}')\"></div>")
    if sk:                                             # (it shows none: the washed picture alone - one layer, so one size)
        return f'<div id="{eid}" class="phx-bed" style="background-image:url(\'{rel}\');background-size:cover"></div>'
    return (f'<div id="{eid}" class="phx-bed" style="background-image:radial-gradient(ellipse at 50% 45%,transparent 35%,'
            f"rgba(0,0,0,.5) 100%),url('{rel}')\"></div>")


# (2026-12-07, release 2.0) a text beat's face, inline: the sheet's own rule for its two roles (round three's .phx-sf), so the
# measured cells stand where Python put them (no kerning, no ligature, no synthesis)
_FD = ("font-family:var(--pfd),'Mont',sans-serif;font-weight:var(--pfdw);font-kerning:none;font-variant-ligatures:none;"
       "font-synthesis:none;font-optical-sizing:none")
_FT = ("font-family:var(--pft),'Mont',sans-serif;font-weight:var(--pftw);font-kerning:none;font-variant-ligatures:none;"
       "font-synthesis:none;font-optical-sizing:none")


def _unit_inks(form, col):
    """(repair 1) the unit's two inks: its ring and its letters' fill (drawn at UNIT_FILL). The ring is the ink that stands OFF
    the ground the unit sits on: the dark ink on the plate (a light plate) and in the comic form (the light skins' storyboard:
    a black ring, white letters - the light ring was pale on the comic's own light dim); the light ink in the bar and under
    forms (the own storyboard: a white ring, a dark shade through the letters). The fill is always the other ink"""
    if form in ("comic", "plate"):
        return col["dk"], col["light"]
    return col["light"], col["dk"]


def _page_numeral(e, L, col):
    """the numeral's markup: the flat dim (the big number's own .phx-scrim, inline colour), then the group at the block's box
    holding the form's piece, the number (one masked digit strip a column when it counts) and the unit - outline letters: a
    rect in the ring's ink seen through an SVG mask that is the text's round-joined outer ring (no spikes, no inner contour
    lines, no filter), over the letters filled with the other ink at UNIT_FILL (repair 1: the photo - or the plate, in the
    plate's form - still shows through them at 40 %)"""
    B = L["beat"]
    g, form, s, su, rg = L["boxes"]["g"], B["form"], B["s"], B["su"], B["ring"]
    light, dk, acc = col["light"], col["dk"], col["acc"]
    shx, shy = B["shadow"]
    ncol = {"comic": acc, "plate": dk}.get(form, light)
    shade = ""
    if form == "comic" and (shx or shy):
        shade = f";text-shadow:{shx}px {shy}px 0 {dk}"
    # (repair 2) the bar and under forms' hard 5 px drop at .45 is gone: their shadow is the soft edge (B["edge"]) below. On
    # the owner's sheet it drew a grey band under white digits on pale cloud and gave the number no rim
    nx, cy, nb = B["x0"], B["capy"], B["nbox"]
    pl, pr = B.get("wpad") or (0, 0)                    # (repair 2d) a slide window's pads: 0 under INK_SLACK - as it was
    out = (f'<div id="{e}z" class="phx-scrim" style="background:{_rgba(col["dim"], B["dim"])};opacity:0"></div>'
           f'<div id="{e}g" style="position:absolute;{_box(g)};opacity:1">')
    if form == "plate":
        q = B["parts"]["p"]
        out += (f'<div id="{e}p" style="position:absolute;left:{_px(q[0])}px;top:{_px(q[1])}px;width:{_px(q[2] - q[0])}px;'
                f'height:{_px(q[3] - q[1])}px;background:{light}{col["corner"]};opacity:0"></div>')
    if form == "bar":
        q = B["parts"]["b"]
        out += (f'<div id="{e}b" style="position:absolute;left:{_px(q[0])}px;top:{_px(q[1])}px;width:10px;height:{_px(q[3] - q[1])}px;'
                f'background:{acc};transform-origin:50% 100%;opacity:0"></div>')
    face = f"{_FD};font-size:{s}px;line-height:{_px(nb['h'])}px;color:{ncol}{shade}"
    if B["edge"]:                                       # (repair 2) the soft edge: a still copy of the FINAL number where its
        #                                                 digits come to rest, its letters without colour, its shadows alone
        #                                                 (NUM_EDGE in the dark ink). Not on the digits: a count's columns
        #                                                 are masked strips with only a digit's side bearing of room at
        #                                                 their sides, so the mask would cut a soft shadow; under them nothing
        #                                                 cuts it, and a slide's mask neither
        ec = ", ".join(f"{x}px {y}px {bl}px {_rgba(dk, al)}" for x, y, bl, al in NUM_EDGE)
        ls = "" if B["verb"] == "count" else "letter-spacing:-.01em;"      # (a count's cells: their own advances)
        out += (f'<div id="{e}h" style="position:absolute;left:{_px(nx)}px;top:{_px(cy + nb["top"] + nb["dy"])}px;'
                f'{_FD};font-size:{s}px;line-height:{_px(nb["h"])}px;color:transparent;text-shadow:{ec};{ls}'
                f'white-space:pre;opacity:0">{_esc(B["num"])}</div>')
    clip = B["parts"].get("p") if form == "plate" else None
    if clip:                                            # (repair 2c, the sweep) in the plate form the number is drawn inside
        #                                                 a clip the plate's size: a count's columns roll through windows 0.14
        #                                                 em over and under the digits, a slide rises through one, a whole
        #                                                 number rises 24 px - each passed the plate's edge (the paper style's
        #                                                 count: 11-13 px over its top while it rolled). The plate is the
        #                                                 block's corner (0, 0): the inner offset is 0 and nothing moves
        out += (f'<div style="position:absolute;left:{_px(clip[0])}px;top:{_px(clip[1])}px;'
                f'width:{_px(round(clip[2] - clip[0], 2))}px;height:{_px(round(clip[3] - clip[1], 2))}px;overflow:hidden">'
                f'<div style="position:absolute;left:{_px(round(0.0 - clip[0], 2) + 0.0)}px;'
                f'top:{_px(round(0.0 - clip[1], 2) + 0.0)}px">')
    if B["verb"] == "count":
        for c in B["cells"]:
            if "lines" in c:                            # (a mask as high as the digits' ink + 0.14 em over and under; the strip
                rows = "<br>".join(x or "&nbsp;" for x in c["lines"])    # in it ends on the real digit)
                cl, cr = c.get("wpad") or (0, 0)        # (repair 2d) this column's pads: 0 under INK_SLACK - as it was
                ml = round(nx + c["x"] - (c["mw"] - c["w"]) / 2 - cl, 2)
                out += (f'<div style="position:absolute;left:{_px(ml)}px;top:{_px(cy + nb["top"])}px;'
                        f'width:{_px(c["mw"] + shx + cl + cr)}px;height:{_px(nb["h"])}px;overflow:hidden">'
                        f'<div id="{e}{c["id"]}" style="position:absolute;left:{_px(cl)}px;top:{_px(nb["dy"])}px;width:{_px(c["mw"])}px;'
                        f'{face};text-align:center;white-space:pre;opacity:0">{rows}</div></div>')
            else:
                out += (f'<div id="{e}{c["id"]}" style="position:absolute;left:{_px(nx + c["x"])}px;top:{_px(cy + nb["top"] + nb["dy"])}px;'
                        f'{face};white-space:pre;opacity:0">{_esc(c["text"])}</div>')
    elif B["verb"] == "slide":                          # (it slides up out of its line: a mask)
        out += (f'<div style="position:absolute;left:{_px(nx - pl)}px;top:{_px(cy + nb["top"])}px;'
                f'width:{_px(B["wn"] + shx + 8 + pl + pr)}px;'
                f'height:{_px(nb["h"])}px;overflow:hidden"><div id="{e}n" dir="auto" style="position:absolute;left:{_px(pl)}px;'
                f'top:{_px(nb["dy"])}px;{face};letter-spacing:-.01em;white-space:pre;opacity:0">{_esc(B["num"])}</div></div>')
    else:
        out += (f'<div id="{e}n" dir="auto" style="position:absolute;left:{_px(nx)}px;top:{_px(cy + nb["top"] + nb["dy"])}px;'
                f'{face};letter-spacing:-.01em;white-space:pre;opacity:0">{_esc(B["num"])}</div>')
    if clip:
        out += "</div></div>"
    u = B["u"]
    gl, gt, gr, gb = u.get("grow") or (0, 0, 0, 0)     # (repair 2e) how far the ring's box passes the SVG's: 0 where it fit
    top = u["top"] - rg                                 # (the SVG's box: the ring's room round the letters and the descent's)
    sw_, sh_ = _px(round(u["w"] + 2 * rg, 1)), _px(round(u["base"] - top + 0.3 * su + rg, 1))
    tx = (f'x="{_px(round(rg, 2))}" y="{_px(round(u["base"] - top, 2))}" style="{_FD};font-size:{su}px;letter-spacing:{UNIT_TRACK}em"')
    # (2026-12-07, release 2.0, seen on the first frame) a stroke on a <text> strokes every contour of a glyph, and a variable face
    # (the own style's) builds A, R, Y of overlapping contours: their inner lines showed. So the ring is the letters' OUTER edge:
    # a mask of the text stroked 2 x ring and filled white, its fill black on top, over a rect in the ink - the union's outline,
    # as the storyboard drew it (no filter, no blend, no clip-path; Chrome draws it the same in lite and full)
    ring, fill = _unit_inks(form, col)
    # (repair 2e) the ring's box: the SVG's own, grown into its user space by "grow" (the SVG draws its overflow) - its own
    # place, width and height and its letters' x and y stay, so no letter moves by a tenth of a px
    rbox = (f'x="{-gl}" y="{-gt}" width="{_px(round(round(u["w"] + 2 * rg, 1) + gl + gr, 1))}" '
            f'height="{_px(round(round(u["base"] - top + 0.3 * su + rg, 1) + gt + gb, 1))}"')
    out += (f'<svg id="{e}u" width="{sw_}" height="{sh_}" style="position:absolute;left:{_px(u["x"])}px;'
            f'top:{_px(round(top, 2))}px;overflow:visible;opacity:0">'
            f'<mask id="{e}um" maskUnits="userSpaceOnUse" {rbox}>'
            f'<text {tx} fill="#fff" stroke="#fff" stroke-width="{_px(round(2 * rg, 2))}" stroke-linejoin="round">'
            f'{_esc(B["unit"])}</text><text {tx} fill="#000">{_esc(B["unit"])}</text></mask>'
            f'<text {tx} fill="{fill}" fill-opacity="{UNIT_FILL}">{_esc(B["unit"])}</text>'
            f'<rect {rbox} fill="{ring}" mask="url(#{e}um)"/></svg>')
    if form == "under":
        q = B["parts"]["r"]
        out += (f'<div id="{e}b" style="position:absolute;left:{_px(q[0])}px;top:{_px(q[1])}px;width:{_px(round(q[2] - q[0], 2))}px;'
                f'height:8px;background:{acc};transform-origin:0 50%;opacity:0"></div>')
    return out + "</div>"


def _alike(a, b):
    """(repair 1) True when two colours (# + 3 / 6 / 8 hex) differ by under STRIP_APART in every channel: two grounds the eye
    reads as one. Not a contrast ratio: the comic's light ground and its yellow plate are 1.2:1 and plainly apart"""
    ha, hb = _mix(a, a, 0)[1:], _mix(b, b, 0)[1:]
    return max(abs(int(ha[i:i + 2], 16) - int(hb[i:i + 2], 16)) for i in (0, 2, 4)) < STRIP_APART


def _page_stamp(e, L, col):
    """the stamp's markup: the group, the plate's line and the strip's line, each a row of cells (_cells) that stand at their
    measured places with the line's own background - a later cell over the end cap of the one before, so the label grows with
    its words and letters and never shows a seam. The last strip cell carries the cursor that blinks; every earlier cell's
    cursor is covered by the cell after it. Colours: the strip in the skin's ground and ink (else the plate pair), the plate
    in the accent with the ink that reads best on it (under 4.5:1: the light ink's plate), the strip in the dark ink's pair
    when its ground and the plate's are alike (repair 1), the cursor in the strip's own letters' colour (repair 2: the
    paper style's accent drew a blue cursor on its tan and brown stamp). A wipe's first plate cell stands in its holder.
    (repair 2e) A cell after one whose ink passes its text end (_cells' "over") draws its background from that many px in: a
    linear-gradient with a hard stop, transparent up to there - the earlier letter shows on the earlier cell's own end cap,
    which lies under it in the same colour (no filter, blend or clip-path). A cell's cursor stands 5 px after its INK, so that
    strip never shows an earlier cursor"""
    B = L["beat"]
    light, dk, acc, sk = col["light"], col["dk"], col["acc"], col["sk"]
    sbg, sfg = (sk["ground"], sk["ink"]) if sk and _contrast(sk["ground"], sk["ink"]) >= 4.5 else (dk, light)
    pfg = dk if _contrast(dk, acc) >= _contrast(light, acc) else light
    pbg = acc
    if _contrast(pfg, acc) < 4.5:
        pbg, pfg = light, dk
    if _alike(sbg, pbg):                               # (repair 1) the paper style's plate fell back to the light ink, its own
        sbg, sfg = dk, light                           #  ground's tan: plate and strip were one tan block. The strip goes dark
    cur = sfg                                          # (repair 2) the typing cursor is the strip's letters' colour in every style
    ed, r = B["edge"], B["radius"]
    g = L["boxes"]["g"]

    def row(cells, h, size, face, track, bg, fg, cursor, hold):
        html_ = ""
        for k, c in enumerate(cells):
            rl = min(r, c["w"]) if k == 0 else 0
            rr = min(r, 16 if cursor else 22)
            frame = ""
            if ed:                                     # (the comic shape: every cell bordered, the label's inner seams left open)
                frame = f";border:{ed}px solid {dk}" + (";border-left:0" if k else "") + f";box-shadow:4px 4px 0 {dk}"
            el, et = (ed if k == 0 else 0), ed          # (the border-box: a cell's stated width is its OUTER width)
            lh = h - 2 * ed + (L["_C"][face] - L["_AD"][face]) * size     # (the capitals centred in the cell)
            kid = ""
            if cursor:
                ch = L["_C"][face] * size + 8
                tag = f' id="{e}c"' if k == len(cells) - 1 else ""
                kid = (f'<i{tag} style="position:absolute;display:block;left:{_px(c["end"] - c["x"] + 5 + c.get("over", 0) - el)}px;'
                       f'top:{_px(round(h / 2 - ch / 2 - et, 2))}px;width:{CURSOR[0]}px;height:{_px(round(ch, 2))}px;'
                       f'background:{cur}' + (';opacity:1"' if tag else '"') + "></i>")
            ov = cells[k - 1].get("over", 0) if k else 0     # (repair 2e) the earlier cell's ink past its text end
            paint = f"linear-gradient(90deg,transparent {ov}px,{bg} {ov}px)" if ov else bg
            cell = (f'<div id="{e}{c["id"]}" style="position:absolute;left:{c["x"]}px;top:0px;width:{c["w"]}px;height:{h}px;'
                    f'background:{paint};color:{fg};border-radius:{rl}px {rr}px {rr}px {rl}px{frame};'
                    f'padding-left:{max(0, c["pad"] - el)}px;{face};font-size:{size}px;line-height:{_px(round(lh, 2))}px;'
                    f'letter-spacing:{track};white-space:pre;opacity:0">{_esc(c["text"])}{kid}</div>')
            # (repair 2) the wipe's holder: the first cell's rest size and its comic shadow's reach; it hides what lies outside it
            if hold and k == 0:
                cell = (f'<div id="{e}w" style="position:absolute;left:{c["x"]}px;top:0px;width:{hold[0]}px;'
                        f'height:{hold[1]}px;overflow:hidden;opacity:0">{cell}</div>')
            html_ += cell
        return html_

    out = f'<div id="{e}g" style="position:absolute;{_box(g)};opacity:1">'
    if B["plate"]:
        w = B["plate"][-1]["x"] + B["plate"][-1]["w"]
        out += (f'<div dir="auto" style="position:absolute;left:0px;top:0px;width:{w}px;height:{B["hp"]}px">'
                + row(B["plate"], B["hp"], B["sp"], _FD, ".01em", pbg, pfg, False, B["hold"]) + "</div>")
    w = B["strip"][-1]["x"] + B["strip"][-1]["w"]
    out += (f'<div dir="auto" style="position:absolute;left:0px;top:{B["sy"]}px;width:{w}px;height:{B["hs"]}px">'
            + row(B["strip"], B["hs"], B["ss"], _FT, ".04em", sbg, sfg, True, None) + "</div>")
    return out + "</div>"


# the kinds of text beat, ONE row each (addendum A6: a third kind is a new row and its own functions, not a new branch in ten
# places): the pick's type, its verbs, its roles (exact: these, in this order; else: each role's beats one run, "need" among
# them), its number of beats, the text it keeps in the pick's "text" too (role, key), its layout, its markup, its timeline
BEAT_TABLE = {
    "numeral": {"type": "chip", "verbs": ("count", "slide", "whole"), "roles": ("num", "unit"), "exact": True, "need": "num",
                "n": (2, 2), "text": (("num", "num"), ("unit", "unit")), "lay": _lay_numeral, "page": _page_numeral,
                "calls": _calls_numeral},
    "stamp": {"type": "title", "verbs": ("wipe", "drop", "slide"), "roles": ("date", "place"), "exact": False, "need": "place",
              "n": (2, 6), "text": (), "lay": _lay_stamp, "page": _page_stamp, "calls": _calls_stamp},
}


# ------------------------------------------------------------------ draw
def _mate(root, rel, what):
    """a companion picture (a two-up's left card, a card of a stack's pile): in this project, else - a render part - in its main
    project -> (its path, its picture_info). Raises PhotoFxSkip: missing, unreadable, a document"""
    from studio import stillmotion as SM
    home = next((d for d in (root, SM._main_root(root)) if isinstance(rel, str) and rel.strip()
                 and os.path.isfile(os.path.join(d, rel))), None)
    if home is None:
        raise PhotoFxSkip(f"{what} is missing")
    info = SM.info_for(home, rel)
    if not isinstance(info, dict):
        raise PhotoFxSkip(f"{what} could not be read")
    if info.get("kind") == "document":
        raise PhotoFxSkip(f"{what} is a document")
    return os.path.join(home, rel), info


def draw(ctx, t0, dur, shot, entry, root, plan):
    """draw the shot's treatment over [t0, t0 + dur] -> its type. ONE ctx.clip wrapper (id phx<id>, track 12, class "phx
    phx-<type>") and one ctx.js entry are appended, at the very end: a refusal leaves ctx as it was. Raises PhotoFxSkip (.plain)
    for the switch off, an unknown type, an unreadable picture, a missing companion file, a document picture, a layout refusal -
    and for any other error inside (the pictures it had made are removed)."""
    made = []
    try:
        return _draw(ctx, float(t0), float(dur), shot, entry, root, plan, made)
    except Exception as e:                             # noqa: BLE001 - never a stop: the plain photo with its move stays
        for p in made:
            try:
                os.remove(p)
            except OSError:
                pass
        if isinstance(e, PhotoFxSkip):
            raise
        raise PhotoFxSkip(f"the photo treatment could not be drawn ({type(e).__name__}: {str(e)[:120]})") from e


def _tone_ends(pa, pb, pt):
    """(2026-12-06, release 1.1) a toned photo's three colours from its stage's own accent, ground and ink -> (dark, mid, light):
    the darker and the lighter of ground and ink; the dark end moved toward black (at most ten steps of 10 %) and then, if the two
    still read under TONE_FLOOR (a mid-grey ground with black ink), the light end toward white (at most ten): real shadows and
    real lights, never a muddy picture. The mid tone is the accent when it stands apart from both ends, else their mix. These
    colours live in the picture only, never on the page"""
    dark, light = (pb, pt) if _luminance(pb) <= _luminance(pt) else (pt, pb)
    dark, light = _mix(dark, dark, 0.0), _mix(light, light, 0.0)
    for k in range(11):
        if _contrast(_mix(dark, "#000000", k / 10), light) >= TONE_FLOOR or k == 10:
            dark = _mix(dark, "#000000", k / 10)
            break
    for k in range(11):
        if _contrast(dark, _mix(light, "#ffffff", k / 10)) >= TONE_FLOOR or k == 10:
            light = _mix(light, "#ffffff", k / 10)
            break
    mid = pa if _luminance(dark) + 0.08 < _luminance(pa) < _luminance(light) - 0.08 else _mix(dark, light, 0.5)
    return dark, _mix(mid, mid, 0.0), light


def _draw(ctx, t0, dur, shot, entry, root, plan, made):
    from studio import flags, stillmotion as SM
    if not flags.photofx():
        raise PhotoFxSkip("photo treatments are switched off (RONA_PHOTOFX=0)")
    pick = shot.get("photofx") if isinstance(shot, dict) else None
    if not isinstance(pick, dict):
        raise PhotoFxSkip("the shot has no photo treatment")
    typ = pick.get("type")
    if typ not in TYPES:
        raise PhotoFxSkip(f"unknown photo treatment {str(typ)[:40]!r}")
    rec4 = plan.get("photofx") if isinstance(plan, dict) else None
    gen4 = rec4.get("gen") if isinstance(rec4, dict) else None
    if shot.get("_held") is not None and isinstance(gen4, int) and not isinstance(gen4, bool) and gen4 >= 4:
        # (gen 4, the repair 2026-12-06) the page builder keeps an earlier template on screen over this shot (hf_build marks it
        # "_held": the template's last item is said late, or it is held through the cut). Generation 4 may pick the photo right
        # after a template, so both would be drawn over the same seconds. The treatment gives way: the held template shows over
        # the plain photo, as it always did. A video an earlier generation picked (its record's "gen" under 4) is drawn as before
        raise PhotoFxSkip("a template before it stays on over this shot")
    sid = str(shot.get("id"))
    if not _SID.fullmatch(sid):
        raise PhotoFxSkip("the shot's id cannot name an element")
    rel = entry.get("file") if isinstance(entry, dict) else None
    if not isinstance(rel, str) or not rel or not os.path.isfile(os.path.join(root, rel)):
        raise PhotoFxSkip("the picture file is missing")
    path = os.path.join(root, rel)
    info = SM.info_for(root, rel)
    if not isinstance(info, dict):
        raise PhotoFxSkip("the picture could not be read")
    if info.get("kind") == "document":
        raise PhotoFxSkip("the picture is a document (it keeps its own move)")
    info_b = path_b = None
    if typ == "twoup":
        pair = pick.get("pair") if isinstance(pick.get("pair"), dict) else {}
        path_b, info_b = _mate(root, pair.get("file"), "the two-up's second picture")
    elif typ == "stack":                               # the pile's pictures, oldest first (path_b / info_b: lists)
        pile = [p for p in pick["pile"] if isinstance(p, dict)] if isinstance(pick.get("pile"), (list, tuple)) else []
        names = [str(f).replace(chr(92), "/").lower() for f in [rel] + [p.get("file") for p in pile]]
        if len(set(names)) != len(names):
            raise PhotoFxSkip("the stack would show one picture twice")
        mates = [_mate(root, p.get("file"), "a picture of the stack") for p in pile]
        path_b, info_b = [m[0] for m in mates], [m[1] for m in mates]
    L = layout(pick, info, info_b, move=shot.get("movement"), dur=dur)
    if typ not in OPAQUE:                              # see-through: no exit and nothing opaque - it ends ON its shot's own cut,
        end = _num(shot.get("_own_end"), _num(shot.get("end")))    # never over the next photo (hf_build adds a card's 0.05 s to
        if end is not None and end - t0 > 0.5:                     # the opaque types only)
            dur = min(dur, end - t0)
    rec = plan.get("photofx") if isinstance(plan, dict) else None
    full = isinstance(rec, dict) and rec.get("profile") == "full"
    da = plan.get("da") if isinstance(plan, dict) and isinstance(plan.get("da"), dict) else {}
    pa, pb, pt = _colour(da.get("accent"), ACCENT), _colour(da.get("background"), BACK), _colour(da.get("text"), TEXT)
    e = f"phx{sid}"
    v = pick["v"] if isinstance(pick.get("v"), dict) else {}
    vink = v.get("ink")                                # (v4) the style's own [accent, dark, light]: round two's rules run on them
    if isinstance(vink, (list, tuple)) and len(vink) == 3 and all(isinstance(c, str) and _HEX.fullmatch(c) for c in vink):
        pa, pb, pt = vink
    sk = _skin(pick)                                   # (gen 4, 2026-12-06) the member's skin - None: a pick without it, drawn as shipped
    if sk:                                             # its accent (it has none: its ink plays that part), its ground as it is, its ink
        pa, pb, pt = sk["accent"] or sk["ink"], sk["ground"], sk["ink"]
    st = v.get("stage")
    own = typ in STAGED and v.get("own") == 1          # (v4) the card stands on the style's OWN stage - never recoloured
    OS = _own_stage(plan) if own else None
    if own and OS is None:
        raise PhotoFxSkip("the style's own stage is not on this page")
    if sk and typ in STAGED:                           # (gen 4) the card in the member's skin: its ground / tint, or its OWN stage's
        S = _skin_stage(sk, st, OS["colour"] if own else None)    # ground with a border and shadows of the skin (never the house's)
    else:
        S = _on_own(OS["colour"], pa, pb, pt) if own else (
            _stage(st, pa, pb, pt) if typ in STAGED and st in ("paper", "tint") else None)    # (anything else, or a stage these
    grid, edge, extra = '<div class="phx-grid"></div>', "", ""                            #  colours cannot carry: the dark grid)
    if own:                                            # (no grid, no tint, no duo over it: its ground, its ink, a border in it)
        pa, pb, pt = S["accent"], S["ground"], S["ink"]
        grid, edge = "", f';border-color:{S["border"]}'
    elif S:                                            # the stage's own three colours, its grid lines and its card border
        pa, pb, pt = S["accent"], S["ground"], S["ink"]
        grid, edge, extra = (_skin_grid(sk) if sk else f'<div class="phx-grid phx-s{st[0]}"></div>'), f';border-color:{S["border"]}', S["vars"]
    shade = lambda soft, flat: ((S["soft"] if full else S["flat"]) if S and S["flat"] else (soft if full else flat))
    if typ in ("chip", "title", "namebar"):            # the small types: a dark plate, a light ink, the accent made readable on it
        if sk:                                         # (gen 4) the member's own plate and the ink that reads through it; its accent
            dk, light = sk["plate"], sk["plate_ink"]   # made readable on the plate, and without an accent the ink (no hue of ours)
            if typ == "title":                         # (the repair, 2026-12-06) a title has no plate: the lighter of the two is its
                light, dk = _title_pair(sk)            # words, the darker its shade (_skin measured that pair at TITLE_A)
            stroke = _toward(sk["accent"], light, dk) if sk["accent"] else light
        else:
            dk, light, stroke = _plate(pa, pb, pt)
        pj = light if sk else _rgba(light, .8)         # (the repair: a chip's unit - under a skin the ink the plate's floor measured)
        extra = (f";--pk:{_rgba(dk, .92 if typ == 'namebar' else .9)};--ph:{_rgba(light, .16)};--pi:{light}"
                 f";--pj:{pj};--ps:{stroke};--pd:{_rgba(dk, .55)}")

    sf = fv = ""                                       # (v4) its style's type faces: on this page, else refused
    if "face" in v:
        Fd, Ft = _face(pick, "d"), _face(pick, "t")
        if Fd is None or Ft is None or not {Fd["fam"], Ft["fam"]} <= _declared(ctx):
            raise PhotoFxSkip("its style's type face is not on this page")
        sf, fv = " phx-sf", f";--pfd:'{Fd['fam']}';--pfdw:{Fd['wt']};--pft:'{Ft['fam']}';--pftw:{Ft['wt']}"
    sh = v["shape"] if isinstance(v.get("shape"), dict) else {}      # (v4) its shape words, its move, its tilt factor
    mo = v["move"] if isinstance(v.get("move"), dict) else None
    kp = PACE.get(str(mo.get("pace")), 1.0) if mo else 1.0
    ez = EASE.get(str(mo.get("ease"))) if mo else None
    way = mo.get("way") if mo and mo.get("way") in ("drop", "slide") else None
    tn = _turn(pick)
    fsz = lambda tag: f";font-size:{T[tag]['size']}px" if sf else ""                   # (a text's own size in its style's face)
    fst = lambda tag: f' style="font-size:{T[tag]["size"]}px"' if sf else ""
    tsn = ";text-shadow:none" if sh.get("shadow") == "none" else ""
    bnone = {"none": ";border:0", "accent": ";border:2px solid var(--ps)"}.get(str(sh.get("border")), "")   # (a chip's plate)

    def corner(what):                                  # (v4) a corner of the style's shape (CORNER: square / soft / round px)
        k = ("square", "soft", "round").index(sh["corner"]) if sh.get("corner") in ("square", "soft", "round") else None
        return "" if k is None else f";border-radius:{CORNER[what][k]}px"

    def card(soft, flat):                              # (v4) a card's shadow and its shape - without "shape": as shipped
        sd = sh.get("shadow")
        shadow = "none" if sd == "none" else ((S["flat"] if S and S["flat"] else flat) if sd == "flat" else shade(soft, flat))
        return shadow, corner("card") + {"none": ";border:0", "hairline": f";border:1.5px solid {_rgba(pt, .45)}",
                                         "accent": f";border:2px solid {pa}"}.get(str(sh.get("border")), "")

    def ft(eid, a, b, d, ease, at, anchor=t0):         # (v4) every entrance: a move's pace (from its anchor) and ease - else as shipped
        if mo is None:
            return _from_to(eid, a, b, d, ease, at)
        return _from_to(eid, a, b, round(d * kp, 3), ez if ez and ease in ENTRY else ease, round(anchor + (at - anchor) * kp, 3))

    def atrest(a, b):                                  # (v4) a way's from-values: the rest values they add to the to-values
        return {**b, **{k: (1 if k == "scale" else 0) for k in ("x", "y", "scale") if k in a and k not in b}}

    def pic(tag, p, crop=None):
        q = L["pics"][tag]
        made.append(os.path.join(ctx.hf, "media", f"{e}{tag}.jpg"))
        return _pic(ctx, sid, tag, p, q["w"], q["h"], q["k"], crop)

    def bed():
        made.append(os.path.join(ctx.hf, "media", f"{e}z.jpg"))
        return _bed(ctx, sid, path, sk["ground"] if sk else None)    # (gen 4: washed with the member's ground)

    def hold(eid, to, after):                          # full profile only: slow and linear, ending on the cut
        after = after * kp                             # (v4: a move's pace)
        return _to(eid, to, dur - after, "none", t0 + after) if full and dur - after > 0.1 else ""

    T = L["texts"]
    if "beat" in L:                                    # (2026-12-07, release 2.0) TEXT BEATS above: only a pick with "beats" has
        _beats_ok(pick, dur)                           # "beat" in its layout. Checked again on the wrapper's own length (its cut)
        if sk:                                         # (its two inks: the lighter of the skin's plate pair is the words, as a
            light, dk = _title_pair(sk)                #  title's; without a skin the plan's own plate pair)
        else:
            dk, light, _st = _plate(pa, pb, pt)
        acc = _toward(sk["accent"], light, dk) if sk and sk["accent"] else (light if sk else _toward(pa, light, dk))
        # (repair 1) the numeral's dim is the skin's dim only where the light ink reads 4.5:1 on it: a light style's dim (the
        # comic's #ECECEC, the paper's tan) washed the photo pale under pale words; there the dark ink dims it, as on a dark style
        dim = sk["dim"] if sk and _contrast(light, sk["dim"]) >= 4.5 else (dk if sk else "#05080f")
        col = {"light": light, "dk": dk, "acc": acc, "dim": dim, "sk": sk, "corner": corner("slot")}
        L["_C"] = {_FD: _face(pick, "d")["C"], _FT: _face(pick, "t")["C"]}             # (the faces' capital heights and their
        L["_AD"] = {_FD: _face(pick, "d")["A"] - _face(pick, "d")["D"],                 #  A - D: a stamp cell centres its capitals)
                    _FT: _face(pick, "t")["A"] - _face(pick, "t")["D"]}
        inner = BEAT_TABLE[L["beat"]["kind"]]["page"](e, L, col)
        js = "".join(_from_to(i, a, b, d, ease, at) if k == "in" else _to(i, b, d, ease, at)
                     for i, k, _n, a, b, d, ease, at in beat_calls(L, t0, dur, e))
    elif typ == "frame" and v.get("dress") in DRESS:   # (2026-12-06, release 1.1) a frame's own look (THE FRAME'S OWN LOOKS above);
        q = L["pics"]["c"]                             # a pick without the key is drawn in the branch below, as shipped
        if L["dress"] == "side":
            left = L["side"] == "left"
            x0, _y0, pw, ph_ = L["boxes"]["c"]
            shadow, _cs = card("0 30px 60px rgba(0,0,0,.45)", "0 14px 0 rgba(0,0,0,.35)")   # (its shade: no corner, no border - it bleeds)
            seam = _toward(pa, pt, pb)                 # (the accent made readable on the ground, 3:1; a skin without one: its ink)
            sx = x0 + pw - SEAM_W if left else x0
            inner = (grid
                     + f'<div id="{e}c" class="phx-card" style="{_box(L["boxes"]["c"])};border:0;border-radius:0;box-shadow:{shadow}">'
                     f'<img id="{e}p" src="{pic("c", path, q["crop"])}" alt="" style="transform-origin:{q["pos"][0]:.1f}% '
                     f'{q["pos"][1]:.1f}%"></div>'
                     f'<div id="{e}s" style="position:absolute;left:{_px(sx)}px;top:0px;width:{SEAM_W}px;height:{_px(ph_)}px;'
                     f'background:{seam};transform-origin:50% 0"></div>')
            a, b = ({"yPercent": -100, "opacity": 1}, {"yPercent": 0, "opacity": 1}) if way == "drop" else (
                {"xPercent": -100 if left else 100, "opacity": 1}, {"xPercent": 0, "opacity": 1})
            js = ft(e + "c", a, b, 0.55, "power4.out", t0)   # (an ease of its own, never a style's spring: an overshoot would
            #                                                 pull a bleeding edge off the screen's edge and show the ground)
            js += ft(e + "s", {"scaleY": 0}, {"scaleY": 1}, 0.35, "power2.out", t0 + 0.3)
            for n_, tag in enumerate(t_ for t_ in "tuv" if t_ in T):
                inner += (f'<div id="{e}{tag}" class="phx-cap" style="left:{_px(T[tag]["x"])}px;top:{_px(T[tag]["y"])}px;'
                          f'width:{_px(T[tag]["w"])}px;justify-content:{"flex-start" if left else "flex-end"};opacity:0{fsz(tag)}">'
                          f'<span dir="auto">{_esc(T[tag]["text"])}</span></div>')
                js += ft(e + tag, {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, 0.35, "power2.out", t0 + 0.4 + 0.08 * n_)
            js += hold(e + "p", {"scale": HOLD["frame"]}, 0.55)
        elif L["dress"] == "bed":                      # (round 3) the photo on a soft copy of itself: the bed is there at the cut
            hair = _toward(pa, pt, pb)                 # (the accent made readable on the ground the bed is mixed toward; a skin
            #                                            without one: its ink)
            shadow, _cs = card("0 30px 60px rgba(0,0,0,.45)", "0 14px 0 rgba(0,0,0,.35)")   # (its shade: no corner, no border)
            made.append(os.path.join(ctx.hf, "media", f"{e}z.jpg"))
            inner = (_bed_div(e + "z", _bed_pic(ctx, sid, path, pb), sk)
                     + f'<div id="{e}c" class="phx-card" style="{_box(L["boxes"]["c"])};border:{BED_LINE}px solid {hair};'
                     f'border-radius:0;box-shadow:{shadow}"><img src="{pic("c", path)}" alt=""></div>')
            frm = {"left": {"x": -140, "y": 0, "scale": 1, "opacity": 0}, "right": {"x": 140, "y": 0, "scale": 1, "opacity": 0},
                   "rise": {"x": 0, "y": 70, "scale": 0.94, "opacity": 0}}[
                "left" if way == "slide" and L["enter"] == "rise" else L["enter"]]   # (the frame's entrances, never turned)
            if way == "drop":
                frm = {"x": 0, "y": -120, "scale": 1, "opacity": 0}
            js = ft(e + "c", frm, {"x": 0, "y": 0, "scale": 1, "opacity": 1}, 0.5, "power3.out", t0)
            if "t" in T:                               # (the frame's own caption, as shipped: its place, bar and timing)
                inner += (f'<div id="{e}t" class="phx-cap" style="opacity:0{fsz("t")}"><i></i><span dir="auto">{_esc(T["t"]["text"])}'
                          f'</span></div>')
                js += ft(e + "t", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, 0.35, "power2.out", t0 + 0.35)
            if full and dur > 0.1:                     # (full: the bed drifts the way the photo came in - to the left after a
                #                                        photo from the right, else to the right, a rise or a drop too; the photo
                #                                        stands)
                d_ = -1 if frm.get("x", 0) > 0 else 1
                js += _from_to(e + "z", {"x": -BED_DRIFT * d_}, {"x": BED_DRIFT * d_}, dur, "none", t0)
        elif L["dress"] == "room":                     # (2026-12-07, release 1.3) a photo in a drawn room: the whole screen is ONE
            #                                            picture made once - no grid, no bed, no caption, no colour on the page
            n_vig = (sk["shade"] if sk else "#000000") if (sk is None or "vignette" in sk) else None   # (the house grid has one;
            #                                            a skin only where its own stage shows one, as _skin_grid reads it)
            made.append(os.path.join(ctx.hf, "media", f"{e}c.jpg"))
            src = _room_pic(ctx, sid, path, q["crop"], L["wall"], L["side"], pb, pt, _toward(pa, pt, pb), n_vig)
            inner = (f'<div id="{e}c" class="phx-card" style="left:0px;top:0px;width:{W}px;height:{H}px;border:0;border-radius:0;'
                     f'box-shadow:none;transform-origin:{q["pos"][0]:.1f}% {q["pos"][1]:.1f}%"><img src="{src}" alt=""></div>')
            js = ft(e + "c", {"scale": L["from"]["scale"], "y": L["from"]["y"]}, {"scale": ROOM_HOLD, "y": 0}, ROOM_T, "power4.out", t0)
            #     (the photo fills the frame at the cut, then the view pulls back: an ease of its own, never a style's spring - an
            #      overshoot would shrink the picture under the frame's size and show the wrapper)
            js += hold(e + "c", {"scale": 1.0}, ROOM_T)
        else:
            if colour_of(path) > TONE_GREY:            # (round 3) a toned photo only where it takes nothing away
                raise PhotoFxSkip("a toned photo is never made of a colour photo (it would throw the photo's own colours away)")
            dk, md, lt = _tone_ends(pa, pb, pt)
            made.append(os.path.join(ctx.hf, "media", f"{e}c.jpg"))
            src = _tone_pic(ctx, sid, path, q["w"], q["h"], q["k"], q["crop"], dk, md, lt, pb if L["fade"] else None)
            inner = (f'<div id="{e}c" class="phx-card" style="left:0px;top:0px;width:{W}px;height:{H}px;border:0;border-radius:0;'
                     f'box-shadow:none;transform-origin:{q["pos"][0]:.1f}% {q["pos"][1]:.1f}%"><img src="{src}" alt=""></div>')
            js = ft(e + "c", {"scale": TONE_IN}, {"scale": HOLD["frame"]}, 0.6, "power3.out", t0)
            if "t" in T:                               # (the frame's own caption, as shipped: its place, bar and timing)
                inner += (f'<div id="{e}t" class="phx-cap" style="opacity:0{fsz("t")}"><i></i><span dir="auto">{_esc(T["t"]["text"])}'
                          f'</span></div>')
                js += ft(e + "t", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, 0.35, "power2.out", t0 + 0.35)
            js += hold(e + "c", {"scale": 1.0}, 0.65)
    elif typ == "frame":
        tilt, q = L["tilt"], L["pics"]["c"]
        shadow, cs = card("0 30px 60px rgba(0,0,0,.45)", "0 14px 0 rgba(0,0,0,.35)")
        inner = (grid
                 + f'<div id="{e}c" class="phx-card" style="{_box(L["boxes"]["c"])};box-shadow:{shadow}{edge}{cs}">'
                 f'<img src="{pic("c", path)}" alt="" style="object-position:{q["pos"][0]:.1f}% {q["pos"][1]:.1f}%"></div>')
        rest = {"x": 0, "y": 0, "scale": 1, "opacity": 1, "rotation": tilt}
        frm = {"left": {"x": -140, "y": 0, "scale": 1, "opacity": 0, "rotation": tilt + 2 * tn},
               "right": {"x": 140, "y": 0, "scale": 1, "opacity": 0, "rotation": tilt - 2 * tn},
               "rise": {"x": 0, "y": 70, "scale": 0.94, "opacity": 0, "rotation": tilt}}[
            "left" if way == "slide" and L["enter"] == "rise" else L["enter"]]       # (v4 slide: from its side; a rise from the left)
        if way == "drop":                              # (v4 drop: from above, turned a little more)
            frm = {"x": 0, "y": -120, "scale": 1, "opacity": 0, "rotation": tilt - 3 * (1 if tilt >= 0 else -1) * tn}
        js = ft(e + "c", frm, rest, 0.5, "power3.out", t0)
        if "t" in T:
            inner += (f'<div id="{e}t" class="phx-cap" style="opacity:0{fsz("t")}"><i></i><span dir="auto">{_esc(T["t"]["text"])}</span>'
                      f'</div>')
            js += ft(e + "t", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, 0.35, "power2.out", t0 + 0.35)
        js += hold(e + "c", {"scale": HOLD["frame"]}, 0.55)
    elif typ == "print":
        tilt, sign, q = L["tilt"], L["sign"], L["pics"]["c"]
        shadow = "0 34px 70px rgba(0,0,0,.6)" if full else "0 14px 0 rgba(0,0,0,.4)"
        cst, pbg, ibg = (fst("t") if "t" in T else ""), "", ""
        if sk:                                         # (gen 4) the print in the member's skin: its paper (not the house cream), the
            shadow = f"0 34px 70px {_rgba(sk['shade'], .6)}" if full else f"0 14px 0 {_rgba(sk['shade'], .4)}"    # shadow in its shade,
            pbg, ibg = f";background:{sk['paper']}", f";background:{_mix(sk['paper'], sk['paper_ink'], .08)}"     # the caption in its ink
            if _contrast(sk["paper"], _mix(sk["ground"], "#ffffff", .4)) < 1.3:    # (the repair, 2026-12-06) a light style: its paper
                shadow += f",0 0 0 1.5px {_rgba(sk['paper_ink'], .55)}"            # is within 1.3:1 of the brightest its washed bed
            if "t" in T:                                                           # can get - a hairline in its ink keeps the edge
                cst = ' style="' + (f'font-size:{T["t"]["size"]}px;' if sf else "") + f'color:{sk["paper_ink"]}"'
        cap = f'<div class="phx-pcap" dir="auto"{cst}>{_esc(T["t"]["text"])}</div>' if "t" in T else ""
        inner = (_bed_div(e + "z", bed(), sk)
                 + f'<div id="{e}c" class="phx-paper" style="{_box(L["boxes"]["c"])};padding-bottom:{L["foot"]}px;box-shadow:{shadow}'
                 f'{corner("paper")}{pbg}">'
                 f'<img src="{pic("c", path)}" alt="" style="width:{q["w"]}px;height:{q["h"]}px{ibg}">{cap}</div>')
        js = ""
        if full and dur > 0.1:
            js += _from_to(e + "z", {"scale": 1}, {"scale": 1.08}, dur, "none", t0)
        a, b = {"y": -120, "scale": 1, "rotation": tilt - 6 * sign * tn, "opacity": 0}, {"y": 0, "scale": 1, "rotation": tilt, "opacity": 1}
        if way == "slide":                             # (v4 slide: in from the side it leans away from)
            a = {"x": -180 * sign, "y": 0, "opacity": 0, "rotation": tilt - 6 * sign * tn}
        js += ft(e + "c", a, atrest(a, b), 0.6, "back.out(1.4)", t0)
        js += hold(e + "c", {"scale": HOLD["print"], "rotation": tilt + PRINT_TURN * tn * sign}, 0.65)
    elif typ == "twoup" and L.get("style") == "prints":    # two tilted paper prints on the stage, no divider
        shadow = "0 34px 70px rgba(0,0,0,.6)" if full else "0 14px 0 rgba(0,0,0,.4)"
        pbg = ibg = ""
        if sk:                                         # (gen 4) both papers in the member's skin, their shadow in its shade
            shadow = f"0 34px 70px {_rgba(sk['shade'], .6)}" if full else f"0 14px 0 {_rgba(sk['shade'], .4)}"
            pbg, ibg = f";background:{sk['paper']}", f";background:{_mix(sk['paper'], sk['paper_ink'], .08)}"
        if S and S["key"]:                             # (white paper on the light stage: a hairline keeps its edge)
            shadow += f",0 0 0 1.5px {S['key']}"
        ql, qr = L["pics"]["l"], L["pics"]["r"]
        inner = (grid + ("" if S else '<div class="phx-tint"></div>') + f'<div id="{e}g" class="phx-grp">'
                 f'<div id="{e}l" class="phx-paper" style="{_box(L["boxes"]["l"])};box-shadow:{shadow}{corner("paper")}{pbg}">'
                 f'<img src="{pic("l", path_b)}" alt="" style="width:{ql["w"]}px;height:{ql["h"]}px{ibg}"></div>'
                 f'<div id="{e}r" class="phx-paper" style="{_box(L["boxes"]["r"])};box-shadow:{shadow}{corner("paper")}{pbg};opacity:0">'
                 f'<img src="{pic("r", path)}" alt="" style="width:{qr["w"]}px;height:{qr["h"]}px{ibg}"></div></div>')
        la, ra = {"y": -90, "rotation": -6.2 * tn, "opacity": 0}, {"y": -120, "rotation": 5.5 * tn, "opacity": 0}
        if way == "slide":                             # (v4 slide: in from their sides)
            la, ra = {"x": -160, "y": 0, "rotation": -6.2 * tn, "opacity": 0}, {"x": 160, "y": 0, "rotation": 5.5 * tn, "opacity": 0}
        js = (ft(e + "l", la, atrest(la, {"y": 0, "rotation": -3.2 * tn, "opacity": 1}), 0.5, "power3.out", t0)
              + ft(e + "r", ra, atrest(ra, {"y": 0, "rotation": 2.0 * tn, "opacity": 1}), 0.6, "back.out(1.4)", t0 + 0.3))
        for tag, side, at in (("t", "l", 0.75), ("u", "r", 0.90)) if "t" in T else ():
            b = L["boxes"][side]
            inner += (f'<div id="{e}{tag}" class="phx-lab" dir="auto" style="left:{_px(b[0] + b[2] / 2 - L["room"] / 2)}px;top:772px;'
                      f'width:{_px(L["room"])}px;opacity:0{fsz(tag)}">{_esc(T[tag]["text"])}</div>')
            js += ft(e + tag, {"opacity": 0, "y": 10}, {"opacity": 1, "y": 0}, 0.3, "power2.out", t0 + at)
        js += hold(e + "g", {"scale": HOLD["twoup"]}, 1.0)
    elif typ == "twoup":
        shadow, cs = card("0 30px 60px rgba(0,0,0,.45)", "0 14px 0 rgba(0,0,0,.35)")
        ql, qr = L["pics"]["l"], L["pics"]["r"]
        inner = (grid + ("" if S else '<div class="phx-tint"></div>')
                 + f'<div id="{e}g" class="phx-grp">'
                 f'<div id="{e}l" class="phx-card" style="{_box(L["boxes"]["l"])};box-shadow:{shadow}{edge}{cs}">'
                 f'<img src="{pic("l", path_b)}" alt="" style="object-position:{ql["pos"][0]:.1f}% {ql["pos"][1]:.1f}%"></div>'
                 f'<div id="{e}r" class="phx-card" style="{_box(L["boxes"]["r"])};box-shadow:{shadow}{edge}{cs};opacity:0">'
                 f'<img src="{pic("r", path)}" alt="" style="object-position:{qr["pos"][0]:.1f}% {qr["pos"][1]:.1f}%"></div>'
                 f'<div id="{e}d" class="phx-div" style="opacity:0"></div></div>')
        la, ra = {"x": -60, "opacity": 0, "rotation": -1 * tn}, {"x": 140, "opacity": 0, "rotation": 1 * tn}
        if way == "drop":                              # (v4 drop: both from above, the right one as late as shipped)
            la, ra = {"x": 0, "y": -90, "opacity": 0, "rotation": -1 * tn}, {"x": 0, "y": -90, "opacity": 0, "rotation": 1 * tn}
        js = (ft(e + "l", la, atrest(la, {"x": 0, "opacity": 1, "rotation": -1 * tn}), 0.4, "power2.out", t0)
              + ft(e + "d", {"scaleY": 0, "opacity": 1}, {"scaleY": 1, "opacity": 1}, 0.4, "power2.out", t0 + 0.2)
              + ft(e + "r", ra, atrest(ra, {"x": 0, "opacity": 1, "rotation": 1 * tn}), 0.45, "power3.out", t0 + 0.35))
        if "t" in T:
            inner += (f'<div id="{e}t" class="phx-lab" dir="auto" style="left:{L["boxes"]["l"][0]}px;opacity:0{fsz("t")}">'
                      f'{_esc(T["t"]["text"])}</div>'
                      f'<div id="{e}u" class="phx-lab" dir="auto" style="left:{L["boxes"]["r"][0]}px;opacity:0{fsz("u")}">'
                      f'{_esc(T["u"]["text"])}</div>')
            js += (ft(e + "t", {"opacity": 0}, {"opacity": 1}, 0.3, "power2.out", t0 + 0.6)
                   + ft(e + "u", {"opacity": 0}, {"opacity": 1}, 0.3, "power2.out", t0 + 0.8))
        js += hold(e + "g", {"scale": HOLD["twoup"]}, 0.9)
    elif typ == "nametag":
        ink = "#0b0f16" if _luminance(pa) > 0.45 else "#fff"
        t_tag = max(t0, min(max(t0 + 0.4, t0 + L["at"] - 0.2), t0 + dur - 1.5))
        fc = bc = corner("face")                       # (v4) the portrait's shape: its corners, its border, its shadow
        bc += {"none": ";border:0", "hairline": f";border:2px solid {_rgba(pt, .6)}", "accent": f";border:3px solid {pa}"}.get(
            str(sh.get("border")), "")
        fc += ";box-shadow:none" if sh.get("shadow") == "none" else (";box-shadow:0 24px 50px rgba(0,0,0,.4)"
                                                                      if sh.get("shadow") == "soft" and full else "")
        if sk:                                         # (gen 4) the name tag in the member's skin
            ink = next((c for c in (sk["ink"], sk["ground"]) if _contrast(c, pa) >= 4.5), None)    # the tag's text: its ink, else
            if ink is None:                                                                        # its ground - the first that
                ink = _toward(sk["ink"], "#000000" if _luminance(pa) > 0.179 else "#ffffff", pa, 4.5)   # reads on the tag, else repaired
            if str(sh.get("border")) not in ("none", "hairline", "accent"):    # (the frame line when its shape words name none: its paper)
                bc += f";border-color:{_rgba(sk['paper'], .9)}"
            if sh.get("shadow") == "none":             # the face's shadow: the hard accent offset is a house habit - drawn only
                fc = corner("face") + ";box-shadow:none"                       # when the style's own CSS shows offset shadows
            elif "offset" in sk:
                fc = corner("face") + f";box-shadow:8px 8px 0 {sk['offset']}"
            elif sh.get("shadow") == "flat":           # (the repair, 2026-12-06) its shape word says flat: the flat shadow its cards
                fc = corner("face") + f";box-shadow:0 14px 0 {_rgba(sk['shade'], .35 if _luminance(sk['ground']) <= 0.42 else .16)}"
            elif full:                                 # (_skin_stage's own "flat" - on both profiles, never the blurred one)
                fc = corner("face") + f";box-shadow:0 24px 50px {_rgba(sk['shade'], .4)}"
            else:
                fc = corner("face") + ";box-shadow:none"
        bc = f' style="{bc[1:]}"' if bc else ""
        inner = (_bed_div(e + "z", bed(), sk)
                 + f'<div id="{e}c" class="phx-face" style="{_box(L["boxes"]["c"])}{fc}">'
                 f'<img src="{pic("c", path, L["pics"]["c"]["crop"])}" alt=""><b{bc}></b></div>'
                 f'<div class="phx-row" style="top:740px;height:72px"><div id="{e}t" class="phx-tag" style="opacity:0{corner("tag")}">'
                 f'<span id="{e}u" dir="auto" style="opacity:0;color:{ink}{fsz("u")}">{_esc(T["u"]["text"])}</span></div></div>')
        fa = {"scale": 0.9, "opacity": 0}
        if way:                                        # (v4 drop / slide: the portrait comes in from above / the left)
            fa = {"y": -80, "scale": 1, "opacity": 0} if way == "drop" else {"x": -120, "scale": 1, "opacity": 0}
        js = (ft(e + "c", fa, atrest(fa, {"scale": 1, "opacity": 1}), 0.45, "back.out(1.5)", t0)
              + ft(e + "t", {"scaleX": 0, "opacity": 1}, {"scaleX": 1, "opacity": 1}, 0.3, "power3.out", t_tag, t_tag)
              + ft(e + "u", {"opacity": 0}, {"opacity": 1}, 0.2, "power2.out", t_tag + 0.2, t_tag)
              + hold(e + "c", {"scale": HOLD["nametag"]}, 0.5))
    elif typ == "stack":
        shadow, cs = card("0 30px 60px rgba(0,0,0,.45)", "0 14px 0 rgba(0,0,0,.35)")
        tags = [t for t in ("a", "b", "c") if t in L["pics"]]
        src = dict(zip(tags, path_b + [path]))
        gap = 0.25 if len(tags) == 2 else 0.22         # the cards land one after the other, this shot's own last
        inner, js = grid + f'<div id="{e}g" class="phx-grp">', ""
        for n, tag in enumerate(tags):
            q, b, rot = L["pics"][tag], L["boxes"][tag], L["rots"][tag]
            veil = "" if tag == "c" else VEIL          # (the cards under the top one stand back)
            if sk and veil:                            # (gen 4: the same flat veil in the member's shade, never the house navy)
                veil = f'<div style="position:absolute;inset:0;background:{_rgba(sk["shade"], .24)}"></div>'
            inner += (f'<div id="{e}{tag}" class="phx-card" style="{_box(b)};box-shadow:{shadow}{edge}{cs}{";opacity:0" if n else ""}">'
                      f'<img src="{pic(tag, src[tag])}" alt="" style="object-position:{q["pos"][0]:.1f}% {q["pos"][1]:.1f}%">{veil}</div>')
            if tag == "c":
                a = ({"x": 0, "y": -100, "scale": 1, "opacity": 0, "rotation": rot} if way == "drop"   # (v4 drop: every card
                     else {"y": 80, "scale": 0.95, "opacity": 0, "rotation": rot})                       #  from above)
                js += ft(e + tag, a, atrest(a, {"y": 0, "scale": 1, "opacity": 1, "rotation": rot}), 0.45, "back.out(1.3)", t0 + gap * n)
            else:
                a = ({"x": 0, "y": -100, "scale": 1, "opacity": 0, "rotation": rot * 2} if way == "drop"
                     else {"x": -150 if b[0] + b[2] / 2 < 960 else 150, "opacity": 0, "rotation": rot * 2})
                js += ft(e + tag, a, atrest(a, {"x": 0, "opacity": 1, "rotation": rot}), 0.4, "power3.out", t0 + gap * n)
        inner += "</div>"
        js += hold(e + "g", {"scale": HOLD["stack"]}, 0.9)
    elif typ == "circle":
        cx, cy = L["centre"]
        tone = _tone2(pb, pa, pt)                      # the stage: this ground beside a deep shade of the accent (_tone2)
        if sk and _contrast(pt, tone) < 4.5:           # (REPAIR 2, 2026-12-06: under a skin the caption stands half on this tone - it
            tone = next((x for x in (_mix(tone, pb, k / 10) for k in range(1, 11)) if _contrast(pt, x) >= 4.5), pb)   # moves toward
            #                                            the skin's ground, which _skin keeps at 4.5:1 with the ink, until it reads)
        shadow = shade("0 26px 60px rgba(0,0,0,.45)", "0 12px 0 rgba(0,0,0,.35)")
        inner = (("" if own else f'<div class="phx-duo" style="background:linear-gradient({90 + L["lean"]:.0f}deg,{pb} 0,{pb} 50%,'
                  f'{tone} calc(50% + 1.5px),{tone} 100%)"></div>')                  # (v4: never a duo over the style's own stage)
                 + f'<div id="{e}g" class="phx-grp" style="transform-origin:{cx}px {cy}px">'
                 f'<div id="{e}c" class="phx-disc" style="{_box(L["boxes"]["c"])};box-shadow:{shadow}">'
                 f'<img src="{pic("c", path, L["pics"]["c"]["crop"])}" alt=""></div>'
                 f'<div id="{e}d" class="phx-ring" style="{_box(L["boxes"]["d"])};border-width:6px;opacity:0"></div></div>')
        a = {"scale": 0.82, "opacity": 0}
        if way:                                        # (v4 drop / slide: the disc from above / the left, its ring as shipped)
            a = {"y": -100, "scale": 1, "opacity": 0} if way == "drop" else {"x": -120, "scale": 1, "opacity": 0}
        js = (ft(e + "c", a, atrest(a, {"scale": 1, "opacity": 1}), 0.5, "back.out(1.4)", t0)
              + ft(e + "d", {"scale": 1.18, "opacity": 0}, {"scale": 1, "opacity": 1}, 0.4, "power3.out", t0 + 0.2))
        if "t" in T:
            inner += (f'<div id="{e}t" class="phx-cap" style="opacity:0{fsz("t")}"><i></i><span dir="auto">{_esc(T["t"]["text"])}</span>'
                      f'</div>')
            js += ft(e + "t", {"opacity": 0, "y": 14}, {"opacity": 1, "y": 0}, 0.35, "power2.out", t0 + 0.35)
        js += hold(e + "g", {"scale": HOLD["circle"]}, 0.65)
    elif typ == "spot":                                # see-through: the base photo plays its own move under a scrim that stays still
        cx, cy, rh = L["hole"]
        t_s = t0 + 0.35                                # (the plain photo is seen first)
        dz0, dz1 = "rgba(5,8,15,0)", "rgba(5,8,15,.66)"
        if sk:                                         # (gen 4) the scrim in the member's dim, never lighter than the shipped .66
            dz0, dz1 = _rgba(sk["dim"], 0), _rgba(sk["dim"], max(.66, sk["dim_a"]))
        inner = (f'<div id="{e}z" class="phx-dim" style="background:radial-gradient(circle at {cx:.1f}px {cy:.1f}px,{dz0} {rh}px,'
                 f'{dz1} {rh + L["feather"]}px);transform-origin:{cx:.1f}px {cy:.1f}px;opacity:0"></div>'
                 f'<div id="{e}c" class="phx-ring" style="{_box(L["boxes"]["c"])};opacity:0"></div>')
        js = (ft(e + "z", {"scale": 1.5, "opacity": 0}, {"scale": 1, "opacity": 1}, 0.5, "power2.out", t_s, t_s)
              + ft(e + "c", {"scale": 1.1, "opacity": 0}, {"scale": 1, "opacity": 1}, 0.3, "power2.out", t_s + 0.3, t_s))
    elif typ == "chip":                                # see-through: a small plate slides into its corner slot, the number rises in it
        size, w = L["size"], L["boxes"]["c"][2]
        m, nh = 0.14 * size, 0.72 * size               # (the mask: the number's own height + room for its rise)
        t_c = max(t0 + 0.30, min(t0 + L["at"] - 0.10, t0 + dur - 1.60))
        rad = corner("slot") or ";border-radius:14px"  # (v4: the style's corner, its plate's border)
        mask, cn, ry, uy = (f"top:{_px(26 - m)}px;width:{w - 60}px;height:{_px(nh + 2 * m)}px", f"top:{_px(m)}px;font-size:{size}px",
                            26 + nh + 14, 26 + nh + 30)
        if "fz" in L:                                  # (v4: in its style's faces - its mask, line box, rule and unit as measured)
            mask = f'top:{_px(L["fz"]["mask"][0])}px;width:{w - 60}px;height:{_px(L["fz"]["mask"][1])}px'
            cn = f'top:{_px(L["fz"]["top"])}px;font-size:{size}px;line-height:{_px(L["fz"]["lh"])}px'
            ry, uy = L["fz"]["rule"], L["fz"]["unit"]
        inner = (f'<div id="{e}c" class="phx-slot" style="{_box(L["boxes"]["c"])}{rad}">'
                 f'<div id="{e}d" class="phx-plate" style="{rad[1:]}{bnone};opacity:0"></div>'
                 f'<div class="phx-mask" style="left:30px;{mask}">'
                 f'<div id="{e}t" class="phx-cn" dir="auto" style="{cn};opacity:0">{_esc(T["t"]["text"])}</div></div>'
                 f'<div id="{e}l" class="phx-rule" style="left:30px;top:{_px(ry)}px;width:{L["rule"]}px;opacity:0"></div>')
        js = (ft(e + "d", {"xPercent": -100 if L["corner"] == "tl" else 100, "opacity": 1}, {"xPercent": 0, "opacity": 1}, 0.34,
                 "expo.out", t_c - 0.10, t_c)
              + ft(e + "t", {"yPercent": 150, "opacity": 1}, {"yPercent": 0, "opacity": 1}, 0.36, "power3.out", t_c, t_c)
              + ft(e + "l", {"scaleX": 0, "opacity": 1}, {"scaleX": 1, "opacity": 1}, 0.28, "power3.out", t_c + 0.10, t_c))
        if "u" in T:
            inner += (f'<div id="{e}u" class="phx-cu" dir="auto" style="left:30px;top:{_px(uy)}px;opacity:0{fsz("u")}">'
                      f'{_esc(T["u"]["text"])}</div>')
            js += ft(e + "u", {"opacity": 0, "x": -10}, {"opacity": 1, "x": 0}, 0.26, "power2.out", t_c + 0.167, t_c)
        inner += "</div>"
    elif typ == "title":                               # see-through: 1-3 heavy words rise out of their line, low-left over a soft shade
        size, words = L["size"], L["words"]
        t_t = max(t0 + 0.35, min(t0 + L["at"] - 0.20, t0 + dur - 1.80))
        stops = ((0, 0), (.1, 3), (.3, 7), (.5, 12), (.62, 18), (.68, 28), (.74, 60), (.8, 100))    # (alpha, % of the lower third)
        bar, tl_ = (840 - 0.70 * size, 0.70 * size), (840 - 0.9985 * size, "")
        if "fz" in L:                                  # (v4: in its style's display face - its bar, its line box as measured)
            bar, tl_ = (L["boxes"]["l"][1], L["boxes"]["l"][3]), (L["fz"]["top"], f';line-height:{_px(L["fz"]["lh"])}px')
        inner = (f'<div id="{e}g" class="phx-shade" style="background:linear-gradient(180deg,'
                 + ",".join(f"{_rgba(dk, a)} {p}%" for a, p in stops) + ');opacity:0"></div>'
                 f'<div id="{e}l" class="phx-bar" style="left:96px;top:{_px(bar[0])}px;height:{_px(bar[1])}px;opacity:0"></div>'
                 f'<div class="phx-tl" dir="auto" style="left:124px;top:{_px(tl_[0])}px;font-size:{size}px{tl_[1]}{tsn}">'
                 + "".join(f'<span class="phx-tm"><b id="{e}{tag}" style="opacity:0">{_esc(wd)}</b></span>' for tag, wd in zip("tuv", words))
                 + "</div>")                           # (dir on the line only: a word with its own would be left out of it)
        js = (ft(e + "g", {"opacity": 0}, {"opacity": 1}, 0.40, "power2.out", t_t - 0.20, t_t)
              + ft(e + "l", {"scaleY": 0, "opacity": 1}, {"scaleY": 1, "opacity": 1}, 0.26, "power3.out", t_t - 0.06, t_t)
              + "".join(ft(e + tag, {"yPercent": 140, "opacity": 1}, {"yPercent": 0, "opacity": 1}, 0.42, "expo.out", t_t + 0.067 * k, t_t)
                        for k, tag in enumerate("tuv"[:len(words)])))
    elif typ == "namebar":                             # see-through: a name bar over the portrait - its spine, its plate, then the name
        size, pw, right = L["size"], L["plate"], L["side"] == "r"
        rad, pad = ("6px 0 0 6px", 36) if right else ("0 6px 6px 0", 28)
        if sh.get("corner") in ("square", "soft", "round"):    # (v4: the plate's outer corners in the style's shape)
            r_ = CORNER["plate"][("square", "soft", "round").index(sh["corner"])]
            rad = f"{r_}px 0 0 {r_}px" if right else f"0 {r_}px {r_}px 0"
        mask, nn = (f"top:{_px((88 - size) / 2 - 0.14 * size)}px;width:{pw - pad}px;height:{_px(1.28 * size)}px",
                    f"top:{_px(0.14 * size)}px;font-size:{size}px")
        if "fz" in L:                                  # (v4: in its style's display face - its mask and line box as measured)
            mask = f'top:{_px(L["fz"]["mask"][0])}px;width:{pw - pad}px;height:{_px(L["fz"]["mask"][1])}px'
            nn = f'top:{_px(L["fz"]["top"])}px;font-size:{size}px;line-height:{_px(L["fz"]["lh"])}px'
        t_n = max(t0 + 0.35, min(t0 + L["at"] - 0.25, t0 + dur - 1.50))
        inner = (f'<div id="{e}l" class="phx-spine" style="left:{L["boxes"]["l"][0]}px;top:740px;height:100px;opacity:0"></div>'
                 f'<div id="{e}c" class="phx-slot" style="{_box(L["boxes"]["c"])};border-radius:{rad}">'
                 f'<div id="{e}d" class="phx-plate" style="border-radius:{rad};opacity:0"></div>'
                 f'<div class="phx-mask" style="left:{pad}px;{mask}"><div id="{e}t" class="phx-nn" dir="auto" style="{nn};'
                 f'opacity:0">{_esc(T["t"]["text"])}</div></div></div>')
        js = (ft(e + "l", {"scaleY": 0, "opacity": 1}, {"scaleY": 1, "opacity": 1}, 0.22, "power3.out", t_n, t_n)
              + ft(e + "d", {"xPercent": 101 if right else -101, "opacity": 1}, {"xPercent": 0, "opacity": 1}, 0.34, "expo.out",
                   t_n + 0.10, t_n)
              + ft(e + "t", {"yPercent": 140, "opacity": 1}, {"yPercent": 0, "opacity": 1}, 0.36, "power3.out", t_n + 0.22, t_n))
    else:                                              # bignum: see-through too - the base photo moves on under it
        size = L["size"]
        t_num = max(t0 + 0.15, min(max(t0 + 0.25, t0 + L["at"] - 0.25), t0 + dur - 1.6))
        zsk = nsk = usk = ""
        if sk:                                         # (gen 4) the scrim in the member's dim at the alpha its number reads through,
            zsk = f"background:{_rgba(sk['dim'], sk['dim_a'])};"               # the number in its ink; the unit in its accent only
            nsk = f";color:{sk['dim_ink']};text-shadow:0 6px 0 {_rgba(sk['dim'], .35)}"    # when that reads 3:1 over any pixel
            ucol = sk["accent"] if sk["accent"] and _worst(sk["accent"], sk["dim"], sk["dim_a"]) >= 3.0 else sk["dim_ink"]
            usk = f";color:{ucol};text-shadow:0 3px 0 {_rgba(sk['dim'], .35)}"
        inner = (f'<div id="{e}z" class="phx-scrim" style="{zsk}opacity:0"></div>'
                 f'<div class="phx-row" style="top:{430 - size // 2}px;height:{size}px">'
                 f'<div id="{e}t" class="phx-num" dir="auto" style="font-size:{size}px{nsk}{tsn};opacity:0">{_esc(T["t"]["text"])}</div></div>')
        js = (ft(e + "z", {"opacity": 0}, {"opacity": 1}, 0.3, "power2.out", t_num - 0.15, t_num)
              + ft(e + "t", {"scale": 1.25, "opacity": 0}, {"scale": 1, "opacity": 1}, 0.35, "expo.out", t_num, t_num))
        if "u" in T:
            inner += (f'<div class="phx-row" style="top:578px;height:64px">'
                      f'<div id="{e}u" class="phx-unit" dir="auto" style="opacity:0{fsz("u")}{usk}{tsn}">{_esc(T["u"]["text"])}</div></div>')
            js += ft(e + "u", {"opacity": 0, "y": 12}, {"opacity": 1, "y": 0}, 0.25, "power2.out", t_num + 0.2, t_num)
    on = ""
    if own and (full or not OS["busy"]):               # (v4) the style's own stage under the card: its rule's full-frame div on track
        kids = "".join(f'<div class="{c}"></div>' for c in OS["kids"])     # 11 (never beside the next shot's template on 10) - on
        ctx.clip(f'<div class="{OS["name"]}" style="position:absolute;inset:0">{kids}</div>', t0, dur, 11, eid=e + "w")   # lite a
        on = " phx-on"                                 # stage rule that moves is left out: the card's own flat ground, its colour
    ctx.clip(inner, t0, dur, 12, cls=f"phx phx-{typ}{sf}{on}", style=f"--pa:{pa};--pb:{pb};--pt:{pt}{extra}{fv}", eid=e)
    ctx.js.append(js)
    return typ
