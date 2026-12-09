# Writing the script (title-only rows): Rona's Script Reaper method

The output is **narration only**: the exact words the voice will say. Nothing else goes in `script.txt`.
The craft rules are Rona's playbook, `references/script-playbook.md` (hooks, structures and beat sheets, retention,
narration voice, the self-edit checklist, the never-do list). Read sections 1, 4, 6, 7, 8, 12 and 14 before writing.

The video's style is already picked (`<job>/style.json`: its `name` and `niche`). Write for that niche's audience and
in a shape its style can show (a countdown style gets a countdown, a documentary style a story).

## 1. Angle (before any research)
Settle the angle first (playbook 2-3): what the title promises, the one thing the top videos on this topic lack, and
the structure (rise and fall, countdown, investigation, myth vs fact, then and now...). Write 3 lines into
`<job>/brief.md`: PROMISE, ANGLE, STRUCTURE, then `## BEATS` with the beats in order (one line each).

## 2. Research: three researchers at once
Start 3 researcher workers in parallel (Muse's parallel agents), each with the title, the brief and ONE angle:
1. the main story: the hard facts, numbers, dates, names (official and primary sources first)
2. the people and the turning points: who decided what, what went wrong or right, quotes with their source
3. the surprises: the odd details, the myth people believe, what most videos on this topic get wrong
Each writes `<job>/facts_<k>.md` as lines `claim | exact figure or quote | URL`, then a `## UNVERIFIED` list (claims
only one weak source makes) and `## WRONG IN THE BRIEF` (anything in brief.md the sources contradict).
Then merge them into `<job>/sources.md`: title + URL + the facts taken from each. Only verified lines count.

## 3. Rules for facts
1. Every name, date, number and quote in the script must appear in `sources.md`. If sources disagree, say so in the
   narration ("estimates range from ... to ...") or leave the detail out. Nothing from an `UNVERIFIED` list.
2. Never invent quotes, statistics, dialogue, scenes or feelings presented as real ("asleep in a hotel", "a storm",
   "tears" only when a source says so).
3. True crime and tragedy: no speculation presented as fact, no naming of uncharged suspects, respectful language.
4. If the title rests on a false or unverifiable premise, write the video around what *is* known.
5. **Hype first, not an audit** (playbook 1.11): the facts make the script right; they are not its subject. At most
   1 fact-check moment ("according to", "it's unverified", "the claim is") per 10 minutes.

## 4. Length
- Target words = `Minutes` x the voice's real pace. Always run `plan.py check-script --job <dir> --minutes <m> --voice
  <voice id> --speed <voice_speed>`: it uses the pace `ai33.py tts` measured on earlier videos with that voice
  (`voice_pace.json`), or 150 words a minute for a new voice, and reports the target and allowed range (+-15% under 5
  min, +-10% from 5 min). Aim for the target, not the edge of the range.
- For 20+ minutes: write it in parts by the beats (about 1,500 words each, parallel writers allowed, each given the
  brief, sources.md and the beats before and after its own), then join and smooth the seams yourself.

## 5. Shape (playbook 4-9)
- **Hook (first 2-3 sentences):** the most surprising true fact or question, matching the title's promise. No "In this
  video...", no "Welcome back".
- **Body:** the beats of brief.md. Open a loop, pay it off, open the next. Change scene every 1-3 sentences: a new place,
  person, object or number, so every line is **showable** (the editor puts the exact named thing on screen).
- **Ending:** a payoff that closes the hook's loop. No "like and subscribe", no calls to action.
- Sentences of 8-25 words, spoken style, active voice. Spell out symbols ("percent", "dollars").
- Use the `language` setting. Follow `channel_notes` and the row's `Notes`.

## 6. Checks before the voice
1. `python3 $SKILL_DIR/scripts/rona_engine.py run studio.scripter storycheck <job>/script.txt` (Rona's story check +
   hype check). A `story check` warning or a `HYPE CHECK` over budget: rewrite the lines it lists as story, run again
   (max 2 rounds; log what is left).
2. Self-edit with the playbook's checklist (section 12): every claim in sources.md, every line showable, no padding.
3. `plan.py check-script ...` (length and the forbidden list below) until ok.

## Forbidden in script.txt (`check-script` rejects these)
Headings, `#`, `**bold**`, bullet points, `[stage directions]`, `(music)`/`(pause)`-style directions, speaker labels
like `Narrator:`, scene numbers, URLs.

## When the row already has a script
Only clean it: remove headings, labels, directions and links. **Do not change the wording or facts.** If cleaning
removed more than 5% of the words, log it. Run the story check anyway and log its result (advisory: the words stay).
