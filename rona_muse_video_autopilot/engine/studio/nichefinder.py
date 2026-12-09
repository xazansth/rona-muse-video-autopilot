# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""NICHE FINDER - find channels and niches like NexLev / Algrow / vidIQ do, from public YouTube pages, judged by Claude (no paid API).
Research behind every number: research/nichefinder/LESSONS.md (16 expert videos) - the rules a member needs ship in PLAYBOOK below.

  python -m studio.nichefinder search "<seed niche or keyword>" [--shorts|--long] [--max-age 12] [--min-ratio 0] [--channels 15]
                                   [--max-subs 0] [--min-subs 0] [--related 4] [--fresh]
        YouTube search (relevance + this year, long / shorts filters) + featured channels of the best hits + every channel's
        uploads -> outlier scores (x channel median), views/sub, age, cadence, monthly views + revenue ESTIMATES, opportunity score,
        niche saturation verdict -> library/nichefinder/runs/<run>/report.json + report.html
        SIMILAR CHANNELS: a seed that is ONE channel link / @handle / video / Short link (= its channel) -> "Channels like <name>": that
        channel pinned first (row link "ref", never filtered), the channels it features ("featured"), then the search of the niche words
        read_link() + link_niche() derive from its channel (the saturation check's: words / hashtags its titles repeat; 2+ words of the
        channel's own name dropped); mode = --long / --shorts, else the video's format, else the channel's main one; --max-age is not
        applied (similar = whatever the age). Every search: a [plan] line before the searches (upper bound, skipped when they are cached),
        an exact one once the channels are picked, the real count at the end; all searches empty (YouTube refusing) = stop, nothing saved
  python -m studio.nichefinder analyze <channel url | @handle | video url>     deep look + a prompt file for Claude's verdict
  python -m studio.nichefinder save <request id | channel id> <answer.md>         store Claude's verdict (or ideas) for the page
  python -m studio.nichefinder ideas <channel url> [--to-scripts] [--angle "..."] [--from-comments]  outlier titles -> title templates +
                                   an ideas prompt; --to-scripts also opens a Script Reaper catalogue request on the best outlier video
                                   (+ the comment miner's AUDIENCE SAYS block and corrections as SOURCES TO CHECK when its comments were
                                   mined); --from-comments puts the top 10 viewer wants (studio.nichecomments) into the ideas prompt
  python -m studio.nichefinder clone <channel url> [--name "My Style"]          Video Reaper request from its best outlier ("reap my style")
  python -m studio.nichefinder next | list | auto [<rid>|--check] | prompt <rid>  the Claude queue (like studio.scripter); a request of kind
                                   "comments" is sent to studio.nichecomments (its prompt, auto and save); a request that cannot be prepared
                                   or fails in auto is marked error, never left "running"
  python -m studio.nichefinder channel <url> [--fresh] [--videos]                 raw channel data + metrics (debug / hand checks);
                                   --videos: its uploads too, one plain line each (the list Claude checks a story against): its
                                   newest 60 videos / 48 Shorts (a deep read 150 / 96), read within 3 days - a list that long says so
                                   in its header (an older or brand-new telling shows in demand's channel column; --fresh reads it again)
  python -m studio.nichefinder demand "<subject>" [--n 40] [--fresh]             its proven demand: the YouTube search's videos on that
                                   subject, most viewed first (views, channel, age, title, link) - the cached flat search the checks use
                                   (1 call, no login, under the shared lock). Claude's tool for "Find my next video": never raw yt-dlp
                                   (it fails behind an antivirus' HTTPS scan; this one reads through truststore); a search that failed
                                   says FAILED and exits 1 (never "0 videos")
  python -m studio.nichefinder saturation <video | Short | channel | @handle | "niche words"> [--niche "reddit stories"]
                                   [--mine "impressions=120,000; ctr=1,8; views=2100; x=yes"] [--shorts|--long] [--channels 14] [--fresh]
                                   ONE link -> is it saturated? (page: the big box at the top; --niche = the niche in your words next to the link)
  python -m studio.nichefinder selftest                                           offline regression (Studio calibration + niche checks), 0 requests

SATURATION (one box, Rona's rules first - research/nichefinder/saturation_*.md, 5 videos):
  The link gives the niche: a video's title + tags + the words its channel's titles keep repeating (+ the dominant title FORMAT, e.g.
  "what if", "explained", "for sleep"); a channel's best recent outlier; a phrase is used as typed. Evidence, with as few calls as possible
  (everything cached: searches 1 day, channels 3 days, result 1 day): YouTube search this year / this month / all time (Shorts: "#shorts"
  search + the hashtag feed + one watch page per top Short), the exact topic, similar (featured) channels, then ONE flat list per
  competitor (light_channel: subs + last 50 uploads = 2 pages / last 48 Shorts) + at most 10 watch pages where a list has a hole (a small
  channel's newest 1k+ Short date, when the top format channels started, collaboration uploads' views) - a cold check is ~25-45 YouTube
  calls (every page counted), a warm one 0. A one-word / generic niche ("story", "fight"), a creator brand (10M+ subs with a host), a guru
  video about niches, a TikTok / Instagram link, several different links in the one box (one link per check: sat_links) or text with no
  niche word are refused or flagged on the card (a banner + low confidence).
  NO DATA / INCOMPLETE (a search failed, > 30 % of the competitors could not be read) get no score and are reused 10 minutes only.
  Criteria (each = number + reading + why; score = weighted mean, 0 open .. 100 saturated):
    Rona 2  channels < 500 subs (and < 5k) with a 1k+ video in the last 90 days - yes = new channels stand a chance (weight 22)
    Rona 1  milked? (public proxy for "impressions high, CTR low"): latest 10 uploads vs the 30 before on the format channels, outlier
             rate 1-3 months vs 3-12 months, this year's top hits vs the format's all-time hits (Shorts: the format channels' best of
             their latest 15 vs their older ones, per channel, without the link's own video or one-off spikes) (18); MILKED from this
             proxy needs 4+ format channels besides the link's own; copycats = the same title formula + topic words on different
             channels, judged on the words BEYOND the niche's own + channels re-posting the link's title (Jake Thomas), < 25 % varied /
             > 50 % copy-saturated (10)
    Rona 3  leaked: niche-reveal / "faceless niche" videos naming it (count, dates, views) + new format channels in 90 days; X / Twitter
             is NOT checked (its search needs a login and we never scrape behind one) - the member can tick "I saw it revealed" (x=yes) (10)
    Steffen  small winners (< 100k subs, median >= subs): 1-4 open, 5+ crowding; dedicated channels at 100k+ / 1M+; failing small
             channels; niche age = since when the format channels make THIS format (their oldest on-niche upload, never the channel's
             own age; < 6 months open, 24 = rinsed, Leo); this exact topic made > 3 times = needs a new angle
    Alex     top-5 channels' share of the last 90 days' views (10+ channels; 6-9 = the biggest one's share; Shorts = each channel's latest
             15 Shorts); new channels' (< 1 year) median views vs the established ones'
    Studio   the member's own numbers (--mine / the page fold-out), CALIBRATED (weight 25; studio_read, research/wizofyt/LESSONS.md build 4):
             CTR falls as impressions grow into Browse / TV, so it is judged against the normal band for that many impressions (CTR_SCALE):
                 impressions   normal CTR   MILKED below (with >= 10k impressions)
                 under 100k     4-8 %        3 %   (Rona's original line)
                 100k-1M        3-6 %        2.2 %
                 1M-10M         2.5-5 %      1.8 %
                 10M+           2-4 %        1.5 % (study: the P-47 video, 18.9M impressions at 3.3 %, $14.2K = the channel's best video)
             ctr_channel (your channel's average) counts too (>= 0.9x it = normal) - only when it is not under the band's milked floor
             itself (both under = MILKED: "the whole channel is under the floor"); without impressions there is no band: never MILKED,
             only "fine at any scale" (4 %+), "add impressions" (2-4 %) or "below" (under 2 %); never MILKED with 500k+ views or $3K+
             revenue (a winner with weak packaging: test thumbnails); a later paste of the same link (>= 2 days, library/nichefinder/mine/):
             CTR x < 0.85 = falling (the only "confirmed" MILKED), impressions x1.2+ with the CTR holding = rising (cancels a Studio-only
             MILKED), anything else = flat (not confirmed). AVD is read against the length (AVD_SCALE: under 8 min 40-60 %, 8-20 min
             30-50 %, 20-40 min 25-40 %, 40+ min 18-30 % or 10+ minutes watched) and is never a saturation input.
             Keys: impressions, ctr, views, avd (% or m:ss), ctr_channel, length (50:24), avd_min, revenue, rpm, cpm, watch_hours, age65, age55,
             female, tv, us, new_viewers, returning, subs_watch, end_ret, rank (5 of 10), cost - e.g.
             --mine "impressions=18.9M, ctr=3.3, views=1.2M, avd=12:17, length=50:24, revenue=$14,214"
  Verdict: OPEN (< 38) / EARLY-COMPETITIVE (38-59) / SATURATED (60+) / MILKED (the format's recent uploads far below its earlier hits,
  or copycats + falling views, or Studio CTR low on high impressions) / UNPROVEN (no real views anywhere - empty is not open) + a
  confidence from the sample size. What to do: OPEN -> enter + 15-video test; otherwise keep the niche and change the packaging: 3 ideas
  from the outliers (a title format that is rare here, an outlier subject few channels cover, a language / country nobody here does).
  -> library/nichefinder/saturation/<key>/result.json + card.html + prompt.md (Claude's second opinion: read it and answer in its layout).

NICHE CHECKS (research/wizofyt/LESSONS.md build 5; public data, shown in search / analyze / saturation, never scored): each = {id, label,
  status ok | info | flag (red flag) | gap (an opening), reading, why, evidence}: search report.json summary.checks (+ the raised ones in
  summary.lines, one-hit channels in m.flags, per channel m.checks), analyze data.json checks, saturation result.json checks + the card.
    one_hit        under 15 uploads, one video at 10x+ the median holding >= 50 % of the views (or two at 5x+ holding 70 %), or at ANY
                   upload count one video with 80 %+ of the views = proves a TOPIC, not a niche (also damps opportunity() x0.85); left_hit
                   (analyze): the last 10 titles share no word with the best outlier (the channel's name / handle words and words in 60 %+
                   of its titles left out; never for 1M+ sub networks)
    active_since   (metrics flags) an aged account re-purposed for a new run: the uploads after a 365+ day gap, or a complete upload list
                   whose oldest upload is 365+ days after "joined" -> "re-purposed aged account (joined YYYY, current run since MM/YYYY)",
                   and age / "new" / views per month count from the run; "unknown" when the list is incomplete
    stopped        no long upload for 60-540 days AND longer than 2.5x the channel's own median gap (last 10 uploads); otherwise
                   slow_cadence ("one video every ~N days"), not a vanished competitor
    topic_breadth  distinct subjects among the outliers with real views (the niche's own words left out): <= 2 = narrow, 10+ = broad
    ceiling        the best channel under 1M subs: monthly views x the niche RPM -> under $10K / month = "don't launch it as it is, bend it"
    vanished       a channel of the niche whose page is now gone (404 / terminated: cache/gone/<id>.json, kept with its last known numbers) or
                   that stopped uploading 60-540 days ago while its videos got views = demand left behind. Pages gone are seen when a channel
                   is read again: search re-reads at most 3 winning channels of the same seed's run 5+ days ago, saturation at most 2 of the
                   same link's older check (each a cached light list through the lock)
    length_gap     the biggest channels' outliers run < 15 min and no channel averages 40+ min = a long lean-back version is open; when 3+
                   videos of 30+ min already get 2x+ a channel's median, "long versions already work here" (analyze: ok - never
                   "lengthen a step at a time" when the long ones are the channel's best)

YouTube etiquette (members must never get blocked): every request holds research/.yt.lock (studio.ytlock.YtLock, one channel per
lock so other jobs can interleave; the queue position goes to the page's job log), >= 4 s from the END of one request to the next,
yt-dlp paces its own pages 4 s apart (sleep_interval_requests), the cache is read again once the lock is ours (another job may just have
read the same channel), and EVERYTHING is cached in library/nichefinder/cache (channels 3 days, searches 1 day; --fresh / Refresh data
re-reads only what is older than 6 h). The first 429 / "not a bot" answer stops the job and writes cache/blocked.json: through the home
internet every process on this PC then refuses YouTube requests for ~1 h (cached numbers still work); through a download proxy only THAT
lane (+ the lanes on the same YouTube login) rests ~1 h and the others go on - the whole PC pauses when no lane is left (GitHub issue
#14, 2026-11-12). A cold search of 15 channels makes ~60 light page requests (~5-7 min); a warm one is instant.
All money numbers are ESTIMATES (public view counts x the RPM ranges in RPM below); YouTube never shows a channel's real revenue.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import contextlib, hashlib, json, math, os, random, re, statistics, sys, threading, time
from collections import Counter
from datetime import datetime
from urllib.parse import quote_plus
from studio.fslock import excl_open  # noqa: E402  (O_EXCL lock files: Windows' delete-pending PermissionError = busy)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "library", "nichefinder")
CACHE = os.path.join(LIB, "cache")
D = lambda *p: os.path.join(LIB, *p)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
GAP = 4.0                       # seconds between two of our YouTube requests (the make-video skill: >= 4 s between searches)
CH_TTL, SEARCH_TTL = 3 * 86400, 86400
DAY = 86400.0

# ------------------------------------------------------------------ research tables (LESSONS.md sections 3-5)
# RPM = what the CREATOR earns per 1000 views (after YouTube's 45 %), long-form, mostly English / tier-1 audience, 2025-26.
# Ranges quoted by the experts in the research videos + public creator reports. Estimates only.
RPM = [  # (key, label, regex on seed + titles, low, high)
    ("finance", "Finance / investing / business", r"financ|invest|stock|crypto|money|wealth|rich|budget|tax|bank|credit|loan|retire|business|startup|entrepreneur|econom|real estate|mortgage|insurance|billion", 8, 25),
    ("legal", "Legal / courtroom / insurance", r"court|judge|lawyer|legal|lawsuit|trial|attorney|sued", 6, 14),
    ("tech", "Tech / software / AI tools", r"\btech|software|\bai\b|artificial intel|computer|iphone|android|gadget|chatgpt|coding|program", 5, 15),
    ("senior", "Senior health / medical", r"senior|over 60|60\+|70\+|elderly|retiree|arthritis|knee pain|blood pressure|diabet|doctor|medical|remed|longevity", 8, 18),
    ("health", "Health / fitness / nutrition", r"health|fitness|workout|diet|nutrition|weight loss|gym|muscle|sleep better|wellness", 5, 12),
    ("cars", "Cars / automotive / machines", r"\bcars?\b|automotive|engine|truck|ev\b|tesla|vehicle|motor|aviation|aircraft|plane|jet|ship|navy", 5, 12),
    ("luxury", "Luxury / travel / real places", r"luxury|yacht|mansion|travel|hotel|island|richest|expensive", 5, 12),
    ("geo", "Geopolitics / military / geography", r"geopolit|military|army|war\b|wars\b|weapon|missile|country|countries|geograph|china|russia|empire", 4, 10),
    ("science", "Science / space / explainers", r"science|space|nasa|planet|physics|universe|engineer|explain|how .* works|3d|what if|could you", 4, 10),
    ("history", "History / documentary", r"histor|ancient|medieval|documentar|world war|ww2|wwii|roman|egypt|civiliz|archae|lost|mystery of", 4, 9),
    ("psych", "Psychology / self-improvement", r"psycholog|self.improv|motivat|stoic|philosoph|habit|productiv|mindset|discipline|manipulat", 4, 10),
    ("crime", "True crime / mystery / horror", r"crime|murder|killer|detective|case|mystery|unsolved|horror|scary|creepy|paranormal|missing", 3, 8),
    ("story", "Stories / confessions / reddit", r"story|stories|reddit|confession|revenge|karen|entitled|aita|drama", 2, 6),
    ("sleep", "Sleep / boring history / relaxing", r"sleep|asmr|relax|boring|calm|ambient|bedtime", 2, 6),
    ("sports", "Sports / football", r"football|soccer|nba|nfl|basketball|sport|messi|ronaldo|premier league|ufc|boxing|tennis|f1|cricket", 1.5, 5),
    ("celebrity", "Celebrity / entertainment / movies", r"celebrit|hollywood|movie|film|recap|actor|netflix|series|anime|tv show", 1.5, 5),
    ("gaming", "Gaming", r"gaming|game|minecraft|fortnite|roblox|gta|playstation|xbox|nintendo|esport", 1.5, 5),
    ("animation", "Animation / kids / stickman", r"animat|cartoon|kids|stick ?man|stickman|nursery", 1, 4),
    ("music", "Music / compilations", r"music|song|lofi|playlist|compilation|remix|beats", 0.5, 3),
]
DEFAULT_RPM = ("general", "General / mixed", "", 2, 6)
SHORTS_RPM = (0.03, 0.10)      # $ per 1000 Shorts views (pool share), every niche
LANG_RPM = {"en": 1.0, "de": 0.8, "fr": 0.65, "nl": 0.7, "it": 0.5, "es": 0.35, "pt": 0.3, "hi": 0.2, "id": 0.2, "ar": 0.3, "tr": 0.25, "ru": 0.2}
COUNTRY_RPM = {"United States": 1.0, "Canada": 0.9, "United Kingdom": 0.85, "Australia": 0.9, "Germany": 0.8, "Switzerland": 0.9,
               "France": 0.65, "Netherlands": 0.7, "India": 0.2, "Pakistan": 0.15, "Philippines": 0.2, "Indonesia": 0.2, "Brazil": 0.3}

META = r"faceless|youtube automation|cash ?cow|niche|how to (make|start|grow)|make money (on|with) youtube|channel ideas|grow (your|a) (youtube )?channel|monetiz|\bai (video|channel|tool)|tutorial|step.by.step|course|vidiq|nexlev|tubebuddy|\$\d+k?/(mo|month)|explainer videos? (for|company|agency|production|service)|video production|for (your|a) business|showreel|portfolio|animation (studio|agency|company)|promo video|product video|hire us"
SERVICE_CH = r"agency|marketing|\bproductions?\b|motion design|design studio|animation studio|media group|\bstudios?\b.*(llc|inc)|web ?design"
STRIP_SEED = r"\b(faceless|channels?|niches?|youtube|automation|ideas?|videos?|shorts?|long ?form|content)\b"
FACE_WORDS = r"\b(i|i'm|i've|me|my|we|our|vlog|vlogs|reacting|reaction|reacts|podcast|interview|ep\.?\s?\d+|episode|day in (my|the) life|q&a|storytime|my life|challenge|prank|tried|tested|i spent)\b"
FACELESS_WORDS = r"\b(explained|history of|story of|the truth|documentary|top \d+|\d+ (facts|things|ways|reasons)|why|how|what if|the rise|the fall|the dark|untold|inside|biggest|most|ranking|ranked|compilation|timeline)\b"
POLITICS = r"\b(trump|biden|kamala|harris|maga|democrat|republican|election|congress|senate|liberal|conservative|putin|zelensky|netanyahu|breaking news)\b"
STOP = {"en": "the and of to in is you that it for on with this how what why are was be your from at by an or not", "fr": "le la les des de du et est une un pour pas que qui dans sur avec ce cette",
        "es": "el la los las de del y es una un para por que con no como", "de": "der die das und ist ein eine nicht mit von zu den des für auf",
        "pt": "o a os as de do da e é um uma para com não que como", "it": "il lo la gli le di del e è un una per con non che come"}

PLAYBOOK = """NICHE FINDER PLAYBOOK (distilled from 16 expert videos: NexLev / vidIQ / Sandcastles / Algrow workflows + faceless operators)
0. RONA'S SATURATION RULES (they come first, before every expert rule below):
   (1) Impressions high but click-through rate low = viewers no longer want that format: it has been MILKED. Other channels' impressions
       and CTR are private: judge them from public proxies (the format's recent uploads far below its earlier hits and below the channels'
       own medians, a falling outlier rate, many near-identical titles / thumbnails). The member's own Studio numbers are used directly.
   (2) Do channels under 500 subscribers get 1k+ views? Yes = new channels stand a chance. Only big channels get views = they won't.
   (3) A niche leaked on X (Twitter) or in niche-reveal videos saturates faster.
   When a format is milked: STAY in the niche but change the packaging - a new format, a new subject angle, a new country / language.
1. A niche is PROVEN only when SMALL or NEW channels get big views in it (not when giants do - a famous channel gets views on anything).
   Best signal: a channel < 12 months old (ideally < 6) with < 50 videos and a video at 100k+ views, or median views >= its subscribers.
2. Outlier score = a video's views / the channel's MEDIAN views. 2x = good, 5x+ = a concept worth copying, 10x+ = a breakout.
   Outliers on small channels prove the TOPIC/PACKAGING, not the creator. Ignore videos younger than ~3-5 days (still growing).
3. Hit rate: 20-50 % of a channel's uploads well above its median = the format works; 1 in 10 = the niche may work but that channel packages badly.
4. Views/sub ratio (median recent views / subscribers): >= 1 means the algorithm pushes it to non-subscribers (healthy, growing);
   < 0.1 means old subscribers no longer watch (declining or saturated).
5. Saturation: count channels in the search, how many are giants (> 1M subs), how many are new AND winning. Many giants + no new
   winners = saturated (or needs a twist); several new winners = open window - move fast; nobody gets views = unproven / no demand.
6. Money: monthly views x RPM. RPM follows the AUDIENCE's spending power, English + tier-1 countries, age (older = higher) and video
   length (8+ min allows mid-rolls; 20+ min for sleep / documentary). Shorts pay ~$0.03-0.10 per 1000 views in every niche.
   Ceiling test: the top channels of the niche must make $10k+ / month - a beginner reaches a fraction of the ceiling.
7. Upload cadence: what the winners post (e.g. 2-3 long videos a week). A new channel with few videos and big views = the
   packaging is the edge, not volume. Dead channels (no upload in 90 days) that still get views = an abandoned opening.
8. Red flags: politics / news-of-the-day / AI-avatar "breaking news" (short-lived, demonetisation and strikes), reused content
   (compilations, re-uploads, TV clips -> "reused content" refusal), kids content, made-for-AI slop with no edit, mass-produced
   faceless channels that all look the same (saturated by gurus), trends with no evergreen catalogue, very low RPM (music,
   compilations, kids) unless the plan is Shorts volume.
9. The next niche: (a) NICHE BEND - keep a proven format, change the subject (psychology of cats -> psychology of dogs); (b) a proven
   format into another language; (c) a sub-niche where 1-2 new channels blow up and only 1-3 others exist; (d) evergreen topics for an
   audience you are not part of (seniors, professionals) - judge by numbers, not taste.
10. Before choosing: 5 best competitors written down (most views, highest % of outliers), their title + thumbnail pattern, their
   length, their cadence, their weak spots (what they do badly = our chance). Then catalogue the format (Script Reaper) and the
   editing style (Video Reaper) of the best outlier and make a better version - never copy footage, voice, titles or thumbnails 1:1.
11. Saturation check (one link -> verdict; research/nichefinder/saturation_*.md, 5 videos; score, don't gate - no niche ticks every box):
   Rona's rules 1-3 above weigh most. Steffen Miro: fewer than 5 small channels (< 100k) whose median views beat their subscribers =
   open (0 = unproven, 5+ = crowding); no dedicated channel over 100k (any dedicated 1M+ channel = saturated-leaning); no pile of small
   channels failing (10+ uploads, median < 1k); the niche < 6 months old (Leo: ~2 years = rinsed); a video TOPIC already made more than
   3 times needs a new angle; use RECENT outliers, never a competitor's all-time #1. Alex Christian: the top 5 channels' share of the
   last 90 days' views (spread / concentrated / owned) and whether channels under 1 year keep up with the old ones. Jake Thomas: a niche
   where channels post the same video is copy-saturated - stand out with a formula that wins OUTSIDE the niche. Tim Danilov: niche =
   category x format; bend a proven format into a category where it is missing. Verdicts: OPEN / EARLY-COMPETITIVE / SATURATED /
   MILKED (format tired: same niche, new packaging) / UNPROVEN (no demand - empty is not open). Re-check weekly: niches decay in ~6 weeks.
"""


# ------------------------------------------------------------------ small helpers
def _j(p, default=None):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return default


def _w(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"; json.dump(obj, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str); os.replace(tmp, p)


def _slug(s, n=40):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:n] or "x"


_UNITS = {"k": 1e3, "tsd": 1e3, "mil": 1e3, "m": 1e6, "mio": 1e6, "mln": 1e6, "mn": 1e6, "mi": 1e6, "b": 1e9, "bn": 1e9, "md": 1e9, "mrd": 1e9, "mds": 1e9}


def _decimal(ds, unit):
    """'45 000' / '45.000' / '120,000' -> 45000 / 45000 / 120000 (thousands groups of exactly 3 digits);
    '2,1' / '1.8' -> 2.1 / 1.8; with a K / M unit a lone separator is the decimal point ('1,2 M' = 1.2M)"""
    ds = re.sub(r"\s", "", ds)
    seps = [c for c in ds if c in ".,"]
    if not seps:
        return float(ds)
    if len(set(seps)) == 2:                           # '1.234,5' / '1,234.5': the last one is the decimal point
        k = max(ds.rfind("."), ds.rfind(","))
        return float(re.sub(r"[.,]", "", ds[:k]) + "." + ds[k + 1:])
    parts = re.split(r"[.,]", ds)
    if len(parts) == 2 and (unit or len(parts[1]) != 3):
        return float(parts[0] + "." + parts[1])     # one separator: the decimal point unless it groups exactly 3 digits (and no K / M)
    if all(len(p) == 3 for p in parts[1:]):
        return float("".join(parts))                # thousands groups
    return float(parts[0] + "." + "".join(parts[1:]))


def _num(s):
    """'143K subscribers' -> 143000, '63,573,434 views' -> 63573434, '1.2M' -> 1200000, 'No views' -> 0; YouTube Studio in other
    languages too: '45 000' (NBSP / thin spaces too) / '45.000' / "45'000" -> 45000, '1,2 M' / '1,2 Mio' -> 1200000, '1,5 k' -> 1500"""
    if s is None:
        return None
    if isinstance(s, (int, float)):
        return int(s)
    t = re.sub(r"[\s   '’]", " ", str(s)).strip()
    t = re.sub(r"\s*\b(thousand|million|billion|milliards?)\b",
               lambda m: " B" if m.group(1).lower().startswith("milliard") else {"t": " K", "m": " M", "b": " B"}[m.group(1)[0].lower()], t, flags=re.I)
    if re.match(r"^(no|aucune?|keine?)\b", t, re.I):   # "No views" / "Aucune vue"
        return 0
    m = re.search(r"(\d+(?:[ .,]\d+)*)\s*([a-z]+)?", t, re.I)
    if not m:
        return None
    mult = _UNITS.get((m.group(2) or "").lower())
    try:
        v = _decimal(m.group(1), bool(mult))
    except ValueError:
        return None
    return int(round(v * (mult or 1)))


def _pct(s):
    """'2,1' / '1.8 %' / '2,1 %' -> 2.1 / 1.8 / 2.1 (a CTR / AVD: one separator is always the decimal point); ValueError otherwise"""
    t = re.sub(r"[\s   %]", "", str(s))
    m = re.fullmatch(r"(\d{1,3})(?:[.,](\d+))?", t)
    if not m:
        raise ValueError(t)
    return float(m.group(1) + ("." + m.group(2) if m.group(2) else ""))


def fmt(v):
    if v is None:
        return "?"
    v = float(v)
    return f"{v / 1e9:.1f}B" if v >= 1e9 else f"{v / 1e6:.1f}M" if v >= 1e6 else f"{v / 1e3:.1f}k" if v >= 1e4 else f"{v / 1e3:.1f}k" if v >= 1e3 else str(int(v))


def money(v):
    return "$" + (f"{v / 1e3:.1f}k" if v >= 1e4 else f"{v:,.0f}")


def _log(msg, cb=None):
    print(msg, flush=True)
    if cb:
        try:
            cb(msg)
        except Exception:
            pass


# ------------------------------------------------------------------ YouTube access (shared lock, gentle, cached)
_LAST = [0.0]
_CALLS = [0]                    # YouTube requests made by this process (every page of a yt-dlp list counts; the saturation card reports them)
_FAILS = [0]                    # requests that failed on a warn-and-continue path (the saturation check refuses a verdict on a broken sample)
BLOCK_FILE = os.path.join(CACHE, "blocked.json")
BLOCK_WAIT = 3600               # the make-video skill: when YouTube blocks us, wait ~1 h - every process on this PC reads blocked.json
FRESH_MIN_AGE = 6 * 3600        # "Refresh data" / --fresh re-reads only what is older than this (never minutes-old data again)
BLOCK_RX = r"not a bot|confirm you.{0,3}re not a robot|HTTP Error 429|Too Many Requests|unusual traffic"


class YtBlocked(RuntimeError):
    """YouTube is blocking this PC (429 / "not a bot" / consent wall) - or only the download proxy lane this call goes through (.lane
    = its lane number, .until = when its rest ends; None = the whole PC / a consent wall): every warn-and-continue path re-raises
    it - we stop at the first block instead of sending the rest of the check's requests into it"""

    def __init__(self, msg="", lane=None, until=None):
        super().__init__(msg)
        self.lane, self.until = lane, until


# ------------------------------------------------------------------ blocks: the whole PC's, and ONE download proxy lane's
# GitHub issue #14 (open since 2026-11-07): a bot check met through ONE proxy lane wrote the one PC-wide block below with no lane in
# it, so the Video Reaper and the Niche Finder paused EVERY lane - every proxy IP and the home internet - for 1 h. blocked.json now
# keeps the two apart (every reader of "at" - aptrack's dots, autopilot, gta6, linkdl, voices - still reads the PC-wide pause only):
#   {"at", "why", "pid"}                              the PC-wide pause, as before: a block met through the HOME internet (no proxy),
#                                                     or one that left no proxy lane free (every lane rests) - BLOCK_WAIT for all
#   "lanes": {lane id: {"at", "why", "pid", "n"}}     a block met THROUGH a download proxy: that lane rests BLOCK_WAIT (1 h), and
#                                                     with it every lane on the same YouTube login (_kin)
# Why a proxy's block is that proxy's (the code's own history): fetch stops ONLY the lane that met its bot check and the other lanes
# take its shots (a1b66aa, 2026-10-30), rushes says "a lane's bot check is that lane's", and the Podcast / Stream links never wrote a
# PC-wide block for a proxy (b161005, 2026-10-24) - a bot check is YouTube's answer to ONE IP + ONE login. Stricter than "that lane
# only" on purpose: the lanes that share its spare account (netproxy.shared_with), or that carry the member's home cookies.txt
# through the proxy (no login of their own), rest together - one login seen on several IPs is what YouTube flags.
# A call made outside every lane (the Niche Finder's own reads go through the first saved proxy) rides another lane that does not
# rest (_route); a job inside a resting lane stops with that lane's words (run it again: netproxy.light(pick=lane_free) gives it
# another lane). BLOCK_WAIT is unchanged.
VIA = "via"                     # _check_block / _blocked: the lane this thread's YouTube calls go through (_via) - None = home internet


def _block_read():
    b = _j(BLOCK_FILE) or {}
    return b if isinstance(b, dict) else {}


_BLK = threading.Lock()


@contextlib.contextmanager
def _block_lock():
    """blocked.json's writers one at a time: this process's threads (_BLK) and the other processes (blocked.json.lock, O_EXCL, tried
    every 20 ms for up to 3 s; one older than 10 s is left by a dead writer and broken). Never stops a job: after 3 s it writes
    anyway (the file is replaced whole - never half a file)."""
    lk = BLOCK_FILE + ".lock"
    with _BLK:
        os.makedirs(os.path.dirname(BLOCK_FILE), exist_ok=True)
        got, t0 = False, time.time()
        while time.time() - t0 < 3:
            try:
                os.close(excl_open(lk, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
                got = True
                break
            except FileExistsError:                         # (also Windows' delete-pending lock file: held, tried again)
                with contextlib.suppress(OSError):
                    if time.time() - os.path.getmtime(lk) > 10:
                        os.remove(lk)
                        continue
                time.sleep(0.02)
            except OSError:
                break
        try:
            yield
        finally:
            if got:
                with contextlib.suppress(OSError):
                    os.remove(lk)


def _block_write(fn):
    """read blocked.json -> fn(dict) changes it -> written back, expired lane rests dropped - under _block_lock (two tools that meet
    a block at once: both rests kept), through a temp file of this process + os.replace (never half a file). -> the dict written"""
    with _block_lock():
        b = _block_read()
        fn(b)
        now = time.time()
        ls = {k: v for k, v in (b.get("lanes") or {}).items() if isinstance(v, dict) and (v.get("at") or 0) + BLOCK_WAIT > now}
        if ls:
            b["lanes"] = ls
        else:
            b.pop("lanes", None)
        tmp = f"{BLOCK_FILE}.{os.getpid()}.{threading.get_ident()}.tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(b, f, indent=1, ensure_ascii=False, default=str)
            for _k in range(40):
                try:
                    os.replace(tmp, BLOCK_FILE)
                    break
                except PermissionError:                         # Windows: a reader has it open this instant
                    time.sleep(0.05)
        finally:
            with contextlib.suppress(OSError):
                os.remove(tmp)
    return b


def _via():
    """the download lane this thread's next YouTube call goes through: its own lane (netproxy.using / run_lane / light), else the
    first saved proxy's (the IP proxy() sends it through) - None = the home internet (no proxy saved, or the home lane)"""
    try:
        from studio import netproxy
        if not netproxy.proxy():
            return None
        ln = netproxy.ridden()
        return ln if ln and ln.get("proxy") else None
    except Exception:                                   # noqa: BLE001 - (no netproxy: the home internet, as before lanes)
        return None


def _lane_rest(b, lid):
    """lane lid's rest in blocked.json ({at, why, pid, n}) while it lasts, else None"""
    r = (b.get("lanes") or {}).get(lid) if isinstance(b.get("lanes"), dict) else None
    return r if isinstance(r, dict) and (r.get("at") or 0) + BLOCK_WAIT > time.time() else None


def lane_free(l, b=None):
    """False = this download lane rests after a YouTube bot check met through it (or through a lane on its YouTube login) in the
    last hour - netproxy.light / run_lane(pick=lane_free) never take nor ride it. The home lane, a lane with no rest: True."""
    if not l or not l.get("proxy"):
        return True
    return _lane_rest(_block_read() if b is None else b, l["id"]) is None


def _alt(b, skip=None, down_ok=False):
    """a proxy lane in use that does not rest (and is not known down - down_ok=True: down counts as free) -> lane | None"""
    try:
        from studio import netproxy
        for l in netproxy.lanes():
            if (l.get("proxy") and l["id"] != (skip or {}).get("id") and _lane_rest(b, l["id"]) is None
                    and (down_ok or not netproxy._ldown(l))):
                return l
    except Exception:                                   # noqa: BLE001
        pass
    return None


def _kin(ln):
    """the lanes in use that rest with lane ln: ln itself + the lanes on the same YouTube login - the same spare account
    (netproxy.shared_with), or no login of their own / the home account when a home cookies.txt exists (it rides through each of
    them); no cookies.txt: a lane without a login of its own rests alone"""
    out = {ln["id"]: ln}
    try:
        from studio import netproxy
        ls = [l for l in netproxy.lanes() if l.get("proxy")]
        ck = ln.get("cookies") or ""
        if ck and not netproxy._is_home(ck):
            sw = set(netproxy.shared_with(ln["n"], ls))
            out.update({l["id"]: l for l in ls if l["n"] in sw})
        elif netproxy.home_cookies():                   # the home cookies.txt rides through every lane with no login of its own
            out.update({l["id"]: l for l in ls if not l.get("cookies") or netproxy._is_home(l["cookies"])})
        # (no cookies.txt: a lane with no login of its own reads YouTube anonymously - its bot check is its IP's alone, like kin=False;
        # resting every such lane with it left no lane free, so one lane's bot check still paused the whole PC - issue #14 unfixed
        # for members whose proxies carry no login. home_cookies() also counts the working folder's cookies.txt: a superset of
        # studio.shorts._ydl_cookies' lookup, so a login that MAY ride through them still rests them all - the strict side)
    except Exception:                                   # noqa: BLE001 - (a login file that cannot be read: that lane alone)
        pass
    return list(out.values())


def _box(ln):
    try:
        from studio import netproxy
        return f"lane {ln['n']} (Proxy {netproxy.line_of(ln['n']) or ln['n']})"
    except Exception:                                   # noqa: BLE001
        return f"lane {ln.get('n', '?')}"


def _lane_blocked(ln, r):
    left = max(0, (r.get("at") or 0) + BLOCK_WAIT - time.time())
    return YtBlocked(f"YouTube is blocking download proxy {_box(ln)} (it asked for its robot check at "
                     f"{time.strftime('%H:%M', time.localtime(r.get('at') or time.time()))}) - only that lane rests, ~{max(1, round(left / 60))} "
                     "min more; the other lanes go on: run it again and it takes another lane. Numbers already read still work.",
                     lane=ln["n"], until=(r.get("at") or 0) + BLOCK_WAIT)


def _check_block(lane=VIA):
    """raise YtBlocked when YouTube must not be asked now: the PC-wide pause (the home internet was blocked, or no proxy lane was
    left), or - lane = the lane the next call goes through (VIA: this thread's, _via; a dict: that lane, e.g. a niche feed's own
    proxy; None: the home internet) - that proxy lane rests and this call cannot go around it: inside a lane it holds, or no other
    lane left. Outside every lane another lane that does not rest takes the call (_route): no raise."""
    b = _block_read()
    left = (b.get("at") or 0) + BLOCK_WAIT - time.time()
    if left > 0:
        raise YtBlocked(f"YouTube is blocking this PC (since {time.strftime('%H:%M', time.localtime(b['at']))}) - wait ~{max(1, round(left / 60))} min "
                        "before the next check. Numbers already read still work; waiting protects your account.")
    ln = _via() if lane == VIA else lane
    if not ln or not ln.get("proxy"):
        return
    r = _lane_rest(b, ln["id"])
    if r is None:
        return
    if lane == VIA:
        from studio import netproxy
        if netproxy._cur() is None and _alt(b, ln) is not None:
            return                                      # outside every lane: _route() sends this call through another lane
    raise _lane_blocked(ln, r)


@contextlib.contextmanager
def _route(what="a YouTube read"):
    """with _route(): the YouTube call(s) inside go through the lane they always used - unless they run outside every lane (they
    ride the first saved proxy) and THAT lane rests after a bot check: then through the first proxy lane in use that does not rest
    (ridden unlocked with its own YouTube login, like netproxy.light's fallback - GitHub issue #14). Inside a lane: that lane."""
    alt, fl, netproxy = None, None, None
    try:
        from studio import netproxy
        if netproxy._cur() is None and netproxy.first():
            fl = netproxy._first_lane()
            b = _block_read()
            if fl is not None and _lane_rest(b, fl["id"]) is not None:
                alt = _alt(b, fl)
    except Exception:                                   # noqa: BLE001 - (no netproxy: as before)
        alt = None
    if alt is None:
        yield None
        return
    with netproxy._unlocked(f"{what} (around {_box(fl)}: it rests)", alt):
        yield alt


def _blocked(why, lane=VIA, kin=True):
    """YouTube refused a call (429 / "not a bot") -> written to blocked.json -> the YtBlocked to raise. lane = the lane that call
    went through (VIA: this thread's - _via; None: the home internet; a dict: that lane). Through a download proxy: that lane and
    the lanes on its YouTube login rest 1 h (_kin; kin=False: a call that carried no login at all - a niche feed's anonymous
    viewer - rests its own lane only) - the whole PC only when no proxy lane is left free; through the home internet: the whole
    PC, as before. The reason is scrubbed (a proxy's password never lands in the file or a log)."""
    now = time.time()
    try:
        from studio import netproxy
        why = netproxy.scrub(str(why))
    except Exception:                                   # noqa: BLE001
        why = str(why)
    why = why[:300]
    ln = _via() if lane == VIA else lane
    if ln and ln.get("proxy"):
        kin = _kin(ln) if kin else [ln]

        def note(b):
            if not isinstance(b.get("lanes"), dict):
                b["lanes"] = {}
            for l in kin:
                b["lanes"][l["id"]] = {"at": now, "pid": os.getpid(), "n": l["n"],
                                       "why": why if l["id"] == ln["id"] else f"rests with {_box(ln)} (the same YouTube login)"}
            if _alt(b, down_ok=True) is None:            # no proxy lane left free: the whole PC pauses, as before lanes
                b.update(at=now, why=why, pid=os.getpid())
        b = _block_write(note)
        if (b.get("at") or 0) + BLOCK_WAIT <= now:
            others = sorted(l["n"] for l in kin if l["id"] != ln["id"])
            _log(f"  [blocked] YouTube answered through download proxy {_box(ln)}: {why[:160]} - that lane"
                 + (f" and lane{'s' if len(others) > 1 else ''} {', '.join(map(str, others))} (the same YouTube login)" if others else "")
                 + (" rest" if others else " rests") + " ~1 h; the other lanes go on")
            return _lane_blocked(ln, {"at": now})
        _log(f"  [blocked] YouTube answered through download proxy {_box(ln)}: {why[:160]} - no other download lane is left: "
             "stopping every YouTube request on this PC for ~1 h")
        return YtBlocked("YouTube is blocking this PC (\"" + why[:80] + "\" - every download lane rests now) - we stopped at the first "
                         "block. Wait ~1 h before the next check (numbers already read still work).")
    _block_write(lambda b: b.update(at=now, why=why, pid=os.getpid()))
    _log(f"  [blocked] YouTube answered: {why[:160]} - stopping every YouTube request on this PC for ~1 h")
    return YtBlocked("YouTube is blocking this PC (\"" + why[:80] + "\") - we stopped at the first block. Wait ~1 h before the next check "
                     "(numbers already read still work).")


def _wait():
    d = time.time() - _LAST[0]
    if d < GAP:
        time.sleep(GAP - d + random.uniform(0.2, 1.2))
    _LAST[0] = time.time()
    _keylog()


def _keylog():
    """(bug mxcc6o42, round 4) a look right before a YouTube read - every request waits in _wait() first: a key-log path this
    process can no longer open (an antivirus web shield's - studio/tlsenv.py) fails every new secure connection before it
    connects, and a channel read in those seconds was kept as an empty channel for 3 days (a comment read: its error for a day).
    Set aside here when it cannot be opened. Never raises"""
    try:
        from studio import tlsenv
        tlsenv.ensure(every=0)
    except Exception:                                  # noqa: BLE001
        pass


def _cached(p, ttl, fresh=False, ok=None):
    """a cache file still young enough (fresh = "Refresh data": only what is older than FRESH_MIN_AGE is read again; a number = that
    many seconds instead - the Autopilot tracker reads hourly when the member has download proxies)"""
    c = _j(p)
    lim = fresh if (fresh and not isinstance(fresh, bool) and isinstance(fresh, (int, float))) else FRESH_MIN_AGE
    if c and time.time() - (c.get("fetched") or 0) < (min(ttl, lim) if fresh else ttl) and (ok is None or ok(c)):
        return c
    return None


class _lock:
    """THE shared YouTube lock (studio.ytlock.YtLock: research/.yt.lock + the first-come-first-served ticket queue, re-entrant,
    touch() on long holds, released 8 s after the block). One channel per hold so other jobs interleave. RONA_NO_YT_LOCK=1 skips it.
    With a cb (the page's job log) the wait shows: '[yt] waiting for N other YouTube job(s) on this PC' (YtLock prints it to stdout only)."""

    def __init__(self, cb=None, what=None):
        self.cb, self.what = cb, what                  # what = a DOWNLOAD in plain words (ytlock.YtLock: the tracker pauses for it)

    def __enter__(self):
        from studio import ytlock
        self.L = ytlock.YtLock(what=self.what)
        stop, cb = threading.Event(), self.cb
        me = f"-{os.getpid()}-{threading.get_ident() % 100000}.t"           # YtLock's ticket name ends like this (same thread)

        def watch():
            said, t0 = None, time.time()
            while not stop.wait(3):
                try:
                    q = ytlock._tickets()
                except Exception:
                    return
                mine = [n for n in q if n.endswith(me)]
                if mine and q.index(mine[0]) != said:
                    said = q.index(mine[0])
                    try:
                        cb(f"[yt] waiting for {said + 1} other YouTube job(s) on this PC ({int(time.time() - t0)} s so far) - "
                           "one YouTube session at a time keeps your account safe")
                    except Exception:
                        pass
        if cb and not os.environ.get("RONA_NO_YT_LOCK") and not ytlock._depth_get():     # per-thread depth (ytlock's fair queue)
            threading.Thread(target=watch, daemon=True).start()
        try:
            self.L.__enter__()
        finally:
            stop.set()
        return self.L

    def __exit__(self, *a):
        return self.L.__exit__(*a)


def _ssl():
    try:
        import truststore; truststore.inject_into_ssl()
    except ImportError:
        pass


def _cookiefile():
    """this thread's temp copy of cookies.txt for a yt-dlp call (studio.shorts._ydl_cookies) - None without one, and None on a
    download lane with its own login (netproxy.apply hands yt-dlp that login): ask INSIDE the lane block (_route / netproxy.light)
    whose apply() follows - a copy made before the lane is known can stay unused in the temp folder (security report 1, M-04)"""
    try:
        from studio.shorts import _ydl_cookies
        return _ydl_cookies()
    except Exception:
        return None


def _login_file():
    """the member's cookies.txt itself (None without one) - for a READ only: the shared requests session loads it once and never
    writes a cookie file back, so it needs no temp copy (security report 1, M-04: a copy made for it stayed in the temp folder
    until its thread ended - for days in a studio that stays open). Never for yt-dlp, which rewrites its cookie file: _cookiefile"""
    p = os.path.join(ROOT, "cookies.txt")
    return p if os.path.isfile(p) else None


SEARCH_RX = re.compile(r"^ytsearch\w*:|youtube\.com/results\?", re.I)


def _is_search(url):
    """a flat SEARCH list (ytsearchN: / ytsearchdate / youtube.com/results?...): read with no YouTube login. Bug mwo6h70m
    (2026-11-20): through a logged-in session (cookies.txt, or a download lane's own login) yt-dlp's flat search entries come back
    with view_count / channel = None - every niche read UNPROVEN / 0 channels. Channel, watch and hashtag pages keep the login."""
    return bool(SEARCH_RX.search(str(url or "")))


def _has_views(c):
    """a cached search worth reusing: at least one entry with its view count (one cached from a logged-in page has none)"""
    return any(e.get("views") is not None for e in (c or {}).get("entries") or [])


_SESSION = [None]


def _session():
    if _SESSION[0] is None:
        _ssl()
        import requests
        from http.cookiejar import MozillaCookieJar
        s = requests.Session()
        s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
        ck = _login_file()                             # (read once, never written back: the file itself, no temp copy - as
        if ck:                                         #  _lane_kw reads a lane's own login)
            try:
                jar = MozillaCookieJar(ck); jar.load(ignore_discard=True, ignore_expires=True); s.cookies.update(jar)
            except Exception:
                pass
        s.cookies.set("SOCS", "CAI", domain=".youtube.com")      # EU consent wall: "reject all" choice
        s.cookies.set("CONSENT", "YES+1", domain=".youtube.com")
        from studio import netproxy                    # YouTube-only session: the member's FIRST download proxy (optional) - never the
        p = netproxy.as_http(netproxy.first())         # lane of the thread that happens to make it (a lane's reads pass their own proxies;
        #                                                a SOCKS5 proxy goes through its local relay)
        s.proxies.update({"http": p, "https": p} if p else {})
        _SESSION[0] = s
    return _SESSION[0]


_LSESS = {}                     # lane id -> ((login file, size, mtime), a session with THAT file's YouTube login: netproxy cookies)


def _lane_kw(url):
    """inside a download lane (netproxy.using / run_lane / light: e.g. the Autopilot tracker's 2nd channel): (session, request kwargs)
    that go through THIS lane's IP - the shared session keeps the proxy it was made with - and its own YouTube login when it has one
    (never the home cookies.txt through a proxy with its own login). Outside a lane (the Autopilot channel's own views check, the
    Niche Finder): the first saved proxy's lane (netproxy.ridden - the IP the shared session goes through anyway) when it has its own
    login: that login, never the home cookies.txt the shared session carries; else (None, {}) = exactly as before.
    The session is rebuilt when the lane's login file changes (a new spare account: `cookies <n> <file>` - a long-running studio
    never keeps sending the old one) and dropped when the lane has no login any more."""
    try:
        from studio import netproxy
        inside = netproxy._cur() is not None
        ln = netproxy.ridden()                         # its lane, else the first saved proxy's (one .env read)
        ck = (ln or {}).get("cookies") or ""           # = netproxy.lane_cookies()
    except Exception:
        return None, {}
    if ln is None:
        return None, {}
    try:
        st = os.stat(ck) if ck else None
    except OSError:
        st = None
    if st is None:                                          # no own login (any more): its old session is never used again
        _LSESS.pop(ln["id"], None)
        return (None, {"proxies": netproxy.proxies(url) or {"http": None, "https": None}}) if inside else (None, {})
    kw = {"proxies": netproxy.proxies(url) or {"http": None, "https": None}}
    key = (os.path.abspath(ck), st.st_size, st.st_mtime_ns)
    hit = _LSESS.get(ln["id"])
    if hit and hit[0] == key:
        return hit[1], kw
    import requests
    from http.cookiejar import MozillaCookieJar
    s = requests.Session()
    s.headers.update({"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    try:
        jar = MozillaCookieJar(ck); jar.load(ignore_discard=True, ignore_expires=True); s.cookies.update(jar)
    except Exception:
        pass
    s.cookies.set("SOCS", "CAI", domain=".youtube.com")
    s.cookies.set("CONSENT", "YES+1", domain=".youtube.com")
    _LSESS[ln["id"]] = (key, s)
    return s, kw


def _page(url):
    with _route():                                    # (the first proxy's lane rests after a bot check: another lane - issue #14)
        _check_block()
        _wait()
        _CALLS[0] += 1
        sep = "&" if "?" in url else "?"
        full = url + sep + "hl=en&gl=US&persist_hl=1"
        ls, kw = _lane_kw(full)
        try:
            r = (ls or _session()).get(full, timeout=40, **kw)
        finally:
            _LAST[0] = time.time()                    # the 4 s gap runs from the END of a request
        if "consent.youtube.com" in r.url:
            raise YtBlocked("YouTube shows its cookie-consent page - export a fresh cookies.txt (see the make-video skill's pitfalls); the check stopped there")
        if r.status_code == 429 or "google.com/sorry" in r.url:
            raise _blocked(f"HTTP {r.status_code} (too many requests)")    # (inside _route: the lane it really went through)
        if '"LOGIN_REQUIRED"' in r.text and re.search(r'"playabilityStatus":\{"status":"LOGIN_REQUIRED","reason":"[^"]{0,40}not a bot', r.text):
            raise _blocked("Sign in to confirm you're not a bot")
        r.raise_for_status()
        return r.text


def _http_status(e):
    return getattr(getattr(e, "response", None), "status_code", None)


def _initial_data(html):
    m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});\s*</script>", html, re.S) or re.search(r'ytInitialData"\]\s*=\s*(\{.*?\});', html, re.S)
    if not m:
        return {}
    try:
        return json.loads(m.group(1))
    except Exception:
        return {}


def _find(o, key, out=None, limit=200):
    out = [] if out is None else out
    if len(out) >= limit:
        return out
    if isinstance(o, dict):
        for k, v in o.items():
            if k == key:
                out.append(v)
            _find(v, key, out, limit)
    elif isinstance(o, list):
        for v in o:
            _find(v, key, out, limit)
    return out


def _flat(url, n):
    """yt-dlp flat list (no video pages): ids, titles, views, durations, approximate dates - on the lane _route() gives it (the
    first proxy's lane rests after a bot check: another one, GitHub issue #14)"""
    with _route():
        return _flat_on(url, n)


def _flat_on(url, n):
    _check_block()
    _ssl()
    import yt_dlp
    _wait()
    o = {"quiet": True, "no_warnings": True, "extract_flat": True, "playlistend": n, "sleep_interval_requests": GAP,
         "socket_timeout": 40, "extractor_args": {"youtubetab": {"approximate_date": [""]}}}
    search = _is_search(url)                                        # a search: no login at all (bug mwo6h70m, _is_search)
    ck = None if search else _cookiefile()
    if ck:
        o["cookiefile"] = ck
    from studio import netproxy; netproxy.apply(o, login=not search)   # the member's download proxy (optional)
    if search:                                                      # ... nor the login netproxy gives a lane that has its own (not
        o.pop("cookiefile", None); o.pop("cookiesfrombrowser", None)   # even copied for it: login=False - security report 1, M-04)
    pages = [0]

    class _Q:
        def debug(self, m):                           # "[youtube:tab] UC..: Downloading webpage / API JSON" = one request each
            if ": Downloading " in m and not m.startswith("[download]") and not re.search(r"Downloading \d+ items", m):
                pages[0] += 1
        def warning(self, m): pass
        def error(self, m): pass
    o["logger"] = _Q()
    try:
        with yt_dlp.YoutubeDL(o) as y:
            r = y.extract_info(url, download=False)
    except Exception as e:
        if re.search(BLOCK_RX, str(e), re.I):
            raise _blocked(str(e).split("\n")[0])
        raise
    finally:
        _CALLS[0] += max(1, pages[0]); _LAST[0] = time.time()
    r["entries"] = list(r.get("entries") or [])[:n]
    return r


def _is_cid(s):
    return bool(re.fullmatch(r"UC[A-Za-z0-9_-]{22}", s or ""))


def channel_base(ref):
    """any channel reference -> (base url, channel id or None). Video links -> None base (resolved by resolve())"""
    ref = (ref or "").strip()
    if _is_cid(ref):
        return f"https://www.youtube.com/channel/{ref}", ref
    if ref.startswith("@"):
        return f"https://www.youtube.com/{ref}", None
    m = re.search(r"youtube\.com/(channel/(UC[A-Za-z0-9_-]{22})|@[^/?#]+|c/[^/?#]+|user/[^/?#]+)", ref)
    if m:
        return "https://www.youtube.com/" + m.group(1), m.group(2)
    return None, None


def _vid(url):
    m = re.search(r"(?:v=|youtu\.be/|shorts/|live/|embed/)([A-Za-z0-9_-]{11})", url or "")
    return m.group(1) if m else None


_ABOUT = {}


def resolve(ref, cb=None):
    """channel id for a channel url / @handle / id / VIDEO url (cached handle map, one page for a video link)"""
    base, cid = channel_base(ref)
    if cid:
        return cid
    vid = _vid(ref) if not base else None
    if vid:                                           # a video the saturation check (or an earlier resolve) already read
        vi = _j(os.path.join(CACHE, "videos", vid + ".json"))
        if vi and vi.get("cid"):
            return vi["cid"]
    hmap = _j(os.path.join(CACHE, "handles.json"), {}) or {}
    key = (base or ref).lower().rstrip("/")
    if key in hmap:
        return hmap[key]
    if not base and not vid:
        raise SystemExit(f"not a YouTube channel or video link: {ref}")
    try:
        with _lock(cb):
            hmap = _j(os.path.join(CACHE, "handles.json"), {}) or {}
            if key in hmap:                           # another job resolved it while we waited in the queue
                return hmap[key]
            html = _page(f"https://www.youtube.com/watch?v={vid}" if vid else base + "/about")
    except YtBlocked:
        raise
    except Exception as e:
        if _http_status(e) in (404, 410):
            raise SystemExit("Could not find that channel - check the link (deleted, renamed or mistyped)")
        raise
    if vid:                                           # keep what the watch page says (title, views, date, owner subs): free data
        try:
            _video_from_html(vid, html)
        except Exception:
            pass
    m = (re.search(r'"externalId":"(UC[A-Za-z0-9_-]{22})"', html) or re.search(r'rel="canonical" href="[^"]*/channel/(UC[A-Za-z0-9_-]{22})', html)
         or re.search(r'"channelId":"(UC[A-Za-z0-9_-]{22})"', html)) if not vid else \
        re.search(r'"videoDetails":\{.*?"channelId":"(UC[A-Za-z0-9_-]{22})"', html, re.S) or re.search(r'"channelId":"(UC[A-Za-z0-9_-]{22})"', html)
    if not m:
        raise SystemExit(f"could not find the channel of {ref}")
    hmap[key] = m.group(1); _w(os.path.join(CACHE, "handles.json"), hmap)
    if not vid:
        _ABOUT[m.group(1)] = html                     # fetch_channel reuses this page (one request less)
    return m.group(1)


def _parse_about(html, cid):
    data = _initial_data(html)
    about = (_find(data, "aboutChannelViewModel", limit=1) or [{}])[0]
    meta = ((data.get("metadata") or {}).get("channelMetadataRenderer")) or {}
    joined = None
    jt = (about.get("joinedDateText") or {}).get("content") if isinstance(about.get("joinedDateText"), dict) else about.get("joinedDateText")
    if jt:
        mm = re.search(r"([A-Z][a-z]{2})[a-z]* (\d{1,2}), (\d{4})", jt)
        if mm:
            try:
                joined = time.mktime(time.strptime(f"{mm.group(1)} {mm.group(2)} {mm.group(3)}", "%b %d %Y"))
            except ValueError:
                joined = None
    rel = []
    for x in re.findall(r'"channelId":"(UC[A-Za-z0-9_-]{22})"', html):
        if x != cid and x not in rel:
            rel.append(x)
    cid2 = meta.get("externalId") or about.get("channelId") or cid
    return {"id": cid2, "name": meta.get("title"), "handle": (meta.get("vanityChannelUrl") or "").rsplit("/", 1)[-1] or None,
            "description": (about.get("description") or meta.get("description") or "")[:1500], "country": about.get("country"),
            "subs": _num(about.get("subscriberCountText")), "total_views": _num(about.get("viewCountText")),
            "video_count": _num(about.get("videoCountText")), "joined": joined, "joined_text": jt,
            "keywords": (meta.get("keywords") or "")[:300], "family_safe": meta.get("isFamilySafe"),
            "related": [x for x in rel if x != cid2][:12]}


def fetch_channel(ref, fresh=False, deep=False, cb=None):
    """about page + /videos (60, deep 150) + /shorts (48, deep 96) -> cache/channels/<id>.json"""
    cid = resolve(ref, cb)
    p = os.path.join(CACHE, "channels", cid + ".json")
    want_v = 150 if deep else 60
    ok = lambda c: not deep or c.get("deep")
    c = _cached(p, CH_TTL, fresh, ok)
    if c:
        return c
    base = f"https://www.youtube.com/channel/{cid}"
    with _lock(cb) as L:
        c = _cached(p, CH_TTL, fresh, ok)             # another job read this channel while we waited in the queue
        if c:
            return c
        try:
            info = _parse_about(_ABOUT.pop(cid, None) or _page(base + "/about"), cid)
        except YtBlocked:
            raise
        except Exception as e:
            if _http_status(e) in (404, 410):
                _mark_gone(cid, f"HTTP {_http_status(e)} on the channel page")      # the vanished check (niche_checks) reads it
                raise SystemExit("Could not find that channel - check the link (deleted, renamed or mistyped)")
            raise
        L.touch()
        vids, shorts = [], []
        try:
            r = _flat(base + "/videos", want_v)
            info["subs"] = info.get("subs") or r.get("channel_follower_count")
            info["name"] = info.get("name") or r.get("channel")
            vids = [{"id": e.get("id"), "title": e.get("title"), "views": e.get("view_count"), "dur": e.get("duration"),
                     "ts": e.get("timestamp"), "live": e.get("live_status")} for e in r["entries"] if e.get("id")]
        except YtBlocked:
            raise
        except Exception as e:
            if "does not have a videos tab" not in str(e):
                _FAILS[0] += 1; _log(f"  [warn] videos tab of {cid}: {str(e)[:120]}", cb)
        L.touch()
        try:
            r = _flat(base + "/shorts", 96 if deep else 48)
            shorts = [{"id": e.get("id"), "title": e.get("title"), "views": e.get("view_count")} for e in r["entries"] if e.get("id")]
        except YtBlocked:
            raise
        except Exception as e:
            if "does not have a shorts tab" not in str(e):
                _FAILS[0] += 1; _log(f"  [warn] shorts tab of {cid}: {str(e)[:120]}", cb)
    c = _fix_ts(dict(info, url=f"https://www.youtube.com/channel/{cid}", videos=vids, shorts=shorts, fetched=time.time(), deep=deep,
                     n_req={"videos": want_v, "shorts": 96 if deep else 48}))
    _w(p, c)
    _unmark_gone(cid)                                 # back online (a restored channel is not vanished)
    return c


def _cid_of(e, hmap):
    """the channel of a flat entry. Collaboration uploads carry no channel_id (e.g. 'Kelevin Compilations and Kelevin'): try the
    channel / uploader url (/channel/UC.. or a known @handle); None = keep the video (its views count), no channel"""
    if e.get("channel_id"):
        return e["channel_id"]
    for k in ("channel_url", "uploader_url"):
        u = e.get(k) or ""
        m = re.search(r"/channel/(UC[A-Za-z0-9_-]{22})", u)
        if m:
            return m.group(1)
        m = re.search(r"youtube\.com/(@[^/?#]+)", u)
        if m and f"https://www.youtube.com/{m.group(1)}".lower() in hmap:
            return hmap[f"https://www.youtube.com/{m.group(1)}".lower()]
    return e.get("uploader_id") if _is_cid(e.get("uploader_id")) else None


def _search_flat(url, n, cb=None, fresh=False):
    k = hashlib.md5(f"{url}|{n}".encode()).hexdigest()[:16]
    p = os.path.join(CACHE, "search", k + ".json")
    c = _cached(p, SEARCH_TTL, fresh, _has_views)     # (a list cached with no view counts at all is read again: bug mwo6h70m)
    if c:
        return c["entries"]
    with _lock(cb):
        c = _cached(p, SEARCH_TTL, fresh, _has_views)  # another job ran this search while we waited in the queue
        if c:
            return c["entries"]
        try:
            ents = _flat(url, n)["entries"]
        except YtBlocked:
            raise
        except Exception as e:
            _FAILS[0] += 1; _log(f"  [warn] search failed ({str(e)[:100]})", cb); ents = []
    hmap = _j(os.path.join(CACHE, "handles.json"), {}) or {}
    ents = [{"id": e.get("id"), "title": e.get("title"), "views": e.get("view_count"), "dur": e.get("duration"), "ts": e.get("timestamp"),
             "cid": _cid_of(e, hmap), "channel": e.get("channel") or e.get("uploader"), "short": "/shorts/" in (e.get("url") or "")}
            for e in ents if e.get("id")]
    if ents and not any(e["views"] is not None for e in ents):     # no view count at all = a broken list (a logged-in page):
        _FAILS[0] += 1                                              # never cached or scored - a failed search (the saturation
        _log("  [warn] search came back without view counts - not used (a logged-in YouTube page?)", cb)   # check: INCOMPLETE, 10 min)
        ents = []
    if ents:                                          # an empty list = rate limited / blocked: never cache it
        _w(p, {"url": url, "fetched": time.time(), "entries": ents})
    return ents


def _shorts_feed(tag, n=40, cb=None, fresh=False):
    """youtube.com/hashtag/<tag>/shorts = the most viewed recent Shorts of a tag (the search page no longer lists Shorts since 2025,
    see studio.shorts.find). Entries carry no channel: resolve_short_channels() reads one watch page per kept Short."""
    url = f"https://www.youtube.com/hashtag/{tag}/shorts"
    p = os.path.join(CACHE, "search", hashlib.md5(url.encode()).hexdigest()[:16] + ".json")
    c = _cached(p, SEARCH_TTL, fresh)
    if c:
        return c["entries"]
    with _lock(cb):
        c = _cached(p, SEARCH_TTL, fresh)
        if c:
            return c["entries"]
        try:
            ents = _flat(url, n)["entries"]
        except YtBlocked:
            raise
        except Exception as e:
            _FAILS[0] += 1; _log(f"  [warn] #{tag} feed failed ({str(e)[:100]})", cb); ents = []
    ents = [{"id": e.get("id"), "title": e.get("title"), "views": e.get("view_count"), "dur": e.get("duration"), "ts": None,
             "cid": None, "channel": None, "short": True} for e in ents if e.get("id")]
    if ents:
        _w(p, {"url": url, "fetched": time.time(), "entries": ents})
    return ents


def resolve_short_channels(ents, n, cb=None):
    """channel id of the n most viewed Shorts: one watch page each for the unknown ones, all inside ONE lock hold (>= 4 s apart),
    cached in handles.json / cache/videos. All known = no lock at all (a warm re-score never queues behind other YouTube jobs)."""
    hmap = _j(os.path.join(CACHE, "handles.json"), {}) or {}
    todo = [e for e in sorted(ents, key=lambda e: -(e["views"] or 0))[:n]]
    need = []
    for e in todo:
        vi = _j(os.path.join(CACHE, "videos", e["id"] + ".json")) or {}
        e["cid"] = vi.get("cid") or hmap.get(f"https://youtu.be/{e['id']}".lower())
        if not e["cid"]:
            need.append(e)
    if need:
        _log(f"  reading the channel of {len(need)} Shorts (~{len(need) * 6} s)", cb)
        with _lock(cb) as L:
            for e in need:
                try:
                    e["cid"] = resolve(f"https://youtu.be/{e['id']}")
                except YtBlocked:
                    raise
                except SystemExit:
                    e["cid"] = None
                except Exception:
                    _FAILS[0] += 1; e["cid"] = None
                L.touch()
    return [e for e in todo if e.get("cid")]


# ------------------------------------------------------------------ metrics
def rpm_for(text):
    t = (text or "").lower()
    best, hits = DEFAULT_RPM, 0
    for row in RPM:
        n = len(re.findall(row[2], t))
        if n > hits:
            best, hits = row, n
    return {"key": best[0], "label": best[1], "low": best[3], "high": best[4]}


def lang_of(texts):
    words = re.findall(r"[a-zàâçéèêëîïôûùüÿñæœäöüß']+", " ".join(texts).lower())
    if len(words) < 8:
        return "?"
    sc = {k: sum(1 for w in words if w in set(v.split())) for k, v in STOP.items()}
    k = max(sc, key=sc.get)
    return k if sc[k] >= 3 else "other"


def faceless_hint(c):
    titles = [v.get("title") or "" for v in (c.get("videos") or [])[:40]] + [s.get("title") or "" for s in (c.get("shorts") or [])[:20]]
    blob = " ".join(titles).lower()
    face = len(re.findall(FACE_WORDS, blob)); fl = len(re.findall(FACELESS_WORDS, blob))
    n = max(1, len(titles))
    score = (fl - 1.6 * face) / n                     # a hint only: analyze adds the thumbnails sheet for Claude to LOOK at
    return {"verdict": "likely faceless" if score > 0.12 else ("has a host" if score < -0.12 or face / n > 0.3 else "unclear"),
            "score": round(score, 2), "first_person_titles": face, "faceless_titles": fl}


def _median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else 0


def _fix_ts(c):
    """flat lists only say "2 months ago" (yt-dlp approximate_date = fetch time - 2 x 30 days), but that text covers 2-3 months:
    checked by hand, a "1 month ago" video was 61 days old. Move every bucket to its middle (once per channel)."""
    if c.get("ts_fixed"):
        return c
    ref = c.get("fetched") or time.time()
    for v in c.get("videos") or []:
        if v.get("ts"):
            d = (ref - v["ts"]) / DAY
            v["ts"] -= (182 if d >= 360 else 15 if d >= 28 else 3 if d >= 7 else 0) * DAY
    c["ts_fixed"] = True
    return c


def metrics(c, now=None, max_age_months=12):
    """every number the research uses, for one channel"""
    now = now or time.time()
    _fix_ts(c)
    vids = [v for v in c.get("videos") or [] if v.get("views") is not None and v.get("live") not in ("is_live", "is_upcoming")]
    long_ = [v for v in vids if (v.get("dur") or 0) >= 61 or v.get("dur") is None]
    shorts = [s for s in c.get("shorts") or [] if s.get("views") is not None]
    settled = [v for v in long_ if not v.get("ts") or now - v["ts"] >= 4 * DAY]          # videos < 4 days old are still growing
    recent = settled[:30]
    med = _median([v["views"] for v in recent])
    s_med = _median([s["views"] for s in shorts[:30]])
    subs = c.get("subs") or 0
    for v in long_:
        v["x"] = round(v["views"] / med, 2) if med else None
    for s in shorts:
        s["x"] = round(s["views"] / s_med, 2) if s_med else None
    out_l = sorted([v for v in long_ if v.get("x") and v["x"] >= 2], key=lambda v: -v["x"])
    out_s = sorted([s for s in shorts if s.get("x") and s["x"] >= 2], key=lambda s: -s["x"])
    hit_rate = round(sum(1 for v in recent if v.get("x") and v["x"] >= 2) / len(recent), 2) if recent else 0
    ts = [v["ts"] for v in long_ if v.get("ts")]
    last_up = (now - max(ts)) / DAY if ts else None
    complete = c.get("video_count") is not None and len(vids) >= (c.get("video_count") or 0) - len(shorts) - 2
    oldest_seen = (now - min(ts)) / DAY if ts else None
    age = (now - c["joined"]) / DAY if c.get("joined") else oldest_seen
    # active_since (LESSONS build 5): an aged account re-purposed for a new run - the age that counts for "new" starts at the run.
    # The run = the uploads after the last 365+ day gap; with no gap, a COMPLETE list whose oldest upload is 365+ days after "joined".
    active = None
    st = sorted(v["ts"] for v in c.get("videos") or [] if v.get("ts"))   # every listed upload (members-only / premieres carry no views)
    listed = c.get("video_count") is not None and len(c.get("videos") or []) >= (c.get("video_count") or 0) - len(c.get("shorts") or []) - 2
    gaps = [i for i in range(1, len(st)) if st[i] - st[i - 1] >= 365 * DAY]
    run0 = st[gaps[-1]] if gaps else (st[0] if st and listed else None)
    if run0 and c.get("joined") and run0 - c["joined"] >= 365 * DAY and now - run0 >= 0:
        active = {"since": run0, "since_text": time.strftime("%m/%Y", time.localtime(run0)), "joined_year": time.strftime("%Y", time.localtime(c["joined"])),
                  "run_days": round((now - run0) / DAY), "by": "a 365+ day upload gap" if gaps else "the complete upload list",
                  "uploads": sum(1 for t in st if t >= run0)}
        active["reading"] = (f"re-purposed aged account (joined {active['joined_year']}, current run since {active['since_text']}: "
                             f"{active['uploads']} uploads in {active['run_days']} days, by {active['by']}) - its age counts from the run")
        age = (now - run0) / DAY
    elif c.get("joined") and ts and not listed and oldest_seen and (now - c["joined"]) / DAY - oldest_seen >= 365:
        active = {"since": None, "reading": "active since: unknown (the upload list is incomplete; the account is older than the uploads seen)"}
    up90 = sum(1 for t in ts if now - t <= 90 * DAY)
    per_week = round(up90 / (90 / 7), 2)
    durs = [v["dur"] for v in long_[:30] if v.get("dur")]
    avg_min = round(statistics.mean(durs) / 60, 1) if durs else None
    n_long, n_short = len(long_), len(shorts)
    total_listed = n_long + n_short
    shorts_share = round(n_short / total_listed, 2) if total_listed else 0
    kind = "shorts" if shorts_share >= 0.7 and n_long < 10 else ("long" if shorts_share <= 0.3 else "mixed")
    # monthly views (estimate)
    fresh_views = sum(v["views"] for v in long_ if v.get("ts") and 2 * DAY <= now - v["ts"] <= 90 * DAY)
    recent_month = fresh_views / 3
    sum_l = sum(v["views"] for v in long_); sum_s = sum(s["views"] for s in shorts)
    if active and active.get("since"):                # the run's own views per month of the run (not the account's 2007 total / 234 months)
        months_active = max(1.0, (now - active["since"]) / (30.4 * DAY))
        lifetime_month = (sum(v["views"] for v in long_ if v.get("ts") and v["ts"] >= active["since"]) + (sum_s if listed else 0)) / months_active
    else:
        months_active = max(1.0, ((now - c["joined"]) if c.get("joined") else (now - min(ts) if ts else 30 * DAY)) / (30.4 * DAY))
        lifetime_month = (c.get("total_views") or 0) / months_active
    short_view_share = sum_s / (sum_l + sum_s) if (sum_l + sum_s) else 0
    long_low = recent_month if recent_month else lifetime_month * (1 - short_view_share) * 0.3
    lifetime_long = lifetime_month * (1 - short_view_share)
    # recent uploads lead; the lifetime average (old eras of a 20-year-old channel) may lift the top of the range at most 3x
    long_high = max(recent_month * 1.6, min(lifetime_long, recent_month * 3)) if recent_month else lifetime_long * 0.6
    sh_month = lifetime_month * short_view_share
    rpm = rpm_for(" ".join([c.get("name") or "", c.get("keywords") or "", c.get("description") or "", " ".join((v.get("title") or "") for v in long_[:30])]))
    lang = lang_of([v.get("title") or "" for v in (long_[:30] + shorts[:20])])
    # RPM follows the AUDIENCE: English titles = an English (mostly tier-1) audience wherever the channel is registered;
    # other languages get their market's factor. The channel's country is only a hint (shown, not used).
    mult = 1.0 if lang in ("en", "?") else LANG_RPM.get(lang, 0.5)
    rev_low = (long_low * rpm["low"] / 1000 + sh_month * 0.5 * SHORTS_RPM[0] / 1000) * mult
    rev_high = (long_high * rpm["high"] / 1000 + sh_month * 1.2 * SHORTS_RPM[1] / 1000) * mult
    watch_h_year = (long_low + long_high) / 2 * 12 * (avg_min or 8) * 0.35 / 60      # ~35 % average view duration
    if subs < 1000:
        ypp = "not yet (under 1,000 subs)"
    elif watch_h_year >= 4000 or sh_month * 3 >= 10e6:
        ypp = "likely monetised"
    else:
        ypp = "maybe (close to the 4,000 h / 10M Shorts views bar)"
    eligible = ypp.startswith("likely")
    titles_blob = " ".join((v.get("title") or "") for v in long_[:30] + shorts[:20]).lower()
    flags = []
    if re.search(POLITICS, titles_blob):
        flags.append("politics / daily news (short-lived, risky)")
    if re.search(r"compilation|full episode|full movie|re-?upload|best moments|highlights", titles_blob):
        flags.append("reused-content risk (compilations / highlights)")
    if re.search(r"\bkids?\b|nursery|for children|toddler", titles_blob):
        flags.append("kids content (low RPM, no comments)")
    # the channel's own cadence: the median gap between its last 10 long uploads (a channel that posts every ~120 days has not
    # "stopped" after 108 days)
    lt = sorted((v["ts"] for v in long_[:11] if v.get("ts")), reverse=True)
    gap_med = _median([(lt[i] - lt[i + 1]) / DAY for i in range(len(lt) - 1)]) if len(lt) >= 3 else None
    stop_after = max(60, 2.5 * gap_med) if gap_med else 60
    if last_up is not None and last_up > 90:
        flags.append(f"no long upload for {int(last_up)} days" + (f" (it posts every ~{round(gap_med)} days)" if gap_med and last_up <= stop_after else ""))
    if rpm["high"] <= 3:
        flags.append("very low RPM niche")
    if active and active.get("since"):
        flags.append(active["reading"])
    # niche checks (research/wizofyt/LESSONS.md build 5) on this one channel; niche_checks() reads them across a sample
    main, main_med = (shorts, s_med) if kind == "shorts" else (long_, med)
    oh = _one_hit(main, main_med)
    if oh:
        flags.append(f"one hit: {oh['reading']}")
    lh = _left_hit(main, (out_s if kind == "shorts" else out_l)[0] if (out_s if kind == "shorts" else out_l) else None,
                   c.get("name") or "", subs, c.get("handle") or "")
    stopped = slow = None
    if kind != "shorts" and last_up is not None and 60 <= last_up <= 540 and n_long >= 5 and med >= 3000:
        if last_up > stop_after or not gap_med:
            stopped = {"days": round(last_up), "median_views": int(med), "gap_median": round(gap_med) if gap_med else None,
                       "reading": f"no long upload for {round(last_up)} days" + (f" (it used to post every ~{round(gap_med)} days)" if gap_med else "") +
                                  f" while its videos got a median of {fmt(med)} views: viewers it leaves behind = open demand"}
        else:
            slow = {"days": round(last_up), "gap_median": round(gap_med),
                    "reading": f"slow cadence (one video every ~{round(gap_med)} days; last one {round(last_up)} days ago) - not stopped"}
    mins = [v["dur"] / 60 for v in long_[:30] if v.get("dur")]
    l30 = [v["views"] for v in long_[:60] if (v.get("dur") or 0) >= 1800]
    checks = {"one_hit": oh, "left_hit": lh, "stopped": stopped, "slow_cadence": slow, "long30": {"n": len(l30), "med": int(_median(l30))},
              "ceiling": {"revenue": [round(rev_low), round(rev_high)], "under_10k": rev_high < TEN_K}, "active_since": active}
    return {
        "subs": subs, "total_views": c.get("total_views"), "video_count": c.get("video_count"), "country": c.get("country"),
        "age_days": round(age) if age else None, "age_months": round(age / 30.4, 1) if age else None, "joined": c.get("joined_text"),
        "new": bool(age and age <= max_age_months * 30.4), "oldest_seen_days": round(oldest_seen) if oldest_seen else None,
        "complete_list": complete, "last_upload_days": round(last_up) if last_up is not None else None,
        "uploads_90d": up90, "per_week": per_week, "avg_minutes": avg_min, "kind": kind, "n_long": n_long, "n_shorts": n_short,
        "median_views": int(med), "median_short_views": int(s_med), "views_per_sub": round(med / subs, 2) if subs else None,
        "short_views_per_sub": round(s_med / subs, 2) if subs else None,
        "best_views": max([v["views"] for v in long_] + [s["views"] for s in shorts] + [0]),
        "best_x": max([v.get("x") or 0 for v in long_[:60]] + [0]), "best_short_x": max([s.get("x") or 0 for s in shorts[:48]] + [0]),
        "outliers": [{"id": v["id"], "title": v["title"], "views": v["views"], "x": v["x"], "days": round((now - v["ts"]) / DAY) if v.get("ts") else None,
                      "dur": v.get("dur")} for v in out_l[:12]],
        "short_outliers": [{"id": s["id"], "title": s["title"], "views": s["views"], "x": s["x"]} for s in out_s[:8]],
        "hit_rate": hit_rate, "n_outliers_5x": sum(1 for v in long_[:60] if (v.get("x") or 0) >= 5),
        "monthly_views": [int(long_low + sh_month * 0.5), int(long_high + sh_month * 1.2)],
        "lifetime_monthly_views": int(lifetime_month), "recent_monthly_long_views": int(recent_month),
        "rpm": rpm, "lang": lang, "rpm_mult": round(mult, 2), "revenue": [round(rev_low), round(rev_high)], "ypp": ypp, "eligible": eligible,
        "faceless": faceless_hint(c), "flags": flags,
        "median_minutes": round(_median(mins), 1) if mins else None, "checks": checks,
        "spark": [v["views"] for v in reversed(long_[:30])] if kind != "shorts" else [s["views"] for s in reversed(shorts[:30])],
    }


def opportunity(m, mode=None):
    """0-100: proven demand on a small / young channel, repeatable outliers, money per view. Why-lines explain the score."""
    why, sc = [], 0.0
    med = m["median_short_views"] if (mode == "shorts" or m["kind"] == "shorts") else m["median_views"]
    vps = (m["short_views_per_sub"] if (mode == "shorts" or m["kind"] == "shorts") else m["views_per_sub"]) or 0
    d = max(0, min(1, (math.log10(med + 1) - 3) / 3)) if med else 0             # 1k -> 0, 1M -> 1
    sc += 25 * d
    sc += 20 * min(vps, 2) / 2 * min(1, (med or 0) / 5000)       # views/sub only counts with real views behind it
    if vps >= 1 and med >= 3000:
        why.append(f"median views {vps:.1f}x its subscribers (pushed to new viewers)")
    sc += 15 * min(m["hit_rate"], 0.5) / 0.5
    if m["hit_rate"] >= 0.2:
        why.append(f"{int(m['hit_rate'] * 100)} % of recent uploads beat 2x its median")
    if m["n_outliers_5x"]:
        sc += min(5, m["n_outliers_5x"] * 1.5); why.append(f"{m['n_outliers_5x']} video(s) at 5x+ median")
    if m["age_months"] is not None:
        if m["age_months"] <= 6:
            sc += 15; why.append(f"only {m['age_months']:.0f} months old")
        elif m["age_months"] <= 12:
            sc += 10; why.append(f"{m['age_months']:.0f} months old")
        elif m["age_months"] <= 24:
            sc += 4
    if m["subs"] and m["subs"] < 100_000:
        sc += 8
    elif m["subs"] and m["subs"] < 500_000:
        sc += 4
    sc += 12 * min(m["rpm"]["high"], 20) / 20
    if m["last_upload_days"] is not None and m["last_upload_days"] > 90 and m["kind"] != "shorts":
        sc -= 8
    sc -= 6 * len([f for f in m["flags"] if "politics" in f or "reused" in f or "kids" in f])
    if (m["video_count"] if m["video_count"] is not None else m["n_long"] + m["n_shorts"]) < 5:
        sc *= 0.7; why.append("very few videos (low confidence)")
    oh = (m.get("checks") or {}).get("one_hit")
    if oh:                                            # an outlier is not a niche (Qjw0): one video carrying a young channel proves a topic
        sc *= 0.85; why.append(f"one-hit channel: {oh['hits']} video(s) hold {round(100 * oh['share'])} % of its views (a topic, not a niche yet)")
    return max(0, min(100, round(sc))), why


# ------------------------------------------------------------------ NICHE CHECKS (research/wizofyt/LESSONS.md build 5): public data, shown, never scored
# Each check = {id, label, status, reading, why, evidence: [{label, url, note}], value}; status: ok | info | flag (a red flag) | gap (an opening).
# search (report.json summary.checks + summary.lines + per-channel m.checks), analyze (data.json checks), saturation (result.json checks + card).
CHECK_LABEL = {"one_hit": "One outlier = a topic, not a niche", "topic_breadth": "Topic breadth of the outliers",
               "ceiling": "Money ceiling ($10K / month bar)", "vanished": "Vanished competitors (demand left behind)",
               "length_gap": "Length gap (a long lean-back version open?)", "left_hit": "Left its hit (that subject open?)"}
TEN_K = 10_000          # Qjw0 / PLAYBOOK 6: the niche's reachable channels must make $10K+ / month (estimate: public views x RPM)
GONE_RX = r"has been terminated|does not exist|HTTP Error 404|HTTP Error 410|no longer available|account .{0,30}(suspended|closed)|channel was removed|This channel is not available"
YOUNG_RPM = {"gaming", "animation", "music", "sports", "celebrity", "story"}   # audiences that rarely sit through 40+ min (length gap caveat)


def _one_hit(ups, med):
    """an outlier is not a niche (Qjw0, ZLSP): under 15 uploads and ONE video at 10x+ the median holding >= 50 % of the views (or two at
    5x+ holding >= 70 %) = survivorship: it proves a TOPIC, not a niche. ups = the channel's uploads of its main kind, newest first."""
    vs = sorted((u.get("views") or 0 for u in ups), reverse=True)
    n, tot = len(vs), sum(vs)
    if n < 3 or not tot or not med or vs[0] < 10_000:
        return None
    s1, s2 = vs[0] / tot, (vs[0] + vs[1]) / tot
    if n >= 15:                                       # at any upload count: ONE video with 80 %+ of the views is a fluke, not a niche
        if not (vs[0] >= 10 * med and s1 >= 0.8):     # (Stickstory: 30 uploads, one 915K video = 95 % of its views, 1947x its median)
            return None
        hits, sh = 1, s1
    elif vs[0] >= 10 * med and s1 >= 0.5:
        hits, sh = 1, s1
    elif n >= 4 and vs[1] >= 5 * med and s2 >= 0.7:
        hits, sh = 2, s2
    else:
        return None
    return {"uploads": n, "hits": hits, "share": round(sh, 2), "x": round(vs[0] / med, 1), "best_views": vs[0],
            "reading": f"{n} uploads and {'one video holds' if hits == 1 else 'two videos hold'} {round(100 * sh)} % of the views "
                       f"({round(vs[0] / med)}x the median): it proves a topic, not a niche"}


def _left_hit(ups, top, name="", subs=None, handle=""):
    """the channel left its hit: none of its last 10 titles shares a content word with its best outlier (ZLSP) - the hit's subject may
    be open, or it did not repeat. Not for 1M+ sub networks (HISTORY's many shows are not 'leaving a hit'); the channel's own name /
    handle words and the words in 60 %+ of its titles ('| Sleepy History' brand suffixes) never count as shared subject words."""
    if not top or (top.get("x") or 0) < 5 or (subs or 0) > 1_000_000:
        return None
    titled = [u for u in ups[:60] if u.get("title")]
    df = Counter(w for u in titled for w in set(_ctoks(u["title"])))
    brand = set(_ctoks(name or "")) | set(_ctoks(re.sub(r"(?<=[a-z])(?=[A-Z])", " ", (handle or "").lstrip("@"))))
    brand |= {w for w, k in df.items() if len(titled) >= 8 and k / len(titled) >= 0.6}
    tt = set(_ctoks(top.get("title"))) - brand
    last = [u for u in ups[:11] if u.get("id") != top.get("id")][:10]
    if len(last) < 5 or not tt or any(tt & (set(_ctoks(u.get("title"))) - brand) for u in last):
        return None
    return {"title": top.get("title"), "x": top.get("x"), "id": top.get("id"),
            "reading": f"its last {len(last)} uploads share no word with its best outlier \"{(top.get('title') or '')[:60]}\" ({top.get('x')}x): "
                       "it left its hit - that subject may be open, or it did not repeat"}


TOPIC_FMT = set("""shocked surprised stunned amazed couldn't couldnt believe reacted reacts reaction discovered discovers found finally revealed
reveals happened happens changed changes became turned realized realised learned called saw seen tried why when what how
were was own used using uses possible running ran almost always never ever same different another other others""".split())   # format / filler, not subject


def _topic_breadth(titles, drop=(), base=None):
    """distinct TOPICS among outlier titles (Qjw0: a niche needs dozens of topics that work, not one lucky subject). drop = the niche's own
    words (stems: the search query / the niche core / the channel's core words); hype, format and astonishment words go too. A word in
    40 %+ of the outliers is the format ("The lost city of ...") unless base (the same channels' other titles) shows it is 1.5x+ more
    common in the outliers: then it is a SUBJECT carrying them (narrow at 60 %+, e.g. every history outlier is about the Titanic).
    Titles sharing 2+ subject words, or 1 with Jaccard >= 0.3, = one topic."""
    ts = list(dict.fromkeys(t for t in titles if t))
    n = len(ts)
    out = {"outliers": n, "topics": None, "groups": [], "level": None, "dominant": None}
    if n < 3:
        return out
    drop = set(drop)
    clean = lambda t: re.sub(r"['’]s\b", "", t)       # "Titanic's" = "Titanic"
    tok = lambda t: {s for s, w in _ctok_pairs(clean(t)) if w not in HYPE and w not in FORMATISH and w not in TOPIC_FMT and s not in drop}
    toks = [tok(t) for t in ts]
    df = Counter(s for tk in toks for s in tk)
    frequent = {s for s, k in df.items() if k >= max(3, 0.4 * n)}
    subjects = {}
    bt = [tok(t) for t in dict.fromkeys(base or []) if t and t not in set(ts)]
    if len(bt) >= 8:
        for s in frequent:
            sb = sum(1 for x in bt if s in x) / len(bt)
            if df[s] / n >= 0.6 and df[s] / n >= 1.5 * max(sb, 0.02):
                subjects[s] = round(df[s] / n, 2)
    toks = [tk - (frequent - set(subjects)) for tk in toks]     # format words can't make two titles one topic
    par = list(range(n))

    def find(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            sh = toks[i] & toks[j]
            if len(sh) >= 2 or (sh and len(sh) / len(toks[i] | toks[j]) >= 0.3):
                par[find(i)] = find(j)
    cl = {}
    for i in range(n):
        if toks[i]:
            cl.setdefault(find(i), []).append(i)
    groups = sorted(cl.values(), key=len, reverse=True)
    k = len(groups)
    dom = max(subjects.items(), key=lambda x: x[1]) if subjects else None
    out.update(topics=k, format_only=sum(1 for t in toks if not t), dropped=sorted(drop)[:6], format_words=sorted(frequent - set(subjects))[:6],
               dominant={"word": dom[0], "share": dom[1]} if dom and n >= 5 else None,
               groups=[{"size": len(g), "words": [w for w, _ in Counter(x for i in g for x in toks[i]).most_common(3)], "example": ts[g[0]][:90]}
                       for g in groups[:6]])
    out["level"] = ("narrow" if n >= 5 and (k <= 2 or out["dominant"]) else
                    "broad" if (k >= 10 or (k >= 6 and k / n >= 0.6)) else "some" if n >= 5 else "few")
    return out


def _gone_p(cid):
    return os.path.join(CACHE, "gone", cid + ".json")


def _mark_gone(cid, why):
    """a channel page that answers 404 / 'terminated' / 'does not exist': kept (with its last known numbers) for the vanished check"""
    if cid and not os.path.exists(_gone_p(cid)):
        _w(_gone_p(cid), {"id": cid, "at": time.time(), "why": str(why)[:200]})


def _unmark_gone(cid):
    try:
        os.remove(_gone_p(cid))
    except OSError:
        pass


def _gone_record(cid):
    """a vanished channel + what this PC last read about it (a stale cache: no request) - None when it is not gone"""
    g = _j(_gone_p(cid)) if cid else None
    if not g:
        return None
    last = None
    for p in (os.path.join(CACHE, "channels", cid + ".json"), os.path.join(CACHE, "light", f"{cid}-videos.json"),
              os.path.join(CACHE, "light", f"{cid}-shorts.json")):
        c = _j(p)
        if c and (c.get("videos") or c.get("shorts")) and (not last or (c.get("fetched") or 0) > (last.get("fetched") or 0)):
            last = c
    rec = {"cid": cid, "url": f"https://www.youtube.com/channel/{cid}", "gone_since": time.strftime("%Y-%m-%d", time.localtime(g["at"])), "why": g.get("why"),
           "name": None, "subs": None, "med": None, "best": None, "last_seen": None}
    if last:
        ups = [u for u in (last.get("videos") or last.get("shorts") or []) if u.get("views") is not None]
        rec.update(name=last.get("name"), subs=last.get("subs"), med=int(_median([u["views"] for u in ups[:30]])) if ups else None,
                   best=max([u["views"] for u in ups] + [0]) if ups else None,
                   last_seen=time.strftime("%Y-%m-%d", time.localtime(last["fetched"])) if last.get("fetched") else None)
    return rec


def _probe_gone(cids, tab, cb=None, cap=3):
    """is a channel this PC saw in the niche before still there? One light list each (cached 3 days, through the lock), at most `cap`
    per run - never a loop over the cache. -> the vanished records"""
    out, asked = [], 0
    for cid in cids:
        if _gone_record(cid):
            out.append(_gone_record(cid)); continue
        if asked >= cap or _light_fresh(cid, tab):
            continue
        asked += 1
        try:
            light_channel(cid, tab, cb=cb)
        except YtBlocked:
            raise
        except (Exception, SystemExit):
            pass
        r = _gone_record(cid)
        if r:
            out.append(r)
    return out, asked


def niche_checks(chans, mode, ceiling=None, vanished=(), rpm_key=None, scope="niche", niche_words=(), base_titles=None):
    """the study's niche checks over the channels of a search / saturation sample (or one analysed channel). chans: [{name, url, subs,
    med, best, n, last_up, one_hit, stopped, outliers: [{id, title, views, x, dur}], lmed (median minutes), long30 {n, med}, seed,
    dedicated}]; ceiling {range, channel, url, basis} or None; vanished = gone records (_gone_record).
    scope: niche (a search), link (a saturation check: chans[seed] = the link's channel), channel (analyze: chans = [that channel]).
    niche_words = the niche's own words (stems), left out when the outliers' topics are counted; base_titles = the channels' other titles
    (tells a format word from a subject that carries the outliers)."""
    long_ = mode != "shorts"
    url_v = lambda i: f"https://youtu.be/{i}" if long_ else f"https://youtube.com/shorts/{i}"
    out = []

    def add(id_, status, reading, why, evidence=None, value=None):
        out.append({"id": id_, "label": CHECK_LABEL[id_], "status": status, "reading": reading, "why": why, "evidence": evidence or [], "value": value})
    # 1. one outlier = a topic, not a niche
    oh = [c for c in chans if c.get("one_hit")]
    seed = next((c for c in oh if c.get("seed")), None)
    why1 = "An outlier is not a niche: few uploads + one hit = survivorship bias. A niche needs dozens of topics that work (Qjw0, ZLSP)."
    ev1 = [{"label": (c.get("name") or "?")[:30], "url": c.get("url"), "note": c["one_hit"]["reading"]} for c in ([seed] if seed else []) + [c for c in oh if c is not seed][:2]]
    if seed:
        add("one_hit", "flag", (f"This channel is a one-hit channel: {seed['one_hit']['reading']}." if scope == "channel" else
                                f"Your link's channel {seed.get('name') or ''} is a one-hit channel: {seed['one_hit']['reading']}.") +
            " Prove the niche with other channels' repeated wins before you copy this one video.", why1, ev1, len(oh))
    elif oh:
        add("one_hit", "flag" if len(oh) >= max(2, 0.3 * len(chans)) else "info",
            f"{len(oh)} of {len(chans)} channels are one-hit channels (under 15 uploads, 1-2 videos hold most of the views): their hits prove "
            "topics, not this niche.", why1, ev1, len(oh))
    elif chans:
        add("one_hit", "ok", "Not a one-hit channel: its views are spread over several videos." if scope == "channel" else
            f"No one-hit channel among the {len(chans)} channels: their views are spread over several videos.", why1, [], 0)
    lh = [c for c in chans if c.get("left_hit")] if scope == "channel" else []
    for c in lh[:1]:
        add("left_hit", "gap", f"This channel {c['left_hit']['reading']}.", "Its best subject is proven demand it no longer serves: check who "
            "else covers it before you build a run on it (ZLSP).", [{"label": "its best outlier", "url": url_v(c["left_hit"]["id"]),
                                                                       "note": (c["left_hit"]["title"] or "")[:70]}] if c["left_hit"].get("id") else [], 1)
    # 2. topic breadth of the outliers (real views only)
    vfloor = 10_000 if long_ else 100_000
    outs = [o for c in chans for o in c.get("outliers") or [] if (o.get("x") or 0) >= 2 and (o.get("views") or 0) >= vfloor]
    tb = _topic_breadth([o.get("title") for o in outs], niche_words, base_titles)
    byt = {(o.get("title") or "")[:90]: o for o in outs}
    if tb["topics"] is not None:
        st = {"narrow": "flag", "broad": "ok"}.get(tb["level"], "info")
        ex = "; ".join(f"{', '.join(g['words']) or '?'} ({g['size']})" for g in tb["groups"][:4])
        add("topic_breadth", st,
            ((f"{round(100 * tb['dominant']['share'])} % of the {tb['outliers']} outliers are about \"{tb['dominant']['word']}\"" if tb.get("dominant") else
              f"{tb['outliers']} outliers but only {tb['topics']} topic(s) ({ex})") + ": one subject carries this - more a topic than a niche."
             if tb["level"] == "narrow" else
             f"{tb['topics']} different topics among {tb['outliers']} outliers ({ex}...): many subjects work - a catalogue of dozens of topics looks possible."
             if tb["level"] == "broad" else
             f"{tb['topics']} topics among {tb['outliers']} outliers ({ex}): some breadth - list 20+ checkable subjects before you launch."),
            "A niche must give dozens of topics, not one lucky subject (Qjw0). Topics = outlier titles grouped by their subject words "
            f"(the niche's own words{': ' + ', '.join(tb['dropped']) if tb.get('dropped') else ''} left out).",
            [{"label": f"topic {i + 1} ({g['size']} outlier{'s' if g['size'] > 1 else ''})", "url": url_v(byt[g["example"]]["id"]) if byt.get(g["example"], {}).get("id") else "",
              "note": g["example"]} for i, g in enumerate(tb["groups"][:3])], tb["topics"])
    else:
        add("topic_breadth", "info", f"Only {tb['outliers']} outlier(s) with real views ({fmt(vfloor)}+) - too few to count topics.",
            "A niche must give dozens of topics, not one lucky subject (Qjw0).", [], None)
    # 3. money ceiling
    if not long_:
        add("ceiling", "info", f"Shorts pay ~${SHORTS_RPM[0]}-{SHORTS_RPM[1]} per 1,000 views in every niche: $10K / month takes ~100-330M Shorts "
                               "views a month - plan long-form (or a product) for the money.", "Ceiling test: the reachable channels must make $10K+ / month (Qjw0, PLAYBOOK 6).")
    elif ceiling and ceiling.get("range"):
        lo, hi = ceiling["range"]
        who = ceiling.get("who") or "The best channel under 1M subs here"
        ev3 = [{"label": (ceiling.get("channel") or "?")[:30], "url": ceiling.get("url"), "note": f"{money(lo)}-{money(hi)} / month (estimate)"}] if ceiling.get("url") else []
        if hi < TEN_K:
            add("ceiling", "flag", f"{who} makes ~{money(lo)}-{money(hi)} / month (estimate) - under the $10K / month bar: "
                                   "don't launch it as it is, bend it (an older / richer audience, longer videos, a tier-1 language).",
                "Ceiling test: the niche's reachable channels must make $10K+ / month; a beginner reaches a fraction of the ceiling (Qjw0, PLAYBOOK 6). "
                + (ceiling.get("basis") or ""), ev3, hi)
        else:
            add("ceiling", "ok", f"{who} makes ~{money(lo)}-{money(hi)} / month (estimate): above the $10K bar.",
                "Ceiling test: $10K+ / month for the reachable channels (Qjw0, PLAYBOOK 6). " + (ceiling.get("basis") or ""), ev3, hi)
    # 4. vanished competitors: page gone (404 / terminated) or stopped uploading while its videos still got views
    stopped = sorted([c for c in chans if c.get("stopped")], key=lambda c: -(c.get("med") or 0))
    van = list(vanished or [])
    why4 = ("A competitor that vanished (terminated, deleted) or stopped uploading leaves viewers who still want the format = open demand "
            "(_mMr, wXk1). For a terminated one, find out WHY (reused content, spam, copyright) before you copy anything.")
    ev4 = [{"label": f"gone since {g['gone_since']}", "url": g["url"], "note": f"{(g.get('name') or g['cid'])[:30]}" +
            (f": {fmt(g['subs'])} subs, median {fmt(g['med'])} when last read ({g['last_seen']})" if g.get("med") is not None else "")} for g in van[:3]] + \
          [{"label": f"stopped {c['stopped']['days']} d ago", "url": c.get("url"), "note": f"{(c.get('name') or '?')[:30]}: median {fmt(c.get('med'))}"} for c in stopped[:3]]
    if scope == "channel" and stopped and not van:
        c = stopped[0]
        add("vanished", "gap", f"This channel stopped uploading {c['stopped']['days']} days ago while its videos still got a median {fmt(c.get('med'))} "
                               "views: its viewers are still out there - a gap a new channel can fill (find out why it stopped first).", why4, ev4, 1)
    elif van or stopped:
        bits = []
        if van:
            bits.append(f"{len(van)} channel(s) of this niche are gone (page 404 / terminated): " +
                        ", ".join(f"{(g.get('name') or g['cid'])[:28]}" + (f" (median {fmt(g['med'])})" if g.get("med") is not None else "") for g in van[:3]))
        if stopped:
            bits.append(f"{len(stopped)} channel(s) stopped uploading while their videos still got views: " +
                        ", ".join(f"{(c.get('name') or '?')[:28]} ({c['stopped']['days']} d, median {fmt(c.get('med'))})" for c in stopped[:3]))
        add("vanished", "gap", "; ".join(bits) + " - their viewers are still out there.", why4, ev4, len(van) + len(stopped))
    elif chans:
        add("vanished", "ok", (f"Still uploading (last long upload {chans[0]['last_up']} days ago)." if scope == "channel" and chans[0].get("last_up") is not None
                               else "Still uploading." if scope == "channel" else
                               "No competitor here vanished or stopped uploading recently (a page that is gone shows only when a channel this "
                               "PC read before is read again)."), why4, [], 0)
    # 5. length gap: the biggest channels' outliers are short and nobody does long lean-back
    if long_:
        big = sorted([c for c in chans if c.get("dedicated", True)], key=lambda c: -(c.get("subs") or 0))[:5]
        om = [o["dur"] / 60 for c in big for o in c.get("outliers") or [] if o.get("dur") and (o.get("x") or 0) >= 2]
        lm = [(c.get("lmed"), c) for c in chans if c.get("lmed")]
        longest = max(lm, key=lambda x: x[0]) if lm else (None, None)
        n30 = sum((c.get("long30") or {}).get("n", 0) for c in chans)
        m30 = _median([(c.get("long30") or {}).get("med") for c in chans if (c.get("long30") or {}).get("n")])
        why5 = ("Go long where the giants are short: older / TV viewers watch 40-100 min and pay higher RPMs (wXk1); start a step shorter than "
                "the target and lengthen (10 -> 20-30 -> 40-60 min) as the AVD holds (Qjw0, CVzX).")
        ev5 = [{"label": f"{(c.get('name') or '?')[:30]}", "url": url_v(o["id"]) if o.get("id") else c.get("url"),
                "note": f"{round(o['dur'] / 60)} min, {o.get('x')}x: {(o.get('title') or '')[:50]}"} for c in big[:2] for o in (c.get("outliers") or [])[:1] if o.get("dur")]
        # long versions that already WIN (3+ videos of 30+ min at 2x+ the channel's median): proof, not a gap to "lengthen into"
        wins = sorted([c for c in chans if (c.get("long30") or {}).get("n", 0) >= 3 and c.get("med") and
                       (c["long30"].get("med") or 0) >= 2 * c["med"]], key=lambda c: -(c["long30"]["med"] / c["med"]))
        lw = wins[0] if wins else None
        lw_txt = (f"{lw['long30']['n']} videos of 30+ min, median {fmt(lw['long30']['med'])} views vs {fmt(lw['med'])} for "
                  f"{'its' if scope == 'channel' else (lw.get('name') or '?') + chr(39) + 's'} uploads overall "
                  f"({lw['long30']['med'] / lw['med']:.0f}x)") if lw else ""
        if len(om) >= 4 and lw and scope == "channel":
            add("length_gap", "ok", f"Long versions already work here: {lw_txt}. Its outliers run ~{_median(om):.0f} min - "
                                    "keep making the long ones (they are its best), no need to lengthen step by step.", why5, ev5, round(_median(om), 1))
        elif len(om) >= 4:
            omed = _median(om)
            young = " (a young audience rarely sits through 40+ min - weigh it)" if rpm_key in YOUNG_RPM else ""
            tail = (f" Long versions already work in the sample: {lw_txt}." if lw else
                    f" {n30} videos of 30+ min {'here' if scope == 'channel' else 'in the sample'} got a median {fmt(m30)} views." if n30 else
                    " It never posts 30+ min: test a 20-30 min version first." if scope == "channel" else
                    " Nobody here posts 30+ min yet: test a 20-30 min version first.")
            if omed < 15 and (longest[0] or 0) < 40:
                add("length_gap", "gap",
                    (f"This channel's outliers run ~{omed:.0f} min and it averages ~{(longest[0] or 0):.0f} min: a long lean-back version (40-60 min, "
                     f"calm) of its format is a gap to test{young} - check the niche's other channels with a search first." if scope == "channel" else
                     f"The biggest channels' outliers run ~{omed:.0f} min and no channel here averages 40+ min (longest: "
                     f"{(longest[1] or {}).get('name') or '-'} ~{(longest[0] or 0):.0f} min): a long lean-back version (40-60 min, calm) is open{young}.") +
                    tail, why5, ev5, round(omed, 1))
            elif (longest[0] or 0) >= 40:
                add("length_gap", "ok", f"Long versions exist already: {(longest[1] or {}).get('name') or '?'} averages ~{longest[0]:.0f} min "
                                        f"(the outliers run ~{omed:.0f} min).", why5, ev5, round(omed, 1))
            elif lw:
                add("length_gap", "info", f"The outliers run ~{omed:.0f} min and no channel averages 40+ min, but long versions already win: "
                                          f"{lw_txt} - go long from the start{young}.", why5, ev5, round(omed, 1))
            else:
                add("length_gap", "info", f"The outliers run ~{omed:.0f} min and no channel averages 40+ min: a longer (40-60 min) version may be "
                                          f"open{young} - lengthen a step at a time.", why5, ev5, round(omed, 1))
        else:
            add("length_gap", "info", "Too few dated outliers with a length to compare.", why5, [], None)
    return out


def _check_lines(checks):
    """the raised checks as report lines (the page and the console already show summary.lines)"""
    return [f"Check - {c['label']}: {c['reading']}" for c in checks if c["status"] in ("flag", "gap")]


def _chan_of_row(r, mode):
    """a search row -> the channel shape niche_checks() reads"""
    m = r["m"]; sh = mode == "shorts" or m["kind"] == "shorts"
    ck = m.get("checks") or {}
    return {"cid": r["id"], "name": r.get("name"), "url": r.get("url"), "subs": m["subs"], "med": m["median_short_views"] if sh else m["median_views"],
            "best": m["best_views"], "n": m["n_shorts"] if sh else m["n_long"], "last_up": m["last_upload_days"], "one_hit": ck.get("one_hit"),
            "stopped": ck.get("stopped"), "outliers": m["short_outliers"] if sh else m["outliers"], "lmed": m.get("median_minutes"),
            "long30": ck.get("long30"), "dedicated": True, "seed": False}


def niche_summary(rows, mode=None):
    """saturation + competition verdict from every channel the search saw"""
    n = len(rows)
    if not n:
        return {"verdict": "NO DATA", "lines": ["YouTube returned nothing - try another seed or wait (rate limit)."]}
    giants = [r for r in rows if (r["m"]["subs"] or 0) >= 1_000_000]
    new = [r for r in rows if r["m"]["new"]]
    def win(r):                                       # real demand in absolute views, not a 19-sub channel with 50 views
        m = r["m"]; med = m["median_short_views"] if m["kind"] == "shorts" else m["median_views"]
        vps = (m["short_views_per_sub"] if m["kind"] == "shorts" else m["views_per_sub"]) or 0
        return med >= 10_000 or (m["best_views"] >= 100_000 and (m["subs"] or 0) < 50_000) or (vps >= 1 and med >= 3_000)
    new_win = [r for r in new if win(r)]
    small_win = [r for r in rows if (r["m"]["subs"] or 0) < 50_000 and win(r)]
    meds = [x for x in ((r["m"]["median_short_views"] if r["m"]["kind"] == "shorts" else r["m"]["median_views"]) for r in rows) if x]
    peers = [r for r in rows if (r["m"]["subs"] or 0) < 1_000_000] or rows       # ceiling = what a reachable channel makes, not the BBC
    top_rev = max((r["m"]["revenue"][1] for r in peers), default=0)
    top_r = max(peers, key=lambda r: r["m"]["revenue"][1]) if peers else None
    lines = [f"{n} channels scanned: {len(giants)} giants (1M+ subs), {len(new)} new (<= max age), {len(new_win)} new channels already winning, "
             f"{len(small_win)} small channels (< 50k subs) winning.",
             f"Typical median views {fmt(_median(meds))}; ceiling of the channels under 1M subs ~{money(top_rev)}/month (estimate)."]
    if not meds or (_median(meds) < 3000 and not new_win):
        v = "UNPROVEN"; lines.append("Most channels here get few views - little demand, or the keyword finds the wrong channels (agencies, tutorials). Try the words viewers would search, e.g. the topic of a video you saw win.")
    elif len(new_win) >= 2:
        v = "OPEN"; lines.append("Several NEW channels already win - the window is open. Move fast and out-package them.")
    elif small_win and len(giants) < n * 0.4:
        v = "COMPETITIVE BUT OPEN"; lines.append("Small channels still break through. Pick one proven format and a twist.")
    elif len(giants) >= n * 0.4 and not new_win:
        v = "SATURATED"; lines.append("Giants own it and no new channel wins - bend it (same format, new subject / language / audience).")
    else:
        v = "MIXED"; lines.append("Some signals, no clear window - analyze the top 3 channels before deciding.")
    if top_rev and top_rev < TEN_K:                   # the $10K ceiling test (Qjw0, PLAYBOOK 6): a gate on launching it as it is
        lines.append(f"Ceiling under $10K/month (estimate, best channel under 1M subs ~{money(top_rev)}): don't launch it as it is - bend it "
                     "(an older / richer audience, longer videos, a tier-1 language)." + (" Low ceiling: even the best channel here makes little - "
                                                                                          "check RPM and length." if top_rev < 3000 else ""))
    return {"verdict": v, "lines": lines, "n": n, "giants": len(giants), "new": len(new), "new_winning": len(new_win),
            "small_winning": len(small_win), "median_views": int(_median(meds)), "ceiling": top_rev,
            "ceiling_range": top_r["m"]["revenue"] if top_r else None, "ceiling_channel": {"name": top_r["name"], "url": top_r["url"]} if top_r else None,
            "gate_10k": bool(top_rev and top_rev < TEN_K)}


# ------------------------------------------------------------------ search
SP = {"year_4_20": "EgQIBRgD", "year_20": "EgQIBRgC", "year_short": "EgQIBRgB", "month": "EgIIBA%3D%3D", "year": "EgIIBQ%3D%3D"}


def _queries(q, mode):
    s = lambda sp: f"https://www.youtube.com/results?search_query={quote_plus(q)}&sp={sp}"
    if mode == "shorts":
        return [("shorts this year", s(SP["year_short"])), ("#shorts", f"ytsearch30:{q} #shorts")]
    one = len(q.split()) == 1                         # "history" alone also finds "chat history": add the faceless long-form angle
    if mode == "long":
        return [("relevance", f"ytsearch30:{q}"), ("4-20 min this year", s(SP["year_4_20"])), ("20+ min this year", s(SP["year_20"]))] + \
               ([("documentary", f"ytsearch30:{q} documentary")] if one else [])
    return [("relevance", f"ytsearch30:{q}"), ("this year", s(SP["year"]))] + ([("documentary", f"ytsearch20:{q} documentary")] if one else [])


def _feed_tags(q):
    words = [w for w in re.findall(r"[a-z0-9]+", q.lower()) if w not in TITLE_STOP]
    return ["".join(words)] + [w for w in words if len(w) >= 4 and len(words) > 1][:2]   # "#3d" alone = 3D printing: too broad


def seed_link(seed):
    """'video' / 'channel' when a search seed is ONE YouTube channel / @handle / video / Short link (search() then lists that channel's
    similar channels), None for niche words; ValueError (readable) for another site's link or a link mixed into words"""
    from studio.nichecomments import yt_ref_ok        # (lazy: nichecomments imports this module) the HOST first, before any request
    s = (seed or "").strip()
    low = s.lower()
    if re.search(r"\s", s):
        if re.search(r"https?://|www\.|youtu\.be/|youtube\.com/", low):
            raise ValueError("Paste the channel link alone (or type the niche words without a link)")
        return None
    if yt_ref_ok(s):                                  # youtube.com / youtu.be / @handle (2+ characters) / UC.. id
        if _vid(s):
            return "video"
        if any(channel_base(s)):
            return "channel"
        raise ValueError("That YouTube link is not a channel or a video - paste e.g. youtube.com/@name or a video / Short link, or type a niche")
    if re.match(r"[a-z][a-z0-9+.\-]*://", low) or low.startswith("www.") or "/" in s or s.startswith("@") or \
            ("." in s and re.search(NON_YT_RX, low)):   # another site's link (facebook.com/watch/?v=.. is NOT a YouTube video)
        raise ValueError("That is not a YouTube channel or video link - paste e.g. youtube.com/@name or a video / Short link, or type a niche")
    return None                                       # niche words, also one word with a dot ("asp.net", "chess.com")


def _similar_ref(link, mode, fresh, cb):
    """the reference of a similar-channels search: the link's channel (read_link) + the niche words the saturation check derives from
    its CHANNEL (link_niche: the words / hashtags its titles repeat; a video / Short link = its channel, the video only sets the mode and
    stands in when the channel has no uploads of that format); the channel's own name is dropped from the words when 2+ words remain.
    mode = the member's, else the video's / channel's format"""
    c0 = _CALLS[0]
    L = read_link(link, mode, fresh, cb)
    sc = L["channel"]
    titles, seed_title, niche = link_niche(sc, L["m"], L["mode"], None)
    if not titles and L["video"]:
        titles, seed_title, niche = link_niche(sc, L["m"], L["mode"], L["video"])
    q = (niche.get("query") or "").strip() or seed_title or sc.get("name") or ""
    brand = _brand_tokens(sc.get("name"))             # 2+ words of the channel's name in the query = its name, not its niche
    rest = [w for w in q.split() if w.lower() not in brand]   # (ONE such word is often the niche itself: "Reddit Stories", "Minecraft ...")
    weak_why = niche.get("weak_why") if niche.get("weak") else None
    if len({w.lower() for w in q.split()} & brand) >= 2:
        if len(rest) >= 2:
            q = " ".join(rest)                        # its own uploads would fill the search
        elif all(_stem(w.lower()) in GENERIC for w in rest):
            weak_why = "the words are mostly the channel's own name"   # "episode national geographic"
    how = "your choice" if mode else "the video's format" if L["vid"] else "the channel's main format"
    _log(f"[similar] {link} -> {sc.get('name')} ({fmt(sc.get('subs'))} subs; {L['mode']} = {how}) · niche words '{q}' (from {niche['source']})"
         + (f" · WEAK: {weak_why}" if weak_why else "") + f" · reading the link: {_CALLS[0] - c0} YouTube request(s)", cb)
    return {"cid": L["cid"], "name": sc.get("name") or L["cid"], "url": sc.get("url"), "handle": sc.get("handle"), "link": link, "vid": L["vid"],
            "video_title": (L["video"] or {}).get("title"), "mode": L["mode"], "mode_from": how, "query": q, "seed_title": seed_title,
            "weak_why": weak_why, "niche": {k: niche.get(k) for k in ("query", "core", "tags", "source", "weak", "weak_why", "topic")},
            "related": list(dict.fromkeys(x for x in sc.get("related") or [] if x != L["cid"]))}


PLAN_CALLS = {"channel": 5, "search": 2}   # cold YouTube requests: one channel (about + /videos 2 pages + /shorts 2), one search (~2 pages)
PLAN_SEC = 6.5                             # seconds per request: the >= 4 s gap + the request itself


def _feed_list(q, ref=None):
    """a search's Shorts hashtag feeds: a link's channel's own hashtags first (as the saturation check reads them), else the query's words"""
    return ((ref or {}).get("niche", {}).get("tags") or [])[:2] or _feed_tags(q)


_ch_cached = lambda c, fresh: bool(_cached(os.path.join(CACHE, "channels", c + ".json"), CH_TTL, fresh))
_mins = lambda calls: math.ceil(calls * PLAN_SEC / 60) if calls else 0


def _search_plan(q, mode, channels, related, fresh, ref=None):
    """the first [plan] line, BEFORE a search's YouTube searches: an upper bound (every channel new to this PC). None when every search
    and hashtag feed is cached (they cost 0): then _scan_plan's exact line is the plan. The real count is printed at the end."""
    s_ok = lambda u, n=30: bool(_cached(os.path.join(CACHE, "search", hashlib.md5(f"{u}|{n}".encode()).hexdigest()[:16] + ".json"), SEARCH_TTL, fresh, _has_views))
    qs = [u for _, u in _queries(q, mode)]
    s_cold = sum(1 for u in qs if not s_ok(u))
    feed, f_cold = 0, []
    if mode != "long":                                # hashtag feeds (1 page each) + up to one watch page per top Short of an unknown channel
        n_sh = channels + 6 if mode == "shorts" else max(6, channels // 2)
        f_cold = [t for t in _feed_list(q, ref) if not _cached(os.path.join(CACHE, "search", hashlib.md5(
            f"https://www.youtube.com/hashtag/{t}/shorts".encode()).hexdigest()[:16] + ".json"), SEARCH_TTL, fresh)]
        feed = len(f_cold) + (n_sh if f_cold else 0)
    if not s_cold and not f_cold:
        return None
    known = ([ref["cid"]] + ref["related"][:related]) if ref else []
    k_cold = sum(1 for c in known if not _ch_cached(c, fresh))
    n_search = max(1, channels - 1) if ref else channels
    n_more = max(0, related - (len(known) - 1)) if ref else related
    calls = PLAN_CALLS["search"] * (s_cold + (2 if n_more else 0)) + feed + PLAN_CALLS["channel"] * (k_cold + n_search + n_more)
    head = (f"channels like {ref['name']}: your link + {len(known) - 1} featured channel(s) ({len(known) - k_cold}/{len(known)} already read) + up to "
            f"{n_search} from the search '{q}'") if ref else f"search '{q}' ({mode or 'long + shorts'}): up to {n_search} channels"
    return (f"[plan] {head} (+ up to {n_more} similar) · {s_cold + len(f_cold)} YouTube search(es) to run · up to ~{calls} YouTube requests "
            f"(~{_mins(calls)} min) if every channel found is new to this PC (0 for each one read in the last 3 days - the exact count follows "
            f"once the channels are picked), plus any wait behind other YouTube jobs")


def _scan_plan(cids, similar, fresh):
    """the exact [plan] line once a search's channels are picked: a channel read in the last 3 days costs 0"""
    cold = sum(1 for c in cids if not _ch_cached(c, fresh))
    calls, more = PLAN_CALLS["channel"] * cold, (PLAN_CALLS["channel"] * similar + PLAN_CALLS["search"] * 2) if similar > 0 else 0
    return (f"[plan] scanning {len(cids)} channel(s): " + ("all already read on this PC = 0 YouTube requests" if not cold else
            f"{len(cids) - cold} already read on this PC (0 requests) + {cold} new = ~{calls} YouTube requests (~{_mins(calls)} min)")
            + (f", then up to {similar} similar channel(s) (up to ~{more} more requests if they are new)" if similar > 0 else "")
            + (", plus any wait behind other YouTube jobs" if calls or more else ""))


def search(seed, mode=None, max_age=12, min_ratio=0.0, channels=15, min_subs=0, max_subs=0, related=4, fresh=False, cb=None, faceless_only=False):
    """niche words -> channels of the niche; ONE channel / @handle / video / Short link -> that channel's similar channels (the channel
    pinned first, its featured channels, then a search of the niche words the saturation check derives from the link) - same report"""
    try:
        return _search(seed, mode, max_age, min_ratio, channels, min_subs, max_subs, related, fresh, cb, faceless_only)
    except YtBlocked as e:                            # stop at the first block: the rest of the search would only dig deeper
        raise SystemExit(str(e))


def _search(seed, mode, max_age, min_ratio, channels, min_subs, max_subs, related, fresh, cb, faceless_only):
    t0, c0 = time.time(), _CALLS[0]
    try:
        is_link = seed_link(seed)
    except ValueError as e:
        raise SystemExit(str(e))
    ref = _similar_ref(seed.strip(), mode, fresh, cb) if is_link else None     # a channel / video link: that channel's similar channels
    if ref:
        mode, q = ref["mode"], ref["query"]
    else:
        q = re.sub(r"\s+", " ", re.sub(STRIP_SEED, " ", seed, flags=re.I)).strip() or seed
    want_faceless = faceless_only or (not ref and bool(re.search(r"faceless", seed, re.I)))
    meta_ok = bool(re.search(r"youtube|channel|automation|make money", q, re.I) or re.search(META, q, re.I))   # "drawing tutorial" keeps tutorials
    _log(f"[niche] seed '{seed}' -> search '{q}' ({mode or 'long + shorts'})", cb)
    plan = _search_plan(q, mode, channels, related, fresh, ref)
    if plan:                                          # searches to run (cached ones: the exact line below is the plan)
        _log(plan, cb)
    pool, n_raw = {}, 0

    def keep(e):
        if not meta_ok and (re.search(META, e["title"] or "", re.I) or re.search(SERVICE_CH, e.get("channel") or "", re.I)):
            return False                              # guru videos ABOUT faceless channels / agencies selling videos are not the niche
        short = e["short"] or (e["dur"] is not None and e["dur"] <= 75)
        return not ((mode == "long" and (short or (e["dur"] or 0) < 240)) or (mode == "shorts" and not short))

    def collect(ents, label, into):
        kept = 0
        for e in ents:
            if e.get("cid") and keep(e):              # collaboration uploads without a channel id: no channel to scan
                p = into.setdefault(e["cid"], {"cid": e["cid"], "name": e["channel"], "hits": [], "via": set()})
                p["hits"].append(e); p["via"].add(label); kept += 1
        return kept

    for label, url in _queries(q, mode):
        ents = _search_flat(url, 30, cb, fresh); n_raw += len(ents)
        _log(f"  search '{label}': {len(ents)} results, {collect(ents, label, pool)} kept", cb)
    if mode != "long":                                # Shorts: the hashtag feeds (+ one watch page per top Short for its channel)
        tags = _feed_list(q, ref)                     # a link: its channel's own hashtags first (the saturation check's feeds)
        feed = []
        for i, t in enumerate(tags):
            if i and len(feed) >= 25:                 # the exact tag gave enough: single words only widen it
                break
            got = _shorts_feed(t, 40, cb, fresh); feed += [e for e in got if e["id"] not in {x["id"] for x in feed}]; n_raw += len(got)
            _log(f"  #{t} Shorts feed: {len(got)} shorts", cb)
        if feed:
            ents = resolve_short_channels(feed, channels + 6 if mode == "shorts" else max(6, channels // 2), cb)
            _log(f"  Shorts feed: {collect(ents, 'shorts feed', pool)} kept", cb)
    if not n_raw:                                     # a real search is never empty: YouTube refused us - no verdict on an empty sample
        raise SystemExit(f"YouTube returned no results for the search '{q}' (it is probably slowing this PC down) - wait ~10 minutes and "
                         "try again; nothing was saved")
    now = time.time()

    def pick(p):                                      # big hit views + several hits + RECENT hits (new channels are the point)
        fresh_hit = any(h.get("ts") and now - h["ts"] <= 120 * DAY for h in p["hits"])
        return math.log10(max(h["views"] or 1 for h in p["hits"]) + 1) + 0.4 * len(p["hits"]) + (1.0 if fresh_hit else 0)
    cand = sorted(pool.values(), key=lambda p: -pick(p))
    rows, seen, vanished = [], set(), []

    def add(cid, via, hits=None, tag=None):
        if cid in seen:
            return
        seen.add(cid)
        try:
            c = fetch_channel(cid, fresh=fresh, cb=cb)
        except YtBlocked:
            raise
        except (Exception, SystemExit) as e:
            g = _gone_record(cid)
            if g:                                     # a channel of this niche whose page is gone = demand left behind (vanished check)
                vanished.append(g)
            _log(f"  [skip] {cid}: {str(e)[:120]}" + (" (page gone - kept for the vanished check)" if g else ""), cb); return
        m = metrics(c, max_age_months=max_age)
        score, why = opportunity(m, mode)
        rows.append(dict({"id": c["id"], "name": c.get("name"), "url": c["url"], "handle": c.get("handle"), "via": via, "m": m, "score": score,
                          "why": why, "hits": [{"id": h["id"], "title": h["title"], "views": h["views"]} for h in (hits or [])[:3]],
                          "related": c.get("related", [])[:8]},
                         **({"link": tag} if tag else {})))   # link: "ref" = the link's channel (pinned first), "featured" = one it features
        med = m["median_short_views"] if m["kind"] == "shorts" else m["median_views"]
        _log(f"  [{len(rows):2d}] {(c.get('name') or '?')[:28]:28s} {fmt(m['subs']):>6s} subs  med {fmt(med):>6s}{' (shorts)' if m['kind'] == 'shorts' else ''}  "
             f"age {m['age_months'] or '?'} mo  score {score}", cb)

    feat = ref["related"][:related] if ref else []   # a link: its channel pinned first, then the channels it features (YouTube's own "similar")
    first = ([ref["cid"]] + feat) if ref else []
    picked = [p for p in cand if p["cid"] not in first][:max(1, channels - 1) if ref else channels]
    budget = related - len(feat)                      # the "similar channels" snowball (NexLev similar channels / similar videos)
    _log(_scan_plan(first + [p["cid"] for p in picked], budget, fresh), cb)
    _log(f"[niche] {len(pool)} channels in the results -> scanning the best {len(picked)} (+ up to {budget} similar)", cb)
    if ref:
        add(ref["cid"], "your link", tag="ref")
        for x in feat:
            add(x, f"featured by {ref['name']}", tag="featured")
    for p in picked:
        add(p["cid"], "search: " + ", ".join(sorted(p["via"])), p["hits"])
    if budget > 0:
        best = sorted(rows, key=lambda r: (r.get("link") != "ref", -r["score"]))[:3]     # a link's own channel first
        extra = [x for r in best for x in r["related"] if x not in seen][:budget]
        for x in extra:                               # 1) channels the best ones feature / link
            add(x, "featured by " + next(r["name"] for r in best if x in r["related"]))
        left = budget - len(extra)
        for r in best[:2]:                            # 2) a search on the best rows' top outlier title = channels copying that video
            if left <= 0:
                break
            o = (r["m"]["outliers"] or r["m"]["short_outliers"] or [None])[0]
            if not o:
                continue
            kw = " ".join([w for w in re.findall(r"[A-Za-z0-9']+", o["title"] or "") if w.lower() not in TITLE_STOP][:6])
            sim = {}
            collect(_search_flat(f"ytsearch20:{kw}", 20, cb, fresh), "similar", sim)
            new = [p for p in sorted(sim.values(), key=lambda p: -pick(p)) if p["cid"] not in seen][:max(1, (left + 1) // 2)]
            _log(f"  similar to '{(o['title'] or '')[:50]}': {len(new)} new channel(s)", cb)
            for p in new:
                add(p["cid"], f"similar to {r['name']}'s outlier", p["hits"]); left -= 1
    age_on = bool(max_age) and not ref                # channels LIKE a link are listed whatever their age (the Age column shows it)
    for r in rows:
        m = r["m"]; reasons = []
        if age_on and m["age_months"] is not None and m["age_months"] > max_age:
            reasons.append(f"older than {max_age} months")
        ratio = (m["short_views_per_sub"] if (mode == "shorts" or m["kind"] == "shorts") else m["views_per_sub"]) or 0
        if min_ratio and ratio < min_ratio:
            reasons.append(f"views/sub {ratio} < {min_ratio}")
        if min_subs and (m["subs"] or 0) < min_subs:
            reasons.append(f"under {fmt(min_subs)} subs")
        if max_subs and (m["subs"] or 0) > max_subs:
            reasons.append(f"over {fmt(max_subs)} subs")
        if mode == "long" and m["kind"] == "shorts":
            reasons.append("a Shorts channel")
        if mode == "shorts" and m["kind"] == "long":
            reasons.append("a long-form channel")
        if want_faceless and m["faceless"]["verdict"] == "has a host":
            reasons.append("has a host (not faceless)")
        r["filtered_out"] = [] if r.get("link") == "ref" else reasons   # the link's own channel is the reference, never filtered out
    grp = lambda r: {"ref": 0, "featured": 1}.get(r.get("link"), 2)
    rows.sort(key=lambda r: (grp(r), bool(r["filtered_out"]), -r["score"]))   # a link: its channel, its featured ones, the rest
    # vanished check: winning channels of the LAST run of this seed (5+ days ago) that this run did not see - still there? (<= 3 light reads)
    same = (lambda r: (r.get("ref") or {}).get("cid") == ref["cid"]) if ref else \
        (lambda r: not r.get("ref") and (r.get("seed") or "").strip().lower() == seed.strip().lower())
    prev = next((r for r in (_j(D("runs", x, "report.json")) for x in (sorted(os.listdir(D("runs")), reverse=True) if os.path.isdir(D("runs")) else []))
                 if r and same(r) and r.get("mode") == mode and now - (r.get("created") or now) >= 5 * DAY), None)
    if prev:
        floor_v = 10_000 if mode != "shorts" else 100_000
        miss = [r["id"] for r in prev.get("channels") or [] if r["id"] not in seen and r["id"] not in {g["cid"] for g in vanished}
                and ((r["m"].get("median_views") or 0) >= floor_v or (r["m"].get("best_views") or 0) >= 10 * floor_v)]
        if miss:
            got, asked = _probe_gone(miss, "shorts" if mode == "shorts" else "videos", cb, cap=3)
            vanished += got
            _log(f"  vanished check: {len(miss)} winning channel(s) of the {time.strftime('%Y-%m-%d', time.localtime(prev['created']))} run not seen now"
                 f" -> {asked} read, {len(got)} gone", cb)
    summ = niche_summary(rows, mode)
    if ref:
        n_feat = sum(1 for r in rows if r.get("link") == "featured")
        feat_s = f"then {n_feat} channel(s) it features" if n_feat else "it features no other channel on its page, so"
        summ["lines"][:0] = [f"Channels like {ref['name']}: your link first, {feat_s}, then the channels of a search of its niche words '{q}' "
                             f"({mode}; the words from {ref['niche']['source']}). The age filter is not applied to channels like a link "
                             "(the Age column shows each one's age)."]
        if ref.get("weak_why"):
            summ["lines"].insert(1, f"The niche words are a guess ({ref['weak_why']}) - type the niche in words in the search box for a better list.")
    nrpm = rpm_for((q + " " + (ref["seed_title"] or "")) if ref else (seed + " " + q))
    if nrpm["key"] == "general" and rows:             # the seed alone says nothing: the niche of most channels found
        ks = [r["m"]["rpm"]["key"] for r in rows]; top_k = max(set(ks), key=ks.count)
        nrpm = next(r["m"]["rpm"] for r in rows if r["m"]["rpm"]["key"] == top_k)
    summ["rpm"] = nrpm
    summ["lines"].append(f"Niche RPM estimate: {nrpm['label']} ${nrpm['low']}-{nrpm['high']} per 1000 long-form views (Shorts ${SHORTS_RPM[0]}-{SHORTS_RPM[1]}).")
    sh_mode = mode == "shorts" or (mode is None and rows and sum(1 for r in rows if r["m"]["kind"] == "shorts") > len(rows) / 2)
    cr = summ.get("ceiling_range")
    summ["checks"] = niche_checks([_chan_of_row(r, mode) for r in rows], "shorts" if sh_mode else "long",
                                  ceiling={"range": cr, "channel": (summ.get("ceiling_channel") or {}).get("name"),
                                           "url": (summ.get("ceiling_channel") or {}).get("url"),
                                           "basis": "Estimate: each channel's monthly views x the RPM range of its niche."} if cr else None,
                                  vanished=vanished, rpm_key=nrpm["key"], niche_words=set(_ctoks(q)))
    summ["lines"] += [x for x in _check_lines(summ["checks"]) if not x.startswith("Check - " + CHECK_LABEL["ceiling"])]   # the ceiling line is above
    rid = time.strftime("%Y%m%d-%H%M") + "-" + _slug(("like " + ref["name"]) if ref else seed, 30) + (f"-{mode}" if mode else "")
    rep = {"id": rid, "seed": seed, "query": q, "mode": mode, "filters": {"max_age": max_age, "min_ratio": min_ratio, "min_subs": min_subs,
           "max_subs": max_subs, "faceless": want_faceless, **({} if age_on or not max_age else {"age_applied": False})},
           "created": time.time(), "seconds": round(time.time() - t0),
           "youtube_calls": _CALLS[0] - c0, "title": f"Channels like {ref['name']}" if ref else None,
           "ref": {k: v for k, v in ref.items() if k != "related"} if ref else None,
           "summary": summ, "channels": rows, "rpm_note": "Revenue = estimated monthly views x the niche RPM range (creator share, $ per 1000 views) "
           "x a language / country factor. Public view counts only - an ESTIMATE, never the channel's real income."}
    _w(D("runs", rid, "report.json"), rep)
    open(D("runs", rid, "report.html"), "w", encoding="utf-8").write(report_html(rep))
    _log(f"[niche] {summ['verdict']}: " + " ".join(summ["lines"]), cb)
    _log(f"[niche] report: {D('runs', rid, 'report.html')}  ({rep['seconds']} s, {rep['youtube_calls']} YouTube requests)", cb)
    return rep


# ------------------------------------------------------------------ deep analysis -> Claude prompt
TITLE_STOP = set("the a an of and or in on at to for with is are was my your his her their this that it its from by as vs how why what when who".split())


def title_patterns(videos, top):
    """first words, n-grams that appear more in outliers than in the rest, numbers / questions / caps / length"""
    def toks(t):
        return [w for w in re.findall(r"[a-z0-9$%']+", (t or "").lower())]
    def grams(t):
        w = toks(t); g = set()
        for n in (2, 3):
            for i in range(len(w) - n + 1):
                if not all(x in TITLE_STOP for x in w[i:i + n]):
                    g.add(" ".join(w[i:i + n]))
        return g
    allc, topc = {}, {}
    for v in videos:
        for g in grams(v.get("title")):
            allc[g] = allc.get(g, 0) + 1
    for v in top:
        for g in grams(v.get("title")):
            topc[g] = topc.get(g, 0) + 1
    lift = sorted([(g, n, allc.get(g, n)) for g, n in topc.items() if n >= 2], key=lambda x: (-x[1], x[2]))[:12]
    first = {}
    for v in top:
        w = toks(v.get("title"))
        if w:
            first[w[0]] = first.get(w[0], 0) + 1
    def share(vs, rx):
        return round(sum(1 for v in vs if re.search(rx, v.get("title") or "")) / len(vs), 2) if vs else 0
    tmpl = []
    for v in top[:12]:
        t = v.get("title") or ""
        t = re.sub(r"\b(1[89]|20)\d\d\b", "[YEAR]", t)
        t = re.sub(r"\$?\d[\d,.]*\s*(k|m|million|billion|%)?(?=\W|$)", "[NUMBER]", t, flags=re.I)
        words = re.findall(r"[A-Za-z][a-z']+", t)
        title_case = words and sum(1 for w in words if w[0].isupper()) / len(words) > 0.6
        if not title_case:                            # sentence-case titles: capitalised words inside = names / places / things
            t = re.sub(r"\b([A-Z][a-z]+(?: [A-Z][a-z]+)*)\b",
                       lambda mm: mm.group(1) if mm.start() == 0 or mm.group(1).lower() in TITLE_STOP else "[NAME]", t)
        tmpl.append(t)
    return {"top_phrases": [{"phrase": g, "in_outliers": n, "in_all": a} for g, n, a in lift],
            "first_words": sorted(first.items(), key=lambda x: -x[1])[:6],
            "outliers": {"numbers": share(top, r"\d"), "question": share(top, r"\?"), "caps_word": share(top, r"\b[A-Z]{3,}\b"),
                         "avg_words": round(statistics.mean([len(toks(v.get('title'))) for v in top]), 1) if top else 0},
            "all": {"numbers": share(videos, r"\d"), "question": share(videos, r"\?"), "caps_word": share(videos, r"\b[A-Z]{3,}\b"),
                    "avg_words": round(statistics.mean([len(toks(v.get('title'))) for v in videos]), 1) if videos else 0},
            "templates": tmpl}


def _formats(long_):
    b = {"under 8 min": [], "8-15 min": [], "15-30 min": [], "30-60 min": [], "60+ min": []}
    for v in long_:
        d = (v.get("dur") or 0) / 60
        k = "under 8 min" if d < 8 else "8-15 min" if d < 15 else "15-30 min" if d < 30 else "30-60 min" if d < 60 else "60+ min"
        b[k].append(v["views"])
    return [{"length": k, "videos": len(x), "median_views": int(_median(x))} for k, x in b.items() if x]


def _rhythm(long_, now):
    ts = sorted([v["ts"] for v in long_ if v.get("ts")], reverse=True)
    gaps = [round((a - b) / DAY, 1) for a, b in zip(ts, ts[1:]) if a - b > 0]
    weeks = {}
    for t in ts:
        w = int((now - t) // (7 * DAY))
        if w < 26:
            weeks[w] = weeks.get(w, 0) + 1
    return {"median_gap_days": _median(gaps[:30]) if gaps else None, "uploads_by_week_last_26": [weeks.get(i, 0) for i in range(26)][::-1]}


def thumbs_sheet(c, ids, out):
    """the best videos' thumbnails in one sheet (Claude LOOKS at it: faces? text? style?) - 1 s apart, inside the YouTube lock"""
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return None
    ims = []
    with _lock():
        for vid in ids[:12]:
            try:
                time.sleep(1.0)
                _keylog()                              # (bug mxcc6o42, round 4: a look before each picture)
                with _route("a thumbnail") as alt_:    # (around a resting first proxy lane - issue #14)
                    tu = f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"
                    tls, tkw = _lane_kw(tu) if alt_ is not None else (None, {})
                    r = (tls or _session()).get(tu, timeout=20, **tkw)
                if r.ok:
                    import io
                    ims.append(Image.open(io.BytesIO(r.content)).convert("RGB").resize((320, 180)))
            except Exception:
                pass
    if not ims:
        return None
    cols = 4; rows = (len(ims) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 320, rows * 180), (10, 10, 14))
    for i, im in enumerate(ims):
        sheet.paste(im, ((i % cols) * 320, (i // cols) * 180))
        ImageDraw.Draw(sheet).text(((i % cols) * 320 + 6, (i // cols) * 180 + 4), f"#{i + 1}", fill=(255, 210, 63))
    os.makedirs(os.path.dirname(out), exist_ok=True); sheet.save(out, quality=85)
    return out


VERDICT_LAYOUT = """Answer in this exact markdown layout (short, concrete, numbers from the data; no hype):
# <channel name> - <one-line verdict: ENTER / ENTER WITH A TWIST / AVOID>
**Niche:** <niche / sub-niche> · **Audience:** <who watches, age, country> · **Faceless:** <yes / no / partly - from the thumbnails sheet + titles>
## Why it works
<3-5 bullets: the outliers, what they share (topic, title pattern, length, thumbnail), proof that small/new channels can win here>
## The format
<length, structure, voice, visuals, thumbnail style, title formula with [BLANKS] - what a viewer gets from every video>
## Numbers (estimates)
<median views, views/sub, hit rate, cadence, monthly views + revenue range with the RPM used, YPP status - say which are estimates>
## Saturation + competition
<how crowded; who else does it; is the window open; what would make a new channel stand out>
## Red flags
<anything from the playbook's red flags list, or "none found">
## How to compete (a plan for a new channel)
<5-8 numbered steps: the angle / niche bend, the first 5 video topics (real, checkable subjects), length, cadence, the edge over this channel>
## Next in the studio
<which outlier video to catalogue in the Script Reaper and which to clone in the Video Reaper, with the links>"""


def analyze(ref, fresh=False, cb=None, make_request=True):
    c = fetch_channel(ref, fresh=fresh, deep=True, cb=cb)
    now = time.time()
    m = metrics(c, now)
    long_ = [v for v in c["videos"] if v.get("views") is not None and ((v.get("dur") or 0) >= 61 or v.get("dur") is None)]
    shorts = [s for s in c.get("shorts") or [] if s.get("views") is not None]
    rank = lambda xs: [v for i, v in enumerate(sorted([v for v in xs if v.get("x")], key=lambda v: -v["x"])) if v["x"] >= 1.5 or i < 5]
    top, top_s = rank(long_)[:15], rank(shorts)[:10]   # the outliers (>= 1.5x the median), at least the 5 best
    by_views = sorted(long_, key=lambda v: -v["views"])[:10]
    out = D("analyses", c["id"]); os.makedirs(out, exist_ok=True)
    sheet_ids = [v["id"] for v in (top[:8] + [x for x in long_[:6] if x not in top[:8]])][:12] if long_ else [s["id"] for s in top_s[:12]]
    old = _j(os.path.join(out, "data.json"), {}) or {}
    tj = os.path.join(out, "thumbs.jpg")
    sheet = tj if (os.path.exists(tj) and old.get("thumbs_order") == sheet_ids and time.time() - os.path.getmtime(tj) < CH_TTL)         else thumbs_sheet(c, sheet_ids, tj)             # same videos, recent sheet: no new thumbnail requests
    data = {"channel": {k: c.get(k) for k in ("id", "name", "handle", "url", "country", "joined_text", "subs", "total_views", "video_count",
                                              "description", "keywords")},
            "metrics": {k: v for k, v in m.items() if k not in ("spark", "outliers", "short_outliers")},
            "top_outliers": [{"title": v["title"], "views": v["views"], "x": v["x"], "minutes": round((v.get("dur") or 0) / 60, 1),
                              "days_ago": round((now - v["ts"]) / DAY) if v.get("ts") else None, "url": f"https://youtu.be/{v['id']}"} for v in top],
            "most_viewed": [{"title": v["title"], "views": v["views"], "x": v.get("x"), "url": f"https://youtu.be/{v['id']}"} for v in by_views],
            "latest": [{"title": v["title"], "views": v["views"], "x": v.get("x"), "days_ago": round((now - v["ts"]) / DAY) if v.get("ts") else None}
                       for v in long_[:15]],
            "short_outliers": [{"title": s["title"], "views": s["views"], "x": s["x"], "url": f"https://youtube.com/shorts/{s['id']}"} for s in top_s],
            "titles": title_patterns(long_[:150] or shorts, [v for v in (top or top_s) if v["x"] >= 2] or (top or top_s)[:5]), "formats": _formats(long_), "rhythm": _rhythm(long_, now),
            "thumbs_sheet": sheet, "thumbs_order": sheet_ids, "created": now}
    ck, sh = m.get("checks") or {}, m["kind"] == "shorts"      # the study's niche checks on this channel (research/wizofyt/LESSONS.md build 5)
    outs = sorted([v for v in (shorts if sh else long_) if (v.get("x") or 0) >= 2], key=lambda v: -v["x"])[:30]
    chan = {"cid": c["id"], "name": c.get("name"), "url": c["url"], "subs": m["subs"], "med": m["median_short_views"] if sh else m["median_views"],
            "best": m["best_views"], "n": m["n_shorts"] if sh else m["n_long"], "last_up": m["last_upload_days"], "one_hit": ck.get("one_hit"),
            "left_hit": ck.get("left_hit"), "stopped": ck.get("stopped"), "lmed": m.get("median_minutes"), "long30": ck.get("long30"),
            "outliers": [{"id": v["id"], "title": v.get("title"), "views": v["views"], "x": v["x"], "dur": v.get("dur")} for v in outs],
            "dedicated": True, "seed": True}
    data["checks"] = niche_checks([chan], "shorts" if sh else "long", ceiling={"range": m["revenue"], "who": "This channel", "channel": c.get("name"),
                                  "url": c["url"], "basis": "Estimate: its monthly views x the niche RPM range."}, rpm_key=m["rpm"]["key"], scope="channel",
                                  niche_words=niche_of([v.get("title") or "" for v in (shorts if sh else long_)[:60]])["core"],
                                  base_titles=[v.get("title") for v in (shorts if sh else long_)[:150]])
    _w(os.path.join(out, "data.json"), data)
    p = build_prompt(c["id"], "analyze")
    rid = _new_request("analyze", c["id"], c.get("name")) if make_request else None
    for x in data["checks"]:
        if x["status"] in ("flag", "gap"):
            _log(f"  check {x['status'].upper():4s} {x['label']}: {x['reading']}", cb)
    _log(f"[analyze] {c.get('name')}: data {os.path.join(out, 'data.json')}\n  prompt {p}" + (
         f"\n  request {rid} - Claude writes the verdict (\"process my niche requests\"), then: python -m studio.nichefinder save {rid} <answer.md>"
         if rid else ""), cb)
    return {"id": c["id"], "rid": rid, "prompt": p, "data": data}


def _comment_wants(cid, n=10):
    """the comment miner's top wants of a channel (Claude's ranked answer, else the Python draft) as prompt lines - never raw comments"""
    try:
        reqs = _comments_mod().top_requests(cid, n)
    except Exception:
        return ""
    if not reqs:
        return ""
    draft = any(r.get("draft") for r in reqs)
    return ("\nVIEWERS ASK FOR (the comment miner, ranked by DISTINCT commenters" + (", Python draft - rough" if draft else "") +
            "; 'discussed' = viewers reacted to that segment, not a request): turn the strongest into ideas when they fit the outliers' format\n" +
            "\n".join(f"- {r['idea_title']} ({r['commenters']} {'person' if r['commenters'] == 1 else 'people'}"
                      + (f", {r['signal']}" if r.get("signal") else "") + ")" for r in reqs) + "\n")


def build_prompt(cid, kind="analyze", angle=None, from_comments=False):
    out = D("analyses", cid)
    data = _j(os.path.join(out, "data.json"))
    if not data:
        raise SystemExit(f"no analysis data for {cid} - run analyze first")
    head = ("You are a YouTube niche analyst for a faceless-channel studio. Use the PLAYBOOK for every judgement. All data comes from public "
            "YouTube pages; money numbers are estimates - say so. Be honest: if the channel or niche is weak, say AVOID.\n\n" + PLAYBOOK + "\n")
    sheet = data.get("thumbs_sheet")
    look = (f"\nLOOK at the thumbnails sheet first: {sheet} (#1.. = these videos in order: {', '.join(data.get('thumbs_order') or [])}). "
            "Faces? the same person every time? text on them? colours? one repeated layout?\n") if sheet else ""
    if kind == "analyze":
        body = f"TASK: deep analysis of this channel and whether a new member channel should enter its niche.{look}" + \
               ("\nThe 'checks' block = the niche checks from the study (status flag = a red flag, gap = an opening, info = context): repeat every "
                "flag under Red flags and use every gap in How to compete (one outlier is not a niche; a niche needs dozens of topics and a "
                "$10K+/month ceiling).\n" if data.get("checks") else "") + "\nDATA:\n" + \
               json.dumps(data, ensure_ascii=False, indent=1) + "\n\n" + VERDICT_LAYOUT
        p = os.path.join(out, "prompt.md")
    else:
        body = (f"TASK: video ideas for a NEW channel competing with this one{(' - focus: ' + angle) if angle else ''}. Study the outlier titles "
                f"(what topic, promise and pattern made each one beat the median) and the title templates.{look}\n"
                "Give 15 ideas: real, checkable subjects (never invented events), title-ready, each tied to the outlier it bends "
                "(same proven hook, a new subject - NICHE BEND), different from each other and from the channel's existing titles.\n"
                + (_comment_wants(cid) if from_comments else "") +
                "Answer with ONE ```json block: {\"ideas\": [{\"title\": \"...\", \"from\": \"the outlier title it bends\", \"why\": \"one line\", "
                "\"format\": \"long|short\"}]}\n\nDATA:\n" + json.dumps({k: data[k] for k in ("channel", "top_outliers", "most_viewed", "short_outliers", "titles")},
                                                                       ensure_ascii=False, indent=1))
        p = os.path.join(out, "ideas.prompt.md")
    open(p, "w", encoding="utf-8").write(head + body)
    return p


# ------------------------------------------------------------------ Claude queue (page buttons -> requests -> Claude writes)
def _new_request(kind, cid, name, extra=None):
    rid = time.strftime("%m%d%H%M%S") + "-" + kind + "-" + cid[-6:]
    for r in requests("waiting"):                     # one waiting request per channel + kind
        if r["cid"] == cid and r["kind"] == kind:
            return r["id"]
    _w(D("requests", rid + ".json"), {"id": rid, "kind": kind, "cid": cid, "name": name, "status": "waiting", "created": time.time(),
                                     "detail": "Waiting - say \"process my niche requests\" in Claude", **(extra or {})})
    return rid


def requests(status=None):
    out = []
    if os.path.isdir(D("requests")):
        for f in sorted(os.listdir(D("requests"))):
            if f.endswith(".json"):
                r = _j(D("requests", f))
                if r and (status is None or r.get("status") == status):
                    out.append(r)
    return out


def set_status(rid, status, detail=""):
    p = D("requests", rid + ".json"); r = _j(p)
    if r:
        r.update(status=status, detail=detail, updated=time.time()); _w(p, r)


def _comments_mod():
    from studio import nichecomments
    return nichecomments


def save(rid_or_cid, answer_path):
    r = _j(D("requests", os.path.basename(rid_or_cid) + ".json"))
    if r and r.get("kind") == "comments":             # what viewers ask for: its own layout + save (never the channel's verdict file)
        res = _comments_mod().save(r["id"], answer_path)
        return f"{len(res.get('ideas') or [])} comment ideas saved"
    text = open(answer_path, encoding="utf-8").read()
    cid = r["cid"] if r else rid_or_cid
    kind = r["kind"] if r else ("ideas" if re.search(r'"ideas"\s*:', text) else "analyze")
    out = D("analyses", cid)
    if kind == "ideas":
        mm = re.search(r"```json\s*(\{.*\})\s*```", text, re.S) or re.search(r"(\{.*\})", text, re.S)
        got = (json.loads(mm.group(1)) if mm else {}).get("ideas") or []
        if not got:
            raise SystemExit("no ideas in the answer (a ```json block with {\"ideas\": [...]})")
        ideas = _j(os.path.join(out, "ideas.json"), {}) or {}
        ideas["claude_ideas"] = got + (ideas.get("claude_ideas") or []); ideas["claude_at"] = time.time()
        _w(os.path.join(out, "ideas.json"), ideas)
        msg = f"{len(got)} ideas saved"
    else:
        if not re.search(r"^#\s+.+", text, re.M):
            raise SystemExit("the verdict needs the layout from the prompt (starts with '# <channel> - <verdict>')")
        open(os.path.join(out, "verdict.md"), "w", encoding="utf-8").write(text.strip() + "\n")
        msg = "verdict saved: " + re.search(r"^#\s+(.+)$", text, re.M).group(1)[:90]
    if r:
        set_status(r["id"], "done", msg)
    print(msg, "->", out)
    return msg


def auto_ok():
    try:
        from studio import scripter
        return scripter.auto_ok()
    except Exception:
        return False


def auto(rid):
    """one request with headless Claude Sonnet (needs a logged-in `claude`), like studio.scripter auto - through studio.headless: the
    SAME binary auto_ok() checked (claude.exe or npm's claude.cmd - a bare "claude" finds only an .exe on Windows), a temp folder,
    the member's login (never a paid key), and a timeout stops its whole process tree"""
    r = _j(D("requests", rid + ".json"))
    if not r:
        raise SystemExit(f"no niche request {rid}")
    if r.get("kind") == "comments":                   # its own prompt + save (studio.nichecomments marks running / done / error)
        return _comments_mod().auto(rid)
    set_status(rid, "running", "Claude is analysing")
    try:
        p = build_prompt(r["cid"], r["kind"], r.get("angle"), r.get("from_comments"))
        prompt = open(p, encoding="utf-8").read()
        if r["kind"] == "analyze" and "LOOK at the thumbnails sheet" in prompt:
            prompt = prompt.replace("LOOK at the thumbnails sheet first", "(no image access here: judge faces from the titles) The thumbnails sheet")
        from studio import headless                      # raises with claude's own words when it fails / says nothing
        out = headless.run(prompt, tools="", timeout=900, system="You are a sharp, honest YouTube niche analyst. Follow the task layout exactly.")
        ans = D("requests", rid + ".answer.md"); open(ans, "w", encoding="utf-8").write(out)
        return save(rid, ans)
    except BaseException as e:                        # SystemExit (no data, a refused answer) too: marked error, never left "running"
        set_status(rid, "error", (str(e) or e.__class__.__name__)[:300]); raise


# ------------------------------------------------------------------ ideas + hand-offs (Script Reaper, Video Reaper)
def _handoff_niche(cid, c=None, data=None, kind=None):
    """the niche words a hand-off carries - the Script Reaper catalogue's niche= (Send to the Script Reaper, the printed hand-off of
    ideas) and the Video Reaper style's niche (Clone this style, and the Video Reaper's whole-channel pick of a link on its own:
    studio.reapchannel pick) - never the RPM bucket: rpm_for's label is a money estimate ("empire" put a channel of rap wealth
    explainers under "Geopolitics / military / geography", bug mwts6vsx) and stays in the verdict lines and the report table.
    In this order:
    1. the newest of the last 40 Niche Finder runs (the bound of nichestudy._nf_runs) whose report lists this channel: its search
       words; a "Channels like" run = the niche words of its link, never the link. A link run that flagged its own words as a guess
       is skipped for every channel it lists (_similar_ref's weak_why "the channel's titles share no words" - two of its keywords,
       three words of its titles, or a whole title / its name stood in - or "the words are mostly the channel's own name"). The page
       and the console pass no run id with Get ideas / Clone this style / Send to the Script Reaper, so that run stands in for the
       run the member came from: a link pasted on its own takes the words of a recent run that listed the channel, and a member
       who reopens an older report gets the words of a newer run that lists it too
    2. else the words the channel's own titles keep repeating (niche_of: its titles of the format the caller studies - kind, else
       its main format - + its keywords / description - the channel read, its cache or the analysis data, no YouTube request);
       titles that share no word give none unless its keywords do
    3. else "" (the Script Reaper drops an empty niche - its prompt says "-" -, a Video Reaper style keeps its name)
    The words are safe in the printed niche="..." (no straight or curly double quote, backtick, $ or backslash), at most 80
    characters cut at a word, and never name a runs/ folder (the Script Reaper reads niche=<run id> as a shorts length source).
    A hint: a broken report or cache is skipped, never a failed hand-off"""
    def clean(s):                                     # one line, safe inside the printed niche="..." (bash / PowerShell), <= 80 at a word
        q = " ".join(re.sub(r'["`$\\“”„]', " ", str(s or "")).split())   # (PowerShell also ends "..." at a curly quote)
        return q if len(q) <= 80 else q[:81].rsplit(" ", 1)[0][:80]
    root = D("runs")
    guess = ("the channel's titles share no words", "the words are mostly the channel's own name")   # a link run's weak_why = a guess
    try:
        for rid in (sorted(os.listdir(root), reverse=True)[:40] if os.path.isdir(root) else []):   # the newest 40 (as nichestudy._nf_runs)
            r = _j(os.path.join(root, rid, "report.json"))
            chs = r.get("channels") if isinstance(r, dict) else None
            if isinstance(chs, list) and any(isinstance(x, dict) and x.get("id") == cid for x in chs):
                ref = r.get("ref") if isinstance(r.get("ref"), dict) else {}
                rn = ref.get("niche") if isinstance(ref.get("niche"), dict) else {}
                if ref.get("weak_why") in guess or rn.get("weak_why") in guess:   # (random title words / its title or name: the next run)
                    continue
                q = clean(r.get("query") or ("" if r.get("ref") else r.get("seed")))   # a link run: its niche words, never the link
                if re.search(r"[^\W_]", q) and not os.path.isdir(os.path.join(root, q)):   # (no words / a runs/ folder name: the next run)
                    return q
    except Exception:                                 # (an unreadable runs folder: the channel's own words)
        pass
    try:
        data = data if isinstance(data, dict) else {}
        c = c if isinstance(c, dict) else _j(os.path.join(CACHE, "channels", cid + ".json"))
        c = c if isinstance(c, dict) else {}
        ch = dict(data.get("channel") or {}, **{k: c[k] for k in ("name", "keywords", "description") if c.get(k)})
        sh = (kind or (data.get("metrics") or {}).get("kind")) == "shorts"
        long_ = [v.get("title") or "" for v in c.get("videos") or [] if v.get("views") is not None and ((v.get("dur") or 0) >= 61 or v.get("dur") is None)]
        shorts = [s.get("title") or "" for s in c.get("shorts") or [] if s.get("views") is not None]
        titles = [t for t in ((shorts if sh else long_) or long_ or shorts) if t][:60]
        if not titles:                                # the channel read / its cache has no titles: the analysis data's outlier / latest titles
            keys = (("short_outliers",) if sh else ()) + ("top_outliers", "most_viewed", "latest", "short_outliers")
            titles = [t for t in dict.fromkeys(o.get("title") or "" for k in keys for o in data.get(k) or [] if isinstance(o, dict)) if t][:60]
        kw = str(ch.get("keywords") or "")
        nr = niche_of(titles, None, None, kw, str(ch.get("name") or ""), desc=str(ch.get("description") or ""))
        weak = nr.get("weak_why") == "the channel's titles share no words" and not set(nr.get("core") or []) <= set(_ctoks(kw))
        q = "" if weak else nr.get("query")           # titles that share no word: never three random words (its keywords may say it)
    except Exception:                                 # a hint: never a failed hand-off
        q = ""
    return clean(q)


def ideas(ref, to_scripts=False, angle=None, cb=None, fresh=False, from_comments=False):
    c = fetch_channel(ref, fresh=fresh, deep=True, cb=cb)
    if fresh or not os.path.exists(D("analyses", c["id"], "data.json")):
        analyze(c["id"], cb=cb, make_request=False)      # ideas only need the data, not a verdict request
    data = _j(D("analyses", c["id"], "data.json"))
    m = data["metrics"]
    seeds = [{"title": o["title"], "x": o["x"], "views": o["views"], "url": o["url"]} for o in data["top_outliers"][:12]] or \
            [{"title": o["title"], "x": o["x"], "views": o["views"], "url": o["url"]} for o in data["short_outliers"][:12]]
    niche = _handoff_niche(c["id"], c, data, m.get("kind"))   # the run's / the channel's own niche words - never m["rpm"]["label"] (a money estimate)
    old = _j(D("analyses", c["id"], "ideas.json"), {}) or {}
    res = {"channel": c.get("name"), "cid": c["id"], "niche": niche, "outliers": seeds, "templates": data["titles"]["templates"],
           "top_phrases": data["titles"]["top_phrases"], "claude_ideas": old.get("claude_ideas", []), "created": time.time()}
    best = seeds[0]["url"] if seeds else None
    nq = f' niche="{niche}"' if niche else ""         # no niche words: no niche= (the Script Reaper's prompt then says "-")
    res["handoff"] = {"script_reaper": f'python -m studio.scripter new catalog url={best}{nq} channel=5' if best else None,
                      "video_reaper": f'python -m studio.nichefinder clone {c["url"]}'}
    p = build_prompt(c["id"], "ideas", angle, from_comments=from_comments)
    extra = dict({"angle": angle} if angle else {}, **({"from_comments": True} if from_comments else {}))
    res["rid"] = _new_request("ideas", c["id"], c.get("name"), extra or None)
    if to_scripts and best:
        res["script_request"] = to_script_reaper(c["id"])
    _w(D("analyses", c["id"], "ideas.json"), res)
    _log(f"[ideas] {c.get('name')}: {len(seeds)} outlier titles -> {D('analyses', c['id'], 'ideas.json')}\n  ideas prompt {p} (request {res['rid']})\n"
         f"  Script Reaper: {res['handoff']['script_reaper']}\n  Video Reaper: {res['handoff']['video_reaper']}", cb)
    return res


def _comment_notes(cid):
    """the comment miner's hand-off for the Script Reaper (LESSONS build 1): the AUDIENCE SAYS block (paraphrased clusters, never raw
    comments) + the facts viewers say were wrong as SOURCES TO CHECK. "" when the channel's comments were never mined."""
    try:
        NC = _comments_mod()
        aud = NC.audience_block(cid)
        corr = NC.corrections(cid)
    except Exception:
        return ""
    out = ("\n\n" + aud) if aud else ""
    if corr:
        out += ("\nSOURCES TO CHECK (viewers of this channel say these were wrong - check each before the script repeats it): " +
                "; ".join(f"{c['claim']} ({c['commenters']} {'person' if c['commenters'] == 1 else 'people'})" for c in corr[:8]))
    return out


def to_script_reaper(cid, video_url=None, topics=None):
    """a Script Reaper catalogue request on the channel's best outlier (+ 5 of its outliers), with the niche-finder ideas as notes
    (+ what viewers say in the mined comments: the AUDIENCE SAYS block and the corrections as SOURCES TO CHECK)"""
    from studio import scripter as SC
    data = _j(D("analyses", cid, "data.json")) or {}
    url = video_url or ((data.get("top_outliers") or data.get("short_outliers") or [{}])[0]).get("url")
    if not url:
        raise SystemExit("no outlier video to catalogue")
    ideas_ = topics or [i.get("title") for i in (_j(D("analyses", cid, "ideas.json"), {}) or {}).get("claude_ideas", [])[:10]]
    name = data.get("channel", {}).get("name") or ((_j(D("analyses", cid, "comments.json"), {}) or {}).get("channel")) or "the channel"
    notes = ("From the Niche Finder: this video is a top outlier of " + name + (". Ideas to keep in mind: " + "; ".join(ideas_) if ideas_ else ""))[:1400]
    notes = (notes + _comment_notes(cid))[:4000]
    r = SC.new("catalog", url=url, niche=_handoff_niche(cid, data=data), notes=notes, channel="5")   # the run's / the channel's niche words, never the RPM label
    print("Script Reaper request", r["id"], "- say: process my script requests")
    return r["id"]


def clone(ref, name=None, cb=None):
    """Video Reaper request from the channel's best outlier video: downloads it (720p, under the YouTube lock) -> "reap my style" """
    from studio import user_styles as U
    c = fetch_channel(ref, cb=cb)
    m = metrics(c)
    pool = m["outliers"] or [{"id": v["id"], "title": v["title"]} for v in c.get("videos", [])[:1]]
    short = m["kind"] == "shorts" or not pool
    if short:
        pool = m["short_outliers"] or [{"id": s["id"], "title": s["title"]} for s in c.get("shorts", [])[:1]]
    if not pool:
        raise SystemExit("this channel has no video to learn from")
    v = pool[0]
    nm = (name or f"{c.get('name') or 'Channel'} style")[:40]
    url = f"https://www.youtube.com/watch?v={v['id']}"
    r = U.new_request(nm, _handoff_niche(c["id"], c, kind=m["kind"]), f"From the Niche Finder: best outlier of {c.get('name')} ({v.get('title')}). Reference link: {url}", [])
    if short:
        r["format"] = "short"
    r.update(status="downloading", stage="download", detail="Downloading the reference video", url=url); U.write(r)
    try:
        _ssl()
        import yt_dlp
        o = {"quiet": True, "no_warnings": True, "noprogress": True, "outtmpl": U.path(r["id"], "ref", "ref.%(ext)s"), "merge_output_format": "mp4",
             "format": "bv*[height<=720][vcodec^=avc1]+ba/b[height<=720]/bv*[height<=1080]+ba/b", "socket_timeout": 60,
             "js_runtimes": {"node": {}}, "remote_components": ["ejs:github"]}
        from studio import netproxy, ytlock
        with ytlock.downloading(f"the reference download for \"{nm}\" (Clone this style)"), _lock(what="a reference download (Clone this style)"), \
                _route("a reference download (Clone this style)"):
            ck = _cookiefile()                         # this thread's copy of cookies.txt, asked on the route's lane: none on one with
            if ck:                                     # its own login (apply hands yt-dlp that login - security report 1, M-04)
                o["cookiefile"] = ck
            netproxy.apply(o)                          # the member's download proxy (optional) - around a resting first lane (#14)
            _wait()                                    # (the Autopilot tracker never reads YouTube during this download, nor right after it)
            with yt_dlp.YoutubeDL(o) as y:
                y.download([url])
        got = [f for f in os.listdir(U.path(r["id"], "ref")) if f.startswith("ref.")]
        r.update(files=["ref/" + f for f in got], status="waiting", stage="waiting", detail="Waiting for Claude - say: reap my style")
    except Exception as e:
        r.update(status="error", stage="download", detail="Download failed: " + str(e)[:160])
    U.write(r)
    _log(f"[clone] Video Reaper request {r['id']} ({r['status']}) from {v.get('title')} - say: reap my style", cb)
    return r


# ------------------------------------------------------------------ HTML report (console users open it in a browser)
CSS = """:root{--bg:#07080c;--panel:#10131b;--panel2:#161a25;--line:#252b3a;--tx:#f2f4f9;--mut:#8f99ad;--acc:#ffd23f;--pink:#ff4f9a;--cyan:#3ad7ff;--lime:#b6ff3a;--ok:#2ee59d;--err:#ff6b6b}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:15px/1.55 "Segoe UI",system-ui,sans-serif}a{color:var(--cyan)}
main{max-width:1240px;margin:0 auto;padding:26px 28px 80px}h1{margin:0 0 4px}h1 span{color:var(--acc)}.muted{color:var(--mut)}.small{font-size:13px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:18px;margin:14px 0}
table{width:100%;border-collapse:collapse;font-size:13px}th,td{padding:7px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
th{cursor:pointer;color:var(--mut);font-weight:700;white-space:nowrap}th:hover{color:var(--acc)}tr.off{opacity:.45}
.v{display:inline-block;padding:3px 10px;border-radius:999px;font-weight:800;font-size:12px;background:var(--acc);color:#1b1400}
.sc{font-weight:800;color:var(--acc)}.flag{color:var(--err)}.ok{color:var(--ok)}.gapc{color:var(--cyan)}svg{vertical-align:middle}"""


def spark_svg(vals, w=120, h=28):
    vals = [v for v in vals if v is not None]
    if len(vals) < 2:
        return ""
    lv = [math.sqrt(v) for v in vals]; mx = max(lv) or 1; med = math.sqrt(_median(vals))
    pts = " ".join(f"{i * w / (len(lv) - 1):.1f},{h - 2 - (v / mx) * (h - 4):.1f}" for i, v in enumerate(lv))
    my = h - 2 - (med / mx) * (h - 4)
    return (f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}"><line x1="0" x2="{w}" y1="{my:.1f}" y2="{my:.1f}" stroke="#8f99ad" '
            f'stroke-dasharray="2 3" stroke-width="1"/><polyline fill="none" stroke="#ffd23f" stroke-width="1.6" points="{pts}"/></svg>')


def report_html(rep):
    from html import escape as e
    s = rep["summary"]
    tag = {"ok": ("ok", "ok"), "info": ("info", "muted"), "flag": ("red flag", "flag"), "gap": ("opening", "gapc")}
    checks = ("<table class='small'><tbody>" + "".join(
        f'<tr><td><b>{e(c["label"])}</b></td><td class="{tag.get(c["status"], ("", "muted"))[1]}" style="white-space:nowrap;font-weight:800">'
        f'{tag.get(c["status"], (c["status"], ""))[0]}</td><td>{e(c["reading"])}<div class="muted">{e(c["why"])}</div></td></tr>'
        for c in s["checks"]) + "</tbody></table>") if s.get("checks") else ""
    rows = []
    for r in rep["channels"]:
        m = r["m"]
        ratio = m["views_per_sub"] if m["kind"] != "shorts" else m["short_views_per_sub"]
        med = m["median_views"] if m["kind"] != "shorts" else m["median_short_views"]
        top = (m["outliers"] or m["short_outliers"] or [{}])[0]
        rows.append(f'<tr class="{"off" if r["filtered_out"] else ""}"><td class="sc" data-v="{r["score"]}">{r["score"]}</td>'
                    f'<td><a href="{e(r["url"])}" target="_blank">{e(r["name"] or "?")}</a><div class="small muted">{e(m["kind"])} · {e(m["faceless"]["verdict"])}'
                    f'{" · " + e(m["country"]) if m["country"] else ""}{" · <b>your link</b>" if r.get("link") == "ref" else " · featured by your link" if r.get("link") == "featured" else ""}</div>{"<div class=small flag>" + e(", ".join(r["filtered_out"])) + "</div>" if r["filtered_out"] else ""}</td>'
                    f'<td data-v="{m["subs"] or 0}">{fmt(m["subs"])}</td><td data-v="{m["age_months"] or 999}">{m["age_months"] if m["age_months"] is not None else "?"} mo</td>'
                    f'<td data-v="{m["video_count"] or 0}">{m["video_count"] or "?"}</td><td data-v="{med}">{fmt(med)}</td><td data-v="{ratio or 0}">{ratio if ratio is not None else "?"}</td>'
                    f'<td data-v="{m["best_x"]}">{m["best_x"]}x</td><td data-v="{m["hit_rate"]}">{int(m["hit_rate"] * 100)}%</td><td data-v="{m["per_week"]}">{m["per_week"]}/wk</td>'
                    f'<td data-v="{m["monthly_views"][1]}">{fmt(m["monthly_views"][0])}-{fmt(m["monthly_views"][1])}</td>'
                    f'<td data-v="{m["revenue"][1]}">{money(m["revenue"][0])}-{money(m["revenue"][1])}<div class="small muted">{e(m["rpm"]["label"])} ${m["rpm"]["low"]}-{m["rpm"]["high"]}</div></td>'
                    f'<td>{spark_svg(m["spark"])}<div class="small muted">{e((top.get("title") or "")[:60])}{" (" + str(top.get("x")) + "x)" if top.get("x") else ""}</div></td></tr>')
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Niche Finder report</title><style>{CSS}</style></head><body><main>
<h1>Niche Finder · <span>{e(rep.get("title") or rep["seed"])}</span></h1><p class="muted small">search "{e(rep["query"])}" · {e(rep["mode"] or "long + shorts")} · {time.strftime("%Y-%m-%d %H:%M", time.localtime(rep["created"]))}</p>
<div class="panel"><span class="v">{e(s["verdict"])}</span><p>{"<br>".join(e(x) for x in s["lines"] if not (s.get("checks") and x.startswith("Check - ")))}</p>{checks}<p class="small muted">{e(rep["rpm_note"])}</p></div>
<div class="panel" style="overflow-x:auto"><table id="t"><thead><tr><th>Score</th><th>Channel</th><th>Subs</th><th>Age</th><th>Videos</th><th>Median views</th><th>Views/sub</th>
<th>Best outlier</th><th>Hit rate</th><th>Cadence</th><th>Monthly views (est.)</th><th>Revenue / month (est.)</th><th>Last 30 uploads · top outlier</th></tr></thead>
<tbody>{"".join(rows)}</tbody></table></div>
<p class="small muted">Click a column to sort. Greyed rows fail your filters. Deep look: <code>python -m studio.nichefinder analyze &lt;channel url&gt;</code></p></main>
<script>document.querySelectorAll("#t th").forEach((th,i)=>th.onclick=()=>{{const tb=document.querySelector("#t tbody"),rs=[...tb.rows],d=th.dataset.d=th.dataset.d==="1"?"0":"1";
rs.sort((a,b)=>{{const x=a.cells[i].dataset.v,y=b.cells[i].dataset.v;const r=(x!==undefined&&y!==undefined)?(+x-+y):a.cells[i].innerText.localeCompare(b.cells[i].innerText);return d==="1"?-r:r}});rs.forEach(r=>tb.appendChild(r))}})</script>
</body></html>"""


def runs(n=30):
    out = []
    if os.path.isdir(D("runs")):
        for rid in sorted(os.listdir(D("runs")), reverse=True)[:n]:
            r = _j(D("runs", rid, "report.json"))
            if r:
                out.append({"id": rid, "seed": r["seed"], "mode": r["mode"], "created": r["created"], "verdict": r["summary"]["verdict"],
                            "n": len(r["channels"]), "title": r.get("title")})
    return out


def analyses():
    out = []
    if os.path.isdir(D("analyses")):
        for cid in os.listdir(D("analyses")):
            d = _j(D("analyses", cid, "data.json"))
            if d:
                v = os.path.join(D("analyses", cid), "verdict.md")
                head = re.search(r"^#\s+(.+)$", open(v, encoding="utf-8").read(), re.M) if os.path.exists(v) else None
                out.append({"id": cid, "name": d["channel"].get("name"), "created": d.get("created"), "verdict": head.group(1) if head else None})
    return sorted(out, key=lambda x: -(x.get("created") or 0))


# ------------------------------------------------------------------ SATURATION CHECK: one link -> is it saturated? (Rona's rules first)
SAT_TTL = SEARCH_TTL                                  # a check is reused for 1 day (its searches are cached that long too)
SAT_STOP = set("""you your we our they them their i me my he she him her it its it's be been being has have had not no yes if so than then into
out up down over after before about again still only even ago while where which these those this that there here very too also
every all most best top new video videos short shorts youtube part full official really actually just one first last day days
year years time times people thing things much many more will can could would should does did do don't can't won't didn't isn't
make made get got go going like know need want way ways big real why how what when who fyp viral trending subscribe foryou
foryoupage explore reels tiktok edit edits shortsfeed shortvideo youtubeshorts min mins two three four five six seven eight nine ten
twelve twenty fifty hundred thousand million billion whole nothing everything something anything everyone nobody someone inside behind
under beyond without through against between""".split())
FAMILIES = [   # (name, regex on the lowercase title, title template, search words) - the "format" layer of a niche (Tim Danilov / Jake Thomas)
    ("what if", r"\bwhat if\b", "What if [X]?", "what if"),
    ("explained", r"\bexplained\b|\bexplain(ing|s)?\b", "[X] explained", "explained"),
    ("entire history of", r"\b(entire|full|complete|whole) history\b|\bhistory of\b", "The entire history of [X]", "history of"),
    ("top N / ranking", r"\btop \d+|\b\d+ (things|facts|ways|reasons|places|countries|animals|weapons|mysteries|secrets|signs|foods|people|times|cars|players)\b|\branked\b|\branking\b|\btier list\b", "Every [X], ranked", None),
    ("why ...", r"^why\b|\bthe real reason\b", "Why [X] (the real reason)", None),
    ("how ... works", r"\bhow .{0,40}\bworks?\b|\bhow does\b|\bhow do\b", "How [X] actually works", "how it works"),
    ("X vs Y", r"\bvs\.?\b|\bversus\b", "[X] vs [Y]: who wins?", None),
    ("dark truth", r"\bdark (side|truth|history|secret)s?\b|\bthe truth about\b|\buntold\b|\bdisturbing\b|\bscariest\b", "The dark truth about [X]", None),
    ("day in the life", r"\bday in the life\b|\ba day as\b|\blife as an?\b|\blife in\b", "A day in the life of [X]", "day in the life"),
    ("could you survive", r"\bsurviv(e|al|ed)\b", "Could you survive [X]?", "could you survive"),
    ("what happens", r"\bwhat happens\b|\bwhat would happen\b|\bhappens to your body\b", "What happens to your body when [X]", "what happens"),
    ("rise and fall", r"\brise and fall\b|\bthe fall of\b|\bthe rise of\b|\bcollapse\b", "The rise and fall of [X]", "rise and fall"),
    ("for sleep", r"\bfor sleep\b|\bfall asleep\b|\basleep\b|\bsleep\b|\bboring\b|\bbedtime\b", "[X] to fall asleep to", "for sleep"),
    ("story of", r"\bthe story of\b|\bstory\b|\breddit\b|\bconfession", "The story of [X]", None),
    ("evolution / timeline", r"\bevolution of\b|\btimeline\b|\bthrough the (years|ages)\b|\bevery year\b|\b\d{2,3}[, ]?\d{0,3} years\b", "The evolution of [X], year by year", None),
    ("mystery", r"\bmyster|\bunsolved\b|\bunexplained\b|\bscientists (finally|still)\b", "The mystery of [X], solved?", "mystery"),
    ("facts", r"\bfacts?\b|\bthings you didn'?t know\b", "[X]: facts nobody tells you", None),
    ("POV / you", r"\bpov\b|\bif you\b|\byou (were|are|will|would)\b", "POV: you are [X]", None),
    ("size / scale", r"\bsize comparison\b|\bscale\b|\bcompared\b|\bcomparison\b", "[X] size comparison", "comparison"),
    ("what did ... do", r"^(what|how|where|when|who) (did|do|does|were|was)\b", "What did [X] really do?", None),
]
FAMILY_FIT = {   # format families that suit a niche's RPM key (the "format gap" ideas pick from these)
    "history": ["rise and fall", "day in the life", "evolution / timeline", "mystery", "X vs Y", "dark truth", "for sleep"],
    "science": ["how ... works", "what if", "size / scale", "what happens", "could you survive", "X vs Y"],
    "geo": ["X vs Y", "rise and fall", "how ... works", "what if", "evolution / timeline", "size / scale"],
    "finance": ["rise and fall", "how ... works", "dark truth", "day in the life", "X vs Y", "evolution / timeline"],
    "cars": ["how ... works", "X vs Y", "evolution / timeline", "rise and fall", "dark truth"],
    "crime": ["story of", "mystery", "day in the life", "dark truth", "evolution / timeline"],
    "psych": ["why ...", "what happens", "dark truth", "POV / you", "day in the life"],
    "health": ["what happens", "how ... works", "X vs Y", "why ..."], "senior": ["what happens", "how ... works", "why ..."],
    "sports": ["rise and fall", "X vs Y", "top N / ranking", "story of", "evolution / timeline"],
    "celebrity": ["rise and fall", "dark truth", "story of", "evolution / timeline"],
    "luxury": ["day in the life", "dark truth", "how ... works", "rise and fall"], "tech": ["how ... works", "evolution / timeline", "X vs Y", "dark truth"],
}
FAMILY_DEFAULT = ["rise and fall", "how ... works", "X vs Y", "dark truth", "evolution / timeline", "day in the life", "what if"]
LEAK_RX = (r"faceless|\bniches?\b|automation|cash ?cow|channel ideas?|make money|\$\s?\d|per month|/mo(nth)?\b|untapped|unsaturated|"
           r"nexlev|vidiq|passive income|monetiz|side hustle|\bai (youtube|channel|videos?)\b|copy this|steal this")
COUNTRY_RX = [  # (country, regex on titles, RPM factor vs the US) - the "new country" packaging idea
    ("the United States", r"\b(usa|america|american|americans|texas|california|florida|new york)\b", 1.0),
    ("Canada", r"\bcanad(a|ian)", 0.9), ("Australia", r"\baustralia|\baussie", 0.9), ("the United Kingdom", r"\b(uk|britain|british|england|scotland|london)\b", 0.85),
    ("Switzerland", r"\bswiss\b|\bswitzerland", 0.9), ("Germany", r"\bgerman", 0.8), ("Ireland", r"\bireland|\birish\b", 0.8),
    ("the Nordics", r"\bswed|\bnorw|\bdenmark|\bdanish|\bfinland|\bviking", 0.8), ("the Netherlands", r"\bdutch\b|\bnetherlands|\bholland", 0.7),
    ("Japan", r"\bjapan", 0.5), ("France", r"\bfrance\b|\bfrench\b", 0.65),
]
HYPE = set("""strange weird crazy insane shocking terrifying amazing incredible unbelievable bizarre creepy scary disturbing mysterious funny
ultimate absolute worst best biggest greatest deadliest strangest weirdest craziest darkest secret hidden forgotten famous epic brutal savage
chill relaxing cozy comfy random fascinating interesting surprising horrifying evil wild cool great huge massive tiny little nice good bad
fun rare true exact perfect simple easy hard quick fast slow untold important powerful dangerous deadly unknown complete entire whole
ancient modern real truth evidence investigate discover explore reveal revealed finally literally totally completely truly basically
secretly suddenly unbelievably incredibly extremely absolutely surprisingly mysteriously quickly slowly""".split())   # never "the subject" of an idea
FORMATISH = set("""explained explainer documentary documentaries fact facts compilation compilations hour hours minute minutes sleep asleep
story stories animated animation episode part video videos history shorts edit tutorial guide review reaction podcast""".split())
LANG_NAME = {"en": "English", "de": "German", "fr": "French", "nl": "Dutch", "it": "Italian", "es": "Spanish", "pt": "Portuguese"}
SAT_W = {"rona1": 18, "rona1b": 10, "rona2": 22, "rona3": 10, "steffen_a1": 7, "steffen_a2": 9, "steffen_a3": 6, "steffen_a4": 6,
         "alex_b": 5, "alex_c": 5, "steffen_b2": 4, "studio": 25}     # Rona's rules weigh most; the member's own Studio numbers most of all


def _stem(w):
    if len(w) > 4 and w.endswith("ies"):
        return w[:-3] + "y"
    if len(w) > 3 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def _ctok_pairs(t):
    """content words of a title as (stem, word): no stop words, numbers or hashtag spam ('3d' and 'ai' stay)"""
    out = []
    t = re.sub(r"[\[(]\s*no ai\s*[\])]", " ", (t or "").lower().replace("’", "'"))     # "[NO AI]" labels are not the niche
    for w in re.findall(r"[a-z0-9']+", t):
        w = w.strip("'")
        if len(w) < 3 and not re.fullmatch(r"\dd|ai", w):
            continue
        if w in TITLE_STOP or w in SAT_STOP or re.fullmatch(r"\d+(st|nd|rd|th|s|k|m|b)?", w):
            continue
        out.append((_stem(w), w))
    return out


def _ctoks(t):
    return [s for s, _ in _ctok_pairs(t)]


def _families(titles):
    low = [(t or "").lower() for t in titles if t]
    n = len(low) or 1
    out = [{"name": nm, "share": round(sum(1 for t in low if re.search(rx, t)) / n, 2), "rx": rx, "template": tp, "q": q} for nm, rx, tp, q in FAMILIES]
    return sorted(out, key=lambda f: -f["share"])


GENERIC = {_stem(w) for w in """story stories fight fights fact facts video videos thing things news life world people game games music
song songs movie movies film films show shows moment moments clip clips funny challenge challenges compilation edit edits trend trends vlog
vlogs daily part episode stuff man men woman women guy guys kid kids""".split()}   # one of these alone is a category, not a niche


def niche_of(titles, seed_title=None, vkeywords=None, ckeywords="", brand="", phrase=None, desc=""):
    """the niche of a link: words the channel's titles keep repeating (+ the video's tags / the channel keywords), the dominant
    title format (FAMILIES), and the video's own topic. -> {query, core (stems), family, topic, topic_tokens, weak, weak_why}
    weak = we could not pin it (titles share no words, or the core is ONE word / generic words only: "story", "fight"); then the query
    is widened with what the link itself carries (bracket tags, the description's hashtags, first-person story titles -> "reddit")."""
    if phrase:
        q = re.sub(r"\s+", " ", re.sub(STRIP_SEED, " ", phrase, flags=re.I)).strip() or phrase
        core = list(dict.fromkeys(_ctoks(q)))[:5] or [w.lower() for w in q.split()[:3]]
        fam = next((f for f in _families([q]) if f["share"] >= 1), None)
        return {"query": q, "core": core, "family": fam, "families": [], "topic": None, "topic_tokens": core, "source": "your words", "weak": False,
                "weak_why": None}
    orig = {}
    docs = []
    for t in titles:
        pr = _ctok_pairs(t)
        docs.append({s for s, _ in pr})
        for s, w in pr:
            orig.setdefault(s, Counter())[w] += 1
    n = max(1, len(docs))
    df = Counter(w for d in docs for w in d)
    brand_t = set(_ctoks(brand))
    seed_p = _ctok_pairs(seed_title)
    seed_t = [s for s, _ in seed_p]
    for s, w in seed_p:
        orig.setdefault(s, Counter())[w] += 1
    vk = set(_ctoks(" ".join(vkeywords or [])))
    ck = set(_ctoks(ckeywords or ""))
    ck_order = [s for s, _ in _ctok_pairs(ckeywords or "")]
    sc = {}
    for w in set(df) | set(seed_t) | vk | ck:
        s = 2.0 * df.get(w, 0) / n + (0.6 if w in seed_t else 0) + (0.5 if w in vk else 0) + (0.45 if w in ck else 0)
        if df.get(w, 0) < 2 and w not in seed_t and not (w in vk and w in ck):
            s *= 0.5                                  # a word the channel used once is not its niche
        if w in brand_t:
            s *= 0.6                                  # the channel's own name: niche only when its titles use it too ("Chat History")
        sc[w] = s
    ranked = sorted(sc, key=lambda w: (-sc[w], w))
    core = [w for w in ranked if sc[w] >= 0.75][:4]
    weak = not core
    if weak:                                          # varied titles: the channel's own keywords, else the video's title words
        core = [w for w in dict.fromkeys(ck_order) if w not in brand_t][:2] or [w for w in seed_t if w not in brand_t][:3] or ranked[:3]
    fams = _families(titles + ([seed_title] if seed_title else []))
    dom = fams[0] if fams and fams[0]["share"] >= 0.3 else None
    word = lambda s: orig[s].most_common(1)[0][0] if s in orig else s
    rel = {}                                          # usual word order in the titles ("ancient humans", not "humans ancient")
    for t in titles + ([seed_title] if seed_title else []):
        st = _ctoks(t)
        for i, s in enumerate(st):
            rel.setdefault(s, []).append(i / max(1, len(st)))
    q_words = [word(w) for w in sorted(core[:3], key=lambda w: statistics.mean(rel.get(w, [1])))]
    if dom and dom["q"]:                              # the format's search words ("what if", "for sleep") unless the words already say it
        have = {x.lower() for x in q_words} | set(core)
        if [w for w in dom["q"].split() if w not in TITLE_STOP and w not in have and _stem(w) not in have]:
            q_words.append(dom["q"])
    weak_why = "the channel's titles share no words" if weak else None
    if not weak and (len(core) == 1 or all(w in GENERIC for w in core)):
        weak_why = f'"{" ".join(word(w) for w in core)}" alone is too broad'
        extra = []                                    # widen with what the link itself says the niche is
        for b in re.findall(r"[\[(]([^\])]{3,30})[\])]", seed_title or ""):
            bt = [s for s in _ctoks(b) if s not in core and s not in GENERIC]
            if bt and not re.search(r"no ai|official|\b4k\b|\bhd\b|lyric|\d{4}", b, re.I):
                extra += bt[:2]                       # "[MINECRAFT STORY]" -> minecraft
        junk_h = {"shorts", "short", "fyp", "viral", "trending", "youtubeshorts", "shortsfeed", "foryou", "foryoupage", "subscribe", "edit"}
        for h in re.findall(r"#(\w{3,30})", desc or ""):
            hs = _stem(h.lower())
            if hs not in junk_h and hs not in core and hs not in GENERIC and hs not in extra and len(extra) < 3:
                extra.append(hs)                      # the video's own hashtags (#redditstories)
        fp = sum(1 for t in titles if re.match(r"^\W*(\[[^\]]*\]\s*)?(i|i'm|i've|my|me|we|our|aita|am i)\b", (t or "").lower().replace("’", "'")))
        if ("story" in core or (dom and dom["name"] == "story of")) and titles and fp / len(titles) >= 0.4 and "reddit" not in extra:
            extra.insert(0, "reddit")                 # first-person story titles ("I was abandoned at my lowest...") = the Reddit-story format
        if extra:
            q_words = list(dict.fromkeys(extra[:2] + q_words))
            core = list(dict.fromkeys(core + extra[:2]))
            weak_why += f"; we added {' + '.join(repr(x) for x in extra[:2])} from the link"
    weak = bool(weak_why)
    topic_words = [w for s, w in seed_p][:5]
    junk = {"shorts", "short", "fyp", "viral", "trending", "youtubeshorts", "shortsfeed", "shortvideo", "foryou", "foryoupage", "explore",
            "reels", "tiktok", "subscribe", "like", "funny", "video", "new", "edit", "ytshorts", "shortsvideo", "viralshorts"}
    hts = Counter(h.lower() for t in titles + ([seed_title] if seed_title else []) for h in re.findall(r"#(\w+)", t or ""))
    tags = [h for h, k in hts.most_common(6) if k >= 2 and h not in junk][:3]   # the channel's own hashtags = the Shorts feeds to read
    if not tags:                                      # else the video's own tags that carry a niche word ("3d printing" -> #3dprinting)
        vt = [re.sub(r"[^a-z0-9]", "", k.lower()) for k in (vkeywords or [])]
        tags = list(dict.fromkeys(t for t in vt if 3 <= len(t) <= 30 and t not in junk and any(c in t for c in core)))[:2]
    return {"query": " ".join(q_words), "core": core, "family": dom, "tags": tags, "families": [{k: f[k] for k in ("name", "share", "template")} for f in fams[:5]],
            "topic": " ".join(topic_words) if len(topic_words) >= 2 else None, "topic_tokens": list(dict.fromkeys(seed_t)),
            "source": "the video title only (the channel's titles share no words)" if weak_why == "the channel's titles share no words" else
                      "channel titles + tags", "weak": weak, "weak_why": weak_why}


def _json_after(html, marker_rx):
    m = re.search(marker_rx, html or "")
    if not m:
        return None
    try:
        return json.JSONDecoder().raw_decode(html[m.end() - 1:])[0]
    except Exception:
        return None


def _video_from_html(vid, html):
    """watch page -> title, views, length, publish date, channel + its subscriber count, tags (cache/videos/<id>.json)"""
    pr = _json_after(html, r"ytInitialPlayerResponse\s*=\s*\{") or {}
    vd = pr.get("videoDetails") or {}
    mf = (pr.get("microformat") or {}).get("playerMicroformatRenderer") or {}
    if not vd:
        return None
    ts = None
    pd = mf.get("publishDate") or mf.get("uploadDate")
    if pd:
        try:
            ts = datetime.fromisoformat(pd).timestamp()
        except ValueError:
            try:
                ts = time.mktime(time.strptime(pd[:10], "%Y-%m-%d"))
            except ValueError:
                ts = None
    sm = re.search(r'"subscriberCountText":\{"accessibility":\{"accessibilityData":\{"label":"[^"]*"\}\},"simpleText":"([^"]+)"', html) or \
        re.search(r'"subscriberCountText":\{"accessibility":\{"accessibilityData":\{"label":"([^"]+)"', html)
    vc = str(vd.get("viewCount") or "")
    info = {"id": vid, "title": vd.get("title"), "views": int(vc) if vc.isdigit() else None, "dur": int(vd.get("lengthSeconds") or 0) or None,
            "ts": ts, "cid": vd.get("channelId") or mf.get("externalChannelId"), "channel": vd.get("author") or mf.get("ownerChannelName"),
            "subs": _num(sm.group(1)) if sm else None, "keywords": (vd.get("keywords") or [])[:30], "category": mf.get("category"),
            "shorts_eligible": mf.get("isShortsEligible"), "live": bool(vd.get("isLiveContent")), "description": (vd.get("shortDescription") or "")[:800],
            "fetched": time.time()}
    _w(os.path.join(CACHE, "videos", vid + ".json"), info)
    if info["cid"]:
        hmap = _j(os.path.join(CACHE, "handles.json"), {}) or {}
        hmap[f"https://youtu.be/{vid}".lower()] = info["cid"]; _w(os.path.join(CACHE, "handles.json"), hmap)
    return info


def _vcache(vid):
    """what a watch page we already read says about a video (cache/videos, no request) - {} when we never read it"""
    p = os.path.join(CACHE, "videos", (vid or "") + ".json")
    return (_j(p) or {}) if vid and os.path.exists(p) else {}


def video_info(vid, fresh=False, cb=None):
    p = os.path.join(CACHE, "videos", vid + ".json")
    c = _cached(p, CH_TTL, fresh)
    if c:
        return c
    with _lock(cb):
        c = _cached(p, CH_TTL, fresh)                 # another job read this page while we waited in the queue
        if c:
            return c
        try:
            html = _page(f"https://www.youtube.com/watch?v={vid}")
        except YtBlocked:
            raise
        except Exception as e:
            _FAILS[0] += 1; _log(f"  [warn] video page {vid}: {str(e)[:120]}", cb); return _j(p)
    return _video_from_html(vid, html) or _j(p)


LIGHT_N = {"videos": 50, "shorts": 48}   # long: the latest 10 + the 30 before (+ up to 6 still-growing uploads); Shorts: the latest 15 + 33 older


def _list_ok(c, tab):
    """a cached list long enough for the saturation windows (lists cached before 2026-10-21 held 30 uploads: read once more)"""
    if c.get("missing_tab"):
        return True
    have = len(c.get(tab) or [])
    nreq = c.get("n_req")
    nreq = nreq.get(tab) if isinstance(nreq, dict) else nreq
    nreq = nreq or (30 if c.get("light") else {"videos": 150 if c.get("deep") else 60, "shorts": 96 if c.get("deep") else 48}[tab])
    return nreq >= LIGHT_N[tab] or have < nreq        # asked for enough, or the channel has fewer uploads than we asked for


def light_channel(cid, tab="videos", fresh=False, cb=None):
    """ONE flat list per competitor (/videos = 2 pages): subscribers + its last 50 uploads with views and dates / its last 48 Shorts.
    A fresh full channel cache (search / analyze) is used instead when there is one. cache/light/<id>-<tab>.json, 3 days."""
    ok = lambda c: _list_ok(c, tab)
    full = _cached(os.path.join(CACHE, "channels", cid + ".json"), CH_TTL, fresh, ok)
    if full:
        return full
    p = os.path.join(CACHE, "light", f"{cid}-{tab}.json")
    c = _cached(p, CH_TTL, fresh, ok)
    if c:
        return None if c.get("missing_tab") else c
    base = f"https://www.youtube.com/channel/{cid}"
    with _lock(cb):
        c = _cached(p, CH_TTL, fresh, ok)             # another job read this list while we waited in the queue
        if c:
            return None if c.get("missing_tab") else c
        try:
            r = _flat(base + "/" + tab, LIGHT_N[tab])
        except YtBlocked:
            raise
        except Exception as e:
            if f"does not have a {tab} tab" not in str(e) and re.search(GONE_RX, str(e), re.I):
                _mark_gone(cid, str(e).split(chr(10))[0])   # terminated / deleted: an answer (the vanished check), not a failed read
                _log(f"  [gone] {cid}: {str(e).split(chr(10))[0][:100]}", cb); return None
            if f"does not have a {tab} tab" not in str(e):
                _FAILS[0] += 1; _log(f"  [warn] {tab} of {cid}: {str(e)[:120]}", cb); return None
            r = {"entries": []}                       # no such tab: cache the answer so a re-check never asks again
    if not r.get("entries") and not r.get("channel_follower_count") and not r.get("channel"):
        _w(p, {"id": cid, "videos": [], "shorts": [], "fetched": time.time(), "light": tab, "missing_tab": True})
        return None
    ents = [e for e in r.get("entries") or [] if e.get("id")]
    vids = [{"id": e["id"], "title": e.get("title"), "views": e.get("view_count"), "dur": e.get("duration"), "ts": e.get("timestamp"),
             "live": e.get("live_status")} for e in ents] if tab == "videos" else []
    shorts = [{"id": e["id"], "title": e.get("title"), "views": e.get("view_count")} for e in ents] if tab == "shorts" else []
    c = _fix_ts({"id": cid, "name": r.get("channel") or r.get("uploader"), "subs": r.get("channel_follower_count"), "url": base,
                 "videos": vids, "shorts": shorts, "joined": None, "video_count": None, "total_views": None, "keywords": "",
                 "description": "", "related": [], "fetched": time.time(), "light": tab, "n_req": LIGHT_N[tab]})
    _w(p, c)
    _unmark_gone(cid)
    return c


def _light_fresh(cid, tab):
    return any(_cached(p, CH_TTL, False, lambda c: _list_ok(c, tab)) for p in
               (os.path.join(CACHE, "channels", cid + ".json"), os.path.join(CACHE, "light", f"{cid}-{tab}.json")))


MINE_KEYS = (("impressions", ("imp",)), ("ctr", ("ctr", "click", "taux")), ("views", ("view", "vue", "aufruf")), ("avd", ("avd", "ret", "avp", "avg")))
# Studio paste keys of the calibration (research/wizofyt/LESSONS.md build 4) - EXACT names, checked before the prefixes above (so
# 'ctr_channel' is not read as the CTR, 'avd_min' / 'returning' not as the AVD %). kind: pct (0-100), min (minutes: '12:17', '1:47:33',
# '50', '50 min', '1h47'), num (a count: '254.8k'), money ('$14,214.32', '$14.2k', '11,55 €'), rank ('5 of 10'). A member's own numbers:
# they stay on this PC (library/nichefinder/mine/, git-ignored), never sent anywhere.
MINE_MORE = (
    ("ctr_channel", ("ctr_channel", "channel_ctr", "ctr_ch", "ctr_avg", "ctrc"), "pct"),
    ("avd_min", ("avd_min", "avd_m", "avd_time", "avg_duration", "average_view_duration", "watched_min"), "min"),
    ("avd", ("avd_pct", "avg_pct", "avg_percentage", "percent_viewed", "pct_viewed", "avp"), "pct"),
    ("length", ("length", "length_min", "len", "duration", "video_length", "dur", "minutes"), "min"),
    ("revenue", ("revenue", "rev", "earnings", "estimated_revenue"), "money"),
    ("rpm", ("rpm",), "money"), ("cpm", ("cpm",), "money"), ("cost", ("cost", "cost_per_video"), "money"),
    ("watch_hours", ("watch_hours", "watch_time", "watchtime", "hours"), "num"),
    ("age65", ("age65", "age_65", "over65"), "pct"), ("age55", ("age55", "age_55", "over55"), "pct"),
    ("female", ("female", "women"), "pct"), ("tv", ("tv", "tv_share"), "pct"), ("us", ("us", "usa", "united_states"), "pct"),
    ("new_viewers", ("new_viewers", "new"), "pct"), ("returning", ("returning", "returning_viewers"), "pct"),
    ("subs_watch", ("subs_watch", "from_subs", "subscriber_watch"), "pct"), ("end_ret", ("end_ret", "end_retention"), "pct"),
    ("rank", ("rank", "ranking"), "rank"),
)
MINE_FIELDS = ("impressions", "ctr", "views", "avd") + tuple(n for n, _, _ in MINE_MORE if n != "avd") + ("x",)   # every key the page may send
MINE_LABEL = {"impressions": "impressions", "ctr": "CTR", "views": "views", "avd": "AVD %", "ctr_channel": "channel CTR", "avd_min": "AVD (minutes)",
              "length": "video length", "revenue": "revenue", "rpm": "RPM", "cpm": "CPM", "cost": "cost per video", "watch_hours": "watch hours",
              "rank": "rank"}


def _numf(s):
    """'$14,214.32' -> 14214.32, '14.2k' -> 14200.0, '11,55 €' -> 11.55 (a money / count with decimals; _num rounds to an int)"""
    t = re.sub(r"[\s   '’$€£]|usd|eur|gbp", " ", str(s).lower()).strip()
    t = re.sub(r"\s*\b(thousand|million|billion)\b", lambda m: {"t": " k", "m": " m", "b": " b"}[m.group(1)[0]], t)
    m = re.search(r"(\d+(?:[ .,]\d+)*)\s*([a-z]+)?", t)
    if not m:
        raise ValueError(s)
    mult = _UNITS.get((m.group(2) or "").lower())
    return _decimal(m.group(1), bool(mult)) * (mult or 1)


def _minutes(s):
    """'12:17' -> 12.28, '1:47:33' -> 107.55, '50' / '50 min' -> 50, '1h47' / '1 h 47 min' -> 107, '45s' -> 0.75 (minutes)"""
    t = re.sub(r"\s+", "", str(s).lower())
    m = re.fullmatch(r"(?:(\d+):)?(\d{1,3}):(\d{2})", t)
    if m:
        return round((int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3))) / 60, 2)
    m = re.fullmatch(r"(\d+)h(?:(\d{1,2})(?:m|min)?)?", t)
    if m:
        return float(int(m.group(1)) * 60 + int(m.group(2) or 0))
    m = re.fullmatch(r"(\d+(?:[.,]\d+)?)(s|sec|m|min|mins|minutes)?", t)
    if m:
        v = float(m.group(1).replace(",", "."))
        return round(v / 60, 2) if m.group(2) in ("s", "sec") else v
    raise ValueError(s)


def parse_mine(s, strict=False):
    """the member's own Studio numbers: 'impressions=120,000, ctr=1.8%, views=2,100, x=yes' (pairs split on ';' or before the next
    'key=' - never on a thousands comma) or a dict. Other locales read right: '45 000' / '45.000' impressions, CTR '2,1' = 2.1 %.
    Calibration keys (MINE_MORE): ctr_channel, length ('50:24'), avd_min ('12:17'; 'avd=12:17' is read as minutes too), revenue, rpm, cpm,
    watch_hours, age65, age55, female, tv, us, new_viewers, returning, subs_watch, end_ret, rank ('5 of 10' -> rank 5, rank_of 10), cost.
    strict (the page, the CLI): ValueError with a readable message instead of silently dropping a number."""
    if not s:
        return {}
    items = list(s.items()) if isinstance(s, dict) else \
        re.findall(r"([a-z][a-z_0-9]*)\s*[=:]\s*(.*?)\s*(?=[,;\s]\s*[a-z][a-z_0-9]*\s*[=:]|;|$)", str(s).lower().strip())
    out = {}
    exact = {a: (n, kind) for n, al, kind in MINE_MORE for a in al}
    for k, v in items:
        k = str(k).strip().lower(); v = str(v).strip().lower().rstrip(",;")
        if not v or v in ("none", "null"):
            continue
        if k in ("x", "twitter", "leak", "leaked", "x_leak", "reveal"):
            if v in ("yes", "y", "1", "true", "on"):
                out["x"] = True
            continue
        name, kind = exact.get(k) or (next((n for n, pre in MINE_KEYS if k.startswith(pre)), None), None)
        if not name:
            continue
        if name == "avd" and kind is None and re.fullmatch(r"\s*(\d+:)?\d{1,3}:\d{2}\s*", v):
            name, kind = "avd_min", "min"         # 'avd=12:17' is Studio's m:ss average view duration, not a percentage
        try:
            if kind == "min":
                out[name] = _minutes(v)
            elif kind in ("money", "num"):
                out[name] = round(_numf(v), 2)
            elif kind == "rank":
                mm = re.fullmatch(r"#?\s*(\d{1,3})\s*(?:(?:of|/|sur|von|de)\s*(\d{1,3}))?", v)
                if not mm:
                    raise ValueError(v)
                out["rank"] = int(mm.group(1))
                if mm.group(2):
                    out["rank_of"] = int(mm.group(2))
            elif name in ("impressions", "views"):
                n = _num(v)
                if n is None or not re.search(r"\d", v):
                    raise ValueError(v)
                out[name] = n
            else:
                out[name] = _pct(v)
        except ValueError:
            if strict:
                ex = {"min": "50:24, 12:17 or 50 (minutes)", "money": "$14,214 or 14.2k", "num": "254800 or 254.8k", "rank": "5 of 10"}.get(kind) or \
                    ("45000, 45 000 or 45k" if name in ("impressions", "views") else "2.1 or 2,1")
                raise ValueError(f"Could not read your {MINE_LABEL.get(name, name)} \"{v}\" - type a number, e.g. {ex}")
    for k in ("ctr_channel", "age65", "age55", "female", "tv", "us", "new_viewers", "returning", "subs_watch", "end_ret"):
        if out.get(k) is not None and out[k] > (30 if k == "ctr_channel" else 100):
            if strict:
                raise ValueError(f"Your {MINE_LABEL.get(k, k)} {out[k]:g} % can't be right - " +
                                 ("YouTube Studio shows CTRs of 1-15 % (2,1 means 2.1 %)" if k == "ctr_channel" else "a share is 0-100 %"))
            out.pop(k)
    if out.get("length") is not None and not 0 < out["length"] <= 720:
        if strict:
            raise ValueError(f"A video length of {out['length']:g} minutes can't be right - type it like 50:24, 1:47:33 or 50")
        out.pop("length")
    if out.get("avd_min") is not None and out.get("length") and out["avd_min"] > out["length"] + 0.05:
        if strict:
            raise ValueError(f"Average view duration {out['avd_min']:g} min is longer than the video ({out['length']:g} min) - check both numbers")
        out.pop("avd_min")
    if out.get("ctr") is not None and out["ctr"] > 30:
        if strict:
            raise ValueError(f"A click-through rate of {out['ctr']:g} % is far above what YouTube Studio shows (usually 1-15 %) - "
                             "check the number (2,1 means 2.1 %)")
        out.pop("ctr")
    if out.get("avd") is not None and out["avd"] > 100:
        if strict:
            raise ValueError(f"Average view duration {out['avd']:g} % is over 100 % - type the percentage Studio shows (e.g. 35)")
        out.pop("avd")
    return out


NON_YT_RX = r"\b(tiktok|instagram|instagr\.am|twitter|facebook|fb\.watch|threads\.net|snapchat|vimeo|dailymotion|twitch\.tv|reddit\.com)\b|(^|[\s/@])(x\.com|t\.co|vm\.|fb\.com)/?"
GURU_RX = (r"\bfaceless\b|youtube automation|cash ?cow|\bniches?\b|\bmonetiz|\bvidiq\b|\bnexlev\b|\btubebuddy\b|youtube (strategy|algorithm|growth|tips)|"
           r"grow (your|a) (youtube )?channel|make money (on|with|from) youtube|(more|get|gain) (views|subscribers)|channel ideas|\$\d+k?\s?(/|per |a )(mo|month)")


def _phrase_ok(t):
    """a niche in words needs at least one real word ('???' / 'the best video' are not a niche); any script (Cyrillic, Arabic...) counts"""
    t = (t or "").strip()
    return len(t) >= 3 and any(w not in TITLE_STOP and w not in SAT_STOP for w in re.findall(r"[^\W_]{2,}", t.lower()))


class ManyLinks(ValueError):
    """the one box holds several different YouTube links: the check reads ONE (2026-12-06: a member pasted 3 video links in the box -
    only the first was checked, the other 2 dropped without a word). n = how many different ones"""
    def __init__(self, n):
        self.n = n
        super().__init__(f"{n} different links in one box - one check reads ONE link: paste one link at a time (a video, Short or "
                         "channel; the niche in words can go next to it)")


def sat_links(text):
    """the different YouTube videos / Shorts / channels a box names, in order ("v:<id>" / "c:<channel>"): each piece read on its own,
    the way a one-link box is read (_vid, channel_base) - the same link twice, or with &t= / &si= / ?feature=, is ONE. A pasted list
    loses its line breaks in the page's one-line box: a piece also ends where the next link starts (https://, or a youtube.com/ /
    youtu.be/ right after the last one's id). Curly quotes, guillemets, the Arabic and CJK commas and zero-width spaces part pieces
    too (never in a link: "@a، @b" = 2, “link” + the same link = 1)"""
    out = []
    for w in re.split(r"[\s,;|<>\"'()\[\]{}“”„‘’«»،؛，、；\u200b\ufeff]+|(?=https?://)|(?<![/.])(?=(?:www\.|m\.|music\.)?youtube\.com/|youtu\.be/)",
                      text or ""):
        w = w.rstrip(".:!?")
        v = _vid(w)
        if v:
            k = "v:" + v
        elif w.startswith("@") and not re.fullmatch(r"@[\w.·-]{3,30}", w):
            continue                                  # a lone "@" (or "@ night") in words is no channel
        else:
            base, cid = channel_base(w)
            if not base:
                continue
            k = "c:" + (cid or base.lower())
        if k not in out:
            out.append(k)
    return out


def sat_input(link):
    """what the one box got: 'video' / 'channel' / 'phrase'. ValueError (readable) for links we can't check and text with no niche in it;
    ManyLinks (a ValueError) for a box with several different links - never only the first one checked (words alone are never refused)"""
    link = (link or "").strip()
    kind = "video" if _vid(link) else "channel" if any(channel_base(link)) else None
    if kind:
        n = len(sat_links(link))
        if n > 1:
            raise ManyLinks(n)
        return kind
    low = link.lower()
    if re.search(NON_YT_RX, low):
        raise ValueError("TikTok / Instagram / X links can't be checked - paste a YouTube link or type the niche in words")
    if re.match(r"(https?://|www\.|youtu|m\.youtube)", low) or link.startswith("@") or re.search(r"\b[a-z0-9-]+\.(com|net|org|be|tv|ly|app|co|io|me|gg)\b", low):
        raise ValueError("That is not a YouTube video, Short or channel link - paste e.g. youtube.com/watch?v=..., youtube.com/shorts/..., "
                         "youtube.com/@name, or type the niche in words")
    if not _phrase_ok(link):
        raise ValueError("Type the niche in a few words, e.g. reddit stories")
    return "phrase"


def _sat_keep(e, mode, meta_ok):
    if not meta_ok and (re.search(META, e.get("title") or "", re.I) or re.search(SERVICE_CH, e.get("channel") or "", re.I)):
        return False                                  # guru videos ABOUT faceless channels / agencies are not the niche
    short = e.get("short") or (e.get("dur") is not None and e["dur"] <= 75)
    if mode == "shorts":
        return short or (e.get("dur") is not None and e["dur"] <= 180)
    return not short and (e.get("dur") is None or e["dur"] >= 120)


def _near_dup(a, b):
    """same subject + same promise, judged on the words BEYOND the niche's own (its core words are in every sampled title by design):
    the same opening words + >= 1 shared word, or >= 2 shared words and Jaccard >= 0.5"""
    if not a["t"] or not b["t"]:
        return False
    inter = len(a["t"] & b["t"])
    if inter >= 1 and a["p"] and a["p"] == b["p"]:
        return True
    return inter >= 2 and inter / len(a["t"] | b["t"]) >= 0.5


def _copycats(items, drop=()):
    """items: [{cid, title, id, views}] from different channels -> clusters of near-identical titles across channels.
    drop = the niche's core / format words (and, when the niche IS the link's topic, its topic words): sharing those proves nothing"""
    drop = set(drop)
    xs = []
    for it in items:
        if not it.get("title") or not it.get("cid"):
            continue
        words = re.findall(r"[a-z0-9']+", it["title"].lower())
        xs.append(dict(it, t=set(_ctoks(it["title"])) - drop, p=" ".join(words[:3]) if len(words) >= 5 else None))
    nb = [[] for _ in xs]                             # DIRECT near-duplicates only (no chaining A~B~C into one "cluster")
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[i]["cid"] != xs[j]["cid"] and _near_dup(xs[i], xs[j]):
                nb[i].append(j); nb[j].append(i)
    chans = {x["cid"] for x in xs}
    copy_ch = {xs[i]["cid"] for i in range(len(xs)) if nb[i]}
    deg = lambda i: len({xs[j]["cid"] for j in nb[i]})          # other channels that posted (nearly) this exact title
    order = sorted([i for i in range(len(xs)) if nb[i]], key=lambda i: (-deg(i), -(xs[i].get("views") or 0)))
    cl, used = [], set()
    for i in order:
        if i in used:
            continue
        g = [i] + sorted(nb[i], key=lambda j: -(xs[j].get("views") or 0))
        g = [k for n_, k in enumerate(g) if xs[k]["cid"] not in {xs[m]["cid"] for m in g[:n_]}][:5]   # one title per channel
        used.update(g); cl.append([{k: xs[m].get(k) for k in ("id", "title", "views", "cid", "channel")} for m in g])
        if len(cl) >= 5:
            break
    return {"channels": len(chans), "copy_channels": len(copy_ch), "share": round(len(copy_ch) / len(chans), 2) if chans else 0,
            "clusters": cl, "biggest": (deg(order[0]) + 1) if order else 0, "dropped": sorted(drop)[:8]}


def _sat_row(c, mode, niche, now, seed=False):
    """one channel of the sample: the numbers every criterion needs. Holes in a flat list are filled from watch pages already read
    (cache/videos, no request): the views of collaboration uploads (the list says None) and the dates of Shorts (lists carry none)."""
    tab = "shorts" if mode == "shorts" else "videos"
    for u in c.get(tab) or []:
        if u.get("views") is None and u.get("id"):
            vi = _vcache(u["id"])
            if vi.get("views") is not None:
                u["views"] = vi["views"]
    m = metrics(c, now)
    if mode == "shorts":
        ups = [s for s in c.get("shorts") or [] if s.get("views") is not None]
        med = m["median_short_views"]
    else:
        ups = [v for v in c.get("videos") or [] if v.get("views") is not None and v.get("live") not in ("is_live", "is_upcoming")
               and ((v.get("dur") or 0) >= 61 or v.get("dur") is None)]
        med = m["median_views"]
    titles = [u.get("title") or "" for u in ups[:30]]
    core = set(niche["core"]); frx = (niche.get("family") or {}).get("rx")
    hit = lambda t: bool(core & set(_ctoks(t))) or bool(frx and re.search(frx, (t or "").lower()))
    share = round(sum(1 for t in titles if hit(t)) / len(titles), 2) if titles else 0
    skip = sum(1 for u in ups[:6] if u.get("ts") and now - u["ts"] < 7 * DAY) if mode != "shorts" else 2
    rec = [u["views"] for u in ups[skip:skip + 10]]; prev = [u["views"] for u in ups[skip + 10:skip + 40]]
    ratio = round(_median(rec) / _median(prev), 2) if len(rec) >= 8 and len(prev) >= 20 and _median(prev) > 0 else None
    vts = {u["id"]: _vcache(u["id"]).get("ts") for u in ups[:48]} if mode == "shorts" else {}
    vts = {k: v for k, v in vts.items() if v}
    if mode == "shorts":                              # Shorts lists carry no dates: the latest 15 Shorts, dated where we read the page
        up90 = ups[:15]
        k1 = next((u for u in ups if u["views"] >= 1000), None)
        if k1 and k1["id"] in vts:
            has1k, dated = now - vts[k1["id"]] <= 90 * DAY, True
        else:
            has1k, dated = bool(k1 and ups.index(k1) < 15), False
    else:
        up90 = [u for u in ups if u.get("ts") and 0 <= now - u["ts"] <= 90 * DAY]
        k1, has1k, dated = None, any(u["views"] >= 1000 for u in up90), True
    # when did this channel start the FORMAT? its oldest on-niche upload while on-niche ones are still >= half of the newer uploads
    # (never the channel's own age: a 2014 Minecraft channel that turned to Reddit stories last year is 1 year into the format)
    lst = c.get(tab) or []
    nreq = c.get("n_req"); nreq = nreq.get(tab) if isinstance(nreq, dict) else nreq
    nreq = nreq or (30 if c.get("light") else {"videos": 150 if c.get("deep") else 60, "shorts": 96 if c.get("deep") else 48}[tab])
    capped = len(lst) >= nreq
    seq = ups if mode == "shorts" else [u for u in ups if u.get("ts")]
    start, k = None, 0
    for i, u in enumerate(seq):
        if hit(u.get("title")):
            k += 1
            if k / (i + 1) >= 0.5:
                start = u
    fa = None
    if start is not None:
        ts0 = vts.get(start["id"]) if mode == "shorts" else start.get("ts")
        fa = (now - ts0) / DAY if ts0 else None
    old_ok = [u for u in ups[15:48] if not (med and u["views"] > 10 * med)]        # one viral spike is luck, not the format's level
    return {"cid": c["id"], "name": c.get("name"), "url": c.get("url") or f"https://www.youtube.com/channel/{c['id']}",
            "subs": c.get("subs"),                    # None = hidden / unknown (never counted as a 0-sub channel)
            "med": int(med or 0), "best": max([u["views"] for u in ups] + [0]), "n": len(ups), "share": share,
            "dedicated": bool((seed and share >= 0.2) or (share >= 0.4 and len(titles) >= 3)), "ratio": ratio, "prev_n": len(prev),
            "views90": sum(u["views"] for u in up90), "up90": len(up90), "has1k_list": has1k, "has1k_dated": dated,
            "best90": ({k_: b[k_] for k_ in ("id", "title", "views")} if mode != "shorts" and (b := max(up90, key=lambda u: u["views"], default=None)) else None),
            "k1id": k1["id"] if k1 else None,
            "age_days": None if (mode == "shorts" and not c.get("joined")) else m["age_days"],
            "age_lb": not c.get("joined") and (mode == "shorts" or capped),
            "fmt_age_days": round(fa) if fa is not None else None, "fmt_age_lb": bool(start is not None and capped and start is seq[-1]),
            "fmt_start_id": start["id"] if start is not None else None,
            "last_up": m["last_upload_days"], "lang": m["lang"], "kind": m["kind"], "rpm": m["rpm"]["key"],
            "xs": [(round((now - u["ts"]) / DAY), u.get("x"), u["id"]) for u in ups if u.get("ts") and u.get("x") is not None] if mode != "shorts" else
                  [(i, u.get("x"), u["id"]) for i, u in enumerate(ups) if u.get("x") is not None],
            "outliers": [{"id": u["id"], "title": u.get("title"), "views": u["views"], "x": u.get("x"),
                          "days": round((now - u["ts"]) / DAY) if u.get("ts") else None, "dur": u.get("dur")}
                         for u in sorted([u for u in ups if (u.get("x") or 0) >= 2], key=lambda u: -(u.get("x") or 0))[:4]],
            "one_hit": (m.get("checks") or {}).get("one_hit"), "stopped": (m.get("checks") or {}).get("stopped") if mode != "shorts" else None,
            "lmed": m.get("median_minutes") if mode != "shorts" else None, "long30": (m.get("checks") or {}).get("long30") if mode != "shorts" else None,
            "titles": titles[:20], "tids": [(u["id"], u.get("title"), u["views"]) for u in ups[:20]], "sv": [(u["id"], u["views"]) for u in ups[:48]],
            "old_best": [{"id": u["id"], "title": u.get("title"), "views": u["views"]} for u in sorted(old_ok, key=lambda u: -u["views"])[:2]],
            "vnone": [u["id"] for u in lst[:15 if mode == "shorts" else 30] if u.get("views") is None and u.get("id")][:3],
            "seed": seed, "light": bool(c.get("light"))}


def _band(v, cuts, sats):
    """v under cuts[0] -> sats[0], under cuts[1] -> sats[1] ... else sats[-1]"""
    for c, s in zip(cuts, sats):
        if v < c:
            return s
    return sats[-1]


# ------------------------------------------------------------------ Studio calibration (research/wizofyt/LESSONS.md build 4, v_jk37dIzWIYg.md P5)
# Rona's rule 1 stays: impressions high + CTR low = the format is milked. But CTR naturally FALLS as a video's impressions grow from
# subscribers and early Browse tests into wide Browse / Suggested / TV, so "low" is judged against what is normal at that scale. Evidence
# (a coach's student screens, one data point each - estimates, revisit when members paste more): a new upload ranked 1 of 10 at 5.2 % in its
# first hours, a 4.6K-view upload at 4.5 % (both small volume), and the P-47 video: 18.9M impressions, CTR 3.3 %, AVD 12:17 of 50:24
# (24 %), 1.2M views, $14,214 = the channel's BEST video. YouTube's own help: most CTRs are 2-10 %. The old flat rule (>= 10k impressions
# and CTR < 3 % = MILKED 92) would have called that video at 2.9 % milked.
CTR_SCALE = [  # (impressions up to, normal CTR low %, normal high %, milked below % = ~0.7x the normal low; cut-offs: our proposal)
    (100_000, 4.0, 8.0, 3.0),          # small volume: subscribers + the first Browse tests (study: 4.5-5.2 % on new uploads); 3 % = Rona's line
    (1_000_000, 3.0, 6.0, 2.2),
    (10_000_000, 2.5, 5.0, 1.8),
    (float("inf"), 2.0, 4.0, 1.5),     # 10M+: wide Browse / TV (study: 3.3 % on 18.9M impressions, the channel's $14.2K winner)
]
# AVD % falls with length: judge a long video by the minutes watched (study: 12:17 of a 50-min video = 24 %, "closer to bad than good"
# but the channel's best; 29:00 of a 1:47:33 bio = 27 %; ~35 % viewed on a ~20-min video with a flat curve = "ready to go longer")
AVD_SCALE = [  # (length up to min, normal AVD % low, high, low below %, fine at >= N minutes watched)
    (8, 40, 60, 35, None), (20, 30, 50, 25, None), (40, 25, 40, 20, 8), (float("inf"), 18, 30, 15, 10),
]
BAND_LABEL = ["under 100k", "100k-1M", "1M-10M", "10M+"]
STRONG_VIEWS, STRONG_REVENUE = 500_000, 3_000   # a video this big is a winner whatever its CTR: never MILKED from Studio numbers (our proposal)
MINE_DIR = "mine"                               # library/nichefinder/mine/<link root>/<YYYY-MM-DD>.json: dated pastes (the trend), local only


def _band_of(imp):
    return next(b for b in CTR_SCALE if (imp or 0) < b[0]) if imp is not None else CTR_SCALE[0]


def _mmss(minutes):
    s = int(round(minutes * 60))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


def _avd_read(mine):
    """AVD judged against the video's length: (level ok | below | low | None, text) - never a saturation input"""
    pct, mins, ln = mine.get("avd"), mine.get("avd_min"), mine.get("length")
    if pct is None and mins is not None and ln:
        pct = round(100 * mins / ln, 1)
    if mins is None and pct is not None and ln:
        mins = round(pct * ln / 100, 2)
    if pct is None:
        return None, ""
    if not ln:                                        # the length is unknown: the old reading, with the hint that fixes it
        if pct < 30:
            return "low", (f" Average view duration {pct:g} % is low: the topic / script loses them (not a saturation input). Add your video's "
                           "length (length=50:24): on a 40+ min video 18-30 % is normal.")
        return None, ""
    lo, hi, low_below, fine_min = next((b[1], b[2], b[3], b[4]) for b in AVD_SCALE if ln < b[0])
    seen = f"{_mmss(mins)} of {_mmss(ln)} ({pct:g} %)"
    if pct >= lo or (fine_min and mins >= fine_min):
        return "ok", (f" Average view duration {seen} is normal for a video this long (usual ~{lo}-{hi} %" +
                      (f", or {fine_min}+ minutes watched" if fine_min else "") + ") - for long videos judge the minutes watched, not the %.")
    if pct < low_below:
        return "low", (f" Average view duration {seen} is low for a {round(ln)}-min video (usual ~{lo}-{hi} %): the topic / script loses them "
                       "(not a saturation input).")
    return "below", f" Average view duration {seen} is a bit under the usual ~{lo}-{hi} % for this length: check where the curve drops (not a saturation input)."


def _mine_prev(root, now):
    """the newest earlier paste for this link (>= 2 days old, <= 120 days) - the 'views from impressions' trend needs two dates"""
    d = D(MINE_DIR, root)
    best = None
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        p = _j(os.path.join(d, f)) or {}
        if p.get("mine") and 2 * DAY <= now - (p.get("at") or 0) <= 120 * DAY and (not best or p["at"] > best["at"]):
            best = p
    return best


def _mine_save(root, mine, link, now):
    if mine.get("impressions") is not None or mine.get("ctr") is not None:
        _w(D(MINE_DIR, root, time.strftime("%Y-%m-%d", time.localtime(now)) + ".json"), {"at": now, "input": link, "mine": mine})


def studio_read(mine, prev=None):
    """the member's own Studio numbers (Rona's rule 1, measured directly), CALIBRATED: CTR against the normal band for this many
    impressions (CTR_SCALE) and against the channel's own CTR (ctr_channel), never MILKED on a video with STRONG views / revenue, a
    rising impressions trend across two dated pastes (prev) cancels a Studio-only MILKED; AVD read against the length (AVD_SCALE).
    -> {sat (None = info), why, measured, threshold, milked, ctr_level, band, strong, trend, avd_level} or None (nothing to judge)"""
    mine = mine or {}
    imp, ctr, views = mine.get("impressions"), mine.get("ctr"), mine.get("views")
    derived = False
    if ctr is None and imp and views:
        ctr = round(views / imp * 100, 2); derived = True
    if imp is None and ctr is None:
        return None
    lo, hi, milk = _band_of(imp)[1:]
    cc = mine.get("ctr_channel")
    rev = mine.get("revenue") if mine.get("revenue") is not None else (round(views * mine["rpm"] / 1000) if views and mine.get("rpm") else None)
    strong = bool((views or 0) >= STRONG_VIEWS or (rev or 0) >= STRONG_REVENUE)
    trend = None
    pm = (prev or {}).get("mine") or {}
    if imp and ctr is not None and pm.get("impressions") and (pm.get("ctr") or (pm.get("views") and pm["impressions"])):
        pctr = pm.get("ctr") or round(pm["views"] / pm["impressions"] * 100, 2)
        g, c = imp / pm["impressions"], ctr / pctr if pctr else 1
        # falling = the views from impressions (CTR) dropped; impressions that grew little with the CTR holding / rising = flat
        trend = {"since": time.strftime("%Y-%m-%d", time.localtime(prev["at"])), "imp_growth": round(g, 2), "ctr_change": round(c, 2),
                 "prev": {"impressions": pm["impressions"], "ctr": pctr},
                 "reading": "falling" if c < 0.85 else "rising" if g >= 1.2 else "flat"}
    meas = " · ".join(x for x in [
        f"{imp:,} impressions" if imp is not None else "", f"CTR {ctr:g} %{' (views / impressions)' if derived else ''}" if ctr is not None else "",
        f"your channel's CTR {cc:g} %" if cc is not None else "", f"{views:,} views" if views is not None else "",
        f"AVD {mine['avd']:g} %" if mine.get("avd") is not None else "", f"AVD {_mmss(mine['avd_min'])}" if mine.get("avd_min") is not None else "",
        f"{_mmss(mine['length'])} long" if mine.get("length") else "", f"${rev:,.0f} revenue" if rev is not None else "",
        (f"since {trend['since']}: impressions x{trend['imp_growth']}, CTR x{trend['ctr_change']}" if trend else "")] if x)
    scale = (f"{BAND_LABEL[CTR_SCALE.index(_band_of(imp))]} impressions" if imp is not None else "impressions unknown (add them: the band depends on them)")
    thr = (f"impressions >= 10k + CTR under ~{milk:g} % at {scale} (normal there ~{lo:g}-{hi:g} %) = milked; never on a video with "
           f"{fmt(STRONG_VIEWS)}+ views or ${STRONG_REVENUE:,}+ revenue (scale table CTR_SCALE: our proposal from the study's Studio screens)")
    out = {"measured": meas, "threshold": thr, "band": [lo, hi, milk], "strong": strong, "trend": trend, "milked": False, "ctr_level": None,
           "revenue": rev, "ctr": ctr}
    if imp is not None and imp < 1000:
        out.update(sat=None, why="YouTube barely shows your videos yet - not a CTR question. Post the 15-video test before judging (Steffen); "
                                 "with zero impressions, re-post on another channel.")
    elif ctr is None:
        return None
    elif imp is None:
        # impressions unknown: the normal CTR depends on them (4-8 % under 100k, 2-4 % at 10M+), so never MILKED and never the
        # under-100k floor - only "fine at any scale" or "add impressions"
        rel = ctr / cc if cc and cc >= CTR_SCALE[-1][3] else None
        top_lo, wide_lo, wide_hi = CTR_SCALE[0][1], CTR_SCALE[-1][1], CTR_SCALE[-1][2]
        add = " Add your impressions (impressions=..): the normal CTR depends on them."
        if ctr >= top_lo or (rel is not None and rel >= 0.9):
            lvl, sat = "ok", (15 if ctr >= top_lo else 28)
            why = (f"CTR {ctr:g} % is normal at any number of impressions" + (f" (your channel's average is {cc:g} %)" if cc is not None else "") +
                   " - the format still works for you." + add)
        elif ctr >= wide_lo:
            lvl, sat = "unknown", None
            why = (f"CTR {ctr:g} % can be normal (10M+ impressions: ~{wide_lo:g}-{wide_hi:g} %) or low (under 100k: ~{top_lo:g}-{CTR_SCALE[0][2]:g} %) - "
                   "not judged without impressions (never MILKED from a CTR alone)." + add)
        else:
            lvl, sat = "below", 45
            why = (f"CTR {ctr:g} % is under the normal range even for 10M+ impressions (~{wide_lo:g}-{wide_hi:g} %) - test new packaging "
                   "(thumbnail, title); not MILKED without impressions." + add)
        out["band"] = None
        out["threshold"] = (f"impressions unknown: no band, never MILKED (normal CTR runs ~{wide_lo:g} % at 10M+ to ~{CTR_SCALE[0][2]:g} % under "
                            "100k impressions; scale table CTR_SCALE: our proposal from the study's Studio screens)")
        out.update(sat=sat, why=why, ctr_level=lvl)
    else:
        high = imp >= 10_000
        # the channel's own CTR only vouches for a video when it is not under the milked floor itself (a channel average of 1.6 % at
        # 400k impressions is no proof that 1.5 % is "normal": the whole channel is under the floor)
        cc_ok = cc is not None and cc >= milk
        rel = ctr / cc if cc_ok else None
        win = (f" {fmt(views)} views" + (f" and ${rev:,.0f}" if rev is not None else "") + " = a winner: judge a video by its views first."
               if strong else "")
        at = f"for {fmt(imp)} impressions"
        if ctr >= lo or (rel is not None and rel >= 0.9):
            lvl = "ok"
            sat = 15 if (ctr >= (lo + hi) / 2 or (rel is not None and rel >= 1)) else 28
            why = (f"CTR {ctr:g} % is normal {at} (expected ~{lo:g}-{hi:g} %" + (f"; your channel's average is {cc:g} %" if cc is not None else "") +
                   ") - the format still works for you; low views = reach, not the format." + win)
        elif ctr >= milk or (rel is not None and rel >= 0.7):
            lvl, sat = "below", 45
            why = (f"CTR {ctr:g} % is under the usual ~{lo:g}-{hi:g} % {at}" + (f" and your channel's {cc:g} %" if cc is not None else "") +
                   " - test new packaging (thumbnail, title) before blaming the niche." + win)
        else:
            lvl = "low"
            if not high:
                sat, why = 70, f"CTR is low ({ctr:g} %) on still-few impressions - an early sign the packaging no longer pulls."
            elif strong:
                sat, why = 40, (f"CTR {ctr:g} % is low even for this scale (~{lo:g}-{hi:g} % is normal {at}), but the video is a winner (" +
                                (f"{fmt(views)} views" if views else "") + (", " if views and rev is not None else "") +
                                (f"${rev:,.0f}" if rev is not None else "") + "): weak packaging on a strong topic - test thumbnails and titles, "
                                "keep the niche (not milked: judge a video by its views first).")
            elif trend and trend["reading"] == "rising":
                sat, why = 50, (f"CTR {ctr:g} % is low for {fmt(imp) if imp else '?'} impressions, but since {trend['since']} the impressions grew "
                                f"x{trend['imp_growth']} with the CTR holding (x{trend['ctr_change']}) - YouTube is still widening the audience, "
                                "not milked yet. Paste again in 1-2 weeks.")
            else:
                sat, out["milked"] = 92, True
                why = (f"Impressions high ({fmt(imp) if imp else '?'}) but CTR low ({ctr:g} %, under ~{milk:g} % even at this scale where "
                       f"~{lo:g}-{hi:g} % is normal): viewers no longer want this format - it has been milked (Rona's rule 1)." +
                       (f" Your channel's average CTR ({cc:g} %) is under that floor too: the whole channel's packaging / format is tired, "
                        "not just this video." if cc is not None and not cc_ok else "") +
                       (f" Since {trend['since']} the CTR fell x{trend['ctr_change']} (impressions x{trend['imp_growth']}) - confirmed."
                        if trend and trend["reading"] == "falling" else
                        f" Since {trend['since']} the CTR did not fall (x{trend['ctr_change']}, impressions x{trend['imp_growth']}) - not "
                        "confirmed yet: paste again in 1-2 weeks (a falling CTR confirms it)." if trend else
                        " Paste your numbers again in 1-2 weeks: falling views from impressions confirm it."))
        out.update(sat=sat, why=why, ctr_level=lvl)
    alvl, atext = _avd_read(mine)
    out["avd_level"] = alvl
    out["why"] += atext
    return out


def _sat_score(ev, mine):
    """every criterion -> number + reading + why; the weighted saturation score; the verdict"""
    mode, rows, pool, now = ev["mode"], ev["rows"], ev["pool"], ev["now"]
    long_ = mode != "shorts"
    ded = [r for r in rows if r["dedicated"]] or rows
    fmt_n = len([r for r in rows if r["dedicated"] and not r["seed"]])       # format channels besides the link's own
    seed_vid = ev.get("seed_vid")
    url_v = lambda i: f"https://youtu.be/{i}" if long_ else f"https://youtube.com/shorts/{i}"
    crit = []

    def add(cid, rule, src, measured, threshold, sat, why, evidence=None, status=None):
        st = status or ("info" if sat is None else "pass" if sat < 35 else "warn" if sat < 60 else "fail")
        crit.append({"id": cid, "rule": rule, "src": src, "measured": measured, "threshold": threshold, "sat": sat, "status": st,
                     "weight": SAT_W.get(cid, 0), "why": why, "evidence": evidence or []})

    # ---- Rona 2: channels under 500 subs getting 1k+ views (last 90 days)
    by_cid = {}
    for e in pool.values():
        if e.get("cid"):
            by_cid.setdefault(e["cid"], []).append(e)
    win1k = []
    for r in rows:
        hits = [e for e in by_cid.get(r["cid"], []) if (e.get("views") or 0) >= 1000 and (not e.get("ts") or now - e["ts"] <= 90 * DAY)]
        if hits or (r["dedicated"] and r["has1k_list"]):
            best = max(hits, key=lambda e: e["views"]) if hits else None
            if r.get("best90") and r["best90"]["views"] >= 1000 and (not best or r["best90"]["views"] > (best["views"] or 0)):
                best = r["best90"]                    # its own list shows a bigger recent upload (e.g. a collaboration) than the search did
            win1k.append((r, best))
    win1k = [x for x in win1k if x[0]["subs"] is not None]   # hidden subscriber counts can't answer rule 2
    a500 = [x for x in win1k if x[0]["subs"] < 500]; a5k = [x for x in win1k if x[0]["subs"] < 5000]
    undated = [x for x in a5k if not x[1] and not x[0]["has1k_dated"]]
    small_seen = [r for r in rows if r["subs"] is not None and r["subs"] < 500]
    unchecked = len([c for c, es in by_cid.items() if c not in {r["cid"] for r in rows}
                     and any((e.get("views") or 0) >= 1000 and (not e.get("ts") or now - e["ts"] <= 90 * DAY) for e in es)])
    ev_small = [{"label": f"{(r['name'] or '?')[:30]} ({fmt(r['subs'])} subs)", "url": url_v(b["id"]) if b else r["url"],
                 "note": f"{fmt(b['views'])} views: {(b['title'] or '')[:60]}" if b else f"median {fmt(r['med'])}"} for r, b in (a500 or a5k)[:4]]
    if not win1k:
        sat, why = 70, "Nobody in the sample got 1,000+ views on this format in the last 90 days - no proof that anyone, big or small, gets views now."
    else:
        smallest = min(x[0]["subs"] for x in win1k)
        if len(a500) >= 2 and len(a500) / len(win1k) >= 0.15:
            sat, why = 8, f"Yes - {len(a500)} channels under 500 subscribers got 1k+ views: new channels stand a chance (Rona's rule 2)."
        elif len(a500) >= 2:
            sat, why = 22, f"Yes - {len(a500)} channels under 500 subscribers got 1k+ views, though most views still go to bigger channels."
        elif len(a500) == 1:
            sat, why = 40, "Only one channel under 500 subscribers got 1k+ views - possible, but it may be luck, not a pattern."
        elif len(a5k) >= 2:
            sat, why = 50, f"No channel under 500 subs, but {len(a5k)} under 5k got 1k+ views: a new channel needs a few good uploads first."
        elif len(a5k) == 1:
            sat, why = 65, "Only one channel under 5k subs got 1k+ views - mostly established channels get the views."
        else:
            sat, why = 88 if smallest >= 50_000 else 78, f"Only big channels get views (the smallest with a 1k+ video has {fmt(smallest)} subs) - new channels won't (Rona's rule 2)."
        if small_seen and not a500 and len(small_seen) >= 2:
            why += f" {len(small_seen)} channels under 500 subs are here and get nothing."
        if undated:
            why += f" ({len(undated)} small channel(s) counted from the latest 15 Shorts - their dates could not be read.)"
    add("rona2", "Small channels get views (Rona's rule 2)", "Rona",
        f"{len(a500)} under 500 subs · {len(a5k)} under 5k · of {len(win1k)} channels with a 1k+ video (90 d" +
        ("; Shorts lists carry no dates: channels under 5k subs are dated from the watch page of their newest 1k+ Short, bigger ones = "
         "their latest 15 Shorts" if not long_ else "") + ")" +
        (f" = {round(100 * len(a500) / len(win1k))} %" if win1k else "") + (f" · {unchecked} more not checked (cap)" if unchecked else ""),
        "channels under 500 subs with 1k+ views: yes = new channels stand a chance; only big channels = they won't", sat, why, ev_small)

    # ---- Rona 1 (public proxy): the format's recent uploads vs its earlier hits / vs channel medians
    parts, notes = [], []
    rr_rows = [r for r in ded if r["ratio"] is not None]
    if len(rr_rows) >= 2:
        rat = [r["ratio"] for r in rr_rows]
        mr = round(_median(rat), 2); down = sum(1 for x in rat if x < 0.5)
        pn = sorted(r["prev_n"] for r in rr_rows)
        parts.append((0.45, _band(mr, [0.4, 0.6, 0.9], [85, 65, 40, 15])))
        notes.append(f"latest 10 uploads vs the {pn[0] if pn[0] == pn[-1] else f'{pn[0]}-{pn[-1]}'} before: median {mr}x over {len(rat)} "
                     f"format channels ({down} below 0.5x)")
    if long_:
        rec = [x for r in ded for d, x, i in r["xs"] if 7 <= d <= 90 and i != seed_vid]
        old = [x for r in ded for d, x, i in r["xs"] if 90 < d <= 365 and i != seed_vid]
        if len(rec) >= 8 and len(old) >= 8:
            rr = sum(1 for x in rec if x >= 2) / len(rec); ro = sum(1 for x in old if x >= 2) / len(old)
            q = rr / max(ro, 0.01)
            parts.append((0.25, 80 if (ro >= 0.12 and q < 0.35) else 55 if q < 0.7 else 20))
            notes.append(f"outlier rate (2x+ the channel median): {round(100 * rr)} % of uploads 1-3 months old vs {round(100 * ro)} % 3-12 months old")
    else:
        rec = [x for r in ded for i, x, v in r["xs"] if i < 15 and v != seed_vid]
        old = [x for r in ded for i, x, v in r["xs"] if 15 <= i < 48 and v != seed_vid]
        if len(rec) >= 8 and len(old) >= 8:
            rr = sum(1 for x in rec if x >= 2) / len(rec); ro = sum(1 for x in old if x >= 2) / len(old)
            q = rr / max(ro, 0.01)
            parts.append((0.25, 80 if (ro >= 0.12 and q < 0.35) else 55 if q < 0.7 else 20))
            notes.append(f"outlier rate: {round(100 * rr)} % of the latest 15 Shorts vs {round(100 * ro)} % of the {len(old)} older ones listed")
    earlier_hits, earlier_ev = 0, []
    if long_:                                         # this year's best videos of the format vs its hits that are really older than a year

        def cap2(es):                                 # max 2 per channel: one channel's run is not "the format"
            out, per = [], Counter()
            for e in sorted(es, key=lambda e: -(e.get("views") or 0)):
                k = e.get("cid") or e.get("channel") or e["id"]
                if per[k] < 2:
                    per[k] += 1; out.append(e)
            return out
        yr_all = ev["by_label"].get("this year", [])
        yr_ids = {e["id"] for e in yr_all}
        yr_t = cap2([e for e in yr_all if e["id"] != seed_vid and (not e.get("ts") or now - e["ts"] >= 14 * DAY)])[:10]
        at_t = cap2([e for e in ev["by_label"].get("all time", []) if e["id"] != seed_vid and e["id"] not in yr_ids
                     and e.get("ts") and now - e["ts"] >= 360 * DAY])[:10]
        yr, at = [e["views"] or 0 for e in yr_t], [e["views"] or 0 for e in at_t]
        if len(yr) >= 4 and len(at) >= 4 and _median(at):
            earlier_hits = _median(at); hr = round(_median(yr) / earlier_hits, 2)
            parts.append((0.30, _band(hr, [0.1, 0.25, 0.5], [88, 70, 45, 15])))
            notes.append(f"top hits this year {fmt(_median(yr))} vs the format's hits older than a year {fmt(earlier_hits)} ({hr}x; max 2 per channel)")
        earlier_ev = [{"id": e["id"], "title": e.get("title"), "views": e.get("views")} for e in at_t[:2]]
    else:                                             # Shorts: per format channel, its best of the latest 15 vs its best before (lists are newest first)
        per = []
        for r in ded:
            if r["seed"]:
                continue
            ok = [(k, v) for k, (i, v) in enumerate(r["sv"]) if i != seed_vid and not (r["med"] and v > 10 * r["med"])]
            rv = sorted([v for k, v in ok if k < 15], reverse=True); ov = sorted([v for k, v in ok if 15 <= k < 48], reverse=True)
            if len(rv) >= 5 and len(ov) >= 8 and _median(ov[:3]):
                per.append((r, _median(rv[:3]) / _median(ov[:3]), _median(ov[:3])))
        if len(per) >= 3:
            hr = round(_median([x[1] for x in per]), 2); earlier_hits = _median([x[2] for x in per])
            parts.append((0.30, _band(hr, [0.1, 0.25, 0.5], [88, 70, 45, 15])))
            notes.append(f"each format channel's best 3 of its latest 15 Shorts vs its best 3 before: median {hr}x over {len(per)} channels "
                         "(your link's video and one-off spikes over 10x a channel's median left out)")
        earlier_ev = sorted([e for r in ded if not r["seed"] for e in r["old_best"] if e["id"] != seed_vid], key=lambda e: -(e["views"] or 0))[:2]
    d1 = round(sum(w * s for w, s in parts) / sum(w for w, _ in parts)) if parts else None
    big_before = earlier_hits >= (100_000 if long_ else 1_000_000)
    add("rona1", "Format milked? recent uploads vs earlier hits (Rona's rule 1, public proxy)", "Rona",
        " · ".join(notes) or "not enough uploads with dates", "recent uploads far below the format's earlier hits / the channels' medians = milked",
        d1, ("Recent uploads of this format get far fewer views than its earlier hits - viewers are tiring of it." if (d1 or 0) >= 65 else
             "Views of new uploads are sliding against the earlier ones - the format is softening." if (d1 or 0) >= 40 else
             "New uploads still hold the level of the earlier ones - the format is not tired.") if d1 is not None else
        "Not enough dated uploads to see a trend (impressions and CTR are only in the member's own Studio).",
        [{"label": "earlier hit", "url": url_v(e["id"]), "note": f"{fmt(e['views'])}: {(e['title'] or '')[:60]}"} for e in earlier_ev] +
        [{"label": "now", "url": r["url"], "note": f"{(r['name'] or '?')[:28]}: latest 10 = {r['ratio']}x the {r['prev_n']} before"} for r in
         sorted([r for r in ded if r["ratio"] is not None and r["ratio"] < 0.5], key=lambda r: r["ratio"])[:2]])

    # ---- Rona 1b: copycats (near-identical titles across channels) + re-posts of the link's own title
    cc, rp = ev["copycats"], ev.get("reposts") or []
    rp_sat = 0 if len(rp) < 3 else 55 if len(rp) < 6 else 75 if len(rp) < 10 else 85
    if cc["channels"] >= 4 or rp_sat:
        sat_cc = (_band(cc["share"], [0.25, 0.5], [15, 50, 80]) + (10 if cc["biggest"] >= 5 else 0)) if cc["channels"] >= 4 else 15
        sat = min(95, max(sat_cc, rp_sat))
        add("rona1b", "Copycats: the same title formula + topic words on different channels (Rona 1 + Jake Thomas)", "Rona",
            (f"{cc['copy_channels']} of {cc['channels']} channels ({round(100 * cc['share'])} %) have a title that matches another channel's "
             f"on words beyond the niche's own ({', '.join(cc.get('dropped') or []) or '-'}); the most-copied one is on {cc['biggest']} channels"
             if cc["channels"] >= 4 else f"only {cc['channels']} channels with titles in the sample") +
            (f" · {len(rp)} other channel(s) posted your link's title almost word for word" if rp else ""),
            "< 25 % varied · 25-50 % crowded · > 50 % copy-saturated; 3+ re-posts of the same title = copied (thresholds: our proposal)", sat,
            (f"{len(rp)} other channels re-post this exact video under the same title - the clearest sign of copy saturation (Jake Thomas)."
             if rp_sat >= sat_cc and rp_sat else
             "Channels clone each other's title formula and subjects - the audience has seen this packaging many times." if sat >= 50 else
             "Titles are still varied - channels are not cloning each other yet."),
            [{"label": f"{len({x['cid'] for x in g})} channels", "url": url_v(g[0]["id"]) if g[0].get("id") else f"https://www.youtube.com/channel/{g[0]['cid']}",
              "note": " | ".join((x["title"] or "")[:45] for x in g[:3])} for g in cc["clusters"][:3]] +
            [{"label": "re-post", "url": url_v(e["id"]), "note": f"{(e.get('channel') or '?')[:24]}: {(e.get('title') or '')[:55]}"} for e in rp[:2]])
    else:
        add("rona1b", "Copycats: near-identical titles (Rona 1 + Jake Thomas)", "Rona", f"only {cc['channels']} channels with titles", "needs 4+ channels", None,
            "Too few channels to judge copying.")

    # ---- Rona 3: leaked (niche-reveal / faceless-niche videos naming it; X)
    lk = ev["leak"]; recent = [e for e in lk if e.get("ts") and now - e["ts"] <= 180 * DAY]
    yr_lk = [e for e in lk if not e.get("ts") or now - e["ts"] <= 365 * DAY]
    br = [e for e in ev.get("leak_broad") or [] if not e.get("ts") or now - e["ts"] <= 365 * DAY]
    wave = ev["copy_wave"]
    if not lk:
        sat = 22 if len(br) >= 3 else 10
    elif len(recent) >= 3 or any((e["views"] or 0) >= 100_000 for e in yr_lk):
        sat = 82
    elif recent:
        sat = 58
    else:
        sat = 30
    if wave >= 3:
        sat = max(sat, 55)
    if mine.get("x"):
        sat = max(sat, 75)
    add("rona3", "Leaked? niche-reveal videos + X (Rona's rule 3)", "Rona",
        f"{len(lk)} guru / niche-reveal video(s) name this niche ({len(recent)} in the last 6 months" +
        (f", best {fmt(max(e['views'] or 0 for e in lk))} views" if lk else "") + f"), {len(br)} more its broad category this year" +
        (f" (matched on: {', '.join(ev.get('leak_words') or [])})" if ev.get("leak_words") else "") + " · "
        f"{wave} format channel(s) started in the last 90 days · " +
        ("X: you saw it revealed there" if mine.get("x") else "X not checked (X search needs a login; never scraped)"),
        "revealed on X / in niche-reveal videos = saturates faster", sat,
        ("It has been revealed - expect copy channels to keep arriving." if (sat >= 58 and lk) or mine.get("x") else
         f"{wave} new format channels started in the last 90 days - a copy wave is under way." if sat >= 55 else
         (f"{'One older reveal' if len(lk) == 1 else str(len(lk)) + ' older reveals'} (none in the last 6 months) - watch for copies.") if sat >= 30 else
         "No niche-reveal video names this niche on YouTube (titles only)" + (", but gurus push its broad category." if len(br) >= 3 else ".")),
        [{"label": "reveal", "url": f"https://youtu.be/{e['id']}", "note": f"{fmt(e['views'])}: {(e['title'] or '')[:60]}"} for e in
         sorted(lk, key=lambda e: -(e['views'] or 0))[:3]] +
        [{"label": "broad", "url": f"https://youtu.be/{e['id']}", "note": f"{fmt(e['views'])}: {(e['title'] or '')[:60]}"} for e in
         sorted(br, key=lambda e: -(e['views'] or 0))[:1 if lk else 2]])

    # ---- Steffen A1: fewer than 5 small channels, each with more views than subscribers
    floor = 3000 if long_ else 10000
    sw = [r for r in ded if r["subs"] is not None and r["subs"] < 100_000 and r["med"] >= max(r["subs"], floor)]
    add("steffen_a1", "Small channels out-earn their subscribers (Steffen A1)", "Steffen Miro",
        f"{len(sw)} channel(s) under 100k subs with median views >= subs (and >= {fmt(floor)})", "1-4 = open · 0 = unproven · 5+ = crowding",
        60 if not sw else 15 if len(sw) <= 4 else 55 if len(sw) <= 7 else 75,
        "No small channel gets more views than subscribers - demand is not beating supply." if not sw else
        f"{len(sw)} small channel(s) beat their own audience - demand > supply." if len(sw) <= 4 else
        f"{len(sw)} small channels already win here - it is crowding.",
        [{"label": f"{(r['name'] or '?')[:30]}", "url": r["url"], "note": f"{fmt(r['subs'])} subs, median {fmt(r['med'])}"} for r in sw[:3]])

    # ---- Steffen A2: no dedicated channel over 100k
    big = [r for r in ded if (r["subs"] or 0) >= 100_000]; giants = [r for r in ded if (r["subs"] or 0) >= 1_000_000]
    add("steffen_a2", "Dedicated channels over 100k / 1M subs (Steffen A2, Leo)", "Steffen Miro",
        f"{len(big)} dedicated channel(s) at 100k+, {len(giants)} at 1M+ (of {len(ded)} dedicated)", "0 = pass · 1-2 at 100k-1M = competitive · any 1M+ = saturated-leaning",
        10 if not big else 90 if len(giants) >= 2 else 78 if (giants or len(big) >= 3) else 45,
        "No established channel owns it yet." if not big else
        "Established channels own this format - YouTube already trusts them with this audience." if (giants or len(big) >= 3) else
        "One or two established channels - competitive, not closed.",
        [{"label": f"{(r['name'] or '?')[:30]}", "url": r["url"], "note": f"{fmt(r['subs'])} subs"} for r in sorted(big, key=lambda r: -r["subs"])[:3]])

    # ---- Steffen A3: small channels failing in the niche
    fmed, fbest = (1000, 10_000) if long_ else (2000, 50_000)
    small_ded = [r for r in ded if r["subs"] is not None and r["subs"] < 100_000 and r["n"] >= 10]
    fail = [r for r in small_ded if (r["last_up"] is None or r["last_up"] <= 90) and r["med"] < fmed and r["best"] < fbest]
    add("steffen_a3", "Small channels failing in it (Steffen A3)", "Steffen Miro",
        f"{len(fail)} failing (10+ uploads, active, median < {fmt(fmed)}, best < {fmt(fbest)}) vs {len(sw)} winning, of {len(small_ded)} small format channels",
        "0-1 = pass · 3+ or failing >= winning = red flag (definition: our proposal)",
        None if len(small_ded) < 2 else 15 if len(fail) <= 1 else 75 if (len(fail) >= 3 or len(fail) >= max(1, len(sw))) else 40,
        "Too few small channels with 10+ uploads to judge." if len(small_ded) < 2 else
        "Several small channels make this and get nothing - why would yours win?" if len(fail) >= 2 else "No pile of failing small channels.",
        [{"label": f"{(r['name'] or '?')[:30]}", "url": r["url"], "note": f"{r['n']} uploads, median {fmt(r['med'])}"} for r in fail[:3]])

    # ---- Steffen A4 / Leo: niche age = how long the format has worked: the oldest FORMAT start among channels that still get views
    vmin = 1000 if long_ else 5000
    aged = [r for r in ded if r.get("fmt_age_days") and r["med"] >= vmin]
    if aged:
        oldest = max(aged, key=lambda r: r["fmt_age_days"]); na = oldest["fmt_age_days"] / 30.4
        add("steffen_a4", "Niche age (Steffen A4, Leo: 2 years = rinsed)", "Steffen Miro",
            f"{'at least ' if oldest['fmt_age_lb'] else ''}{na:.0f} months since {(oldest['name'] or '?')[:30]} started this format "
            f"(its oldest on-niche upload listed{', dated from its watch page' if not long_ else ''}) · {wave} channel(s) under 90 days old",
            "< 6 months = pass · > 6 = late · > 12 = old · ~24 = rinsed", _band(na, [6, 12, 24], [10, 38, 62, 82]),
            f"The format has worked for {na:.0f}+ months - the dominant channels are set." if na >= 12 else
            "Still young." if na < 6 else "Getting older - the early window is closing.",
            [{"label": (oldest["name"] or "?")[:30], "url": url_v(oldest["fmt_start_id"]) if oldest.get("fmt_start_id") else oldest["url"],
              "note": f"first on-niche upload ~{oldest['fmt_age_days']} days ago, median {fmt(oldest['med'])}"}])
    else:
        add("steffen_a4", "Niche age (Steffen A4)", "Steffen Miro",
            "format start unknown" + (" (Shorts lists carry no dates and no format channel's oldest Short could be dated)" if not long_ else
                                      " (no dated on-niche upload on a channel with real views)"),
            "< 6 months = pass", None, "Not measured - a channel's own age says nothing about when it started this format.")

    # ---- Alex Christian B: view concentration (top 5 channels' share of the last 90 days' views)
    v90 = sorted([r["views90"] for r in ded if r["views90"]], reverse=True)
    win = "the last 90 days" if long_ else "each channel's latest 15 Shorts - Shorts lists carry no dates"
    if len(v90) >= 10:
        sh = sum(v90[:5]) / sum(v90); lo, hi = (0.5, 0.8) if len(v90) >= 20 else (0.6, 0.88)
        add("alex_b", "View concentration: top 5 channels' share of recent views (Alex Christian)", "Alex Christian",
            f"{round(100 * sh)} % of {fmt(sum(v90))} views ({win}) on {len(v90)} channels",
            f"< {int(lo * 100)} % spread · {int(lo * 100)}-{int(hi * 100)} % concentrated · > {int(hi * 100)} % owned",
            _band(sh, [lo, hi], [15, 45, 80]), "A few channels take nearly all the views." if sh >= hi else
            "Views are fairly concentrated." if sh >= lo else "Views are spread over many channels.")
    elif len(v90) >= 6:                               # 6-9 channels: a top-5 share is >= 55-83 % by construction - use the biggest one's share
        sh = v90[0] / sum(v90)
        add("alex_b", "View concentration: the biggest channel's share of recent views (Alex Christian)", "Alex Christian",
            f"the biggest channel takes {round(100 * sh)} % of {fmt(sum(v90))} views ({win}) on {len(v90)} channels (too few for a top-5 share)",
            "< 35 % spread · 35-60 % concentrated · > 60 % owned (our proposal)", _band(sh, [0.35, 0.6], [15, 45, 80]),
            "One channel takes most of the views." if sh >= 0.6 else "Views are fairly concentrated." if sh >= 0.35 else "Views are spread over the channels.")
    else:
        add("alex_b", "View concentration (Alex Christian)", "Alex Christian", f"{len(v90)} channels with recent views", "needs 6+", None, "Sample too small.")

    # ---- Alex Christian C: do the young channels keep up with the old ones?
    known = [r for r in ded if r["age_days"]]
    new = [r for r in known if r["age_days"] <= 365 and not (r["age_lb"] and r["age_days"] <= 365)]
    old = [r for r in known if r["age_days"] > 365]
    if len(old) >= 2:
        if not new:
            add("alex_c", "New channels (< 1 year) vs established ones (Alex Christian)", "Alex Christian", f"0 channels under 1 year (of {len(known)})",
                "new >= old = growing window · < 0.5x = closing", 72, "No channel under a year old in the sample - newcomers are not getting in.")
        else:
            rr = _median([r["med"] for r in new]) / max(1, _median([r["med"] for r in old]))
            add("alex_c", "New channels (< 1 year) vs established ones (Alex Christian)", "Alex Christian",
                f"{len(new)} new channels' median views = {'< 0.01' if rr < 0.01 else f'{rr:.2f}'}x the {len(old)} older ones' "
                f"({fmt(_median([r['med'] for r in new]))} vs {fmt(_median([r['med'] for r in old]))})", "new >= old = growing window · < 0.5x = closing",
                _band(rr, [0.5, 1.0], [68, 38, 12]), "New channels do as well as the old ones - the window is open." if rr >= 1 else
                "New channels get less than half of what the old ones get." if rr < 0.5 else "New channels are close behind.",
                [{"label": (r["name"] or "?")[:30], "url": r["url"], "note": f"{round(r['age_days'] / 30.4)} mo, median {fmt(r['med'])}"} for r in
                 sorted(new, key=lambda r: -r["med"])[:2]])
    elif len(new) >= 3:
        add("alex_c", "New channels (< 1 year) vs established ones (Alex Christian)", "Alex Christian",
            f"{len(new)} format channels under 1 year old, {len(old)} older" + (f", {len(known) - len(new) - len(old)} not dated" if len(known) > len(new) + len(old) else ""),
            "new >= old = growing window · < 0.5x = closing", 10,
            "Nearly every channel here is under a year old - a young niche where newcomers are the market.",
            [{"label": (r["name"] or "?")[:30], "url": r["url"], "note": f"{round(r['age_days'] / 30.4)} mo, median {fmt(r['med'])}"} for r in
             sorted(new, key=lambda r: -r["med"])[:2]])
    else:
        add("alex_c", "New vs established channels (Alex Christian)", "Alex Christian", f"{len(known)} channel(s) with a known age" +
            (" (Shorts lists carry no dates)" if not long_ else ""), "needs 2+ older channels", None, "Not measured.")

    # ---- Steffen B2: this exact topic made more than 3 times?
    tc = ev.get("topic_copies")
    if tc is not None:
        n30 = sum(1 for e in tc if e.get("ts") and now - e["ts"] <= 30 * DAY)
        add("steffen_b2", "This exact topic already made > 3 times? (Steffen B2)", "Steffen Miro",
            f"{len(tc)} other channel(s) made the same video ({n30} in the last 30 days)", "<= 3 = open topic · > 3 = needs a new angle",
            15 if len(tc) <= 3 else 55 if len(tc) <= 6 else 80,
            "The topic is still open." if len(tc) <= 3 else "This topic is done - the core viewers have seen it. Keep the niche, pick another subject or angle.",
            [{"label": (e.get("channel") or "?")[:30], "url": url_v(e["id"]), "note": f"{fmt(e['views'])}: {(e['title'] or '')[:55]}"} for e in tc[:3]])

    # ---- E: the member's own Studio numbers (Rona's rule 1, direct) - calibrated for the impressions scale + the video length (studio_read)
    sr = studio_read(mine, ev.get("mine_prev"))
    milked_studio = bool(sr and sr["milked"])
    if sr:
        add("studio", "Your Studio numbers (Rona's rule 1)", "Rona", sr["measured"], sr["threshold"], sr["sat"], sr["why"])

    crit.sort(key=lambda c: c["id"] != "studio")      # the member's own numbers = Rona's rule 1 measured directly: shown first
    # ---- score + verdict
    scored = [c for c in crit if c["sat"] is not None and c["weight"]]
    score = round(sum(c["sat"] * c["weight"] for c in scored) / sum(c["weight"] for c in scored)) if scored else 0
    mean = score
    demand = max([e.get("views") or 0 for lbl in ("this year", "all time", "shorts", "shorts feed", "this month") for e in ev["by_label"].get(lbl, [])] + [0])
    any_med = any(r["med"] >= (3000 if long_ else 10000) for r in rows)
    sat_of = lambda i: next((c["sat"] or 0 for c in crit if c["id"] == i), 0)
    locked = copying = False
    proxy_ok = fmt_n >= 4                             # the public proxy needs 4+ format channels besides the link's own (one viral Short is not a trend)
    if demand < (20_000 if long_ else 100_000) and not any_med:
        verdict = "UNPROVEN"
    elif milked_studio or (proxy_ok and ((sat_of("rona1") >= 65 and big_before) or (sat_of("rona1") >= 50 and sat_of("rona1b") >= 75))):
        verdict = "MILKED"
    elif score >= 60 or (sat_of("rona2") >= 65 and (sat_of("steffen_a2") >= 78 or sat_of("alex_c") >= 68)) or \
            (sat_of("rona2") >= 40 and sat_of("steffen_a2") >= 78 and (sat_of("alex_b") >= 80 or sat_of("alex_c") >= 68 or sat_of("steffen_a1") >= 60)):
        verdict = "SATURATED"                         # Rona 2: only established channels get views + they own it = new channels won't
        if score < 60:
            locked = True
    elif score >= 38:
        verdict = "EARLY-COMPETITIVE"
    elif sat_of("rona1b") >= 75 or ev["copy_wave"] >= 3:
        verdict = "EARLY-COMPETITIVE"; copying = True   # open, but channels already clone each other: the window is closing
    else:
        verdict = "OPEN"
    n_ch = len(rows); n_ded = len([r for r in rows if r["dedicated"]])
    conf = "high" if (n_ch >= 12 and n_ded >= 5 and len(pool) >= 50) else "medium" if (n_ch >= 6 and n_ded >= 2) else "low"
    why = None                                        # a rule-based verdict above the mean: raised to the verdict's floor (+5 at most),
    mech = lambda ids: round(sum(sat_of(i) * SAT_W[i] for i in ids) / max(1, sum(SAT_W[i] for i in ids if any(c["id"] == i and c["sat"] is not None for c in crit))))
    if locked:                                        # the text says why and gives the real average
        why = ("Raised to SATURATED: new channels hardly get views here and established channels own the format (Rona's rule 2) - "
               f"all readings average {mean}.")
        score = max(60, min(mech(["rona2", "steffen_a1", "steffen_a2", "alex_b", "alex_c"]), 65))
    elif copying:
        why = (f"Open by the numbers (average reading {mean}), but channels already clone each other ({round(100 * ev['copycats']['share'])} % share "
               f"near-identical titles, {ev['copy_wave']} new format channel(s) in 90 days) - early-competitive: enter fast with your own packaging.")
        score = max(score, 38)
    elif verdict == "MILKED" and score < 60:
        why = (f"MILKED although all readings average {mean}: " + ("your own CTR is low on high impressions (Rona's rule 1)." if milked_studio else
               "the format's new uploads fall far below its earlier hits and channels copy each other (Rona's rule 1, public proxy)."))
        score = max(60, min(mech(["rona1", "rona1b", "studio"]), 65))
    return crit, score, verdict, conf, demand, why, mean


REAL_PEOPLE = (r"\b(ronaldo|cr7|messi|neymar|mbapp[eé]|haaland|ronaldinho|zlatan|lebron|kobe bryant|ishowspeed|mr ?beast|mike tyson|tyson|"
               r"mcgregor|khabib|makhachev|elon musk|elon|trump|biden|obama|putin|zelensky|taylor swift|kanye|kardashian|tom holland|zendaya|"
               r"beyonc[eé]|rihanna|bieber|billie eilish|bad bunny|the rock|kim jong|usain bolt)\b")
LIKENESS_CUE = r"\bai\b|\ba\.i\.|in real life|\birl\b|deepfake|#edits?\b|\bedits?\b|\U0001F916"


def _sat_flags(ev, seed_v):
    """PLAYBOOK section 8 red flags on the sampled titles - shown under 'What to do' whatever the verdict"""
    titles = [t for r in ev["rows"] if r["dedicated"] or r["seed"] for t in r["titles"]] + [e.get("title") or "" for e in ev["pool"].values()]
    low = [t.lower() for t in titles if t]
    if not low:
        return []
    share = lambda rx: sum(1 for t in low if re.search(rx, t)) / len(low)
    out = []
    kw = " ".join((seed_v or {}).get("keywords") or []).lower()
    ppl = share(REAL_PEOPLE)
    if ppl >= 0.15 and (share(LIKENESS_CUE) >= 0.05 or re.search(r"\bedit\b|\bai\b", kw)):
        names = [n for n, _ in Counter(m.group(1) for t in low for m in re.finditer(REAL_PEOPLE, t)).most_common(4)]
        out.append(f"Real people's likeness: {round(100 * ppl)} % of the titles here put real people ({', '.join(n.title() for n in names)}) into AI / "
                   "edited clips - YouTube can demonetise it (reused / inauthentic content) and those people can file likeness or copyright "
                   "claims (strike risk). Use your own characters or licensed footage (PLAYBOOK 8).")
    if share(POLITICS) >= 0.1:
        out.append("Politics / news of the day: short-lived, often limited ads, strike-prone (PLAYBOOK 8) - build an evergreen catalogue instead.")
    if share(r"compilation|full episode|full movie|re-?upload|best moments|highlights|\bclips?\b") >= 0.2:
        out.append("Reused-content risk: compilations / clips of other people's footage get refused for monetisation unless you transform "
                   "them (your own narration, edit and story) (PLAYBOOK 8).")
    if share(r"\bkids?\b|nursery|for children|toddler") >= 0.2:
        out.append("Kids content: made-for-kids rules (no comments, low RPM) (PLAYBOOK 8).")
    return out


def _sat_checks(ev, vanished):
    """the study's niche checks (niche_checks) on the saturation sample: the format channels + the link's own channel; the ceiling from
    the views of each channel's uploads of the last 90 days (long-form only: Shorts lists carry no dates)"""
    rows, mode = ev["rows"], ev["mode"]
    use = [r for r in rows if r["dedicated"] or r["seed"]] or rows
    rk = ev["niche"].get("rpm") or "general"
    row = next((x for x in RPM if x[0] == rk), DEFAULT_RPM)
    ceiling = None
    peers = [r for r in use if (r["subs"] or 0) < 1_000_000 and r.get("views90")] if mode != "shorts" else []
    if peers:
        b = max(peers, key=lambda r: r["views90"])
        mult = 1.0 if b["lang"] in ("en", "?") else LANG_RPM.get(b["lang"], 0.5)
        mo = b["views90"] / 3
        ceiling = {"range": [round(mo * row[3] / 1000 * mult), round(mo * 1.6 * row[4] / 1000 * mult)], "channel": b["name"], "url": b["url"],
                   "basis": f"Estimate: the views of its uploads from the last 90 days / 3 x the {row[1].split(' / ')[0].lower()} RPM "
                            f"${row[3]}-{row[4]} per 1,000 views" + (f" x {mult} ({b['lang']})" if mult != 1 else "") + "."}
    chans = [{k: r.get(k) for k in ("cid", "name", "url", "subs", "med", "best", "n", "last_up", "one_hit", "stopped", "outliers", "lmed", "long30",
                                     "dedicated", "seed")} for r in use]
    words = set(ev["niche"].get("core") or []) | set(_ctoks((ev["niche"].get("family") or {}).get("q") or ""))
    return niche_checks(chans, mode, ceiling, vanished, rk, scope="link", niche_words=words, base_titles=[t for r in use for t in r.get("titles") or []])


NOUN_TPL = {"explained", "entire history of", "dark truth", "could you survive", "rise and fall", "for sleep", "story of", "evolution / timeline",
            "mystery", "facts", "size / scale"}   # templates where ANY noun subject reads right ("What did [X] really do?" needs people)
NOT_NOUN = set("""always never ever wins win won winning changed became become got gets tried tries is was were are has had have
higher taller bigger better faster stronger longer more less most least cooked jumped can could will would should must every each
really actually just still even almost unreal insane""".split())
COUNTRY_ANY = (r"\b(usa|america|american|canada|canadian|australia|australian|uk|britain|british|england|english|germany|german|france|"
               r"french|japan|japanese|china|chinese|korea|korean|india|indian|russia|russian|mexico|mexican|brazil|brazilian|italy|italian|"
               r"spain|spanish|ireland|irish|sweden|swedish|norway|norwegian|egypt|egyptian|rome|roman|greece|greek|africa|african|europe|"
               r"european|turkey|turkish|iran|israel|ukraine|poland|dutch|netherlands|switzerland|swiss|scotland|scottish|viking)\b")


def _clean_subject(subj, pre):
    """only a clean noun phrase may fill a title template: 1-3 words, after of / about / the / inside ..., no shouting caps, no verbs or
    adverbs ('Patience Always Wins', 'Higher', 'CHEETAH' are not subjects)"""
    ws = (subj or "").split()
    if not 1 <= len(ws) <= 3 or pre not in ("of", "about", "before", "after", "inside", "behind", "the", "in", "on", "under"):
        return False
    if re.search(REAL_PEOPLE, subj.lower()):
        return False                                  # never a template title on a real person's likeness (PLAYBOOK 8)
    for w in ws:
        lw = w.lower().strip("'")
        if (w.isupper() and len(w) > 4) or lw in NOT_NOUN or lw.endswith("ly") or not re.fullmatch(r"[a-z][a-z'-]*", lw):
            return False                              # shouting caps, verbs / adverbs, hashtag-like tokens ('cr7', 'worldcup2026')
    if len(ws) > 1 and len({w[0].isupper() for w in ws}) > 1:
        return False                                  # 'Rock cr7 worldcup': a mixed-case run is a tag list, not a name
    return True


def _family_wins(key, mode, skip):
    """title families of the OUTLIERS (2x+ their channel's median, real views) on channels of the same RPM key and format that this PC
    read earlier (the cache - no request), outside this sample: the formats that win elsewhere for this audience"""
    cnt, n_out, chans, seen, spread = Counter(), 0, 0, set(skip), {}
    floor = 50_000 if mode == "shorts" else 10_000
    want = "shorts" if mode == "shorts" else "videos"
    for sub in ("channels", "light"):
        d = os.path.join(CACHE, sub)
        for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            m = re.match(r"(UC[A-Za-z0-9_-]{22})", f)
            if not m or m.group(1) in seen or (sub == "light" and not f.endswith(f"-{want}.json")):
                continue
            c = _j(os.path.join(d, f))
            if not c:
                continue
            lst = [x for x in c.get(want) or [] if x.get("views") and (want == "shorts" or (x.get("dur") or 0) >= 61 or x.get("dur") is None)]
            if len(lst) < 10:
                continue
            titles = [x.get("title") or "" for x in lst[:40]]
            if rpm_for(" ".join([c.get("name") or "", c.get("keywords") or ""] + titles))["key"] != key:
                continue
            seen.add(m.group(1)); chans += 1
            med = _median([x["views"] for x in lst[:40]])
            for x in lst[:48]:
                if x["views"] >= max(2 * med, floor):
                    n_out += 1
                    tl = (x.get("title") or "").lower()
                    for nm, rx, _, _ in FAMILIES:
                        if re.search(rx, tl):
                            cnt[nm] += 1; spread.setdefault(nm, set()).add(m.group(1))
    # a family counts only when it wins on 3+ channels (one channel's run of "I survived..." titles is not a format)
    return {nm: k / n_out for nm, k in cnt.items() if len(spread.get(nm, ())) >= 3} if n_out else {}, n_out, chans


def _sat_ideas(ev, verdict):
    """3 packaging changes from the outliers (Rona: stay in the niche, change the packaging) - formats that win elsewhere for this
    audience, subjects from on-niche outliers of format channels, a language / country bend; example titles only from clean noun subjects
    (Claude writes real titles from prompt.md)"""
    rows, niche, pool = ev["rows"], ev["niche"], ev["pool"]
    titles = [e.get("title") or "" for e in pool.values()] + [t for r in rows if r["dedicated"] for t in r["titles"]]
    core = set(niche["core"]); frx = (niche.get("family") or {}).get("rx")
    on = lambda t: bool(core & set(_ctoks(t))) or bool(frx and re.search(frx, (t or "").lower()))
    vfloor = 100_000 if ev["mode"] == "shorts" else 10_000      # a 34x outlier at 275 views proves nothing
    outs = [dict(o, subs=r["subs"], cname=r["name"]) for r in rows if r["dedicated"] for o in r["outliers"]
            if (o.get("x") or 0) >= 2.5 and (o.get("views") or 0) >= vfloor and on(o.get("title"))]
    outs.sort(key=lambda o: -((o["x"] or 0) * (1.6 if (o["subs"] or 0) < 100_000 else 1) * (1.4 if (o.get("days") or 999) <= 180 else 1)))
    ideas = []
    fams = _families(titles)
    dom = fams[0] if fams and fams[0]["share"] >= 0.2 else None
    share = {f["name"]: f["share"] for f in fams}
    rk = Counter(r["rpm"] for r in rows if r["dedicated"]).most_common(1)
    key = rk[0][0] if rk else (niche.get("rpm") or "general")
    cover = {}                                        # stem -> channels whose titles use it (a rare stem = an under-covered subject)
    for e in pool.values():
        for s in set(_ctoks(e.get("title"))):
            cover.setdefault(s, set()).add(e.get("cid"))
    for r in rows:
        for t in r["titles"]:
            for s in set(_ctoks(t)):
                cover.setdefault(s, set()).add(r["cid"])

    def subject(title):
        """the subject of a title: the rarest run of content words, preferring what follows of / about / before ... ('Pangea') -> (words, pre)"""
        head = re.split(r"\s[|:–—-]\s|\s\|", title or "")[0]
        runs, cur, prev = [], [], ""
        for w in re.findall(r"[A-Za-z0-9']+", head):
            lw = w.lower().strip("'"); s = _stem(lw)
            good = s in {x for x, _ in _ctok_pairs(w)} and s not in core and lw not in HYPE
            if good:
                if not cur:
                    cur = [prev]
                cur.append(w)
            elif cur:
                runs.append(cur); cur = []
            prev = w.lower()
        if cur:
            runs.append(cur)
        best, bs = None, -1
        for rn in runs:
            pre, ws = rn[0], rn[1:][:3]
            rar = statistics.mean(1 / max(1, len(cover.get(_stem(w.lower()), ()))) for w in ws)
            if rar < 0.25 or any(w.lower() in FORMATISH for w in ws):
                continue                              # words most channels use ("explained", "facts") are the format, not a subject
            sc_ = rar + (0.5 if pre in ("of", "about", "before", "after", "inside", "behind", "on", "in", "the") else 0) + 0.1 * len(ws)
            if sc_ > bs:
                best, bs = (" ".join(ws), pre), sc_
        return best or (None, None)
    tmpl = {f[0]: f[2] for f in FAMILIES}
    # 1. new format: a title family that wins on OTHER channels of this audience (same RPM key + format) and is rare here
    wins, n_out, n_ch = _family_wins(key, ev["mode"], {r["cid"] for r in rows})
    gap, src = [], None
    if n_out >= 8 and n_ch >= 3:
        gap = [nm for nm, s in sorted(wins.items(), key=lambda x: -x[1]) if s >= 0.1 and share.get(nm, 0) <= 0.06 and (not dom or nm != dom["name"])][:2]
        src = "wins"
    if not gap and key in FAMILY_FIT:                 # the curated fit for this RPM key (never a default list for every niche)
        gap = [nm for nm in FAMILY_FIT[key] if share.get(nm, 0) <= 0.06 and (not dom or nm != dom["name"])][:2]
        src = "fit"
    if gap:
        subs_ = [(x, subject(x["title"])) for x in outs[:8]]
        subs_ = [(x, sj) for x, sj in subs_ if sj[0] and _clean_subject(*sj)]
        o, (subj, _) = subs_[0] if subs_ else (None, (None, None))
        ex = [tmpl[gap[0]].replace("[X]", subj).replace("[Y]", "its rival")] if (subj and gap[0] in NOUN_TPL) else []
        why_g = (f"\"{tmpl[gap[0]]}\" wins on other {RPM_LABEL.get(key, key)} channels this PC read ({round(100 * wins.get(gap[0], 0))} % of "
                 f"their outliers, {n_ch} channels)" if src == "wins" else f"\"{tmpl[gap[0]]}\" fits this audience")
        ideas.append({"kind": "new format", "title": f"Same subjects, new format: {' / '.join(gap)}",
                      "text": (f"{round(100 * dom['share'])} % of the titles here are \"{dom['name']}\" - that packaging is what the audience has seen. " if dom else "") +
                              f"{why_g} but only {round(100 * share.get(gap[0], 0))} % of the titles here use it" +
                              (f"; \"{tmpl[gap[1]]}\" is another one" if len(gap) > 1 else "") + "." +
                              (f" Subject taken from the outlier \"{(o['title'] or '')[:70]}\" ({o['x']}x on {fmt(o['subs'])} subs)." if o else
                               " Example titles: ask Claude (prompt.md) - no outlier subject here is a clean noun to drop into a template."),
                      "examples": ex})
    # 2. new subject angle: an on-niche outlier subject that few channels cover
    best = None
    for o in ([x for x in outs if x.get("days") is None or x["days"] <= 365] or outs)[:12]:   # recent outliers prove TODAY's demand
        st = [s for s in _ctoks(o["title"]) if s not in core]
        if not st or not subject(o["title"])[0]:
            continue
        k = min(len(cover.get(s, set())) for s in st)
        if best is None or (k, -(o["x"] or 0)) < (best[0], -(best[1]["x"] or 0)):
            best = (k, o)
    if best:
        k, o = best
        subj, pre = subject(o["title"])
        clean = _clean_subject(subj, pre)
        subj_q = f'"{subj}"' if clean else "its subject"
        ideas.append({"kind": "new subject angle", "title": f"Open angle: {subj}" if clean else f"Open angle: the subject of \"{(o['title'] or '')[:50]}\"",
                      "text": f"\"{(o['title'] or '')[:80]}\" ran {o['x']}x its channel's median ({fmt(o['views'])} views, {fmt(o['subs'])} subs"
                              f"{', ' + str(o['days']) + ' days ago' if o.get('days') is not None else ''}) and "
                              f"{'no other channel' if k <= 1 else 'only ' + str(k - 1) + ' other channel(s)'} in the sample covers "
                              f"{subj_q}. Build a run of videos on that sub-topic and its neighbours, in your own "
                              "package - never that title." + ("" if clean else " Example titles: ask Claude (prompt.md)."),
                      "examples": [f"{subj}: the part nobody covers", f"The untold story of {subj}"] if clean else [], "url": f"https://youtu.be/{o['id']}"})
    # 3. new country / language (a country angle only when this niche's titles are country-bound)
    langs = Counter(r["lang"] for r in rows if r["lang"] not in ("?", "other"))
    gaps_l = [l for l in ("de", "fr", "nl", "it", "es", "pt") if not langs.get(l)]
    blob = " ".join(titles).lower()
    c_share = sum(1 for t in titles if re.search(COUNTRY_ANY, (t or "").lower())) / max(1, len(titles))
    cn = [(c, len(re.findall(rx, blob)), f) for c, rx, f in COUNTRY_RX]
    free_c = [c for c in cn if c[1] == 0 and c[2] >= 0.8 and c[0] != "the United States"] if c_share >= 0.1 else []
    top_c = max(cn, key=lambda c: c[1])
    if gaps_l or free_c:
        l = max(gaps_l, key=lambda l: LANG_RPM.get(l, 0)) if gaps_l else None
        c = free_c[0][0] if free_c else None
        txt = []
        if l:
            txt.append(f"{langs.get('en', 0)} of {len(rows)} channels here post in English and none in "
                       f"{LANG_NAME[l]}: the same format in {LANG_NAME[l]} (RPM about {LANG_RPM[l]}x English) - check a {LANG_NAME[l]} search first, this scan searched in English.")
        if c:
            txt.append(f"{round(100 * c_share)} % of the titles here are about a country; " +
                       (f"they mention {top_c[0]} {'once' if top_c[1] == 1 else str(top_c[1]) + ' times'} and {c} never" if top_c[1] else f"none is about {c}") +
                       f": the same subjects told for {c} (tier-1 audience) is a geo bend nobody here does.")
        ideas.append({"kind": "new country / language", "title": " / ".join(x for x in [f"{LANG_NAME[l]} version" if l else "", f"{c} angle" if c else ""] if x),
                      "text": " ".join(txt), "examples": []})
    return ideas[:3]


RPM_LABEL = {r[0]: r[1].split(" / ")[0].lower() for r in RPM}
SAT_HEAD = {
    "OPEN": "Enter now - the window is open. Post the 15-video test (judge after all 15) and re-check this link weekly: niches decay in ~6 weeks.",
    "EARLY-COMPETITIVE": "Enter with a twist: stay in this niche but out-package the top 3 channels (ideas below). Move fast and re-check weekly.",
    "SATURATED": "Don't enter with this format as it is. Stay in the niche, change the packaging: new format, new subject angle, new country / language.",
    "MILKED": "The format is milked - viewers no longer want it. Keep the niche, change the packaging (Rona's rule): new format, new subject angle, new country / language.",
    "UNPROVEN": "No proof of demand: nobody gets real views with this. Pick a niche where small channels already win (Niche Finder search).",
    "NO DATA": "YouTube returned nothing (a rate limit, or words nobody searches) - no verdict. Wait ~10 minutes and check again (no need to tick "
               "Refresh data); if it repeats, type the niche in other words.",
    "INCOMPLETE": "Part of the YouTube reads failed, so the numbers are incomplete - no verdict on a broken sample. Wait ~10 minutes and check "
                  "again (no need to tick Refresh data: what was read is kept).",
}
NOVERDICT_TTL = 600                                   # NO DATA / INCOMPLETE are reused for 10 minutes only (never a day)


def _video_mode(v, link):
    d = v.get("dur") or 999
    return "shorts" if ("/shorts/" in (link or "").lower() or d <= 60 or (v.get("shorts_eligible") and d <= 180)) else "long"


def _sat_cached(key, now, cb, auto=None):
    old = _j(D("saturation", key, "result.json"))
    if not old or now - old.get("created", 0) >= old.get("ttl", SAT_TTL) or (auto and not old.get("auto_mode", True)):
        return None
    if old.get("verdict") == "UNPROVEN" and not [c for c in old.get("channels") or [] if not c.get("seed")]:
        return None                                   # UNPROVEN with no other channel at all: a sample read logged in (bug mwo6h70m) - again
    _log(f"[saturation] {old['verdict']} {old['score'] if old.get('score') is not None else '-'}/100 (cached "
         f"{round((now - old['created']) / 3600, 1)} h ago - tick Refresh data / --fresh to re-check)", cb)
    return old


def _brand_tokens(name):
    """'MrBeast' -> {'mrbeast', 'beast'}: a featured channel named 'Beast Philanthropy' / 'MrBeast Gaming' is the link's own brand"""
    nm = re.sub(r"([a-z])([A-Z])", r"\1 \2", name or "")
    t = {w for w in re.findall(r"[a-z0-9]{4,}", nm.lower()) if w not in TITLE_STOP and w not in SAT_STOP and _stem(w) not in GENERIC}
    whole = re.sub(r"[^a-z0-9]", "", (name or "").lower())
    return t | ({whole} if len(whole) >= 4 else set())


def _leak_tok(w):
    s = _stem(w)
    return {"historian": "history", "asleep": "sleep", "sleeping": "sleep", "sleepless": "sleep", "sleepy": "sleep"}.get(s, s)


def read_link(link, mode=None, fresh=False, cb=None, now=None, step=None):
    """a channel / @handle / video / Short link -> {vid, video, cid, channel, m, mode} (shared by the saturation check and the
    similar-channels search): the video's watch page, its channel (fetch_channel) + metrics, all cached; mode = the member's choice,
    else the video's own format (a Short link = shorts), else the channel's main format. step() runs between the link and the channel."""
    vid, seed_v = _vid(link), None
    if vid:
        seed_v = video_info(vid, fresh=fresh, cb=cb)
        if not seed_v or not seed_v.get("cid"):
            raise SystemExit("Could not read that video (private, removed, or YouTube is slowing us down - try again in a few minutes)")
        cid = seed_v["cid"]
        mode = mode or _video_mode(seed_v, link)
    else:
        cid = resolve(link, cb)
    if step:
        step()
    sc = fetch_channel(cid, fresh=fresh, cb=cb)
    sm = metrics(sc, now or time.time())
    return {"vid": vid, "video": seed_v, "cid": cid, "channel": sc, "m": sm, "mode": mode or ("shorts" if sm["kind"] == "shorts" else "long")}


def link_niche(sc, sm, mode, seed_v=None):
    """the niche behind a link (saturation check + similar-channels search): the titles of the channel's main format, the seed title
    (the video the link names, else the channel's best recent outlier) -> (titles, seed_title, niche_of(): query words, core, tags...)"""
    lst = (sc.get("shorts") or []) if mode == "shorts" else [v for v in sc.get("videos") or [] if (v.get("dur") or 0) >= 61 or v.get("dur") is None]
    titles = [v.get("title") or "" for v in lst[:60]]
    if seed_v:
        seed_title = seed_v["title"]
    else:
        outs = sm["short_outliers"] if mode == "shorts" else sm["outliers"]
        o = [x for x in outs if (x.get("days") or 0) <= 120] or outs
        seed_title = o[0]["title"] if o else (titles[0] if titles else sc.get("name"))
    return titles, seed_title, niche_of(titles, seed_title, (seed_v or {}).get("keywords"), sc.get("keywords") or "", sc.get("name") or "",
                                        desc=(seed_v or {}).get("description") or "")


def saturation(link, mine=None, fresh=False, mode=None, cb=None, max_channels=14, words=None):
    """ONE link (video / Short / channel / @handle) or a niche phrase -> saturation verdict + score + every criterion + what to do.
    words = the niche in the member's own words next to the link (it decides the searches; the link stays the seed).
    Writes library/nichefinder/saturation/<key>/result.json + card.html + prompt.md (a prompt for Claude's second opinion)."""
    try:
        return _saturation(link, mine, fresh, mode, cb, max_channels, words)
    except YtBlocked as e:                            # stop at the first block (the make-video skill: wait ~1 h) - never a verdict on half a sample
        raise SystemExit(str(e))


def _saturation(link, mine, fresh, mode, cb, max_channels, words):
    t0, c0, f0, now = time.time(), _CALLS[0], _FAILS[0], time.time()
    link = (link or "").strip()
    words = re.sub(r"\s+", " ", (words or "").strip())[:80]
    try:
        kind = sat_input(link)
        if words and not _phrase_ok(words):
            raise ValueError("Type the niche in a few words next to the link, e.g. reddit stories")
        mine = parse_mine(mine, strict=True)
    except ValueError as e:
        raise SystemExit(str(e))
    auto_mode = mode is None
    step = lambda k, msg: _log(f"[saturation] step {k}/6 {msg}", cb)
    vid = _vid(link)
    base, cid0 = channel_base(link)
    wkey = ("-w" + hashlib.md5(words.lower().encode()).hexdigest()[:6]) if words else ""
    mkey = ("-" + hashlib.md5(json.dumps(mine, sort_keys=True).encode()).hexdigest()[:6]) if mine else ""
    keyof = lambda root, m: root + "-" + m + wkey + mkey
    if not fresh:                                     # a repeat check: the cached result BEFORE any YouTube request
        if vid:
            vc = _vcache(vid)
            if vc.get("cid"):
                old = _sat_cached(keyof(vid, mode or _video_mode(vc, link)), now, cb)
                if old:
                    return old
        elif kind == "channel":
            ck = cid0 or (_j(os.path.join(CACHE, "handles.json"), {}) or {}).get((base or link).lower().rstrip("/"))
            for m_ in ([mode] if mode else ["long", "shorts"]) if ck else []:
                old = _sat_cached(keyof(ck, m_), now, cb, auto=auto_mode)
                if old:
                    return old
        else:
            old = _sat_cached(keyof(_slug(link, 40), mode or ("shorts" if re.search(r"\bshorts?\b", link, re.I) else "long")), now, cb)
            if old:
                return old
    step(1, "reading the link")
    seed_v = seed_cid = sc = sm = None
    if kind in ("video", "channel"):
        L = read_link(link, mode, fresh, cb, now=now, step=lambda: step(2, "the seed channel"))
        seed_v, seed_cid, sc, sm, mode = L["video"], L["cid"], L["channel"], L["m"], L["mode"]
    else:
        step(2, "no seed channel (a niche in words)")
        mode = mode or ("shorts" if re.search(r"\bshorts?\b", link, re.I) else "long")
    brand = bool(sc and (sc.get("subs") or 0) >= 10_000_000 and sm["faceless"]["verdict"] != "likely faceless")
    if brand and kind == "channel":
        raise SystemExit(f"{sc.get('name')} is a creator brand ({fmt(sc.get('subs'))} subscribers, a host on screen) - its views come from the "
                         "person, not from a niche a new channel can enter. Paste one of the videos whose FORMAT you want to make (from a "
                         "faceless channel), or type the niche in words.")
    key = keyof(vid or seed_cid or _slug(link, 40), mode)
    outd = D("saturation", key)
    old = None if fresh else _sat_cached(key, now, cb)
    if old:
        return old
    prev_res = _j(os.path.join(outd, "result.json"))  # an older check of this link: its channels feed the vanished check
    # the niche
    titles = []
    if sc:
        titles, seed_title, niche = link_niche(sc, sm, mode, seed_v)
        if not words:                                 # a video / channel ABOUT niches (guru content) is not a niche
            g_share = sum(1 for t in titles if re.search(GURU_RX, t.lower())) / len(titles) if titles else 0
            if re.search(GURU_RX, (seed_title or "").lower()) or g_share >= 0.4:
                raise SystemExit("This video is about YouTube / niches itself (guru content), not a niche - paste a video from the niche "
                                 "you want to check, or type the niche in words")
    else:
        seed_title = None
        niche = niche_of([], phrase=link)
    if words:                                         # the member typed the niche: it decides the searches; the link stays the seed
        nw = niche_of([], phrase=words)
        niche = dict(nw, topic=niche.get("topic"), topic_tokens=niche.get("topic_tokens") or nw["core"], tags=niche.get("tags") or [],
                     family=nw.get("family") or niche.get("family"), families=niche.get("families") or [],
                     source="your words" + (" + the link" if sc else ""), weak=False, weak_why=None)
    q = niche["query"]
    on_niche = lambda t: bool(set(niche["core"]) & set(_ctoks(t))) or any(f"#{g}" in (t or "").lower() for g in niche.get("tags") or [])
    _log(f"[saturation] niche: '{q}' ({mode}; from {niche['source']})" + (f" · topic '{niche['topic']}'" if niche.get("topic") else "") +
         (f" · WEAK: {niche['weak_why']}" if niche.get("weak") else ""), cb)
    # searches (cached 1 day): the format this year / this month / all time, the exact topic, the Shorts feed
    step(3, "searching the niche on YouTube")
    s = lambda sp: f"https://www.youtube.com/results?search_query={quote_plus(q)}&sp={sp}"
    if mode == "shorts":
        searches = [("shorts", f"ytsearch30:{q} #shorts", 30)]
    else:
        searches = [("this year", s(SP["year"]), 30), ("this month", s(SP["month"]), 30), ("all time", f"ytsearch30:{q}", 30)]
    if niche.get("topic") and niche["topic"].lower() != q.lower():
        searches.append(("same topic", f"ytsearch20:{niche['topic']}" + (" #shorts" if mode == "shorts" else ""), 20))
    meta_ok = bool(re.search(META, q, re.I))
    pool, by_label, main_fail = {}, {}, []
    for label, url, n in searches:
        fb = _FAILS[0]
        ents = _search_flat(url, n, cb, fresh)
        if _FAILS[0] > fb or (not ents and label in ("all time", "shorts")):
            main_fail.append(label)                   # an unfiltered search never comes back empty unless YouTube refused us
        kept = [e for e in ents if _sat_keep(e, mode, meta_ok)]
        by_label[label] = kept
        for e in kept:
            p = pool.setdefault(e["id"], dict(e, via=[])); p["via"].append(label)
        _log(f"  search '{label}': {len(ents)} results, {len(kept)} kept", cb)
    subs_of = {}
    if mode == "shorts":
        words_ = [w for w in re.findall(r"[a-z0-9]+", q.lower()) if w not in TITLE_STOP]
        tags = (niche.get("tags") or [])[:2] or (["".join(words_)] + [w for w in words_ if len(w) >= 4 and len(words_) > 1][:1])
        feed = []
        for i, t in enumerate(tags):
            if i and len(feed) >= 25:
                break
            mark = os.path.join(CACHE, "search", f"empty-{_slug(t, 60)}.json")
            if not fresh and now - ((_j(mark) or {}).get("at") or 0) < 12 * 3600:
                continue                              # this tag's feed was empty a few hours ago: don't ask again
            fb = _FAILS[0]
            got = _shorts_feed(t, 40, cb, fresh); feed += [e for e in got if e["id"] not in {x["id"] for x in feed}]
            if not got and _FAILS[0] == fb:
                _w(mark, {"at": now})
            _log(f"  #{t} Shorts feed: {len(got)} shorts", cb)
        by_label["shorts feed"] = feed
        if feed:
            for e in resolve_short_channels([e for e in feed if on_niche(e.get("title"))] or feed, 6, cb):
                vi = _vcache(e["id"])
                e.update(ts=vi.get("ts"), channel=vi.get("channel") or e.get("channel"))
                if vi.get("subs") is not None:
                    subs_of[e["cid"]] = vi["subs"]
                p = pool.setdefault(e["id"], dict(e, via=[])); p["via"].append("shorts feed")
    if seed_v:
        p = pool.setdefault(vid, {"id": vid, "title": seed_v["title"], "views": seed_v["views"], "dur": seed_v["dur"], "ts": seed_v["ts"],
                                  "cid": seed_cid, "channel": seed_v["channel"], "short": mode == "shorts", "via": []}); p["via"].append("your link")
    core_s = set(niche["core"])
    # channels that re-post the link's own title almost word for word (the same video on many channels = copy-saturated, Jake Thomas)
    reposts = []
    if seed_title:
        st = set(_ctoks(seed_title)) - core_s
        seen_r = set()
        for e in by_label.get("same topic", []) + by_label.get("all time", []) + by_label.get("this year", []) + by_label.get("shorts", []):
            if not e.get("cid") or e["cid"] == seed_cid or e["cid"] in seen_r or e["id"] == vid:
                continue
            et = set(_ctoks(e.get("title"))) - core_s
            inter = len(st & et)
            if inter >= 3 and inter / max(1, len(st | et)) >= 0.6:
                reposts.append(e); seen_r.add(e["cid"])
    # competitor channels: similar (featured) first, then channels with a 1k+ video in 90 days (Rona's rule 2), then the strongest
    step(4, "competitor channels")
    tab = "shorts" if mode == "shorts" else "videos"
    cands = {}
    for label in ["this month", "shorts feed", "this year", "shorts", "same topic", "all time"]:
        for e in by_label.get(label, []):
            if label == "shorts feed" and not on_niche(e.get("title")):
                continue                              # a hashtag feed is broad: only Shorts that name the niche bring a competitor
            if e.get("cid") and e["cid"] != seed_cid:
                cands.setdefault(e["cid"], []).append(e)
    r1k = lambda es: any((e.get("views") or 0) >= 1000 and (not e.get("ts") or now - e["ts"] <= 90 * DAY) for e in es)
    pk = lambda es: math.log10(max((e.get("views") or 1) for e in es) + 1) + 0.4 * len(es) + (1 if any(e.get("ts") and now - e["ts"] <= 120 * DAY for e in es) else 0)
    A = [c for c in cands if r1k(cands[c])]
    B = sorted(cands, key=lambda c: -pk(cands[c]))
    rel = [c for c in (sc.get("related") or [])[:3] if c != seed_cid] if sc else []
    order = list(rel)
    if niche.get("weak"):                             # a broad query finds broad channels: the channels re-posting the link's own video make this format
        order += [e["cid"] for e in reposts[:3]]
    for a, b in zip(A + [None] * len(B), B + [None] * len(A)):
        order += [x for x in (a, b) if x]
    todo = []                                         # the best max_channels candidates (+ already-cached ones past the cap: they cost nothing)
    for c in dict.fromkeys(order):
        if len(todo) < max_channels or _light_fresh(c, tab):
            todo.append(c)
    btok = _brand_tokens(sc.get("name")) - core_s if sc else set()
    rows, chs, vanished = [], {}, []
    if sc:
        rows.append(_sat_row(sc, mode, niche, now, seed=True)); chs[seed_cid] = sc
    comp_try = comp_fail = 0
    for i, c in enumerate(todo):
        fb = _FAILS[0]; comp_try += 1
        ch = light_channel(c, tab, fresh=fresh, cb=cb)
        if _FAILS[0] > fb:
            comp_fail += 1
        if not ch and _gone_record(c):                # terminated / deleted since this PC last read it: the vanished check
            vanished.append(_gone_record(c))
        if not ch or not ((ch.get("shorts") if mode == "shorts" else ch.get("videos"))):
            continue
        if c in rel and btok and btok & _brand_tokens(ch.get("name")):
            _log(f"  [skip] {(ch.get('name') or '?')[:28]}: the link's own brand (a sister channel, not a competitor)", cb)
            continue
        if ch.get("subs") is None and c in subs_of:
            ch["subs"] = subs_of[c]
        r = _sat_row(ch, mode, niche, now)
        if r["subs"] or r["n"]:
            rows.append(r); chs[c] = ch
            _log(f"  [{i + 1}/{len(todo)}] {(r['name'] or '?')[:28]:28s} {fmt(r['subs']):>6s} subs  median {fmt(r['med']):>6s}  "
                 f"{'format' if r['dedicated'] else 'other '} {int(r['share'] * 100)}%", cb)
    # a few watch pages where a flat list leaves a hole Rona 2 / Steffen A4 need (each cached 3 days, at most 10 per check)
    budget, touched = [10], set()

    def page(v):
        if _cached(os.path.join(CACHE, "videos", v + ".json"), CH_TTL):
            return True
        if budget[0] <= 0:
            return False
        budget[0] -= 1
        return bool(video_info(v, cb=cb))
    small = [r for r in rows if r["subs"] is not None and r["subs"] < 5000]
    for r in small[:6]:                               # collaboration uploads: the channel's list shows no view count
        for v in r["vnone"][:2]:
            if page(v):
                touched.add(r["cid"])
    if mode == "shorts":
        for r in small:                               # its newest 1k+ Short: inside the last 90 days? (Rona 2)
            if r["k1id"] and not r["has1k_dated"] and page(r["k1id"]):
                touched.add(r["cid"])
        for r in sorted([r for r in rows if r["dedicated"] and r["med"] >= 5000 and r["fmt_start_id"] and r["fmt_age_days"] is None],
                        key=lambda r: -r["med"])[:3]:  # when the top format channels started it (Steffen A4)
            if page(r["fmt_start_id"]):
                touched.add(r["cid"])
    if touched:
        _log(f"  filled {len(touched)} channel(s) from watch pages (dates / views a flat list does not show)", cb)
        rows = [_sat_row(chs[r["cid"]], mode, niche, now, seed=r["seed"]) if r["cid"] in touched else r for r in rows]
    for e in pool.values():
        if not e.get("ts") and _vcache(e["id"]).get("ts"):
            e["ts"] = _vcache(e["id"])["ts"]
    fails = _FAILS[0] - f0
    incomplete = bool(main_fail) or (comp_try >= 3 and comp_fail / comp_try > 0.3)
    others = [r for r in rows if not r["seed"]]
    no_data = not others and not [e for e in pool.values() if e["id"] != vid]
    # copycats + topic copies: on the words beyond the niche's own (+ the link's topic words when the niche IS that topic)
    topic_q = bool(sc and rows and rows[0]["seed"] and seed_title and rows[0]["share"] < 0.25)
    drop = core_s | set(_ctoks((niche.get("family") or {}).get("q") or ""))
    if topic_q:
        drop |= set(_ctoks(seed_title))
    items = [{"cid": e.get("cid"), "title": e.get("title"), "id": e["id"], "views": e.get("views"), "channel": e.get("channel")} for e in pool.values()
             if set(e["via"]) - {"same topic"}]     # the exact-topic search is copies by design: it is scored on its own (Steffen B2)
    for r in rows:
        if r["dedicated"]:
            items += [{"cid": r["cid"], "title": t, "id": i, "views": v, "channel": r["name"]} for i, t, v in r["tids"]]
    seen_t = set(); items_u = []
    for it in items:                                  # one copy per (channel, title)
        k = (it["cid"], (it["title"] or "").lower())
        if k not in seen_t:
            seen_t.add(k); items_u.append(it)
    cc = _copycats(items_u, drop)
    topic_copies = None
    if seed_title:
        b2_drop = set() if topic_q else (core_s | set(_ctoks((niche.get("family") or {}).get("q") or "")))
        stt = set(_ctoks(seed_title)) - b2_drop
        if len(stt) >= 2:
            tc = {}
            for e in by_label.get("same topic", []) + by_label.get("all time", []) + by_label.get("this year", []) + by_label.get("shorts", []):
                if e.get("cid") in (seed_cid, None) or e["cid"] in tc:
                    continue
                et = set(_ctoks(e.get("title"))) - b2_drop
                inter = len(stt & et)
                if inter >= 2 and (inter / max(1, len(stt | et)) >= 0.34 or inter / max(1, min(len(stt), len(et))) >= 0.6):
                    tc[e["cid"]] = e
            topic_copies = sorted(tc.values(), key=lambda e: -(e.get("views") or 0))
    # leak check: niche-reveal / faceless-niche videos that name this niche (its core words + its format: 'boring history', 'for sleep')
    step(5, "leak check (niche-reveal videos)")
    lq = " ".join(q.split()[:4])
    fams_l = [f for f in FAMILIES if f[3] and ((niche.get("family") or {}).get("name") == f[0] or
                                                 (seed_title and re.search(f[1], re.sub(r"\bsleep(ing|less|y)\b", "sleep", seed_title.lower()))))]
    lset = {_leak_tok(w) for w in niche["core"][:3]}
    leak_words = sorted(lset) + [f[0] for f in fams_l]
    need = min(2, len(lset) + len(fams_l))            # THIS niche = 2 of its words / formats; 1 = the broad category
    fam_w = [w for f in fams_l for w in (_ctoks(f[3]) or [f[3]])]
    seed_core = [w for w in niche["core"] if seed_title and w in set(_ctoks(seed_title)) and w not in ("hour", "minute", "fact", "part", "episode", "compilation")]
    tq = " ".join(list(dict.fromkeys(fam_w[:1] + seed_core[:1] + [w for w in niche["core"] if w not in fam_w]))[:2])
    lurls = [f"ytsearch20:{lq} faceless niche", f"ytsearch20:{lq} niche reveal"]
    if fam_w and fam_w[0] not in lq.lower() and tq and tq != lq:   # the format word the query lacks ('sleep' for boring history): one more search
        lurls.append(f"ytsearch20:{tq} faceless niche")
    leak, broad, seen_l = [], [], set()
    for i, lurl in enumerate(lurls):
        if i and len(leak) >= 2:
            break
        for e in _search_flat(lurl, 20, cb, fresh):
            t = e.get("title") or ""
            if e["id"] in seen_l or not re.search(LEAK_RX, t, re.I) or (e.get("views") or 0) < 1000:
                continue                              # a reveal nobody watched leaks nothing
            tl = re.sub(r"\bsleep(ing|less|y)\b", "sleep", t.lower())
            k = len(lset & {_leak_tok(w) for w in _ctoks(t)}) + sum(1 for f in fams_l if re.search(f[1], tl))
            if k >= need:
                seen_l.add(e["id"]); leak.append(e)
            elif k:
                seen_l.add(e["id"]); broad.append(e)
        _log(f"  leak search {i + 1}: {len(leak)} niche-reveal video(s) name this niche, {len(broad)} its broad category", cb)
    wave = sum(1 for r in rows if r["dedicated"] and not r["seed"] and r["age_days"] is not None and r["age_days"] <= 90 and not r["age_lb"])
    # vanished check: format channels of this link's last check (5+ days ago) that are not in this sample - still there? (<= 2 light reads)
    if prev_res and now - (prev_res.get("created") or now) >= 5 * DAY:
        have = {r["cid"] for r in rows} | {g["cid"] for g in vanished}
        miss = [x["cid"] for x in prev_res.get("channels") or [] if x.get("cid") and x["cid"] not in have and not x.get("seed")
                and x.get("dedicated") and (x.get("med") or 0) >= (1000 if mode != "shorts" else 10_000)]
        if miss:
            got, asked = _probe_gone(miss, tab, cb, cap=2)
            vanished += got
            _log(f"  vanished check: {len(miss)} format channel(s) of the {time.strftime('%Y-%m-%d', time.localtime(prev_res['created']))} check "
                 f"not in this sample -> {asked} read, {len(got)} gone", cb)
    # the member's Studio numbers: kept per link with the date (local only) - two dated pastes give the impressions / CTR trend
    mroot = vid or seed_cid or _slug(link, 40)
    mine_prev = _mine_prev(mroot, now) if mine else None
    if mine:
        _mine_save(mroot, mine, link, now)
    step(6, "scoring")
    ev = {"mode": mode, "rows": rows, "pool": pool, "now": now, "by_label": by_label, "copycats": cc, "leak": leak, "leak_broad": broad, "copy_wave": wave,
          "topic_copies": topic_copies, "niche": dict(niche, rpm=rpm_for((seed_title or "") + " " + q)["key"]), "reposts": reposts, "seed_vid": vid,
          "leak_words": leak_words, "mine_prev": mine_prev}
    calls = _CALLS[0] - c0
    failed = {"requests": fails, "searches": main_fail, "competitors": [comp_fail, comp_try]}
    if no_data or incomplete:
        verdict = "NO DATA" if no_data else "INCOMPLETE"
        crit, score, conf, demand, override, mean, ideas, warnings = [], None, "low", 0, None, None, [], []
        why_f = (f"{fails} of {calls} YouTube requests failed" + (f" (searches: {', '.join(main_fail)})" if main_fail else "") +
                 (f", {comp_fail} of {comp_try} competitor channels could not be read" if comp_fail else "") + ".")
        summary = [why_f]
    else:
        crit, score, verdict, conf, demand, override, mean = _sat_score(ev, mine)
        ideas = _sat_ideas(ev, verdict) if verdict != "UNPROVEN" else []
        warnings = _sat_flags(ev, seed_v)
        drivers = sorted([c for c in crit if c["sat"] is not None], key=lambda c: -(c["sat"] if verdict not in ("OPEN", "EARLY-COMPETITIVE") else 100 - c["sat"]) * c["weight"])[:3]
        summary = ([override] if override else []) + [c["why"] for c in drivers]
    checks = [] if (no_data or incomplete) else _sat_checks(ev, vanished)     # the study's niche checks: shown, never scored
    # can we trust the niche? (a one-word / generic niche, a sample of channels that mostly make something else, a creator brand)
    prec = round(len([r for r in others if r["dedicated"]]) / len(others), 2) if len(others) >= 4 else None
    banner = []
    if niche.get("weak"):
        banner.append(f"We could not pin this niche - the result is about \"{q}\" videos in general ({niche['weak_why']}). "
                      "Type the niche in words next to the link (e.g. reddit stories) and check again.")
    elif topic_q:
        banner.append(f"Only {round(100 * rows[0]['share'])} % of {sc.get('name')}'s titles are about \"{q}\": the result is about this video's topic, "
                      "not the channel's format. Type the format in words next to the link (e.g. ai sports edits) and check again.")
    elif prec is not None and prec < 0.35:
        banner.append(f"We could not pin this niche - only {round(100 * prec)} % of the channels found make \"{q}\" videos, so the result is about "
                      "that topic in general. Type the niche in words next to the link (e.g. reddit stories) and check again.")
    if brand:
        banner.append(f"{sc.get('name')} is a creator brand ({fmt(sc.get('subs'))} subs, a host on screen): its views come from the person, not the "
                      "format - a new faceless channel will not get them the same way.")
    if banner and conf != "low":
        conf = "low"
    res = {"key": key, "input": link, "words": words or None, "kind": kind, "mode": mode, "auto_mode": auto_mode, "created": now,
           "ttl": NOVERDICT_TTL if verdict in ("NO DATA", "INCOMPLETE") else SAT_TTL,
           "seconds": round(time.time() - t0), "youtube_calls": calls, "failed": failed,
           "verdict": verdict, "score": score, "score_mean": mean, "confidence": conf, "head": SAT_HEAD[verdict], "ideas": ideas, "criteria": crit,
           "banner": " ".join(banner) or None, "warnings": warnings, "precision": prec,
           "summary": summary, "mine": mine, "demand_best_views": demand,
           "niche": {k: niche.get(k) for k in ("query", "core", "topic", "source", "weak", "weak_why", "families")} | {"family": (niche.get("family") or {}).get("name")},
           "seed": ({"id": vid, "title": seed_v["title"], "views": seed_v["views"], "url": f"https://youtu.be/{vid}", "date": time.strftime("%Y-%m-%d", time.localtime(seed_v["ts"])) if seed_v.get("ts") else None}
                    if seed_v else {}) | ({"channel": sc.get("name"), "channel_url": sc["url"], "subs": sc.get("subs")} if sc else {}),
           "channels": [{k: r[k] for k in ("cid", "name", "url", "subs", "med", "best", "n", "share", "dedicated", "ratio", "prev_n", "age_days", "age_lb",
                                           "fmt_age_days", "fmt_age_lb", "lang", "seed")} | {"one_hit": bool(r.get("one_hit")), "last_up": r.get("last_up")}
                        for r in rows],
           "searches": [{"label": lbl, "kept": len(v)} for lbl, v in by_label.items()], "sample": {"channels": len(rows), "dedicated": len([r for r in rows if r["dedicated"]]), "videos": len(pool)},
           "checks": checks, "mine_prev": ({"date": time.strftime("%Y-%m-%d", time.localtime(mine_prev["at"])), "mine": mine_prev["mine"]} if mine_prev else None),
           "x": "you saw it revealed on X" if mine.get("x") else "not checked (X search needs a login; we never scrape behind one)",
           "note": "Public YouTube data only (views, subscribers, approximate upload dates). Impressions and CTR exist only in the member's own Studio. "
                   "Thresholds marked 'our proposal' are starting points to tune."}
    os.makedirs(outd, exist_ok=True)
    _w(os.path.join(outd, "result.json"), res)
    open(os.path.join(outd, "card.html"), "w", encoding="utf-8").write(saturation_card(res, standalone=True))
    open(os.path.join(outd, "prompt.md"), "w", encoding="utf-8").write(_sat_prompt(res))
    _log(f"[saturation] {verdict} {score if score is not None else '-'}/100 (confidence {conf}) - {res['head']}", cb)
    for b in banner + warnings:
        _log(f"  ! {b}", cb)
    for c in crit:
        _log(f"  {c['status'].upper():5s} {str(c['sat'] if c['sat'] is not None else '-'):>3s}  {c['rule'][:58]:58s} {c['measured'][:110]}", cb)
    for i, idea in enumerate(ideas, 1):
        _log(f"  idea {i} ({idea['kind']}): {idea['title']} - {idea['text'][:160]}", cb)
    for x in checks:
        _log(f"  check {x['status'].upper():4s} {x['label']}: {x['reading'][:200]}", cb)
    if verdict in ("NO DATA", "INCOMPLETE"):
        _log(f"  {summary[0]}", cb)
    _log(f"[saturation] {calls} YouTube calls ({fails} failed), {res['seconds']} s -> {os.path.join(outd, 'card.html')}", cb)
    return res


def _sat_prompt(res):
    keep = {k: res.get(k) for k in ("input", "words", "mode", "verdict", "score", "score_mean", "confidence", "banner", "warnings", "niche", "seed",
                                    "criteria", "ideas", "mine", "sample", "failed", "checks")}
    return ("You are a YouTube niche analyst for a faceless-channel studio. RONA'S RULES come first (PLAYBOOK section 0). All data is public "
            "YouTube data; impressions / CTR are only in the member's own Studio.\n\n" + PLAYBOOK +
            "\nTASK: a member pasted this link and the saturation check measured the numbers below. 1) Check the verdict against the numbers and "
            "Rona's rules - if you disagree, say why (a 'banner' means the niche itself may be wrong: say what the niche really is). 2) Give 3 "
            "packaging changes that keep the niche (new format / new subject angle / new country or language), built from the outliers in the "
            "evidence: real, checkable subjects, 2 example titles each, never their titles 1:1. 3) What to test first (the 15-video test). "
            "Repeat every red flag in 'warnings' and every 'checks' entry with status flag (a red flag) or gap (an opening: use it in the ideas). "
            "For the member's own numbers ('Your Studio numbers' criterion) CTR is judged against the normal band for that many impressions and "
            "AVD against the video length - a ~3 % CTR on millions of impressions can be a winner (views first).\nAnswer layout:\n# <VERDICT> - <one line>\n## Why (3 bullets with numbers)\n"
            "## Keep the niche, change the packaging (3 numbered ideas)\n## Test first\n\nDATA:\n" + json.dumps(keep, ensure_ascii=False, indent=1, default=str))


SAT_CSS = """.satc{--ok:#2ee59d;--acc:#ffd23f;--err:#ff6b6b;--pink:#ff4f9a;--line2:#252b3a;--mut2:#8f99ad;--p3:#0b0d13}
.satc .top{display:flex;gap:20px;align-items:center;flex-wrap:wrap}.satc .gauge{flex-shrink:0}
.satc .head{flex:1;min-width:240px}.satc .head h3{margin:6px 0 2px;font-size:20px}.satc .head p{margin:4px 0}
.satc .pill{display:inline-block;padding:4px 12px;border-radius:999px;font-weight:800;font-size:13px;letter-spacing:.04em}
.satc .p-OPEN{background:var(--ok);color:#03130c}.satc .p-EARLY-COMPETITIVE{background:var(--acc);color:#1b1400}.satc .p-SATURATED{background:var(--err);color:#1a0505}
.satc .p-MILKED{background:var(--pink);color:#1a0510}.satc .p-UNPROVEN,.satc .p-NO,.satc .p-INCOMPLETE{background:#161a25;color:#f2f4f9;border:1px solid var(--line2)}
.satc .conf{font-size:12px;color:var(--mut2);margin-left:8px}.satc .sum{margin:8px 0 0;padding-left:18px;font-size:13px}
.satc .ban{background:rgba(255,210,63,.09);border:1px solid #4a4128;border-radius:12px;padding:10px 14px;margin:0 0 14px;font-size:14px}
.satc .mean{font-size:12px;color:var(--mut2);text-align:center;margin-top:-6px}.satc .nog{width:180px;text-align:center;font-size:44px;font-weight:800;color:var(--mut2)}
.satc .do{background:var(--p3);border:1px solid var(--line2);border-radius:14px;padding:14px 16px;margin:16px 0}
.satc .do h4,.satc h4{margin:0 0 8px;font-size:15px}.satc .do ol{margin:8px 0 0;padding-left:20px}.satc .do li{margin:8px 0}
.satc .flagl{margin:10px 0 0;padding-left:18px;font-size:13px;color:var(--err)}.satc .flagl li{margin:4px 0}
.satc .ex{font-size:12px;color:var(--mut2)}.satc .tw{overflow-x:auto}.satc table{width:100%;border-collapse:collapse;font-size:13px}
.satc th,.satc td{padding:8px;border-bottom:1px solid var(--line2);text-align:left;vertical-align:top}.satc th{color:var(--mut2);font-weight:700}
.satc .chip{display:inline-block;font-size:11px;font-weight:800;padding:2px 8px;border-radius:999px;text-transform:uppercase;letter-spacing:.05em}
.satc .s-pass{background:rgba(46,229,157,.15);color:var(--ok)}.satc .s-warn{background:rgba(255,210,63,.15);color:var(--acc)}
.satc .s-fail{background:rgba(255,107,107,.16);color:var(--err)}.satc .s-info{background:#161a25;color:var(--mut2)}
.satc .s-gap{background:rgba(58,215,255,.14);color:#3ad7ff}
.satc .src{font-size:11px;color:var(--mut2)}.satc .evl{font-size:12px;margin-top:4px}.satc .evl a{word-break:break-word}
.satc details{margin-top:14px}.satc summary{cursor:pointer;color:var(--mut2);font-size:13px}.satc .foot{font-size:12px;color:var(--mut2);margin-top:12px}
@media (max-width:640px){.satc .head h3{font-size:17px}.satc td,.satc th{padding:6px 4px}}"""


def _gauge(score, verdict):
    if score is None:                                 # NO DATA / INCOMPLETE: no number on a broken sample
        return '<div class="nog" role="img" aria-label="no score">&ndash;</div>'
    r, cx, cy = 70, 90, 92
    L = math.pi * r
    col = "#ff4f9a" if verdict == "MILKED" else "#2ee59d" if score < 38 else "#ffd23f" if score < 60 else "#ff6b6b"
    arc = f"M {cx - r} {cy} A {r} {r} 0 0 1 {cx + r} {cy}"
    return (f'<svg class="gauge" width="180" height="112" viewBox="0 0 180 112" role="img" aria-label="saturation score {score} of 100">'
            f'<path d="{arc}" fill="none" stroke="#252b3a" stroke-width="14" stroke-linecap="round"/>'
            f'<path d="{arc}" fill="none" stroke="{col}" stroke-width="14" stroke-linecap="round" stroke-dasharray="{L * max(score, 1) / 100:.1f} {L:.1f}"/>'
            f'<text x="{cx}" y="{cy - 8}" text-anchor="middle" font-size="34" font-weight="800" fill="#f2f4f9">{score}</text>'
            f'<text x="{cx}" y="{cy + 14}" text-anchor="middle" font-size="11" fill="#8f99ad">saturation / 100</text>'
            f'<text x="{cx - r}" y="{cy + 16}" text-anchor="middle" font-size="10" fill="#8f99ad">open</text>'
            f'<text x="{cx + r}" y="{cy + 16}" text-anchor="middle" font-size="10" fill="#8f99ad">saturated</text></svg>')


def _mine_read(mine):
    """the member's Studio numbers as we READ them (a misread is visible on the card)"""
    x = [f"{mine['impressions']:,} impressions" if mine.get("impressions") is not None else "", f"CTR {mine['ctr']:g} %" if mine.get("ctr") is not None else "",
         f"{mine['views']:,} views" if mine.get("views") is not None else "", f"AVD {mine['avd']:g} %" if mine.get("avd") is not None else "",
         f"channel CTR {mine['ctr_channel']:g} %" if mine.get("ctr_channel") is not None else "",
         f"AVD {_mmss(mine['avd_min'])}" if mine.get("avd_min") is not None else "", f"length {_mmss(mine['length'])}" if mine.get("length") else "",
         f"revenue ${mine['revenue']:,.0f}" if mine.get("revenue") is not None else "", f"RPM ${mine['rpm']:g}" if mine.get("rpm") is not None else "",
         f"CPM ${mine['cpm']:g}" if mine.get("cpm") is not None else "", f"{mine['watch_hours']:,.0f} watch hours" if mine.get("watch_hours") is not None else "",
         ", ".join(f"{lbl} {mine[k]:g} %" for k, lbl in (("age65", "65+"), ("age55", "55+"), ("female", "female"), ("tv", "TV"), ("us", "US"),
                                                        ("new_viewers", "new viewers"), ("returning", "returning"), ("subs_watch", "from subscribers"),
                                                        ("end_ret", "still watching at the end")) if mine.get(k) is not None),
         f"ranked {mine['rank']}" + (f" of {mine['rank_of']}" if mine.get("rank_of") else "") if mine.get("rank") is not None else "",
         f"cost ${mine['cost']:g} per video" if mine.get("cost") is not None else "", "seen revealed on X" if mine.get("x") else ""]
    return ", ".join(v for v in x if v)


CHECK_CHIP = {"ok": "s-pass", "info": "s-info", "flag": "s-fail", "gap": "s-gap"}


def checks_html(checks):
    """the niche checks as an HTML block (saturation card; the page can reuse it for search / analyze data)"""
    from html import escape as e
    if not checks:
        return ""
    li = "".join(f'<tr><td><b>{e(c["label"])}</b></td><td style="white-space:nowrap"><span class="chip {CHECK_CHIP.get(c["status"], "s-info")}">'
                 f'{e({"ok": "ok", "info": "info", "flag": "red flag", "gap": "opening"}.get(c["status"], c["status"]))}</span></td><td>{e(c["reading"])}'
                 f'<div class="src">{e(c["why"])}</div>' + "".join(f'<div class="evl">{e(x.get("label") or "")}: <a href="{e(x["url"])}" target="_blank">'
                                                                    f'{e(x.get("note") or x["url"])}</a></div>' for x in c.get("evidence") or [] if x.get("url")) +
                 "</td></tr>" for c in checks)
    return (f'<h4>Niche checks <span class="src">(an outlier is not a niche: one-hit channels, topic breadth, the $10K ceiling, vanished '
            f'competitors, the length gap - shown, not scored)</span></h4><div class="tw"><table><tbody>{li}</tbody></table></div>')


def saturation_card(res, standalone=False):
    """the verdict card (HTML): score gauge, verdict, what to do, every criterion with its number + why + evidence links"""
    from html import escape as e
    sd, ni = res.get("seed") or {}, res["niche"]
    title = sd.get("title") or sd.get("channel") or res["input"]
    nov = res.get("score") is None
    sub = " · ".join(x for x in [
        f'<a href="{e(sd["channel_url"])}" target="_blank">{e(sd["channel"])}</a> ({fmt(sd.get("subs"))} subs)' if sd.get("channel") else "",
        f'{fmt(sd["views"])} views' if sd.get("views") is not None else "", e(sd["date"]) if sd.get("date") else "",
        "Shorts" if res["mode"] == "shorts" else "long-form", f'niche searched: "<b>{e(ni["query"])}</b>"' + (f' · format "{e(ni["family"])}"' if ni.get("family") else "") +
        (f' (your words)' if res.get("words") else "")] if x)
    ideas = "".join(f'<li><b>{e(i["title"])}</b> <span class="src">({e(i["kind"])})</span><br>{e(i["text"])}'
                    + (f'<div class="ex">e.g. {" · ".join(e(x) for x in i.get("examples") or [])}</div>' if i.get("examples") else "")
                    + (f'<div class="ex"><a href="{e(i["url"])}" target="_blank">the outlier</a></div>' if i.get("url") else "") + "</li>" for i in res["ideas"])
    flags = "".join(f"<li>&#9888; {e(w)}</li>" for w in res.get("warnings") or [])
    rows = "".join(
        f'<tr><td><b>{e(c["rule"])}</b><div class="src">{e(c["src"])} · weight {c["weight"]}</div></td>'
        f'<td>{e(c["measured"])}<div class="src">{e(c["threshold"])}</div></td>'
        f'<td style="white-space:nowrap"><span class="chip s-{c["status"]}">{c["status"]}</span>{" " + str(c["sat"]) if c["sat"] is not None else ""}</td>'
        f'<td>{e(c["why"])}' + ("".join(f'<div class="evl">{e(x.get("label") or "")}: <a href="{e(x["url"])}" target="_blank">{e(x.get("note") or x["url"])}</a></div>'
                                       for x in c.get("evidence") or [] if x.get("url"))) + "</td></tr>" for c in res["criteria"])
    chans = "".join(f'<tr><td><a href="{e(c["url"])}" target="_blank">{e(c["name"] or "?")}</a>{" (your link)" if c.get("seed") else ""}</td><td>{fmt(c["subs"])}</td>'
                    f'<td>{fmt(c["med"])}</td><td>{fmt(c["best"])}</td><td>{"yes" if c["dedicated"] else "no"} ({int(c["share"] * 100)} %)</td>'
                    f'<td>{(("&ge; " if c.get("age_lb") else "") + str(round(c["age_days"] / 30.4)) + " mo") if c.get("age_days") else "?"}</td>'
                    f'<td>{c["ratio"] if c.get("ratio") is not None else "-"}{" (vs " + str(c.get("prev_n")) + ")" if c.get("ratio") is not None and c.get("prev_n") else ""}</td></tr>'
                    for c in sorted(res["channels"], key=lambda c: -(c["subs"] or 0)))
    mean = res.get("score_mean")
    gauge = _gauge(res.get("score"), res["verdict"]) + (f'<div class="mean">readings average {mean}</div>' if mean is not None and mean != res.get("score") else "")
    mine = _mine_read(res.get("mine") or {})
    fl = res.get("failed") or {}
    table = "" if nov else f"""<h4>Every criterion <span class="src">(Rona's rules first; the score is the weighted mean of the readings, 0 = open, 100 = saturated)</span></h4>
<div class="tw"><table><thead><tr><th>Rule</th><th>Measured</th><th>Reading</th><th>Why + evidence</th></tr></thead><tbody>{rows}</tbody></table></div>
<details><summary>Channels in the sample ({len(res["channels"])}: {res["sample"]["dedicated"]} make this format)</summary><div class="tw"><table>
<thead><tr><th>Channel</th><th>Subs</th><th>Median views</th><th>Best</th><th>Format channel</th><th>Age</th><th>Last 10 vs before</th></tr></thead><tbody>{chans}</tbody></table></div></details>"""
    body = f"""<div class="satc">{f'<div class="ban">&#9888; {e(res["banner"])}</div>' if res.get("banner") else ""}<div class="top"><div>{gauge}</div><div class="head">
<span class="pill p-{e(res["verdict"].split(" ")[0])}">{e(res["verdict"])}</span><span class="conf">confidence: {e(res["confidence"])}</span>
<h3>{e(title)}</h3><p class="src">{sub}</p>{f'<p class="src">Your Studio numbers as we read them: <b>{e(mine)}</b></p>' if mine else ""}
<ul class="sum">{"".join(f"<li>{e(s)}</li>" for s in res["summary"])}</ul></div></div>
<div class="do"><h4>What to do</h4><p style="margin:0"><b>{e(res["head"])}</b></p>{f"<ol>{ideas}</ol>" if ideas else ""}{f'<ul class="flagl">{flags}</ul>' if flags else ""}</div>
{checks_html(res.get("checks") or [])}
{table}
<p class="foot">{res["youtube_calls"]} YouTube calls{f' ({fl.get("requests")} failed)' if fl.get("requests") else ""} · {res["seconds"]} s · {res["sample"]["videos"]} videos and {res["sample"]["channels"]} channels sampled ·
X / Twitter: {e(res["x"])} · {time.strftime("%Y-%m-%d %H:%M", time.localtime(res["created"]))}<br>{e(res["note"])}</p></div>"""
    if not standalone:
        return f"<style>{SAT_CSS}</style>{body}"
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<title>Saturation check</title><style>{CSS}\n{SAT_CSS}</style></head><body><main><div class="panel">{body}</div></main></body></html>')


def saturations(n=20):
    out = []
    if os.path.isdir(D("saturation")):
        for k in os.listdir(D("saturation")):
            r = _j(D("saturation", k, "result.json"))
            if r:
                out.append({"key": k, "input": r["input"], "title": (r.get("seed") or {}).get("title") or (r.get("seed") or {}).get("channel") or r["niche"]["query"],
                            "verdict": r["verdict"], "score": r.get("score"), "created": r["created"], "mode": r["mode"], "mine": bool(r.get("mine"))})
    return sorted(out, key=lambda x: -x["created"])[:n]


# ------------------------------------------------------------------ offline self-test (no YouTube request): python -m studio.nichefinder selftest
def selftest():
    """the calibration regression (jk37 P5) + the niche checks on synthetic data. Prints PASS / FAIL per case; exit 1 on a failure."""
    fails = []

    def ok(name, cond, got=""):
        print(f"  {'PASS' if cond else 'FAIL'}  {name}" + (f"   ({got})" if got != "" else ""))
        if not cond:
            fails.append(name)
    pm = parse_mine("impressions=18.9M, ctr=3.3, views=1.2M, avd=24, length=50", strict=True)
    ok("parse: P-47 paste", pm == {"impressions": 18_900_000, "ctr": 3.3, "views": 1_200_000, "avd": 24.0, "length": 50.0}, pm)
    pm2 = parse_mine("impressions=18,9 M; ctr=2,9; avd=12:17; length=50:24; revenue=$14,214.32; rpm=11,55; ctr_channel=3.6; rank=5 of 10; "
                     "age65=52,4; tv=50 %; returning=20", strict=True)
    ok("parse: locale + new keys", pm2.get("impressions") == 18_900_000 and pm2.get("ctr") == 2.9 and pm2.get("avd_min") == 12.28 and
       pm2.get("length") == 50.4 and pm2.get("revenue") == 14214.32 and pm2.get("rpm") == 11.55 and pm2.get("ctr_channel") == 3.6 and
       pm2.get("rank") == 5 and pm2.get("rank_of") == 10 and pm2.get("age65") == 52.4 and pm2.get("tv") == 50.0 and pm2.get("returning") == 20.0
       and "avd" not in pm2, pm2)
    ok("parse: old keys unchanged", parse_mine("impressions=120,000; ctr=1,8; views=2100") == {"impressions": 120000, "ctr": 1.8, "views": 2100})
    for bad in ("length=0", "ctr_channel=45", "avd_min=60:00, length=50"):
        try:
            parse_mine(bad, strict=True); ok(f"parse refuses '{bad}'", False)
        except ValueError:
            ok(f"parse refuses '{bad}'", True)
    for ctr in (3.3, 2.9):
        r = studio_read(dict(pm, ctr=ctr))
        ok(f"P-47 at CTR {ctr} % is NOT milked", not r["milked"] and r["sat"] < 60, f"sat {r['sat']}, {r['ctr_level']}, avd {r['avd_level']}")
    r = studio_read(parse_mine("impressions=18.9M, ctr=3.3, views=1.2M, avd=12:17, length=50:24"))
    ok("P-47 AVD 12:17 of 50:24 reads normal", r["avd_level"] == "ok", r["avd_level"])
    r = studio_read({"impressions": 18_900_000, "ctr": 1.2, "views": 1_200_000})
    ok("10M+ at 1.2 % but 1.2M views: not milked (a winner)", not r["milked"] and r["sat"] == 40, r["sat"])
    r = studio_read({"impressions": 18_900_000, "ctr": 1.2, "views": 200_000})
    ok("10M+ at 1.2 %, 200k views: MILKED", r["milked"] and r["sat"] == 92, r["sat"])
    r = studio_read(parse_mine("impressions=45k, ctr=1.9, views=900"))
    ok("45k at 1.9 % stays MILKED (Rona's rule 1)", r["milked"] and r["sat"] == 92, r["sat"])
    r = studio_read(parse_mine("impressions=120,000; ctr=1,8; views=2100"))
    ok("120k at 1.8 % stays MILKED", r["milked"], r["sat"])
    r = studio_read({"impressions": 5000, "ctr": 2.0})
    ok("5k impressions at 2 %: early sign, not milked", not r["milked"] and r["sat"] == 70, r["sat"])
    r = studio_read({"impressions": 500, "ctr": 1.0})
    ok("500 impressions: no reading", r["sat"] is None)
    r = studio_read({"impressions": 50_000, "ctr": 3.4, "ctr_channel": 3.5})
    ok("CTR 3.4 % vs the channel's 3.5 %: normal for this channel", r["ctr_level"] == "ok", r["ctr_level"])
    now = time.time()
    r = studio_read({"impressions": 900_000, "ctr": 1.9}, prev={"at": now - 7 * DAY, "mine": {"impressions": 500_000, "ctr": 2.0}})
    ok("impressions x1.8 with the CTR holding: not milked yet", not r["milked"] and r["trend"]["reading"] == "rising", r["trend"])
    r = studio_read({"impressions": 520_000, "ctr": 1.4}, prev={"at": now - 7 * DAY, "mine": {"impressions": 500_000, "ctr": 2.0}})
    ok("CTR falling on flat impressions: MILKED, confirmed", r["milked"] and "confirmed" in r["why"], r["sat"])
    for s_ in ("ctr=2.9, length=50:24", "ctr=3.3, avd=24, length=50"):
        r = studio_read(parse_mine(s_, strict=True))
        ok(f"no impressions ('{s_}'): never MILKED, asks for them", not r["milked"] and r["sat"] is None and "impressions" in r["why"], r["sat"])
    r = studio_read({"impressions": 400_000, "ctr": 1.5, "ctr_channel": 1.6})
    ok("a channel CTR under the floor does not make 1.5 % normal: MILKED", r["milked"], r["sat"])
    r = studio_read({"impressions": 52_000, "ctr": 2.1}, prev={"at": now - 7 * DAY, "mine": {"impressions": 50_000, "ctr": 1.9}})
    ok("CTR up on flat impressions: 'flat', never 'confirmed'", r["trend"]["reading"] == "flat" and " - confirmed" not in r["why"], r["trend"]["reading"])
    ups80 = [{"views": 470 + i} for i in range(29)] + [{"views": 915_000}]
    ok("one_hit at any upload count: 30 uploads, one video = 95 % of the views", bool(_one_hit(ups80, _median([u["views"] for u in ups80]))))
    ok("AVD 20 % of a 10-min video reads low", _avd_read({"avd": 20, "length": 10})[0] == "low")
    ok("AVD 24 % without a length: the old reading + the length hint", "length=50:24" in _avd_read({"avd": 24})[1])
    # niche checks on synthetic channels
    ups = [{"id": f"v{i}", "title": t, "views": v} for i, (t, v) in enumerate([("Why the Aztec calendar ended", 900_000)] +
           [(f"Small topic number {i}", 3000 + 100 * i) for i in range(8)])]
    oh = _one_hit(ups, _median([u["views"] for u in ups]))
    ok("one_hit: 9 uploads, one 900k video", bool(oh) and oh["hits"] == 1 and oh["share"] >= 0.9, oh and oh["reading"])
    ok("one_hit: a channel with 40 uploads is not", _one_hit(ups * 5, 5000) is None)
    ch = {"id": "UC" + "t" * 22, "subs": 4000, "joined": now - 120 * DAY, "video_count": 9, "total_views": 930_000, "fetched": now, "ts_fixed": True,
          "videos": [dict(u, dur=720, ts=now - (5 + 6 * i) * DAY) for i, u in enumerate(ups)], "shorts": []}
    m1 = metrics(ch, now)
    s1, w1 = opportunity(m1)
    s0, _ = opportunity(dict(m1, checks=dict(m1["checks"], one_hit=None)))
    ok("metrics flags the one-hit channel + opportunity x0.85", bool(m1["checks"]["one_hit"]) and any(f.startswith("one hit") for f in m1["flags"])
       and s1 < s0, f"{s0} -> {s1}")
    tb = _topic_breadth(["German POWs shocked by American bacon", "Japanese POWs shocked by American bacon", "Female POWs and the soap",
                         "Italian POWs building a chapel", "POWs who escaped by tunnel", "The POW camp orchestra"], {"pow"})
    ok("topic breadth groups axis swaps", tb["topics"] == 5, tb["groups"])
    tb2 = _topic_breadth(["The Titanic's last hour", "Titanic: the last lifeboat", "Titanic survivors' last hour", "The Titanic lifeboat scandal",
                          "Titanic's last hour, minute by minute"], {"history"},
                         [f"The history of {w}" for w in ("Rome", "the Titanic", "Sparta", "Venice", "Egypt", "Persia", "Inca", "Maya", "Aztecs",
                                                          "Vikings", "Mongols", "Ottomans", "the Lusitania", "the Titanic band")])
    ok("topic breadth: five Titanic outliers in a history search = narrow", tb2["level"] == "narrow" and (tb2["dominant"] or {}).get("word") == "titanic",
       tb2["dominant"])
    tb2b = _topic_breadth(["The Titanic's last hour", "Titanic: the last lifeboat", "Titanic survivors' last hour", "The Titanic lifeboat scandal",
                           "Titanic's last hour, minute by minute"], {"history"})
    ok("topic breadth: the same without other titles = narrow too", tb2b["level"] == "narrow", tb2b["topics"])
    tb3 = _topic_breadth([f"The lost city of {w}" for w in ("Petra", "Troy", "Pompeii", "Angkor", "Babylon", "Carthage", "Memphis", "Nineveh",
                                                              "Ur", "Mohenjo", "Tikal", "Persepolis")], {"history"})
    ok("topic breadth: 12 different lost cities = broad", tb3["level"] == "broad", tb3["topics"])
    chans = [{"name": f"Giant {i}", "url": "u", "subs": 2_000_000 - i, "med": 50_000, "lmed": 11, "n": 200,
              "outliers": [{"id": f"o{i}{k}", "title": f"Subject {i} {k} story", "views": 400_000, "x": 4, "dur": 600} for k in range(2)]} for i in range(4)]
    cks = {c["id"]: c for c in niche_checks(chans, "long", ceiling={"range": [2000, 6000], "channel": "Giant 1", "url": "u"}, rpm_key="history")}
    ok("length gap: 10-min outliers, nobody long", cks["length_gap"]["status"] == "gap", cks["length_gap"]["reading"])
    ok("ceiling under $10K flagged", cks["ceiling"]["status"] == "flag", cks["ceiling"]["reading"])
    ok("vanished: a gone channel is an opening", niche_checks(chans, "long", vanished=[{"cid": "UCx", "url": "u", "gone_since": "2026-10-01",
                                                                                         "name": "Old rival", "med": 40_000, "subs": 90_000,
                                                                                         "last_seen": "2026-09-01"}])[3]["status"] == "gap")
    # the one box reads ONE link (2026-12-06: a member's 3 links -> only the first was checked): several different ones are refused
    def kind_of(s):
        try:
            return sat_input(s)
        except ManyLinks as e:
            return f"many {e.n}"
        except ValueError:
            return "refused"
    yt = "https://www.youtube.com/watch?v="
    for s_, want in ((f"{yt}5QExdZCvdgE , {yt}bbA5TLTSFJo {yt}uVlXzZl6Uoc", "many 3"), (f"{yt}5QExdZCvdgE&t=42s&si=AbC-12_xyz", "video"),
                     ("https://youtu.be/5QExdZCvdgE?si=AbC-12_xyz", "video"), ("https://www.youtube.com/shorts/bbA5TLTSFJo?feature=share", "video"),
                     ("https://www.youtube.com/@SomeHandle/videos", "channel"), ("@SomeHandle", "channel"),
                     (f"{yt}5QExdZCvdgE\n{yt}5QExdZCvdgE&t=5 https://youtu.be/5QExdZCvdgE", "video"),
                     (f"{yt}5QExdZCvdgE{yt}bbA5TLTSFJo", "many 2"), (f"{yt}5QExdZCvdgE https://www.youtube.com/@SomeHandle", "many 2"),
                     ("@SomeHandle @OtherHandle", "many 2"), ("https://www.youtube.com/@SomeHandle https://youtube.com/@somehandle.", "channel"),
                     (f"{yt}5QExdZCvdgE reddit stories for sleep", "video"), ("reddit stories for sleep", "phrase"),
                     ("drama between @SomeHandle and @OtherHandle", "phrase"), ("", "refused"),
                     ("https://m.youtube.com/watch?v=5QExdZCvdgE&feature=youtu.be", "video"), (f"{yt}5QExdZCvdgE,", "video"),
                     ("https://youtu.be/5QExdZCvdgE.", "video"), ("https://www.youtube.com/channel/UCAbCdEfGhIjKlMnOpQrStUv/videos", "channel"),
                     (f"{yt}5QExdZCvdgE,{yt}bbA5TLTSFJo", "many 2"), ("youtube.com/watch?v=5QExdZCvdgEyoutu.be/bbA5TLTSFJo", "many 2"),
                     ("youtube.com/watch?v=5QExdZCvdgEwww.youtube.com/watch?v=5QExdZCvdgE", "video"), ("@SomeHandle، @OtherHandle", "many 2"),
                     ("@SomeHandle，@OtherHandle", "many 2"), ("https://www.youtube.com/@SomeHandle “https://www.youtube.com/@SomeHandle”", "channel"),
                     (f"“@SomeHandle” {yt}5QExdZCvdgE", "many 2")):
        ok(f"one box: {s_[:60]!r} -> {want}", kind_of(s_) == want, kind_of(s_))
    print(f"selftest: {'all passed' if not fails else str(len(fails)) + ' FAILED: ' + ', '.join(fails)} (no YouTube requests)")
    return not fails


# ------------------------------------------------------------------ CLI
def _arg(a, flag, default=None, cast=str):
    if flag in a:
        i = a.index(flag)
        v = a[i + 1]; del a[i:i + 2]
        return cast(v)
    return default


def _read_ago(c, now):
    """how old a channel's cached lists are, for their headers: 'read 5 h ago' / 'read 2 d ago (--fresh reads it again)' - --fresh
    re-reads only what is older than FRESH_MIN_AGE ('' = no read time)"""
    if not c.get("fetched"):
        return ""
    s = max(0.0, now - c["fetched"])
    ago = ("just now" if s < 120 else f"{int(s // 60)} min ago" if s < 3600 else f"{int(s // 3600)} h ago" if s < DAY
           else f"{int(s // DAY)} d ago")
    return f"read {ago}" + (" (--fresh reads it again)" if s >= FRESH_MIN_AGE else "")


def uploads(c):
    """a channel's uploads in plain lines, as YouTube lists them (newest first): views, age, title, link - the list the member's Claude
    checks a story against ("is it on that channel yet?") instead of a raw yt-dlp call. A list as long as the read asked for (n_req:
    60 videos / 48 Shorts, deep 150 / 96) holds only the newest uploads: its header says so and where an older telling shows (the
    demand search's channel column); every header says how old the read is (the channel cache lives 3 days)"""
    now = time.time()
    ago, vc = _read_ago(c, now), c.get("video_count")
    for kind, rows in (("videos", c.get("videos") or []), ("shorts", c.get("shorts") or [])):
        nreq = c.get("n_req"); nreq = nreq.get(kind) if isinstance(nreq, dict) else nreq
        nreq = nreq or (30 if c.get("light") else {"videos": 150 if c.get("deep") else 60, "shorts": 96 if c.get("deep") else 48}[kind])
        if not rows:
            print(f"{kind.upper()} - none read")
        elif len(rows) >= nreq and not (vc is not None and vc <= len(rows)):     # (a channel with no more uploads than that: all read)
            print(f"{kind.upper()} - the newest {len(rows)} only" + (f" (the channel has {int(vc):,} uploads in all)" if vc else "")
                  + (f", {ago}" if ago else "") + ": an older telling of the story shows in `demand \"<subject>\"` (its channel column)")
        else:
            print(f"{kind.upper()} - {len(rows)} (newest first)" + (f", {ago}" if ago else ""))
        for e in rows:
            age = f"{int((now - e['ts']) // DAY)} d" if e.get("ts") else ""
            print(f"  {fmt(e.get('views')) if e.get('views') is not None else '?':>7}  {age:>6}  {(e.get('title') or '')[:100]}  "
                  f"https://youtu.be/{e['id']}")


def demand(subject, n=40, fresh=False, cb=None):
    """the proven demand of a subject: YouTube's search for it (the cached flat search, SEARCH_TTL), most viewed first -> the entries
    (printed: views, channel, age, title, link; [] = an empty search). The member's Claude uses it for "Find my next video" instead
    of raw yt-dlp. None = the search FAILED (_search_flat's [warn] line: a proxy, connection or certificate error, or a list with no
    view counts) - said so, never "0 videos"; main exits 1"""
    f0 = _FAILS[0]
    ents = sorted(_search_flat(f"ytsearch{n}:{subject}", n, cb, fresh), key=lambda e: -(e.get("views") or 0))
    if _FAILS[0] > f0:
        print(f"DEMAND - \"{subject}\": the search FAILED (the [warn] line above: a proxy, connection or certificate error - not an empty "
              "search; `python -m studio.netproxy test` checks the proxies)")
        return None
    now = time.time()
    print(f"DEMAND - \"{subject}\": {len(ents)} videos (YouTube search, most viewed first)")
    for e in ents:
        age = f"{int((now - e['ts']) // DAY)} d" if e.get("ts") else "?"
        print(f"  {fmt(e.get('views')) if e.get('views') is not None else '?':>7}  {age:>6}  {(e.get('channel') or '?')[:28]:28}  "
              f"{(e.get('title') or '')[:90]}  https://youtu.be/{e['id']}")
    tot = sum(e.get("views") or 0 for e in ents)
    print(f"total {fmt(tot)} views on the first {len(ents)}" if ents else "nothing came back (a block or an empty search - try again in an hour)")
    return ents


def main(argv):
    a = list(argv)
    if not a:
        sys.exit(__doc__)
    cmd = a.pop(0)
    fresh = "--fresh" in a
    a = [x for x in a if x != "--fresh"]
    if cmd == "search":
        mode = "shorts" if "--shorts" in a else ("long" if "--long" in a else None)
        a = [x for x in a if x not in ("--shorts", "--long")]
        fl = "--faceless" in a; a = [x for x in a if x != "--faceless"]
        kw = dict(max_age=_arg(a, "--max-age", 12, float), min_ratio=_arg(a, "--min-ratio", 0.0, float), channels=_arg(a, "--channels", 15, int),
                  min_subs=_arg(a, "--min-subs", 0, int), max_subs=_arg(a, "--max-subs", 0, int), related=_arg(a, "--related", 4, int))
        search(" ".join(a), mode=mode, fresh=fresh, faceless_only=fl, **kw)
    elif cmd in ("saturation", "sat"):
        mode = "shorts" if "--shorts" in a else ("long" if "--long" in a else None)
        a = [x for x in a if x not in ("--shorts", "--long")]
        mine = _arg(a, "--mine")
        n = _arg(a, "--channels", 14, int)
        words = _arg(a, "--niche")
        if not a:
            sys.exit('usage: python -m studio.nichefinder saturation <video / Short / channel link | "niche words"> [--niche "reddit stories"] '
                     '[--mine "impressions=.., ctr=.., views=.."]')
        saturation(" ".join(a), mine=mine, fresh=fresh, mode=mode, max_channels=n, words=words)
    elif cmd == "demand":
        n = max(5, min(100, _arg(a, "--n", 40, int)))
        q = " ".join(x for i, x in enumerate(a) if x != "--n" and (i == 0 or a[i - 1] != "--n")).strip()
        if not q:
            sys.exit('usage: python -m studio.nichefinder demand "<subject>" [--n 40] [--fresh]')
        if demand(q, n, fresh=fresh) is None:
            sys.exit(1)                               # a failed search: never exit 0 like an empty one (read as "no demand")
    elif cmd == "channel":
        vl = "--videos" in a; a = [x for x in a if x != "--videos"]
        c = fetch_channel(a[0], fresh=fresh)
        m = metrics(c); m.pop("spark")
        print(json.dumps({k: c.get(k) for k in ("id", "name", "url", "subs", "total_views", "video_count", "joined_text", "country")}, indent=1))
        print(json.dumps(m, indent=1, ensure_ascii=False))
        print("opportunity", opportunity(m))
        if vl:
            uploads(c)
    elif cmd == "analyze":
        analyze(a[0], fresh=fresh)
    elif cmd == "ideas":
        to = "--to-scripts" in a; fc = "--from-comments" in a; a = [x for x in a if x not in ("--to-scripts", "--from-comments")]
        ideas(a[0], to_scripts=to, angle=_arg(a, "--angle"), fresh=fresh, from_comments=fc)
    elif cmd == "clone":
        clone(a[0], name=_arg(a, "--name"))
    elif cmd == "save":
        save(a[0], a[1])
    elif cmd == "list":
        for r in requests():
            if r["status"] != "done":
                print(f"REQ {r['id']:34s} {r['status']:8s} {r['kind']:8s} {r.get('name')}")
        for x in analyses():
            print(f"ANA {x['id']}  {x['name']}  {x['verdict'] or '(no verdict yet)'}")
        for x in runs(10):
            print(f"RUN {x['id']}  {x['verdict']}  {x['n']} channels")
    elif cmd == "next":
        w = requests("waiting")
        if not w:
            print("no waiting niche requests"); return
        r = w[0]
        print(r["id"], r["kind"], r.get("name"), flush=True)  # the rid + kind first: a prompt that fails still says which request it was
        try:
            if r["kind"] == "comments":
                set_status(r["id"], "running", "Claude is reading the comments")
                p = _comments_mod().prompt_for(r["id"])
                print("PROMPT:", p, f"\n(kind comments: answer in its ```json layout, then: python -m studio.nichecomments save {r['id']} <answer.md>)")
            else:
                set_status(r["id"], "running", "Claude is analysing")
                print("PROMPT:", build_prompt(r["cid"], r["kind"], r.get("angle"), r.get("from_comments")))
        except BaseException as e:
            set_status(r["id"], "error", (str(e) or e.__class__.__name__)[:300])
            print(f"[error] request {r['id']} ({r['kind']}) could not be prepared: {e} - marked error; run `next` again for the next one")
            return
    elif cmd == "prompt":
        r = _j(D("requests", a[0] + ".json"))
        if r and r.get("kind") == "comments":
            print(_comments_mod().prompt_for(r["id"]))
        else:
            print(build_prompt(r["cid"], r["kind"], r.get("angle"), r.get("from_comments")) if r else build_prompt(a[0]))
    elif cmd == "selftest":
        sys.exit(0 if selftest() else 1)
    elif cmd == "auto":
        if a and a[0] == "--check":
            print("auto mode:", "ready" if auto_ok() else "not available (log in with `claude` once)")
        else:
            for r in ([_j(D("requests", a[0] + ".json"))] if a else requests("waiting")):
                if not r:
                    sys.exit(f"no niche request {a[0]}")
                try:
                    auto(r["id"])                     # a failure is marked error by auto(); the loop goes on with the next request
                except (Exception, SystemExit) as e:
                    print(f"[error] {r['id']} ({r.get('kind')}): {str(e)[:200]}")
                    if a:
                        raise
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): an outlier title with an emoji killed the finished run at its packaging ideas on a cp1252 console - it prints "?" now
    try:
        main(sys.argv[1:])
    except YtBlocked as e:                            # analyze / ideas / channel: the same polite stop as the saturation check
        sys.exit(str(e))
