# Monetization check (YouTube Partner Programme)

Three points in every Rona video. A warning never stops the video: it goes in the sheet's `Policy` column for the person who
uploads. `scripts/policy.py` does the counting; Muse does the reading below.

## 1. The script (after the story check, before the voice)
Run `policy.py script --job <dir> --title "<Title>"`, then read the script once against this list and record the verdict with
`policy.py note --job <dir> --part script --verdict "pass"` or `--verdict "warn: <why>"`:
- **Original and adds value**: its own angle, structure and words; facts explained, not a reading of one source or a Wikipedia
  page; never a competitor's sentences.
- **Advertiser-friendly**: deaths, disasters, crime and war told as history, without gore, without lingering on injuries,
  without a suicide method; no profanity; no sexual detail; no glorified violence or drugs.
- **Facts sourced**: every number, date and name came from the research, never made up; uncertain claims said as uncertain.
- **The title's promise**: the script delivers what the title says, early.

## 2. The edit (after deliver)
`policy.py edit --job <dir> --root <$WORK/rona> --id <ID>` reads the plan and `sources.json`:
- one source over 20 % of the video (reused-content risk), clips with no free licence over 15 % or over 10 s unbroken
- more than 15 % of the video without narration (long silent stretches over other people's footage)
- AI images: a note to tick YouTube's "altered or synthetic content" box when they look real

`policy.py repeat ... --title "<Title>"` compares the video with the channel's earlier ones (`$WORK/channel_history.json`),
for YouTube's inauthentic (mass-produced, repetitive) content rule: the same style within 3 videos, the same music within 5,
an opening line, a title pattern ("how the X was built" a 3rd time), clips shared with an earlier video (over 10 %), the same
thumbnail layout 3 times in a row.

## 3. Thumbnail and title (the thumbnail pick)
The thumbnail worker (`thumbs.py`'s pick prompt) refuses a thumbnail that is misleading, shocking, sexual or violent, that
shows an AI-made real person or a logo, or whose text is wrong, and says "pass" or "warn: <why>" for the title.

## The result
`policy.py final --job <dir>` → `Policy` = `pass`, or `warn: <reasons>`, plus notes after `|` (the synthetic-content box).
After the video is done, `policy.py remember ...` adds its fingerprint to the history for the next videos.
