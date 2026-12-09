# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""YouTube Studio export reader (the member's OWN numbers: impressions, CTR, average view duration, retention per video).

Where members get it: YouTube Studio -> Analytics -> Advanced mode -> Content (one row per video) -> Export current view ->
Comma-separated values (.csv). YouTube gives a ZIP with "Table data.csv" (one row per video + a "Total" row), "Chart data.csv" and
"Totals.csv"; this reads the ZIP, the "Table data.csv" inside it, or the table pasted from the Studio page (tab-separated). Headers are
matched by their words in English, French, Spanish, German, Portuguese and Italian, so a Studio in another language works too.

  python -m studio.studiocsv <file.zip | Table data.csv | pasted.txt>     prints what it read (columns, rows, the Total row)

parse(data, name="") -> {"rows": [{id, title, published, dur, views, watch_h, subs, impressions, ctr, avd, pct, stayed}], "columns": [...],
"total": {...} | None, "skipped": n, "source": "zip:Table data.csv" | "csv" | "pasted", "period": "2026-07-16 to 2026-08-13" | None (from the
ZIP's name: "Content <from>_<to> <channel>")}. Real 2026 exports were checked: exact header names (EN / DE / ES / FR / TR / JA, the
2026 "Thumbnail impressions" names) win over a guess, and a guess never takes a look-alike number (end-screen clicks, Premium watch
time, subscribers gained, views from playlists); in a ZIP the per-video table is found by its header (Tabellendaten.csv in German). Numbers: ctr / pct / stayed in percent (4.5 =
4.5 %), avd / dur in seconds, watch_h in hours. A file that is not a Studio export stops with a plain-words SystemExit (never a stack
trace). Nothing leaves this PC.
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import csv, io, os, re, sys, time, unicodedata, zipfile

MAX_BYTES = 20 * 1024 * 1024        # a lifetime export of a big channel is ~1-3 MB; more is not a Studio export
HOWTO = ("In YouTube Studio: Analytics -> Advanced mode -> pick Content (one row per video) and the period (Lifetime is best) -> "
         "Export current view (the arrow at the top right) -> Comma-separated values (.csv). Drop the ZIP it downloads here (or the "
         "\"Table data.csv\" inside it), or copy the table from that page and paste it.")

# 1. EXACT header names seen in real exports (lower case, accents kept) - they always win over a guess
EXACT = {
    # English (2022-2026; "Thumbnail impressions / click-through rate" is the 2026 name of the same two numbers)
    "content": "id", "video": "id", "video title": "title", "video publish time": "published", "duration": "dur", "views": "views",
    "watch time (hours)": "watch_h", "subscribers": "subs", "impressions": "impressions", "thumbnail impressions": "impressions",
    "impressions click-through rate (%)": "ctr", "thumbnail click-through rate (%)": "ctr", "average view duration": "avd",
    "average percentage viewed (%)": "pct", "stayed to watch (%)": "stayed",
    # German
    "videos": "id", "inhalt": "id", "videotitel": "title", "veröffentlichungszeitpunkt des videos": "published", "dauer": "dur",
    "aufrufe": "views", "wiedergabezeit (stunden)": "watch_h", "abonnenten": "subs", "impressionen": "impressions",
    "klickrate der impressionen (%)": "ctr", "durchschnittliche wiedergabedauer": "avd",
    "durchschnittliche wiedergabedauer in prozent (%)": "pct", "durchschnittlich angesehener prozentsatz (%)": "pct",
    # Spanish
    "contenido": "id", "título del video": "title", "título del vídeo": "title", "duración": "dur", "visualizaciones": "views",
    "tiempo de visualización (horas)": "watch_h", "suscriptores": "subs", "impresiones": "impressions",
    "tasa de clics de las impresiones (%)": "ctr", "duración media de las visualizaciones": "avd", "porcentaje medio visto (%)": "pct",
    # French
    "contenu": "id", "titre de la vidéo": "title", "heure de publication de la vidéo": "published", "durée": "dur", "vues": "views",
    "durée de visionnage (heures)": "watch_h", "abonnés": "subs", "taux de clics des impressions (%)": "ctr",
    "durée moyenne de visionnage": "avd", "pourcentage moyen regardé (%)": "pct", "pourcentage moyen de visionnage (%)": "pct",
    "pourcentage moyen de vidéo regardé (%)": "pct",
    # Portuguese / Italian
    "conteúdo": "id", "título do vídeo": "title", "duração": "dur", "visualizações": "views", "tempo de exibição (horas)": "watch_h",
    "inscritos": "subs", "impressões": "impressions", "taxa de cliques de impressões (%)": "ctr", "duração média da visualização": "avd",
    "contenuto": "id", "titolo del video": "title", "durata": "dur", "visualizzazioni": "views", "impressioni": "impressions",
    # Turkish
    "i̇çerik": "id", "içerik": "id", "görüntüleme": "views", "ortalama görüntüleme süresi": "avd", "ortalama görüntüleme yüzdesi (%)": "pct",
    "i̇zlemeye devam edenler (%)": "stayed", "izlemeye devam edenler (%)": "stayed", "gösterimler": "impressions",
    # Japanese
    "コンテンツ": "id", "動画のタイトル": "title", "サムネイルのインプレッション": "impressions", "インプレッション数": "impressions",
    "サムネイルのクリック率 (%)": "ctr", "インプレッションのクリック率 (%)": "ctr", "平均視聴時間": "avd", "平均視聴率 (%)": "pct", "視聴回数": "views",
}
# 2. a guess from the header's words (accents removed) for the languages / names not listed above - never for a column that is a
#    DIFFERENT number of the same family (end screens, Premium, playlists, gained / lost, engaged / unique views, per viewer)
NOT = r"end ?screen|premium|playlist|gained|lost|gewonnen|verloren|engaged|unique|per viewer|returning|new viewers|casual|regular|hype|shares|likes|comments|card|from |zuschauer pro"
FIELDS = [
    ("pct", r"(percent|pourcent|porcent|prozent|percentual|percentuale|yuzde).*(view|regard|vist|angesehen|visualiz|guard|visionnage|wiedergabe|goruntuleme)|"
            r"(view|regard|vist|angesehen|visualiz|guard|wiedergabe|goruntuleme).*(percent|pourcent|porcent|prozent|percentual|percentuale|yuzde)"),
    ("ctr", r"click-?through|taux de clics|tasa de clics|klickrate|taxa de cliques|percentuale di clic|tiklama orani|\bctr\b"),
    ("stayed", r"stayed|swiped|balay|desliz|wegg?ewisch|scorr|devam eden|se quedaron|sono rimast"),
    ("avd", r"(average|moyen|medi[ao]|promedio|durchschnitt|ortalama).*(view duration|duree|duracion|dauer|duracao|durata|suresi)"),
    ("watch_h", r"(watch time|visionnage|visualizacion|wiedergabezeit|exibicao|visualizzazione).*(hour|heure|hora|stunde|ore)"),
    ("impressions", r"impression|impresion|impressao|impressoes|impressionen|impressioni|gosterim"),
    ("subs", r"^(subscri|abonn|suscrip|inscrit|iscritt)"),
    ("views", r"^(views|vues|visualizaciones|aufrufe|visualizacoes|visualizzazioni|goruntuleme)$"),
    ("dur", r"^(duration|duree|duracion|dauer|duracao|durata|sure)$"),
    ("published", r"publi|veroffentlich|pubblica|yayin"),
    ("title", r"title|titre|titulo|titel|titolo|baslik"),
    ("id", r"^(content|contenu|contenido|inhalt|conteudo|contenuto|video id|videos?|icerik)$"),
]
NUMERIC = {"impressions", "ctr", "views", "avd", "pct", "stayed", "watch_h"}
DATE_HEAD = r"^(date|datum|fecha|data|tarih|日付|giorno|jour)$"
TOTAL = {"total", "totals", "totale", "totaal", "gesamt", "insgesamt", "total general", "totales"}
_MON = {m: i + 1 for i, ms in enumerate(["jan janv ene gen", "feb fev fevr febr", "mar mars marz", "apr avr abr", "may mai mayo mag maio",
                                          "jun juin giu", "jul juil lug", "aug aout ago", "sep sept set", "oct okt out ott",
                                          "nov", "dec dez dic"]) for m in ms.split()}


def _plain(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", s.replace("\ufeff", "")).strip()


def _exact_key(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", str(s or "")).replace("\ufeff", "")).strip().lower()


def field_match(header):
    """-> (field, exact?) or (None, False): an exact real-export name first, else a guess from its words (never a look-alike number)"""
    k = _exact_key(header)
    if k in EXACT:
        return EXACT[k], True
    h = _plain(header)
    if not h or re.search(NOT, h):
        return None, False
    return next(((f, False) for f, rx in FIELDS if re.search(rx, h)), (None, False))


def field_of(header):
    return field_match(header)[0]


def _columns(row):
    """{column index: field} - per field the EXACT header wins over a guess, and among guesses the first column"""
    best = {}
    for k, c in enumerate(row):
        fd, ex = field_match(c)
        if fd and (fd not in best or ex and not best[fd][1]):
            best[fd] = (k, ex)
    return {k: fd for fd, (k, _) in best.items()}


def num(v, pct=False, whole=False):
    """a Studio number -> float: '1,234' / '1 234' / '1.234' (thousands), '4.5' / '4,5' (decimals), '4.5%', '—' -> None.
    whole = a count (views, impressions, subscribers): '1.234' is then one thousand two hundred thirty-four, never 1.234"""
    s = str(v if v is not None else "").strip().replace(" ", "").replace(" ", "").replace(" ", "").replace("%", "").replace("'", "")
    if not s or s in ("-", "—", "–", "n/a", "N/A"):
        return None
    if "," in s and "." in s:
        s = s.replace(",", "") if s.rfind(".") > s.rfind(",") else s.replace(".", "").replace(",", ".")
    elif "," in s:
        head, _, tail = s.rpartition(",")
        s = head.replace(",", "") + ("" if not pct and len(tail) == 3 and head not in ("0", "-0") else ".") + tail
    elif s.count(".") > 1 or (whole and re.fullmatch(r"-?\d{1,3}(\.\d{3})+", s)):
        s = s.replace(".", "")
    try:
        return float(s)
    except ValueError:
        return None


def secs(v):
    """'0:04:12' / '4:12' / '252' / '252.5' -> seconds"""
    s = str(v or "").strip()
    if re.fullmatch(r"\d+(:\d{1,2}){1,2}(\.\d+)?", s):
        t = 0.0
        for p in s.split(":"):
            t = t * 60 + float(p)
        return t
    return num(s)


def when(v):
    """a Studio date ('Oct 3, 2025', '3 oct. 2025', '2025-10-03', '03/10/2025') -> epoch (local noon) or None"""
    s = _plain(v)
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", s)
    if m:
        y, mo, d = map(int, m.groups())
    else:
        m = re.search(r"([a-z]+)\.? (\d{1,2}),? (\d{4})", s) or re.search(r"(\d{1,2})\.? (?:de )?([a-z]+)\.?,? (?:de )?(\d{4})", s)
        if m and m.group(1).isalpha():
            mo, d, y = _MON.get(m.group(1)[:4].rstrip("."), _MON.get(m.group(1)[:3])), int(m.group(2)), int(m.group(3))
        elif m:
            d, mo, y = int(m.group(1)), _MON.get(m.group(2)[:4], _MON.get(m.group(2)[:3])), int(m.group(3))
        else:
            m = re.search(r"(\d{1,2})[/.](\d{1,2})[/.](\d{4})", s)
            if not m:
                return None
            a, b, y = map(int, m.groups())
            d, mo = (a, b) if a > 12 else (b, a) if b > 12 else (a, b)      # ambiguous 03/04: day first (most Studio languages)
    try:
        return time.mktime((y, mo, d, 12, 0, 0, 0, 0, -1)) if mo else None
    except (OverflowError, ValueError, TypeError):
        return None


ZIP_FILES = 12                      # files of a ZIP read at most (a Studio export holds 3: Table data, Chart data, Totals)
TOO_BIG = "That file is too big for a YouTube Studio export (over 20 MB). "


def read_file(path, howto=None):
    """a file's bytes for the parsers: the size checked BEFORE the read (2026-11-22 review: `studio --latest` scans the Downloads
    folder, and a multi-GB footage ZIP there was read whole into memory before the 20 MB check) and never more than MAX_BYTES read;
    a file that cannot be read (locked, gone, no permission) -> SystemExit in plain words, never a traceback (howto: the
    caller's own export steps)"""
    howto = HOWTO if howto is None else howto
    try:
        if os.path.getsize(path) > MAX_BYTES:
            raise SystemExit(TOO_BIG + howto)
        with open(path, "rb") as fh:
            data = fh.read(MAX_BYTES + 1)
    except OSError as e:
        raise SystemExit(f"That file could not be read ({e.strerror or type(e).__name__}) - close it in any other program and try "
                         "again. " + howto) from None
    if len(data) > MAX_BYTES:                          # (it grew while being read)
        raise SystemExit(TOO_BIG + howto)
    return data


def open_zip(data, howto=None):
    """a ZIP's bytes -> its zipfile.ZipFile; a damaged one (or one this Python cannot open) -> SystemExit in plain words"""
    try:
        return zipfile.ZipFile(io.BytesIO(data))
    except Exception:                                  # noqa: BLE001 - BadZipFile, and the rare LargeZipFile / ValueError / OSError
        raise SystemExit("That ZIP file is damaged - download the export from YouTube Studio again. "
                         + (HOWTO if howto is None else howto)) from None


def zip_text(z, n, howto=None):
    """one CSV of a ZIP as text; a member that cannot be read - encrypted (RuntimeError), a compression this Python lacks such as
    Deflate64 (NotImplementedError), a CRC error (BadZipFile), a broken stream (zlib.error, EOFError) - -> SystemExit in plain words"""
    try:
        return _decode(z.read(n))
    except Exception:                                  # noqa: BLE001 - every way a ZIP member fails to read is "not this export"
        raise SystemExit("A file inside that ZIP could not be read (damaged, password-protected or packed in a way this tool cannot "
                         "open) - download the export from YouTube Studio again. " + (HOWTO if howto is None else howto)) from None


def zip_names(z):
    """the CSV / TSV / TXT files of a ZIP that could be a Studio table (each at most MAX_BYTES unpacked, at most ZIP_FILES of them)"""
    return [n for n in z.namelist() if n.lower().endswith((".csv", ".tsv", ".txt")) and not n.startswith("__MACOSX")
            and z.getinfo(n).file_size <= MAX_BYTES][:ZIP_FILES]


def _text_of(data, name=""):
    """bytes / str / a path -> (csv text, source label)"""
    if isinstance(data, str) and len(data) < 1024 and "\n" not in data and os.path.isfile(data):
        name = name or os.path.basename(data)
        data = read_file(data)
    if isinstance(data, str):
        return data, "pasted" if "\t" in data.split("\n", 2)[0] or not name else "csv"
    if len(data) > MAX_BYTES:
        raise SystemExit(TOO_BIG + HOWTO)
    if data[:2] == b"PK":
        z = open_zip(data)
        names = zip_names(z)
        best, pick = -1, None                      # the table = per video, not per day: the file names are translated
        for n in names:                            # (Tabellendaten.csv), so the header decides, never the name
            t = zip_text(z, n)
            first = next((r for r in _rows(t)[:3] if any(c.strip() for c in r)), [])
            if not first or re.search(DATE_HEAD, _exact_key(first[0])):
                continue
            cols = _columns(first)
            sc = len(cols) + (5 if "id" in cols.values() else 0)
            if sc > best:
                best, pick, data = sc, n, t
        if not pick or best < 2:
            raise SystemExit("This ZIP has no \"Table data.csv\" (one row per video) in it. " + HOWTO)
        return data, "zip:" + os.path.basename(pick)
    return _decode(data), "csv"


def _decode(data):
    for enc in ("utf-8-sig", "utf-16", "cp1252", "latin-1"):
        if enc == "utf-16" and data[:2] not in (b"\xff\xfe", b"\xfe\xff"):
            continue
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", "replace")


def _rows(text):
    lines = [l for l in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    first = next((l for l in lines if l.strip()), "")
    delim = "\t" if "\t" in first else ";" if first.count(";") > first.count(",") else ","
    return list(csv.reader(io.StringIO("\n".join(lines)), delimiter=delim))


def parse(data, name=""):
    text, src = _text_of(data, name)
    rows = _rows(text)
    hi, cols = None, {}
    for i, r in enumerate(rows[:40]):                      # the header: the first row with 2+ known columns, one of them a number column
        f = _columns(r)
        if len(f) >= 2 and set(f.values()) & NUMERIC:
            hi, cols = i, f
            break
    if hi is None:
        if rows and any(re.search(r"[^\x00-\x7f]", c) for c in rows[0]) and len(rows) > 1 and len(rows[0]) >= 4:
            raise SystemExit("This looks like a YouTube Studio export in a language this tool cannot read yet. Switch YouTube Studio to "
                             "English (your profile picture -> Language), export again and drop that file. " + HOWTO)
        raise SystemExit("This doesn't look like a YouTube Studio export: no Views / Impressions / CTR / view-duration columns found. " + HOWTO)
    out, total, skipped = [], None, 0
    for r in rows[hi + 1:]:
        if not any(c.strip() for c in r):
            continue
        d = {}
        for k, fd in cols.items():
            v = r[k].strip() if k < len(r) else ""
            if fd in ("id", "title"):
                d[fd] = v or None
            elif fd == "published":
                d[fd] = when(v)
            elif fd in ("avd", "dur"):
                d[fd] = secs(v)
            else:
                d[fd] = num(v, pct=fd in ("ctr", "pct", "stayed"), whole=fd in ("views", "impressions", "subs"))
        first = _plain(r[0]) if r else ""
        if first in TOTAL or _plain(d.get("id")) in TOTAL or _plain(d.get("title")) in TOTAL and not d.get("id"):
            total = d
            continue
        vid = d.get("id")
        if vid and not re.fullmatch(r"[\w-]{11}", vid):     # a Content column that holds titles (some pasted tables)
            d.setdefault("title", vid) if not d.get("title") else None
            d["id"] = None
        if not d.get("id") and not d.get("title"):
            skipped += 1
            continue
        if all(d.get(k) is None for k in ("views", "impressions", "ctr", "avd", "pct", "stayed", "watch_h")):
            skipped += 1
            continue
        for k, top in (("ctr", 100), ("stayed", 100), ("pct", 1000)):    # % viewed passes 100 on a looping Short (101.2)
            if d.get(k) is not None and not 0 <= d[k] <= top:
                d[k] = None
        out.append(d)
    if not out:
        raise SystemExit("The export has its columns but no video rows. In Advanced mode pick Content (one row per video), "
                         "not a date or traffic-source view. " + HOWTO)
    m = re.search(r"(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})", name or "")
    return {"rows": out, "columns": sorted(set(cols.values())), "total": total, "skipped": skipped, "source": src,
            "period": f"{m.group(1)} to {m.group(2)}" if m else None}


def main(a):
    if not a:
        print(__doc__); return
    try:
        res = parse(a[0])
    except SystemExit as e:
        print(e); return
    print(f"{res['source']}: {len(res['rows'])} videos, columns {', '.join(res['columns'])}" + (f", {res['skipped']} rows skipped" if res["skipped"] else ""))
    for r in res["rows"][:10]:
        print("  ", {k: v for k, v in r.items() if v is not None})


if __name__ == "__main__":
    from studio.progress import live_output
    live_output()                                    # 2026-11-16 (bug mwjt1kab): a title / name with an emoji prints as "?" on a cp1252 console, never a crash
    main(sys.argv[1:])
