// Frames of a built 3D short, straight from headless Chrome (no HyperFrames capture loop):
//   node capture.js <hf dir> <out dir> times <t1,t2,...>                       preview stills  -> t0001.50.jpg ...
//   node capture.js <hf dir> <out dir> coverage <t1,t2,...> [<s1,s2,...>]       check: share of each frame that is NOT floor /
//        backdrop / sky (prints "cov <t> <share>"), + stills at s1, s2 ... (the loop check compares frame 0 with the last frame)
//   node capture.js <hf dir> <out dir> frames <fps> <count> <worker> <workers>   video frames    -> f00000.jpg ... (every workers-th frame)
//   node capture.js <hf dir> <out dir> segment <fps> <count> <worker> <workers> <out.mp4>   this worker's CONTIGUOUS share of the
//        frames, encoded while it captures (ffmpeg reads the screenshots from a pipe: THREED_VENC=nvenc / amf / qsv, else x264)
// One Chrome loads the page ONCE (models, sky, clips), then seeks the GSAP timeline to each time and screenshots the page
// (3D canvas + captions = the same frame HyperFrames captures). The engine draws synchronously on seek, so every frame is
// exact and deterministic; ~0.2 s per frame instead of ~0.8 s through the HyperFrames capture loop.
const http = require("http"), fs = require("fs"), path = require("path"), os = require("os"), { spawn } = require("child_process");
const [hf, outDir, mode, ...rest] = process.argv.slice(2);
const root = path.resolve(hf);
const T = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg", ".gltf": "model/gltf+json", ".glb": "model/gltf-binary", ".bin": "application/octet-stream", ".hdr": "application/octet-stream",
  ".mp3": "audio/mpeg", ".wav": "audio/wav", ".webp": "image/webp", ".ktx2": "image/ktx2" };

function chrome() {                 // THREED_CHROME, the headless Chrome hyperframes already downloaded, else an installed Chrome / Edge
  if (process.env.THREED_CHROME && fs.existsSync(process.env.THREED_CHROME)) return process.env.THREED_CHROME;
  const base = path.join(os.homedir(), ".cache", "hyperframes", "chrome", "chrome-headless-shell");
  if (fs.existsSync(base)) for (const v of fs.readdirSync(base).sort().reverse()) {
    for (const sub of ["chrome-headless-shell-win64/chrome-headless-shell.exe", "chrome-headless-shell-linux64/chrome-headless-shell",
      "chrome-headless-shell-mac-arm64/chrome-headless-shell", "chrome-headless-shell-mac-x64/chrome-headless-shell"]) {
      const p = path.join(base, v, sub); if (fs.existsSync(p)) return p; } }
  for (const p of ["C:/Program Files/Google/Chrome/Application/chrome.exe", "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/usr/bin/google-chrome", "/usr/bin/chromium"]) if (fs.existsSync(p)) return p;
  throw new Error("no Chrome found: run one hyperframes render first (it downloads its Chrome)");
}

(async () => {
  const puppeteer = require(require.resolve("puppeteer-core", { paths: [path.join(__dirname, "..", "..")] }));
  const srv = http.createServer((q, r) => {
    const p = path.join(root, decodeURIComponent(q.url.split("?")[0]));
    if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { "Content-Type": T[path.extname(p).toLowerCase()] || "application/octet-stream" });
    fs.createReadStream(p).pipe(r);
  }).listen(0, "127.0.0.1");
  await new Promise(ok => srv.once("listening", ok));
  // a persistent profile per worker: Chrome's HTTP cache keeps three.js / GSAP from the CDN between renders (the CDN fetch
  // took 10-30 s per worker per render); a locked profile (two previews at once) falls back to a fresh one
  const launch = dir => puppeteer.launch({ executablePath: chrome(), headless: true, protocolTimeout: 600000, ...(dir ? { userDataDir: dir } : {}),
    // THREED_ANGLE=swiftshader: software WebGL for a PC / container with no GPU (slow, but every frame is the same picture)
    args: ["--ignore-gpu-blocklist", "--enable-gpu", `--use-angle=${process.env.THREED_ANGLE || "default"}`,
      ...(process.env.THREED_ANGLE === "swiftshader" ? ["--enable-unsafe-swiftshader"] : []), "--force_high_performance_gpu", "--mute-audio", "--disable-background-timer-throttling",
      "--disable-renderer-backgrounding", "--disable-backgrounding-occluded-windows",
      ...(process.getuid && process.getuid() === 0 ? ["--no-sandbox"] : [])] });   // Chrome refuses to run as root (a Linux container) without it
  const tl0 = Date.now();
  const browser = await launch(path.join(os.tmpdir(), "threed-chrome-" + (mode === "times" || mode === "coverage" || mode === "eval" ? "preview" : rest[2]))).catch(() => launch(null));
  const tag = mode === "coverage" ? "[check]" : mode === "eval" ? "[eval]" : mode !== "times" ? `[render ${+rest[2] + 1}/${rest[3]}]` : "[preview]";
  try {
    const page = await browser.newPage();
    const errs = [], crash = [], warns = []; page.on("pageerror", e => { errs.push(String(e)); crash.push(String(e)); });
    page.on("console", m => { if (m.type() === "error" && !/BLOCKED_BY_CLIENT/.test(m.text())) errs.push(m.text());
      else if ((m.type() === "warning" || m.type() === "warn") && /^\[threed\]/.test(m.text()) && !warns.includes(m.text())) warns.push(m.text()); });   // scene typos: missing bones / parts / types
    page.on("requestfailed", q => /BLOCKED_BY_CLIENT/.test((q.failure() || {}).errorText || "") || errs.push("failed: " + q.url().slice(0, 120) + " " + (q.failure() || {}).errorText));
    // 9:16 shorts by default; a 16:9 documentary page sets CAPTURE_W=1920 CAPTURE_H=1080 (studio/doc3d)
    await page.setViewport({ width: +(process.env.CAPTURE_W || 1080), height: +(process.env.CAPTURE_H || 1920), deviceScaleFactor: 1 });
    // a disk cache for the CDN scripts (three.js + addons, GSAP), shared by every worker / preview / check: Chrome's own cache
    // missed whenever two renders shared a profile (fresh profile -> 10-30 s of CDN fetches per worker); offline renders work too
    const CDN = path.join(os.tmpdir(), "threed-cdn-cache"); fs.mkdirSync(CDN, { recursive: true });
    const ckey = u => path.join(CDN, require("crypto").createHash("sha1").update(u).digest("hex") + path.extname(new URL(u).pathname));
    // only CDN requests are paused (CDP Fetch with a URL pattern): intercepting every request (page.setRequestInterception)
    // made pages with many sounds / models load 30-100 s slower on a busy PC. THREED_CDN_CACHE=0 switches the cache off.
    if (process.env.THREED_CDN_CACHE !== "0") {
      const cdp = await page.createCDPSession();
      await cdp.send("Fetch.enable", { patterns: [{ urlPattern: "https://cdn.jsdelivr.net/*", requestStage: "Request" },
        { urlPattern: "https://cdn.jsdelivr.net/*", requestStage: "Response" },
        { urlPattern: "http://127.0.0.1:*/assets/*.wav", requestStage: "Request" }, { urlPattern: "http://127.0.0.1:*/assets/*.mp3", requestStage: "Request" }] });
      const hdr = u => [{ name: "Content-Type", value: u.endsWith(".json") ? "application/json" : "text/javascript" },
        { name: "Access-Control-Allow-Origin", value: "*" }];
      cdp.on("Fetch.requestPaused", async e => {
        const u = e.request.url;
        // the page's <audio> clips are only for the HyperFrames renderer (python mixes the sound): never load them here
        if (/^http:\/\/127\.0\.0\.1/.test(u)) return cdp.send("Fetch.failRequest", { requestId: e.requestId, errorReason: "BlockedByClient" }).catch(() => {});
        const f = ckey(u);
        try {
          if (e.responseStatusCode === undefined) {                 // request stage: serve from the disk cache, else fetch it
            if (fs.existsSync(f)) return await cdp.send("Fetch.fulfillRequest", { requestId: e.requestId, responseCode: 200, responseHeaders: hdr(u),
              body: fs.readFileSync(f).toString("base64") });
            return await cdp.send("Fetch.continueRequest", { requestId: e.requestId });
          }
          if (e.responseStatusCode === 200 && /^https:\/\/cdn\.jsdelivr\.net\/npm\/[^/]+@\d/.test(u) && !fs.existsSync(f)) {   // versioned files only
            const r = await cdp.send("Fetch.getResponseBody", { requestId: e.requestId });
            const tmp = f + "." + process.pid; fs.writeFileSync(tmp, Buffer.from(r.body, r.base64Encoded ? "base64" : "utf8")); fs.renameSync(tmp, f);
          }
          await cdp.send("Fetch.continueRequest", { requestId: e.requestId });
        } catch (err) { try { await cdp.send("Fetch.continueRequest", { requestId: e.requestId }); } catch (e2) {} }
      });
    }
    console.error(`${tag} chrome up in ${((Date.now() - tl0) / 1000).toFixed(1)} s`);
    const tg = Date.now();
    await page.goto(`http://127.0.0.1:${srv.address().port}/index.html`, { waitUntil: "domcontentloaded", timeout: 180000 });   // the poll below waits for the scene; fonts are awaited after it
    console.error(`${tag} page + scripts in ${((Date.now() - tg) / 1000).toFixed(1)} s`);
    const t0 = Date.now(), limit = +(process.env.CAPTURE_TIMEOUT || 300000);
    // poll with evaluate (page.waitForFunction never resolved here: its polling stalls while the module's top-level awaits run)
    while (!(await page.evaluate(() => !!(window.__timelines && window.__timelines.main)))) {
      if (crash.length) throw new Error("the 3D scene crashed while loading:\n" + errs.slice(0, 6).join("\n"));
      if (Date.now() - t0 > limit) throw new Error("the 3D scene never finished loading\n" + errs.slice(0, 6).join("\n"));
      await new Promise(r => setTimeout(r, 250));
    }
    await page.evaluate(() => document.fonts.ready.then(() => true));   // caption fonts before the first frame
    const marks = await page.evaluate(() => window.__load || []);
    console.error(`${tag} scene loaded in ${((Date.now() - t0) / 1000).toFixed(1)} s (` +
      marks.filter((m, i) => m[1] - (i ? marks[i - 1][1] : 0) > 1500).map((m, i, a) => m[0]).join(", ") + " slowest)");
    fs.mkdirSync(outDir, { recursive: true });
    const prof = { seek: 0, shot: 0 };
    const shot = async (t, f) => {
      const a0 = Date.now();
      await page.evaluate(t => { window.__timelines.main.seek(t, false); }, t);   // block body: returning the timeline makes puppeteer serialise all of GSAP (hangs)
      const a1 = Date.now();
      const img = await page.screenshot({ path: f || undefined, type: "jpeg", quality: mode === "times" ? 82 : 92, optimizeForSpeed: true });
      prof.seek += a1 - a0; prof.shot += Date.now() - a1; return img;
    };
    if (mode === "coverage") {
      for (const s of rest[0].split(",").filter(Boolean).map(Number)) { console.log(`cov ${s.toFixed(3)} ${(await page.evaluate(t => window.__coverage(t), s)).toFixed(4)}`);
        console.log(`head ${s.toFixed(3)} ` + JSON.stringify(await page.evaluate(t => window.__heads ? window.__heads(t) : {}, s))); }   // eyes on the frame
      for (const s of (rest[1] || "").split(",").filter(Boolean).map(Number)) {
        const f = path.join(outDir, `t${s.toFixed(2).padStart(7, "0")}.jpg`); await shot(s, f); console.log(f);
      }
    } else if (mode === "eval") {        // debugging: node capture.js <hf> <out> eval <t1,t2,...> "<js expression>" (window.__threed = the engine)
      for (const s of rest[0].split(",").map(Number)) {
        await page.evaluate(t => { window.__timelines.main.seek(t, false); }, s);
        console.log(`eval ${s.toFixed(3)} ` + JSON.stringify(await page.evaluate(new Function("return (" + rest[1] + ")"))));
      }
    } else if (mode === "times") {
      for (const s of rest[0].split(",").map(Number)) {
        const f = path.join(outDir, `t${s.toFixed(2).padStart(7, "0")}.jpg`); await shot(s, f); console.log(f);
      }
    } else {
      const [fps, n, w, nw] = rest.slice(0, 4).map(Number); let done = 0; const t1 = Date.now();
      let enc = null, encErr = "", encClosed;
      const frameList = mode === "segment" ? Array.from({ length: Math.floor(n * (w + 1) / nw) - Math.floor(n * w / nw) }, (_, k) => Math.floor(n * w / nw) + k)
        : Array.from({ length: Math.ceil((n - w) / nw) }, (_, k) => w + k * nw);
      if (mode === "segment") {                   // encode while capturing: the frames never touch the disk
        // a delivery file, not a master: visually clean at ~8-12 Mb/s (crf 19 / cq 20, capped at 12 Mb/s), limited-range yuv420p (the
        // JPEG screenshots are full range: scaled to TV range so players and YouTube read the levels right) - was crf 16 full range,
        // ~48 Mb/s (3.5 GB per 10 min). AMD / Intel (member report 2026-11-11: a Radeon PC encoded on the processor): studio/enc.py's
        // AMF / Quick Sync options (its test ran them on this PC), one QP above its clip cuts like cq 20 / crf 19 here - a constant QP
        // has no 12 Mb/s cap (Quick Sync on 2 rendered style previews: about NVENC's SSIM, at 1.7-3x its bitrate). THREED_VENC comes
        // from studio/threed render(): one encoder for every segment (they are joined without re-encoding)
        const VENC = {
          nvenc: ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "20", "-b:v", "0", "-maxrate", "12M", "-bufsize", "24M"],
          amf: ["-c:v", "h264_amf", "-quality", "balanced", "-rc", "cqp", "-qp_i", "14", "-qp_p", "16", "-bf", "0"],
          qsv: ["-c:v", "h264_qsv", "-preset", "medium", "-q:v", "16", "-i_qfactor", "1", "-i_qoffset", "-2", "-bf", "0"],
          x264: ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-maxrate", "12M", "-bufsize", "24M"],
        };
        const v = VENC[process.env.THREED_VENC] || VENC.x264;
        enc = spawn("ffmpeg", ["-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-framerate", String(fps), "-i", "-",
          "-vf", "scale=out_range=tv,format=yuv420p", ...v, "-pix_fmt", "yuv420p", "-color_range", "tv", "-r", String(fps), rest[4]], { stdio: ["pipe", "ignore", "pipe"] });
        enc.stderr.on("data", d => { encErr += d; });
        enc.stdin.on("error", () => {});          // (an encoder that died or was killed: the wait below says so, no crash)
        enc.on("close", c => { encClosed = c === null ? -1 : c; });
      }
      // a card encoder that stops taking frames (a stuck driver - 2026-11-11 review) never holds the capture forever: no frame
      // taken / no exit after the last frame for 60 s = killed, the capture fails and studio/threed renders again on the processor.
      // An encoder that EXITS while frames still go in fails the wait at once ("exited", its code + errors), not after 60 s as
      // "stuck" (2nd review: a write to a dead encoder never drains); a close that came before the wait counts at once
      const encName = process.env.THREED_VENC || "x264";
      const encWait = (on, ev, what) => new Promise((ok, fail) => {
        if (ev === "close" && encClosed !== undefined) return ok(encClosed);
        if (ev !== "close" && (enc.exitCode !== null || enc.stdin.destroyed))
          return fail(new Error(`segment encoder (${encName}) exited (code ${enc.exitCode}) while taking frames: ` + encErr.slice(-300)));
        let t = null;
        const done = () => { clearTimeout(t); on.off(ev, onEv); enc.off("exit", onExit); };
        const onEv = v => { done(); ok(v); };
        const onExit = c => { if (ev === "close") return; done(); fail(new Error(`segment encoder (${encName}) exited (code ${c}) while taking frames: ` + encErr.slice(-300))); };
        t = setTimeout(() => { done(); try { enc.kill(); } catch (e) {} fail(new Error(`segment encoder (${encName}) stuck: ${what} for 60 s ` + encErr.slice(-300))); }, 60000);
        on.once(ev, onEv);
        enc.once("exit", onExit);
      });
      for (const i of frameList) {
        if (enc) { const img = await shot(i / fps, null); if (!enc.stdin.write(img)) await encWait(enc.stdin, "drain", "no frame taken"); }
        else await shot(i / fps, path.join(outDir, `f${String(i).padStart(5, "0")}.jpg`));
        done++;
        if (done % 60 === 0) console.error(`${tag} ${done}/${frameList.length} frames, ${((Date.now() - t1) / done).toFixed(0)} ms each`);
      }
      const te = Date.now();
      if (enc) { enc.stdin.end(); const code = await encWait(enc, "close", "no exit after the last frame"); if (code) throw new Error("segment encode failed: " + encErr.slice(-400)); }
      if (enc) console.error(`${tag} encoder finished ${((Date.now() - te) / 1000).toFixed(1)} s after the last frame`);
      const bl = await page.evaluate(() => window.__blur || {});
      console.log(`${tag} done ${done} frames in ${((Date.now() - t1) / 1000).toFixed(0)} s (seek+draw ${(prof.seek / Math.max(1, done)).toFixed(0)} ms, screenshot ${(prof.shot / Math.max(1, done)).toFixed(0)} ms per frame; js ${((bl.ms || 0) / Math.max(1, bl.n)).toFixed(0)} ms, ` +
        `${bl.frames || 0} motion-blurred frames, ${((bl.samples || 0) / Math.max(1, bl.frames)).toFixed(1)} sub-frames each)`);
    }
    if (errs.length) console.error(`${tag} page errors:\n` + errs.slice(0, 6).join("\n"));
    if (warns.length && (mode === "times" || mode === "coverage" || mode === "eval" || +rest[2] === 0)) console.error(`${tag} scene warnings:\n` + warns.slice(0, 12).join("\n"));
  } finally {
    // a graceful close took 14-60 s on a busy PC (Chrome flushing its profile); the frames are already encoded: give it 2 s,
    // then end the process (the CDN scripts live in our own disk cache, the profile cache is not needed)
    const tc = Date.now(), proc = browser.process();
    await Promise.race([browser.close().catch(() => {}), new Promise(r => setTimeout(r, 2000))]);
    try { if (proc && proc.exitCode === null) proc.kill(); } catch (e) {}
    srv.close(); console.error(`${tag} chrome closed in ${((Date.now() - tc) / 1000).toFixed(1)} s, total ${((Date.now() - tl0) / 1000).toFixed(1)} s`); }
})().catch(e => { console.error(`[capture] ${e.message}`); process.exit(1); });
