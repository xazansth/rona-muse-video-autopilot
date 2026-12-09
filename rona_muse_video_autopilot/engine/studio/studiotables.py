# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""YouTube Studio's OTHER tables (the AI assistant tab, BETA - studio/flags.py assistant()): who watches and where the views come from,
the member's own numbers read from Studio's own export like the Content table (studio/studiocsv.py) - never from YouTube's servers.

Where members get them: YouTube Studio -> Analytics -> Advanced mode -> the table's tab (Traffic source, Geography, Viewer age, Viewer
gender, Device type, Subscription status, New and returning viewers) and the period -> Export current view -> Comma-separated values
(.csv). Each export is a ZIP with "Table data.csv" (one row per traffic source / country / age group ...), "Chart data.csv" (one row a
day: skipped) and "Totals.csv". The table is told by its FIRST header (the table's name in the member's Studio language: English,
French, Spanish, German, Portuguese, Italian, Dutch); its numbers by studiocsv's own header words.

  python -m studio.studiotables <file.zip | Table data.csv>      prints what it read (the table, each row and its share)

parse(data, name="") -> {"kind": traffic | geo | age | gender | device | subscribed | returning, "rows": [{label, key, views, share,
watch_h, watch_share, avd, pct, impressions, ctr, subs}] (biggest first), "period": "2026-10-21 to 2026-11-18" | None (the ZIP's name),
"source"}. share / watch_share = % of the table's views / watch time (Studio's own "(%)" column when it has one, else the row over all
rows). key = the row in this tool's words (search, browse, suggested, shorts, external ... / tv, mobile, computer, tablet / yes, no /
new, returning / female, male / 18-24 ...; "" = not one it knows). A Content table (one row per video) raises NotThisTable (studiocsv
reads that one); anything else stops with a plain-words SystemExit (never a stack trace). Nothing leaves this PC.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import os, re, sys

from studio import studiocsv as SC

KINDS = ("traffic", "geo", "age", "gender", "device", "subscribed", "returning")
HOWTO = ("In YouTube Studio: Analytics -> Advanced mode -> pick the table (Traffic source, Geography, Viewer age, Viewer gender, Device "
         "type, Subscription status) and the period -> Export current view (the arrow at the top right) -> Comma-separated values (.csv). "
         "Drop the ZIP it downloads here.")
# the table's FIRST header = its name in the member's Studio language (accents removed, lower case). Order matters: "Subscription
# source" (where the subscribers came from) is a table this tool does not read, never "Subscription status".
_KIND_RX = [
    ("", r"(subscri|abonn|suscrip|inscri|iscri).*(source|quelle|fuente|origem|origine|bron)"),
    ("subscribed", r"(subscri|abonn|suscrip|inscri|iscri|\babo).*(status|statut|estado|stato)|(status|statut|estado|stato).*(subscri|abonn|suscrip|inscri|iscri|\babo)|abostatus|abonnementsstatus"),
    ("returning", r"returning|recurrent|wiederkehrend|recorrent|ricorrent|terugkerend|nouveaux et|new and"),
    ("traffic", r"traffic|trafic|trafico|trafego|traffico|besucherquelle|zugriffsquelle|verkeersbron"),
    ("device", r"device|appareil|dispositivo|gerat|apparaat"),
    ("gender", r"gender|\bsexe\b|genero|geschlecht|\bgenere\b|geslacht|\bsexo\b"),
    ("age", r"\bage\b|\bedad\b|\balter\b|\bidade\b|\beta\b|leeftijd"),
    ("geo", r"geograph|geograf|\bcountry\b|\bpays\b|\bpais\b|\bland\b|\blanden\b"),
]
# a row in this tool's words (the labels are Studio's, in the member's language). The traffic names are YouTube's own in each language
# (support.google.com/youtube/answer/9314355, read 2026-11-21 - German "Funktionen zur Auswahl von Inhalten", Italian "Video consigliati",
# Dutch "Aanbevolen video's", Italian "Sorgenti esterne", Spanish "Páginas de canal", Portuguese "Origens diretas ou desconhecidas" were
# read as "" before: their shares never counted)
_ROW_RX = {
    "traffic": [("search", r"search|recherche|busqueda|suche|pesquisa|ricerca|zoek"), ("shorts", r"\bshorts\b"),
                ("browse", r"brows|navigation|exploracion|explorar|navegacao|navigazione|esplora|blader|startseite|auswahl von inhalten"),
                ("suggested", r"suggest|sugger|suger|sugerid|vorgeschlagen|consigliat|aanbevolen|voorgesteld"),
                ("external", r"extern|estern"), ("notifications", r"notif|benachrichtig|melding"),
                ("channel", r"channel page|pages? de (la )?chaine|kanalseite|pagin[ae]s? d[eo]l? canal|kanaalpagina"),
                ("playlists", r"playlist|lista|afspeellijst"),
                ("direct", r"direct|direkt|diret|unknown|inconnu|desconocid|desconhecid|sconosciut|unbekannt|onbekend")],
    "device": [("tv", r"\btv\b|television|televiseur|televisor|televisao|televisione|fernseh|televisie"), ("tablet", r"tablet|tablette"),
               ("mobile", r"mobil|phone|telefon|telefoon|movil|handy|celular|cellulare|smartphone"),
               ("computer", r"computer|ordinateur|ordenador|computador|\bpc\b|desktop"), ("console", r"console|konsole|consola")],
    "subscribed": [("no", r"\bnot\b|\bnon\b|\bno\b|nicht|\bnao\b|niet|ohne"), ("yes", r".")],
    "returning": [("returning", r"returning|recurrent|wiederkehrend|recorrent|ricorrent|terugkerend|connus|habituel"), ("new", r".")],
    "gender": [("female", r"female|femme|femenin|mujer|weiblich|feminin|donna|vrouw|femmin"),
               ("male", r"\bmale\b|homme|masculin|hombre|mannlich|maschi|\buomo\b|\bman\b|\bmen\b")],
}
NUMS = ("views", "share", "watch_h", "watch_share", "avd", "pct", "impressions", "ctr", "subs")


class NotThisTable(Exception):
    """a Content table (one row per video): studio/studiocsv.py reads it (autopilot.import_studio)"""


def kind_of(header):
    """a table's first header -> traffic | geo | age | gender | device | subscribed | returning, "" (a table this tool does not read)
    or None (not a table name it knows)"""
    h = SC._plain(header)
    if not h:
        return None
    return next((k for k, rx in _KIND_RX if re.search(rx, h)), None)


def row_key(kind, label):
    """a row's label -> its key in this tool's words ("" = not one it knows); an age group -> "18-24" / "65+" """
    p = SC._plain(label)
    if kind == "age":                                  # "Age 18–24" / "18-24 ans" / "65+" (the dash is read before accents are dropped)
        raw = str(label or "")
        m = re.search(r"(\d{2})\D{1,4}(\d{2})", raw) or re.search(r"(\d{2})\s*\+", raw)
        return (f"{m.group(1)}-{m.group(2)}" if m.lastindex == 2 else f"{m.group(1)}+") if m else ""
    for k, rx in _ROW_RX.get(kind, []):
        if re.search(rx, p):
            return k
    return ""


def _col(header):
    """a number column -> its field: Studio's "(%)" share columns first (Views (%), Watch time (hours) (%)), then studiocsv's words"""
    k = SC._exact_key(header)
    if k.endswith("(%)"):
        f = SC.field_of(k[:-3].strip())
        if f == "views":
            return "share"
        if f == "watch_h":
            return "watch_share"
    f = SC.field_of(header)
    return f if f in NUMS else None


def _texts(data, name=""):
    """bytes / str / a path -> [(csv text, source label)]: every CSV of a ZIP, else the one text"""
    if isinstance(data, str) and len(data) < 1024 and "\n" not in data and os.path.isfile(data):
        name = name or os.path.basename(data)
        data = SC.read_file(data, HOWTO)               # (the size checked before the read; a locked file = plain words)
    if isinstance(data, str):
        return [(data, "pasted" if "\t" in data.split("\n", 2)[0] or not name else "csv")]
    if len(data) > SC.MAX_BYTES:
        raise SystemExit(SC.TOO_BIG + HOWTO)
    if data[:2] != b"PK":
        return [(SC._decode(data), "csv")]
    z = SC.open_zip(data, HOWTO)
    return [(SC.zip_text(z, n, HOWTO), "zip:" + os.path.basename(n)) for n in SC.zip_names(z)]


def parse(data, name=""):
    found_other = False
    for text, src in _texts(data, name):
        rows = SC._rows(text)
        for i, r in enumerate(rows[:10]):
            if not r or not str(r[0]).strip():
                continue
            first = r[0]
            if re.search(SC.DATE_HEAD, SC._exact_key(first)):
                break                                  # Chart data.csv / Totals.csv: one row a day
            if SC.field_of(first) in ("id", "title"):
                raise NotThisTable(src)
            k = kind_of(first)
            if k:
                return _read(rows, i, k, src, name)
            found_other = found_other or k == "" or bool(re.search(r"[^\x00-\x7f]", first))
            break
    if found_other:
        raise SystemExit("This tool reads Traffic source, Geography, Viewer age, Viewer gender, Device type and Subscription status "
                         "(and Content). If your YouTube Studio is in another language, switch it to English (your profile picture -> "
                         "Language) and export again. " + HOWTO)
    raise SystemExit("This doesn't look like a YouTube Studio export of a table (Traffic source, Geography, Viewer age ...). " + HOWTO)


def _read(rows, hi, kind, src, name):
    cols = {}
    for k, c in enumerate(rows[hi]):
        f = _col(c) if k else None
        if f and f not in cols.values():
            cols[k] = f
    if not cols:
        raise SystemExit(f"The {kind} table has no numbers this tool knows (Views, Watch time, Average view duration). " + HOWTO)
    out = []
    for r in rows[hi + 1:]:
        if not r or not any(str(c).strip() for c in r):
            continue
        label = str(r[0]).strip()
        if not label or SC._plain(label) in SC.TOTAL:
            continue
        d = {"label": label, "key": row_key(kind, label)}
        for k, f in cols.items():
            v = r[k] if k < len(r) else ""
            d[f] = SC.secs(v) if f == "avd" else SC.num(v, pct=f in ("ctr", "pct", "share", "watch_share"),
                                                        whole=f in ("views", "impressions", "subs"))
        if all(d.get(x) is None for x in NUMS):
            continue
        out.append(d)
    if not out:
        raise SystemExit(f"The {kind} table has its columns but no rows. " + HOWTO)
    for f, base in (("share", "views"), ("watch_share", "watch_h")):
        if all(d.get(f) is None for d in out):
            tot = sum(d.get(base) or 0 for d in out)
            for d in out:
                d[f] = round(100 * (d.get(base) or 0) / tot, 1) if tot and d.get(base) is not None else None
    out.sort(key=lambda d: -((d.get("share") if d.get("share") is not None else d.get("watch_share")) or d.get("views") or 0))
    m = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})", name or "")
    return {"kind": kind, "rows": out, "period": f"{m.group(1)} to {m.group(2)}" if m else None, "source": src}


def share(tbl, key, field="share"):
    """the % of one row key in a parsed table (several rows with that key are added up) -> float | None"""
    if not tbl:
        return None
    xs = [r.get(field) for r in tbl.get("rows") or [] if r.get("key") == key and r.get(field) is not None]
    return round(sum(xs), 1) if xs else None


def main(a):
    if not a:
        print(__doc__)
        return
    try:
        res = parse(a[0])
    except NotThisTable:
        print("That is the Content table (one row per video): `python -m studio.autopilot studio <file>` reads it.")
        return
    except SystemExit as e:
        print(e)
        return
    print(f"{res['kind']} ({res['source']}{', ' + res['period'] if res.get('period') else ''}): {len(res['rows'])} rows")
    for r in res["rows"][:12]:
        print("  ", {k: v for k, v in r.items() if v not in (None, "")})


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()
    main(sys.argv[1:])
