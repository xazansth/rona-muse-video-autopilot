// Rona Muse autopilot (2026-12-14): HyperFrames renders run in Muse background work, where a request to a site nobody approved
// raises an approval card that times out while the render waits. Found in Muse's approval history: every render part asked
// fonts.googleapis.com (Google Fonts CSS for Inter / Montserrat / JetBrains Mono - the page already embeds those fonts from its
// own fonts/ folder) and raw.githubusercontent.com (HyperFrames' daily skills check). Loaded by NODE_OPTIONS=--require in the
// engine's environment (rona_engine.env_of): requests to these hosts get an immediate 404 instead of going out, which is what a
// timed-out card gave the render anyway, minus the wait. Every other request is untouched.
"use strict";
const BLOCK = /^(fonts\.googleapis\.com|fonts\.gstatic\.com|raw\.githubusercontent\.com)$/i;
const said = new Set();
const real = globalThis.fetch;
if (typeof real === "function" && !real.__ronaOffline) {
  const wrapped = function (input, init) {
    let host = "";
    try {
      const u = typeof input === "string" ? input : (input && (input.url || input.href)) || String(input);
      host = new URL(u).hostname;
    } catch (e) { /* not a URL: let fetch decide */ }
    if (host && BLOCK.test(host)) {
      if (!said.has(host)) {
        said.add(host);
        try { process.stderr.write(`[rona-offline] ${host}: not requested (offline render, local fonts used)\n`); } catch (e) { /* */ }
      }
      return Promise.resolve(new Response("", { status: 404, statusText: "offline" }));
    }
    return real.apply(this, arguments);
  };
  wrapped.__ronaOffline = true;
  globalThis.fetch = wrapped;
}
