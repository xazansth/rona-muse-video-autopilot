# AI images in your B-roll (beta)

**In short:** you choose how many AI pictures you want in your video, Claude picks the shots that suit one and writes a prompt for each, you make the pictures for free on Arena, and the studio puts each one into its shot. Everything else stays real footage.

This is a **beta**. Full AI-image videos and AI video clips are coming soon.

---

## When an AI picture helps

Real footage can't show everything. Claude only picks lines like these:

- **the distant past** with no photos (a medieval village, the ice age, ancient Egypt)
- **the inside** of a body or an object (blood cells, a volcano's magma chamber, an engine cut open)
- **an idea or a feeling** ("imagine your memory as a maze")
- **a "what if"** or **the future** ("what if the ice caps melted overnight?", "a city in 2100")
- **deep space** (a black hole, a distant galaxy)
- **a scene described in words** (a legend, a myth)

Claude **never** picks:

- a real person (a name, or someone like "the CEO" or "the president") - no real person's likeness is ever made
- a real brand, product or logo
- something that has to be real evidence: a news event, a filmed moment, a recent year, a number or chart, a document, a map
- a card, a graphic (a map, a chart, a title page), a web page, a social post, a name card, a document, a framed piece of evidence or a website shot of your style - only your style's own footage shot (the frame and grade it puts on every clip) still counts as footage, and a source line in that frame then says "AI image"
- two shots in a row - the AI pictures are spread across the video

## 1. Turn it on

On the **Style catalog**, under your voice-over, choose **AI images in some B-roll**:

| Choice | What you get |
|---|---|
| **Off** (default) | real footage only, as always |
| **A few** | about 1 shot in 10 |
| **Some** | about 1 shot in 4 |

If your video has no line that suits an AI picture, nothing is picked and your video is made as usual.

## 2. Get the prompts

When Claude plans your video, it picks the shots and writes one prompt per shot. Open **My videos -> your request -> AI images**. Each shot shows:

- its number (01, 02 ...) and the time in the video
- the line of your script spoken over it
- its prompt, a **Copy the prompt** button and **Open Arena**
- a drop zone for its picture

The prompts follow your style's look (photo or illustration, its colours) and always end with "No text, no logos, no real people's faces, no watermark." You can also ask Claude in the console: "give me the AI image prompts".

## 3. Make the pictures on Arena (you do this part - Claude never logs in for you)

1. Open https://arena.ai and **log in** (Google or email). The first time it shows a privacy notice and its terms of use: read them and agree only if you are OK with them.
2. Under the prompt box, change **Auto** to **Image** and keep **Battle** (two pictures at once).
3. Paste a shot's prompt and press Enter. Download the picture you like (the arrow on the picture). Not good? Send the prompt again: each try gets two new models.

**Privacy:** Arena says prompts and results can be shared with the AI providers and made public. The prompts only describe the scene - never paste your script, names or plans there.

## 4. Drop them back

- **One by one:** drop each picture on its own shot.
- **All at once:** name the downloads with the prompt number first - `01_village.png`, `02_cells.webp` - and drop them all on **Drop all your pictures here**. Pictures without a number go to the shots still waiting, in the order of their file names - unless a shot before them takes no AI picture now or keeps its real footage (skipped): then the panel asks you to name them with their number. A picture named with its number never goes on another shot.

Each picture becomes 1920x1080 (a picture that is not 16:9 is trimmed a little, or placed on a blurred copy of itself when it is far off - the panel tells you). In the video it gets the same slow camera move as your style's photos.

Changed your mind? **Skip - keep real footage** on a shot, or **Remove the picture**.

Sometimes the video's plan changes a shot after Claude picked it (it becomes a social post or a 4:3 archive shot, say). That shot keeps its real footage now, so it takes no AI picture. With your picture it shows **not in the video now**: the picture is kept and goes back in if that changes - **Remove the picture** deletes it. Without one it shows **no AI picture now**, with no prompt and nothing to drop, until it can take one again.

## Your video never waits

You don't have to finish the pictures before Claude goes on. Any shot without a picture keeps its real footage when the video is rendered. Pictures you add before the render are used; if you add them later, ask Claude to render again.

## Credits and YouTube

- Your credits list each picture as **"AI image (Arena), made by the channel"** (with the model's name when the file name has it) - a picture you made in ChatGPT that Claude adds for you says **"AI image (ChatGPT, GPT image), made by the channel"**.
- YouTube may ask you to tick the **"altered or synthetic content"** box when you upload a video with realistic AI pictures. It's your call - when in doubt, tick it.
- Commercial use follows each model's terms on Arena.
