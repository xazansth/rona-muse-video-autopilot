# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Photo treatments ("photo fx", 2026-12-03): the chooser. A video made mostly of photos is not a slideshow - roughly 1 photo in
5-10 (at most 2 in 5) gets a TREATMENT for its one shot, the rest stay plain full-frame photos with their camera move (studio/stillmotion.py):

  frame     the photo as a framed card on a dark grid, a short caption under it
  print     a white-border print, tilted, over a blurred dark copy of itself
  twoup     two framed photos side by side (this shot's and the shot before's), a small label each - or the two as tilted prints
  nametag   a portrait in a rounded frame with the name the narrator says
  bignum    the photo dimmed, the one number the narrator says over it (see-through: the photo moves on under it)
  stack     2-3 tilted framed cards on the dark grid: this photo on top of the photos of the 1-2 shots before it (the same subject)
  spot      the photo stays full frame and dims, but for a soft circle on its one face (see-through; only under a move that barely
            carries the face - a hold, a creep, a push anchored on it, most pulls: photofx_draw.layout checks the move itself)
  circle    the photo as a big round crop on its one face with an accent ring, on a flat two-tone background of the plan's colours
  chip      a small plate in a top corner of the full-frame photo with the number the narrator says, its unit under it (see-through)
  title     1-3 heavy words low-left on the full-frame photo beside an accent bar: the plan's caption as he says it (see-through)
  namebar   the name the narrator says on a plate that opens from an accent spine, low on the portrait itself (see-through; only
            under a move that keeps its one face in the frame and clear of the bar). A name gets ONE tag: the nametag card or this
            bar - the bar leads on every second name, on a big face (7 % of the frame) and on one the card would show badly
The see-through types (SEE) leave the photo full frame with its move; chip, title and namebar are LIGHT (one small piece of
type), so they may come more often than a card. The cards on the grid (STAGED: frame, twoup, stack, circle) stand on a STAGE made
from the plan's own colours - dark (the grid as before), paper (a light ground, ink lines) or tint (the background moved toward
the accent): the video is cut into round(length / 150 s) equal sections, 8 at most, and each gets one in turn (dark first, then
the two others in the seed's order; under 3 min 45 s there is one section: the dark grid). The stage is written into the pick.

This module decides WHERE (the switch, the plan record, the chooser, the text rules); studio/photofx_draw.py draws (geometry, CSS,
the timeline). A treatment is NOT a shot["template"]: it is its own key, drawn by hf_build OVER the untouched base still, so a
treatment that cannot be drawn leaves the plain photo with its move (the fallback), and no "movement", "beat", "layout" or
"template" is ever written or changed here.

THE SWITCH: flags.photofx() - RONA_PHOTOFX, default ON. Off (RONA_PHOTOFX=0 on one PC): record() gives None, assign() returns 0
before it reads a shot (picks already in a plan are left where they are, and not drawn), plan.json / pages / exports as before.

THE RECORD plan["photofx"] = {"v": 1, "seed": <16 hex>, "profile": "lite" | "full"} - written by plan_gemini.finish only
(record()), for a style plan (motion + theme + cuts_only) that is not a commentary, not a GTA style, has no icons / word captions
and keeps the picked still moves. Nothing is treated without it: every older project, hand plan and fixture is untouched.
  seed      sha256("phx1|" + slug)[:16] - the same on every PC
  profile   "lite" on a small PC (scenes._lite(), frozen at finish like the scenes): no hold tween, flat shadows
  never     (by hand) ["print", ...]: types never offered in this video; also "paper" / "tint" (a stage) and "prints" (a two-up of prints)
A hand plan may carry {"v": 1} alone (seed from the main slug, profile lite); a style's "photofx": false = none in its videos.
assign() adds "gen": GEN when it picks: a plan whose picks an EARLIER generation made (no "gen" = round one) keeps them as they
are, none added - the video the member saw, its parts and an export made after an update show the same treatments. A plan with
no pick of the chooser's yet is picked by this one.
A FACE treatment (name tag, name bar, spotlight, round portrait) needs the still picker's face CONFIRMED (face_sure: the tracker's
better finder agrees with the box, and sees no second person as near the camera); the answer is kept with the picture's facts (pic_info.json), so every later pass and another
PC with the project folder get the same one. No such finder on this PC = no face treatment.

THE PICK shot["photofx"] = {"type", "by": why in words, "fit": score, "v": {...}, "text": {...}, "pair": {"id", "file"}, "pile": [...]}
  by        marks it as the chooser's own: dropped and picked again on every pass (stillmotion.picked's contract); a hand pick
            without "by" is kept as written and counted as a neighbour
  v         frame {"tilt": 1.2 | -1.2, "enter": left | right | rise}; print {"tilt": 2.5 | -2.5}; stack {"tilt": 2.0 | -2.0};
            circle {"lean": 10.0 | -10.0} (the slant of its two-tone background); chip {"corner": tr | tl}; namebar {"side": l | r};
            twoup {"style": "prints"} when it is two prints; frame / twoup / stack / circle also {"stage": paper | tint} - its
            section's stage, left out on the dark grid; the others {}
  text      (left out when empty) frame / print / circle {"cap"}; twoup {"l", "r"}; nametag / namebar {"name", "at"}; bignum / chip
            {"num", "unit", "at"}; title {"cap", "at"} ("at" = the word's start in seconds from the shot's start)
  pair      twoup only: the shot before (its id + its picture, project-relative) - the left card
  pile      stack only: the 1-2 shots before it, oldest first (each its id + its picture, project-relative) - the cards under its own

THE RULES (assign), in numbers. A photo stays PLAIN when: it is not a full-frame photo file of its own (a screenshot, a web page,
a flagged portrait, an AI picture, a HUD shot, a clip); it has a template, an overlay, a card, a layout, a url, a burn, a
transition or a movement of its own; its picture is unreadable or a document (or its beat is "document"); a text of an earlier
shot is held over it; a neighbour is a graphic (a template, a card, a text, an inset) or a template started in the 8 s before it;
a neighbour has no file; it is the first or last shot or starts before 12 s; it is shorter than 3 s or longer than 9 s; it or the
next shot does not come in on a hard cut (a treatment is opaque until its cut); no type reaches FIT_MIN = 55; the pacing says no.
No video with fewer than 10 photos or fewer than 6 candidates gets any.
PACING: at most N = min(round(share x photos), floor(3 x minutes)), share 0.06-0.40 (v4: 0.18-0.32 by the photos' part, x the
style's q), the opaque cards (CARD) max(2, ceil(0.4 N)) of them; two treated photos at least 8 s and 3 shots apart (2 shots when one
of the two is light); at most 4 in any 60 s (3 light ones, 3 others); in the first minute 1 light one (none before 20 s) and 1
other; never the same type twice running; caps a type (bignum max(2, P // 25), twoup, stack and spot max(1, P // 20) each,
nametag, namebar and circle max(1, P // 15) each, frame, print, chip and title max(2, N // 6) each; frame + print + stack + spot +
circle - the types that fit from the picture alone (GENERIC) - max(2, ceil(0.6 N)) together); texts 20 s apart (12 s when one of
the two is light, 30 s two of the same light type, 60 s two big numbers); one name tag or name bar a name.
THE PASS, in rounds until one adds nothing: the photos by priority (the best fit first) under every rule but "twice running" -
first only the types a line asks for (FIRST: a two-up, a name, a number, a title, a spot), then every type; then, in video order,
a pick of the round with the type of the treated photo before or after it takes another of its options or is dropped. A video
left under half its budget is topped up once: the rounds again, up to ceil(N / 2) picks, frame and print up to the cards' cap.
Fixed and hand picks are never dropped; every rule holds across fixed + new picks in the result.
TEXT is never invented and never cut: a caption is the shot's own planner-written must_show (2-5 words, mostly SPOKEN over the
shot, every digit of it spoken), a name is a name the narrator says over the shot that the plan also names, a number is the
one number said over the shot. A title is that caption at 1-3 words and 16 characters (one word: only a name he says over the
shot), shown from the moment he says it. A big number needs a MEASURE (a unit word, a currency sign, a % / K / M / B) and a shot
that is about it (a stat shot, or the figure written in its must_show); a chip takes a measured number or one of three digits and
more, and scores under a big number that was offered. Deterministic: no clock, no random state - the same plan + pictures + words
give the same picks.

GENERATION 4 (the image engine, 2026-12-06: flags.imgengine(), RONA_IMGENGINE) - the same eleven types behind other gates. A video
needs one photo, not ten. A photo stays plain only for a HARD reason (not a photo shot, a graphic of its own, an unreadable or a
document picture, a template in the 8 s before it, a shot with no footage next to it (a template the page holds over it: the
drawer gives way, photofx_draw), a
length outside 2.5-12 s, a soft cut), because no type fits, the budget is spent, or a VARIETY rule says no: never the kind of the
nearest designed beat before or after it (a template, a card, a text and an inset are beats too) nor of the second nearest - both
only within NEAR_S4 (20 s) -, two opaque cards never side by side (a template with no footage under it is a card), the same kind not again within 30 s,
no kind more often than a fifth of the designed stills the target asks for. ROTATION (release 1.1, 2026-12-06): a text-free kind
already used gives way to another that fits about as well (its options lose ROT_FIT4 = 8 of their rank a pick of that kind), no
text-free kind on more than 40 % of the picks (at least 2) - another kind that fits takes one of them, else it stays (a repeated
look is better than a slideshow), unless leaving it plain opens no bare run past 12 s and keeps the target and generation 3's count:
then it is plain, reason "rotation" (REPAIR 1: never where two beats of one kind would close up, V1 / V2) -, and two frames,
prints, stacks or circles in a row lean to opposite sides where the style tilts them (REPAIR 2: with no tilt they stay flat and
alike, as two two-ups or spots always are), two frames in a row come in another way as the page draws them (a slide: the other
side; a drop: both from above, only a tilt can differ). A kind with the narrator's words and a kind the member asks for are
outside the rotation. LOOKS (release 1.1, 2026-12-06): the frame decides, the look dresses. After the bare-run pass, before the
cap among the picks, each frame this pass picked may wear one of the frame's own looks (DRESS4: a side panel - only with its
caption -, a toned photo - only on a picture with little colour of its own -, a photo on a soft copy of itself, the bed;
release 1.3: a photo in a drawn room, the room), copies of its frame option with the same words, offered at or just under its
fit. The shots, their number and their treated seconds stay as the passes left them: take4 never takes a look. The frames are
dressed in video order, the later ones held out, each by R1's rank: a bare frame keeps its plain look while the video holds no
other plain frame; once it holds one (decided before it in that order, a frame whose photo had no look, or a built part's - so
it may come later in the video), the frame takes the look that ranks above it, fits and stays under the cap. A captioned
frame's side panel ties its frame and wins the tie, so the first captioned frame wears it too (round 3). A look is a kind of
its own (_kin: frame-side, frame-tone, frame-bed, frame-room) for V1-V5, R1-R3, the log and the record; to the member's words
it is a frame: "never frame" turns the looks off too, "use
frame" keeps every frame plain. OWN CARDS (release 1.2, 2026-12-06): where the style's own templates show the framed card
and only they keep the frame out (LEND_KINDS4, _look's "lend"), the frame's own looks are offered and taken as picks of their
own and the card never - each passes every rule a first pick passes, and step D has no plain frame to dress there. The style's
own framed card stays the kind "frame": V3 keeps a look off the shot beside it (a member's own card by its wrapper's name too,
"lend_at"), and a look is not that card for V1, V2, V4 and V5. The member's or the style's never frame keeps them out; a bed's
words only where they read 4.5:1 over its soft copy, measured in the ink and on the ground the drawer uses for that pick (a
tint section's, the style's own stage's), and never under a stage's vignette (repair 1). A ROOM (release 1.3, 2026-12-07): a
fourth look, a photo in a drawn room (DRESS4's last entry, the bed's own gap, after the bed: a video's first wordless look stays
the bed, then R1 lets the two take turns). It is offered where the drawer lays it out: never with words, a face, a tall or a
small picture. E, after R2: in video order the bed and the room take turns - two picks exchange looks where every rule of a
first pick allows it; the numbers of beds and rooms stay, and never more of the two alike in a row than R1 left (its repair 1).
R3 turns a second room in a row to the other side, in a drop style too. TEXT: a pick with text never beside a shot that shows
words of its own; a see-through text has no exit, so it is refused where it would stay longer than 6 s, and two texts keep 8 s
with no text between them. The first and the last shot and a photo over 10.5 s take a see-through type only, one under 3 s a
text-free kind. A name goes only where generation 3's name rules pass (NAME_TITLE4 off: no title made of a name). THE BUDGET is a share of the still SECONDS that show
a designed beat (TARGET4 by the photos' part of the video, x the style's density and the member's amount; a share the style files
is kept as it is) - of the photos and of the stills that show a beat already: a still no treatment can sit on is not counted.
TWO PASSES: by priority up to that target (the first photo with a spoken number, name or caption leads), then every run of plain
stills past 12 s takes one treatment near its middle (not when the member says "fewer" or the style files its own share). The
record gets "gen": 4 and "plain": {shot id: why} for every still left plain. A plan an earlier generation picked stays frozen;
a video one of whose parts generation 3 built or picked (_built_before, _lend) is picked by generation 3, look and all: one
generation a video (REPAIR 2).

TEXT BEATS (2026-12-07, release 2.0). A pick may carry ONE new key, "beats": {"v": BEAT_V, "kind", "verb", "list", "out"} - 2 to
6 words the narrator says over the shot, each {"r": its role, "i": its index in the cleaned transcript, "w": the word as shown,
"t" / "e": its start / end in s from the shot's start}, and "out", when the text starts to leave (None: it ends with the cut).
Two kinds, one row each in BEAT_TABLE4 (photofx_draw.BEAT_TABLE draws them): a NUMERAL is a pick of type "chip" - the one
figure spoken_number chose, said with a unit WORD (number_beats); it counts onto its word, slides in a sliding style, or fades in
whole when it is hedged, not a plain 2-4 digit number or said in the first COUNT_LEAD4 s. A STAMP is a pick of type "title" - a
place the narrator names after a preposition, that linekinds reads as a place and the shot's brief names, with the date of the
same sentence (stamp_beats; English only, the language read from the video itself). An older build draws the numeral as the
plain chip and leaves a stamp's photo plain. Generation 4 only, and never with the member's "fewer" (BEATS4). The exit
(beat_out): the next sentence's start or 0.8 s after the sentence, whichever is first, the 0.2 s fade ending 0.5 s before the
cut - else the text ends with the cut, no later than 1.0 s after its sentence. beat_out4 (in the pass) ends it 0.5 s before a
cut into a shot that shows words, or refuses the pick. The text rules of a beat pick: never sooner than BEAT_AFTER4 after a cut
from a shot that shows words, two beat texts BEAT_GAP4 apart (from the end of one's exit to the next one's first word), at most
max(2, ceil(BEAT_RATE4 x minutes)) beat picks a video. _kin names a beat pick by its kind; _kins makes a numeral the chip and
the big number too, a stamp the title too, for V1 and V2. The chip and the big number stay offered beside the numeral at their
own score: a refused numeral leaves the shot its chip as before. The record, the reason codes and the say are unchanged.

FALLBACK: at pick time every option is drawn dry (photofx_draw.layout with the real picture's numbers) - one that refuses is
replaced by the next option, then PLAIN; at build time a failing draw is rolled back by hf_build and the photo plays plain.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import bisect, hashlib, json, math, os, re

TYPES = ("frame", "print", "twoup", "nametag", "bignum", "stack", "spot", "circle", "chip", "title", "namebar")
CARD = ("frame", "print", "twoup", "nametag", "stack", "circle")     # opaque full-frame stages (every other type is see-through)
GENERIC = ("frame", "print", "stack", "spot", "circle")              # the types that fit from the picture alone, no spoken trigger
FIT_MIN = 55                      # no option of a photo reaches this score: it stays plain
START_MIN = 12.0                  # s: nothing is treated before it
LEN_MIN, LEN_MAX = 3.0, 9.0       # s: a treated shot's length
REACH = 8.0                       # s: a template that started this long before (tplsync.REACH) may still hold an item over the shot
MIN_STILLS, MIN_CANDS = 10, 6     # the video gate: fewer photos / fewer candidates than this = no treatment at all
PER_MIN = 3.0                     # at most this many treated photos a minute of video (the budget's second limit)
GAP_SHOTS, GAP_S = 3, 8.0         # two treated photos: at least this index gap (two shots between) and this far apart
WIN_S, WIN_MAX = 60.0, 3          # at most WIN_MAX treated starts in any WIN_S window
HOOK_S = 60.0                     # brain.HOOK_S: at most one treated photo starts before it
TEXT_GAP = 20.0                   # s between two treatments that carry text
SEE = tuple(t for t in TYPES if t not in CARD)                       # the see-through types: the photo keeps its move under them
LIGHT = ("chip", "title", "namebar")                                 # the light ones (one small piece of type): they may come more often
STAGED = ("frame", "twoup", "stack", "circle")                       # the cards whose stage changes by section: dark / paper / tint
FIRST = ("twoup", "nametag", "namebar", "bignum", "chip", "title", "spot")   # what a line asks for: tried before the generic cards
SECTION_S, SECTION_MAX = 150.0, 8  # a section of the video (one stage): about this long, at most this many
LIGHT_GAP_SHOTS, LIGHT_GAP, SAME_GAP, BIG_GAP = 2, 12.0, 30.0, 60.0   # a light treatment: its index gap to any other; s between a
#                                   light text and any text / two of the same light type / two big numbers
WIN_ALL, LIGHT_START = 4, 20.0    # at most WIN_ALL treated starts in any WIN_S (WIN_MAX light, WIN_MAX others); no light one before this
BAR_FACE_MIN, BAR_FACE_BIG = 0.008, 0.07   # a name bar: its face is at least this share of the frame / from this share on the bar leads
CAP_LIMITS = {"frame": (5, 34), "print": (5, 30), "twoup": (3, 22), "circle": (5, 34), "title": (3, 16)}    # a caption's most words / characters
FACE_MIN = 0.02                   # a spot / a circle: the picture's one face is at least this share of the frame (a name tag's line)
FACE_SURE = 0.8                   # a face treatment's face is CONFIRMED: the tracker's better finder (YuNet) scores it this high ...
FACE_SHORT = 540                  # ... on the picture scaled to this short side (the still picker's box alone was a porthole, a winch
                                  # or a life ring on 11 of 17 real photos, 2026-12-03)
FACE_OTHER = 0.6                  # ... and it is the picture's only person: no second face it is as sure of, this share of the first
                                  # one's width or more (two people side by side: whose name, whose spotlight?)
GEN = 3                           # the chooser's generation (round one wrote none; 2 = round two; 3 = round three, 2026-12-04: a style's
#                                   own look in NEW "v" keys, the say of the member / the style / its theme, the denser fill): a video
#                                   whose picks an EARLIER generation made keeps them and their look (_lend lends a part's "gen" 2)
GEN4 = 4                          # generation 4, the image engine (2026-12-06, flags.imgengine()): the wide gates, the variety rules,
#                                   a target on treated still seconds, the plain reasons (record "plain"), the member's skin (v "skin")
LEN_MIN4, LEN_CARD4, LEN_MAX4 = 2.5, 10.5, 12.0   # (generation 4) s: a treated shot's length - under LEN_MIN a text-free kind only,
#                                   over LEN_CARD4 a see-through type only (an opaque card is one entrance and a long hold)
LIFT_LEN4 = 8.0                   # s: a photo longer than this - a text-free SEE-THROUGH kind under FIT_MIN is lifted to it (never a card:
#                                   a card that fits badly, standing still for 9 s, is the slideshow again - the review, 2026-12-06)
LONG4, LONG_FIT4 = 6.0, 8         # s / score: a photo longer than LONG4 leans to a timed see-through layer
TEXT_HOLD4 = 6.0                  # s: a see-through text has no exit - it stays from its word to the cut: at most this long on screen
HOOK_FIT4, HOOK_MAX4 = 20, 4      # the first photo with a spoken trigger: its priority; at most this many picks before HOOK_S
WIN_MAX4, SAME_S4 = 5, 30.0       # at most this many pick starts in any WIN_S; the same kind not again within SAME_S4 s
NEAR_S4 = 20.0                    # s: the designed beats V1 / V2 look at ("twice running") - this close to the shot, no further
NAME_TITLE4 = False               # a title made of a spoken name (a name line with no face, a place line's name): OFF in release 1
#                                   (the repair, 2026-12-06): a name goes only where generation 3's own name rules pass - one sure
#                                   face, its tag or its bar, or a caption the narrator speaks. A person's name over a ship is the
#                                   wrong name on a picture; the photo takes another kind or stays plain with its reason
TEXT_GAP4, LIGHT_SAME4, BIG_GAP4 = 8.0, 20.0, 40.0   # s with no text between two picks with text / two of the same light type / two big
#                                   numbers - from the cut that ends the earlier one's shot to the moment the later one shows
TYPE_SHARE4, TYPE_MIN4 = 0.20, 3  # a kind's cap: this share of the treated stills the target asks for, at least TYPE_MIN4
ROT_FIT4 = 8                      # (2026-12-06, release 1.1) the rotation: a text-free kind's option loses this much of its rank for
#                                   each pick of that kind the video has already - more than the sort's chance term (6 at most), less
#                                   than a frame's caption bonus (10): a used look gives way to another one that fits about as well
ROT_MIN4, ROT_SHARE4 = 2, 0.40    # (release 1.1) a text-free kind's cap AMONG THE PICKS: max(ROT_MIN4, floor(ROT_SHARE4 x picks)).
#                                   V5 counts every still the target asks for - with six picks it never bound, and four frames of six
#                                   read as a template on the owner's test video
RUN_SOFT4, RUN_HARD4 = 12.0, 18.0 # s: a run of plain stills past RUN_SOFT4 is filled; one left past RUN_HARD4 is a WARNING
TARGET4 = {"clip": 0.78, "mixed": 0.65, "photo": 0.55}            # the share of the still seconds that show a designed beat, by mode
MODE_CLIP4, MODE_PHOTO4 = 0.20, 0.60                              # still seconds / picture seconds: under = clip-led, over = photo-led
CEIL_ADD4, TARGET_MAX4, FLOOR4 = 0.07, 0.90, 0.30                 # the budget pass's ceiling over the target / the target's bounds
BEAT_V = 1                        # (2026-12-07, release 2.0) TEXT BEATS: the version of a pick's "beats" (= photofx_draw.BEAT_V)
BEAT_MIN4, BEAT_MAX4 = 2, 6       # (release 2.0) a beat list's least and most words: one word is a chip or a title, seven a sentence
BEAT_FIT4 = 4                     # (release 2.0) a numeral's score over the chip's or the big number's it stands in for: it leads
#                                   them on its photo, and they stay offered at their own score (its fallback)
STAMP_FIT4 = (60, 10, 2)          # (release 2.0) a stamp's score: the title's 60, its +10 on a sharp wide photo, +2 a beat (a place
#                                   with its date leads a place alone)
BEAT_TAIL4 = 0.80                 # (release 2.0) s: a text stays this long after its sentence's last word; with the 0.20 s exit it
#                                   is gone 1.0 s after the sentence (the study's limit)
BEAT_CUT4 = 0.50                  # (release 2.0) s: an exit must END this long before the cut, else the text ends with the cut;
#                                   also the clear time before a cut into a shot that shows words
BEAT_READ4 = 0.80                 # (release 2.0) s: the least time between the last beat's arrival and the exit (the judges'
#                                   "under 0.8 s: refuse")
BEAT_AFTER4 = 1.00                # (release 2.0) s: after a cut FROM a shot that shows words, the first beat comes no sooner
BEAT_GAP4 = 3.0                   # (release 2.0) s: from the end of one beat text to the first beat of the next beat text
BEAT_RATE4 = 1.5                  # (release 2.0) the most beat picks a minute of video, never fewer than 2 allowed: the top of the
#                                   band study 2 gives a device that bunches (0.6-1.5 a minute)
COUNT_LEAD4 = 1.15                # (release 2.0) s: a count needs its number this long after the cut (1.00 s of count + 0.15 s)
HEDGES4 = frozenset("about around roughly nearly almost over under approximately some".split())   # (release 2.0) a number
#                                   after one of these is never counted (a count claims an exact value); the hedge is not shown
STAMP_CHARS4 = (30, 20)           # (release 2.0) the most characters of a stamp's place and of its date as shown (spaces and
#                                   commas counted) - photofx_draw.STAMP_CHARS holds the same two
STAMP_WORDS4 = (5, 3)             # (release 2.0) the most words of a stamp's place and of its date
MONTHS4 = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november",
           "december")                                       # (release 2.0) a stamp's date starts with one (or is a year)
STOPS4 = ".!?"                    # (release 2.0) a word whose text - closing quotes and brackets removed - ends with one of these
#                                   ends its sentence (_SENT holds the comma too: it cannot be used)
KINDS = TYPES + ("prints",)       # what a say names (v4): the eleven types + "prints" (a two-up of two prints)
AMOUNTS = ("more", "fewer", "none")                                  # the member's "amount" for THIS video (the plan's record)
AMOUNT_K = {"more": 1.25, "fewer": 0.6}                              # ... its factor on the style's density q ("none": no treatment)
SHARE_REF = 0.62                  # a style's filed "share" -> q = share / this (the references' median share of treated stills)
FILL_Q = 0.75                     # from this q on (and not "fewer"): the FILL - the picture rule and the relaxed PLAIN rules R5a / R8
LEN_FILL = 2.5                    # s: with the fill a text-free treatment may take a shot from this long (R8; 9 s stays the ceiling)
USE_FIT, LEAD_FIT = 8, 6          # score bonuses (after FIT_MIN): a kind the member's words ask for / a kind the style leads with
TFREE = ("frame", "print", "twoup", "stack", "spot", "circle")      # the kinds a pick can show with no text (all R5a / R8 free)
DRESS_IDS4 = ("side", "tone", "bed", "room")   # (2026-12-06, release 1.1) the frame's own looks a pick's v["dress"] may name
#                                   (= photofx_draw.DRESS): the names _kin, _dressed, TFREE4 and the log read. (2026-12-07, release
#                                   1.3) "room": a photo in a drawn room, its kind "frame-room" - added here and to the drawer's
#                                   DRESS together
DRESS4 = (("side", 0), ("tone", 4), ("bed", 6), ("room", 6))   # (release 1.1) the looks options() OFFERS, with each one's fit
#                                   gap under its frame: a bare frame stays the first choice of a video with no frame yet; (round 3)
#                                   a captioned frame's side panel has no gap - it ties its frame there and D lets it win the tie
#                                   (the one look that sets the narrator's words beside the photo); a toned photo (grey pictures
#                                   only) ranks over the bed. The cases of release 1.1's own rotation set this to () to switch the
#                                   offer off. (2026-12-07, release 1.3) the room has the bed's own gap and stands AFTER it: most
#                                   looks sit at the floor (FIT_MIN), where this order breaks the tie - a video's first wordless look
#                                   stays the bed, and once a bed stands R1 takes ROT_FIT4 off the bed's rank, so the room comes
#                                   first. A smaller gap would put an unproven look in front of the proven one
LEND_KINDS4 = ("frame",)          # (2026-12-06, release 1.2) a kind the style's own templates show - never added - whose own looks
#                                   (DRESS4) are offered in its place: a side panel, a toned photo, a photo on its own bed and
#                                   (2026-12-07, release 1.3) a photo in a drawn room are not the framed card those templates show.
#                                   The member's or the style's own "never" still keeps them out (_look). () = release 1.1 exactly
#                                   (the cases' switch)
TFREE4 = TFREE + tuple("frame-" + d_ for d_ in DRESS_IDS4)   # (release 1.1) the text-free kinds the cap among the picks reads (R2):
#                                   a look is a kind of its own there (release 1.3: "frame-room" too)
PAIR4 = ("frame-bed", "frame-room")   # (2026-12-07, release 1.3) the two looks a plain colour photo with no words can wear: step E
#                                   exchanges them so they take turns in video order. The first of the two leads at a tie
TURN = {"none": 0.0, "loose": 1.6}                                   # a style's tilt -> a pick's "v": {"turn"} (small: no key, as shipped)
DEVICE_KINDS = {"track_spot": ("spot",), "track_ring": ("spot", "nametag", "namebar"), "track_bracket": ("spot",),
                "paper_card": ("frame", "print", "prints")}          # the kinds a kit device of a style shows (theme.py KIT, its "device")
FN_KINDS = {"polaroid": ("print", "prints"), "item_card": ("print", "prints"), "ft_polaroids": ("print", "prints"),
            "hd_paper": ("print", "frame"), "cl_panel": ("frame",), "cl_tilt": ("frame",), "spec_card": ("frame",), "ft_inset": ("frame",),
            "hd_frame": ("frame", "stack"), "photo_pair": ("stack", "twoup"), "grid_board": ("stack", "twoup"),
            "split_compare": ("twoup",), "twin_panel": ("twoup",), "split_pair": ("twoup",), "cl_pair": ("twoup",), "hd_circle": ("spot",),
            "subject_tag": ("nametag", "namebar"), "id_tag": ("nametag", "namebar"), "name_lower": ("nametag", "namebar"),
            "ft_bignum": ("bignum", "chip"), "big_percent": ("bignum", "chip"), "count_roll": ("bignum", "chip"),
            "price_pop": ("bignum", "chip"), "price_type": ("bignum", "chip"), "ft_stat": ("bignum", "chip"),
            "glass_stat": ("bignum", "chip"), "evidence_panel": ("frame",), "film_card": ("frame",), "product_card": ("frame",),
            "paper_slides": ("frame",), "split_grid": ("stack", "twoup"), "split_panel": ("twoup",)}
#                                   (the kinds a template shows, by its name: the key itself or a name ending "_" + the key)
CHARACTER = {     # a built-in theme's character (v4): q its density (4.5 s / the middle of its catalogue style's shot length, 0.75-1.25),
    #               lead the kinds it leads with, never the kinds its OWN templates show (FN_KINDS over the names studio/motion.py
    #               imports from its module: never added), its shape, tilt and entrance words and its stage (own: its own stage rule)
    "hookdoc": {"q": 1.125, "lead": ("circle",), "never": ("frame", "print", "stack", "spot"), "corner": "soft",
                "border": "paper", "shadow": "soft", "tilt": "small", "way": "drop", "pace": "even", "ease": "smooth", "stage": "own"},
    "consumer": {"q": 1.25, "lead": ("title",), "never": ("frame", "bignum", "chip"), "corner": "round", "border": "none",
                 "shadow": "soft", "tilt": "none", "way": "slide", "pace": "even", "ease": "smooth", "stage": "ours"},
    "insolite": {"q": 1.25, "lead": (), "never": ("frame", "print", "twoup", "stack", "prints"), "corner": "round", "border": "paper",
                 "shadow": "soft", "tilt": "small", "way": "drop", "pace": "brisk", "ease": "smooth", "stage": "own"},
    "discovery": {"q": 1.125, "lead": ("title",), "never": ("frame", "twoup", "nametag", "bignum", "chip", "namebar"),
                  "corner": "square", "border": "paper", "shadow": "flat", "tilt": "none", "way": "slide", "pace": "brisk",
                  "ease": "smooth", "stage": "ours"},
    "deepdive": {"q": 0.75, "lead": ("frame", "print"), "never": ("twoup", "bignum", "stack", "chip"), "corner": "soft",
                 "border": "hairline", "shadow": "soft", "tilt": "none", "way": "slide", "pace": "even", "ease": "smooth", "stage": "own"},
    "carinvest": {"q": 1.125, "lead": ("frame", "print"), "never": ("twoup", "bignum", "stack", "chip"), "corner": "soft",
                  "border": "paper", "shadow": "soft", "tilt": "small", "way": "slide", "pace": "even", "ease": "smooth", "stage": "ours"},
    "flighttest": {"q": 0.818, "lead": ("stack",), "never": ("frame", "print", "bignum", "chip", "prints"), "corner": "soft",
                   "border": "paper", "shadow": "soft", "tilt": "loose", "way": "drop", "pace": "even", "ease": "smooth", "stage": "ours"},
    "comiclore": {"q": 0.75, "lead": ("print", "stack"), "never": ("frame", "twoup"), "corner": "square", "border": "accent",
                  "shadow": "soft", "tilt": "loose", "way": "drop", "pace": "even", "ease": "smooth", "stage": "own"},
    "movie": {"q": 1.0, "lead": ("title",), "never": ("frame", "twoup"), "corner": "square", "border": "none", "shadow": "soft",
              "tilt": "none", "way": "slide", "pace": "brisk", "ease": "smooth", "stage": "ours"}}
CHARACTER["flightred"] = CHARACTER["flighttest"]                     # (Naval Power: the Flight Test devices with a red accent)
_EXT = (".jpg", ".jpeg", ".png", ".webp")
_NOCAP = re.compile("footage|b-?roll|stock|videos?|clips?|4k|hd|cinematic|establishing|time-?lapse|slow motion|drone|aerial|"
                    "close-?up|wide shot", re.I)                        # a search phrase, not a caption
_TRAIL = re.compile(r"\s+(?:photo|photograph|picture|image|portrait|shot)\s*$", re.I)
_TOK = re.compile(r"\d+(?:[.,]\d+)*|[^\W\d_]+")
_DIGIT = re.compile(r"\d")
_YEAR = re.compile(r"^(?:19|20)\d\d$")
_CUR = "$" + chr(0x20AC) + chr(0xA3)                                    # a leading dollar / euro / pound sign stays on a number
_NUM = re.compile("^[" + _CUR + r"]?\d[\d,.]*%?[kKmMbB]?$")
_EDGE = '.,;:!?"()[]{}' + "'" + "".join(chr(c) for c in (0x201C, 0x201D, 0x2018, 0x2019, 0x2026))   # a word's edge punctuation
_SENT = ".,;:!?"
UNITS = frozenset("""percent million billion thousand feet foot meters metres miles knots tons tonnes years days hours dollars
euros gallons liters litres horsepower mph kg km""".split())
_STOP = frozenset("""the and for with from that this these those into over under than then just only also more most very what
when where which who whom whose why how all any each every some such their there here they them his her its our your you are
was were been being has have had not but out off one two new old about after before between during through while will would
can could should""".split())


class _Words(list):
    """a transcript already cleaned by _clean (the chooser cleans the whole one once)"""


def _f(v, d=0.0):
    try:
        return float(v) if not isinstance(v, bool) and v is not None else d
    except (TypeError, ValueError):
        return d


def _clean(words):
    """words.json's words -> [{"w", "s", "e"}] with numbers for s / e (an entry without a start is left out)"""
    if isinstance(words, _Words):
        return words
    out = _Words()
    for w in words or []:
        if not isinstance(w, dict) or isinstance(w.get("s"), bool) or not isinstance(w.get("s"), (int, float)):
            continue
        s = float(w["s"])
        out.append({"w": str(w.get("w") or ""), "s": s, "e": _f(w.get("e"), s)})
    return out


def _toks(text):
    """a text's tokens, casefolded: words of letters, numbers whole ("11.2", "1,200" -> "1200")"""
    return [t.replace(",", "") if t[0].isdigit() else t for t in _TOK.findall(str(text or "").casefold())]


def _content(toks):
    return [t for t in toks if not t[0].isdigit() and len(t) >= 3 and t not in _STOP]


def _beat(s):
    """the shot's EXPLICIT beat (the planner's / the Balance's tag), "" when it has none"""
    return str((s or {}).get("beat") or "").strip().lower()


def _seed(slug):
    return hashlib.sha256(("phx1|" + str(slug)).encode("utf-8")).hexdigest()[:16]


def _idkey(v):
    return (0, v, "") if isinstance(v, (int, float)) and not isinstance(v, bool) else (1, 0, str(v))


# ------------------------------------------------------------------ the switch + the plan record
def on():
    """photo treatments are on (flags.photofx(): RONA_PHOTOFX, default ON)"""
    from studio import flags
    return flags.photofx()


def engine():
    """the image engine (flags.imgengine(): RONA_IMGENGINE) - generation 4 of the chooser and its skin"""
    from studio import flags
    return flags.imgengine()


def gen_now():
    """the chooser's generation on this PC: GEN4 with the image engine on, else GEN"""
    return GEN4 if engine() else GEN


def record(slug, plan):
    """the plan record plan_gemini.finish writes for a NEW style plan -> {"v": 1, "seed", "profile"} or None (no key is written:
    the switch is off, or the plan is not a plain style plan - no motion / theme / clean cuts, a commentary, a GTA style or game
    tags, icons, word captions, the old still cycle, or the style's own "photofx": false). A style's own list "never" is kept."""
    if not on() or not isinstance(plan, dict):
        return None
    if not plan.get("motion") or not plan.get("theme") or plan.get("cuts_only") is not True:
        return None
    if plan.get("photofx") is False or plan.get("commentary") or plan.get("icons") or plan.get("word_captions"):
        return None
    if str(plan.get("still_moves") or "doc_calm").lower() not in ("doc_calm", "auto"):
        return None
    from studio import gtakit, styles
    if plan.get("style") in styles.GTA_STYLES or gtakit.tags_cfg(plan) is not None:
        return None
    try:
        from studio import scenes
        lite = bool(scenes._lite())
    except Exception:                                  # noqa: BLE001 - cannot tell: the light one
        lite = True
    rec = {"v": 1, "seed": _seed(slug), "profile": "lite" if lite else "full"}
    own = plan.get("photofx")
    if isinstance(own, dict) and isinstance(own.get("never"), list):
        rec["never"] = [str(t) for t in own["never"]]
    if isinstance(own, dict) and set(map(str, own)) - {"never"}:   # (v4: a style's photo notes have a plan key of their own)
        print(f"[photofx] WARNING the style's \"photofx\" takes false or {{\"never\": [...]}} - "
              f"{', '.join(sorted(set(map(str, own)) - {'never'}))} left out: a style's photo notes go in its plan key \"photo_fx\"")
    return rec


def _lend(shots, reg, root, fixed, seen=None):
    """a video made on the assembly line (projects/<slug>/assembly/state.json) keeps its picks in its PARTS' plan.json only: it
    slices before the fetch, so the project's plan.json has none (render_parts never writes it). The picks an EARLIER generation
    made (a part record without "gen", or an older one) come back from the parts' plan.json onto the same shots - only where the
    part's shot and its picture are this shot's (apart from its start, move and treatment), never onto a fixed shot or one that
    has a treatment -> how many came back. Never for another video: its plan.json holds its picks, and one whose picks were
    deleted there is picked again by this chooser (the make-video skill's way to have an older video picked anew - with the
    image engine on, by generation 3 again when generation 3 built it: assign, REPAIR 2, 2026-12-06). seen (a dict, generation 4):
    "early" - a part an earlier generation picked, "both" - and a part of this generation's beside it. Generation 4 lends a
    generation-3 part's picks only when "both" (REPAIR 3, 2026-12-06): alone they are main's video, picked by generation 3"""
    from studio import stillmotion as SM
    main = os.path.normpath(SM._main_root(str(root or "")))
    parent, base = os.path.dirname(main), os.path.basename(main)
    by = {s.get("id"): s for s in shots if s.get("id") not in fixed and s.get("photofx") is None}
    if not base or not by or not os.path.isfile(os.path.join(main, "assembly", "state.json")):
        return 0
    try:
        names = sorted((n for n in os.listdir(parent or ".") if re.fullmatch(re.escape(base) + r"_p\d+", n)),
                       key=lambda n: int(n.rsplit("_p", 1)[1]))
    except OSError:
        return 0
    strip = lambda d: {k: v for k, v in d.items() if k not in ("start", "movement", "photofx", "drain")}   # (2026-12-07, the grey
    #                                                                       drain: its key is studio/drain.py's, not this chooser's)
    G = gen_now()                                          # (2026-12-06: this PC's generation - 4 with the image engine)
    parts = []                                             # every part that carries the record: (its plan, its sources, its "gen")
    for name in names:
        try:
            with open(os.path.join(parent, name, "plan.json"), encoding="utf-8") as f:
                pp = json.load(f)
            with open(os.path.join(parent, name, "sources.json"), encoding="utf-8") as f:
                preg = json.load(f)
        except (OSError, ValueError):
            continue
        prec = pp.get("photofx") if isinstance(pp, dict) else None
        g = prec.get("gen") if isinstance(prec, dict) else None
        if not isinstance(prec, dict) or prec.get("v") != 1 or isinstance(prec.get("v"), bool) or not isinstance(preg, dict):
            continue
        parts.append((pp, preg, g if isinstance(g, int) and not isinstance(g, bool) else None))
    mixed = False                                          # (2026-12-06, generation 4 only) TWO generations picked this video's
    if G >= GEN4:                                          # parts - the switch was turned off, a part built again, the switch came
        for pp, _preg, g in parts:                         # back: then EVERY part's picks come back, this generation's too. They
            if g is not None and g < G:                    # are the video as it was rendered; lending the older parts alone froze
                mixed = True                               # it WITHOUT the treatments of the others (a part of an earlier
            elif g is None and any(isinstance(ps, dict) and picked(ps.get("photofx")) for ps in pp.get("shots") or []):
                mixed = True                               # generation: its "gen" is lower, or it has none and holds picks)
    both = mixed and any(g is not None and g >= G for _pp, _pr, g in parts)
    if isinstance(seen, dict):                             # (REPAIR 2, 2026-12-06) what the parts showed assign: a part an earlier
        seen["early"] = mixed                              #  generation picked ("early": the video is that generation's), and one of
        seen["both"] = both                                #  this generation's beside it ("both": frozen)
    n = 0
    for pp, preg, g in parts:
        if not both and g is not None and g >= (GEN if mixed else G):
            continue                                       # (REPAIR 3, 2026-12-06) an earlier generation's video alone: main's rule -
        #                                                    its generation-3 parts lend nothing, so assign runs the pass as
        #                                                    generation 3 (seen["early"]); lending them froze the video's later parts
        for ps in pp.get("shots") or []:
            s = by.get(ps.get("id")) if isinstance(ps, dict) else None
            if (s is None or not picked(ps.get("photofx")) or strip(ps) != strip(s)
                    or preg.get(str(s.get("id"))) != (reg or {}).get(str(s.get("id")))):
                continue
            s["photofx"] = json.loads(json.dumps(ps["photofx"]))
            del by[s.get("id")]
            n += 1
    return n


def picked(p):
    """a pick the chooser wrote (it carries "by"): picked again on every pass; a pick without it is the plan's own, kept"""
    return isinstance(p, dict) and "by" in p


def _still(s, r):
    """a shot a treatment may sit on: a photo shot (never a screenshot) drawn full frame from its own picture file - not a web
    page, a flagged portrait, an AI picture or a HUD shot"""
    from studio import stillmotion as SM
    r = r if isinstance(r, dict) else {}
    return bool(s.get("kind") == "image" and SM.full_still(s, r) and str(r.get("file") or "").lower().endswith(_EXT)
                and r.get("platform") != "web" and not r.get("portrait") and not r.get("ai") and not s.get("hud"))


# ------------------------------------------------------------------ the text: never invented, never cut
def _within(words, lo, hi):
    return [w for w in _clean(words) if lo <= w["s"] < hi]


def caption(shot, words, start, end, plan, max_words, max_chars, min_words=2):
    """the shot's caption, or None: its must_show as the planner wrote it (plan "ms_marked", no "ms_search" / "ms_parent" copy),
    one trailing "photo" / "picture" ... word removed, min_words..max_words words and at most max_chars characters, no "<", no search
    word (_NOCAP), at least 60 % of its content words spoken within 0.5 s of the shot and every number in it spoken. Never cut."""
    if not isinstance(shot, dict) or (plan or {}).get("ms_marked") is not True:
        return None
    if shot.get("ms_search") or shot.get("ms_parent") or not isinstance(shot.get("must_show"), str):
        return None
    text = shot["must_show"].strip()
    tail = _TRAIL.search(text)
    if tail and not any(tail.group().strip().casefold() in _toks(w["w"]) for w in _within(words, start - 0.5, end + 0.5)):
        text = text[:tail.start()]                     # (a media label the narrator does not say; a spoken last word stays)
    text = text.rstrip(" ,;:-")
    n = len(text.split())
    if n < int(min_words) or n > int(max_words) or len(text) > int(max_chars) or "<" in text or any(ord(c) < 32 for c in text):
        return None
    if _NOCAP.search(text):
        return None
    toks = _toks(text)
    content, digits = _content(toks), [t for t in toks if t[0].isdigit()]
    if not content and not digits:
        return None                                    # (nothing in it the narrator could be checked against)
    said = set()
    for w in _within(words, start - 0.5, end + 0.5):
        said.update(_toks(w["w"]))
    if any(d not in said for d in digits):
        return None
    if content and 10 * sum(1 for c in content if c in said) < 6 * len(content):
        return None
    return text


def _runs(words):
    """the names the narrator says, whole (subjectpool.name_runs), [] when they cannot be read"""
    try:
        from studio import subjectpool as SP
        return SP.name_runs(_clean(words))
    except Exception:                                  # noqa: BLE001 - no names: no name tag, never a stop
        return []


def _name(shot, runs, start, end):
    hay = [str(shot.get("must_show") or "")]
    qs = shot.get("queries")
    if isinstance(qs, (list, tuple)) and qs:
        hay.append(str(qs[0] or ""))
    hay = [h.casefold() for h in hay if h.strip()]
    hits = []
    for r in runs:
        nm = str(r.get("name") or "")
        if not (start <= _f(r.get("s"), -1.0) < end) or not nm or not 1 <= len(r.get("words") or []) <= 4 or len(nm) > 26:
            continue
        if any(nm.casefold() in h for h in hay):
            hits.append((nm, round(_f(r.get("s")) - start, 2)))
    return hits[0] if len({x[0].casefold() for x in hits}) == 1 else None     # (two different names over one face: no tag)


def spoken_name(shot, words, start, end):
    """(name, at) or None: the first name the narrator starts saying over the shot (1-4 words, at most 26 characters) that the
    shot's must_show or first search also names; at = its first word's start, seconds from the shot's start"""
    return _name(shot, _runs(words), start, end)


def _number(words, start, end):
    """spoken_number + whether the number has a MEASURE: a unit word, a leading currency sign or a trailing % / K / M / B"""
    n = spoken_number(words, start, end)
    return n and n + (bool(n[1]) or n[0][0] in _CUR or n[0][-1] in "%kKmMbB",)


# ------------------------------------------------------------------ (2026-12-07, release 2.0) text beats: what the narrator says
_PLACE4 = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")      # a place word: letters, a hyphen or an apostrophe inside
_DAY4 = re.compile(r"\d{1,2}(?:st|nd|rd|th)?")
_COUNT4 = re.compile(r"\d{2,4}|\d,\d{3}")                        # a number a count may run up to: 2-4 digits, or one with its comma


def _core4(w):
    """(release 2.0) a word as a beat shows it: its edge punctuation (_EDGE) removed"""
    return str(w or "").strip().strip(_EDGE)


def _closed4(w):
    """(release 2.0) a word's text with its closing quotes and brackets removed (what ends a sentence or holds a comma)"""
    return str(w or "").strip().rstrip('"' + "')]}" + chr(0x201D) + chr(0x2019))


def _ends4(w):
    """(release 2.0) the word ends its sentence (STOPS4). An abbreviation's full stop ends one early: the text leaves early,
    never late (plan risk 5)"""
    t = _closed4(w)
    return bool(t) and t[-1] in STOPS4


def _comma4(w):
    return _closed4(w)[-1:] == ","


def _cap4(w):
    """(release 2.0) a word that may start or go on a place: letters only (a hyphen or an apostrophe inside), two or more, the
    first one upper case"""
    c = _core4(w)
    return bool(_PLACE4.fullmatch(c)) and sum(1 for ch in c if ch.isalpha()) >= 2 and c[0].isupper()


def _beat4(role, ws, k, start, w):
    """(release 2.0) one beat: transcript word k as role, shown as w - its start and end from the shot's start (a word with no end
    of its own: 0.30 s)"""
    x = ws[k]
    t = round(x["s"] - start, 2)
    return {"r": role, "i": k, "w": w, "t": t, "e": round(x["e"] - start, 2) if x["e"] > x["s"] else round(t + 0.30, 2)}


def number_beats(words, start, end):
    """(2026-12-07, release 2.0) a NUMERAL's two beats, or None: the one figure spoken_number chose over the shot (its limits:
    one figure, no bare year, at most 9 characters, 0.3 s after the start and 1.6 s before the end) when its unit WORD (UNITS)
    is said right after it - within 1.0 s and before the cut -> {"list": [the number's beat, the unit's beat], "hedged": a hedge
    word (HEDGES4) said right before the number}. A percent or a money figure with no unit word stays the chip's or the big
    number's. words: the WHOLE transcript (the check's M1: a beat's "i" is its index in the cleaned transcript)"""
    ws = _clean(words)
    n = _number(ws, start, end)
    if not n or not n[3] or not n[1]:
        return None
    ks = [k for k, x in enumerate(ws) if start <= x["s"] < end and _DIGIT.search(x["w"]) and round(x["s"] - start, 2) == n[2]]
    if len(ks) != 1 or ks[0] + 1 >= len(ws):
        return None
    k = ks[0]
    if ws[k + 1]["s"] >= end or ws[k + 1]["s"] - ws[k]["s"] > 1.0:
        return None                                    # (the unit said after the cut, or apart from its number)
    hedged = k > 0 and _core4(ws[k - 1]["w"]).lower() in HEDGES4
    return {"list": [_beat4("num", ws, k, start, n[0]), _beat4("unit", ws, k + 1, start, n[1])], "hedged": hedged}


def _phrase4(cores, hay):
    """(release 2.0; repair 1) the run's words stand in the shot's brief (its must_show or its first query) as ONE phrase, in
    their order - casefolded, any mark between words read as a space, whole words only. Before the repair the brief had to
    name only the run's first and last word, so a run of a place and a name ("Norway Captain Berg", invented) passed on a brief
    that names both apart ("Captain Berg in Norway")"""
    want = " " + " ".join(re.findall(r"[^\W_]+", " ".join(cores).casefold())) + " "
    return want.strip() != "" and any(want in " " + " ".join(re.findall(r"[^\W_]+", h.casefold())) + " " for h in hay)


def _place4(ws, sent, hay, lang, LK):
    """(release 2.0) the PLACE of one sentence (plan 4.4.2, the addendum's S5 and S6) -> its word indexes, or None. The earliest
    start wins: a capitalised word right after a town preposition (LK.TOWN_BEFORE) or after "<a word of LK._OF_PLACE> of" - that
    word may lie before the cut, the place may not (sent holds the shot's own words only). The run goes on over the capitalised
    words that follow (one comma inside it at most: a town, then its region; never across a sentence end), STAMP_WORDS4[0] at
    most. It must read as a place to linekinds (the phrase from its preposition - in the "of" case from the word before "of")
    and the brief must name it as one phrase (_phrase4); a run that fails those two is tried again without its last word, down
    to one word. (repair 1) A run that crossed its comma keeps the words after it only when they read as a place on their own
    (a town, then its region or country); else it ends at the comma - the words after a comma can be the sentence's subject.
    As shown it holds at most STAMP_CHARS4[0] characters."""
    inside = set(sent)
    for p in sent:
        if p == 0 or not _cap4(ws[p]["w"]) or _ends4(ws[p - 1]["w"]):
            continue
        pre = _core4(ws[p - 1]["w"]).lower()
        if pre in LK.TOWN_BEFORE:
            frm = p - 1
        elif pre == "of" and p >= 2 and _core4(ws[p - 2]["w"]).lower() in LK._OF_PLACE:
            frm = p - 2                                # (the check's S5: "the Port of X" read from "Port")
        else:
            continue
        run, commas = [p], 0
        while len(run) < STAMP_WORDS4[0]:
            last = run[-1]
            if last + 1 not in inside or _ends4(ws[last]["w"]) or not _cap4(ws[last + 1]["w"]):
                break
            if _comma4(ws[last]["w"]):
                if commas:
                    break
                commas += 1
            run.append(last + 1)
        cut = next((n for n, j in enumerate(run[:-1]) if _comma4(ws[j]["w"])), None)
        if cut is not None and "places" not in LK.kinds(" ".join(ws[j]["w"] for j in run[cut + 1:]), lang):
            run = run[:cut + 1]                        # (repair 1) after the comma, not a place of its own: the run ends there
        for k in range(len(run), 0, -1):
            sub = run[:k]
            phrase = " ".join(ws[j]["w"] for j in range(frm, sub[-1] + 1))
            if "places" not in LK.kinds(phrase, lang):
                continue
            if not _phrase4([_core4(ws[j]["w"]) for j in sub], hay):
                continue
            if len(" ".join(_core4(ws[j]["w"]) for j in sub)) > STAMP_CHARS4[0]:
                break                                  # (too long to show whole: no place at this start - never cut)
            return sub
    return None


def _date4(ws, sent, taken, lang, LK):
    """(release 2.0) the DATE of the place's own sentence (plan 4.4.3) -> its word indexes, or None. The earliest start wins, and
    for one start the rule order: a month and a day (and the year after them); a month and a year; a year right after "in", "by",
    "since" ... (linekinds' own list, LK._YEAR_BEFORE - a private name there, read by that name). It must read as a date to
    linekinds (with the word before it) and hold at most STAMP_CHARS4[1] characters as shown"""
    inside = set(sent)
    for k in sent:
        c = _core4(ws[k]["w"]).lower()
        cand = []
        if c in MONTHS4 and k + 1 in inside and not _ends4(ws[k]["w"]):
            d = _core4(ws[k + 1]["w"])
            if _DAY4.fullmatch(d):
                cand.append([k, k + 1])
                if k + 2 in inside and not _ends4(ws[k + 1]["w"]) and _YEAR.match(_core4(ws[k + 2]["w"])):
                    cand[-1].append(k + 2)
            elif _YEAR.match(d):
                cand.append([k, k + 1])
        if _YEAR.match(_core4(ws[k]["w"])) and k > 0 and not _ends4(ws[k - 1]["w"]) and (
                _core4(ws[k - 1]["w"]).lower() in LK._YEAR_BEFORE):
            cand.append([k])
        for run in cand:
            if taken & set(run) or len(run) > STAMP_WORDS4[1]:
                continue
            text = " ".join(ws[j]["w"] for j in ([k - 1] if k > 0 else []) + run)
            if "dates" not in LK.kinds(text, lang):
                continue
            if len(" ".join(_core4(ws[j]["w"]) for j in run)) > STAMP_CHARS4[1]:
                continue
            return run
    return None


def stamp_beats(shot, words, start, end, lang=None):
    """(2026-12-07, release 2.0) a STAMP's beats, or None (plan 4.4): the where - and the when, if the same sentence says it -
    of the shot's first sentence that names a place (_place4, _date4); a later sentence is never read, a date alone is never a
    stamp. English only in this slice (linekinds' own test). The beats in spoken order, role "date" or "place", each word as
    shown: its core, a comma kept where the next beat has the same role. 2 to 6 beats; the first said 0.10 s after the cut or
    later, the last 1.6 s before the end or sooner (the chip's own rule) -> {"list": [...]}. words: the WHOLE transcript"""
    if not (lang is None or str(lang).strip().lower().startswith("en")):
        return None
    from studio import linekinds as LK
    ws = _clean(words)
    idx = [k for k, x in enumerate(ws) if start <= x["s"] < end]
    sents, cur = [], []
    for k in idx:
        cur.append(k)
        if _ends4(ws[k]["w"]):
            sents.append(cur)
            cur = []
    if cur:
        sents.append(cur)
    hay = [str(shot.get("must_show") or "")]           # (the haystack _name reads: must_show, then the first query)
    qs = shot.get("queries")
    if isinstance(qs, (list, tuple)) and qs:
        hay.append(str(qs[0] or ""))
    hay = [h.casefold() for h in hay if h.strip()]
    for sent in sents:
        place = _place4(ws, sent, hay, lang, LK)
        if place is None:
            continue
        date = _date4(ws, sent, set(place), lang, LK) or []
        role = {j: "place" for j in place}
        role.update({j: "date" for j in date})
        order = sorted(role)
        lst = []
        for x, j in enumerate(order):
            keep = x + 1 < len(order) and role[order[x + 1]] == role[j] and _comma4(ws[j]["w"])
            lst.append(_beat4(role[j], ws, j, start, _core4(ws[j]["w"]) + ("," if keep else "")))
        if not BEAT_MIN4 <= len(lst) <= BEAT_MAX4:
            return None
        if lst[0]["t"] < 0.10 or lst[-1]["t"] > end - start - 1.6:
            return None
        return {"list": lst}
    return None


def _stop4(x):
    return x["e"] if x["e"] > x["s"] else x["s"] + 0.30


def beat_out(words, last_i, ln, start):
    """(2026-12-07, release 2.0) when a beat text starts to leave (plan 4.6), from the words alone -> out (s from the shot's
    start) or None: it ends with the cut. E = the end of the sentence that holds the last beat (word last_i; within 40 words,
    else that word's own end), N = the next sentence's first word: the exit starts at min(N, E + BEAT_TAIL4) when its 0.20 s
    then end BEAT_CUT4 before the cut; else the cut takes the text when it comes no later than 1.0 s after the sentence; else
    the exit ends inside the last half second. words: the WHOLE transcript"""
    from studio import photofx_draw as PD
    ws = _clean(words)
    E, N = None, float("inf")
    for k in range(last_i, min(len(ws), last_i + 40)):
        if _ends4(ws[k]["w"]):
            E = _stop4(ws[k]) - start
            if k + 1 < len(ws):
                N = ws[k + 1]["s"] - start
            break
    if E is None:
        E = _stop4(ws[last_i]) - start
    cand = min(N, E + BEAT_TAIL4)
    if cand + PD.BEAT_EXIT <= ln - BEAT_CUT4 + 1e-9:
        return round(cand, 2)
    if ln <= E + BEAT_TAIL4 + PD.BEAT_EXIT + 1e-9:
        return None
    return round(min(cand, ln - PD.BEAT_EXIT - 0.034), 2)


def _verb_numeral(found, way):
    """(release 2.0, plan 4.3) a sliding style slides; a plain 2-4 digit number (one thousands comma), not hedged, said
    COUNT_LEAD4 after the cut or later, counts; any other arrives whole"""
    if way == "slide":
        return "slide"
    first = found["list"][0]
    if _COUNT4.fullmatch(first["w"]) and not found.get("hedged") and first["t"] >= COUNT_LEAD4:
        return "count"
    return "whole"


def _verb_stamp(found, way):
    """(release 2.0, plan 4.5) the plate's first word comes in the style's way: a drop, a slide, or a wipe with no move"""
    return way if way in ("drop", "slide") else "wipe"


# the kinds of text beat, ONE row each (addendum A6; the drawer's photofx_draw.BEAT_TABLE has the same keys): the pick's type,
# the kinds it stands for in V1 / V2 (_kins), its finder (shot, transcript, start, end, language -> {"list": ...} or None), its
# verb, the "v" an older build reads, the role that is typed letter by letter (its arrival waits for the typing)
BEAT_TABLE4 = {
    "numeral": {"type": "chip", "kins": ("numeral", "chip", "bignum"), "verb": _verb_numeral, "v": {"corner": "tr"},
                "typed": None, "find": lambda shot, ws, a, b, lang: number_beats(ws, a, b)},
    "stamp": {"type": "title", "kins": ("stamp", "title"), "verb": _verb_stamp, "v": {}, "typed": "place",
              "find": stamp_beats},
}
BEAT_KINDS = tuple(BEAT_TABLE4)


def _arrive4(b):
    """(release 2.0) when a beat list's last beat stands complete, s from the shot's start: its word's start - a typed word
    (its kind's "typed" role) after its letters at the slowest typing rate (photofx_draw.TYPE_CPS)"""
    from studio import photofx_draw as PD
    last = b["list"][-1]
    row = BEAT_TABLE4.get(b.get("kind")) or {}
    return last["t"] + (len(last["w"]) / PD.TYPE_CPS[0] if last["r"] == row.get("typed") else 0.0)


def _lang4(root, words):
    """(2026-12-07, release 2.0; the check's M3) the video's language for the stamp, read once from the video itself: its
    words.json "language" in the main project (a render part: its main project's), else a guess from its words. Never the page
    thread's (vlang.current() is "en" outside a page build, and slice and render_parts pick outside one). "" = not told"""
    try:
        from studio import stillmotion as SM, vlang as VL
        main = SM._main_root(str(root or ""))
        if root and os.path.isfile(os.path.join(main, "words.json")):
            return VL.video_lang(main)
        return VL.video_lang(list(words or []))
    except Exception:                                  # noqa: BLE001 - not told: no stamp (the numeral does not ask)
        return ""


def _figs(text):
    return [t for t in _toks(text) if t[0].isdigit()]


def _shown(num, shot):
    """the number's digits stand in the shot's must_show (the plan wrote the figure down: the shot is about it)"""
    d = _figs(num)
    return bool(d) and d[0] in _figs(shot.get("must_show"))


def _hundred(num):
    """three digits or more before the decimal point ("300", "1,250"): a figure even without a measure"""
    d = _figs(num)
    return bool(d) and len(d[0].split(".")[0]) >= 3


def _said_at(text, words, start, end):
    """when the narrator first says one of the text's own words over the shot (its content words and numbers; it has none: any
    word of it) -> seconds from the shot's start, or None (he does not say it over the shot)"""
    toks = _toks(text)
    want = (set(_content(toks)) | {t for t in toks if t[0].isdigit()}) or set(toks)
    for w in _clean(words):
        if start <= w["s"] < end and want & set(_toks(w["w"])):
            return round(w["s"] - start, 2)
    return None


def spoken_number(words, start, end):
    """(num, unit, at) or None: the ONE number said over the shot - a token with a digit, its edge punctuation removed (a
    leading currency sign and a trailing % stay), bare years 1900-2099 not counted; it must read like a number, be at most 9
    characters and be said at least 0.3 s after the start and 1.6 s before the end. unit = the next spoken word when it is a
    unit (UNITS), else "". Never a spelled-out number."""
    ws = _clean(words)
    found = []
    for k, w in enumerate(ws):
        if not (start <= w["s"] < end) or not _DIGIT.search(w["w"]):
            continue
        t = w["w"].strip().lstrip(_EDGE.replace(".", "").replace(",", "")).rstrip(_EDGE + "-" + chr(0x2013) + chr(0x2014))
        if _YEAR.match(t):
            continue
        found.append((k, t))
    if len(found) != 1:
        return None
    k, t = found[0]
    s = ws[k]["s"]
    if not _NUM.match(t) or len(t) > 9 or s - start < 0.3 or end - s < 1.6:
        return None
    unit = ""
    if k + 1 < len(ws) and ws[k]["w"].strip().rstrip('"' + "')]")[-1:] not in _SENT:   # ("40. Feet ...": no unit)
        u = ws[k + 1]["w"].strip().strip(_EDGE)
        unit = u if u.lower() in UNITS else ""
    return t, unit, round(s - start, 2)


def _same(a, b, runs, spans):
    if _beat(a) == "compare":
        return True
    try:
        (a0, a1), (b0, b1) = spans
        na = {str(r.get("name") or "").casefold() for r in runs if a0 <= _f(r.get("s"), -1.0) < a1}
        nb = {str(r.get("name") or "").casefold() for r in runs if b0 <= _f(r.get("s"), -1.0) < b1}
    except (TypeError, ValueError):
        na = nb = set()
    if (na & nb) - {""}:
        return True
    q = lambda s: set(_content(_toks(s["queries"][0]))) if isinstance(s.get("queries"), (list, tuple)) and s["queries"] else set()
    qa, qb = q(a), q(b)
    return bool(qa | qb) and len(qa & qb) / len(qa | qb) >= 0.34


def same_subject(a, b, words, spans):
    """two neighbouring photos show one subject (a two-up may pair them): a = the EARLIER shot, b = the later one, spans =
    ((a start, a end), (b start, b end)). True when a's own beat is "compare", or a name the narrator says starts in both
    spans, or the content words of their first searches overlap (Jaccard >= 0.34)"""
    return _same(a, b, _runs(words), spans)


# ------------------------------------------------------------------ the style's own look (v4, 2026-12-04: round three)
# A treatment is a bonus on top of the member's style, never a template that locks it. ORDER OF SAY, highest first: the member's
# words for THIS video (the record's "use" / "amount" / "never"), what the style filed about its photos (plan "photo_fx",
# stylekeys.photo_fx), what its theme shows (a member's style: read from its own files; a built-in: its CHARACTER row), the studio's
# own (round two). A kind the style's own devices show is never added, whatever is asked. The look reaches a pick as NEW "v" keys
# (ink, face, shape, move, turn, own): a pick an earlier generation made keeps the look it was drawn with. (2026-12-06, release
# 1.2) Generation 4 offers the frame's own looks in place of a framed card the style's own templates show (LEND_KINDS4).
def member_say(rec, log=None):
    """the member's words for THIS video in the plan's record -> {"use": [kinds], "amount": "more" | "fewer" | "none" | None, "never":
    [kinds / stages]}: "use" a list of KINDS (case ignored, each once, in its order; a wrong entry said and left out, a value that is
    not a list said and ignored), "amount" one of AMOUNTS (else said and ignored), "never" as "use" + the stages "paper" / "tint":
    absolute (nothing lifts it)"""
    rec = rec if isinstance(rec, dict) else {}
    use, amount, u, a = [], None, rec.get("use"), rec.get("amount")
    if u is not None and not isinstance(u, (list, tuple)):
        if log:
            log(f"[photofx] WARNING the plan's photofx \"use\" {u!r} is not a list ({', '.join(KINDS)}) - left out")
        u = ()
    for x in u or ():
        k = x.strip().lower() if isinstance(x, str) else None
        if k not in KINDS:
            if log:
                log(f"[photofx] WARNING the plan's photofx \"use\" holds {x!r}: not a treatment ({', '.join(KINDS)}) - left out")
        elif k not in use:
            use.append(k)
    if a is not None:
        k = a.strip().lower() if isinstance(a, str) else None
        if k in AMOUNTS:
            amount = k
        elif log:
            log(f"[photofx] WARNING the plan's photofx \"amount\" {a!r} is not more / fewer / none - left out")
    never, nv = [], rec.get("never")
    if nv is not None and not isinstance(nv, (list, tuple)):
        if log:
            log(f"[photofx] WARNING the plan's photofx \"never\" {nv!r} is not a list ({', '.join(KINDS)}, paper, tint) - ignored")
        nv = ()
    for x in nv or ():
        k = x.strip().lower() if isinstance(x, str) else None
        if k not in KINDS + ("paper", "tint"):
            if log:
                log(f"[photofx] WARNING the plan's photofx \"never\" holds {x!r}: not a treatment or a stage - left out")
        elif k not in never:
            never.append(k)
    return {"use": use, "amount": amount, "never": never}


def _kind(plan):
    """how a video's style is read: "character" (a built-in with a CHARACTER row), "house" (any other built-in, or no theme: round
    two as it is) or "user" (a member's / a pack's style: read from its own files)"""
    from studio import motion
    theme = plan.get("theme") if isinstance(plan, dict) else None
    if not isinstance(theme, str) or not theme or (theme in motion.BUILTIN_THEMES and theme not in CHARACTER):
        return "house"
    return "character" if theme in CHARACTER else "user"


def _user_style(theme):
    """(a seam) a member's style -> (reapdesign.look: its own colours, stage and faces; its THEME dict - a borrowed Theme's own; its
    loaded theme.py; theme.py's text) - None: no such style on this PC"""
    from studio import reapdesign as RD, user_styles as US
    mod = RD._style_mod(theme)
    if mod is None:
        return None
    th = getattr(mod, "THEME", None)
    own = th._own if hasattr(th, "_own") else th
    try:
        with open(US.path(theme, "theme.py"), encoding="utf-8", errors="replace") as f:
            src = f.read()
    except OSError:
        src = ""
    return RD.look(theme, mod), (own if isinstance(own, dict) else {}), mod, src


def _median(xs):
    xs = sorted(xs)
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else (xs[k - 1] + xs[k]) / 2.0


def _faces_of(own, log=None, g4=False):
    """the style's type faces -> {"d": {"fam", "wt", "file"}, "t": {...}}: its display family (its big, heavy type) and its text
    family at their usual weights (reapkit._fonts), each from the first of its own faces + every page's (reapborrow._base_faces)
    whose weights cover it, else the nearest one at its nearest weight. None = the studio's type for the whole video: a Montserrat
    display face (the studio's own), or a family with no file, a name a page cannot carry, a file photofx_draw cannot measure (said).
    Generation 4 (g4, 2026-12-06) keeps the style's own pair: a style whose CSS names no family says nothing (None); a family
    named Montserrat is the page's own 'Mont' at the style's weights (no Montserrat rule: a style set in it at 500 is not the
    house's 900); one family in both roles keeps a weight for each (_pair_weights); a role that cannot be measured falls back
    ALONE to 'Mont' at its own weight (_mont_role, said) - None only when that cannot be measured either"""
    from studio import photofx_draw as PD, reapborrow as RB, reapkit as RK
    if g4 and not re.search(r"font-family", str((own or {}).get("css") or ""), re.I):
        return None                                        # (generation 4: no family named - nothing to keep, the studio's type)
    fonts = RK._fonts(own)
    cands = [tuple(map(str, f[:3])) for f in (own or {}).get("faces") or [] if isinstance(f, (list, tuple)) and len(f) >= 3]
    cands += [tuple(map(str, f[:3])) for f in RB._base_faces()]
    roles = [("d", fonts["display"], fonts["dw"]), ("t", fonts["text"], fonts["tw"])]
    if g4 and fonts["display"] == fonts["text"]:           # (generation 4: reapkit gives one family ONE weight - its big type and
        dw, tw = _pair_weights(own, fonts["display"])      #  its small type keep their own)
        roles = [("d", fonts["display"], dw or fonts["dw"]), ("t", fonts["text"], tw or fonts["tw"])]
    out = {}
    for role, fam, wt in roles:
        if g4 and re.fullmatch(r"montserrat", str(fam).strip(), re.I):
            fam = "Mont"                                   # (generation 4: the bundled files every page declares under this name)
        best = None
        for alias, file, ws in cands:
            nums = [int(x) for x in re.findall(r"\d+", ws)]
            if alias != fam or not nums:
                continue
            gap = max(min(nums) - wt, wt - max(nums), 0)   # (0: its weights cover wt)
            if best is None or gap < best[0]:
                best = (gap, file, min(max(wt, min(nums)), max(nums)))
            if not gap:
                break
        out[role] = {"fam": str(fam), "wt": int(best[2]) if best else int(wt), "file": best[1] if best else ""}
    if not g4 and out["d"]["file"].lower().startswith("montserrat"):
        return None                                        # (the studio's own type: nothing to say)
    for role in ("d", "t"):
        r = out[role]
        why = ("no file of it on this PC" if not r["file"] else None if PD._FAM.fullmatch(r["fam"]) and PD._FILE.fullmatch(r["file"])
               else "a name a page cannot carry")
        if why is None and not PD.face_ok(r):
            why = (f"{r['file']} cannot be opened" if PD._pf(r["file"], r["wt"]) is None else
                   f"{r['file']} places its baseline differently by platform" if PD._vm(r["file"]) is None else f"{r['file']} has no H")
        alt = _mont_role(r["wt"]) if why and g4 else None
        if alt and PD.face_ok(alt):                        # (generation 4: this role alone in the page's 'Mont', the other one kept)
            if log:
                log(f"[photofx] the style's type face {r['fam']} cannot be measured here ({why}) - 'Mont' {alt['wt']} in its place, "
                    f"its other face kept")
            out[role] = alt
        elif why:
            if log:
                log(f"[photofx] the style's type face {r['fam']} cannot be measured here ({why}) - the studio's type for every treatment "
                    f"of this video")
            return None
    return out


def _shape_of(css, accent):
    """the shape words a member's style's own CSS shows (its @keyframes left out) -> {"corner", "border", "shadow", "tilt"}, only
    the words it can tell: corner from 3+ border-radius px values under 100 (their median: 2 or less square, 14 or less soft, else
    round); border from 3+ solid / dashed / double borders (hairline when half are 1.5 px or less, else accent when half name its
    accent, else paper); shadow from 2+ box-shadows (flat when half blur 1 px or less); tilt from rotate() of 0.3-12 degrees"""
    css = re.sub(r"@keyframes[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", str(css or ""), flags=re.I)
    out = {}
    radii = [float(x) for x in re.findall(r"border-radius\s*:\s*(\d+(?:\.\d+)?)px", css, re.I) if float(x) < 100]
    if len(radii) >= 3:
        m = _median(radii)
        out["corner"] = "square" if m <= 2 else ("soft" if m <= 14 else "round")
    bd = re.findall(r"border(?:-(?:top|right|bottom|left))?\s*:\s*(\d+(?:\.\d+)?)px\s+(?:solid|dashed|double)\s+([^;}]*)", css, re.I)
    if len(bd) >= 3:
        acc = str(accent or "").lower()
        named = lambda c: "var(--a" in c.lower() or "__a__" in c.lower() or bool(acc and acc in c.lower())
        if 2 * sum(float(w) <= 1.5 for w, _c in bd) >= len(bd):
            out["border"] = "hairline"
        else:
            out["border"] = "accent" if 2 * sum(named(c) for _w, c in bd) >= len(bd) else "paper"
    blurs = []
    for val in re.findall(r"box-shadow\s*:\s*([^;}]+)", css, re.I):
        val = re.sub(r"(?:rgba?|hsla?|var)\([^)]*\)|#[0-9a-fA-F]{3,8}", " ", val).strip()
        if not val or val.lower().startswith("none") or "inset" in val.lower():
            continue
        lens = re.findall(r"-?\d*\.?\d+", val.split(",")[0])
        blurs.append(abs(float(lens[2])) if len(lens) >= 3 else 0.0)
    if len(blurs) >= 2:
        out["shadow"] = "flat" if 2 * sum(b <= 1 for b in blurs) >= len(blurs) else "soft"
    tilts = [abs(float(a)) for a in re.findall(r"rotate\(\s*(-?\d*\.?\d+)deg", css, re.I) if 0.3 <= abs(float(a)) <= 12]
    if tilts:
        out["tilt"] = "small" if max(tilts) <= 3 else "loose"
    return out


def _move_of(src):
    """the motion words a member's style's own theme.py shows -> {"pace", "ease"}, only what it can tell: ease from 3+ GSAP eases
    (their most common family: expo / power4 / quart / quint snap, back / elastic / bounce spring, else smooth), pace from 3+
    durations of 0.1-2 s (their median: 0.35 or less brisk, 0.65 or less even, else slow). Its way is never read: only filed"""
    src = str(src or "")
    out = {}
    fam = re.findall(r"ease\s*:\s*[\x22\x27](expo|power[0-4]|sine|circ|quad|cubic|quart|quint|back|elastic|bounce)\b", src)
    if len(fam) >= 3:
        top = max(fam, key=fam.count)
        out["ease"] = "snap" if top in ("expo", "power4", "quart", "quint") else ("spring" if top in ("back", "elastic", "bounce")
                                                                                 else "smooth")
    durs = [float(x) for x in re.findall(r"duration\s*:\s*(\d*\.?\d+)", src) if 0.1 <= float(x) <= 2.0]
    if len(durs) >= 3:
        m = _median(durs)
        out["pace"] = "brisk" if m <= 0.35 else ("even" if m <= 0.65 else "slow")
    return out


def _fn_kinds(name):
    """the kinds a template shows, by its name (FN_KINDS: the key itself or a name ending "_" + the key)"""
    name = str(name or "")
    return {k for key, kinds in FN_KINDS.items() if name == key or name.endswith("_" + key) for k in kinds}


def _own_kinds(mod):
    """the kinds a member's style's own devices show, never added: its kit's devices (theme.py KIT, reapkit._picks: DEVICE_KINDS)
    and the templates it borrows (BORROWED, reapborrow._picks: FN_KINDS) - a template it wrote by hand cannot be told (its filed
    "own" / "never" says it)"""
    from studio import reapborrow as RB, reapkit as RK
    got = {k for p in RK._picks(getattr(mod, "KIT", None)) for k in DEVICE_KINDS.get(str(p.get("device")), ())}
    got |= {k for p in RB._picks(getattr(mod, "BORROWED", None)) for k in _fn_kinds(p.get("fn"))}
    return [k for k in KINDS if k in got]


def _own_cards(mod):
    """(2026-12-06, release 1.2) the names a member's style's own templates go by in a plan (its kit's wrappers, its borrowed
    ones: the pick's "w") whose device or template shows a kind the engine lends (LEND_KINDS4). A plan's shot names such a
    template by that wrapper name, which FN_KINDS cannot read - V3 keeps a lent look off the shot beside one (assign, fits4)"""
    from studio import reapborrow as RB, reapkit as RK
    lent = set(LEND_KINDS4)
    got = [p["w"] for p in RK._picks(getattr(mod, "KIT", None)) if set(DEVICE_KINDS.get(str(p.get("device")), ())) & lent]
    got += [p["w"] for p in RB._picks(getattr(mod, "BORROWED", None)) if _fn_kinds(p.get("fn")) & lent]
    return got


def _ink_of(plan, kind, theme, lk=None):
    """the style's own ink [accent, dark, light] + whether it is a light style (its ground's luminance over 0.42): the plan's accent
    first (never the studio's default #F5A524), then the style's own colours (a member's: reapdesign.look; a built-in: its THEME,
    its stage rule's ground, reapborrow.palette), each falling back alone where it would not read (light 0.75+, 7:1 under the
    light, the accent 3:1 on the dark) - round two's contrast rules then run on it as they run on the plan's colours"""
    from studio import motion, photofx_draw as PD, reapborrow as RB, reapdesign as RD
    da = plan.get("da") if isinstance(plan.get("da"), dict) else {}
    acc = PD._colour(da.get("accent"), None)
    acc = None if acc and acc.upper() == "#F5A524" else acc
    if kind == "user":
        lk = lk or {}
        acc0, ground, dark0, light0 = lk.get("accent"), lk.get("stage"), lk.get("dark"), lk.get("light")
    else:
        own = motion.THEMES[theme]
        pal = RB.palette(theme, own, None) or {}
        acc0, dark0, light0 = own.get("accent"), pal.get("dark"), pal.get("light")
        ground = RD.stage_of(own)[0] if RD.stage_rule(own)[0] else (pal.get("dark") or "#0B1220")
    acc = acc or PD._colour(acc0, None) or "#F5A524"
    ground = PD._colour(ground, None) or "#0B1220"
    light_style = PD._luminance(ground) > 0.42
    if light_style:
        light = ground
        dark = dark0 if PD._colour(dark0, None) and PD._luminance(dark0) <= 0.30 else "#14161C"
    else:
        dark = ground
        light = light0 if PD._colour(light0, None) and PD._luminance(light0) >= 0.75 else "#FFFFFF"
    if PD._luminance(light) < 0.75:
        light = "#FFFFFF"
    if PD._contrast(light, dark) < 7.0:
        dark = "#0B1220"
    if PD._contrast(acc, dark) < 3.0:
        acc = PD._toward(acc, light, dark)
    return [acc, dark, light], light_style


# ------------------------------------------------------------------ the member's skin (generation 4, 2026-12-06: the image engine)
# _ink_of above repairs a style into the house's range: a light ground under 0.75 luminance becomes pure white, a ground the
# white does not read 7:1 on becomes the house navy, a style without an accent gets the studio's amber, a Montserrat style gets
# the house weights. Generation 4 reads the SAME sources and keeps what the member has: the ground as it is, no accent where
# the style has none, and only the INK repaired where it would not read. The answer is one dict, v["skin"], the drawer draws.
_SKIN_A = (0.62, 0.68, 0.74, 0.80)   # the big number's scrim: the alphas tried in turn (the first is the shipped .62)
_VIG_DARK = 0.10                     # (the repair, 2026-12-06) a stage's falloff is a vignette only when it ends this dark (luminance)
_CSS_COL = re.compile(r"transparent|rgba?\(([^)]*)\)|#[0-9a-fA-F]{3,8}\b", re.I)


def _hex6(c):
    """a colour as "#rrggbb": a # + 6 hex as it is, a # + 3 / 8 hex made 6 (its alpha left out) - None: not a colour"""
    from studio import photofx_draw as PD
    if not PD._colour(c, None):
        return None
    return c if len(c) == 7 else PD._mix(c, c, 0.0)


def _grey(c):
    """a "#rrggbb" without a hue of its own: its red, green and blue within 24 of each other (of 255)"""
    rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return max(rgb) - min(rgb) < 24


def _mont_role(wt):
    """the page's own 'Mont' at the weight nearest to wt, kept to 500-900 (the bundled Montserrat files every page declares:
    reapborrow._base_faces) -> {"fam", "wt", "file"} - None: no page declares it"""
    from studio import reapborrow as RB
    want, best = max(500, min(900, int(wt))), None
    for alias, file, ws in RB._base_faces():
        nums = [int(x) for x in re.findall(r"\d+", str(ws))]
        if str(alias) != "Mont" or not nums:
            continue
        gap = abs(nums[0] - want)
        if best is None or gap < best[0]:
            best = (gap, nums[0], str(file))
    return {"fam": "Mont", "wt": best[1], "file": best[2]} if best else None


def _pair_weights(own, fam):
    """one family in both roles: its usual weight in its big / heavy rules and in its other rules, told apart as reapkit._fonts
    tells them (weight 700+ or 56 px+ = big) -> (the display weight, the text weight), None where it has no such rule"""
    from studio import animcolor as AC, reapkit as RK
    big, small = [], []
    for _head, body in AC.rules(str((own or {}).get("css") or "")):
        m = re.search(r"font-family\s*:\s*['\"]?([^'\",;}]+)", body or "")
        if not m or m.group(1).strip() != fam:
            continue
        w = RK._weight((re.search(r"font-weight\s*:\s*([\w]+)", body) or [None, None])[1]) or 400
        sz = re.search(r"font-size\s*:\s*([\d.]+)px", body)
        if w >= 700 or bool(sz and float(sz.group(1)) >= 56):
            big.append(w)
        else:
            small.append(w)
    usual = lambda ws: max(sorted(set(ws)), key=ws.count) if ws else None    # noqa: E731
    return usual(big), usual(small)


def _css_cols(text):
    """the colours a CSS value names, in their order -> [(its "#rrggbb" - None for transparent, its alpha)]"""
    out = []
    for m in _CSS_COL.finditer(str(text or "")):
        tok = m.group(0)
        if tok.lower() == "transparent":
            out.append((None, 0.0))
        elif tok.startswith("#"):
            if _hex6(tok):
                out.append((_hex6(tok), 1.0))
        else:
            nums = re.findall(r"-?\d*\.?\d+", m.group(1))
            if len(nums) >= 3:
                rgb = tuple(max(0, min(255, int(round(float(x))))) for x in nums[:3])
                out.append(("#%02x%02x%02x" % rgb, float(nums[3]) if len(nums) > 3 else 1.0))
    return out


def _skin_marks(own, src="", accent=None):
    """the marks a style SHOWS, for its skin - only what its own CSS tells, nothing where it is silent (none read = none drawn):
      grid      its full-frame stage rule (reapdesign.stage_rule) draws lines: a linear-gradient to transparent and one
                background-size of N px by N px, 16-200 -> N
      vignette  that rule holds a radial-gradient that ENDS in a dark colour (_VIG_DARK) and whose first stop is transparent /
                alpha 0 or lighter than that end by 0.05 luminance or more -> 1. A falloff to a light or a mid colour is not
                a mark (the repair, 2026-12-06): the drawer has one vignette, to the style's darkest colour, and a pale paper
                with a gentle falloff got dark corners it does not have
      offset    its CSS (its @keyframes left out) holds 2 or more hard offset shadows - box-shadow: X Y 0 with X and Y 3 px or
                more - so it is the style's habit, not one device's: the first one's colour (var(--a...) / __A__ = its accent),
                only when its alpha is 0.6 or more (REPAIR 2: the drawer draws the offset solid)"""
    from studio import photofx_draw as PD, reapdesign as RD
    out = {}
    body = str(RD.stage_rule(own, src)[1] or "")
    m = re.search(r"background-size\s*:[^;}]*?(\d+(?:\.\d+)?)px\s+(\d+(?:\.\d+)?)px", body, re.I)
    if m and m.group(1) == m.group(2) and 16 <= float(m.group(1)) <= 200 and re.search(r"linear-gradient\([^;}]*transparent", body, re.I):
        out["grid"] = int(round(float(m.group(1))))
    for args in re.findall(r"radial-gradient\(((?:[^()]|\([^()]*\))*)\)", body, re.I):
        cols = _css_cols(args)
        if len(cols) < 2 or not cols[-1][0] or PD._luminance(cols[-1][0]) > _VIG_DARK:
            continue                                       # (the repair, 2026-12-06: it ends transparent, light or mid - no dark corners)
        if cols[0][1] == 0 or (cols[0][0] and PD._luminance(cols[0][0]) - PD._luminance(cols[-1][0]) >= 0.05):
            out["vignette"] = 1
    css = re.sub(r"@keyframes[^{]*\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", str((own or {}).get("css") or ""), flags=re.I)
    hard = []
    for val in re.findall(r"box-shadow\s*:\s*([^;}]+)", css, re.I):
        m = re.match(r"\s*(-?\d*\.?\d+)px\s+(-?\d*\.?\d+)px\s+0(?:px)?(?![\d.])(.*)", val, re.S)
        if m and "inset" not in val.lower() and abs(float(m.group(1))) >= 3 and abs(float(m.group(2))) >= 3:
            hard.append(m.group(3))
    if len(hard) >= 2:
        named = "var(--a" in hard[0].lower() or "__a__" in hard[0].lower()
        if named:
            col, alpha = _hex6(accent), 1.0
        else:
            col, alpha = next(((hx, a) for hx, a in _css_cols(hard[0]) if hx), (None, 0.0))
        if col and alpha >= 0.6:                           # (REPAIR 2, 2026-12-06: its alpha kept - the tag draws the offset solid,
            out["offset"] = col                            #  so a faint tint gives no offset key: the tag's flat shadow instead)
    return out


def _ink_fix(c, g, light_style):
    """a text colour that does not read on the ground g, repaired: moved toward black on a light style / toward white on a dark
    one in steps of 10 % until it reads 4.5:1 - and toward the other end when that side never gets there (a mid ground reads
    4.58:1 at least on one of the two). Only the ink moves: the ground stays the member's"""
    from studio import photofx_draw as PD
    near, far = ("#000000", "#ffffff") if light_style else ("#ffffff", "#000000")
    m = PD._toward(c, near, g, 4.5)
    if PD._contrast(m, g) >= 4.5:
        return m
    return PD._toward(c, far, g, 4.5)


def _move_ink(ink, ext, layer, a):
    """the ink, moved toward its own extreme ext in steps of 10 % until it reads 4.5:1 through a see-through layer of alpha a
    over a black and over a white pixel (photofx_draw._worst) -> the colour (the ink itself when it reads already), or None"""
    from studio import photofx_draw as PD
    for k in range(11):
        m = PD._mix(ink, ext, k / 10)
        if PD._worst(m, layer, a) >= 4.5:
            return m
    return None


def _move_ground(layer, opp, ink, a):
    """a see-through layer's colour, moved AWAY from its ink (toward opp) in steps of 10 % until the ink reads 4.5:1 through
    it at alpha a over a black and over a white pixel -> the colour, or None. The card's ground itself is never moved"""
    from studio import photofx_draw as PD
    for k in range(1, 11):
        m = PD._mix(layer, opp, k / 10)
        if PD._worst(ink, m, a) >= 4.5:
            return m
    return None


def _skin_of(plan, kind, theme, lk=None, own=None, src=""):
    """(generation 4) the style's own skin, from the sources _ink_of reads (a member's: reapdesign.look - lk; a built-in: its
    THEME, its stage rule's ground, reapborrow.palette) -> (ink, light style, skin) - or None: the style names no colour at all.
      skin   v["skin"] (photofx_draw's docstring lists its keys): the ground AS IT IS (else its dark, else its light) - no 0.75
             floor, no house navy, no white stand-in; the ink = its own text colour that reads 4.5:1 there (a light style: its
             dark first; a dark one: its light first), else its first one repaired (_ink_fix); the accent "" when the style has
             none or a grey one (no amber), else the plan's accent when the member set one (not the default #F5A524, not grey),
             else the style's; tint, paper, plate, dim, shade derived from those three; + the marks its stage shows (_skin_marks)
      ink    [accent or ink, dark, light] as round three's v["ink"], so _look's own-stage check runs unchanged
    Every text pair is resolved here with the drawer's own helpers; photofx_draw._skin measures them again"""
    from studio import motion, photofx_draw as PD, reapborrow as RB, reapdesign as RD
    da = plan.get("da") if isinstance(plan.get("da"), dict) else {}
    if kind == "user":
        lk = lk or {}
        acc0, ground, dark0, light0 = lk.get("accent"), lk.get("stage"), lk.get("dark"), lk.get("light")
    else:
        own = own if isinstance(own, dict) else motion.THEMES[theme]
        pal = RB.palette(theme, own, None) or {}
        acc0, dark0, light0 = own.get("accent"), pal.get("dark"), pal.get("light")
        ground = RD.stage_of(own)[0] if RD.stage_rule(own)[0] else pal.get("dark")
    acc0, d0, l0 = _hex6(acc0), _hex6(dark0), _hex6(light0)
    g = _hex6(ground) or d0 or l0
    if g is None:
        return None
    light_style = PD._luminance(g) > 0.42
    order = [c for c in ((d0, l0) if light_style else (l0, d0)) if c]
    ink = next((c for c in order if PD._contrast(c, g) >= 4.5), None)
    if ink is None:                                        # (none of its own reads on its ground: the INK is repaired, never the ground)
        ink = _ink_fix(order[0] if order else g, g, light_style)
    acc = ""
    if acc0 and not _grey(acc0):                           # (a style without an accent, or with a grey one, gets no hue of ours)
        mine = _hex6(da.get("accent"))
        acc = mine if mine and mine.upper() != "#F5A524" and not _grey(mine) else acc0
    tint = ""
    for t in ((0.24, 0.18, 0.12) if acc else ()):          # the second stage: the ground moved toward the accent, the most that reads
        m = PD._mix(g, acc, t)
        if PD._contrast(ink, m) >= 4.5 and PD._contrast(m, g) >= 1.15:
            tint = m
            break
    if l0 and PD._luminance(l0) >= 0.55:                   # a print's paper: its own light colour ...
        paper = l0
    elif not light_style and PD._luminance(ink) >= 0.55:   # ... a dark style without one: its light ink
        paper = ink
    else:                                                  # ... else its ground half way to white
        paper = PD._mix(g, "#ffffff", 0.5)
    paper_ink = next((c for c in (d0, ink, g) if c and PD._contrast(c, paper) >= 4.5), None)
    if paper_ink is None:
        paper_ink = PD._toward(d0 or g, "#000000", paper, 4.5)
    ext, opp = ("#000000", "#ffffff") if PD._luminance(ink) < PD._luminance(g) else ("#ffffff", "#000000")
    plate, plate_ink = g, _move_ink(ink, ext, g, PD.PLATE_A)   # a chip's / a name bar's plate: its ground, its ink made to read through
    if plate_ink is None:                                  # (a mid ground: no ink reads through it - the plate moves away from the ink)
        plate, plate_ink = _move_ground(g, opp, ink, PD.PLATE_A), ink
    if plate is None:                                      # (never met in the numbers; the two extremes always read)
        plate, plate_ink = PD._mix(opp, opp, 0.0), PD._mix(ext, ext, 0.0)
    dim, dim_ink = g, ink                                  # the big number's scrim: its ground at the least alpha its ink reads through
    dim_a = next((a for a in _SKIN_A if PD._worst(ink, g, a) >= 4.5), None)
    if dim_a is None:                                      # (no alpha does: the scrim's colour moves away from the number ...
        dim_a, dim = _SKIN_A[-1], _move_ground(g, opp, ink, _SKIN_A[-1])
    if dim is None:                                        #  ... a ground at its extreme cannot move: its soft ink goes toward its own)
        dim, dim_ink = g, _move_ink(ink, ext, g, dim_a)
    if dim_ink is None:                                    # (never met in the numbers; the two extremes always read)
        dim, dim_ink = PD._mix(opp, opp, 0.0), PD._mix(ext, ext, 0.0)
    shade = min([c for c in (g, ink, d0) if c], key=PD._luminance)     # every drop shadow: the darkest colour it has
    skin = {"ground": g, "ink": ink, "accent": acc, "tint": tint, "paper": paper, "paper_ink": paper_ink, "plate": plate,
            "plate_ink": plate_ink, "dim": dim, "dim_a": dim_a, "dim_ink": dim_ink, "shade": shade}
    skin.update(_skin_marks(own, src, acc0))
    first = acc or ink
    return ([first, ink, g] if light_style else [first, g, ink]), light_style, skin


def _ink_skin(plan, kind, theme, lk, own, src, g4, log=None):
    """_look's colours of a style -> (ink, light style, skin): generation 4 (g4) reads its skin (_skin_of); generation 3 - and a
    style that names no colour to make a skin from (said) - round three's ink (_ink_of) and no skin"""
    if g4:
        got = _skin_of(plan, kind, theme, lk, own, src)
        if got:
            return got
        if log:
            log("[photofx] the style names no colour of its own to make a skin from - round three's ink for this video")
    ink, light = _ink_of(plan, kind, theme, lk)
    return ink, light, None


def budget(P, n, total, q=None, fill=False, use=(), lead=()):
    """the budget of a pass -> {"N", "n_card", "cap_of", "generic", "top"} (a pure function): q the style's density (None: round
    two's numbers exactly), fill its denser fill (the cards' part and frame / print caps grow), use the member's kinds (theirs up
    to half the budget, every other cap halved), lead the style's filed "use" when the member names none (its kinds keep their
    caps, every other cap halved); top the kinds the top-up raises to the cards' cap (round two: frame and print)"""
    share, pm = 0.18 + 0.14 * max(0.0, min(1.0, (P / n - 0.35) / 0.40)), PER_MIN
    if q is not None:
        share, pm = max(0.06, min(0.40, share * q)), max(1.0, min(3.5, 3.0 * q))
    N = min(int(math.floor(share * P + 0.5)), int(math.floor(pm * total / 60.0)))
    n_card = max(2, -(-(6 if fill else 4) * N // 10))      # the opaque cards (CARD) together
    each = max(2, N // 6)                                  # a frame / print / chip / title: no type fills the video
    fp = max(2, N // 4) if fill else each
    cap_of = {"bignum": max(2, P // 25), "twoup": max(1, P // 20), "nametag": max(1, P // 15), "frame": fp, "print": fp,
              "stack": max(1, P // 20), "spot": max(1, P // 20), "circle": max(1, P // 15), "chip": each, "title": each,
              "namebar": max(1, P // 15)}
    generic = max(2, -(-(7 if fill else 6) * N // 10))     # the GENERIC types together: never the whole budget in generic cards
    top = ("frame", "print")                               # (the kinds the top-up raises to the cards' cap, as round two)
    if use:                                                # (the member's words: their kinds up to half of it, the others halved)
        half, used = -(-N // 2), set(use) | ({"twoup"} if "prints" in use else set())
        cap_of = {t: max(c, half) if t in used else max(1, c // 2) for t, c in cap_of.items()}
        n_card, generic, top = N, N, ()                    # (a kind they name has half the budget already: none raised)
    elif lead:                                             # (the style's filed use: its kinds as they are, every other one rare)
        led = set(lead) | ({"twoup"} if "prints" in lead else set())
        cap_of = {t: c if t in led else max(1, c // 2) for t, c in cap_of.items()}
        top = tuple(t for t in top if t in led)
    return {"N": N, "n_card": n_card, "cap_of": cap_of, "generic": generic, "top": top}


_budget = budget                  # (assign keeps a "budget" of its own: the function by another name there)


def _look(plan, rec, say, log, kind=None, g4=None):
    """style_look's reading (kind "house": nothing of the style is read)"""
    from studio import motion, photofx_draw as PD, stylekeys as SK
    theme = plan.get("theme") if isinstance(plan.get("theme"), str) else ""
    g4, skin = kind is None and (engine() if g4 is None else g4), None   # (2026-12-06) the image engine: generation 4 reads the style's skin - not in
    kind = kind or _kind(plan)                             #  style_look's fallback pass (its kind is given: the studio's own look, as it was)
    filed = SK.photo_fx(plan, log=log) or {}               # 2 the style's photo notes (a wrong value: said, the studio's own)
    never = list(say.get("never") or ())                   # 1 the record's never list (member_say: checked) - absolute
    q0, lead, mine, read, ink, light, faces = None, [], set(), {}, None, False, None
    cards = []                                             # (release 1.2) a member's own templates that show a lent kind (_own_cards)
    if kind == "character":                                # 3 a built-in's own character
        row, own_t = CHARACTER[theme], motion.THEMES[theme]
        q0, lead, mine = row["q"], list(row["lead"]), set(row["never"])
        read = {k: row[k] for k in SK.PHOTO_FX_WORDS}
        ink, light, skin = _ink_skin(plan, kind, theme, None, own_t, "", g4, log)
        faces = _faces_of(own_t, log, g4)
    elif kind == "user":                                   # 3 ... a member's style: what its own files show
        us = _user_style(theme)
        if us is None:
            raise LookupError("its theme.py could not be loaded")
        lk, own_t, mod, src = us
        st = getattr(mod, "STYLE", None)
        m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*", str((st if isinstance(st, dict) else {}).get("shot_len") or ""))
        mid = (float(m.group(1)) + float(m.group(2))) / 2 if m else 0.0
        q0 = max(0.75, min(1.25, 4.5 / mid)) if mid > 0 else 1.0
        mine = set(_own_kinds(mod))
        cards = _own_cards(mod)
        read = dict(_shape_of(own_t.get("css"), own_t.get("accent") or lk.get("accent")), **_move_of(src))
        ink, light, skin = _ink_skin(plan, kind, theme, lk, own_t, src, g4, log)
        faces = _faces_of(own_t, log, g4)
    elif g4 and theme in motion.THEMES:                    # (2026-12-06, generation 4) a built-in WITHOUT a character row (documentary,
        own_t = motion.THEMES[theme]                       #  report ...): its kind stays "house" for the chooser - q, lead, never as
        got = _skin_of(plan, "character", theme, None, own_t, "")    # they were - but its treatments wear ITS look, not the
        if got:                                            #  studio's amber on navy: its colours, its faces, its own stage
            ink, light, skin = got
            faces = _faces_of(own_t, log, g4)
            read = {"stage": "own"} if PD._own_stage(plan) else {}
    zero = filed.get("share") == 0
    if filed.get("share"):
        q0 = max(0.3, min(1.25, filed["share"] / SHARE_REF))
    lead = list(filed["use"]) if "use" in filed else lead
    mine |= set(filed.get("own") or ())
    words = {k: filed[k] if k in filed else read.get(k) for k in SK.PHOTO_FX_WORDS}
    use = []
    for k in say.get("use") or ():                         # 1 the member's words: above the filed never - never above the style's
        pair = {k, "twoup"} if k == "prints" else {k}      #   own devices or the plan's never list (a pair of prints: a two-up)
        if pair & mine:
            if log:
                log(f"[photofx] your words asked for {k}: the style's own templates show that - none of ours added")
        elif pair & set(never):
            if log:
                log(f"[photofx] your words asked for {k}: the plan's never list holds it - none added")
        else:
            use.append(k)
    ban = mine | (set(filed.get("never") or ()) - set(use) - ({"twoup"} if "prints" in use else set()))
    lend = [k for k in LEND_KINDS4 if g4 and DRESS4 and k in mine and k not in never and k not in (filed.get("never") or ())]
    #   (2026-12-06, release 1.2) the kinds the style's own templates alone keep out, whose own looks are offered in their place:
    #   generation 4 only, never where the member's or the style's never list names the kind ("ban" keeps them all)
    fuse = [k for k in filed.get("use") or () if not ({k, "twoup"} if k == "prints" else {k}) & (ban | set(never))]   # (budget's lead)
    amount = say.get("amount")
    q = q0
    if amount == "more":
        q = (1.0 if zero or q0 is None else q0) * AMOUNT_K["more"]
    elif amount == "fewer":
        q = (q0 or 1.0) * AMOUNT_K["fewer"]
    OS = PD._own_stage(plan) if ink and words.get("stage") != "ours" and (kind == "user" or read.get("stage") == "own") else None
    own = bool(OS and max(PD._contrast(ink[2], OS["colour"]), PD._contrast(ink[1], OS["colour"])) >= 4.5)
    if skin and not own:                                   # (generation 4: its ground, then its tint when it has one - the house's
        stages = ["dark"] + (["tint"] if skin["tint"] else [])    # paper stage is made of house rules, never the member's ground)
    else:
        stages = ["dark"] if own else (list(PD.stages_for(ink, light)) if ink else None)
    v = {"ink": list(ink)} if ink else {}
    if faces:
        v["face"] = faces
    if skin:                                               # (generation 4: one dict, the same on every pick - the drawer reads it)
        v["skin"] = skin
    for key, names in (("shape", ("corner", "border", "shadow")), ("move", ("way", "pace", "ease"))):
        if any(words.get(k) for k in names):
            v[key] = {k: words[k] for k in names if words.get(k)}
    if words.get("tilt") in TURN:
        v["turn"] = TURN[words["tilt"]]
    parts, said = [], lambda k, x: f"{k} " + ("+".join(x) if isinstance(x, list) else f"{x:g}" if isinstance(x, float) else str(x))
    mw = ([said("use", use)] if use else []) + ([f"amount {amount}"] if amount else [])
    if mw:
        parts.append(f"your words for this video ({'; '.join(mw)})")
    if never:
        parts.append(f"the plan's never list ({', '.join(never)})")
    if filed:
        parts.append(f"the style's photo notes ({', '.join(said(k, x) for k, x in filed.items() if x != [])})")
    if kind != "house" or skin:
        seen = {k: x for k, x in read.items() if k not in filed and x}
        bits = ["its colours"] + ([f"its faces {faces['d']['fam']} {faces['d']['wt']} / {faces['t']['fam']} {faces['t']['wt']}"]
                                  if faces else [])
        if skin:                                           # (generation 4: what the skin keeps of the style, and the marks it shows)
            bits += [f"its ground {skin['ground']} kept"] + ([] if skin["accent"] else ["no accent"])
            bits += [w for k, w in (("grid", "its grid"), ("vignette", "its vignette"), ("offset", "its offset shadow")) if k in skin]
        bits += [f"{seen['corner']} corners"] if "corner" in seen else []
        bits += [("no" if seen[k] == "none" else seen[k]) + f" {k}s" for k in ("border", "shadow") if k in seen]
        bits += [{"none": "no tilt", "small": "a small tilt", "loose": "a loose tilt"}[seen["tilt"]]] if "tilt" in seen else []
        bits += [" ".join(seen[k] for k in ("way", "pace", "ease") if k in seen) + " entrances"] if {"way", "pace", "ease"} & set(seen) else []
        bits.append("its own stage" if own else "stages " + "/".join(stages))
        parts.append(f"the {theme} theme's character ({', '.join(bits)})" if kind == "character"
                     else f"the {theme} theme's own look ({', '.join(bits)})" if kind == "house"
                     else f"the style's own look ({', '.join(bits)}), the studio's defaults for the rest")
    if mine:
        parts.append(f"not added: {', '.join(k for k in KINDS if k in mine)} (the style's own templates show them)")
    if lend:                                               # (release 1.2) what is offered in the framed card's place
        names = {"side": "a side panel", "tone": "a toned photo", "bed": "a photo on its own bed",
                 "room": "a photo in a drawn room"}        # (2026-12-07, release 1.3: the room's plain name)
        parts.append("in place of a framed photo, the frame's own looks: " + ", ".join(names.get(d_, d_) for d_, _g in DRESS4))
    return {"kind": kind, "q": q, "fill": q is not None and q >= FILL_Q and amount != "fewer", "use": use, "lead": lead,
            "ban": [k for k in KINDS if k in ban], "stages": stages, "own": own, "turn": TURN.get(words.get("tilt"), 1.0), "v": v,
            "parts": parts, "none": zero and amount != "more" and not use, "fuse": fuse,   # (the member's kinds lift a filed share of 0)
            "lend": lend, "lend_at": cards if lend else []}   # (release 1.2: the kinds whose own looks are offered in their place;
    #                                                        the member's own templates that show them, by their wrapper names)


def style_look(plan, rec, say, log=None, g4=None):
    """the look and the say of this pass's treatments, in the ORDER OF SAY (above) -> {"kind": character | house | user, "q": the
    density (None: round two's), "fill", "use": the member's kinds, "lead": the style's, "ban": the kinds never added (its own
    devices, its filed never the member did not lift), "stages": the cycle of its stages (None: the plan's colours'), "own": the
    cards stand on its own stage, "turn": its tilt factor, "v": the keys every pick of the pass carries, "parts": whose say was
    followed (rec["say"], hf/photofx.json, the log), "none": its filed share of 0, not lifted, "lend": the kinds the style's own
    templates alone keep out whose own looks are offered in their place (release 1.2; generation 4 only)}. A style whose look cannot be read:
    said, and the studio's own look (the member's words and the filed notes still count)"""
    try:
        return _look(plan, rec, say, log, g4=g4)           # (g4: the pass's generation - None: the switch's)
    except Exception as e:                                 # noqa: BLE001 - never a failed pass: the studio's own look
        if log:
            log(f"[photofx] WARNING the style's look could not be read ({type(e).__name__}: {e}) - the studio's own look")
        try:
            return _look(plan, rec, say, None, "house")
        except Exception:                                  # noqa: BLE001
            return {"kind": "house", "q": None, "fill": False, "use": [], "lead": [], "ban": [], "stages": None, "own": False,
                    "turn": 1.0, "v": {}, "parts": [], "none": False, "fuse": []}


# ------------------------------------------------------------------ the chooser
def _texty(p):
    """a pick that puts text on the frame (a number, a name, labels, a caption)"""
    return p.get("type") in ("bignum", "nametag", "chip", "title", "namebar") or bool(p.get("text"))


def _capname(p):
    """a pick's caption (the words under a frame / print / circle, a title's own), folded for comparing; '' = none"""
    t = p.get("text")
    return str(t.get("cap") or "").casefold() if isinstance(t, dict) else ""


def _kin(p):
    """the look "twice running" also compares: a two-up made of prints is a print; (2026-12-06, release 1.1) a frame wearing one of
    its own looks is that look ("frame-side", "frame-tone", "frame-bed"; release 1.3: "frame-room"): a split screen, a toned
    photo, a photo on its own soft copy and a photo in a drawn room are not a framed card twice"""
    v = p.get("v")
    if _beats4(p):                                     # (2026-12-07, release 2.0) a text beat: its kind ("numeral", "stamp")
        #                                                (repair 1: only beats _beats4 reads; any other: the own kind)
        return p["beats"]["kind"]
    if _dressed(p):
        return "frame-" + v["dress"]
    return "print" if p.get("type") == "twoup" and isinstance(v, dict) and v.get("style") == "prints" else p.get("type")


def _beats4(p):
    """(repair 1, 2026-12-07) a pick's text beats as the chooser reads them -> its "beats" dict, or None when it cannot be read:
    not a dict, a kind that is not a row of BEAT_TABLE4, a list that is empty or holds an entry that is not a dict with a number
    "t", or an "out" that is neither null nor a number. A hand or fixed pick is written by hand and can carry any of these; such
    a pick is weighed as a pick WITHOUT beats (its own kind, its shown time, its cut), as main weighs it. Before this, first4,
    last4 and _kins indexed it as it came, and one such hand pick raised out of the pass: every photo of the video plain"""
    b = p.get("beats") if isinstance(p, dict) else None
    if not isinstance(b, dict) or not isinstance(b.get("kind"), str) or b["kind"] not in BEAT_TABLE4:
        return None
    lst = b.get("list")
    if not isinstance(lst, list) or not lst:
        return None
    for x in lst:
        if not isinstance(x, dict) or isinstance(x.get("t"), bool) or not isinstance(x.get("t"), (int, float)):
            return None
    out = b.get("out")
    if out is not None and (isinstance(out, bool) or not isinstance(out, (int, float))):
        return None
    return b


def _kins(p):
    """(2026-12-07, release 2.0) the kinds a pick stands for beside another beat (V1, V2): a numeral is the chip and the big
    number too, a stamp the title too - one device each (BEAT_TABLE4's "kins"); any other pick its own kind alone, as before"""
    b = _beats4(p)
    row = BEAT_TABLE4[b["kind"]] if b else None
    return set(row["kins"]) if row else {_kin(p)}


def _dressed(p):
    """(2026-12-06, release 1.1) a frame pick that wears one of the frame's own looks (v["dress"] in DRESS_IDS4)"""
    return p.get("type") == "frame" and isinstance(p.get("v"), dict) and p["v"].get("dress") in DRESS_IDS4


def _tagname(p):
    t = p.get("text")
    return str(t.get("name") or "").casefold() if p.get("type") in ("nametag", "namebar") and isinstance(t, dict) else ""


_sure = {}


def _face_check(path, box):
    """the tracker's better finder on the picture -> is there a face on the still picker's box [x, y, w, h] (source px), and is
    it the picture's only person (no second sure face FACE_OTHER times as wide or more)? Raises when it cannot look (no such
    finder on this PC, a picture PIL cannot read)"""
    import numpy as np
    from PIL import Image, ImageOps
    from studio.talkfx import track as TK
    with Image.open(path) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        k = min(1.0, FACE_SHORT / float(max(1, min(im.size))))
        if k < 1.0:
            im = im.resize((max(2, int(round(im.size[0] * k))), max(2, int(round(im.size[1] * k)))))
        a = np.asarray(im)
    ff = TK.FaceFinder(a.shape[1], a.shape[0])
    if ff.engine != "yunet":                               # (its Haar fallback is the finder being doubted: no second opinion)
        raise RuntimeError("no second face finder on this PC")
    x, y, w, h = box
    hits = [(cx / k, cy / k, dw / k) for cx, cy, dw, sc in ff.detect(a) if sc >= FACE_SURE]
    own = [q for q in hits if x <= q[0] <= x + w and y <= q[1] <= y + h and 0.4 <= q[2] / max(w, 1.0) <= 2.5]
    if not own:
        return False
    me = max(own, key=lambda q: q[2])                      # the face on the box. Any OTHER sure face as near the camera - beside
    return not any(q is not me and q[2] >= FACE_OTHER * me[2]                 # the box or inside it (two people cheek to cheek
                   and ((q[0] - me[0]) ** 2 + (q[1] - me[1]) ** 2) ** 0.5 > 0.5 * max(q[2], me[2])   # under one wide box) - is
                   for q in hits)                          # a second person; a second box on the same face lies on its centre


def face_sure(path, info):
    """is the picture's one face a real face? The still picker's box (picture_info "faces": Haar) CONFIRMED by the tracker's
    better finder (YuNet, talkfx.track.FaceFinder): a detection of FACE_SURE or more whose centre lies in that box, 0.4-2.5 x as
    wide - and no second face (in that box or elsewhere), FACE_OTHER times as wide or more. -> True / False, or None when it could not look (no box, no such file, no such finder on this PC, any error): a face
    treatment is then not offered and nothing is kept. Remembered per file (size + time) and box for this run."""
    box = ((info or {}).get("faces") or [None])[0]
    try:
        box = tuple(float(v) for v in box[:4])
        st = os.stat(path)
        key = (os.path.abspath(path), st.st_size, int(st.st_mtime), box)
    except (OSError, TypeError, ValueError):
        return None
    if len(box) < 4:
        return None
    if key not in _sure:
        try:
            _sure[key] = bool(_face_check(path, box))
        except Exception:                                  # noqa: BLE001 - it could not look: not confirmed, asked again next run
            return None
    return _sure[key]


def _sure_keep(root, rel, sure):
    """keep a confirmation with the picture's cached facts (projects/<slug>/pic_info.json, stillmotion.info_for's file - the entry
    goes when the file changes): the render, a later export and another PC that gets the project folder see the same answer"""
    import threading
    from studio import stillmotion as SM
    cf = os.path.join(SM._main_root(str(root or "")), "pic_info.json")
    try:
        with open(cf, encoding="utf-8") as f:
            cache = json.load(f)
        hit = cache.get(str(rel).replace("\\", "/")) if isinstance(cache, dict) else None
        if not isinstance(hit, dict) or hit.get("face_sure") is bool(sure):
            return
        hit["face_sure"] = bool(sure)
        tmp = cf + f".{os.getpid()}.{threading.get_ident()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f, separators=(",", ":"))
        os.replace(tmp, cf)
    except (OSError, ValueError):                          # a read-only project, no facts file: the answer is used, not kept
        pass


def _built_before(shots, root):
    """(generation 4, 2026-12-06) a part of THIS video was built before this generation picked it -> True. Read from the parts'
    folders (projects/<slug>_pK): a part with a built page (hf/index.html) whose plan.json carries the record without this
    generation's "gen" - a lower one (an earlier chooser picked the video, with a pick in this part or not), or none at all (the
    earlier chooser's video gate left the whole video plain and stamped nothing). A part counts only when at least half of its
    shots are this plan's shots as they stand (apart from start, move and treatment): the folders an OLDER plan of the same
    name left behind say nothing about this one. Such a video is generation 3's: assign runs its pass as generation 3, look and
    all (REPAIR 2, 2026-12-06 - main's code on main's input: one look a video, a part built again or built late gets what
    generation 3 gives it). Every generation-4 pass that is free to pick stamps its "gen" at once, so a part this generation
    built is never read as an older one, a pass that died too. The way to have such a video picked by generation 4: its
    record's "gen" set to this generation's, and the whole video rendered again"""
    from studio import stillmotion as SM
    G = gen_now()
    main = os.path.normpath(SM._main_root(str(root or "")))
    parent, base = os.path.dirname(main), os.path.basename(main)
    if not base:
        return False
    try:
        names = sorted(n for n in os.listdir(parent or ".") if re.fullmatch(re.escape(base) + r"_p\d+", n))
    except OSError:
        return False
    strip = lambda d: {k: v for k, v in d.items() if k not in ("start", "end", "movement", "photofx", "drain") and not str(k).startswith("_")}
    #                                                      (2026-12-07, the grey drain: its key "drain" is studio/drain.py's - left out too)
    mine = {s.get("id"): strip(s) for s in shots}          # (a page build has set "end" and its own "_" marks on the shots: left out)
    for name in names:
        if not os.path.isfile(os.path.join(parent, name, "hf", "index.html")):
            continue                                       # (sliced, never built: nothing of it was shown yet)
        try:
            with open(os.path.join(parent, name, "plan.json"), encoding="utf-8") as f:
                pp = json.load(f)
        except (OSError, ValueError):
            continue
        prec = pp.get("photofx") if isinstance(pp, dict) else None
        if not isinstance(prec, dict) or prec.get("v") != 1 or isinstance(prec.get("v"), bool):
            continue
        g = prec.get("gen")
        if isinstance(g, int) and not isinstance(g, bool) and g >= G:
            continue                                       # (this generation built it)
        theirs = [ps for ps in pp.get("shots") or [] if isinstance(ps, dict)]
        same = sum(1 for ps in theirs if ps.get("id") in mine and mine[ps.get("id")] == strip(ps))
        if theirs and 2 * same >= len(theirs):
            return True
    return False


def _plain_all(shots, regs, reg, plan, code):
    """(generation 4, 2026-12-06) the record's "plain" of a pass that adds nothing on purpose (the member's "none", a style's
    filed share of 0): the one reason `code` for every full-frame still that shows no designed beat (the counting rule: a
    template, a text of its own, a held text, a pick)"""
    from studio import stillmotion as SM
    held = SM.held_text(shots, reg, plan)
    out = {}
    for j, (s, r) in enumerate(zip(shots, regs)):
        if not SM.full_still(s, r) or s.get("kind") == "card":
            continue
        if isinstance(s.get("photofx"), dict) or s.get("template") or SM.has_text(s) or j in held:
            continue
        out[str(s.get("id"))] = code
    return out


def assign(shots, reg, plan, root, words=None, info_of=None, repick=True, fixed=(), log=None, face_of=None):
    """the treatment chooser: write "photofx" on the photos that get one -> how many shots carry a treatment after the pass. It
    runs AFTER the fetch (the picture must exist), beside the still-move picker (slice, render_parts, hf_build). The chooser's
    own picks ("by") are dropped and picked again (repick=False: kept as frozen unless the shot is no longer a bare photo, none
    added - a render part plays the whole video's picks); a hand pick (no "by") and the picks of `fixed` shot ids (parts not
    built again) are kept and counted as neighbours, so every rule holds across fixed + new picks. words = words.json's words
    (None: read from the main project); info_of(sources entry) -> stillmotion.picture_info (default: info_for on the file);
    face_of(sources entry, its info) -> the picture's one face is a real face (default: face_sure on the file, kept with the
    picture's facts; pictures a caller describes itself - info_of given - are taken at their word). A plan whose picks an EARLIER
    generation made (GEN) is treated as repick=False - its OWN picks: the shots handed over that are not fixed and the plan's own
    shots (the assembly line slices before the fetch, so its plan.json has no picks and no "gen"; the parts it built are fixed).
    An older record with no pick of its own takes back what an earlier generation picked in the video's parts (_lend) - frozen.
    Returns 0 and touches nothing when the switch is off, the plan has no record {"v": 1}, no motion, no clean cuts, or the old
    still cycle. Deterministic. With the image engine (flags.imgengine(): generation GEN4) the gates, the budget and the passes
    are generation 4's (the module's GENERATION 4 note) and the record gets "plain"; a plan an earlier generation picked stays
    frozen, as above, and a video generation 3 began (a part built or picked) is picked by generation 3 (REPAIR 2)."""
    plan = plan if isinstance(plan, dict) else {}
    if not on():
        return 0
    rec = plan.get("photofx")
    if not isinstance(rec, dict) or rec.get("v") != 1 or isinstance(rec.get("v"), bool):
        return 0
    if not plan.get("motion") or plan.get("cuts_only") is not True:
        return 0
    if str(plan.get("still_moves") or "doc_calm").lower() == "cycle":
        return 0
    from studio import stillmotion as SM
    reg = reg if isinstance(reg, dict) else {}
    fixed = set(fixed or ())
    regs = [reg.get(str(s.get("id"))) for s in shots]
    regs = [r if isinstance(r, dict) else {} for r in regs]
    G = gen_now()                                          # (2026-12-06) the generation of THIS pass: GEN4 with the image engine
    G4 = G >= GEN4
    gen = rec.get("gen")
    if G4 and gen == GEN and isinstance(gen, int) and not isinstance(gen, bool) and os.path.isfile(
            os.path.join(SM._main_root(str(root or "")), "assembly", "state.json")):
        G, G4 = GEN, False                                 # (REPAIR 3, 2026-12-06) an assembly-line video generation 3 stamped (its
        #                                                    resume slice did): every part built after it is picked by generation 3,
        #                                                    as on main - frozen, its later parts stayed plain. Before "none" too:
        #                                                    the member's "none" there stamps 3, as main does
    older = not (isinstance(gen, int) and not isinstance(gen, bool) and gen >= G)
    asked = repick                                         # (the caller's own wish: a render part's picks are kept by it)
    say = member_say(rec, log)                             # (v4) the member's words for THIS video - "none": the chooser's picks go
    if say["amount"] == "none":                            # (before the frozen rule: an older video too), none added
        for s in shots:
            if picked(s.get("photofx")) and s.get("id") not in fixed:
                s.pop("photofx")
        rec["gen"] = G
        rec["say"] = ["your words for this video (amount none)"]
        if G4:                                             # (2026-12-06) every still left plain has its reason
            rec["plain"] = _plain_all(shots, regs, reg, plan, "member_none")
        else:
            rec.pop("plain", None)                         # (a generation-4 note: never left stale by generation 3)
        if log:
            log("[photofx] whose say: your words for this video (amount none) - no photo treatment added")
        return sum(1 for s in shots if isinstance(s.get("photofx"), dict))
    own = [s for s in shots if s.get("id") not in fixed] + [s for s in plan.get("shots") or [] if isinstance(s, dict)]
    seen = {}                                              # (2026-12-06, REPAIR 2: what _lend met in the video's parts)
    if repick and older and not any(picked(s.get("photofx")) for s in own):
        lent = _lend(shots, reg, root, fixed, seen)        # (an assembly-line video: its picks live in its parts' plan.json)
        if lent and log:
            log(f"[photofx] {lent} treatments kept as an earlier version picked them (from the video's parts) - none added")
    built4 = False                                         # (2026-12-06, generation 4) two generations picked this video's parts
    if G4 and repick and older and not (isinstance(gen, int) and not isinstance(gen, bool)) and not any(
            picked(s.get("photofx")) for s in own):        # (every part's picks came back, _lend): it stays as it was rendered
        if seen.get("both"):
            built4 = True
        elif seen.get("early") or _built_before(shots, root):   # (REPAIR 2, 2026-12-06) generation 3 began this video - a part of
            G, G4 = GEN, False                             #  it built or picked before the image engine: THIS pass is generation
            if log:                                        #  3's, its look too (style_look g4) - one generation a video
                log(f"[photofx] this video was built before the image engine: generation 3 picks it, in the studio's own look (one "
                    f"look a video) - to have the image engine pick it, set \"gen\" to {GEN4} in its plan.json \"photofx\" record "
                    f"and render the whole video again")
    if repick and older and (any(picked(s.get("photofx")) for s in own)   # (its OWN picks: a built part's - fixed - are not, and
                             or (isinstance(gen, int) and not isinstance(gen, bool)) or built4):   # the assembly line's plan.json has none -
        repick = False                                     # or the record of an EARLIER chooser that picked none) - frozen
    for s, r in zip(shots, regs):                          # the chooser's own picks: picked again (a render part: kept)
        if picked(s.get("photofx")) and s.get("id") not in fixed:
            if repick or not (_still(s, r) and not s.get("template") and not s.get("overlays")):
                s.pop("photofx")
    count = lambda: sum(1 for s in shots if isinstance(s.get("photofx"), dict))
    if not repick:
        if asked and log and (say["use"] or say["amount"]):   # (v4: an older video keeps its picks - the member's words wait, said)
            if G4:                                         # (2026-12-06, generation 4: one step - a record that says this generation
                log(f"[photofx] your words for this video wait: an earlier version picked its photos (\"gen\" under {G}) - set "   # is picked)
                    f"\"gen\" to {G} in its plan.json \"photofx\" record and render again")
            else:
                log(f"[photofx] your words for this video wait: an earlier version picked its photos (\"gen\" under {G}) - delete its "
                    f"picks that carry \"by\" and the record's \"gen\" (on the assembly line: in its parts' plan.json too) and render again")
        return count()
    if G4:
        rec.pop("plain", None)                             # (2026-12-06) written again by every generation-4 pass that picks
        rec["gen"] = G                                     # (REPAIR 2) stamped at once: a pass that dies (slice and render_parts
        #                                                    catch it) leaves parts that are this generation's, picked again next time
    n = len(shots)
    stills = [_still(s, r) for s, r in zip(shots, regs)]
    P = sum(stills)
    few = n < 3 or P < MIN_STILLS                          # the video gate (1): too few photos
    if G4:
        few = P < 1                                        # (2026-12-06, generation 4: one photo is enough - in a clip-led video
        #                                                    each photo is an event)
        if few:                                            # (no photo yet: stamped all the same - a part built from this pass is
            rec["gen"] = G                                 #  this generation's, never read as an older one by _built_before)
    if few:
        return count()
    look = style_look(plan, rec, say, log, g4=G4)          # (v4) the style's own look, in the order of say (style_look)
    LV, TURN_ = look["v"], look["turn"]
    FILL = look["fill"]
    if look["none"]:                                       # (the style files a share of 0, the member's words ask no "more")
        rec["gen"] = G
        rec["say"] = look["parts"]
        if G4:                                             # (2026-12-06) every still left plain has its reason
            rec["plain"] = _plain_all(shots, regs, reg, plan, "style_none")
        else:
            rec.pop("plain", None)
        if log:
            log(f"[photofx] whose say: {'; '.join(look['parts'])} - no photo treatment added")
        return count()
    if words is None:
        try:
            with open(os.path.join(SM._main_root(str(root or "")), "words.json"), encoding="utf-8") as f:
                words = json.load(f)["words"]
        except Exception:                                  # noqa: BLE001 - no transcript: no text, the treatments without it
            words = []
    ws = _clean(words)
    wst = [w["s"] for w in ws]
    in_order = all(wst[k] <= wst[k + 1] for k in range(len(wst) - 1))
    LANG4 = _lang4(root, words) if G4 else None            # (2026-12-07, release 2.0) the video's own language: a stamp is English only

    def near(lo, hi):
        """the words around a span (0.5 s each side + the word after it, for a number's unit)"""
        if not in_order:
            return ws
        return _Words(ws[bisect.bisect_left(wst, lo - 0.5):bisect.bisect_left(wst, hi + 0.5) + 2])

    if face_of is None and info_of is not None:            # pictures the caller describes itself (a test, a dry run): at their word
        face_of = lambda r_, q: True
    elif face_of is None:
        def face_of(r_, q):                                # the file itself: confirmed once, the answer kept with its facts
            if isinstance(q.get("face_sure"), bool):
                return q["face_sure"]
            rel = str(r_.get("file") or "")
            sure = face_sure(os.path.join(str(root or ""), rel), q)
            if sure is not None:
                _sure_keep(root, rel, sure)
            return bool(sure)
    told4 = info_of is not None                            # (2026-12-06, release 1.1, round 3) the caller describes its pictures
    info_of = info_of or (lambda r_: SM.info_for(root, r_["file"]))
    infos = {}
    real = {}

    def face_ok(i):
        """the photo's one face is a real face (asked once a file, and last: only a photo that passed the cheap gates)"""
        f = regs[i].get("file")
        if f not in real:
            try:
                real[f] = bool(face_of(regs[i], info_i(i) or {}))
            except Exception:                              # noqa: BLE001 - cannot tell: no face treatment
                real[f] = False
        return real[f]

    def info_i(i):
        f = regs[i].get("file")
        if not f:
            return None
        if f not in infos:
            try:
                v = info_of(regs[i])
            except Exception:                              # noqa: BLE001 - not a picture this PC can read: plain
                v = None
            infos[f] = v if isinstance(v, dict) and _f(v.get("w")) > 0 and _f(v.get("h")) > 0 else None
        return infos[f]

    greys = {}

    def grey4(i):
        """(2026-12-06, release 1.1, round 3) the photo has little colour of its own, so a toned photo takes nothing from it:
        measured once a file from the file itself (photofx_draw.colour_of at most TONE_GREY - an archive print, never a colour
        photo); a picture the caller describes itself (info_of given: a test) is taken at its word - its "colour", none named:
        grey. A file that cannot be read: not grey (no toned photo)"""
        f = regs[i].get("file")
        if f not in greys:
            if told4:
                greys[f] = _f((info_i(i) or {}).get("colour")) <= PD.TONE_GREY
            else:
                try:
                    greys[f] = PD.colour_of(os.path.join(str(root or ""), str(f or ""))) <= PD.TONE_GREY
                except Exception:                      # noqa: BLE001 - unreadable: never toned
                    greys[f] = False
        return greys[f]

    starts = [_f(s.get("start")) for s in shots]
    total = max([starts[-1]] + [w["e"] for w in ws])
    ends = starts[1:] + [total]                            # a shot ends where the next one starts
    length = lambda i: ends[i] - starts[i]
    exb = [_beat(s) for s in shots]
    held = SM.held_text(shots, reg, plan)
    from studio import stylekeys as SK
    cutg = SK.cut_grammar(plan, shots, log=None)
    tpls = [j for j, s in enumerate(shots) if s.get("template")]
    p14 = {}

    def own_gfx(s):
        if s.get("template") or s.get("overlays") or s.get("card") or s.get("layout") or s.get("url") or s.get("burn"):
            return True
        if s.get("transition") and s.get("transition") != "cut":
            return True
        return bool(s.get("movement")) and not SM.picked(s.get("movement"))

    def plain14(i):
        """PLAIN rules 1-4: not a bare photo / a graphic of its own / no or a document picture / a held text over it"""
        if i not in p14:
            info = info_i(i) if stills[i] else None
            p14[i] = bool(not stills[i] or own_gfx(shots[i]) or info is None or info.get("kind") == "document"
                          or (exb[i] == "document" and not G4) or i in held)
        return p14[i]

    def inset(j):
        s, r = shots[j], regs[j]
        return bool(s.get("kind") in ("video", "image", "screenshot") and r.get("file") and r.get("kind") != "video"
                    and SM.layout_of(s, r) == "inset")

    def graphic(j):
        s = shots[j]
        return bool(s.get("template") or s.get("kind") == "card" or SM.has_text(s) or inset(j))

    def texted(j):                                         # (v4) a graphic ONLY through the planner's text on it (R5a)
        s = shots[j]
        return bool(SM.has_text(s) and not (s.get("template") or s.get("kind") == "card" or inset(j)))

    def soft_in(s):
        return bool((s.get("transition") and s.get("transition") != "cut") or s.get("burn"))

    lim = {}                                               # (v4, the fill) shot -> the only kinds it may take (R5a / R8)

    def plain59(i):
        """PLAIN rules 5-9: graphic neighbours / a neighbour without a file / the edges / the length / the cuts. With the fill (v4) a
        neighbour that is a graphic only through the planner's text leaves a text-free kind (R5a: the spot alone before it), and a
        shot of LEN_FILL-3 s takes a text-free kind (R8)"""
        if i == 0 or i >= n - 1 or starts[i] < START_MIN:
            return True
        if any(j < i and starts[i] - starts[j] <= REACH for j in tpls):
            return True
        if graphic(i - 1) or graphic(i + 1):
            if not FILL or any(graphic(j) and not texted(j) for j in (i - 1, i + 1)):
                return True
            lim[i] = ("spot",) if texted(i + 1) else TFREE     # (an opaque card runs 0.05 s into the next shot: never before a text)
        if not regs[i - 1].get("file") or not regs[i + 1].get("file"):
            return True
        if not LEN_MIN <= length(i) <= LEN_MAX:
            if not (FILL and LEN_FILL <= length(i) < LEN_MIN):
                return True
            lim[i] = lim.get(i, TFREE)
        if not SK.entry(plan, cutg, shots[i], i)[0] or not SK.entry(plan, cutg, shots[i + 1], i + 1)[0]:
            return True
        return soft_in(shots[i + 1])

    gate4 = {}                                             # (2026-12-06, generation 4) shot -> the hard reason that keeps it plain
    notext4 = set()                                        # ... and the shots too short for any text (a caption too)

    def empty4(j):
        """(generation 4) the page builder draws no picture of shot j's own and holds a neighbour's over it instead
        (hf_build._no_empty_cards, which runs AFTER the chooser): a footage shot whose search found nothing and that has no card
        of its own, a card shot with no card to read. (A card whose words are all blank is held too: not told here)"""
        s_ = shots[j]
        if isinstance(s_.get("card"), dict):
            return False
        if s_.get("kind") == "card":
            return not s_.get("template")
        return not regs[j].get("file")

    def plain59_4(i):
        """generation 4's PLAIN rules 5-9, the hard ones only -> True = plain (gate4[i] says why). A shot that may take only some
        kinds gets them in lim[i]: a line he reads (a "document" beat) a see-through line of its words, the first and the last
        shot a see-through type (no opaque card at a video's edge), a shot under LEN_MIN a text-free kind with no caption, one
        over LEN_CARD4 no opaque card"""
        allowed = set(TYPES)
        if exb[i] == "document":
            allowed &= {"chip", "title"}
        if i == 0 or i >= n - 1:
            allowed &= set(SEE)
        if any(j < i and starts[i] - starts[j] <= REACH for j in tpls):
            gate4[i] = "template_reach"                    # (tplsync holds an item up to REACH past its template. The review,
            return True                                    #  2026-12-06: the page may also hold a LONG template past its end, when
            #                                                an item of it is said late. Only the page builder knows that: it marks
            #                                                the shot "_held" and photofx_draw then draws no treatment there. A
            #                                                rule here - every photo in the 8 s after any template's end - shut
            #                                                7 photos of the test video for a hold that happens on none of them)
        if (i > 0 and empty4(i - 1)) or (i + 1 < n and empty4(i + 1)):
            gate4[i] = "no_footage_next"                   # (the review, 2026-12-06: generation 3's rule kept - the page holds
            return True                                    #  this photo over the empty shot, or draws it with the empty shot's
            #                                                element: its treatment would never be drawn, or end with no cut)
        if not LEN_MIN4 <= length(i) <= LEN_MAX4:
            gate4[i] = "length"
            return True
        hard = bool(SK.entry(plan, cutg, shots[i], i)[0])
        if hard and i + 1 < n:                             # (the next shot too: a treatment is opaque until its cut)
            hard = bool(SK.entry(plan, cutg, shots[i + 1], i + 1)[0]) and not soft_in(shots[i + 1])
        if not hard:
            gate4[i] = "soft_cut"
            return True
        if length(i) < LEN_MIN:
            allowed &= set(TFREE)
            notext4.add(i)
        if length(i) > LEN_CARD4:
            allowed -= set(CARD)
        if not allowed:                                    # (a read line under LEN_MIN: its words need the time)
            gate4[i] = "length"
            return True
        if allowed != set(TYPES):
            lim[i] = tuple(t for t in TYPES if t in allowed)
        return False

    surv = [i for i in range(n) if not plain14(i) and not (plain59_4(i) if G4 else plain59(i))]
    if not G4 and len(surv) < MIN_CANDS:                              # the video gate (2): too few candidates
        return count()
    cands = [i for i in surv if shots[i].get("id") not in fixed and shots[i].get("photofx") is None]
    fk = [bool(SM.full_still(s, r)) and s.get("kind") != "card" for s, r in zip(shots, regs)]   # (2026-12-06, generation 4) every
    #                                                        full-frame still kind: photos, photos on clip shots, screenshots drawn full
    run_pos, run_len = [0] * n, [0] * n                    # 1-based place in / length of the run of photos in a row
    i = 0
    while i < n:
        j = i
        while j < n and (fk[j] if G4 else stills[j]):
            j += 1
        for k in range(i, j):
            run_pos[k], run_len[k] = k - i + 1, j - i
        i = max(j, i + 1)
    from studio import photofx_draw as PD
    from studio.gtaui import rand
    seed = rec.get("seed") if isinstance(rec.get("seed"), str) and rec.get("seed") else None
    seed = seed or _seed(os.path.basename(SM._main_root(str(root or ""))))     # (a hand record {"v": 1}: from the main slug)
    BEATS4 = G4 and say["amount"] != "fewer"               # (2026-12-07, release 2.0) text beats: generation 4, never "fewer"
    WAY4 = (LV.get("move") or {}).get("way") if isinstance(LV.get("move"), dict) else None   # (release 2.0) the style's way in
    never = set(say["never"]) | set(look["ban"])           # (v4) the record's never (member_say: checked) + the kinds its own
    #                                                        devices show and its filed never the member did not lift
    LEND4 = "frame" in (look.get("lend") or ())            # (2026-12-06, release 1.2) the frame is kept out only because the style's
    #                                                        own templates show the framed card: its looks are offered as picks of
    #                                                        their own, the card never (_look; options(), take4)
    LEND_AT4 = set(look.get("lend_at") or ()) if LEND4 else set()   # (release 1.2) a member's own templates that show the framed
    #                                                        card, by their wrapper names: V3 keeps a lent look off a shot beside one
    OWN4 = PD._own_stage(plan) if LEND4 and look.get("own") else None   # (release 1.2, repair 1) the style's own stage a lent
    #                                                        look stands on (v["own"]): the drawer washes a bed toward its colour
    #                                                        and may change the ink there - lent4 measures the words on it
    runs = _runs(ws)
    nocap = plan.get("caption_words") is not None          # long subtitle lines: no caption under a frame / print
    pair_ok = lambda q: q["w"] >= 760 and q["h"] >= 480 and 0.7 <= q["w"] / q["h"] <= 2.4
    fname = lambda r_: str(r_.get("file") or "").replace(chr(92), "/").lower()

    stg = [g for g in (look["stages"] or PD.stages(plan)) if g == "dark" or g not in never] or ["dark"]   # the stages its style's ink
    #                                                        (v4) / this plan's colours carry, dark first
    if len(stg) == 3 and rand(seed, "stage") >= 0.5:
        stg = [stg[0], stg[2], stg[1]]
    n_sec = max(1, min(SECTION_MAX, int(total / SECTION_S + 0.5)))           # equal sections, a stage each, in turn - from the seed,
    stage_of = lambda i_: stg[min(n_sec - 1, int(starts[i_] * n_sec / total)) % len(stg)] if total > 0 else "dark"   # the video's
    #                                                        length and the shot's start only: slice, a re-pick and a page agree
    bar_gate = lambda i_, q: (exb[i_] == "name" and length(i_) >= 3.5 and q.get("subject_by") == "face"
                              and len(q.get("faces") or []) == 1 and _f(q.get("face_share")) >= BAR_FACE_MIN and face_ok(i_))
    turn = {}                                              # each name's turn, in video order: the name tag card, then the name bar
    for i_ in surv:
        if bar_gate(i_, info_i(i_)):
            nm_ = _name(shots[i_], runs, starts[i_], ends[i_])
            if nm_ and nm_[0].casefold() not in turn:
                turn[nm_[0].casefold()] = "bar" if len(turn) % 2 else "card"

    ends_name = {r_.get("j") for r_ in runs}               # (the word each said name ends on)

    def after_name(t):
        """the number said at t comes directly after a name ("Nordhavn 120", "Oyster 885"): a part of the name, no figure"""
        k = bisect.bisect_left(wst, t - 0.006) if in_order else 0
        return k > 0 and k - 1 in ends_name and ws[k - 1]["w"].rstrip("\"')]")[-1:] not in _SENT

    def options(i, relax=False):
        """the fitting treatments of candidate i, best first - each already drawn dry with the real picture's numbers (relax:
        generation 4's bare-run pass - a text-free kind is lifted to FIT_MIN)"""
        s, r, info = shots[i], regs[i], info_i(i)
        sid = s.get("id")
        w, h = float(info["w"]), float(info["h"])
        asp = w / h
        beat = SM.beat_of(s, r, info)
        lowres = SM.guard_amp({"move": "still_push_drift"}, (w, h)) < SM.LOW_RES
        face = _f(info.get("face_share")) >= 0.10
        t0, t1, ln = starts[i], ends[i], length(i)
        by = near(t0, t1)
        deep = run_pos[i] >= 3
        sharp = asp >= 1.7 and not lowres                  # a sharp 16:9 photo stays full frame
        why = f"{beat} beat, still {run_pos[i]} of a run of {run_len[i]}, fit "
        sign = -1.0 if rand(seed, sid, "tilt") < 0.5 else 1.0
        sign = sign * TURN_ + 0.0                          # (v4) its style's tilt (none 0, loose 1.6; + 0.0: never a -0.0)
        out = []

        def offer(typ, score, v, text=None, pair=None, info_b=None, pile=None, beats=None):
            if i in lim and (typ not in lim[i] or (text and (not G4 or i in notext4))):   # (v4: a shot the fill freed takes only its text-free kinds)
                return False
            if G4 and text and typ in SEE and ln - _f(text.get("at")) > TEXT_HOLD4 and beats is None:
                return False                               # (2026-12-06, generation 4: a see-through text stays from its word to the
                #                                            cut - one said early in a long shot would stand long after its words)
            if FILL and not text and score < FIT_MIN and run_pos[i] >= 2 and (   # (v4 the picture rule: deep in a run of photos)
                    (typ == "frame" and not face and (deep or not sharp)) or (typ == "print" and (asp < 1.2 or lowres or deep))
                    or typ in ("stack", "spot", "circle")):
                score = FIT_MIN
            if G4 and not text and score < FIT_MIN and typ in TFREE:   # (2026-12-06, generation 4) the lift of a text-free kind:
                if typ not in CARD and ln > LIFT_LEN4:
                    score = FIT_MIN                        # a long photo: a see-through kind (the photo keeps its move under it)
                elif (relax or MODE4 == "clip") and (typ not in CARD or ln <= LEN_MAX):
                    score = FIT_MIN                        # a clip-led video's photo - an event -, a bare run past RUN_SOFT4: a card
                    #                                        too, but never on a photo over LEN_MAX (a card that fits badly is one
                    #                                        entrance and then stands still)
            if (typ in never and not (LEND4 and typ == "frame")) or score < FIT_MIN:
                return False                               # (release 1.2: a lent frame is offered only to be dressed - the frame
                #                                            block below keeps its looks and drops the card, LEND4)
            score += USE_FIT * (typ in look["use"] or (typ == "twoup" and v.get("style") == "prints" and "prints" in look["use"]))
            score += LEAD_FIT * (typ in look["lead"])     # (v4: the member's kinds, the style's leads - after FIT_MIN)
            if G4 and typ in SEE and ln > LONG4:
                score += LONG_FIT4                         # (2026-12-06, generation 4: a long photo leans to a timed see-through layer)
            v = dict(v)
            if typ in STAGED and look["own"]:              # (v4: on the style's own stage - never recoloured, no stage key)
                v["own"] = 1
            elif typ in STAGED and stage != "dark":        # (its section's stage, written into the pick: a page needs nothing else)
                v["stage"] = stage
            v.update(json.loads(json.dumps(LV)))           # (v4: the style's own look - NEW keys, every pick of the pass)
            pick = {"type": typ, "by": why + str(score), "fit": score, "v": v}
            if text:
                pick["text"] = text
            if beats is not None:                          # (2026-12-07, release 2.0) before the dry layout: the drawer's own
                pick["beats"] = beats                      # refusals of a beat pick count
            if pair:
                pick["pair"] = pair
            if pile:
                pick["pile"] = pile
            try:
                PD.layout(pick, info, info_b, move=s.get("movement"), dur=ln)
            except Exception:                              # noqa: BLE001 - PhotoFxSkip (too small, no room ...): not offered
                return False
            out.append(pick)
            return True

        stage = stage_of(i)

        def beat4(kind, found, score, text):
            """(2026-12-07, release 2.0) offer a text-beat pick of `kind` (BEAT_TABLE4): its verb, its exit from the words
            (beat_out) - none when it could not be read BEAT_READ4 before it leaves -> True when offered"""
            row = BEAT_TABLE4[kind]
            lst = found["list"]
            b_ = {"v": BEAT_V, "kind": kind, "verb": row["verb"](found, WAY4), "list": lst,
                  "out": beat_out(ws, lst[-1]["i"], ln, t0)}
            if b_["out"] is not None and b_["out"] < _arrive4(b_) + BEAT_READ4 - 1e-9:
                return False
            return offer(row["type"], score, dict(row["v"]), text, beats=b_)

        def name_cap4(j, inf, cap_):
            """(REPAIR 2, 2026-12-06, generation 4) a caption that may carry a person's name - on a name or quote line, or a name
            he says over the shot written in it while the picture shows a face - is kept only where generation 3's own name rule
            passes for that photo (bar_gate: one face the finder is sure of). Else None: the kind is offered without its caption.
            Generation 4 opens most photos, so a frame or a print under the wrong person's name would no longer be rare. (REPAIR
            3, 2026-12-06) the names are every run said over the shot or up to 0.5 s before it, any length - the caption's own
            window - not _name's one name: two names over one face, a name said just before the cut or a long one were kept;
            and where bar_gate passes, the caption may hold that one name only. (REPAIR 4, 2026-12-06, the owner's rule) no
            name is looked for INSIDE the caption any more: a spoken possessive ("Thomas Edison's") or part of a name ("Edison
            in his lab") was never found there, so the name stayed over a face. Over a picture that shows a face - and on a name
            or quote line - the caption is kept only where bar_gate passes and at most one distinct name is said, whatever the
            caption holds. Over a picture with no face found, the plan's caption stays"""
            if not G4 or not cap_:
                return cap_
            said_ = set()                                  # the distinct names said: every run whose words overlap the window
            for r_ in runs:                                # (its END counts: a name begun 0.6 s before the cut is said there)
                s_ = _f(r_.get("s"), -1.0)
                if _f(r_.get("e"), s_) >= starts[j] - 0.5 and s_ < ends[j] + 0.5:
                    said_.add(tuple(_content(_toks(r_.get("name")))))   # its content words: "Edison's" is "Edison"
            said_.discard(())
            if bar_gate(j, inf) and len(said_) <= 1:
                return cap_
            if exb[j] in ("name", "quote") or (j == i and beat in ("name", "quote")):
                return None
            if inf.get("faces") or inf.get("subject_by") == "face":
                return None
            return cap_

        def dress4(base):
            """(2026-12-06, release 1.1) the frame's own looks, offered right after the frame option `base` that offer() accepted:
            copies of it with v["dress"] set, the same words, its fit less the look's gap (DRESS4), laid out dry like every option
            (one the drawer refuses is not offered). Generation 4 only; take4 never takes one - step D dresses a frame with it"""
            if not G4:
                return
            for d_, under in DRESS4:
                if d_ == "side" and not base.get("text"):
                    continue                           # (a side panel only with its words: every sighting sets words in the
                    #                                    free column, and a bare one read as an unfinished screen on the
                    #                                    test video - an empty column and band of stage)
                if d_ == "tone" and not grey4(i):
                    continue                           # (round 3) a toned photo only where it takes nothing away: a picture with
                    #                                    little colour of its own (PD.TONE_GREY) - never a colour photo
                p_ = json.loads(json.dumps(base))
                p_["v"]["dress"] = d_
                if d_ == "side":                       # (its side: drawn left or right - a rise has no side)
                    p_["v"]["enter"] = "left" if rand(seed, sid, "side") < 0.5 else "right"
                if d_ == "room":                       # (2026-12-07, release 1.3: its near side - the drawer reads "right",
                    p_["v"]["enter"] = "left" if rand(seed, sid, "room") < 0.5 else "right"   # else the left)
                p_["fit"] = max(FIT_MIN, base["fit"] - under)
                p_["by"] = why + str(p_["fit"])
                try:
                    PD.layout(p_, info, None, move=s.get("movement"), dur=ln)
                except Exception:                      # noqa: BLE001 - PhotoFxSkip (it would cut the subject, too small ...): not offered
                    continue
                out.append(p_)

        def lent4(p_):
            """(2026-12-06, release 1.2) a frame option kept where the frame is lent (LEND4): one of its looks, never the card
            itself - and a bed with words only where they read 4.5:1 over its soft copy at its darkest and at its brightest
            (BED_MIX of the stage's ground over a black and over a white pixel). WHY: a bed's words stand on the washed photo
            with no plate; a light ground with a soft dark ink (#D6D6D6 under #1A1A1A) reads 3.8:1 over a black corner of
            the photo, comiclore's #ECECEC under #111111 reads 4.9:1. (Repair 1) The ground and the ink are the ones the
            drawer uses for this pick (PD._skin_stage): its tint on a tint section, the style's own stage colour on its own
            stage, where the ink may change too. The skin's ground alone passed words the page drew at 3.7:1: #ECECEC moved
            toward a red accent. And a stage that shows a vignette gives a lent bed no words: the vignette darkens the soft
            copy toward the shade under a long caption's ends (about a sixth of the way at a 34-character caption's ends:
            #ECECEC under #111111 falls from 4.9:1 to about 3.7:1 there), and that is not measured here"""
            if p_.get("type") != "frame":
                return True
            if not _dressed(p_):
                return False
            sk_ = p_["v"].get("skin")
            if p_["v"]["dress"] != "bed" or not p_.get("text") or not isinstance(sk_, dict):
                return True                                # (no skin: no colour of the style's to measure - never one of the ten rows)
            if "vignette" in sk_:
                return False                               # (repair 1) its words would stand on a darker copy than the one measured
            own_ = OWN4["colour"] if p_["v"].get("own") == 1 and OWN4 else None
            try:
                st_ = PD._skin_stage(sk_, p_["v"].get("stage"), own_)
            except Exception:                              # noqa: BLE001 - PhotoFxSkip (no ink reads on its own stage): no words
                return False
            return PD._worst(st_["ink"], st_["ground"], PD.BED_MIX) >= 4.5

        if 1.2 <= asp <= 2.1 and w >= 1080:
            sc = (45 + 12 * (beat in ("detail", "reveal", "place")) + 12 * lowres + 8 * deep - 15 * face
                  - 10 * (beat == "calm") - 12 * sharp)
            u = rand(seed, sid, "enter")
            v = {"tilt": 1.2 * sign, "enter": "left" if u < 1 / 3 else "right" if u < 2 / 3 else "rise"}
            cap = None if nocap else name_cap4(i, info, caption(s, by, t0, t1, plan, *CAP_LIMITS["frame"]))
            if cap:
                if offer("frame", sc + 10, dict(v), {"cap": cap}):
                    dress4(out[-1])                    # (release 1.1: offer() appended it - out[-1] is the frame just offered)
            if offer("frame", sc, dict(v)):
                dress4(out[-1])
            if LEND4:                                      # (2026-12-06, release 1.2) the style's own templates show the framed card:
                out[:] = [p_ for p_ in out if lent4(p_)]   # its looks stay, the card itself goes (and words a bed cannot carry)
        if 0.6 <= asp <= 1.9 and min(w, h) >= 600:
            sc = 38 + 24 * (asp < 1.2) + 16 * lowres + 10 * (beat in ("name", "quote", "calm")) + 8 * deep - 12 * sharp
            cap = None if nocap else name_cap4(i, info, caption(s, by, t0, t1, plan, *CAP_LIMITS["print"]))
            if cap:
                offer("print", sc + 8, {"tilt": 2.5 * sign}, {"cap": cap})
            offer("print", sc, {"tilt": 2.5 * sign})
        if ((exb[i] == "compare" or (G4 and run_pos[i] >= 2)) and i > 0   # (2026-12-06, generation 4: the second of two stills too)
                and ln >= 4.0 and not plain14(i - 1) and length(i - 1) >= 2.0):
            a, ra, ia = shots[i - 1], regs[i - 1], info_i(i - 1)
            a0, a1 = starts[i - 1], ends[i - 1]
            if fname(ra) != fname(r) and pair_ok(info) and pair_ok(ia) and _same(a, s, runs, ((a0, a1), (t0, t1))):
                lab = (name_cap4(i - 1, ia, caption(a, near(a0, a1), a0, a1, plan, *CAP_LIMITS["twoup"])),
                       name_cap4(i, info, caption(s, by, t0, t1, plan, *CAP_LIMITS["twoup"])))
                text = {"l": lab[0], "r": lab[1]} if lab[0] and lab[1] and not nocap else None   # both labels or none (long
                #                                            subtitle lines: none, as every caption)
                odd = lambda q: not 1.25 <= q["w"] / q["h"] <= 2.1             # (a picture the 820x512 card would cut much of)
                prints = odd(info) or odd(ia) or (stage != "paper" and (plan.get("archive") is True or stage == "tint"))
                looks = ({},) if "prints" in never else (({"style": "prints"}, {}) if prints else ({}, {"style": "prints"}))
                for tx in ((text, None) if text else (None,)):     # its labels on the look it prefers and on the other one (the
                    if sum(offer("twoup", (76 if exb[i] == "compare" else 62) + (8 if tx else 0), look, tx, {"id": a.get("id"), "file": ra.get("file")}, ia)
                           for look in looks):                     # second look: when the first would repeat a neighbour), then without
                        break
        if bar_gate(i, info):                              # a name line over one face: the name tag card or the name bar
            nm = _name(s, runs, t0, t1)
            if nm:
                text = {"name": nm[0], "at": nm[1]}
                share_ = _f(info.get("face_share"))
                if share_ >= 0.02:                         # (the card: a face it can show big)
                    offer("nametag", 82, {}, dict(text))
                if not nocap:                              # the bar leads on every second name, a big face, one the card shows badly
                    sc = 88 if (turn.get(nm[0].casefold()) == "bar" or share_ >= BAR_FACE_BIG or not PD.tag_fit(info)) else 76
                    if not offer("namebar", sc, {"side": "l"}, dict(text)):
                        offer("namebar", sc - 2, {"side": "r"}, dict(text))
        noface4 = not (info.get("faces") or []) and info.get("subject_by") != "face"   # (2026-12-06, generation 4) the still picker
        #                                                    found NO face in this picture: a place, a ship, a thing
        if G4 and NAME_TITLE4 and ln >= 3.5 and beat == "name" and not lowres and not nocap and noface4:
            nm4 = _name(s, runs, t0, t1)                   # (generation 4: a name line over a picture with no face - no tag or bar
            doc4 = info.get("doc") if isinstance(info.get("doc"), dict) else {}   # can show it: the name as a title. The review,
            #                                                2026-12-06: NEVER where a face was found - two people, a face the
            #                                                finder is not sure of: whose name would it be?)
            if (nm4 and len(nm4[0]) <= CAP_LIMITS["title"][1] and len(nm4[0].split()) <= CAP_LIMITS["title"][0]
                    and nm4[1] <= ln - 1.6 and _f(doc4.get("white")) < 0.30):
                offer("title", 60 + 10 * sharp, {}, {"cap": nm4[0], "at": nm4[1]})
        if ln >= 3.5 and beat not in ("name", "quote"):
            num = _number(by, t0, t1)
            if num:
                text = {"num": num[0], "unit": num[1], "at": num[2]}
                c = (2 * (s.get("clip_need") == "stat") + 2 * _shown(num[0], s) + num[3] + (beat == "reveal") - 2 * face
                     - (num[2] > ln / 2.0) - (ln < 4.5))    # how central the number is to its shot
                bsc = 66 + 10 * (beat in ("detail", "reveal")) + (6 if num[1] else 0) - 15 * face
                nb = (BEAT_TABLE4["numeral"]["find"](s, ws, t0, t1, LANG4)    # (repair 1) never under long subtitle lines
                      if BEATS4 and not nocap and not ({"chip", "bignum"} & never) else None)    # (nocap: main's rule for low text)
                if nb:                                     # (2026-12-07, release 2.0) a NUMERAL: the chip's score, or the big
                    beat4("numeral", nb, max(bsc if (num[3] and c >= 3) else 0, 62 + 6 + 4 * (beat in ("detail", "reveal")))
                          + BEAT_FIT4, dict(text))         # number's where it is offered, + BEAT_FIT4. The two stay offered
                    #                                        below at their own score: a numeral a later rule refuses leaves
                    #                                        the shot its chip, as before (the check's S7)
                big = bool(num[3] and c >= 3 and offer("bignum", bsc, {}, dict(text)))     # the big number: a measure, and central
                if num[3] or (_hundred(num[0]) and not after_name(t0 + num[2])):   # the chip, its quiet sibling: always behind a
                    #                                        big number that was offered (a bare "120" after a name: no figure)
                    sc = 62 + 6 * num[3] + 4 * (beat in ("detail", "reveal"))
                    sc = min(sc, bsc - 8) if big else sc
                    if not offer("chip", sc, {"corner": "tr"}, dict(text)) and not plan.get("watermark") and not plan.get("credit_tags"):
                        offer("chip", sc - 2, {"corner": "tl"}, dict(text))
            if not nocap and not lowres:                   # the title: the caption he speaks, 1-3 words, a stamp low-left
                cap = name_cap4(i, info, caption(s, by, t0, t1, plan, *CAP_LIMITS["title"], min_words=1))   # (REPAIR 2: any text)
                if cap and len(cap.split()) == 1 and cap.casefold() not in {str(r_.get("name") or "").casefold() for r_ in runs
                                                                            if t0 <= _f(r_.get("s"), -1.0) < t1}:
                    cap = None                             # (one word: only a name the narrator says over the shot)
                at = _said_at(cap, by, t0, t1) if cap else None
                if G4 and NAME_TITLE4 and cap is None and beat == "place" and noface4:   # (generation 4: no caption - on a PLACE line
                    nm4 = _name(s, runs, t0, t1)           # the name he says over the shot that the plan also names, from the
                    #                                        moment he says it. The review: a place line only, and no face in the
                    #                                        picture - "X's cabin" on a detail line would put X's name on a cabin)
                    if nm4 and len(nm4[0]) <= CAP_LIMITS["title"][1] and len(nm4[0].split()) <= CAP_LIMITS["title"][0]:
                        cap, at = nm4
                doc = info.get("doc") if isinstance(info.get("doc"), dict) else {}
                if cap and at is not None and at <= ln - 1.6 and _f(doc.get("white")) < 0.30:
                    offer("title", 60 + 10 * sharp + 6 * (beat in ("place", "reveal")) - 6 * (beat == "calm"), {}, {"cap": cap, "at": at})
        if BEATS4 and not nocap and ln >= 3.5 and beat != "quote" and not face and not info.get("faces") and "title" not in never:
            sb = BEAT_TABLE4["stamp"]["find"](s, ws, t0, t1, LANG4)   # (2026-12-07, release 2.0) a STAMP - on a name line too
            if sb:                                         # (the place's own line), never on a quote or a face; (repair 1) never
                #                                            under long subtitle lines (nocap: main refuses every low text there)
                beat4("stamp", sb, STAMP_FIT4[0] + STAMP_FIT4[1] * sharp + STAMP_FIT4[2] * len(sb["list"]),
                      {"at": sb["list"][0]["t"]})
        if exb[i] != "compare" and ln >= 4.0 and pair_ok(info):
            pile, under = [], []                           # the 1-2 photos before it, nearest first: bare photos of the same
            for j in (i - 1, i - 2):                       # subject, each another file (a compare beat is the two-up's ground)
                ij = info_i(j) if j >= 0 and not plain14(j) else None
                if (ij is None or exb[j] == "compare" or length(j) < 2.0 or not pair_ok(ij)
                        or fname(regs[j]) in [fname(r)] + [fname(p) for p in pile]
                        or not _same(shots[j], s, runs, ((starts[j], ends[j]), (t0, t1)))):
                    break
                pile.insert(0, {"id": shots[j].get("id"), "file": regs[j].get("file")})
                under.insert(0, ij)
            if pile:
                offer("stack", 60 + 6 * (len(pile) == 2) + 6 * (beat in ("detail", "reveal", "place")) + 8 * lowres - 12 * sharp,
                      {"tilt": 2.0 * sign}, info_b=under, pile=pile)
        one_face = (info.get("subject_by") == "face" and len(info.get("faces") or []) == 1
                    and _f(info.get("face_share")) >= FACE_MIN and face_ok(i))
        if ln >= 3.5 and one_face and SM.picked(s.get("movement")):    # (the dry draw refuses a move that carries the face away)
            offer("spot", 64 + 10 * (beat in ("name", "quote", "reveal")) + 6 * (beat == "detail") - 10 * (beat in ("calm", "place")), {})
        if 0.6 <= asp <= 1.9 and one_face:
            sc = 58 + 12 * (beat in ("name", "quote")) + 6 * (beat in ("reveal", "calm"))
            cap = None if nocap else name_cap4(i, info, caption(s, by, t0, t1, plan, *CAP_LIMITS["circle"]))
            if cap:
                offer("circle", sc + 8, {"lean": 10.0 * sign}, {"cap": cap})
            offer("circle", sc, {"lean": 10.0 * sign})
        out.sort(key=lambda p: -(p["fit"] + 6 * rand(seed, sid, "t", p["type"])))
        return out

    MODE4, STILL4 = None, 0.0                              # (2026-12-06, generation 4) the video's mode, its still seconds
    if G4:
        STILL4 = sum(length(j) for j in range(n) if fk[j])
        pic_s = max(1e-6, total - starts[0])               # (the picture time: the video from its first shot on)
        if STILL4 < MODE_CLIP4 * pic_s:
            MODE4 = "clip"
        elif STILL4 > MODE_PHOTO4 * pic_s:
            MODE4 = "photo"
        else:
            MODE4 = "mixed"
    opts = {i: options(i) for i in cands}
    opts = {i: o for i, o in opts.items() if o}            # (no option reaches FIT_MIN: plain)
    if G4:                                                 # ---- (2026-12-06) GENERATION 4, the image engine: its own budget,
        #                                                    rules and passes. It returns below - generation 3's code after it is
        #                                                    never reached, and is not changed
        acc = {i: s["photofx"] for i, s in enumerate(shots) if isinstance(s.get("photofx"), dict)}   # fixed + hand picks, as they are
        cand4 = set(cands)

        def done4(j):
            """the counting rule: this shot already shows a designed beat - a template, a text of its own, a held text, a pick"""
            return bool(shots[j].get("template") or SM.has_text(shots[j]) or j in held or j in acc)

        cnt4 = [fk[j] and (stills[j] or done4(j)) for j in range(n)]   # the stills the target counts: a photo, and a still of any
        #                                                    kind that shows a designed beat already. (The review, 2026-12-06: a
        #                                                    screenshot, an AI picture, a photo on a clip line can take no
        #                                                    treatment - counted, they set a target no pick could reach, and
        #                                                    every photo a kind fits was taken to fill it)

        def treated_s():
            """the seconds of the counted stills that show a designed beat"""
            return sum(length(j) for j in range(n) if cnt4[j] and done4(j))

        n_fk = sum(1 for j in range(n) if cnt4[j])
        still_s = sum(length(j) for j in range(n) if cnt4[j]) or 1.0
        kq = AMOUNT_K.get(say["amount"], 1.0)              # the member's amount for THIS video (more 1.25, fewer 0.6)
        filed = SK.photo_fx(plan, log=None) or {}
        own_share = bool(filed.get("share"))               # the style files its own share: its word on how much
        if own_share:
            base4 = float(filed["share"])                  # (that one, not the mode's)
        elif look["q"] is not None:
            base4 = TARGET4[MODE4] * look["q"] / kq        # (look["q"] already carries the amount: taken out, put back below)
        else:
            base4 = TARGET4[MODE4]
        target = min(TARGET_MAX4, base4 * kq)
        if P >= MIN_STILLS and say["amount"] != "fewer" and not own_share:   # (a video of photos is never left a slideshow by a
            target = max(FLOOR4, target)                   #  thin density - but a share the style FILES is kept as it is, and
        #                                                    so is the member's "fewer": the member's style first)
        runs_on = say["amount"] != "fewer" and not own_share   # ... and for those two the bare-run pass adds nothing either
        floor3 = 0                                         # (REPAIR 2, 2026-12-06) ... but never fewer picks than generation 3's
        if not runs_on and P >= MIN_STILLS:                # budget on the same video and words: this target counts the
            floor3 = _budget(P, n, total, look["q"], FILL, look["use"], look["fuse"])["N"]   # templates' seconds, and a
        #                                                    style rich in them reached it with no pick at all
        ceil4 = min(TARGET_MAX4 + 0.05, target + CEIL_ADD4)   # the budget pass adds nothing above this share
        use4 = set(look["use"])                            # the member's own kinds (a pair of prints reads as a print)
        if "prints" in use4:
            use4 |= {"twoup", "print"}
        cap4 = max(TYPE_MIN4, math.ceil(TYPE_SHARE4 * target * n_fk))   # V5: no kind reads as a template
        cap_use = max(cap4, math.ceil(0.5 * target * n_fk))             # ... a kind the member asks for: up to half

        def own_card4(j):
            """(REPAIR 2, 2026-12-06) a footage shot with no file but a card of its own: the page draws that card full screen
            (hf_build) - an opaque card, and a shot that shows words (generation 3 refused any photo next to it: no file)"""
            return bool(not regs[j].get("file") and isinstance(shots[j].get("card"), dict) and shots[j].get("kind") != "card")

        beat0 = []                                         # what each shot shows WITHOUT a pick: the kinds of its designed beat
        for j in range(n):                                 # (set(): no beat - a bare clip, a bare photo)
            s_ = shots[j]
            tp_ = s_.get("template")
            if tp_:
                name4 = tp_.get("type") if isinstance(tp_, dict) else str(tp_)
                kinds4 = {"print" if k_ == "prints" else k_ for k_ in _fn_kinds(name4)}
                beat0.append(kinds4 or {"tpl:" + str(name4)})   # (a template we cannot name a kind for: never equal to a pick)
            elif s_.get("kind") == "card" or own_card4(j):
                beat0.append({"card"})
            elif SM.has_text(s_) or j in held:
                beat0.append({"text"})
            elif inset(j):
                beat0.append({"inset"})
            else:
                beat0.append(set())

        def tkin(j):
            """the kinds the designed beat on shot j shows (a pick: its kin)"""
            return _kins(acc[j]) if j in acc else beat0[j]   # (release 2.0: a beat pick stands for its device, _kins)

        def near4(i, side):
            """the two nearest designed beats on one side of shot i (side -1: before, 1: after), the nearest first ->
            [(the shot, its kinds)] - only beats within NEAR_S4 s of the shot (the time of the shots between them)"""
            out, j = [], i + side
            while 0 <= j < n and len(out) < 2:
                if (starts[i] - ends[j] if side < 0 else starts[j] - ends[i]) > NEAR_S4:
                    break                                  # (the repair, 2026-12-06: a frame a minute away, clips between, is
                    #                                        not "twice running" - at any distance two kinds that fit treated
                    #                                        2 photos of a clip-led video. V4 keeps a kind 30 s apart)
                if tkin(j):
                    out.append((j, tkin(j)))
                j += side
            return out

        def tpl_card(j):
            """shot j's template IS its picture - no footage of its own under it (tplsync.has_footage's rule): a full-screen card,
            whatever its name is"""
            s_, r_ = shots[j], regs[j]
            if not s_.get("template"):
                return False
            back = r_.get("platform") == "template" and r_.get("kind") != "video" and not r_.get("recreation")
            footage = (str(s_.get("kind") or "") in ("video", "image", "screenshot") and bool(r_.get("file"))
                       and r_.get("kind") != "card" and not back)
            return not footage

        def card_at(j):
            """shot j shows an opaque card: a card pick, a template of a card kind (a polaroid is a print), a card shot, a template
            with no footage under it (the review, 2026-12-06: a quote card whose name tells no kind), a word card of its own
            on a shot with no footage (own_card4)"""
            return 0 <= j < n and bool(tkin(j) & set(CARD) or shots[j].get("kind") == "card" or tpl_card(j) or own_card4(j)
                                       or (j in acc and acc[j].get("type") in CARD))   # (release 1.1: a look's kin is no card name)

        def lent_card4(j):
            """(2026-12-06, release 1.2) shot j shows one of the member's style's own templates that show the framed card - named
            in the plan by its wrapper's own name (LEND_AT4), which V3's reading by kind (FN_KINDS) cannot tell"""
            tp_ = shots[j].get("template") if 0 <= j < n else None
            name_ = tp_.get("type") if isinstance(tp_, dict) else tp_
            return bool(tp_) and str(name_) in LEND_AT4

        def wordy4(j):
            """shot j shows words of its own: a template, a card (a word card of its own too), a text on it, a text held over it"""
            return 0 <= j < n and bool(shots[j].get("kind") == "card" or own_card4(j) or SM.has_text(shots[j]) or j in held)

        def beat_out4(i, pick):
            """(2026-12-07, release 2.0) a beat pick on shot i whose NEXT shot shows words of its own: its text must be gone
            BEAT_CUT4 before the cut -> False when it cannot be read BEAT_READ4 that long first, else its "out" moved there when
            it was later (or none). It depends on the shots only, never on acc: the same answer on every call"""
            if not wordy4(i + 1):
                return True
            b_ = pick["beats"]
            lim_ = length(i) - BEAT_CUT4 - PD.BEAT_EXIT
            if b_["out"] is None or b_["out"] > lim_ + 1e-9:
                if lim_ < _arrive4(b_) + BEAT_READ4 - 1e-9:
                    return False
                b_["out"] = round(lim_, 2)
            return True

        def first4(j, p):
            """(release 2.0) when pick p on shot j shows its first word: a beat pick its first beat, any other shown4 (repair 1: a
            "beats" the chooser cannot read is no beats, _beats4)"""
            b_ = _beats4(p)
            return starts[j] + b_["list"][0]["t"] if b_ else shown4(j, p)

        def last4(j, p):
            """(release 2.0) when pick p on shot j has left: a beat pick with an exit at the exit's end, any other at its cut"""
            b_ = _beats4(p)
            if b_ and b_.get("out") is not None:
                return starts[j] + b_["out"] + PD.BEAT_EXIT
            return ends[j]

        def shown4(j, p):
            """when pick p on shot j shows its text: the shot's start + the pick's "at" (a caption: with its card)"""
            tx = p.get("text")
            return starts[j] + (_f(tx.get("at")) if isinstance(tx, dict) else 0.0)

        def fits4(i, pick, run=False, swap=False):
            """None = the pick fits shot i, else the reason it does not (run: the bare-run pass - no budget, no V2, one more a kind;
            swap: R2 puts another kind where a pick was - every rule of a first pick but the budget, release 1.1)"""
            typ, t, k = pick["type"], starts[i], _kin(pick)
            now_s = treated_s()
            if not run and not swap and now_s > 0 and len(acc) >= floor3 and now_s + length(i) > ceil4 * still_s + 1e-6:
                return "budget"                            # (never a video's FIRST treated still: one photo alone is its whole
                #                                            still time, and one photo is enough)
            before, after = near4(i, -1), near4(i, 1)
            if any(_kins(pick) & x for _j, x in before[:1] + after[:1]):
                return "variety"                           # V1 never twice running (a template, a text, a card are beats too) -
                #                                            the nearest beat within NEAR_S4 (near4)
            if not run and k not in use4 and any(_kins(pick) & x and abs(starts[j] - t) <= SAME_S4 for j, x in before[1:2] + after[1:2]):
                return "variety"                           # V2 nor the kind of the second nearest beat (within NEAR_S4 too; the
                #                                            review, 2026-12-06: at ANY distance it left a video where only two
                #                                            kinds fit with two treatments - a frame minutes away was "running")
            if typ in CARD and (card_at(i - 1) or card_at(i + 1)):
                return "spacing"                           # V3 two opaque cards never side by side
            if LEND_AT4 and _dressed(pick) and (lent_card4(i - 1) or lent_card4(i + 1)):
                return "spacing"                           # (2026-12-06, release 1.2) ... a lent look never beside the member's
                #                                            own framed card either, whatever its wrapper is called (V3 reads a
                #                                            template's kind from its name: a wrapper's name tells none)
            if any(_kin(p) == k and abs(t - starts[j]) < SAME_S4 for j, p in acc.items()):
                return "variety"                           # V4 the same kind not again within SAME_S4
            used = sum(1 for j in range(n) if j != i and k in tkin(j))
            if used + 1 > (cap_use if k in use4 else cap4) + (1 if run else 0):
                return "variety"                           # V5 its cap (the style's own templates of that kind count)
            if _texty(pick):                               # texts apart. (The review, 2026-12-06: a see-through text has no exit -
                #                                            it stays to its cut -, and a template whose name tells no kind is
                #                                            words on screen all the same)
                bt_ = _beats4(pick)
                if bt_ is not None:                        # (2026-12-07, release 2.0) a TEXT BEAT leaves with its sentence: it
                    if not beat_out4(i, pick):             # may stand beside a shot that shows words when it is gone BEAT_CUT4
                        return "spacing"                   # before that cut and starts BEAT_AFTER4 after the cut from one
                    if wordy4(i - 1) and bt_["list"][0]["t"] < BEAT_AFTER4:
                        return "spacing"
                elif wordy4(i - 1) or wordy4(i + 1):
                    return "spacing"                       # never a text beside a shot that shows words of its own (generation 3's
                    #                                        rule, kept for the picks WITH text: a number chip, then a number card)
                for j, p in acc.items():
                    if not _texty(p):
                        continue
                    other = p.get("type")
                    if bt_ is not None and _beats4(p):
                        need = BEAT_GAP4                   # (release 2.0) two beat texts: from one's exit to the other's first word
                    elif typ == other == "bignum":
                        need = BIG_GAP4
                    elif typ == other and typ in LIGHT:
                        need = LIGHT_SAME4
                    else:
                        need = TEXT_GAP4
                    if bt_ is not None:                    # (release 2.0) a beat pick: its own first word and its exit's end
                        gap = first4(i, pick) - last4(j, p) if j < i else first4(j, p) - last4(i, pick)
                    else:
                        gap = shown4(i, pick) - ends[j] if j < i else shown4(j, p) - ends[i]   # from the cut that ends the earlier
                    if gap < need:                                                        # text's shot to the later text
                        return "spacing"
                if bt_ is not None and sum(1 for p in acc.values() if _beats4(p)) + 1 > max(
                        2, math.ceil(BEAT_RATE4 * total / 60.0)):
                    return "variety"                       # (release 2.0) at most BEAT_RATE4 beat picks a minute (2 at least)
            if typ in ("nametag", "namebar") and _tagname(pick) in {_tagname(p) for p in acc.values()} - {""}:
                return "variety"                           # one tag a name
            cap_ = _capname(pick)
            if cap_ and any(_capname(p) == cap_ and "title" in (typ, p.get("type")) for p in acc.values()):
                return "variety"                           # a title's words once a video
            ts = sorted([starts[j] for j in acc] + [t])
            if any(ts[x + WIN_MAX4] - ts[x] <= WIN_S for x in range(len(ts) - WIN_MAX4)):
                return "spacing"                           # at most WIN_MAX4 pick starts in any WIN_S
            if t < HOOK_S and sum(1 for j in acc if starts[j] < HOOK_S) + 1 > HOOK_MAX4:
                return "hook"                              # at most HOOK_MAX4 picks in the hook
            return None

        new, why4 = set(), {}                              # this pass's own picks / shot -> the reason its best option was refused
        #                                                    (or "rotation": R2 left it plain, release 1.1)

        def uses4(k):
            """(2026-12-06, release 1.1) how many picks of kind k (_kin) the video has now: this pass's and the built parts' alike"""
            return sum(1 for p in acc.values() if _kin(p) == k)

        def rot4(i, picks_):
            """(release 1.1, R1) shot i's options in the ROTATION order: the rank options() sorts them by (the fit + its chance term)
            minus ROT_FIT4 for each pick of that kind the video has already. Only a text-free kind pays (TFREE, with a caption or
            without): a kind that carries the narrator's words is content, never demoted for having been used - and a kind the
            member asks for pays nothing. A stable sort on the same rank: while no pick of a kind is taken the order is release 1's
            own. (Why: take4 gives a photo its FIRST option the rules allow, and an ordinary landscape photo's first is nearly
            always the frame - four of six picks on the owner's test video)"""
            sid = shots[i].get("id")

            def rank(p):
                k = _kin(p)
                pay = ROT_FIT4 * uses4(k) if p["type"] in TFREE and k not in use4 else 0
                return p["fit"] + 6 * rand(seed, sid, "t", p["type"]) - pay

            return sorted(picks_, key=lambda p: -rank(p))

        def take4(i, picks_, run=False):
            """shot i takes its FIRST option the rules allow, in the rotation order (rot4) -> True; none: why4[i] keeps why its
            best one was refused"""
            first = None
            for pick in rot4(i, picks_):
                if _dressed(pick) and not LEND4:
                    continue                               # (2026-12-06, release 1.1) a look dresses a frame in step D - never a
                    #                                        first pick: it would open a photo V1 leaves plain (a new pick, new reel).
                    #                                        (Release 1.2) Where the style's own templates show the framed card
                    #                                        (LEND4) no plain frame is offered and D has none to dress: a look is a
                    #                                        pick of its own there
                said = fits4(i, pick, run)
                if said is None:
                    acc[i] = pick
                    new.add(i)
                    why4.pop(i, None)
                    return True
                first = first or said
            if first:
                why4[i] = first
            return False

        trig = [i for i in sorted(opts) if any(p.get("text") for p in opts[i])]
        hook_i = trig[0] if trig else None                 # the hook: the first photo with a spoken number, name or caption

        def prio4(i):
            p_ = max(p["fit"] for p in opts[i])
            p_ += 8 * (run_pos[i] >= 3)                    # deep in a run of stills
            p_ += 6 * bool(i > 0 and fk[i - 1] and i + 1 < n and fk[i + 1])   # between two stills
            p_ += 10 * rand(seed, shots[i].get("id"), "prio")
            p_ += HOOK_FIT4 * (i == hook_i)
            p_ += 6 * (length(i) > LONG4)                  # a long plain photo is what reads as a slideshow
            return p_

        prio_of = {i: prio4(i) for i in opts}
        for i in sorted(opts, key=lambda i_: (-prio_of[i_], _idkey(shots[i_].get("id")), i_)):   # 1) the budget pass, by priority
            if treated_s() >= target * still_s and len(acc) >= floor3:   # (floor3: generation 3's count, REPAIR 2)
                break
            if i not in acc:
                take4(i, opts[i])

        def bare_runs():
            """the runs of full-frame stills in a row that show no designed beat -> lists of shot indexes"""
            out, cur = [], []
            for j in range(n):
                if fk[j] and not done4(j):
                    cur.append(j)
                    continue
                if cur:
                    out.append(cur)
                cur = []
            if cur:
                out.append(cur)
            return out

        def run_s(run_):
            return ends[run_[-1]] - starts[run_[0]]

        def fill_run(run_):
            """one treatment into a bare run past RUN_SOFT4: the candidate that splits it most evenly first -> True = one taken"""
            def side_key(j):                               # the longer bare side a pick on shot j would leave, then video order
                return max(starts[j] - starts[run_[0]], ends[run_[-1]] - ends[j]), j

            for i in sorted((j for j in run_ if j in cand4), key=side_key):
                if i not in relaxed:
                    relaxed[i] = options(i, relax=True)
                if relaxed[i] and take4(i, relaxed[i], run=True):
                    return True
            return False

        relaxed, changed = {}, runs_on
        while changed:                                     # 2) the bare-run pass: no run of plain stills past RUN_SOFT4 (it
            changed = False                                #    outranks the budget: one pick a run, then the runs are read again)
            for run_ in bare_runs():                       #    - never when the member says "fewer" or the style files its own
                if run_s(run_) > RUN_SOFT4 and fill_run(run_):   # share (runs_on): there the budget is the last word
                    changed = True
                    break

        # ---- (2026-12-06, release 1.1) R2 THE CAP AMONG THE PICKS: no text-free kind on more than max(ROT_MIN4, floor(ROT_SHARE4 x
        #      the picks)) of them. V5 caps a kind among ALL the stills the target asks for: with six picks it never bound, and four
        #      frames of six read as a template. A kind the member asks for is outside this cap, as it is outside R1's penalty
        def rot_cap4():
            return max(ROT_MIN4, int(math.floor(ROT_SHARE4 * len(acc) + 1e-9)))

        def over4():
            """the text-free kinds over the cap, in TFREE's order (never a set's or a dict's: the same plan, the same answer)"""
            cap_r = rot_cap4()
            return [k for k in TFREE4 if k not in use4 and uses4(k) > cap_r]   # (release 1.1: the looks too, TFREE4)

        def rot_key4(i, k):
            """which pick of kind k R2 changes first: one without text before one with a caption (a caption is the narrator's
            words: lost last), then the one whose nearest pick of that kind is closest in time, then video order"""
            gap = min((abs(starts[i] - starts[j]) for j, p in acc.items() if j != i and _kin(p) == k), default=float("inf"))
            return (1 if acc[i].get("text") else 0, gap, i)

        def joins4(i):
            """(REPAIR 1, 2026-12-06) shot i's pick is out of acc: would leaving the photo plain bring two beats of one kind closer
            than a first pick may stand? The nearest beats on its two sides would become each other's nearest (V1), and the next
            one on a side a second nearest (V2: within SAME_S4, never a kind the member asks for) -> True. Why: a first pick is
            checked against the beats around it when it is placed, and main never takes one back - a drop does. A frame between
            the style's polaroid and the bare-run pass's print, left plain, put the two prints side by side"""
            before, after = near4(i, -1), near4(i, 1)
            if not before or not after:
                return False                               # (no beat on one side within NEAR_S4: nothing closes up)
            pairs = [(before[0], after[0], False)]          # V1: the two nearest beats
            if len(before) > 1:
                pairs.append((before[1], after[0], True))   # V2: a second nearest, before ...
            if len(after) > 1:
                pairs.append((before[0], after[1], True))   # ... and after
            for (jb, kb), (ja, ka), second in pairs:
                if jb not in acc and ja not in acc:
                    continue                               # (two beats no pick made - templates, texts: V1 and V2 bind a pick)
                if starts[ja] - ends[jb] > NEAR_S4:
                    continue                               # (near4's own reach, now between the two beats)
                both = kb & ka
                if second and (abs(starts[ja] - starts[jb]) > SAME_S4 or not both - use4):
                    continue                               # (V2's own terms)
                if both:
                    return True
            return False

        # ---- (2026-12-06, release 1.1) D THE FRAME DECIDES, THE LOOK DRESSES: each frame this pass picked may wear one of the
        #      frame's own looks (DRESS4) - a copy of the same option, the same words. The passes above chose the shots, their
        #      number and their treated seconds; D changes none of them. In video order, the later frames held out: a frame takes
        #      the look R1's rank puts above it - when it fits (every rule of a first pick but the budget) and stays under R2's
        #      cap - and R1's rank puts a look above the frame only while the video already holds a plain frame (one decided
        #      before it in this order, one whose photo had no look to offer, or a built part's). So the first frame of the video
        #      is not always plain: a plain frame without a look can come later (REPAIR 1). A built part's pick and a fixed pick
        #      are never dressed. (Round 3) A captioned frame's side panel has no fit gap (DRESS4) and wins a tie with its frame:
        #      the first captioned frame of a video takes the side panel where the panel fits (the owner's test video's only
        #      captioned frame was its first frame - the one look that reads as designed was never shown). A bare first frame
        #      stays plain as before (its looks rank under it). The member's "use frame" asks for the plain frame: D dresses none
        def src4(i):
            """the option list shot i's pick came from (the budget pass: opts; the bare-run pass: relaxed) - None: neither"""
            for o_ in (opts.get(i), relaxed.get(i)):
                if o_ and any(p_ is acc[i] for p_ in o_):
                    return o_
            return None

        fam4 = [i for i in sorted(new) if acc[i].get("type") == "frame" and not _dressed(acc[i])
                and any(_dressed(p_) for p_ in (src4(i) or []))] if "frame" not in use4 else []
        if fam4:
            order4 = list(acc)                             # (acc's own key order, given back at the end)
            cap_d = rot_cap4()                             # (D keeps the number of picks: the cap R2 will read)
            src_d = {i: src4(i) for i in fam4}             # (by identity, before the frames are held out)
            held4 = {i: acc.pop(i) for i in fam4}
            for i in fam4:
                old = held4[i]
                fam = [p_ for p_ in src_d[i] if p_.get("type") == "frame" and p_.get("text") == old.get("text")]
                fam = [p_ for p_ in fam if _kin(p_) == "frame-side"] + [p_ for p_ in fam if _kin(p_) != "frame-side"]
                #                                            (round 3: the side panel first - rot4's sort is stable, so it wins
                #                                             a tie with its frame)
                take = old
                for p_ in rot4(i, fam):
                    if p_ is old:
                        break                              # (the frame ranks first: it stays as it is)
                    if not _dressed(p_) or uses4(_kin(p_)) + 1 > cap_d:
                        continue
                    if fits4(i, p_, swap=True) is None:
                        take = p_
                        break
                acc[i] = take
            for j in order4:
                acc[j] = acc.pop(j)                        # (the key order as before D: every later loop reads acc as 1.1 did)

        tried4 = set()                                     # this pass's picks R2 swapped, dropped or put back: each is tried ONCE.
        while True:                                        # The loop ends for every input: each turn adds one shot of `new` to
            todo = [(k, i) for k in over4() for i in sorted(new) if i not in tried4 and _kin(acc[i]) == k]   # tried4 or stops, and
            if not todo:                                   # no turn adds to `new` a shot it did not hold - at most len(new) turns
                break
            k = todo[0][0]                                 # (the first kind over the cap, in TFREE's order)
            i = min((i_ for k_, i_ in todo if k_ == k), key=lambda i_: rot_key4(i_, k))
            tried4.add(i)
            cap_r = rot_cap4()                             # (the cap with this pick counted: a swap keeps the number of picks)
            old = acc.pop(i)
            new.discard(i)
            if i not in relaxed:
                relaxed[i] = options(i, relax=True)        # (as the bare-run pass offers them: a text-free kind lifted to FIT_MIN)
            for pick in rot4(i, [p for p in relaxed[i] if _kin(p) != k]):
                k2 = _kin(pick)
                if k2 in TFREE4 and k2 not in use4 and uses4(k2) + 1 > cap_r:
                    continue                               # (never another kind put over the cap in its place)
                if fits4(i, pick, swap=True) is None:      # (every rule of a first pick: V1-V5, the texts, the window, the hook)
                    acc[i] = pick
                    new.add(i)
                    break
            if i in acc:
                continue                                   # swapped
            run_ = next((r_ for r_ in bare_runs() if i in r_), [i])
            if (run_s(run_) <= RUN_SOFT4 and treated_s() >= target * still_s - 1e-6 and len(acc) >= floor3
                    and not joins4(i)):
                why4[i] = "rotation"                       # no other look fits: left plain, where that opens no bare run past
                continue                                   # RUN_SOFT4, keeps the target and generation 3's count and brings no
                #                                            two beats of one kind together (REPAIR 1: joins4). A kind the
                #                                            member asks for is never over this cap: over4 leaves it out
            acc[i] = old                                   # else the old pick goes back and stays: a repeated look is better than
            new.add(i)                                     # a slideshow
        stuck4 = [(k, uses4(k)) for k in over4()]          # (a kind still over the cap: the log says so below)

        # ---- (2026-12-07, release 1.3) E THE BED AND THE ROOM TAKE TURNS IN VIDEO ORDER. R1 alternates the two in the order the
        #      passes TAKE the shots (by priority, then run by run), not in the order the viewer sees them: four wordless photos
        #      could come out bed, bed, room, room. Here two picks of this pass exchange looks (PAIR4) where every rule of a first
        #      pick but the budget allows it for both; a refused exchange leaves both as they were. The numbers of beds and of
        #      rooms stay (so R2's cap, stuck4, the shots and their seconds stay too); a video with one of the two looks is untouched.
        #      (Release 1.3, repair 1) E never leaves more of the two alike in a row than R1 left: where a pick cannot exchange
        #      (a face, a tall or a small photo, a built part's bed) an exchange can wait for a later one that is refused - then
        #      R1's looks go back and the walk runs again, keeping only the exchanges that add no pair
        def sib4(i):
            """shot i's pick in PAIR4's other look: the frame option with no words in its own option list (src4) that wears it ->
            that option, or None (a built part's or a hand pick, a pick with words, a pick outside PAIR4, no such option)"""
            if i not in new or _kin(acc[i]) not in PAIR4 or acc[i].get("text"):
                return None
            other = PAIR4[1] if _kin(acc[i]) == PAIR4[0] else PAIR4[0]
            for p_ in src4(i) or []:
                if p_.get("type") == "frame" and not p_.get("text") and _kin(p_) == other:
                    return p_
            return None

        def swap4(i, j):
            """picks i and j exchange looks (sib4) when both fit in their new looks - every rule of a first pick but the budget,
            the second one checked against the first one's new look -> True; else both keep the picks they had -> False"""
            a_, b_ = sib4(i), sib4(j)
            if a_ is None or b_ is None:
                return False
            order_e = list(acc)                            # (acc's own key order, given back at the end as D gives it back)
            old_i, old_j = acc.pop(i), acc.pop(j)
            made = False
            if fits4(i, a_, swap=True) is None:
                acc[i] = a_
                if fits4(j, b_, swap=True) is None:
                    acc[j] = b_
                    made = True
            if not made:
                acc[i], acc[j] = old_i, old_j
            for k_ in order_e:
                acc[k_] = acc.pop(k_)
            return made

        def rows4(seq_):
            """(release 1.3, repair 1) how many neighbours in video order (seq_) wear the same one of the two looks: each is a
            card the viewer sees twice running"""
            n_ = 0
            for a_, b_ in zip(seq_, seq_[1:]):
                if _kin(acc[a_]) == _kin(acc[b_]):
                    n_ += 1
            return n_

        def walk4(seq_, lead_, keep):
            """the walk, in video order: the first pick wears lead_ (else it exchanges with the next later pick that wears it and
            can); then each pick that wears what the one before it wears exchanges with the next later pick that wears the other
            look and can. keep (release 1.3, repair 1): an exchange that leaves more alike in a row than there were before it is
            undone, and the next later pick is tried"""
            for n_, i in enumerate(seq_):
                k_ = _kin(acc[i])
                if (k_ != lead_) if n_ == 0 else (k_ == _kin(acc[seq_[n_ - 1]])):
                    for j in seq_[n_ + 1:]:
                        if _kin(acc[j]) == k_:
                            continue
                        was_i, was_j, rows_ = acc[i], acc[j], rows4(seq_)
                        if not swap4(i, j):
                            continue
                        if keep and rows4(seq_) > rows_:
                            acc[i], acc[j] = was_i, was_j          # (the same keys: acc's order stays)
                            continue
                        break

        seq4 = [i for i in sorted(acc) if _kin(acc[i]) in PAIR4]
        if len({_kin(acc[i]) for i in seq4}) == 2:         # (both looks stand in the video: else nothing to turn)
            lead_ = PAIR4[0] if 2 * sum(1 for i in seq4 if _kin(acc[i]) == PAIR4[0]) >= len(seq4) else PAIR4[1]
            #                                                (the look more picks wear goes first, a tie: the bed)
            was4 = {i: acc[i] for i in seq4}               # (release 1.3, repair 1: R1's looks, and how many of them stand
            rows_r1 = rows4(seq4)                          #  alike in a row)
            walk4(seq4, lead_, False)
            if rows4(seq4) > rows_r1:                      # (repair 1) the walk left more alike in a row than R1 did: R1's
                for i_ in seq4:                            # looks go back (assigned to keys acc holds, so its order stays) and
                    acc[i_] = was4[i_]                     # the walk runs again, keeping only the exchanges that add no pair.
                walk4(seq4, lead_, True)                   # A walk that ends level with R1 is kept: where every exchange is
                #                                            allowed, the order the viewer sees then does not depend on the
                #                                            order the passes took the shots in

        # ---- (release 1.1) R3 TWO OF A TYPE NEVER DRAWN ALIKE: in video order, a pick of this pass whose type equals the previous
        #      pick of that type takes the other tilt sign when both lean the same way (frame, print, stack: "tilt"; circle: "lean"
        #      - the signs options() draws by chance), and a frame another entrance than the previous frame's AS THE PAGE DRAWS IT
        #      (REPAIR 1: a style whose way is "slide" draws a rise from the left - the other side then; one whose way is "drop"
        #      brings every frame from above - its tilt is what differs there; else left, right, rise: the next in that order). A
        #      built part's pick counts as the previous one and is never changed; a tilt of 0 stays 0.0. (REPAIR 2, 2026-12-06)
        #      So R3 has limits, and the texts say them: in a style with no tilt two prints, stacks or circles in a row stay
        #      alike (a tilt or a lean is all options() draws by chance for them), as two two-ups or spots always do, and two
        #      frames differ by their entrance only - in a style that drops its cards, not at all
        lean4 ={"frame": "tilt", "print": "tilt", "stack": "tilt", "circle": "lean"}
        enter4 = ("left", "right", "rise")

        def drawn4(p):
            """(REPAIR 1, 2026-12-06) where the page draws frame p coming in from (photofx_draw, the frame's "frm"): "drop" when its
            style's way drops every card from above, else its enter - a rise drawn from the left when the way is "slide", a
            missing or unknown enter a rise, as the drawer reads it"""
            v_ = p.get("v") if isinstance(p.get("v"), dict) else {}
            way_ = v_["move"].get("way") if isinstance(v_.get("move"), dict) else None
            if way_ == "drop":
                return "drop"
            e_ = v_.get("enter") if v_.get("enter") in enter4 else "rise"
            if way_ == "slide" and e_ == "rise":
                return "left"
            return e_

        def unlike4(i, p, prev):
            """pick p on shot i made unlike prev, the previous pick of its type -> a changed copy, or p itself when nothing is to
            change or the change would not lay out (PD.layout with the shot's own arguments, as options() drew it)"""
            v = p.get("v") if isinstance(p.get("v"), dict) else {}
            pv = prev.get("v") if isinstance(prev.get("v"), dict) else {}   # (a hand pick may carry anything)
            ch = {}
            key = lean4.get(p.get("type"))
            if key and _f(v.get(key)) * _f(pv.get(key)) > 0:
                ch[key] = -_f(v.get(key))                  # (both non-zero, the same sign: never a -0.0)
            side = drawn4(prev)
            if _dressed(p) and v.get("dress") in ("side", "room"):   # (2026-12-06, release 1.1) a side panel stands on the side
                #                                    its enter names ("right", else the left) whatever the way: two in a row on
                #                                    one side -> the other. (2026-12-07, release 1.3) a room's near side is read
                #                                    the same way - in a drop style too: its side is its shape, not an entrance
                if (v.get("enter") == "right") == (pv.get("enter") == "right"):
                    ch["enter"] = "left" if v.get("enter") == "right" else "right"
            elif (p.get("type") == "frame" and (not _dressed(p) or v.get("dress") == "bed") and v.get("enter") in enter4
                  and side != "drop" and drawn4(p) == side):   # (round 3: a bed's photo comes in as a frame does - two beds
                #                                                in a row come in another way; in a drop style both come from
                #                                                above and drift alike: a bed has no tilt to turn)
                if isinstance(v.get("move"), dict) and v["move"].get("way") == "slide":
                    ch["enter"] = "right" if side == "left" else "left"   # (a slide draws a side only: the other one)
                else:
                    ch["enter"] = enter4[(enter4.index(side) + 1) % len(enter4)]
            if not ch:
                return p
            q = json.loads(json.dumps(p))
            q["v"].update(ch)
            pile = q.get("pile") or []                     # (a stack: its pile's pictures, oldest first - the shots before it)
            under = [info_i(i - len(pile) + m) for m in range(len(pile))] if q.get("type") == "stack" else None
            try:
                PD.layout(q, info_i(i), under, move=shots[i].get("movement"), dur=length(i))
            except Exception:                              # noqa: BLE001 - PhotoFxSkip: it keeps what it had
                return p
            return q

        last4 = {}                                         # (type, look) -> the previous pick of that type and look, in video
        for i in sorted(acc):                              # order (release 1.1: a frame's own look is compared with its own)
            key_ = (acc[i].get("type"), acc[i]["v"]["dress"] if _dressed(acc[i]) else "")
            if i in new and key_ in last4:
                acc[i] = unlike4(i, acc[i], last4[key_])
            last4[key_] = acc[i]
        left = bare_runs()
        long4 = {j for run_ in left if run_s(run_) > RUN_SOFT4 for j in run_}
        worst = 0.0                                        # the longest run the pass tried and could not fill: one that holds a
        if runs_on:                                        # photo (a run of screenshots or AI pictures alone is no fault of a fit)
            worst = max((run_s(run_) for run_ in left if any(stills[j] for j in run_)), default=0.0)

        def reason4(j):
            """why still j stays plain (the record's "plain"): the hard reasons first, then what the passes said"""
            if not stills[j]:
                return "not_photo_shot"
            if own_gfx(shots[j]):
                return "own_graphic"
            q_ = info_i(j)
            if q_ is None:
                return "unreadable"
            if q_.get("kind") == "document":
                return "document"
            if j in gate4:
                return gate4[j]
            if j not in cand4:                             # (a fixed shot of a built part, a shot whose "photofx" is not ours)
                return "fixed"
            if j in why4:
                return why4[j]
            return "budget" if j in opts else "no_fit"

        plain = {}
        for j in range(n):                                 # a reason for every still left plain
            if fk[j] and not done4(j):
                plain[str(shots[j].get("id"))] = ("run:" if j in long4 else "") + reason4(j)
        for i in new:
            shots[i]["photofx"] = acc[i]
        rec["gen"] = G                                     # (the chooser's picks on this plan are generation 4's)
        if look["parts"]:
            rec["say"] = look["parts"]
        else:
            rec.pop("say", None)
        rec["plain"] = plain
        done = count()
        if look["parts"] and log:
            log(f"[photofx] whose say: {'; '.join(look['parts'])}")
        if log:
            by_type = [(t, sum(1 for p in acc.values() if p.get("type") == t and not _dressed(p) and not _beats4(p)))
                       for t in TYPES]                     # (release 2.0: a beat pick is named by its kind, below)
            by_type += [("frame-" + d_, sum(1 for p in acc.values() if _dressed(p) and p["v"]["dress"] == d_)) for d_ in DRESS_IDS4]
            by_type += [(k_, sum(1 for p in acc.values() if _beats4(p) and _kin(p) == k_)) for k_ in BEAT_KINDS]
            kinds_ = ", ".join(f"{t} {c}" for t, c in by_type if c) or "none"
            log(f"[photofx] image engine: {done} of {P} photos get a treatment ({kinds_}); {100 * treated_s() / still_s:.0f} % of the "
                f"still seconds show a designed beat (target {100 * target:.0f} %, mode {MODE4}); {len(plain)} left plain - why: "
                f"plan.json photofx \"plain\"; RONA_IMGENGINE=0 turns the image engine off")
            bp4 = [acc[i] for i in sorted(new) if _beats4(acc[i])]
            if bp4:                                        # (2026-12-07, release 2.0) only when this pass made a beat pick
                m4 = sum(len(p["beats"]["list"]) for p in bp4)
                kb4 = ", ".join(f"{k_} {c_}" for k_, c_ in ((k_, sum(1 for p in bp4 if _kin(p) == k_)) for k_ in BEAT_KINDS) if c_)
                log(f"[photofx] text beats: {len(bp4)} photos carry text that comes on the narrator's words ({kb4}), {m4} beats, "
                    f"{m4 / max(1e-9, total / 60.0):.1f} a minute")
            for k_, c_ in stuck4:                          # (release 1.1) R2 could not bring a kind under its cap
                log(f"[photofx] image engine: {k_} on {c_} of {len(acc)} treatments, over its share of them ({rot_cap4()}) - no other "
                    f"look fits those photos")
            if worst > RUN_HARD4:
                log(f"[photofx] WARNING a run of plain stills lasts {worst:.1f} s: no treatment fits it (plan.json photofx \"plain\")")
        return done
    B = _budget(P, n, total, look["q"], FILL, look["use"], look["fuse"])   # (v4: round two's numbers when nobody says anything)
    N, n_card, cap_of, generic = B["N"], B["n_card"], B["cap_of"], B["generic"]
    acc = {i: s["photofx"] for i, s in enumerate(shots) if isinstance(s.get("photofx"), dict)}   # fixed + hand picks, as they are
    budget = N                                             # (the top-up pass below lowers it)
    light = lambda p: p.get("type") in LIGHT

    def crowded(ts, most):
        """more than `most` of these starts fall inside one WIN_S window"""
        ts = sorted(ts)
        return any(ts[k + most] - ts[k] <= WIN_S for k in range(len(ts) - most))

    def fits(i, pick, c8=True):
        typ, t = pick["type"], starts[i]
        lt = typ in LIGHT
        if len(acc) + 1 > budget:                                                             # C1 the budget, the cards' part of it
            return False
        if typ in CARD and sum(1 for p in acc.values() if p.get("type") in CARD) + 1 > n_card:
            return False
        if any(abs(i - j) < (LIGHT_GAP_SHOTS if lt or light(p) else GAP_SHOTS) or abs(t - starts[j]) < GAP_S
               for j, p in acc.items()):                                                      # C2 spacing (a light one: closer)
            return False
        if (crowded([starts[j] for j in acc] + [t], WIN_ALL)                                  # C3 a 60 s window: all, and its kind
                or crowded([starts[j] for j, p in acc.items() if light(p) == lt] + [t], WIN_MAX)):
            return False
        if t < HOOK_S and ((lt and t < LIGHT_START)                                           # C4 the hook: one light, one other
                           or any(starts[j] < HOOK_S and light(p) == lt for j, p in acc.items())):
            return False
        if sum(1 for p in acc.values() if p.get("type") == typ) + 1 > cap_of.get(typ, 0):     # C5 the caps
            return False
        if typ in GENERIC and sum(1 for p in acc.values() if p.get("type") in GENERIC) + 1 > generic:
            return False
        if _texty(pick):                                                                      # C6 texts apart
            for j, p in acc.items():
                if _texty(p):
                    other = p.get("type")
                    need = (BIG_GAP if typ == other == "bignum" else SAME_GAP if (lt and typ == other)
                            else LIGHT_GAP if (lt or light(p)) else TEXT_GAP)
                    if abs(t - starts[j]) < need:
                        return False
        if typ in ("nametag", "namebar") and _tagname(pick) in {_tagname(p) for p in acc.values()} - {""}:   # C7 one tag a name
            return False
        cap_ = _capname(pick)                                                                 # ... and a title's words once a
        if cap_ and any(_capname(p) == cap_ and "title" in (typ, p.get("type")) for p in acc.values()):   # video: no second
            return False                                                                      # title, not under a card either
        if not c8:
            return True
        before = max((j for j in acc if j < i), default=None)                                 # C8 never the same twice running
        after = min((j for j in acc if j > i), default=None)
        return not any(j is not None and (acc[j].get("type") == typ or _kin(acc[j]) == _kin(pick)) for j in (before, after))

    prio = {i: max(p["fit"] for p in o) + 8 * (run_pos[i] >= 3) + 6 * bool(stills[i - 1] and stills[i + 1])
            + 10 * rand(seed, shots[i].get("id"), "prio") for i, o in opts.items()}
    order = sorted(opts, key=lambda i_: (-prio[i_], _idkey(shots[i_].get("id")), i_))
    new, dead = set(), set()                               # this pass's own picks / the candidates the last rounds refused

    def take(i, c8, only=None):
        for pick in opts[i]:                               # its FIRST option the rules allow (only: of these types); none: plain
            if (only is None or pick["type"] in only) and fits(i, pick, c8):
                acc[i] = pick
                return True
        return False

    def repeats(i):
        around = (max((j for j in acc if j < i), default=None), min((j for j in acc if j > i), default=None))
        return any(j is not None and (acc[j].get("type") == acc[i]["type"] or _kin(acc[j]) == _kin(acc[i])) for j in around)

    topped = False
    while True:                                            # rounds, until one adds nothing (C8 inside ONE priority pass starves
        kept = set()                                       # it: nothing can ever land between two different neighbours)
        for only in (FIRST, None):                         # 1) by priority, every rule but C8: first the types a line asks
            for i in order:                                #    for, then every type
                if i not in acc and i not in dead and take(i, False, only):
                    kept.add(i)
        if not kept:
            if topped or len(acc) >= -(-N // 2):
                break
            topped, budget = True, -(-N // 2)              # the top-up: a video left under half its budget runs once more, with
            cap_of.update({t: n_card for t in B["top"]})   # frame and print up to the cards' cap - never past ceil(N / 2) (v4: the
            #                                                kinds B["top"] names: none the member's words or the style's use keep rare)
            dead.clear()
            continue
        again = True
        while again:                                       # 2) in video order: a pick of this round that repeats a neighbour's
            again = False                                  #    type takes another of its options, or goes
            for i in sorted(kept):
                if repeats(i):
                    del acc[i]
                    if not take(i, True):
                        kept.discard(i)
                        dead.add(i)
                    again = True
        new |= kept
        if kept:                                           # (the picture changed: the refused ones may fit now)
            dead.clear()
    for i in new:
        shots[i]["photofx"] = acc[i]
    rec["gen"] = G                                         # (the chooser's picks on this plan are this generation's)
    rec.pop("plain", None)                                 # (2026-12-06: generation 4's note - never left stale by generation 3)
    if look["parts"]:                                      # (v4) whose say this pass followed (hf/photofx.json "say")
        rec["say"] = look["parts"]
    else:
        rec.pop("say", None)
    done = count()
    if look["parts"] and log:
        log(f"[photofx] whose say: {'; '.join(look['parts'])}")
    if done and log:
        by_type = [(t, sum(1 for p in acc.values() if p.get("type") == t)) for t in TYPES]
        log(f"[photofx] {done} of {P} photos get a treatment ({', '.join(f'{t} {c}' for t, c in by_type if c)}) - the rest stay "
            f"plain; RONA_PHOTOFX=0 turns them off")
    return done
