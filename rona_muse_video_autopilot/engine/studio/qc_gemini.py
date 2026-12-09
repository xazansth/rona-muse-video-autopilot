# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Automatic footage QC with Gemini vision: look at contact sheets and flag clips that are talking heads,
slates/title cards/disclaimers, big burned-in text, watermarks, black frames or unrelated to the wanted shot."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, os, re, sys, time
from studio import tlsenv; tlsenv.ensure(every=0)   # (bug mxcc6o42: google.genai -> aiohttp makes TLS contexts as it is
#                                                     imported - a key-log path this process can no longer open is set aside first)
import truststore; truststore.inject_into_ssl()
from google.genai import types
from PIL import Image, ImageDraw, ImageFont
from studio import gemkeys as GK          # every Gemini key of .env: one pool (bug mwdh701b) - a used-up key rests, the next one asks

MODELS = GK.MODELS                        # the one model list (studio.plan_gemini uses it too)
PER = 12

PROMPT = """You are quality-checking B-roll clips for a documentary video. The image is a contact sheet; each tile is
one clip's frame with its shot number in a yellow box. For each tile I give what the shot SHOULD show.

Flag a tile as BAD if ANY of these is true:
- a person talking to the camera / vlog / interview / presenter (people simply working or walking are fine)
- a title card, intro slate, disclaimer, big readable text, subtitles burned into the picture, or a logo animation
- a visible watermark or channel banner covering the picture (a stock site's preview mark too: VIDEOHIVE, ENVATO, POND5,
  SHUTTERSTOCK, STORYBLOCKS, MOTION ARRAY, ADOBE STOCK, iSTOCK, GETTY IMAGES - even faint or see-through)
- a black / blank / nearly empty frame, a screen recording, a slide or diagram, a text-only screen (a list of book / chapter
  titles, a "to download this video click the link below" screen)
- clearly unrelated to the wanted subject (e.g. a car when a boat is wanted, soldiers, concerts)
Loose but plausible matches (generic marina, ocean, machinery, city, business stock footage) are FINE.

Shots (id: wanted):
{wanted}

Return ONLY JSON: {{"bad":[{{"id":<int>,"why":"<5 words>"}}]}}  (empty list if all fine)."""


# movie / comic / anime / game explainers (studio.commentary): the footage IS the work - a character's close-up, the film's title
# logo or a lettered comic panel is the right picture there, generic stock is the miss (it flagged trailers and kept stock)
PROMPT_WORK = """You are quality-checking the footage of a COMMENTARY video about a film / comic / anime / game. The image is a
contact sheet; each tile is one clip's frame with its shot number in a yellow box. For each tile I give what the shot SHOULD show.
The right footage is the WORK itself, from any upload: trailer / film / show / game frames (actors' and characters' close-ups, the
work's own title logo, its cinematic shots), comic panels, covers and pages (with their lettering), official stills and posters.

Flag a tile as BAD only if:
- generic stock / unrelated footage that is not from the named work (a random city, a storm, a man in armour, an office)
- a YouTuber / presenter / reaction face-cam, a podcast, or another channel's video essay with its own graphics
- another channel's logo / watermark over the work's picture (the work's own titles and credits, and an official clip
  channel's small corner logo, are fine); burnt-in captions / subtitles only on a tile marked (re-upload) - an official
  upload's own subtitles are fine
- fan art, an AI image, a toy / cosplay / merch photo instead of the official work
- a black / blank frame, or the WRONG work or character (another film / hero than the one wanted)

Shots (id: wanted):
{wanted}

Return ONLY JSON: {{"bad":[{{"id":<int>,"why":"<5 words>"}}]}}  (empty list if all fine)."""


def _font(size):
    for p in (os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "library", "fonts", "Montserrat-Bold.ttf"), r"C:\Windows\Fonts\arialbd.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def check(slug, only=None, log=print):
    """-> {shot id: why} for the clips Gemini flags. The key pool (studio.gemkeys): a model on which every key rests is skipped at
    once; when every key rests on every model the check stops AT ONCE and says so (it used to sleep ~4.4 min a chunk and then let
    the chunk pass unchecked - a 400-shot video = 34 chunks = ~2.5 h of waiting for "flagged 0") and returns what it has"""
    from dotenv import load_dotenv
    load_dotenv(".env")
    client = GK.client(log=log, tag="[qc]", timeout_ms=180_000)   # (a 3-min timeout: this call had none)
    root = os.path.join("projects", slug)
    plan = json.load(open(os.path.join(root, "plan.json"), encoding="utf-8"))
    reg = json.load(open(os.path.join(root, "sources.json"), encoding="utf-8"))
    want = {s["id"]: s.get("must_show") or (s.get("queries") or [""])[0] for s in plan["shots"]}
    from studio import commentary as _cm
    tmpl = PROMPT_WORK if _cm.for_plan(plan, slug)[0] else PROMPT
    ids = [i for i in want if reg.get(str(i), {}).get("file") and os.path.exists(os.path.join(root, "_thumbs", f"{i}.jpg"))
           and (only is None or i in only)]
    bad, gone, checked, stop = {}, set(), 0, ""
    f = _font(30)
    for n in range(0, len(ids), PER):
        if stop:
            break
        chunk = ids[n:n + PER]
        sheet = Image.new("RGB", (4 * 400, 3 * 225), (10, 10, 10))
        d = ImageDraw.Draw(sheet)
        for k, i in enumerate(chunk):
            im = Image.open(os.path.join(root, "_thumbs", f"{i}.jpg")).convert("RGB").resize((400, 225))
            x, y = (k % 4) * 400, (k // 4) * 225
            sheet.paste(im, (x, y))
            d.rectangle([x, y, x + 78, y + 38], fill=(245, 200, 0))
            d.text((x + 6, y + 3), str(i), fill=(0, 0, 0), font=f)
        sp = os.path.join(root, f"_qc_{n // PER}.jpg"); sheet.save(sp, quality=85)
        prompt = tmpl.format(wanted="\n".join(f"{i}: {want[i]}" + (" (re-upload)" if tmpl is PROMPT_WORK and reg.get(str(i), {}).get(
            "reupload") else "") for i in chunk))   # (2026-11-18 review: its subtitles are its uploader's - an official one's are fine)
        data = open(sp, "rb").read()
        for attempt in range(10):
            live = [m for m in MODELS if m not in gone and GK.usable(m)]
            if not live:                                   # every key rests on every model: stop now, say until when
                err = GK.none_left([m for m in MODELS if m not in gone] or MODELS)
                if err.soon and attempt < 9:
                    time.sleep(max(1.0, min(GK.SOON_S, err.until - time.time())))
                    continue
                stop = err.line
                break
            model = live[attempt % len(live)]
            try:
                r = client.models.generate_content(model=model, contents=[types.Part.from_bytes(data=data, mime_type="image/jpeg"), prompt],
                                                   config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.2))
                res = json.loads(re.sub(r"^```(?:json)?|```$", "", (r.text or "").strip()).strip())
                for b in res.get("bad", []):
                    if int(b["id"]) in chunk:
                        bad[int(b["id"])] = b.get("why", "")
                checked += len(chunk)
                break
            except GK.ModelMissing:                        # offered to none of the keys' projects: out for this check
                gone.add(model)
            except GK.Resting:                             # every key rests on this model now: the next model at once
                continue
            except Exception as e:
                log(f"[qc] {model} failed ({str(e)[:80]})")
                time.sleep(min(45, 4 + attempt * 5))
        os.remove(sp)
    if stop:
        log(f"[qc] Gemini can't check footage now: {GK.scrub(stop)[:300]} - checked {checked} of {len(ids)} clips, the rest are not "
            f"checked")
    log(f"[qc] checked {checked if stop else len(ids)} clips, flagged {len(bad)}: {sorted(bad)}")
    return bad


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    print(check(sys.argv[1]))
