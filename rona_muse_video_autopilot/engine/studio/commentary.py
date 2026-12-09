# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Commentary niches: a movie / comic / anime / game explainer is commentary ON a work, so its footage IS that work (the film's
trailers, clips, scenes and featurettes - official channels first, then any clean upload of its scenes -, the comic's panels /
covers / stills, the game's trailers and gameplay).

  python -m studio.commentary <slug>            is this project a commentary video? (who decided it, or what the words say)
  python -m studio.commentary <slug> on|off     Claude / the member decides: job.json options.commentary (+ plan.json when made)

WHO DECIDES (decided / for_plan / for_slug - what fetch, AI QC, rotate_queries, rushes catalog and handplan read): plan.json
"commentary": true / false written by Claude, a hand plan or `on|off` (no "commentary_by" key), else the request's
options.commentary (`on|off` above), else the catalog styles built on the real work (Comic Lore, Movie Explainer, Game Hype),
else the automatic planner's own answer (plan.json "commentary" + "commentary_by": "guess" / "request" / "style" - it always
writes it, false too; a "guess" shows as POSSIBLE in app.status show, and a re-plan guesses again). Those steps never guess from
words: the planner and the steps after it always agree. A plan made before 2026-10-28 (no key): its catalog style decides (the
three styles: commentary), else it is not one (as before).
detect(subject, text, style) is the GUESS, made only by the automatic planner (plan_gemini) and by app.status show (a POSSIBLE
block: Claude decides). It is conservative, because a franchise name is often an ordinary word (dune, halo, invincible,
transformers, black panther / widow, wolverine, "a marvel of engineering", "the call of duty", "Dr. Doom" = Nouriel Roubini) and
episode / series / villain / franchise / box office / multiverse / origin story are ordinary narration words in every niche:
  (1) a CLEAR name (only ever the work: "Doctor Doom", "X-Men", "Elden Ring", "Avengers Doomsday") in the plan's subject (not
      next to a business / merch / place word: "Pokemon cards", "Harry Potter Studio Tour", "Minecraft Education" - the script
      decides those), or an AMBIG one (Marvel, Black Panther, Dune, Halo ...) that IS the whole subject, with two STRONG words in
      the script;
  (2) the script uses STRONG words (comic, manga, anime, superhero, gameplay, live-action, post-credits, cinematic universe,
      "official trailer" ... - at least one per 400 words, two from 150 words on) and: two names (one CLEAR, or two different
      strong words), or one name + two non-generic work words, or four different work words with two strong ones;
  (3) loose=True only (app.status show: a POSSIBLE block, Claude decides - never the planner's guess): three different names,
      one of them CLEAR, at least one name per 400 words ("Spider-Man, the X-Men and the Fantastic Four"; a LEGO, toy, theme-park
      or Nintendo-stock script names three franchises too).
Work words count once per stem (trailer = trailers); "trailer park", "semi-trailer", "stand-up comic" are not work words; the
generic ones (the film, the game, episode, the series, season N, franchise, villain, variants, lore, Thor, Loki, Doom ...) never
reach a threshold by themselves. Movie / series recaps of works not in the lists and without those words stay OFF (stock, as
before): the catalog styles or `on` cover them.
WHAT IT SWITCHES ON (studio.fetch, plan_gemini, qc_gemini, rushes, handplan, jobs): all-licence YouTube + web image search for
every query; uploads whose title has no fan / AI / reaction / edit / essay word (NOT_WORK; a word the query itself names is
allowed: "Breaking Bad", "Toy Story"; an official channel's own "Recap" too) from ANY channel (2026-11-17, the owner's decision:
upload_why / work_title any_upload=True) - an official channel's (OFFICIAL: the studio / publisher / platform / official clip
channels, or a verified channel named like one) first, then clean re-uploads, scene / clip compilations (ANY_OK) and fan uploads
of the work's scenes; never another channel's trailer / teaser / "Official" title (CLAIM: the fakes) or subtitled upload
(SUBBED), and a re-upload's picture gets fetch's clean-picture checks (another creator's logo / watermark / captions, a QR
sponsor read); a GTA 6 video keeps official uploads only (any_upload=False: GTA 6 Farm's own switch decides other creators'
clips); the title must name the work (title_names: whole words, "GTA 6" = "Grand Theft Auto VI", "Dr." = "Doctor"), the hits
naming most of the query's names first (the character AND the film before the film alone); uploads up to 3 h long (Marvel's own
comic recaps); the face check is skipped only on uploads titled as a trailer / clip / scene (faces = characters); the picture check
(SigLIP) is off for them (it does not know the characters: title + channel decide, the line check looks); a trailer window is
taken when its SEEN edges are clean and no black frame is in view (clean_cuts.montage_* - fetch and clean_cuts at build time use
the same rule); comic panels / covers / stills from the web image search (the name words in the result, fan art / AI / toy /
cosplay / wallpaper / social sites skipped, unless the query names that word: "Toy Story"; never another part of the numbered work
the query names - a GTA 5 cover for GTA 6: other_part); NO local stock fallback (a name card
beats unrelated stock); a query with a news word (Game Hype's real-world news proof) is searched like ordinary news footage.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, sys
from studio.gate import _stem                        # plural / singular: one stem

STYLES = {"comiclore", "movie", "gamehype",           # catalog styles built on the real work (plan any_license: true)
          "gta_countdown", "gta_atlas", "gta_guide", "gta_reveal", "gta_doc", "gta_recap",   # + the GTA 6 Farm's style packs
          "gta_briefing"}
# names that are only ever the work / franchise / character: one in the subject = a commentary video
CLEAR = (r"marvel cinematic universe|marvel (comics|studios|movies?|films?|heroes|characters?|universe|series|trailers?)|"
         r"dc comics|dceu|dc universe|dc extended universe|dc (movies?|films?|studios|heroes)|x[- ]?men|spider-?verse|batman|"
         r"justice league|guardians of the galaxy|deadpool|galactus|ultron|doctor strange|doctor doom|aquaman|harley quinn|"
         r"avengers:? (endgame|infinity war|age of ultron|doomsday|secret wars)|"
         r"darth vader|mandalorian|star trek|lord of the rings|harry potter|game of thrones|house of the dragon|john wick|"
         r"dragon ball|attack on titan|jujutsu kaisen|my hero academia|death note|studio ghibli|evangelion|pok[eé]mon|"
         r"one punch man|hunter x hunter|fullmetal alchemist|jojo'?s bizarre adventure|solo leveling|spy x family|"
         r"vinland saga|frieren|squid game|shutter island|freddy krueger|"
         r"gta ?(v|vi|5|6|iv)|grand theft auto (v|vi|5|6|iv|san andreas|vice city)|legend of zelda|tears of the kingdom|"
         r"breath of the wild|elden ring|minecraft|fortnite|halo (infinite|[2-5])|resident evil|final fantasy|witcher|"
         r"metal gear|mortal kombat|red dead redemption|cyberpunk 2077|assassin'?s creed|sonic the hedgehog|"
         r"half-?life (2|3|alyx)|baldur'?s gate|call of duty:? (black ops|modern warfare|warzone)|hollow knight|skyrim|"
         r"league of legends|world of warcraft|genshin impact")
# names that are also ordinary words, animals, weapons, ships, places, nicknames ("the Black Widow" killer, "Dr. Doom" Roubini,
# the Black Panther Party, HMS Invincible, power transformers, the halo effect, "Super Mario" Draghi, "Master Chief" petty officer)
AMBIG = (r"marvel|mcu|avengers|spider-?man|superman|wonder woman|fantastic four|dr\.? doom|thanos|iron man|captain america|"
         r"black panther|wolverine|daredevil|black widow|scarlet witch|kang|magneto|silver surfer|green lantern|suicide squad|"
         r"thunderbolts|the boys|invincible|watchmen|star wars|jedi|sith|the hobbit|godzilla|king kong|transformers|"
         r"jurassic (park|world)|the matrix|dune|pixar|naruto|one piece|bleach|demon slayer|chainsaw man|dark souls|master chief|"
         r"grand theft auto|gta|zelda|call of duty|halo|the last of us|street fighter|red dead|god of war|super mario|mario kart|"
         r"half-?life|starfield|silent hill|overwatch|stranger things|breaking bad|the godfather|interstellar")
_CL, _AM = re.compile(r"\b(" + CLEAR + r")\b"), re.compile(r"\b(" + AMBIG + r")\b")
# work words: (key, words, weight) - 2 STRONG (only film / comic / game talk uses them), 1 normal, 0 GENERIC (any niche's narration:
# never decides alone). One key per stem: "trailer" / "trailers" / "official trailer" count once.
CUES = [("comic", r"comics?|comic books?", 2), ("graphic novel", r"graphic novels?", 2), ("manga", r"manga", 2),
        ("anime", r"anime", 2), ("superhero", r"superheroe?s?|supervillains?", 2),
        ("post-credits", r"(post|mid)[- ]credits?( scenes?)?", 2), ("cinematic universe", r"cinematic universe", 2),
        ("live-action", r"live[- ]action", 2), ("gameplay", r"gameplay", 2), ("cutscene", r"cut-?scenes?", 2), ("dlc", r"dlc", 2),
        ("boss fight", r"boss (fights?|battles?)", 2),
        ("trailer", r"(official|teaser|final) (trailer|teaser)s?|teaser trailers?|trailer #?\d+|tv spots?|"
                    r"trailers? (for|of) the (movie|film|show|series|game|sequel)", 2),
        ("video game", r"video ?games?", 1), ("sequel", r"sequels?|prequels?", 1), ("screenplay", r"screenplays?", 1),
        ("showrunner", r"showrunners?", 1), ("playable", r"playable", 1), ("multiplayer", r"multiplayer", 1),
        ("issue", r"issue #?\d+", 1), ("penciller", r"pencill?ers?|inkers?|writers? and artists?", 1),
        ("marvel lore", r"kree|skrulls?|vibranium|infinity (stones?|gauntlet)", 1),
        ("secret identity", r"secret identit(y|ies)|alter egos?", 1),
        ("trailer", r"trailers?|teasers?", 0), ("the film", r"the (movie|film)s?|films?'s", 0), ("the game", r"the game", 0),
        ("franchise", r"franchises?", 0), ("villain", r"villains?", 0), ("variant", r"variants?", 0),
        ("adaptation", r"adaptations?", 0), ("lore", r"lore", 0), ("origin story", r"origin stor(y|ies)", 0),
        ("publisher", r"publishers?", 0), ("multiverse", r"multiverses?", 0), ("box office", r"box office", 0),
        ("mutant", r"mutants?", 0), ("reboot", r"reboots?", 0), ("episode", r"episodes?", 0), ("series", r"the series", 0),
        ("season", r"seasons? \d+", 0), ("cameo", r"cameos?", 0), ("easter egg", r"easter eggs?", 0),
        ("spoiler", r"spoilers?", 0), ("myth name", r"thor|loki|joker|venom|hulk|doom", 0)]
_CUES = [(k, re.compile(r"\b(" + rx + r")\b"), w) for k, rx, w in CUES]
# not work words in these phrases: a towing / mobile-home trailer, a stand-up comedian
_NOT_CUE = re.compile(r"\b(stand-?up comics?|comic (relief|timing|sans)|trailer (parks?|homes?|hitch(es)?|trucks?)|"
                      r"(semi|tractor|horse|boat|travel|camper|utility|cargo|car|flatbed)[- ]?trailers?)\b")
# a subject that IS an ambiguous name may only add these words ("Black Panther movie" yes, "Black Panther Party" no)
_SUBJ_OK = set("the a and of movie movies film films comic comics series show season game games trailer anime manga saga "
               "universe franchise character characters lore explained ending story".split())
# ... and a subject with a CLEAR name next to one of these words is about the business / merch / place around the work, not
# commentary on it ("Pokemon cards", "Harry Potter Studio Tour", "Minecraft Education", "Marvel stock"): the script decides
_SUBJ_VETO = {_stem(w) for w in (
    "card stock share price toy lego figure figurine collectible collection merch merchandise park ride resort tour museum "
    "exhibition expo education school classroom location earning revenue sale profit company business brand market investing "
    "investment investor ipo valuation deal lawsuit layoff store shop hotel restaurant cafe").split()}

# search-hit titles of the work's own footage (a trailer / clip / scene ...: the face check is skipped on those)
WORK_TITLE = re.compile(r"\b(official|trailers?|teasers?|movie clip|clips?|scenes?|featurettes?|behind the scenes|sneak peek|"
                        r"tv spots?|gameplay|cutscenes?|final battle|fight scene|motion comic|animated series|opening|"
                        r"post[- ]credits?|mid[- ]credits?)\b", re.I)
# official channels (exact name, lowercase letters / digits only): the studio / publisher / platform / an official clip channel.
# Anything else - a fan, news or compilation channel named "Marvel Daily", "Nintendo Prime", "Legendary Gamer" - is not
OFFICIAL = {re.sub(r"[\W_]+", "", x.lower()) for x in (
    "Marvel Entertainment", "Marvel Studios", "Marvel HQ", "DC", "DC Comics", "DC Studios", "Warner Bros. Pictures",
    "Warner Bros.", "Warner Bros. Entertainment", "Warner Bros. UK & Ireland", "Warner Bros. Games", "Warner Bros. TV", "HBO",
    "HBO Max", "Disney", "Disney+", "Disney Plus", "Walt Disney Studios", "Walt Disney Animation Studios", "Pixar",
    "Disney Pixar", "Lucasfilm", "Star Wars", "Sony Pictures Entertainment", "Sony Pictures Animation", "Sony Pictures Classics",
    "Sony Pictures Home Entertainment", "Columbia Pictures", "Universal Pictures", "Universal Pictures UK", "Universal Pictures All-Access",
    "Illumination", "DreamWorks Animation", "Paramount Pictures", "Paramount Pictures UK", "Paramount Plus", "Paramount+",
    "20th Century Studios", "20th Century Fox", "Searchlight Pictures", "FX Networks", "Lionsgate", "Lionsgate Movies",
    "Lionsgate UK", "A24", "NEON", "Focus Features", "Legendary", "Legendary Entertainment", "Toho", "TOHO animation チャンネル",
    "Netflix", "Netflix Anime", "Still Watching Netflix", "Netflix Geeked", "Prime Video", "Prime Video UK", "Amazon Prime Video",
    "Amazon MGM Studios",
    "Apple TV", "Apple TV+", "AMC", "AMC+", "Peacock", "Hulu", "Crunchyroll", "Crunchyroll Collection", "Crunchyroll Dubs",
    "Funimation", "Aniplex USA", "Aniplex", "Toei Animation", "VIZ", "VIZ Media", "GKIDS Films", "MAPPA", "Movieclips",
    "Movieclips Trailers", "Movieclips Classic Trailers", "Movieclips Coming Soon", "JoBlo Movie Clips", "JoBlo Movie Trailers",
    "JoBlo Superheroes", "Rotten Tomatoes Trailers",
    "Rotten Tomatoes Classic Trailers", "Rotten Tomatoes TV", "KinoCheck", "KinoCheck.com", "FandangoMovieclips", "IMDb",
    "IGN", "IGN Movie Trailers", "GameSpot", "GameSpot Trailers", "The Game Awards", "Rockstar Games", "PlayStation", "PlayStation Europe", "Xbox",
    "Nintendo of America", "Nintendo UK", "Nintendo", "Ubisoft", "Ubisoft North America", "Bandai Namco Entertainment America",
    "BANDAI NAMCO Entertainment", "CAPCOM", "CAPCOM USA", "Square Enix", "Electronic Arts", "Bethesda Softworks",
    "Bethesda", "CD PROJEKT RED", "The Witcher", "Cyberpunk 2077", "SEGA", "Sonic the Hedgehog", "Epic Games", "Fortnite",
    "Minecraft", "Mojang Studios", "Blizzard Entertainment", "World of Warcraft", "Overwatch", "Riot Games", "League of Legends",
    "VALORANT", "Activision", "Call of Duty", "Halo", "Bungie", "Naughty Dog", "Insomniac Games", "Santa Monica Studio",
    "Konami", "HoYoverse", "Genshin Impact", "Larian Studios", "FromSoftware", "Bandai Namco", "The Official Pokémon YouTube channel",
    "Pokémon", "Final Fantasy", "Resident Evil")}
# a VERIFIED channel (yt-dlp channel_is_verified) whose name starts with a studio / platform / official clip-network word and
# has no fan / news word after it ("JoBlo Superheroes", "IGN Movie Trailers", "Prime Video India"; not "Nintendo Prime")
STUDIO = re.compile(r"^(marvel|dc|warner bros\.?|disney|pixar|lucasfilm|sony pictures|columbia pictures|universal pictures|"
                    r"paramount|netflix|hbo|prime video|amazon (prime video|mgm|studios)|apple tv|a24|lionsgate|20th century|toho|"
                    r"crunchyroll|funimation|aniplex|toei|viz media|rockstar games|playstation|xbox|nintendo|ubisoft|bandai namco|"
                    r"capcom|square enix|electronic arts|bethesda|cd projekt|sega|epic games|mojang|blizzard|riot games|"
                    r"ign|joblo|movieclips|rotten tomatoes|kinocheck|fandango|gamespot)\b", re.I)
FAN_CHANNEL = re.compile(r"\b(fans?|fandom|news|theor\w*|reacts?|reaction|explain\w*|edits?|review\w*|nerd\w*|geek\w*|insider|"
                         r"rumou?rs?|podcast|talks?|lore|daily|prime|life|hub|leaks?|central|facts|world|zone|universe|vault|"
                         r"gamers?|gaming|clips|lovers?|tv|channel|official fan|updates?|cinema\w*|movies hd|hd)\b", re.I)
# ... and what never is the real work: fakes, fan edits, AI, other creators' commentary, pirated episodes
NOT_WORK = re.compile(r"(?<!\w)(concept|fan[- ]?made|fanmade|fan film|fan edit|fan art|fanart|fan animation|fan cut|fan trailer|"
                      r"fake trailer|honest trailers?|pitch meeting|ai[- ](generated|trailer|art|movie|version|remake|cover)|"
                      r"\(ai\)|made (with|by) ai|midjourney|(open ?ai'?s? )?sora[- ](ai|2|generated|video)|openai'?s? sora|"
                      r"made (with|by|using) sora|parody|spoof|edit audio|amv|edits?|compilation|tribute|phonk|"
                      r"mashup|re-?cut|reacts?|reaction|reacting|first time watching|my thoughts|commentary|facecam|funny moments|"
                      r"review|breakdown|explained|explainer|easter eggs?|everything you missed|theory|theories|recap|ranked|"
                      r"ranking|top \d+|video essay|podcast|interview|livestream|live stream|let'?s play|walkthrough|full movie|"
                      r"full episode|episode \d+|s\d+ ?e\d+|abridged|dubbed|what if|in real life|unreal engine( \d)?|ue5|"
                      r"lyrics?|music video|toys?|lego|unboxing|cosplay|meme|leak(s|ed)?|rumou?rs?|news|breaking|confirmed|"
                      r"revealed|predictions?|everything we know|what we know)(?!\w)", re.I)
# fan art, AI art, toys, cosplay, wallpapers: never a panel / still of the work (web image search, commentary videos)
FAN_IMG = re.compile(r"(?<![a-z])(fan[- _]?art|fan[- _]?made|my art|commission(ed)?|cosplay(er)?|action[- _]figures?|figurines?|"
                     r"hot[- _]?toys|statues?|funko|lego|toys?|ai[- _](generated|art|image)|midjourney|stable[- _]diffusion|"
                     r"wallpapers?|concept[- _]art|redesign|fan[- _]?fiction|sketch(es)?|drew|drawing|"
                     r"mapping[- _]?project|fan[- _]?maps?|community[- _]?maps?|map[- _]?project)(?![a-z])", re.I)
#   (2026-11-08: a fan-made map - "GTA VI Mapping Project" names no fan word - is never an official still; it comes in only when the
#    query asks for it by name - the GTA planners do that only on a shot with "fan": {"name", "what"} - and studio.gtakit's game tag
#    labels it FAN PROJECT · NOT ROCKSTAR either way)
# words an OFFICIAL channel's own upload may carry: its own recap of the work ("The Comics History of Doctor Doom | Marvel Recap")
OFFICIAL_OK = {"recap"}
# 2026-11-17 (the owner's decision, V5.1: "the intentional limit should be lifted, its members call anyway and they just need
# brolls" - a member's Naruto video got no scene, every clip was a re-upload): a commentary video takes the work's own scenes from
# ANY uploader (upload_why / work_title any_upload=True) - an official channel's first, then clean re-uploads, scene / clip
# compilations and fan uploads of its scenes. Fair use stays the member's call, the credit stays. Still never another creator's
# voice or brand (NOT_WORK by title; fetch's face, QR and overlay checks on a re-upload's picture), a whole episode / film
# (NOT_WORK) or fan art passed off as official - so from a channel that is not the work's own:
ANY_OK = {"compilation", "dubbed"}  # a scene / clip compilation is the work's own scenes cut together ("All Doctor Doom Scenes");
#                                     a dub changes only the sound - fetch keeps the picture alone ("Naruto vs Pain English Dubbed")
# (2026-11-18 review) the labels of a CLEAN upload never refuse it: "No Commentary", "[NO COMMENTARY]", "Without Commentary", "No
# Facecam" say there is no other creator's voice or face - NOT_WORK's "commentary" / "facecam" are for uploads that HAVE one
CLEAN_LABEL = re.compile(r"(?<!\w)(?:no|without|w/o|zero|sans)[- ]+(?:commentary|facecam|face[- ]cam|webcam|cam|talking|"
                         r"voice[- ]?over)(?!\w)", re.I)
# ...and never another creator watching the work: a reaction / streamer channel ("Kev Reacts", "Anime Reactions") or a title of
# one ("xQc Watches Naruto vs Pain ...") - their face and voice over the work (2026-11-18 review: such an upload passed with a
# "scene" title, and the face check was off for it)
REACT_CHANNEL = re.compile(r"(?<![a-z])(reacts?|reactions?|reacting|watch(?:es|ing|[- ]?along)|vods?|streamers?)(?![a-z])", re.I)
REACT_TITLE = re.compile(r"(?<!\w)(watch(?:es|ing|[- ]?along)|live reaction|stream highlights|vods?)(?!\w)", re.I)
# ...and never a whole episode / film from another channel: only short excerpts a shot (its search found the scene, an arbitrary
# moment of a 24-min episode is no scene) - a scene / clip upload of REUP_MAX_S at most (an official channel's long recap: as before)
REUP_MAX_S = 20 * 60
# ...never a trailer / teaser / "Official" title: a fake ("FANTASTIC FOUR 2 - Official Teaser Trailer (2026)" by a concept-trailer
# channel) or a copy of the trailer its official channel has - that one goes first anyway
CLAIM = re.compile(r"\b(official|trailers?|teasers?|tv spots?|first look|sneak peek)\b", re.I)
# ...and never a subtitled upload: its uploader's captions burnt into the work's picture ("Eng Sub", "[ENG SUB]", "English
# Subbed", "(Sub)", "VOSTFR", "Legendado"; "English Dub" has none, "Sub-Zero" is no such word)
SUBBED = re.compile(r"[\[(]\s*(?:(?:en|eng|english)\s*)?sub(?:bed|s|titled|titles)?\s*[\])]|\b(?:eng(?:lish)?[- ]?sub(?:s|bed|"
                    r"titled|titles?)?|sub(?:bed|titled)|subtitles?|hard[- ]?subs?|vostfr|legendad[oa]s?|"
                    r"sub[- ](?:espa[ñn]ol|indo(?:nesia)?|eng(?:lish)?|ita(?:liano)?|thai|esp|pt-?br|portugu[eê]s|fr|ger|arabic)|"
                    r"(?:viet|thai|indo|multi)[- ]?subs?|subtitulad[oa]s?|sottotitol[oi]|untertitel(?:t|n)?|w/ ?subs?|"
                    r"with subs?)\b", re.I)   # (2026-11-18 review: "Sub Eng", "Vietsub", "Subtitulado", "w/ subs" passed)
# a query that asks for real-world news (Game Hype's "news clips / articles as proof"): searched like ordinary news footage
NEWS_Q = re.compile(r"\b(news|reports?|articles?|headlines?|earnings|investors?|analysts?|press release|ceo|lawsuit|layoffs?|"
                    r"delay(s|ed)?)\b", re.I)
# words a title may share with the query without naming the work (the name words decide)
STOP = set(("official trailer teaser tv spot clip clips scene scenes featurette featurettes movie movies film films comic comics "
            "marvel mcu dc studios studio cinematic universe gameplay game games video panel panels page pages cover covers "
            "still stills art artwork poster origin story lore first look new full hd 4k the and with from for of in on at "
            "a an his her their vs to is it by as or").split())
FRANCHISE = ("marvel", "mcu", "dc")   # STOP words that still name the work when a query has no other ("Marvel comic panel")
_ROMAN = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9"}


_BASE = ("marvel", "dc", "avengers", "gta", "halo", "callofduty", "halflife", "reddead", "jurassic")


def _nk(x):
    """one key per franchise: spider-man = spiderman, dr. doom = doctor doom, "Marvel Comics" = "Marvel" (a script that says both
    names ONE franchise), "Grand Theft Auto V" = "GTA" """
    k = re.sub(r"[^a-z0-9]", "", x.replace("grand theft auto", "gta"))
    k = "doctordoom" if k == "drdoom" else k
    return next((b for b in _BASE if k.startswith(b)), k)


def detect(subject="", text="", style=None, loose=False):
    """(True / False, reason) - the GUESS: is this a movie / comic / anime / game commentary video? (rules in the module docstring;
    loose=True = also rule 3, only for app.status show's POSSIBLE block)"""
    if style in STYLES:
        return True, f"style {style} is built on the real work"
    subj, t = " ".join((subject or "").lower().split()), " " + " ".join((text or "").lower().split()) + " "
    t = _NOT_CUE.sub(" ", t)
    cues, n_strong = {}, 0                                # key -> its highest weight; n_strong = strong words said (times)
    for k, rx, w in _CUES:
        n = len(rx.findall(t))
        if n:
            cues[k] = max(cues.get(k, -1), w)
            n_strong += n if w == 2 else 0
    strong = sorted(k for k, w in cues.items() if w == 2)
    work = sorted(k for k, w in cues.items() if w >= 1)
    nw = len(t.split())                                   # a long script: one strong word per 400 words, two from 150 words on
    need = max(2 if nw >= 150 else 1, nw // 400)          # (one aside about the comic / the games in a history video is not
    clear = {_nk(m.group(0)) for m in _CL.finditer(t)}    # a commentary video)
    amb = {_nk(m.group(0)) for m in _AM.finditer(_CL.sub(" # ", t))} - clear
    m = _CL.search(subj)
    if m and not ({_stem(w) for w in re.findall(r"[a-z0-9']+", subj.replace(m.group(0), " "))} & _SUBJ_VETO):
        return True, f"subject names '{m.group(0)}'"
    m = _AM.search(subj)
    if m and not (set(re.findall(r"[a-z0-9']+", subj.replace(m.group(0), " "))) - _SUBJ_OK) and len(strong) >= 2 \
            and n_strong >= max(2, need):
        return True, f"subject '{m.group(0)}' + work words {', '.join(strong[:4])}"
    names = sorted(clear | amb)
    if strong and n_strong >= need:
        if len(names) >= 2 and (clear or len(strong) >= 2):
            return True, f"names {', '.join(names[:4])} + {', '.join(strong[:3])}"
        if names and len(work) >= 2:
            return True, f"name '{names[0]}' + work words {', '.join(work[:4])}"
        if len(cues) >= 4 and len(strong) >= 2:
            return True, f"work words {', '.join(sorted(cues)[:6])}"
    n_names = len(_CL.findall(t)) + len(_AM.findall(_CL.sub(" # ", t)))   # name mentions (times)
    if loose and clear and len(names) >= 3 and n_names >= need:   # (3) a hint for Claude only: no work word at all
        return True, f"names {', '.join(names[:4])} (no work words: possible)"
    return False, (f"{len(cues)} work word(s), {len(strong)} strong ({n_strong}x, {need} needed)"
                   + (f", names {', '.join(names[:3])}" if names else ""))


def _script(slug):
    """the narration of a project (words.json, else script.txt) - '' when there is none yet"""
    root = os.path.join("projects", slug)
    try:
        return " ".join(w["w"] for w in json.load(open(os.path.join(root, "words.json"), encoding="utf-8"))["words"])
    except Exception:
        pass
    try:
        return open(os.path.join(root, "script.txt"), encoding="utf-8").read()
    except Exception:
        return ""


def _read(slug, name):
    try:
        return json.load(open(os.path.join("projects", slug, name), encoding="utf-8")) if slug else {}
    except Exception:
        return {}


GUESS = "the automatic planner's guess from the words"


def who(slug=None, plan=None):
    """(True / False / None, why, by): by = None when Claude / the member decided in plan.json (no "commentary_by" key),
    "request" (options.commentary), "style" (a catalog style built on the work) or the automatic planner's answer ("guess", or
    the "request" / "style" it wrote down then). plan=None reads projects/<slug>/plan.json"""
    plan = _read(slug, "plan.json") if plan is None else (plan or {})
    by = plan.get("commentary_by")
    if isinstance(plan.get("commentary"), bool) and not by:
        return plan["commentary"], "plan.json says so", None
    o = _read(slug, "job.json").get("options") or {}
    if isinstance(o.get("commentary"), bool):
        return o["commentary"], "the request says so", "request"
    style = plan.get("style") or o.get("style")
    if style in STYLES:
        return True, f"style {style} is built on the real work", "style"
    if isinstance(plan.get("commentary"), bool):          # the automatic planner's own answer (fetch follows it)
        return plan["commentary"], (GUESS if by == "guess" else f"the planner's answer ({by})"), str(by)
    return None, "", None


def decided(slug=None, plan=None):
    """(True / False, why) when someone decided - plan.json "commentary" (Claude / `on|off`), the request's options.commentary,
    a catalog style built on the work, else the automatic planner's written answer (why == GUESS: only a guess) - else
    (None, ''). plan=None reads projects/<slug>/plan.json"""
    d, why, _by = who(slug, plan)
    return d, why


def for_plan(plan, slug=None):
    """(True / False, why) for a plan.json: only what was decided or what the planner wrote down (decided) - never a NEW guess
    from words, so the planner and every later step agree; no decision = False (a plan made before 2026-10-28 in another style,
    a hand plan without the key)"""
    d, why = decided(slug, plan or {})
    return (d, why) if d is not None else (False, 'no "commentary" decision (plan.json / the request / a catalog style)')


def for_slug(slug):
    """for_plan of projects/<slug>/plan.json (none yet: the request's options.commentary / style decide)"""
    return for_plan(_read(slug, "plan.json"), slug)


def _norm(s):
    """lower-case words of a title / query, the same names spelled the same: GTA = Grand Theft Auto, VI = 6, Spider-Man = Spiderman"""
    s = (s or "").lower().replace("grand theft auto", "gta")
    s = re.sub(r"\bdr\b\.?", "doctor", s)                 # "Dr. Doom" = "Doctor Doom"
    s = re.sub(r"\b(spider|iron|ant|bat|super|aqua)[- ](man|woman|girl)\b", r"\1\2", s)
    s = re.sub(r"\bx[- ]men\b", "xmen", s)
    return [_ROMAN.get(w, w) for w in re.split(r"[^\w]+", s) if w]


def name_words(query):
    """the words of a search that name the work / character (not 'official trailer scene'); a query of only such words keeps its
    franchise word ("Marvel comic panel" -> ["marvel"]) so the name filter never switches off"""
    ws = [w for w in _norm(query) if (len(w) > 1 or w.isdigit()) and w not in STOP]
    return ws or [w for w in _norm(query) if w in FRANCHISE]


def names_in(words, text):
    """min(2, n) of the name words are WHOLE words of the text (singular / plural alike; 'ra' is not in 'trailer', 'iron man' is
    not 'IRONMAN')"""
    if not words:
        return True
    have = {_stem(w) for w in _norm(text)}
    return sum(_stem(w) in have for w in words) >= min(2, len(words))


def title_names(query, title):
    """a search hit is about the work the query names: min(2, n) of the query's name words are in its title ("Doctor Doom Fantastic
    Four trailer" keeps "The Fantastic Four: First Steps | Official Trailer", drops "DOOM: The Dark Ages" and any "Official Trailer";
    "GTA 6 official trailer" keeps "Grand Theft Auto VI Trailer 2")"""
    return names_in(name_words(query), title)


def name_hits(query, title):
    """how many different name words of the query the title names (the hits naming the character AND the film go first)"""
    have = {_stem(w) for w in _norm(title)}
    return sum(_stem(w) in have for w in set(name_words(query)))


# a numbered work (GTA 6 = GTA VI = Grand Theft Auto VI, Spider-Man 2, Dune Part Two, Star Wars Episode IV, Fantastic Four #5):
# a web picture that names ANOTHER number right after the work's name is another game / film / issue - a member got the GTA 5
# cover for a GTA 6 line (2026-11-07): fetch.web_image refuses it (other_part)
_PART_ROMAN = {"ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11, "xii": 12,
               "xiii": 13, "xiv": 14, "xv": 15, "xvi": 16}            # (never "i": it is a word)
_PART_SAID = dict(zip("one two three four five six seven eight nine ten".split(), range(1, 11)))   # only after a part word
_PART_WORD = {"part", "chapter", "episode", "ep", "season", "book", "vol", "volume", "issue", "no"}
_PART_NAME = {"story", "movie", "game", "comics"}   # STOP words a numbered work's name may end on: Toy Story 5, Detective Comics 27
_NOT_PART = {144, 240, 360, 480, 540, 576, 720}  # video sizes (1080, 1920, a year: 4 digits are never a part number)


def _part_words(text):
    """the words of a title / page / URL for part numbers: every separator a space (grand-theft-auto-v, Grand_Theft_Auto_V.png,
    %20), a number glued to a name stands apart (gta6, spiderman2), GTA = Grand Theft Auto and II-IX = 2-9 as in _norm"""
    from urllib.parse import unquote
    s = re.sub(r"[\W_]+", " ", unquote(text or "").lower()).replace("grandtheftauto", "gta")
    out = []
    for w in _norm(s):
        m = re.fullmatch(r"([a-z]{2,})(\d{1,3})", w)
        out += [m.group(1), m.group(2)] if m else [w]
    return out


def _part_no(w, said=False):
    """a part number or None: 6, VI, after a part word also Six; never 0, a 0-led number (an "01" picture), a video size or 4+
    digits (a year, 1080 / 1920, a picture's id)"""
    if w.isdigit():
        return int(w) if w[0] != "0" and len(w) < 4 and int(w) not in _NOT_PART else None
    return _PART_ROMAN.get(w) or (_PART_SAID.get(w) if said else None)


def parts(text, names):
    """{name word: {part numbers}} that the text names RIGHT AFTER one of these name words: "GTA 6", "GTA VI", "gta6", "gta-vi" =
    {gta: {6}}, "gtav" = {gta: {5}}, "Star Wars Episode IV" = {wars: {4}}, "Dune: Part Two" = {dune: {2}}, "Fantastic Four Vol 1 5"
    = {four: {5}} (issue 5 of volume 1). A number anywhere else is no part: "GTA 6 Trailer 2" = {gta: {6}}"""
    ws, out = _part_words(text), {}
    for i, w in enumerate(ws):
        base = w if w in names else next((b for b in names if len(b) > 2 and w.startswith(b) and w[len(b):] in _PART_ROMAN), None)
        if base is None:
            continue
        nxt, n = ws[i + 1:i + 4], None
        if base != w:                                       # a roman number glued to the name: gtav, gtavi
            n = _PART_ROMAN[w[len(base):]]
        elif nxt and _part_no(nxt[0]) is not None:
            n = _part_no(nxt[0])
        elif len(nxt) > 1 and nxt[0] in _PART_WORD and _part_no(nxt[1], said=True) is not None:
            n = _part_no(nxt[1], said=True)                 # Episode IV, Part Two, Season 4
            if nxt[0] in ("vol", "volume") and len(nxt) > 2 and _part_no(nxt[2]) is not None:
                n = _part_no(nxt[2])                        # Vol 1 5 = issue 5 (how comic databases name a cover)
        if n is not None:
            out.setdefault(base, set()).add(n)
    return out


def other_part(query, text):
    """the web picture's title / page / URL names ANOTHER part of the numbered work the query names (a GTA 5 cover for "GTA 6
    cover art") -> e.g. "gta 5 (the search: gta 6)", else None. Only the query's own numbered names count; a picture naming the
    same number (GTA VI for GTA 6) or no number ("Spider-Man" for "Spider-Man 2": often the work's own page leaving it out - the
    name-word rule still decides it) passes. A query that names no number ("GTA cover art") never refuses anything"""
    names = {w for w in _part_words(query) if (w not in STOP or w in _PART_NAME) and w not in _PART_WORD
             and len(w) > 1 and not w.isdigit() and w not in _PART_ROMAN}
    want = parts(query, names)
    for w, got in (parts(text, set(want)).items() if want else ()):
        if got - want[w]:
            return f"{w} {min(got - want[w])} (the search: {w} {'/'.join(map(str, sorted(want[w])))})"
    return None


def official_channel(channel, verified=None):
    """the studio / publisher / platform / an official clip or trailer channel uploaded it: an exact name of OFFICIAL, or a
    verified channel whose short name starts with a studio word and has no fan / news word ("Marvel Daily", "Nintendo Prime",
    "Legendary Gamer", "Disney Plus Daily", "HBO Max Leaks" are not)"""
    ch = (channel or "").strip()
    if re.sub(r"[\W_]+", "", ch.lower()) in OFFICIAL:
        return True
    m = STUDIO.search(ch) if verified else None
    return bool(m and len(ch.split()) <= 4 and not FAN_CHANNEL.search(ch[m.end():]))   # the words AFTER the studio's name


def not_work(title, query="", official=False, any_upload=False):
    """the first fan / AI / reaction / edit / essay / news word of a title that the query does not name itself (None = none):
    "Breaking Bad - Official Trailer" for "Breaking Bad official trailer", "Toy Story 5 | Official Teaser" for "Toy Story 5 teaser"
    pass, "Doctor Doom Edit 4K" does not; official=True (an official channel's upload): its own recap passes too; any_upload=True
    (a commentary video that takes any upload, 2026-11-17): a scene / clip compilation passes too (ANY_OK)"""
    said = set(name_words(query))
    for m in NOT_WORK.finditer(CLEAN_LABEL.sub(" ", title or "")):   # ("No Commentary" / "No Facecam": a clean upload's label)
        w = m.group(0).lower()
        if (official and w in OFFICIAL_OK) or (any_upload and w in ANY_OK):
            continue
        ws = [w for w in _norm(m.group(0)) if w not in STOP]
        if not ws or not all(w in said for w in ws):
            return m.group(0)
    return None


def upload_why(title, channel="", query="", verified=None, any_upload=False, dur=None):
    """why a search hit is NOT the work's own footage for a commentary video -> the reason, None = it is (work_title). An official
    channel's upload (official_channel) passes with no fan / AI / reaction / edit / essay word the query does not name (not_work;
    its own recap too). Another channel's: never with any_upload=False (a GTA 6 video, every older caller: official uploads only);
    with any_upload=True (2026-11-17, the owner's decision) when its title has none of those words either (a scene / clip
    compilation passes: ANY_OK), no trailer / teaser / "Official" claim (CLAIM: a fake, or a copy of the official trailer) and no
    subtitle word (SUBBED: its uploader's captions) - a clean re-upload, a compilation or a fan upload of the work's own scenes
    ("All Doctor Doom Scenes [4K]", "Naruto vs Pain Full Fight"); "Doctor Doom Edit 4K | Fantastic Four scene" never. 2026-11-18
    review: also never from a reaction / streamer channel or a title of one (REACT_CHANNEL / REACT_TITLE), nor longer than
    REUP_MAX_S (dur, the hit's length: a whole episode / film); a clean upload's own label ("No Commentary") never refuses it"""
    off = official_channel(channel, verified)
    if not off and not any_upload:
        return "not an official channel's upload"
    m = not_work(title, query, official=off, any_upload=any_upload)
    if m:
        return f"not the work itself: '{m.lower()}' in title"
    if off:
        return None
    m = CLAIM.search(title or "")
    if m:
        return (f"'{m.group(0).lower()}' in title on a channel that is not the work's own: a trailer / an \"Official\" upload "
                f"from another channel is a fake or a copy (the official channel's own goes first)")
    m = SUBBED.search(title or "")
    if m:
        return f"'{m.group(0).strip().lower()}' in title: its uploader's subtitles burnt into the picture"
    m = REACT_CHANNEL.search(channel or "")
    if m:
        return f"'{m.group(0).lower()}' in the channel's name: a reaction / streamer channel (another creator's face and voice)"
    m = REACT_TITLE.search(title or "")
    if m:
        return f"'{m.group(0).lower()}' in title: another creator watching the work (their face and voice over it)"
    if dur and float(dur) > REUP_MAX_S:
        return (f"{float(dur) / 60:.0f} min long on a channel that is not the work's own: a whole episode / film - only short "
                f"excerpts (a scene / clip upload of {REUP_MAX_S // 60} min at most)")
    return None


def work_title(title, channel="", query="", verified=None, any_upload=False, dur=None):
    """the work's own footage (upload_why is None): an official channel's upload with no fan / AI / reaction / edit / essay word in
    the title (not_work); any_upload=True (a commentary video, 2026-11-17): a clean upload of the work's scenes from any channel
    too. Never another creator's essay, edit or reaction ("Doctor Doom Edit 4K | Fantastic Four scene")"""
    return upload_why(title, channel, query, verified, any_upload, dur) is None


# a web IMAGE of the work (2026-11-17 15:45, the same decision: its stills / panels / screenshots from ANY web page - fan wikis,
# reviews, news, any uploader - the publisher's / a database's own ranked first): its PAGE title says what the page is ("Pain |
# Narutopedia | Fandom", "Episode 167 Review", "Everything we know about ..."), never what the picture is - not_work's words refused
# them all. Only the words that say the PICTURE is not the work refuse it (FAN_IMG: fan art, AI, toys, cosplay, wallpapers, too)
IMG_NOT_WORK = re.compile(r"(?<!\w)(concept|fan[- ]?made|fanmade|fan film|fan edit|fan art|fanart|fan animation|fan cut|"
                          r"fan trailer|fake trailer|parody|spoof|amv|edits?|mashup|meme|what if|in real life|unreal engine( \d)?|"
                          r"ue5|ai[- ](generated|art|image|version|remake|cover)|\(ai\)|made (with|by) ai|midjourney|toys?|lego|"
                          r"cosplay|redesign|abridged)(?!\w)", re.I)


def img_not_work(title, query=""):
    """the first word of a web image's PAGE title saying the PICTURE is not the work itself (a fan edit, an AI image, a toy, a
    cosplay ...) that the query does not name (None = none) - never a word about the page: a wiki's "Episode 167", a review, a
    recap, an explainer, news (2026-11-17 15:45: a commentary video's stills from any web page)"""
    said = set(name_words(query))
    for m in IMG_NOT_WORK.finditer(title or ""):
        ws = [w for w in _norm(m.group(0)) if w not in STOP]
        if not ws or not all(w in said for w in ws):
            return m.group(0)
    return None


def fan_img(text, words=()):
    """the first fan art / AI / toy / cosplay / wallpaper word of a web image result that the query's own name words do not name
    (None = none): "Toy Story", "The LEGO Movie", a "Batman statue" the query asks for pass"""
    said = {_stem(w) for w in words or ()}
    for m in FAN_IMG.finditer(text or ""):
        ws = [w for w in re.split(r"[\W_]+", m.group(0).lower()) if w]
        if not ws or not all(_stem(w) in said for w in ws):
            return m.group(0)
    return None


def footage_title(title):
    """the title says trailer / teaser / clip / scene / gameplay ...: the work's own footage (its faces are the characters)"""
    return bool(WORK_TITLE.search(title or ""))


def _set(slug, on):
    """`on|off`: the request's options.commentary (+ plan.json "commentary" when the plan exists)"""
    from studio import teamflag as _tf                                  # Team mode: never on a video sent to the other PC
    _tf.guard(slug, "change its commentary setting", os.path.join("projects", slug))
    done = []
    pj = os.path.join("projects", slug, "job.json")
    if os.path.exists(pj):
        from app.status import _load, _save
        p, j = _load(slug)
        j.setdefault("options", {})["commentary"] = on
        _save(p, j); done.append("job.json options.commentary")
    pp = os.path.join("projects", slug, "plan.json")
    if os.path.exists(pp):
        plan = json.load(open(pp, encoding="utf-8"))
        plan["commentary"] = on
        plan.pop("commentary_by", None)                  # Claude / the member decided: no longer the planner's guess
        if on:
            plan["any_license"] = True
        tmp = pp + f".{os.getpid()}.tmp"
        json.dump(plan, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        os.replace(tmp, pp); done.append("plan.json")
    return done


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    if len(sys.argv) < 2:
        sys.exit("usage: python -m studio.commentary <slug> [on|off]")
    if len(sys.argv) > 2 and sys.argv[2] in ("on", "off"):
        w = _set(sys.argv[1], sys.argv[2] == "on")
        print(f"[commentary] {sys.argv[1]}: {sys.argv[2].upper()} -> " + (", ".join(w) if w else "no job.json / plan.json - nothing written"))
        sys.exit(0 if w else 1)
    d, why = decided(sys.argv[1])
    if d is None or why == GUESS:
        g, gwhy = detect("", _script(sys.argv[1]), None, loose=True)
        print(f"[commentary] {sys.argv[1]}: " + (f"the automatic planner guessed {'YES' if d else 'no'}, " if d is not None else
                                                "not decided - ") + f"the words say {'POSSIBLY YES' if g else 'no'} ({gwhy}); "
              f"python -m studio.commentary {sys.argv[1]} on|off decides")
    else:
        print(f"[commentary] {sys.argv[1]}: {'YES' if d else 'no'} ({why})")
