# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""Searches that read like the narration -> searches (2026-11-04, tests 11 + 12): "Petrol engine then an electric" (a must_show's
first 5 words), "Rossso III" (the transcript's typo), "Mercury Marine outboard lighter than competitor", "why Spain stayed out of
WWII". 22 of test 12's 157 first-look misses were shots the fetch found NO clip for, several of them on searches like these.
The planner's finish (studio.plan_gemini: both planners) and the review's redo (requery) clean every search with it."""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import re

_NARR_Q = {"then", "than", "because", "which", "would", "could", "should", "might", "must", "instead", "whereas", "although",
           "though", "unless", "whether", "yet"}
_QSTART = {"why", "how", "what", "when", "where", "who", "whose", "whom", "does", "did", "do", "is", "are", "was", "were", "can"}
_FILLER_Q = {"a", "an", "the", "then", "and", "or", "but", "so", "that", "this", "these", "those", "it", "its", "is", "was", "are",
             "were", "be", "been", "being", "has", "have", "had", "will", "would", "could", "should", "can", "just", "also", "very",
             "really", "still", "even", "ever", "never", "almost", "showing", "shows", "show", "of", "to", "for", "with", "from", "by",
             "on", "in", "at", "into", "onto", "while", "as", "than", "because", "which", "his", "her", "their", "our", "my",
             "your", "them", "they", "he", "she", "we", "you"}
# the end of a search: only words a search never ends on - not the particles of "close up", "plug in", "shut down", "turn on"
_TAIL_Q = {"a", "an", "the", "then", "and", "or", "but", "so", "that", "this", "these", "those", "it", "its", "is", "was", "are",
           "were", "be", "been", "being", "has", "have", "had", "will", "would", "could", "should", "can", "of", "to", "for", "with",
           "from", "by", "as", "than", "because", "which", "while", "his", "her", "their", "our", "my", "your"}
# a description's clause cut at n words can end on a preposition ("Oil tanker ship travelling across")
_DESC_TAIL = _FILLER_Q | {"across", "around", "near", "after", "before", "over", "under", "during", "like", "showing", "being"}


def fix_typos(q):
    """'Rossso' -> 'Rosso': three of one LOWER-CASE letter is a typo in English and in names (a transcript's / a planner's slip);
    capitals are left alone - Roman numerals ("Rosso III", "Super Bowl XXX"), "ZZZ" """
    return re.sub(r"([a-z])\1{2,}", r"\1\1", q)


def clean_query(q):
    """a search that reads like the narration -> a search: typos (triple letters) fixed, a question's opening word out ("why Spain
    stayed out of WWII" -> "Spain stayed out of WWII"), cut at a narration word in lower case ("... outboard lighter than
    competitor" -> "... outboard lighter"; capitalised words are names: "May 1940", "Will Smith" stay) and filler words off its
    ends. Never shorter than 2 words: a query it cannot clean comes back as it was (typo fixed)."""
    q = " ".join(fix_typos(str(q or "")).split())
    ws = q.split()
    if len(ws) < 3:
        return q
    if ws[0].lower() in _QSTART and ws[0][:1].islower():
        ws = ws[1:]
    cut = next((i for i, w in enumerate(ws) if w in _NARR_Q), None)       # (exact lower-case word: names keep their capital)
    if cut is not None:
        before, after = ws[:cut], ws[cut + 1:]
        content = lambda part: [w for w in part if w.lower().strip(",.;:") not in _FILLER_Q]
        ws = before if len(content(before)) >= 2 else after if len(content(after)) >= 2 else ws
    while ws and ws[-1].lower().strip(",.;:") in _TAIL_Q:
        ws = ws[:-1]
    while ws and ws[0].lower().strip(",.;:") in _TAIL_Q and ws[0][:1].islower():
        ws = ws[1:]
    out = " ".join(w.strip(",;:") for w in ws)
    return out if len(out.split()) >= 2 else q


def search_from(text, n=6):
    """a must_show (what the line needs on screen, written as a description) -> a search: split into its clauses (commas, ';',
    ' then ', ' while ', ' and then '), the clause with the most content words, filler words out, typos fixed, up to n words -
    "Petrol engine, then an electric bike charging" -> "electric bike charging" (was "Petrol engine then an electric").
    '' when no clause keeps 2 words"""
    t = fix_typos(re.sub(r"[^\w\s\-,;]", " ", str(text or "")))
    best = []
    for part in re.split(r"[,;]|\b(?:and then|then|while|whereas|before|after)\b", t, flags=re.I):
        ws = [w for w in part.split() if w.lower() not in _FILLER_Q or w[:1].isupper()]
        while ws and ws[0].lower() in _FILLER_Q:                         # (a capitalised first word of a clause: "The" ...)
            ws = ws[1:]
        if len(ws) > len(best):
            best = ws
    best = best[:n]
    while best and best[-1].lower() in _DESC_TAIL:
        best.pop()
    return " ".join(best) if len(best) >= 2 else ""
