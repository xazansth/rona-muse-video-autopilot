// Reaper scenes QA runner:  node scenes_qa.js <qa page dir> <results.json>
// Serves the page `python -m studio.scenes qa` built, opens it in the headless Chrome HyperFrames already downloaded (else an
// installed Chrome / Edge), waits for GSAP + every font, then runs window.scenesQA(case) (qa_page.js) for each case in
// window.SCENES_CASES and writes the results. Read-only: it renders nothing and touches no project file but the results.
// (RI3 R2f-6) Then the font hook page, when qa_build wrote one (hook.html + hook.json: one Text FX title in hf_build's own
// page, its fonts '?hook'): opened twice, each time in a fresh page - (a) the server holds every '?hook' response 1.5 s, (b)
// no delay -, it notes whether the timeline is registered at 300 ms, waits up to 30 s for it, seeks the registered object to
// the middle of the title's IN and to rest, reads every .ksfx .ch box and opacity -> results.hook = {early_a, reg_a, reg_b,
// moved, same, n, diff}.
const http = require("http"), fs = require("fs"), path = require("path"), os = require("os");
const [dir, outFile] = process.argv.slice(2);
const root = path.resolve(dir);
const T = { ".html": "text/html", ".js": "text/javascript", ".ttf": "font/ttf", ".otf": "font/otf", ".woff2": "font/woff2", ".json": "application/json",
  ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg" };

function chrome() {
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
  const puppeteer = require(require.resolve("puppeteer-core", { paths: [path.join(__dirname, "..", "..", "..")] }));
  let hold = 0;                                        // (RI3 R2f-6: ms the server holds every '?hook' response - the font hook
  const serve = (q, r) => {                            //  page's fonts late)
    let p;
    try { p = path.join(root, decodeURIComponent(q.url.split("?")[0])); } catch (e) { r.writeHead(400); return r.end(); }
    if (!p.startsWith(root + path.sep) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { r.writeHead(404); return r.end(); }
    r.writeHead(200, { "Content-Type": T[path.extname(p).toLowerCase()] || "application/octet-stream" });
    fs.createReadStream(p).pipe(r);
  };
  const srv = http.createServer((q, r) => {
    if (hold > 0 && q.url.endsWith("?hook")) setTimeout(() => serve(q, r), hold); else serve(q, r);
  }).listen(0, "127.0.0.1");
  await new Promise(ok => srv.once("listening", ok));
  let browser;
  try {
    browser = await puppeteer.launch({ executablePath: chrome(), headless: true, protocolTimeout: 600000, args: ["--mute-audio"] });
  } catch (e) {                                       // (RI3 SC4: a Chrome that cannot start for memory / no Chrome is "not run",
    const msg = String(e && e.message || e);           //  exit 3 - SC4d: any other launch error is a failure, exit 1)
    console.error("Chrome could not start: " + msg.slice(0, 200));
    srv.close();
    process.exit(/no Chrome found|ENOMEM|out of memory|Failed to launch|spawn/i.test(msg) ? 3 : 1);
  }
  const errs = [];
  try {
    const page = await browser.newPage();
    page.on("pageerror", e => errs.push(String(e)));
    const pic = u => /\/media\//.test(u);              // (RI3 SC4: a picture of a case that 404s or fails - never a font / icon)
    page.on("requestfailed", q => { if (pic(q.url())) errs.push("a picture's request failed: " + q.url().split("/").pop()); });
    page.on("response", q => { if (q.status() >= 400 && pic(q.url())) errs.push("HTTP " + q.status() + ": " + q.url().split("/").pop()); });
    await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
    await page.goto(`http://127.0.0.1:${srv.address().port}/index.html`, { waitUntil: "load", timeout: 120000 });
    await page.waitForFunction(() => window.gsap && window.scenesQA && window.SCENES_CASES, { timeout: 60000 });
    await page.evaluate(async () => { const ps = []; document.fonts.forEach(f => ps.push(f.load().catch(() => 0))); await Promise.all(ps); await document.fonts.ready; });
    const n = await page.evaluate(() => window.SCENES_CASES.length);
    const cases = [];
    for (let i = 0; i < n; i++) {
      const r = await page.evaluate(k => window.scenesQA(window.SCENES_CASES[k]), i);
      const bad = await page.evaluate(async () => {    // (RI3 SC4: every picture the case shows loaded - the stand-in map too)
        const ims = Array.from(document.querySelectorAll("#stage img"));
        await Promise.all(ims.map(im => Promise.race([im.decode().catch(() => null), new Promise(ok => setTimeout(ok, 20000))])));
        return ims.filter(im => !(im.complete && im.naturalWidth > 0)).map(im => im.getAttribute("src"));
      });
      bad.forEach(s => r.problems.push("a picture did not load: " + s));
      cases.push(r);
    }
    const out = { cases, page_errors: errs };
    if (fs.existsSync(path.join(root, "hook.json"))) { // (RI3 R2f-6: the font hook page - qa_build wrote it: textfx has ks34)
      const hookRun = async (ms, H) => {               // a fresh page: registered at 300 ms? in 30 s? letters mid-IN, at rest
        hold = ms;
        const pg = await browser.newPage();
        try {
          await pg.setCacheEnabled(false);             // (its fonts from the server, both times)
          pg.on("pageerror", e => errs.push("hook page: " + String(e)));
          pg.on("console", m => { if (m.type() === "error" && /^\[textfx\]/.test(m.text())) errs.push("hook page: " + m.text()); });
          await pg.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
          await pg.goto(`http://127.0.0.1:${srv.address().port}/hook.html`, { waitUntil: "domcontentloaded", timeout: 120000 });
          const early = await pg.evaluate(() => new Promise(ok => setTimeout(   // (registered 300 ms after it began to load?)
            () => ok(!!(window.__timelines && window.__timelines.main)), Math.max(0, 300 - performance.now()))));
          const reg = await pg.waitForFunction(() => !!(window.__timelines && window.__timelines.main),
                                               { timeout: 30000, polling: 50 }).then(() => true, () => false);
          const got = !reg ? { mid: [], rest: [] } : await pg.evaluate((at, rest) => {
            const read = t => {
              window.__timelines.main.seek(t, false);  // (the registered object, as HyperFrames seeks it)
              return Array.prototype.map.call(document.querySelectorAll(".ksfx .ch"), e => {
                const b = e.getBoundingClientRect();
                let o = 1;
                for (let x = e; x && x !== document.body; x = x.parentElement) o *= parseFloat(getComputedStyle(x).opacity || "1");
                return [b.left, b.top, b.width, b.height, o];
              });
            };
            return { mid: read(at), rest: read(rest) };
          }, H.at, H.rest);
          return { early, reg, mid: got.mid, snap: got.rest };
        } finally {
          hold = 0;
          await pg.close();
        }
      };
      const differ = (a, b) => {                       // the first difference of two readings of the letters ("" = none)
        if (!a.length) return "no .ksfx letter at rest";
        if (a.length !== b.length) return "letters " + a.length + " / " + b.length;
        for (let i = 0; i < a.length; i++) {
          const k = [0, 1, 2, 3].find(j => Math.abs(a[i][j] - b[i][j]) > 0.75);
          if (k !== undefined) return "letter " + i + " box[" + k + "] " + a[i][k].toFixed(2) + " / " + b[i][k].toFixed(2);
          if (Math.abs(a[i][4] - b[i][4]) > 0.004) return "letter " + i + " opacity " + a[i][4].toFixed(3) + " / " + b[i][4].toFixed(3);
        }
        return "";
      };
      try {
        await page.close();                            // (the cases' page let go first: one page at a time)
        const H = JSON.parse(fs.readFileSync(path.join(root, "hook.json"), "utf8"));   // (its rest time, the middle of its IN)
        const a = await hookRun(1500, H);              // (a) every '?hook' response held 1.5 s
        const b = await hookRun(0, H), d = differ(a.snap, b.snap);   // (b) none
        const moved = r => r.mid.length > 0 && differ(r.mid, r.snap) !== "";   // (the queued preset call ran: its IN moves)
        out.hook = { early_a: a.early, reg_a: a.reg, reg_b: b.reg, moved: moved(a) && moved(b), same: a.reg && b.reg && !d,
                     n: a.snap.length, diff: d };
      } catch (e) {                                    // (its page could not be opened or read: said - the cases' results kept)
        out.hook = { error: String(e && e.message || e).slice(0, 200) };
      }
    }
    fs.writeFileSync(outFile, JSON.stringify(out, null, 1));
  } finally {
    await browser.close();
    srv.close();
  }
})().catch(e => {                                   // (SC4d: Chrome dying mid-run - memory - is "not run" too, exit 3)
  const msg = String(e && e.stack || e);
  console.error(msg);
  process.exit(/Target closed|Connection closed|Protocol error|ENOMEM|out of memory/i.test(msg) ? 3 : 1);
});
