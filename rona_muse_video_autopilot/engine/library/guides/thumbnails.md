# AI thumbnails for free (the Arena workflow)

**In short:** the studio writes the thumbnail prompt from your script, you make the picture for free on Arena, the studio turns it into a YouTube-ready file. Or, with no AI and no account, the studio puts your title on the best frame of your own video.

**Why Arena:** Google's free Gemini key gives **0 images a day** (the three image models we tried all answered "limit: 0" on the free tier). Image models only work on a key with billing turned on. **Arena** (https://arena.ai, the old LMArena / Chatbot Arena) lets anyone make images with top models for free after a login: two pictures per prompt, side by side.

**Winners first:** before writing the prompt, Claude looks at the thumbnails winning in your niche right now (from Autopilot and My feeds) and builds your prompt from what they share - the kind of picture, the framing, the colours, how the few big words look. The Thumbnail box on the page shows those winners above the prompt, and afterwards your thumbnail next to them at the size YouTube shows it. Their style, never their picture.

**Time:** about 3 minutes per thumbnail (copy the prompt, ~30 s to generate, save it).

Where: on the page, open **My videos -> your finished video -> Thumbnail** (or the **Thumbnail** area on an Autopilot ready card). In the Claude console, say **"make my thumbnail"** (or "make my thumbnail with Nano Banana" - any wording works).

**Let Claude do it for you:** if Claude is connected to your Chrome (the Claude in Chrome extension), say "make my thumbnail" and answer yes when Claude offers to make it on Arena. Log in to Arena yourself in the tab Claude opens (and pass any "are you human" check) - Claude never logs in for you. Claude then pastes the prompt, generates, picks the best picture, asks before downloading it and makes it YouTube-ready. Not connected? You do the 3 steps below - about 3 minutes.

**Want one model, like Nano Banana?** Google's image model (Nano Banana) is on Arena too, free. On Arena, switch **Battle** to **Direct** and pick the model with "Nano Banana" (or "gemini ... image") in its name, then paste the prompt. Battle gives you two pictures from two models to choose from; Direct gives you that one model.

---

## 1. The prompt (the studio writes it)

Every Script Reaper script has a `THUMBNAIL:` line, and every Autopilot video has a thumbnail idea in its publish kit:

```
THUMBNAIL: "THE LAST SHAFT" | nobody came back up | an abandoned gold mine shaft in a desert cliff at dusk, a rusted ore cart half-buried at the entrance, one warm lantern glow inside the tunnel | circle: the cracked timber beam
```

The studio turns it into this template:

```
16:9 YouTube documentary thumbnail, photorealistic, sharp. <THE SCENE: the one subject of the video, in its most
dramatic moment - what it looks like, the weather, the light>. <one warm light> against <cold / dark colours>.
Huge bold white condensed text "<2-3 WORD TITLE>" at the top left with a thick black outline; under it a small yellow
box with black text "<4-5 WORD HOOK>". One thin red circle around <the detail that matters>. High contrast, cinematic.
No people's faces, no logos, no watermark, no other text.
```

The example above becomes:

```
16:9 YouTube documentary thumbnail, photorealistic, sharp. An abandoned gold mine shaft in a desert cliff at dusk,
a rusted ore cart half-buried at the entrance, one warm lantern glow inside the tunnel. Cold, dark blue-grey colours
around that one warm light. Huge bold white condensed text "THE LAST SHAFT" at the top left with a thick black outline;
under it a small yellow box with black text "NOBODY CAME BACK UP". One thin red circle around the cracked timber beam.
High contrast, cinematic. No people's faces, no logos, no watermark, no other text.
```

Rules that make it work:
- **The exact title text goes in quotes** - the models spell it right.
- **ONE warm light** in a cold scene (a lantern, a lamp, a glow of lava) - that colour contrast is what pops in the feed. When the scene already names its warm light, the studio adds the cold, dark colours around it; when it names neither, it adds both.
- **"No people's faces, no logos, no watermark"** - keeps it clean for a faceless channel and avoids brand problems.
- **16:9** in the first words.
- 2-3 words for the title, 4-5 for the hook. The hook adds to the title, it never repeats it.

You can change the words in the box on the page before you copy it.

## 2. Make it on Arena (you do this part - Claude never logs in for you)

1. Open https://arena.ai and **log in** (Google or email). The first time it shows a privacy notice and its terms of use: read them and agree only if you are OK with them.
2. Under the prompt box, change **Auto** to **Image** (the "Modality" button). Keep **Battle** = two anonymous models at once.
3. Paste the prompt, press Enter. Two pictures arrive in about 20-30 seconds (Assistant A / Assistant B).
4. Pick the one you like (you can vote "A is better / B is better" - it helps the leaderboard). Not good? Press the circle arrow on that side, or send the prompt again: each try gets two new models.
5. Download it with the arrow button on the picture (or right-click -> Save image as). The two previews are cut square: click a picture to see it whole, and keep a wide 16:9 one.

**Privacy:** Arena says prompts and results can be shared with the AI providers and made public for research. Never paste anything private (unpublished scripts, channel plans, names, emails). A thumbnail description is fine.

## 3. Make it YouTube-ready

Arena pictures come as .webp in odd sizes (for example 1360x768 or 2688x1536). Drop the downloaded file on the **Thumbnail** area of your video (or press Enter on it to pick the file): it becomes exactly **1920x1080, a JPG under YouTube's 2 MB limit**, shown with a Download button. Then in YouTube Studio: your video -> Thumbnail -> upload it.

Some models answer in another shape (square, 3:2). A picture close to 16:9 is trimmed a little, keeping the top left where the title is, and the page says so - check that the title is still whole. A square or tall picture is never cut: it sits whole on a blurred copy of itself, and the page suggests sending the prompt again for a picture that fills the frame.

Console:

```
python -m studio.thumbnail yt "C:\Users\<you>\Downloads\image.webp" --slug <your project>
```

## 3b. Check it next to the winners

A thumbnail only works if it reads as fast as the ones around it in the feed. Once the winners are on your PC, every new thumbnail (dropped on the page, made with `yt`, or a frame) is shown framed in yellow among them at YouTube's home-feed size, under **Thumbnail** on the page. Ask yourself: are my words as big, is my subject as clear, do my colours pop as much? If not, send the prompt again.

Console (Claude runs these for you when you say "make my thumbnail"):

```
python -m studio.thumbnail winners <your project>
python -m studio.thumbnail pattern <your project> --look "..." --subject "..." --light "..." --text "..." --device "..." --scene "..."
python -m studio.thumbnail feed <your project>
```

No winners on your PC yet? Add the channels that win in your niche in **My feeds** (paste a competitor's channel link), let it fill, and ask again. Until then the studio uses its own house look.

## 4. Free fallback: a real frame of your own video (no AI, no account)

When you would rather use your own footage (or Arena is down): on the page, **Use a frame of my video instead**. The studio picks the sharpest, most striking frame (never a dark frame, never on a cut, a dissolve or a flash, not one full of text), darkens the left side so the text reads, and adds the words in quotes from the prompt box: the title in big outlined letters, the hook in the yellow bar (and, in the console, a red circle if you want). Not the best moment? **Try another frame** shows the next one. If your video has burned-in captions, the frame is zoomed a little so no cut-off caption ends up on the thumbnail.

![A real-frame thumbnail made from one of our own 3D documentary samples](thumbnail_frame_example.jpg)

Console:

```
python -m studio.thumbnail frame <your project> auto                       (the best frame, the title and hook from your script)
python -m studio.thumbnail frame <your project> 42.5 "LOST CITY" "Buried for nine centuries" --circle 1100,300,1500,700
```

`auto` also writes `candidates.jpg` (up to 6 good frames side by side); `auto:2`, `auto:3` ... take the next ones, or give a time. The circle is `x1,y1,x2,y2` in pixels on the 1920x1080 picture. It is only as sharp as your video (720p or more looks good).

See all the thumbnails of a video side by side at YouTube's feed sizes: `python -m studio.thumbnail sheet <your project>`.

## 5. With a paid Gemini key (optional, not built in)

Once your own Gemini key has billing turned on (a few cents a picture), Google's tools (AI Studio, or its `gemini-api` command line tool) make the same pictures from the same prompt, straight into a folder. The key stays in your `.env` as `GEMINI_API_KEY` - never paste it in a chat. A free key still gives 0 images, so Arena stays the free way.

## Notes

- **AI label:** YouTube asks creators to tick "altered or synthetic content" when realistic AI content could be mistaken for a real event. A stylised documentary thumbnail usually does not need it - the creator decides.
- **Commercial use** follows each model's terms on Arena; check them if you sell the pictures themselves.
- Never copy a competitor's thumbnail pixels: copy the logic (one subject, one warm light, short text), never the picture.

## Commands

| what | command |
|---|---|
| the Arena prompt | `python -m studio.thumbnail prompt <project | script id | Autopilot run id | "a scene description">` (`--title`, `--hook`, `--scene`, `--circle` change a part) |
| any picture -> 1920x1080 JPG under 2 MB | `python -m studio.thumbnail yt <image> [--slug <project>]` |
| a real frame + the title | `python -m studio.thumbnail frame <project | video.mp4> <seconds | auto | auto:N> ["TITLE"] ["LINE"] [--circle x1,y1,x2,y2]` |
| all thumbnails side by side | `python -m studio.thumbnail sheet <project>` |
| the niche's winning thumbnails (first) | `python -m studio.thumbnail winners <project> [--cached]` |
| save their pattern (the prompt follows it) | `python -m studio.thumbnail pattern <project> --look/--subject/--light/--text/--device/--scene "..."` (`--clear` = back) |
| yours among the winners at feed size | `python -m studio.thumbnail feed <project> [<thumbnail>]` |

Files: `projects/<your project>/out/thumbnail/` (prompt.txt, ai_1.jpg ..., frame_<seconds>s.jpg, candidates.jpg, sheet.jpg, winners.jpg, winners.json, pattern.json, feed.jpg).
