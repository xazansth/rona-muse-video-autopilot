# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""The studio's niche topics - ONE list (RI3 M1-2a): the proven faceless niches the Niche finder's "start" rotates through
(nichestart.TOPICS - moved here verbatim, the same keys / labels / search words) and the scene memory's topic of a video
(scenemem's cells: topic | line kind | shape - an enum from KEYS, never the words it was read from).

topic_of(text) -> the one topic a niche's own words name, or "other": whole words and phrases only (never a part of a word). The
longest phrases are read first and their words are used up ("fighter jets" is military - its "jets" no longer aviation); a topic's
specific words count 1, its broad ones 0.5 - a word with another everyday meaning is broad ("tank", "map", "jet", "killer",
"movie"); "history" alone is History stories, "WW2 history" World War II, "World War I" / "WW1" history. A tie at the top goes to
the one SUBJECT among the tied topics ("Aviation disasters" is aviation, "Titanic disaster" ships), else "other" ("luxury yachts",
"murder mysteries"): a wrong topic would only make a hint a little off, so when in doubt "other". A possessive is its word
("Tesla's" = tesla). English words: a niche named in another language is mostly "other" (its cell is then the all-topics one).
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import re

# proven faceless niches (each: key, label shown to the member, search words). Broad on purpose: the breakout channel shows the
# angle that works THIS week inside it.
TOPICS = [
    ("history", "History stories", "history documentary"),
    ("ancient", "Ancient civilizations", "ancient civilization documentary"),
    ("wwii", "World War II", "ww2 history documentary"),
    ("medieval", "Medieval life", "medieval history explained"),
    ("mysteries", "Unsolved mysteries", "unsolved mystery documentary"),
    ("truecrime", "True crime", "true crime story documentary"),
    ("space", "Space & the universe", "space universe documentary"),
    ("whatif", "What if...? scenarios", "what if scenario explained"),
    ("science", "Science explained", "science explained documentary"),
    ("engineering", "Engineering & megaprojects", "megaproject engineering documentary"),
    ("aviation", "Aviation", "aviation history documentary"),
    ("military", "Military tech", "military technology explained"),
    ("ships", "Ships & the ocean", "ships ocean documentary"),
    ("cars", "Car industry stories", "car company story documentary"),
    ("business", "Business stories", "business documentary rise and fall"),
    ("finance", "Money & finance", "personal finance explained"),
    ("economy", "How countries make money", "country economy explained"),
    ("geography", "Geography & maps", "geography explained maps"),
    ("geopolitics", "Geopolitics", "geopolitics explained"),
    ("psychology", "Psychology", "psychology facts explained"),
    ("selfimprovement", "Self-improvement", "self improvement motivation stoic"),
    ("biographies", "Biographies", "biography documentary life story"),
    ("luxury", "Luxury & billionaires", "luxury billionaire lifestyle documentary"),
    ("animals", "Animals & nature", "animal documentary"),
    ("survival", "Survival stories", "survival story documentary"),
    ("disasters", "Disasters", "disaster documentary what happened"),
    ("tech", "Tech & AI", "technology ai explained"),
    ("food", "Food stories", "food history documentary"),
    ("sports", "Sports stories", "sports story documentary"),
    ("lore", "Movie & game lore", "lore explained"),
]
KEYS = tuple(k for k, *_ in TOPICS) + ("other",)

# topic -> (specific words / phrases: 1 each, broad ones: 0.5 each) - lower case, whole words, a phrase's words in order
KEYWORDS = {
    "history": ({"historical", "historic", "historian", "historians", "ww1", "wwi", "world war 1", "world war i", "world war one",
                 "first world war", "great war"}, {"history"}),
    "ancient": ({"ancient", "civilization", "civilizations", "civilisation", "civilisations", "egypt", "egyptian", "egyptians",
                 "pharaoh", "pharaohs", "pyramid", "pyramids", "roman", "romans", "rome", "greek", "greeks", "greece", "sparta",
                 "mesopotamia", "babylon", "sumerian", "sumerians", "aztec", "aztecs", "mayan", "mayans", "inca", "incas"},
                {"maya"}),
    "wwii": ({"ww2", "wwii", "world war 2", "world war ii", "world war two", "second world war", "nazi", "nazis", "hitler",
              "wehrmacht", "luftwaffe", "normandy", "d day", "stalingrad", "holocaust", "blitzkrieg"}, set()),
    "medieval": ({"medieval", "middle ages", "castle", "castles", "crusade", "crusades", "crusader", "crusaders", "viking",
                  "vikings", "feudal", "samurai"}, {"knight", "knights"}),
    "mysteries": ({"mystery", "mysteries", "unsolved", "unexplained", "paranormal", "conspiracy", "conspiracies", "disappearance",
                   "disappearances", "cryptid", "cryptids", "ufo", "ufos", "haunted", "creepy"}, set()),
    "truecrime": ({"true crime", "crime", "crimes", "criminal", "criminals", "murder", "murders", "serial killer", "serial killers",
                   "heist", "heists", "cold case", "cold cases", "mafia", "cartel", "cartels", "gangster", "gangsters",
                   "detective", "detectives"}, {"killer", "killers"}),
    "space": ({"space", "universe", "cosmos", "galaxy", "galaxies", "planet", "planets", "nasa", "spacex", "astronomy", "astronaut",
               "astronauts", "black hole", "black holes", "solar system", "mars"}, set()),
    "whatif": ({"what if", "hypothetical", "hypotheticals", "scenario", "scenarios"}, set()),
    "science": ({"science", "sciences", "scientific", "physics", "chemistry", "biology", "quantum"}, {"experiment", "experiments"}),
    "engineering": ({"engineering", "engineer", "engineers", "megaproject", "megaprojects", "megastructure", "megastructures",
                     "construction", "bridge", "bridges", "skyscraper", "skyscrapers", "tunnel", "tunnels", "infrastructure"},
                    {"dam", "dams"}),
    "aviation": ({"aviation", "aircraft", "airplane", "airplanes", "aeroplane", "aeroplanes", "plane", "planes", "airliner",
                  "airliners", "airline", "airlines", "boeing", "airbus", "learjet", "cessna", "helicopter",
                  "helicopters"}, {"flight", "flights", "jet", "jets", "pilot", "pilots"}),
    "military": ({"military", "military tech", "military technology", "army", "armies", "weapon", "weapons", "missile", "missiles",
                  "warship", "warships", "submarine", "submarines", "fighter jet", "fighter jets", "soldier", "soldiers",
                  "special forces"}, {"war", "wars", "tank", "tanks"}),
    "ships": ({"ship", "ships", "boat", "boats", "yacht", "yachts", "superyacht", "superyachts", "trawler", "trawlers", "nordhavn",
               "vessel", "vessels", "sailing", "sailboat", "sailboats", "catamaran", "catamarans", "shipwreck", "shipwrecks",
               "maritime", "titanic", "cruise ship", "cruise ships"}, {"ocean", "oceans", "sea", "seas"}),
    "cars": ({"car", "cars", "automotive", "automaker", "automakers", "supercar", "supercars", "tesla", "ferrari", "porsche",
              "lamborghini", "toyota", "bmw", "motorcycle", "motorcycles"}, set()),
    "business": ({"business", "businesses", "company", "companies", "startup", "startups", "entrepreneur", "entrepreneurs",
                  "corporation", "corporations", "rise and fall", "bankruptcy", "bankrupt", "ceo", "ceos"}, {"brand", "brands"}),
    "finance": ({"finance", "financial", "personal finance", "investing", "investment", "investments", "investor", "investors",
                 "stock market", "stocks", "crypto", "bitcoin", "budgeting", "retirement", "debt"}, {"money", "wealth"}),
    "economy": ({"economy", "economies", "economic", "economics", "gdp", "inflation", "recession", "countries make money",
                 "country economy"}, set()),
    "geography": ({"geography", "continent", "continents", "border", "borders"}, {"country", "countries", "map", "maps"}),
    "geopolitics": ({"geopolitics", "geopolitical", "superpower", "superpowers", "nato", "sanctions", "diplomacy"},
                    {"politics", "political"}),
    "psychology": ({"psychology", "psychological", "narcissist", "narcissists", "narcissism", "manipulation", "personality",
                    "dark psychology", "body language"}, {"mind", "brain"}),
    "selfimprovement": ({"self improvement", "motivation", "motivational", "stoic", "stoicism", "stoics", "discipline",
                         "productivity", "mindset", "habits"}, {"success"}),
    "biographies": ({"biography", "biographies", "life story", "life stories"}, set()),
    "luxury": ({"luxury", "billionaire", "billionaires", "millionaire", "millionaires", "mansion", "mansions", "lifestyle"},
               {"rich"}),
    "animals": ({"animal", "animals", "wildlife", "shark", "sharks", "whale", "whales", "predator", "predators", "dinosaur",
                 "dinosaurs", "lion", "lions", "bird", "birds", "insect", "insects"}, {"nature"}),
    "survival": ({"survival", "survive", "survived", "surviving", "survivor", "survivors", "stranded", "castaway", "castaways",
                  "lost at sea"}, {"rescue", "rescued"}),
    "disasters": ({"disaster", "disasters", "catastrophe", "catastrophes", "earthquake", "earthquakes", "tsunami", "tsunamis",
                   "hurricane", "hurricanes", "volcano", "volcanoes", "eruption"}, {"crash", "crashes", "accident", "accidents",
                                                                                     "tragedy", "tragedies"}),
    "tech": ({"tech", "technology", "technologies", "ai", "artificial intelligence", "robot", "robots", "robotics", "software",
              "computer", "computers", "gadget", "gadgets", "smartphone", "smartphones"}, set()),
    "food": ({"food", "foods", "cooking", "recipe", "recipes", "cuisine", "restaurant", "restaurants", "chef", "chefs"}, set()),
    "sports": ({"sport", "sports", "football", "soccer", "basketball", "nba", "nfl", "baseball", "tennis", "boxing", "ufc", "mma",
                "athlete", "athletes", "olympics", "olympic", "f1", "formula 1", "golf", "cricket"}, set()),
    "lore": ({"lore", "gaming", "video game", "video games", "anime", "marvel", "gta"},
             {"game", "games", "movie", "movies", "film", "films"}),
}
SUBJECT = frozenset({"ancient", "wwii", "medieval", "space", "engineering", "aviation", "military", "ships", "cars", "luxury",
                     "animals", "tech", "food", "sports", "lore"})   # (what a video is ABOUT: a tie with a genre goes to it)
MAX_TEXT = 300            # a niche's name is a few words: what is longer is read up to here only
_PHRASES = sorted([(p, key, w) for key, (strong, broad) in KEYWORDS.items() for p, w in [(x, 1.0) for x in strong]
                   + [(x, 0.5) for x in broad]], key=lambda x: (-len(x[0].split()), x[0]))   # (the longest phrases first)


def _words(text):
    """lower-case whole words (letters / digits of any script) of the first MAX_TEXT characters - a word the cut would split is
    left out; a possessive is its word ("Tesla's" -> tesla), any other apostrophe is dropped ("don't" -> dont)"""
    raw = str(text if text is not None else "")
    t = raw[:MAX_TEXT]
    if len(raw) > MAX_TEXT and re.match(r"\w", raw[MAX_TEXT]):
        t = re.sub(r"\w+$", "", t)                       # ("...ship|ping" cut at 300: no "ship")
    t = t.lower()
    t = re.sub(r"['’]s\b", "", t).replace("'", "").replace("’", "")
    return [w for w in re.split(r"[\W_]+", t) if w]


def topic_of(text):
    """the topic a niche's own words name -> a key of KEYS (never the text): the longest phrases first, each match using its words
    up; specific 1, broad 0.5; the best score - a tie goes to the one SUBJECT among the tied, else "other"; no hit -> "other".
    Never raises"""
    try:
        ws = _words(text)
    except Exception:                                    # noqa: BLE001 - (a text that cannot even be read: no topic)
        return "other"
    if not ws:
        return "other"
    joined = " " + " ".join(ws) + " "
    score = {}
    for p, key, w in _PHRASES:
        if f" {p} " in joined:
            score[key] = score.get(key, 0.0) + w
            while f" {p} " in joined:                     # (its words used up - every copy, side by side too: never counted again,
                joined = joined.replace(f" {p} ", " | ")  #  here or in another topic)
    if not score:
        return "other"
    top = max(score.values())
    tied = sorted(k for k, s in score.items() if s == top)
    if len(tied) == 1:
        return tied[0]
    subj = [k for k in tied if k in SUBJECT]
    return subj[0] if len(subj) == 1 else "other"
