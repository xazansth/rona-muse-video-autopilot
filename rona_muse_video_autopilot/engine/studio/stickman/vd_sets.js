// ------------------------------------------------------------------ painted colour sets for the themes (included into engine.js at build time)
// "set": "<name>" or {"name": "<name>", "time": "day" | "dusk" | "night" | "interior" | "warm", "w": <world width for pans / follow>, ...options}
// Every set paints sky -> far (hazy) -> mid -> near ground in world space; far layers move slower on camera pans (parallax). Outlines are
// the darkest tone of each material (never pure black), thinner than the figures'. A set may return a function = lights drawn after the
// time-of-day tint (lantern glows, fire light). Shapes get a soft vertical gradient (top lighter, bottom darker) = the painterly finish.
const SWL = 4;                                         // set outline width (world px)
const vgr = (c, y0, y1, top = .07, bot = -.1) => { const gr = g.createLinearGradient(0, y0, 0, y1); gr.addColorStop(0, shade(c, top)); gr.addColorStop(1, shade(c, bot)); return gr; };
function pf(c, y0, y1, o, top, bot) {                 // fill the current path with a vertical gradient + an outline in the material's dark tone
  g.fillStyle = y0 === undefined ? col(c) : vgr(c, y0, y1, top, bot); g.fill();
  if (o !== false) { g.strokeStyle = o || shade(c, -.55); g.lineWidth = SWL; g.lineJoin = "round"; g.stroke(); }
}
function rp(x, y, w, h, c, o, r, top, bot) { g.beginPath(); r ? g.roundRect(x, y, w, h, r) : g.rect(x, y, w, h); pf(c, y, y + h, o, top, bot); }
function polyP(P0, c, o, top, bot) { g.beginPath(); g.moveTo(...P0[0]); for (const q of P0.slice(1)) g.lineTo(...q); g.closePath(); const [, y0, , y1] = bboxOf(P0); pf(c, y0, y1, o, top, bot); }
function skyP(top, bot, y0, y1, x0 = -900 - XP, x1 = W + 900 + XP) { const gr = g.createLinearGradient(0, y0, 0, y1); gr.addColorStop(0, top); gr.addColorStop(1, bot); g.fillStyle = gr; g.fillRect(x0, y0, x1 - x0, y1 - y0); }
function cloudP(x, y, s, lit = "#fbf6ea", under = "#c9d3dd") {
  const B = [[0, 0, .5], [-.55, .12, .36], [.55, .1, .4], [-.25, -.22, .38], [.28, -.25, .34], [1.0, .2, .26], [-.95, .22, .24]];
  g.save(); g.beginPath(); for (const [dx, dy, r] of B) { g.moveTo(x + dx * s + r * s, y + dy * s); g.arc(x + dx * s, y + dy * s, r * s, 0, TAU); }
  g.fillStyle = lit; g.fill(); g.clip(); g.fillStyle = under; g.globalAlpha = .55; g.fillRect(x - 2 * s, y + .12 * s, 4 * s, s); g.restore();
}
function streaksP(x, y, ang, n, al, len = 2600, wid = 120) {   // diagonal sun streaks across the sky (additive, soft)
  g.save(); g.globalCompositeOperation = "lighter";
  for (let i = 0; i < n; i++) { const a = ang + (i - (n - 1) / 2) * .09, w2 = wid * (.6 + rnd(i + 3) * .8), gr = g.createLinearGradient(x, y, x + Math.cos(a) * len, y + Math.sin(a) * len);
    gr.addColorStop(0, `rgba(255,250,235,${al})`); gr.addColorStop(1, "rgba(255,250,235,0)"); g.fillStyle = gr;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a - w2 / len) * len, y + Math.sin(a - w2 / len) * len); g.lineTo(x + Math.cos(a + w2 / len) * len, y + Math.sin(a + w2 / len) * len); g.closePath(); g.fill(); }
  g.restore();
}
function ridgeP(xs, ys, base, c, o, top, bot) { const P0 = xs.map((x, i) => [x, ys[i]]); P0.push([xs[xs.length - 1], base], [xs[0], base]); polyP(P0, c, o, top, bot); }
function par(depth, fn) { g.save(); g.translate((CAM.x - 540) * (1 - depth), (CAM.y - CY_BASE) * (1 - depth) * .5); fn(); g.restore(); }
const wX = o => [-700 - XP, Math.max(W, o.w || W) + 700 + XP];   // world x range a set paints (wider with "w" for pans / follow)
function pine(x, y, s, c = "#3f5a3a") {                // Japanese pine: a crooked trunk + flat cloud-like foliage pads
  g.lineCap = "round"; g.strokeStyle = "#4b3a2c"; g.lineWidth = s * .09; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x - s * .15, y - s * .5, x + s * .08, y - s * .95); g.stroke();
  for (const [dx, dy, w2] of [[-.25, -.55, .5], [.3, -.75, .45], [-.05, -1.0, .55], [.2, -1.2, .35]]) {
    g.beginPath(); g.ellipse(x + dx * s, y + dy * s, w2 * s * .55, s * .12, 0, 0, TAU); pf(c, y + dy * s - s * .12, y + dy * s + s * .12, shade(c, -.45)); }
}
function palm(x, y, s, c = "#7d9a5a") {
  g.strokeStyle = "#8a6a45"; g.lineWidth = s * .07; g.lineCap = "round"; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + s * .12, y - s * .6, x + s * .05, y - s * 1.1); g.stroke();
  g.strokeStyle = "#6b5034"; g.lineWidth = s * .015; for (let i = 0; i < 9; i++) { const yy = y - s * (.1 + i * .11); g.beginPath(); g.moveTo(x - s * .03 + s * .1 * i / 9, yy); g.lineTo(x + s * .05 + s * .1 * i / 9, yy - s * .02); g.stroke(); }
  const tx = x + s * .05, ty = y - s * 1.1;
  for (let i = 0; i < 8; i++) { const a = -Math.PI / 2 + (i - 3.5) * .42, L2 = s * (.55 + .1 * rnd(i)), ex = tx + Math.cos(a) * L2, ey = ty + Math.sin(a) * L2 * .6 + L2 * .35;
    g.beginPath(); g.moveTo(tx, ty); g.quadraticCurveTo(tx + Math.cos(a) * L2 * .6, ty + Math.sin(a) * L2 * .6 - s * .12, ex, ey);
    g.quadraticCurveTo(tx + Math.cos(a) * L2 * .5, ty + Math.sin(a) * L2 * .5 + s * .02, tx, ty); pf(c, ty - s * .4, ty + s * .4, shade(c, -.4)); }
}
function cypress(x, y, s, c = "#3f5a32") { g.beginPath(); g.moveTo(x, y - s); g.quadraticCurveTo(x + s * .2, y - s * .5, x + s * .13, y); g.lineTo(x - s * .13, y); g.quadraticCurveTo(x - s * .2, y - s * .5, x, y - s); pf(c, y - s, y, shade(c, -.4)); }
function lanternP(x, y, s, lit) {                     // hanging paper lantern (glows when the set is at dusk / night)
  g.strokeStyle = "#2a1c16"; g.lineWidth = Math.max(1.5, s * .06); g.beginPath(); g.moveTo(x, y - s * 1.2); g.lineTo(x, y - s * .7); g.stroke();
  g.beginPath(); g.ellipse(x, y, s * .52, s * .7, 0, 0, TAU); g.fillStyle = lit ? "#ffd27a" : "#e8b25a"; g.fill(); g.strokeStyle = "#7a4a22"; g.lineWidth = Math.max(1.2, s * .05); g.stroke();
  g.strokeStyle = "rgba(122,74,34,.5)"; g.beginPath(); for (const k of [-.35, 0, .35]) { g.moveTo(x - s * .5, y + k * s); g.quadraticCurveTo(x, y + k * s + s * .08, x + s * .5, y + k * s); } g.stroke();
  g.fillStyle = "#2a1c16"; g.fillRect(x - s * .3, y - s * .78, s * .6, s * .14); g.fillRect(x - s * .3, y + s * .64, s * .6, s * .14);
}
function glowAt(x, y, rad, c = "255,190,110", a = .55) {
  g.save(); g.globalCompositeOperation = "lighter"; const gr = g.createRadialGradient(x, y, 0, x, y, rad); gr.addColorStop(0, `rgba(${c},${a})`); gr.addColorStop(.4, `rgba(${c},${a * .35})`); gr.addColorStop(1, `rgba(${c},0)`);
  g.fillStyle = gr; g.fillRect(x - rad, y - rad, rad * 2, rad * 2); g.restore();
}
function roofP(xl, xr, yt, yb, over, lift, c = "#2f3742") {   // Japanese curved roof with upturned eaves
  const hgt = yb - yt;
  g.beginPath(); g.moveTo(xl - over, yb - lift); g.quadraticCurveTo(xl - over * .2, yb + hgt * .05, xl + over * .6, yb + hgt * .02); g.lineTo(xr - over * .6, yb + hgt * .02);
  g.quadraticCurveTo(xr + over * .2, yb + hgt * .05, xr + over, yb - lift); g.quadraticCurveTo(xr - over * .2, yb - hgt * .25, xr - over * .35, yt); g.lineTo(xl + over * .35, yt);
  g.quadraticCurveTo(xl + over * .2, yb - hgt * .25, xl - over, yb - lift); g.closePath(); pf(c, yt, yb, "#141a22", .12, -.12);
  g.save(); g.clip(); g.strokeStyle = "rgba(255,255,255,.08)"; g.lineWidth = 3; g.beginPath(); for (let x = xl - over; x < xr + over; x += 22) { g.moveTo(x, yt); g.lineTo(x + (x - (xl + xr) / 2) * .08, yb + 10); } g.stroke(); g.restore();
  g.strokeStyle = "#8a96a6"; g.lineWidth = 4; g.beginPath(); g.moveTo(xl - over * .9, yb - lift * .9); g.quadraticCurveTo(xl - over * .2, yb + hgt * .05, xl + over * .6, yb + hgt * .02); g.lineTo(xr - over * .6, yb + hgt * .02);
  g.quadraticCurveTo(xr + over * .2, yb + hgt * .05, xr + over * .9, yb - lift * .9); g.stroke();
}
function castleKeep(cx, base, s) {                     // 5-tier Japanese castle keep on its stone base; s = scale (1 = ~420 px wide base)
  const X = v => cx + v * s, Y = v => base + v * s;
  polyP([[X(-250), Y(0)], [X(250), Y(0)], [X(215), Y(-270)], [X(-215), Y(-270)]], "#666062", "#3a3532", .05, -.18);   // stone base
  g.save(); g.beginPath(); g.moveTo(X(-250), Y(0)); g.lineTo(X(250), Y(0)); g.lineTo(X(215), Y(-270)); g.lineTo(X(-215), Y(-270)); g.closePath(); g.clip();
  for (let row = 0; row < 7; row++) { const yy = Y(-row * 40 - 20); let xx = X(-260) + (row % 2) * 24 * s;
    while (xx < X(260)) { const w2 = (46 + rnd(row * 17 + xx) * 30) * s; g.beginPath(); g.roundRect(xx + 3, yy - 17 * s, w2 - 6, 34 * s, 12 * s);
      g.fillStyle = ["#6f6865", "#79726b", "#5f5a5c", "#837a71"][Math.floor(rnd(xx * .3 + row) * 4)]; g.fill(); g.strokeStyle = "#3a3532"; g.lineWidth = 2.5; g.stroke(); xx += w2; } }
  g.restore();
  const tiers = [[-205, 205, -270, -360], [-178, 178, -400, -478], [-150, 150, -512, -580], [-120, 120, -612, -672], [-92, 92, -702, -760]];
  tiers.forEach(([a, b, yb, yt], i) => {
    rp(X(a), Y(yt), (b - a) * s, (yb - yt) * s, "#f4eae5", "#8f857e", 0, .04, -.12);
    g.fillStyle = "#3c3533"; for (let k = 0; k < 3 + (4 - i); k++) { const wx = X(a + 22 + k * (b - a - 44) / Math.max(1, 2 + (4 - i))); g.fillRect(wx, Y(yt + 22), 12 * s, 24 * s); }
    if (i === 1 || i === 3) { g.beginPath(); g.moveTo(X(-60), Y(yt - 4)); g.lineTo(X(0), Y(yt - 52)); g.lineTo(X(60), Y(yt - 4)); g.closePath(); pf("#f4eae5", Y(yt - 52), Y(yt), "#2a2f38"); }
    const ny = i < 4 ? tiers[i + 1][2] : yt - 70;
    roofP(X(a - 4), X(b + 4), Y(i < 4 ? ny + 6 : yt - 60), Y(yt + 8), 34 * s, 22 * s);
  });
  g.fillStyle = "#d9a83a"; g.strokeStyle = "#5a4214"; g.lineWidth = 2;               // golden ridge ornaments
  for (const sx of [-1, 1]) { g.beginPath(); g.ellipse(X(sx * 70), Y(-830), 9 * s, 15 * s, sx * .4, 0, TAU); g.fill(); g.stroke(); }
}

const PSETS = {
  // ======================================================================== Style 5, Edo pack
  edo_castle(G, b, o) {
    const [x0, x1] = wX(o); skyP("#4f88b5", "#b5d2de", -900, 1250, x0, x1);
    par(.15, () => { cloudP(140, 300, 120); cloudP(420, 210, 80); cloudP(-80, 520, 90); });
    streaksP(1150, -200, 2.25, 5, .07);
    par(.35, () => { ridgeP([x0, 0, 220, 430, 700, 980, x1], [1120, 1060, 1085, 1035, 1070, 1045, 1110], 1300, mixC("#5d7a63", "#b5d2de", .45), false); });
    par(.55, () => castleKeep(o.castle_x ?? 790, 1150, o.castle_s ?? 1.15));
    pine(o.castle_x !== undefined ? o.castle_x - 330 : 470, 1180, 230); pine(1070, 1190, 200);
    rp(x0, 1118, x1 - x0, 82, "#f1e8df", "#8f857e", 0, .02, -.1);                       // white boundary wall + tiled cap
    roofP(x0 + 40, x1 - 40, 1088, 1124, 18, 6, "#39414c");
    g.fillStyle = "#cfb48c"; g.fillRect(x0, 1200, x1 - x0, 1600); skyP("#d8c09a", "#b99868", 1200, 2400, x0, x1);
    g.strokeStyle = "rgba(120,92,60,.35)"; g.lineWidth = 3; g.beginPath(); for (let i = 0; i < 26; i++) { const x = x0 + rnd(i + 7) * (x1 - x0), y = 1260 + rnd(i * 3) * 600; g.moveTo(x, y); g.lineTo(x + 30, y); } g.stroke();
    if (o.banners !== false) for (const [bx, cc] of [[560, "#b8312f"], [600, "#f4eae5"]]) { g.strokeStyle = "#3a2a20"; g.lineWidth = 5; g.beginPath(); g.moveTo(bx, 1120); g.lineTo(bx, 860); g.stroke(); rp(bx, 870, 34, 90, cc, "#3a2a20"); }
  },
  edo_street(G, b, o) {
    const [x0, x1] = wX(o), VPx = o.vp ? o.vp[0] : 540, VPy = o.vp ? o.vp[1] : 900, dusk = o.time === "dusk" || o.time === "night";
    skyP(dusk ? "#e7905a" : "#5b93bd", dusk ? "#f3c48a" : "#c2dbe3", -900, VPy + 60, x0, x1);
    if (!dusk) par(.2, () => { cloudP(300, 330, 90); cloudP(760, 260, 70); });
    par(.6, () => castleKeep(VPx, VPy + 10, .32));
    const ps = (x, y, u) => [x + (VPx - x) * u, y + (VPy - y) * u];
    g.beginPath(); g.moveTo(x0, 2400); g.lineTo(x0, G); g.lineTo(VPx - 30, VPy); g.lineTo(VPx + 30, VPy); g.lineTo(x1, G); g.lineTo(x1, 2400); g.closePath();
    const rg = g.createLinearGradient(0, VPy, 0, 2000); rg.addColorStop(0, "#d9c29c"); rg.addColorStop(1, "#b69369"); g.fillStyle = rg; g.fill();
    g.strokeStyle = "rgba(110,84,56,.28)"; g.lineWidth = 3; g.beginPath(); for (let i = -6; i <= 6; i++) { g.moveTo(VPx + i * 8, VPy + 4); g.lineTo(VPx + i * 260, 2200); } g.stroke();
    const us = [0, .3, .5, .63, .72, .79, .84, .875, .9];
    const lights = [];
    for (const side of [-1, 1]) {
      const xn = side < 0 ? -80 : 1160, Hn = 1050;
      for (let k = us.length - 2; k >= 0; k--) {
        const u0 = us[k], u1 = us[k + 1], P = (u, fy) => ps(xn, G - fy * Hn, u), wall = ["#77604e", "#6d5646", "#806a57"][k % 3];
        polyP([P(u0, 0), P(u0, .86), P(u1, .86), P(u1, 0)], wall, "#2e211a", .06, -.12);
        polyP([P(u0, .05), P(u0, .4), P(u1, .4), P(u1, .05)], k % 2 ? "#3d3029" : "#2f3a4a", "#1e1612");                 // shop opening / noren
        if (k % 2 === 0) { g.strokeStyle = "#e9e0cf"; g.lineWidth = 3 * (1 - u0); g.beginPath(); const m = VX(P(u0, .4), P(u1, .4), .5); g.moveTo(...m); g.lineTo(...VX(P(u0, .2), P(u1, .2), .5)); g.stroke(); }
        g.strokeStyle = "#2b2019"; g.lineWidth = Math.max(1.5, 4 * (1 - u0)); g.beginPath();                              // upstairs lattice
        for (let j = 1; j < 8; j++) { const a = VX(P(u0, .52), P(u1, .52), j / 8), c2 = VX(P(u0, .78), P(u1, .78), j / 8); g.moveTo(...a); g.lineTo(...c2); } g.stroke();
        const ov = side * -36 * (1 - u0);
        polyP([VA(P(u0, .4), [ov, 0]), VA(P(u0, .5), [0, 0]), P(u1, .5), VA(P(u1, .4), [ov * (1 - u1) / (1 - u0 || 1), 0])], "#3b3632", "#191512");   // eave between floors
        polyP([VA(P(u0, .84), [ov * 1.4, 0]), VA(P(u0, .98), [0, 0]), P(u1, .98), VA(P(u1, .84), [ov * 1.4 * (1 - u1) / (1 - u0 || 1), 0])], "#45403c", "#191512");
        if (k < 6) { const q = VA(VX(P(u0, .36), P(u1, .36), .5), [ov * .9, 0]); lanternP(q[0], q[1], 34 * (1 - (u0 + u1) / 2) * 1.6, dusk); lights.push([q[0], q[1], 34 * (1 - (u0 + u1) / 2) * 1.6]); }
      }
    }
    if (o.cart !== false) { g.save(); g.translate(o.cart_x ?? 820, G - 40); const s = .9; rp(-120 * s, -70 * s, 230 * s, 34 * s, "#8a6a45", "#3a2a20"); for (const xx of [-80, 70]) { g.beginPath(); g.arc(xx * s, 0, 46 * s, 0, TAU); pf("#6b4f33", -46, 46, "#2a1c16"); g.beginPath(); g.arc(xx * s, 0, 10 * s, 0, TAU); g.fillStyle = "#2a1c16"; g.fill(); }
      for (let i = 0; i < 2; i++) { g.beginPath(); g.ellipse((-40 + i * 80) * s, -110 * s, 55 * s, 40 * s, 0, 0, TAU); pf("#d8c49a", -150, -70, "#8a6a3a"); } g.restore(); }
    if (dusk) return () => { for (const [x, y, s] of lights) glowAt(x, y, s * 4.2, "255,180,90", .55); };
  },
  shoji_room(G, b, o) {
    const [x0, x1] = wX(o), WB = o.wall_base ?? 1180, fus = o.wall === "fusuma";
    rp(x0, -900, x1 - x0, 1240, "#4a3326", false);                                          // ceiling + beam
    rp(x0, 300, x1 - x0, 60, "#3a281f", "#20150f");
    rp(x0, 360, x1 - x0, 90, "#6b4a35", "#2e1f17");
    g.strokeStyle = "#2e1f17"; g.lineWidth = 3; g.beginPath(); for (let x = x0; x < x1; x += 46) { g.moveTo(x, 372); g.lineTo(x + 20, 440); } g.stroke();
    const pw = 270;
    for (let x = Math.floor(x0 / pw) * pw; x < x1; x += pw) {
      if (fus) { rp(x + 13, 450, pw - 26, WB - 530, "#e9dcc4", "#5a3d2e", 0, .04, -.08);
        g.save(); g.beginPath(); g.rect(x + 13, 450, pw - 26, WB - 530); g.clip(); g.globalAlpha = .55;
        ridgeP([x, x + 80, x + 150, x + 210, x + pw], [900, 760, 820, 700, 860], WB, "#9fb0a2", false); ridgeP([x, x + 120, x + pw], [980, 900, 960], WB, "#7f9488", false); g.restore();
        g.beginPath(); g.arc(x + pw - 40, WB - 220, 8, 0, TAU); g.fillStyle = "#3a281f"; g.fill(); }
      else { rp(x + 13, 450, pw - 26, WB - 530, "#e7dccd", "#5a3d2e", 0, .06, -.06);
        g.strokeStyle = "#5a3d2e"; g.lineWidth = 5; g.beginPath();
        for (let j = 1; j < 3; j++) { g.moveTo(x + 13 + j * (pw - 26) / 3, 450); g.lineTo(x + 13 + j * (pw - 26) / 3, WB - 80); }
        for (let j = 1; j < 5; j++) { g.moveTo(x + 13, 450 + j * (WB - 530) / 5); g.lineTo(x + pw - 13, 450 + j * (WB - 530) / 5); } g.stroke(); }
      rp(x - 13, 300, 26, WB - 300, "#412b23", "#20150f", 0, .1, -.1);
    }
    rp(x0, WB - 80, x1 - x0, 80, "#6b4a35", "#2e1f17");
    g.save(); g.globalCompositeOperation = "lighter"; const lg = g.createLinearGradient(1100, 300, 300, 1500); lg.addColorStop(0, "rgba(255,240,210,.22)"); lg.addColorStop(1, "rgba(255,240,210,0)");
    g.fillStyle = lg; g.beginPath(); g.moveTo(700, 450); g.lineTo(1300, 450); g.lineTo(900, 2200); g.lineTo(-200, 2200); g.closePath(); g.fill(); g.restore();
    const VPx = 540, VPy = o.floor_vp ?? 560;                                                // tatami in perspective
    g.beginPath(); g.rect(x0, WB, x1 - x0, 1600); g.fillStyle = vgr("#bfae7c", WB, 2000, .05, -.22); g.fill();
    g.strokeStyle = "#2f3326"; g.lineWidth = 9; g.beginPath();
    for (let k = -6; k <= 6; k++) { const xb = VPx + k * 230; g.moveTo(xb, WB); g.lineTo(VPx + (xb - VPx) * (2400 - VPy) / (WB - VPy), 2400); }
    for (const yy of [WB + 110, WB + 300, WB + 640]) { g.moveTo(x0, yy); g.lineTo(x1, yy); } g.stroke();
    g.strokeStyle = "rgba(90,70,40,.18)"; g.lineWidth = 2; g.beginPath(); for (let yy = WB + 14; yy < 2200; yy += 16 + (yy - WB) * .02) { g.moveTo(x0, yy); g.lineTo(x1, yy); } g.stroke();
  },
  desk_close(G, b, o) {                                 // a table top filling the frame (inserts: scroll, abacus, brush, coins)
    const [x0, x1] = wX(o), top = o.top ?? 980, wood = o.wood || "#8a5a3a";
    skyP(o.wall || "#d9cbb5", shade(o.wall || "#d9cbb5", -.12), -900, top, x0, x1);
    g.globalAlpha = .35; for (let x = -200 - Math.ceil(XP / 300) * 300; x < 1300 + XP; x += 300) rp(x, -900, 30, top + 900, "#6b4a35", false); g.globalAlpha = 1;
    g.save(); g.globalCompositeOperation = "lighter"; glowAt(800, 300, 900, "255,235,200", .25); g.restore();
    rp(x0, top, x1 - x0, 2400 - top, wood, false, 0, .12, -.25);
    g.strokeStyle = shade(wood, -.3); g.lineWidth = 3; g.globalAlpha = .45; g.beginPath();
    for (let i = 0; i < 18; i++) { const y = top + 40 + i * 52 + rnd(i) * 20; g.moveTo(x0, y); g.bezierCurveTo(200, y + 18 * Math.sin(i), 700, y - 14, x1, y + 8 * Math.cos(i)); } g.stroke(); g.globalAlpha = 1;
    g.strokeStyle = shade(wood, .35); g.lineWidth = 6; g.beginPath(); g.moveTo(x0, top + 3); g.lineTo(x1, top + 3); g.stroke();
  },
  rice_shop(G, b, o) {
    PSETS.shoji_room(G, b, { ...o, wall_base: 1150 });
    for (const sx of [-1, 1]) { const x = sx < 0 ? -40 : 830; rp(x, 470, 290, 600, "#6b4a35", "#2e1f17");
      for (let r2 = 0; r2 < 3; r2++) { rp(x + 10, 650 + r2 * 190, 270, 16, "#4a3326", "#20150f");
        for (let k = 0; k < 3; k++) { g.beginPath(); g.ellipse(x + 55 + k * 90, 610 + r2 * 190, 46, 36, 0, 0, TAU); pf("#d8c49a", 575 + r2 * 190, 646 + r2 * 190, "#8a6a3a"); } } }
  },
  // ======================================================================== Style 5, Egypt pack
  egypt_court(G, b, o) {
    const [x0, x1] = wX(o), WB = 1200, op = o.opening ?? 700;
    skyP("#9fc4cc", "#efe6cf", -900, 1100, x0, x1);
    par(.3, () => { ridgeP([op - 100, op + 100, op + 260, op + 420, x1], [1060, 1000, 1030, 985, 1050], 1200, "#e0c79a", false); });
    par(.5, () => { palm(op + 120, 1150, 330); palm(op + 300, 1170, 260); });
    rp(x0, 380, op - x0, WB - 380, "sandstone", "#916144", 0, .06, -.14);                     // the carved wall
    g.strokeStyle = "#b98f60"; g.lineWidth = 4;
    for (const [ry0, ry1] of [[440, 700], [730, 950]]) {
      g.strokeRect(-60, ry0, op - 40, ry1 - ry0);
      for (let k = 0; k < 6; k++) { const cx = 20 + k * 115, base = ry1 - 20, hh = (ry1 - ry0) * .62;    // abstract relief figures + lotus (never readable glyphs)
        if (k % 3 === 2) { g.beginPath(); g.moveTo(cx, base); g.lineTo(cx, base - hh * .6); g.moveTo(cx, base - hh * .6); g.quadraticCurveTo(cx - 26, base - hh * .75, cx - 20, base - hh * .95); g.moveTo(cx, base - hh * .6);
          g.quadraticCurveTo(cx + 26, base - hh * .75, cx + 20, base - hh * .95); g.moveTo(cx, base - hh * .6); g.lineTo(cx, base - hh); g.stroke(); continue; }
        g.beginPath(); g.arc(cx, base - hh + 16, 14, 0, TAU); g.moveTo(cx, base - hh + 30); g.lineTo(cx, base - hh * .45); g.lineTo(cx - 16, base); g.moveTo(cx, base - hh * .45); g.lineTo(cx + 16, base);
        g.moveTo(cx, base - hh * .8); g.lineTo(cx + 30, base - hh * .65); g.moveTo(cx, base - hh * .8); g.lineTo(cx - 24, base - hh * .55); g.stroke(); } }
    g.save(); g.beginPath(); g.rect(x0, 965, op - x0, 60); g.clip();                          // chevron frieze red / teal / gold
    for (let x = x0, i = 0; x < op; x += 46, i++) { g.beginPath(); g.moveTo(x, 1025); g.lineTo(x + 23, 970); g.lineTo(x + 46, 1025); g.closePath(); g.fillStyle = ["#b5473a", "#3f8a8c", "#d9a441"][i % 3]; g.fill(); }
    g.restore(); g.strokeStyle = "#916144"; g.lineWidth = 4; g.strokeRect(x0, 965, op - x0, 60);
    if (o.niche) { rp(130, 520, 380, 520, "#9a6c4a", "#5e4030", 0, -.1, -.3); rp(110, 1010, 420, 40, "#dbb281", "#916144"); }
    const column = (cx, w2) => {                       // painted column with a lotus capital
      rp(cx - w2 / 2, 470, w2, WB - 470, "#e2c08f", "#916144", 0, .08, -.15);
      for (const [yy, cc] of [[560, "#3f8a8c"], [600, "#b5473a"], [640, "#d9a441"], [1060, "#3f8a8c"], [1100, "#b5473a"]]) rp(cx - w2 / 2, yy, w2, 26, cc, "#7a5236");
      g.beginPath(); g.moveTo(cx - w2 * .5, 470); g.quadraticCurveTo(cx - w2 * 1.05, 400, cx - w2 * .9, 330); g.lineTo(cx + w2 * .9, 330); g.quadraticCurveTo(cx + w2 * 1.05, 400, cx + w2 * .5, 470); g.closePath(); pf("#3f8a8c", 330, 470, "#235457");
      g.strokeStyle = "#b5473a"; g.lineWidth = 6; g.beginPath(); for (const k of [-.6, -.2, .2, .6]) { g.moveTo(cx + k * w2 * .5, 468); g.quadraticCurveTo(cx + k * w2 * .9, 400, cx + k * w2 * 1.0, 336); } g.stroke();
      rp(cx - w2 * .95, 300, w2 * 1.9, 34, "#dbb281", "#916144");
    };
    column(op + 70, 130); column(op + 380, 120);
    rp(x0, 270, x1 - x0, 40, "#c99e6c", "#916144");
    g.beginPath(); g.rect(x0, WB, x1 - x0, 1300); g.fillStyle = vgr("#dcb98c", WB, 2000, .05, -.18); g.fill();
    g.strokeStyle = "rgba(145,97,68,.35)"; g.lineWidth = 3; g.beginPath(); for (const yy of [1290, 1420, 1600, 1850]) { g.moveTo(x0, yy); g.lineTo(x1, yy); }
    for (let x = -400; x < 1500; x += 210) { g.moveTo(x, WB); g.lineTo(540 + (x - 540) * 2.2, 2200); } g.stroke();
    if (o.mat !== false) { g.beginPath(); g.moveTo(70, 1330); g.lineTo(620, 1330); g.lineTo(700, 1560); g.lineTo(-20, 1560); g.closePath(); pf("#d9c08a", 1330, 1560, "#8a6a3a");
      g.strokeStyle = "#a8443a"; g.lineWidth = 12; g.stroke(); g.strokeStyle = "rgba(138,106,58,.4)"; g.lineWidth = 2; g.beginPath(); for (let i = 1; i < 12; i++) { g.moveTo(70 + i * 46, 1330); g.lineTo(-20 + i * 60, 1560); } g.stroke(); }
    if (o.jars !== false) for (const [jx, js] of [[60, 1.0], [180, .8]]) jarAt(jx, WB + 70, 150 * js);
    streaksP(1200, -300, 2.2, 4, .08);
  },
  // ======================================================================== Style 5, Rome pack
  roman_camp(G, b, o) {
    const [x0, x1] = wX(o); skyP("#86b9dc", "#dceaf0", -900, 1150, x0, x1);
    par(.2, () => { cloudP(200, 300, 110); cloudP(820, 220, 85); });
    par(.3, () => ridgeP([x0, 100, 380, 640, 900, x1], [1010, 960, 1000, 940, 990, 1020], 1250, mixC("#7f9a52", "#dceaf0", .5), false));
    par(.5, () => { ridgeP([x0, 200, 520, 800, x1], [1080, 1040, 1075, 1030, 1070], 1250, "#7f9a52", false); for (const [cx, s] of [[60, 260], [140, 210], [930, 280], [1010, 220]]) cypress(cx, 1110, s); });
    for (let x = Math.floor(x0 / 52) * 52; x < x1; x += 52) { g.beginPath(); g.moveTo(x, 1250); g.lineTo(x, 1060); g.lineTo(x + 22, 1028); g.lineTo(x + 44, 1060); g.lineTo(x + 44, 1250); g.closePath(); pf(x % 104 ? "#7a5636" : "#86603d", 1028, 1250, "#3e2a1a"); }
    rp(x0, 1110, x1 - x0, 18, "#5a3d27", "#2e1f12");
    for (const [tx, s] of [[180, 1], [700, .85]]) { g.beginPath(); g.moveTo(tx - 150 * s, 1300); g.lineTo(tx, 1120 * s + 1300 * (1 - s) - 40); g.lineTo(tx + 150 * s, 1300); g.closePath(); pf("#b08a5a", 1120, 1300, "#5e4630");
      g.beginPath(); g.moveTo(tx - 30 * s, 1300); g.lineTo(tx, 1190); g.lineTo(tx + 30 * s, 1300); g.closePath(); g.fillStyle = "#3a2a1c"; g.fill(); }
    g.beginPath(); g.rect(x0, 1250, x1 - x0, 1300); g.fillStyle = vgr("#9aa05a", 1250, 2000, .05, -.2); g.fill();
    g.beginPath(); g.moveTo(380, 1250); g.lineTo(700, 1250); g.lineTo(1100, 2200); g.lineTo(-100, 2200); g.closePath(); g.fillStyle = vgr("#c8a77a", 1250, 2200, .05, -.15); g.fill();
    g.strokeStyle = "rgba(70,80,40,.5)"; g.lineWidth = 3; g.beginPath(); for (let i = 0; i < 40; i++) { const x = x0 + rnd(i) * (x1 - x0), y = 1280 + rnd(i + 9) * 500; if (x > 300 && x < 800) continue; g.moveTo(x, y); g.lineTo(x - 6, y - 18); g.moveTo(x, y); g.lineTo(x + 7, y - 16); } g.stroke();
  },
  forum(G, b, o) {
    const [x0, x1] = wX(o); skyP("#7fb2d6", "#e2edf0", -900, 1200, x0, x1);
    par(.4, () => { rp(160, 560, 760, 70, "#efe6d2", "#9c8f78"); g.beginPath(); g.moveTo(130, 560); g.lineTo(540, 360); g.lineTo(950, 560); g.closePath(); pf("#efe6d2", 360, 560, "#9c8f78");
      g.beginPath(); g.moveTo(220, 540); g.lineTo(540, 400); g.lineTo(860, 540); g.closePath(); pf("#e1d6bf", 400, 540, "#9c8f78");
      for (let i = 0; i < 6; i++) { const cx = 210 + i * 132; rp(cx - 30, 630, 60, 520, "#f2eadb", "#9c8f78", 0, .08, -.12); g.strokeStyle = "rgba(156,143,120,.6)"; g.lineWidth = 3; g.beginPath(); for (const k of [-15, 0, 15]) { g.moveTo(cx + k, 640); g.lineTo(cx + k, 1140); } g.stroke(); }
      rp(140, 1150, 800, 40, "#e1d6bf", "#9c8f78"); rp(110, 1190, 860, 40, "#d5c9b0", "#9c8f78"); });
    g.beginPath(); g.rect(x0, 1230, x1 - x0, 1300); g.fillStyle = vgr("#d8ccb4", 1230, 2000, .05, -.18); g.fill();
    g.strokeStyle = "rgba(140,125,100,.45)"; g.lineWidth = 3; g.beginPath(); for (const yy of [1300, 1420, 1600, 1860]) { g.moveTo(x0, yy); g.lineTo(x1, yy); } for (let x = -500; x < 1600; x += 190) { g.moveTo(540 + (x - 540) * .35, 1230); g.lineTo(540 + (x - 540) * 1.8, 2200); } g.stroke();
  },
  // ======================================================================== Style 4, Cozy
  metro_platform(G, b, o) {
    const [x0, x1] = wX(o), warm = o.time === "warm";
    skyP(warm ? "#bfb79c" : "#506470", warm ? "#d7cfb3" : "#6f8f8d", -900, 520, x0, x1);
    g.strokeStyle = warm ? "#8d8670" : "#3b4b55"; g.lineWidth = 7; g.beginPath(); for (let x = Math.floor(x0 / 600) * 600; x < x1; x += 600) { g.moveTo(x - 300, 520); g.quadraticCurveTo(x, -80, x + 300, 520); } g.stroke();
    for (let x = Math.floor(x0 / 600) * 600; x < x1; x += 600) rp(x - 160, 330, 320, 16, "#f4f0d8", "#9a9a86", 8);
    rp(x0, 470, x1 - x0, 60, warm ? "#d2c9ad" : "#5d7778", warm ? "#8d8670" : "#33454c");
    const tr = o.train !== false && !warm || o.train === true;
    if (tr) {                                          // the train slides past ("train": {"speed": 900, "dir": -1})
      const T0 = typeof o.train === "object" ? o.train : {}, sp = T0.speed ?? 700, dir = T0.dir ?? -1, car = 980, off = (((CURT - (b.t || 0)) * sp * dir) % car + car) % car;
      for (let x = Math.floor((x0 - off) / car) * car + off; x < x1 + car; x += car) {
        rp(x + 12, 560, car - 24, 560, "#468285", "#24474a", 40, .1, -.12);
        for (let k = 0; k < 4; k++) { const wx = x + 70 + k * 225; if (k === 2) { rp(wx - 20, 600, 150, 500, "#3f7779", "#24474a", 10); rp(wx - 10, 640, 60, 230, "#a4c6c4", "#24474a", 6); rp(wx + 60, 640, 60, 230, "#a4c6c4", "#24474a", 6); continue; }
          rp(wx, 640, 160, 180, "#a4c6c4", "#24474a", 12); g.strokeStyle = "rgba(255,255,255,.65)"; g.lineWidth = 6; g.beginPath(); g.moveTo(wx + 30, 790); g.lineTo(wx + 80, 670); g.moveTo(wx + 60, 800); g.lineTo(wx + 100, 700); g.stroke(); }
        rp(x + 12, 1090, car - 24, 30, "#2b3a3d", false); }
    } else { rp(x0, 530, x1 - x0, 620, warm ? "#d7cfb3" : "#6f8a88", warm ? "#9d9478" : "#3b4b55", 0, .03, -.06);
      if (warm) { rp(150, 700, 300, 200, "#efe9d6", "#7a7460", 6); rp(640, 640, 260, 70, "#2d3c4f", "#1b2430", 6); rp(560, 960, 300, 26, "#8a6a4a", "#4a3626"); for (const lx of [580, 830]) rp(lx, 986, 14, 90, "#4a3626", false); } }
    rp(x0, 1140, x1 - x0, 30, "#596d70", "#2f3d40");
    for (let x = Math.floor(x0 / 420) * 420 + 150; x < x1; x += 420) { rp(x, -900, 64, 2060, "#2d3c4f", "#1b2430", 0, .05, -.05); g.fillStyle = "#3a4055"; g.fillRect(x + 44, -900, 12, 2060); }
    g.beginPath(); g.rect(x0, 1160, x1 - x0, 1400); g.fillStyle = vgr(warm ? "#98afa0" : "#8dadaa", 1160, 2000, .06, -.14); g.fill();
    rp(x0, 1172, x1 - x0, 24, "#d9c27a", false);
    g.strokeStyle = "rgba(40,60,60,.25)"; g.lineWidth = 3; g.beginPath(); for (const yy of [1290, 1480, 1760]) { g.moveTo(x0, yy); g.lineTo(x1, yy); } for (let x = Math.floor(x0 / 300) * 300; x < x1; x += 300) { g.moveTo(x, 1200); g.lineTo(x - 120, 2200); } g.stroke();
  },
  cafe_terrace(G, b, o) {
    const [x0, x1] = wX(o); skyP("#bcd7dd", "#eef1e6", -900, 900, x0, x1);
    par(.4, () => { for (let i = LAND ? -4 : 0; i < (LAND ? 10 : 6); i++) { const x = -200 + i * 260, i2 = ((i % 2) + 2) % 2; rp(x, 300 + i2 * 60, 240, 1000, mixC(["#e6d9c4", "#d8d4c4", "#e9dfd0"][((i % 3) + 3) % 3], "#eef1e6", .35), "#b5b0a0");
      g.fillStyle = "rgba(150,160,160,.45)"; for (let r2 = 0; r2 < 5; r2++) for (let c2 = 0; c2 < 3; c2++) g.fillRect(x + 30 + c2 * 70, 380 + i2 * 60 + r2 * 150, 40, 80); } });
    rp(640, 420, 520, 840, "#535564", "#2e2f3a", 0, .06, -.1); rp(690, 640, 380, 380, "#cfd8d0", "#2e2f3a", 6); g.strokeStyle = "rgba(255,255,255,.6)"; g.lineWidth = 8; g.beginPath(); g.moveTo(740, 980); g.lineTo(860, 700); g.stroke();
    g.beginPath(); g.moveTo(600, 470); g.lineTo(1200, 470); g.lineTo(1200, 580); g.lineTo(600, 580); g.closePath(); pf("#b5574a", 470, 580, "#6e2f27");
    for (let x = 600, i = 0; x < 1200; x += 60, i++) { g.beginPath(); g.arc(x + 30, 580, 30, 0, Math.PI); pf(i % 2 ? "#b5574a" : "#efe4d2", 580, 610, "#6e2f27"); }
    g.beginPath(); g.rect(x0, 1250, x1 - x0, 1300); g.fillStyle = vgr("#e3e0d2", 1250, 2000, .05, -.12); g.fill();
    g.strokeStyle = "rgba(140,135,115,.35)"; g.lineWidth = 3; g.beginPath(); for (const yy of [1320, 1460, 1680, 1980]) { g.moveTo(x0, yy); g.lineTo(x1, yy); } for (let x = -600 - 2 * XP; x < 1700 + 2 * XP; x += 220) { g.moveTo(540 + (x - 540) * .5, 1250); g.lineTo(540 + (x - 540) * 1.6, 2200); } g.stroke();
    rp(78, 520, 18, 740, "#646674", "#3c3e4a"); g.beginPath(); g.arc(87, 500, 30, 0, TAU); pf("#f4ecd2", 470, 530, "#3c3e4a");
    const leaves = (cx, cy, s) => { for (let i = 0; i < 9; i++) { g.beginPath(); g.arc(cx + (rnd(i + cx) - .5) * s * 1.6, cy + (rnd(i + cy) - .5) * s * .8, s * (.3 + .2 * rnd(i * 7)), 0, TAU); pf(i % 2 ? "#93b07a" : "#5f775f", cy - s, cy + s, "#3f5040"); } };
    rp(-30, 200, 40, 1050, "#6b5a48", "#3a2f25"); leaves(-10, 160, 260); leaves(1090, 120, 220);
    g.save(); g.globalAlpha = .18; g.fillStyle = "#3d5a4a"; for (let i = 0; i < 14; i++) { const t0 = CURT * .6; g.beginPath(); g.ellipse(80 + rnd(i) * 900 + Math.sin(t0 + i) * 12, 1300 + rnd(i + 4) * 500, 50 + rnd(i * 3) * 40, 22, 0, 0, TAU); g.fill(); } g.restore();
  },
  // ======================================================================== Style 1A, Classic light: a hall of columns in one-point perspective
  hall(G, b, o) {
    const vp = o.vp || [540, 1150], F = 900, dz = (o.dz ? lerp(o.dz[0], o.dz[1], eIO(cl((CURT - b.t) / Math.max(.1, (o.dz_dur ?? (b.until - b.t)))))) : 0);
    g.save(); g.strokeStyle = "rgba(24,24,24,.55)"; g.lineWidth = 1.6; g.beginPath();
    for (let i = 0; i < (o.rays ?? 48); i++) { const a = Math.PI * (i / ((o.rays ?? 48) - 1)); g.moveTo(...vp); g.lineTo(vp[0] + Math.cos(a) * 3000, vp[1] + Math.sin(a) * 3000); }
    g.stroke(); g.strokeStyle = "rgba(24,24,24,.35)"; g.lineWidth = 1.4; g.beginPath();
    for (let i = 0; i < (o.burst ?? 56); i++) { const a = Math.PI + Math.PI * (i + .5) / (o.burst ?? 56), r0 = 160 + rnd(i) * 220; g.moveTo(vp[0] + Math.cos(a) * r0, vp[1] + Math.sin(a) * r0); g.lineTo(vp[0] + Math.cos(a) * 2600, vp[1] + Math.sin(a) * 2600); }
    g.stroke(); g.restore();
    const Zs = (o.depth || [1.05, 1.7, 2.7, 4.4, 7]).map(z => z - dz).filter(z => z > .35).sort((a, b2) => b2 - a);
    for (const Z of Zs) for (const sx of LAND ? [-2.4, -1, 1, 2.4] : [-1, 1]) {
      const X = (o.spread ?? 520) * sx, s = F / (Z * 900);
      const px = vp[0] + X * s * 1.0, base = vp[1] + 560 * s, hgt = 1500 * s, w2 = 120 * s;
      if (px + w2 < -200 - XP || px - w2 > W + 200 + XP || (Math.abs(sx) > 1 && Z < 2.6)) continue;   // 16:9 outer rows: not the nearest (a black slab at the edge)
      g.fillStyle = "#141414"; g.strokeStyle = "#e6e6e6"; g.lineWidth = 1.6;
      const box2 = (x, y, w3, h3) => { g.beginPath(); g.rect(x, y, w3, h3); g.fill(); g.stroke(); };
      box2(px - w2 * .85, base - 40 * s, w2 * 1.7, 40 * s); box2(px - w2 * .7, base - 70 * s, w2 * 1.4, 30 * s);
      g.beginPath(); g.moveTo(px - w2 * .55, base - 70 * s); g.lineTo(px - w2 * .47, base - hgt + 90 * s); g.lineTo(px + w2 * .47, base - hgt + 90 * s); g.lineTo(px + w2 * .55, base - 70 * s); g.closePath(); g.fill(); g.stroke();
      g.fillStyle = "#262626"; const inner = sx < 0 ? 1 : -1; g.beginPath(); g.moveTo(px + inner * w2 * .55, base - 70 * s); g.lineTo(px + inner * w2 * .47, base - hgt + 90 * s); g.lineTo(px + inner * w2 * .3, base - hgt + 90 * s); g.lineTo(px + inner * w2 * .36, base - 70 * s); g.closePath(); g.fill();
      g.fillStyle = "#141414"; box2(px - w2 * .62, base - hgt + 60 * s, w2 * 1.24, 30 * s); box2(px - w2 * .8, base - hgt + 20 * s, w2 * 1.6, 40 * s);
    }
  },
  wire_room(G, b, o) {                                   // a one-point perspective cage of thick black bars, drawn on from the back rectangle out
    const bk = o.back || [300, 560, 780, 1300], vpx = (bk[0] + bk[2]) / 2, k = eOut(cl((CURT - b.t) / (o.draw ?? .8))), lw2 = o.bar ?? 16;
    g.strokeStyle = "#141414"; g.lineWidth = lw2; g.lineCap = "square";
    const corners = [[bk[0], bk[1]], [bk[2], bk[1]], [bk[2], bk[3]], [bk[0], bk[3]]], out = [[-200 - XP, -260], [1280 + XP, -260], [1280 + XP, 2180], [-200 - XP, 2180]];
    g.beginPath(); for (let i = 0; i < 4; i++) { const a = corners[i], c = out[i]; g.moveTo(...a); g.lineTo(...VX(a, c, k)); } g.stroke();
    g.beginPath(); g.rect(bk[0], bk[1], bk[2] - bk[0], bk[3] - bk[1]); g.stroke();
    g.lineWidth = lw2 * .8; g.beginPath();
    for (let j = 1; j <= (o.bars ?? 7); j++) { const u = j / ((o.bars ?? 7) + 1) * k;
      for (const [i0, i1] of [[0, 3], [1, 2]]) { const a = VX(corners[i0], out[i0], u), c = VX(corners[i1], out[i1], u); g.moveTo(...a); g.lineTo(...c); } }
    for (let j = 1; j < 5; j++) { const xb = lerp(bk[0], bk[2], j / 5); g.moveTo(xb, bk[3]); g.lineTo(...VX([xb, bk[3]], [vpx + (xb - vpx) * 3.4, 2180], k)); g.moveTo(xb, bk[1]); g.lineTo(...VX([xb, bk[1]], [vpx + (xb - vpx) * 3.4, -260], k)); }
    g.stroke(); g.lineCap = "round";
  },
  void() {},
  // ======================================================================== Style 3, Prehistoric
  cave_interior(G, b, o) {
    const [x0, x1] = wX(o), mouth = o.mouth ?? 1;
    const wg = g.createRadialGradient(400, 800, 100, 400, 800, 1400); wg.addColorStop(0, "#e2c08a"); wg.addColorStop(.5, "#c59a5c"); wg.addColorStop(1, "#7c5530");
    g.fillStyle = wg; g.fillRect(x0, -900, x1 - x0, 2300);
    g.strokeStyle = "rgba(102,64,36,.45)"; g.lineWidth = 5; g.beginPath();
    for (let i = 0; i < 9; i++) { const y = 260 + i * 120 + rnd(i) * 40; g.moveTo(x0, y); for (let x = x0; x < x1; x += 160) g.quadraticCurveTo(x + 80, y + (rnd(i * 13 + x) - .5) * 60, x + 160, y + (rnd(i + x) - .5) * 30); } g.stroke();
    if (o.painting !== false) { g.strokeStyle = "rgba(150,60,35,.55)"; g.lineWidth = 7; g.beginPath(); const px = o.paint_x ?? 230, py = 560;     // a cave painting (animal outline, no text)
      g.ellipse(px, py, 95, 55, 0, 0, TAU); g.moveTo(px + 90, py - 20); g.quadraticCurveTo(px + 150, py - 30, px + 140, py + 60); for (const lx of [-60, -25, 25, 60]) { g.moveTo(px + lx, py + 45); g.lineTo(px + lx, py + 110); } g.stroke(); }
    if (mouth) { const mx = o.mouth_x ?? 800; g.beginPath(); g.moveTo(mx - 230, 1330); g.quadraticCurveTo(mx - 260, 760, mx, 740); g.quadraticCurveTo(mx + 250, 760, mx + 220, 1330); g.closePath();
      const mg = g.createRadialGradient(mx, 1100, 40, mx, 1100, 420); mg.addColorStop(0, "#1f120a"); mg.addColorStop(1, "#4a2d18"); g.fillStyle = mg; g.fill(); g.strokeStyle = "#2a1a0e"; g.lineWidth = 8; g.stroke(); }
    for (let i = 0; i < 9; i++) { const x = -100 + i * 150 + rnd(i * 5) * 60, l = 90 + rnd(i) * 160; g.beginPath(); g.moveTo(x - 40, -10); g.quadraticCurveTo(x - 6, l * .6, x, l); g.quadraticCurveTo(x + 8, l * .6, x + 44, -10); g.closePath(); pf("#b2834c", -10, l, "#5e3a1e"); }
    rp(x0, -900, x1 - x0, 900, "#8a5f36", "#5e3a1e");
    g.beginPath(); g.moveTo(x0, 1330); for (let x = x0; x <= x1; x += 120) g.lineTo(x, 1320 + (rnd(x) - .5) * 30); g.lineTo(x1, 2400); g.lineTo(x0, 2400); g.closePath(); pf("#b98a52", 1300, 2000, "#6b4426", .05, -.25);
    for (let i = 0; i < 7; i++) { const x = rnd(i + 30) * 1080, y = 1400 + rnd(i + 3) * 420, s = 26 + rnd(i * 7) * 30; g.beginPath(); g.ellipse(x, y, s * 1.4, s, 0, 0, TAU); pf("#8f7a62", y - s, y + s, "#4a3a2a"); }
  },
  rocky_plain(G, b, o) {
    const [x0, x1] = wX(o); skyP(o.time === "storm" ? "#2d2d39" : "#e9cf99", o.time === "storm" ? "#5a4d55" : "#f4e6c4", -900, 1150, x0, x1);
    par(.3, () => ridgeP([x0, 120, 300, 520, 760, 980, x1], [1040, 960, 990, 900, 980, 940, 1010], 1250, mixC("#c9a46e", "#f4e6c4", .4), false));
    par(.6, () => { polyP([[x0, 1250], [x0, 520], [80, 560], [210, 700], [260, 900], [330, 1250]], "#b98d56", "#6e4c2a", .08, -.2);
      g.strokeStyle = "rgba(110,76,42,.5)"; g.lineWidth = 4; g.beginPath(); for (let i = 0; i < 6; i++) { const y = 640 + i * 100; g.moveTo(x0, y); g.lineTo(150 + i * 25, y + 20); } g.stroke(); });
    g.beginPath(); g.moveTo(x0, 1230); for (let x = x0; x <= x1; x += 140) g.lineTo(x, 1225 + (rnd(x * .3) - .5) * 26); g.lineTo(x1, 2400); g.lineTo(x0, 2400); g.closePath(); pf("#c9a46a", 1220, 2000, "#7a5632", .04, -.24);
    g.strokeStyle = "#8f7a40"; g.lineWidth = 4; g.beginPath(); for (let i = 0; i < 30; i++) { const x = rnd(i * 3) * 1300 - 100, y = 1260 + rnd(i * 5 + 1) * 600; for (const a of [-.5, -.15, .2, .5]) { g.moveTo(x, y); g.lineTo(x + Math.sin(a) * 28, y - Math.cos(a) * 34); } } g.stroke();
    for (const [x, y, s] of [[900, 1300, 60], [130, 1420, 44]]) { g.beginPath(); g.ellipse(x, y, s * 1.5, s, 0, 0, TAU); pf("#a08a6c", y - s, y + s, "#4f4030"); }
  },
  // ======================================================================== Style 2B, Cinematic journey
  mountain_vista(G, b, o) {
    const [x0, x1] = wX(o); skyP("#79b8c4", "#d6eadf", -900, 1150, x0, x1);
    par(.15, () => { cloudP(200, 330, 130, "#fdfbf2", "#b8c8cf"); cloudP(820, 250, 100, "#fdfbf2", "#b8c8cf"); cloudP(560, 470, 70, "#fdfbf2", "#b8c8cf"); });
    par(.3, () => { ridgeP([x0, 150, 330, 520, 700, 880, x1], [1000, 900, 950, 860, 930, 880, 960], 1300, "#a5d1ca", false); ridgeP([x0, 250, 540, 820, x1], [1060, 1000, 1050, 990, 1040], 1300, "#8fbfb2", false); });
    par(.5, () => {                                  // two big peaks framing a V valley (lit faces warm, shadow faces charcoal)
      polyP([[x0, 1300], [x0, 330], [80, 260], [250, 520], [420, 980], [520, 1300]], "#232631", "#13151b", .04, -.1);
      polyP([[80, 260], [250, 520], [300, 760], [150, 560]], "#8f7162", "#4a3a33");
      polyP([[1180, 1300], [1180, 380], [960, 180], [820, 520], [660, 980], [560, 1300]], "#262a35", "#13151b", .04, -.1);
      polyP([[960, 180], [1060, 300], [1000, 620], [900, 380]], "#8f7162", "#4a3a33");
      polyP([[430, 1300], [520, 1080], [600, 1060], [680, 1300]], "#8d9e86", "#4c5a48");
    });
    polyP([[x0, 2400], [x0, 1420], [200, 1400], [520, 1440], [760, 1470], [x1, 1500], [x1, 2400]], "#1f222a", "#0e1014", .06, -.2);
    g.strokeStyle = "#b7a771"; g.lineWidth = 6; g.beginPath(); g.moveTo(x0, 1420); g.lineTo(200, 1400); g.lineTo(520, 1440); g.lineTo(760, 1470); g.lineTo(x1, 1500); g.stroke();
  },
  canyon_path(G, b, o) {
    const [x0, x1] = wX(o); skyP("#151820", "#3c4250", -900, 900, x0, x1);
    polyP([[x0, -900], [480, -900], [470, 300], [380, 900], [300, 1500], [x0, 2400]], "#1a1d24", "#0b0c10", .1, -.1);
    polyP([[x1, -900], [600, -900], [620, 300], [720, 900], [820, 1500], [x1, 2400]], "#211f20", "#0b0c10", .1, -.1);
    polyP([[300, 1500], [380, 900], [470, 620], [610, 620], [720, 900], [820, 1500], [x1, 2400], [x0, 2400]], "#2b3039", "#14161b", .1, -.2);
    g.strokeStyle = "rgba(160,170,190,.18)"; g.lineWidth = 4; g.beginPath(); for (let i = 0; i < 12; i++) { const u = i / 12, y = 640 + Math.pow(u, 1.6) * 1100, hw = 70 + Math.pow(u, 1.6) * 520; g.moveTo(540 - hw, y); g.lineTo(540 + hw, y); } g.stroke();
    g.strokeStyle = "rgba(255,255,255,.06)"; g.lineWidth = 3; g.beginPath(); for (let i = 0; i < 14; i++) { const x = rnd(i) * 300 + (i % 2 ? 720 : 0), y = rnd(i + 5) * 1500; g.moveTo(x, y); g.lineTo(x + 40, y + 90); } g.stroke();
  },
  summit(G, b, o) {
    const [x0, x1] = wX(o); skyP("#f6e7bf", "#f1dbaa", -900, 1100, x0, x1);
    g.save(); g.globalCompositeOperation = "lighter"; glowAt(540, 380, 700, "255,250,215", .55); g.restore();
    for (let i = 0; i < 8; i++) { const cx = -200 + i * 200 + (i % 2) * 50; cloudP(cx, 120 + (i % 3) * 40, 170, "#6a6d78", "#3f414b"); }
    par(.3, () => { ridgeP([x0, 200, 420, 650, 880, x1], [1020, 960, 1000, 940, 990, 1010], 1300, "#c2ad82", false); ridgeP([x0, 300, 600, 900, x1], [1090, 1050, 1080, 1040, 1080], 1300, "#b5a379", false);
      g.beginPath(); g.moveTo(x0, 1180); g.quadraticCurveTo(300, 1120, 540, 1170); g.quadraticCurveTo(800, 1210, x1, 1150); g.lineTo(x1, 1300); g.lineTo(x0, 1300); g.closePath(); g.fillStyle = "#acaf99"; g.fill();
      g.strokeStyle = "#bcd2cf"; g.lineWidth = 14; g.beginPath(); g.moveTo(80, 1300); g.quadraticCurveTo(400, 1200, 700, 1250); g.stroke(); });
    polyP([[x0, 2400], [x0, 1440], [300, 1420], [540, 1440], [820, 1415], [x1, 1450], [x1, 2400]], "#242931", "#0e1014", .05, -.2);
    g.strokeStyle = "#b7a771"; g.lineWidth = 10; g.beginPath(); g.moveTo(x0, 1440); g.lineTo(300, 1420); g.lineTo(540, 1440); g.lineTo(820, 1415); g.lineTo(x1, 1450); g.stroke();
  },
  // ======================================================================== Style 2A, Tech studio
  tech_studio(G, b, o) {
    const [x0, x1] = wX(o), hz = o.horizon ?? 1000, vp = o.vp || [540, 820];
    const rg = g.createRadialGradient(540, 150, 30, 540, 150, 1300); rg.addColorStop(0, "#fdfdfd"); rg.addColorStop(.45, "#f4f5f8"); rg.addColorStop(1, "#dbe0e6");
    g.fillStyle = rg; g.fillRect(x0, -900, x1 - x0, hz + 900);
    par(.4, () => { g.globalAlpha = .55; for (const sx of [-1, 1]) for (let r2 = 0; r2 < 3; r2++) for (let c2 = 0; c2 < 2; c2++) {
      const x = sx < 0 ? -60 + c2 * 170 + r2 * 20 : 900 - c2 * 170 - r2 * 20, y = 120 + r2 * 230; g.fillStyle = "rgba(160,170,185,.25)"; g.beginPath(); g.roundRect(x + 8, y + 10, 150, 200, 18); g.fill();
      g.fillStyle = "#eef0f3"; g.strokeStyle = "#dde1e6"; g.lineWidth = 3; g.beginPath(); g.roundRect(x, y, 150, 200, 18); g.fill(); g.stroke(); } g.globalAlpha = 1; });
    g.fillStyle = "#ebecef"; g.fillRect(x0, hz, x1 - x0, 1500);
    g.strokeStyle = "#d3d7dd"; g.lineWidth = 2; g.beginPath();
    for (let k = -14; k <= 14; k++) { g.moveTo(vp[0] + k * 30, hz); g.lineTo(vp[0] + k * 30 + k * 30 * (2400 - hz) / Math.max(40, hz - vp[1]) , 2400); }
    for (let z = 1; z < 30; z++) { const y = hz + (2400 - hz) * (1 / (1 + 6 / z)) * 1.2 - 40; if (y > hz) { g.moveTo(x0, y); g.lineTo(x1, y); } } g.stroke();
    for (const L of o.ledges || []) {                   // white extruded blocks: top face, front face, side face toward the gap
      const top = L.top ?? 1450, xa = L.x0, xb = L.x1;
      g.beginPath(); g.moveTo(xa, top); g.lineTo(xb, top); g.lineTo(xb + (vp[0] - xb) * .06, top - 50); g.lineTo(xa + (vp[0] - xa) * .06, top - 50); g.closePath(); g.fillStyle = "#f3f4f6"; g.fill(); g.strokeStyle = "#dfe3e8"; g.lineWidth = 2; g.stroke();
      g.save(); g.beginPath(); g.moveTo(xa, top); g.lineTo(xb, top); g.lineTo(xb + (vp[0] - xb) * .06, top - 50); g.lineTo(xa + (vp[0] - xa) * .06, top - 50); g.closePath(); g.clip();
      g.strokeStyle = "#dde1e6"; g.beginPath(); for (let x = xa; x < xb; x += 90) { g.moveTo(x, top); g.lineTo(x + (vp[0] - x) * .06, top - 50); } g.stroke(); g.restore();
      const fg = g.createLinearGradient(0, top, 0, 2400); fg.addColorStop(0, "#e5e8ec"); fg.addColorStop(1, "#cfd4da"); g.fillStyle = fg; g.fillRect(xa, top, xb - xa, 2400 - top);
      g.strokeStyle = "#c9ced5"; g.lineWidth = 3; g.beginPath(); g.moveTo(xa, top); g.lineTo(xb, top); g.stroke();
      for (const [ex, dir] of [[xa, -1], [xb, 1]]) if (L.sides !== false && ((dir > 0 && ex < vp[0] + 500) || (dir < 0 && ex > vp[0] - 500))) {
        g.fillStyle = "#d9dde2"; g.beginPath(); g.moveTo(ex, top); g.lineTo(ex + (vp[0] - ex) * .06, top - 50); g.lineTo(ex + (vp[0] - ex) * .06, 2400); g.lineTo(ex, 2400); g.closePath(); g.fill(); }
    }
    if (o.ledges) for (let i = 0; i + 1 < o.ledges.length; i++) { const a = o.ledges[i], c = o.ledges[i + 1], gx0 = Math.min(a.x1, c.x1), gx1 = Math.max(a.x0, c.x0);
      const hg = g.createLinearGradient(0, (a.top ?? 1450) - 50, 0, 2200); hg.addColorStop(0, "rgba(246,247,249,.0)"); hg.addColorStop(.25, "rgba(246,247,249,.95)"); hg.addColorStop(1, "#f6f7f9");
      g.fillStyle = hg; g.fillRect(gx0, (a.top ?? 1450) - 50, gx1 - gx0, 2400); }
  },
};
// ======================================================================== flat doodle land (2026-10-23, the "sketch" looks: flat sky + flat soil, a hand
// horizon line ABOVE the feet line, a flat sun / moon, outlined clouds and trees). Colours: options, else the theme palette ("sky", "soil",
// "sun", "night_sky", "night_soil"), else the defaults. o: {horizon: px above the ground (317), sky, soil, sun: false | {x, y, r, rays},
// moon: {x, y, r, phase 0..1 (1 = full)}, night: true (dark sky + stars, no tint), clouds: [[x, y, s]] (+ cloud_color, cloud_flat, cloud_line), trees: [[x, s, "pine" | "round"]],
// tufts: n, line: false, road / river: true | {x, w (bottom centre + width), top_x, top_w (at the horizon), bend, color} = a dirt road /
// a stream from the bottom of the frame back to the horizon (ruts / ripples drawn in)}
const VXs = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k];
PSETS.flat_land = (G, b, o) => {
  const [x0, x1] = wX(o), pc = (k, d) => typeof o[k] === "string" ? col(o[k]) : PAL[k] || d, night = !!o.night;
  const hz = G - (o.horizon ?? 317), sky = night ? pc("night_sky", "#262a5c") : pc("sky", "#8fc9dd"), soil = night ? pc("night_soil", "#6a4a2e") : pc("soil", "#99744a");
  if (o.sky2 && !night) { const gr = g.createLinearGradient(0, hz - 1300, 0, hz); gr.addColorStop(0, sky); gr.addColorStop(1, col(o.sky2)); g.fillStyle = gr; } else g.fillStyle = sky;
  g.fillRect(x0, -1600, x1 - x0, hz + 1600);
  if (night) { g.fillStyle = "#f4f1d8"; for (let i = 0; i < 90; i++) { const sx = x0 + rnd(i * 3.1) * (x1 - x0), sy = hz - 60 - rnd(i * 7.7) * 1500; g.beginPath(); g.arc(sx, sy, 2.5 + rnd(i) * 3, 0, TAU); g.fill(); } }
  const sun = o.sun === false || night ? null : { x: 540, y: G - 1130, r: 165, ...(typeof o.sun === "object" ? o.sun : {}) };
  if (sun) {
    if (sun.rays) { g.strokeStyle = pc("sun", "#ecd726"); g.lineWidth = 9; g.lineCap = "round"; g.beginPath();
      for (let i = 0; i < 18; i++) { const a = i / 18 * TAU + .1, r1 = sun.r * 1.25, r2 = sun.r * (1.9 + rnd(i) * .5); g.moveTo(sun.x + Math.cos(a) * r1, sun.y + Math.sin(a) * r1); g.lineTo(sun.x + Math.cos(a) * r2, sun.y + Math.sin(a) * r2); } g.stroke(); }
    g.fillStyle = pc("sun", "#ecd726"); g.beginPath(); for (let i = 0; i <= 24; i++) { const a = i / 24 * TAU, rr2 = sun.r * (1 + (rnd(i + 5) - .5) * .035); i ? g.lineTo(sun.x + Math.cos(a) * rr2, sun.y + Math.sin(a) * rr2) : g.moveTo(sun.x + rr2, sun.y); } g.fill();
  }
  if (o.moon) { const m = { x: 900, y: G - 1050, r: 110, phase: 1, ...o.moon }; g.fillStyle = "#f6f1cf"; g.strokeStyle = "#1c1c1c"; g.lineWidth = 4;
    g.beginPath(); g.arc(m.x, m.y, m.r, 0, TAU); g.fill(); g.stroke();
    if (m.phase < 1) { g.save(); g.beginPath(); g.arc(m.x, m.y, m.r - 2, 0, TAU); g.clip(); g.fillStyle = sky; g.beginPath(); g.arc(m.x + m.r * 2 * m.phase - m.r * .1, m.y - m.r * .05, m.r, 0, TAU); g.fill(); g.restore(); } }
  for (const [cx, cy, s] of o.clouds || []) { const fl = o.cloud_flat || 1; g.save(); g.translate(cx, cy); g.scale(1, fl); g.translate(-cx, -cy);   // cloud_flat: y squash (.55 = long flat clouds)
    g.beginPath(); for (const [dx, dy, r] of [[0, 0, .5], [-.55, .12, .34], [.55, .1, .38], [-.2, -.25, .36], [.25, -.28, .32]]) { g.moveTo(cx + dx * s + r * s, cy + dy * s); g.arc(cx + dx * s, cy + dy * s, r * s, 0, TAU); }
    g.restore(); g.strokeStyle = "#2a2a2a"; g.lineWidth = o.cloud_line || 7; g.stroke(); g.fillStyle = col(o.cloud_color || "#ffffff"); g.fill(); }   // cloud_color: e.g. a cream "#f3e6c4"
  for (const [hc, dy, amp, sd] of o.hills || []) {    // painted hill bands behind the soil: [colour, px above the horizon, amplitude, seed]
    g.fillStyle = col(hc); g.beginPath(); g.moveTo(x0, hz); for (let x = x0; x <= x1 + 160; x += 160) g.lineTo(x, hz - dy - Math.sin(x * .0021 + (sd || 0)) * amp - Math.sin(x * .0007 + (sd || 0) * 3) * amp * .8);
    g.lineTo(x1 + 160, hz + 4); g.lineTo(x0, hz + 4); g.closePath(); g.fill(); if (o.hill_line !== false) { g.strokeStyle = shade(col(hc), -.45); g.lineWidth = 3; g.stroke(); } }
  g.fillStyle = soil; g.beginPath(); g.moveTo(x0, hz); for (let x = x0; x <= x1 + 120; x += 120) g.lineTo(x, hz + (rnd(x * .013) - .5) * 9); g.lineTo(x1 + 120, G + 2400); g.lineTo(x0, G + 2400); g.closePath(); g.fill();
  if (o.line !== false) { g.strokeStyle = night ? "#141414" : shade(soil, -.55); g.lineWidth = night ? 5 : 4; g.lineJoin = "round"; g.beginPath(); g.moveTo(x0, hz); for (let x = x0; x <= x1 + 120; x += 120) g.lineTo(x, hz + (rnd(x * .013) - .5) * 9); g.stroke(); }
  for (const [k2, def] of [["river", { color: "#6f93b8", w: 520, top_w: 30, x: 140, top_x: 900, bend: -260 }], ["road", { color: "#a3794b", w: 1500, top_w: 60, x: 900, top_x: 640, bend: 180 }]]) {
    const R0 = o[k2]; if (!R0) continue; const r = { ...def, ...(typeof R0 === "object" ? R0 : {}) }, yb = G + 340, c = col(r.color);   // a band from the bottom of the frame to the horizon
    const mid = (k, sg) => [lerp(r.x, r.top_x, k) + r.bend * Math.sin(k * Math.PI) + sg * lerp(r.w, r.top_w, k) / 2, lerp(yb, hz + 2, k)];
    g.beginPath(); for (let i = 0; i <= 20; i++) g.lineTo(...mid(i / 20, -1)); for (let i = 20; i >= 0; i--) g.lineTo(...mid(i / 20, 1)); g.closePath();
    g.fillStyle = c; g.fill(); g.strokeStyle = shade(c, -.5); g.lineWidth = 4; g.lineJoin = "round"; g.stroke();
    g.save(); g.clip(); g.strokeStyle = k2 === "river" ? "rgba(235,242,248,.55)" : shade(c, -.22); g.lineWidth = k2 === "river" ? 5 : 7; g.lineCap = "round";
    for (const sg of k2 === "river" ? [-.4, .1, .45] : [-.35, .35]) { g.beginPath(); for (let i = 0; i <= 20; i++) { const a2 = mid(i / 20, -1), b2 = mid(i / 20, 1), q = VXs(a2, b2, .5 + sg / 2);
      if (k2 === "river" && i % 4 > 1) g.moveTo(...q); else g.lineTo(...q); } g.stroke(); } g.restore(); }
  for (const [tx, s, kind] of o.trees || []) { const ty = hz + 12; g.lineWidth = 3.5; g.strokeStyle = "#1c1c1c";
    g.fillStyle = "#6b4a2b"; g.beginPath(); g.rect(tx - s * .05, ty - s * .32, s * .1, s * .32); g.fill(); g.stroke();
    g.fillStyle = kind === "round" ? "#5c9a3c" : "#3f6b3a"; g.beginPath();
    if (kind === "round") g.arc(tx, ty - s * .55, s * .3, 0, TAU); else { g.moveTo(tx, ty - s); g.lineTo(tx + s * .26, ty - s * .28); g.lineTo(tx - s * .26, ty - s * .28); g.closePath(); }
    g.fill(); g.stroke(); }
  if (o.tufts) { g.strokeStyle = shade(soil, -.4); g.lineWidth = 3; g.beginPath(); for (let i = 0; i < o.tufts; i++) { const tx = x0 + rnd(i * 5.3) * (x1 - x0), ty = hz + 40 + rnd(i * 2.9) * (G + 300 - hz); for (const a of [-.4, 0, .4]) { g.moveTo(tx, ty); g.lineTo(tx + Math.sin(a) * 16, ty - 20); } } g.stroke(); }
};
// ======================================================================== painted village (the "chronicle" look: a muted painted backdrop - hazy hills,
// log houses with a dark brown outline, round trees, rail fences, a dirt square). o: {houses: n (5), church: x | false, fences: true, dirt: "#a28d6a"}
PSETS.village = (G, b, o) => {
  const [x0, x1] = wX(o), OL = "#3a2d22";
  skyP("#a4c7cc", "#dbe6d8", G - 1700, G - 500, x0, x1);
  par(.15, () => { cloudP(-250, G - 1250, 110, "#ffffff", "#e3ebef"); cloudP(1300, G - 1330, 90, "#ffffff", "#e3ebef"); });
  par(.25, () => ridgeP([x0, -300, 200, 700, 1200, 1700, x1], [G - 640, G - 720, G - 680, G - 760, G - 700, G - 740, G - 660], G - 420, "#9fb39a", false));
  par(.45, () => { for (let i = 0; i < 14; i++) { const tx = x0 + 300 + i * (x1 - x0 - 600) / 13, s = 90 + rnd(i) * 60; g.beginPath(); g.arc(tx, G - 540 - s * .4, s, 0, TAU); pf("#7d9567", G - 700, G - 440, "#4e5e40"); } });
  g.fillStyle = "#8ea06f"; g.fillRect(x0, G - 520, x1 - x0, 2400);
  const house = (hx, base, s) => { const w = 360 * s, h = 210 * s;
    rp(hx - w / 2, base - h, w, h, "#7a5f47", OL, 0, .05, -.15);
    g.strokeStyle = "rgba(58,45,34,.55)"; g.lineWidth = 2.5; g.beginPath(); for (let y = base - h + 22 * s; y < base; y += 24 * s) { g.moveTo(hx - w / 2, y); g.lineTo(hx + w / 2, y); } g.stroke();
    polyP([[hx - w * .6, base - h + 4], [hx, base - h - 150 * s], [hx + w * .6, base - h + 4]], "#5a4a40", OL, .08, -.12);
    rp(hx + w * .22, base - h - 150 * s, 34 * s, 90 * s, "#6c5a4c", OL);
    for (const wx of [-.32, .2]) rp(hx + wx * w, base - h * .62, 46 * s, 46 * s, "#33302c", OL);
    rp(hx - 30 * s, base - h * .7, 60 * s, h * .7, "#5b4433", OL); };
  const n = o.houses ?? 5;
  for (let i = 0; i < n; i++) { const s = .75 + rnd(i * 3) * .25, hx = -560 + i * (2200 / Math.max(1, n - 1)); house(hx, G - 470 + i % 2 * 30, s); }
  if (o.church !== false) { const cx = o.church ?? 540, base = G - 430; rp(cx - 200, base - 300, 400, 300, "#5d4a3c", OL, 0, .04, -.14);
    polyP([[cx - 250, base - 296], [cx, base - 520], [cx + 250, base - 296]], "#433832", OL); g.strokeStyle = OL; g.lineWidth = 9; g.beginPath(); g.moveTo(cx, base - 520); g.lineTo(cx, base - 600); g.moveTo(cx - 28, base - 572); g.lineTo(cx + 28, base - 572); g.stroke();
    rp(cx - 45, base - 140, 90, 140, "#3f3028", OL); }
  g.beginPath(); g.moveTo(x0, G - 380); for (let x = x0; x <= x1; x += 160) g.lineTo(x, G - 380 + Math.sin(x * .004) * 30); g.lineTo(x1, G + 2400); g.lineTo(x0, G + 2400); g.closePath(); pf(o.dirt || "#a28d6a", G - 400, G + 400, false, .04, -.1);
  if (o.fences !== false) { g.strokeStyle = OL; g.lineWidth = 4; for (const [fx0, fx1, fy] of [[x0, -260, G - 300], [1340, x1, G - 300]]) { g.fillStyle = "#8b6e52";
    for (let x = fx0; x <= fx1; x += 120) { g.beginPath(); g.rect(x - 9, fy - 110, 18, 120); g.fill(); g.stroke(); }
    for (const dy of [-85, -45]) { g.beginPath(); g.rect(fx0, fy + dy, fx1 - fx0, 14); g.fill(); g.stroke(); } } }
};
PSETS.classroom = (G, b, o) => PSETS.shoji_room(G, b, { ...o, wall: "fusuma" });
PSETS.temple_niche = (G, b, o) => PSETS.egypt_court(G, b, { ...o, niche: true, mat: false });
function jarAt(x, y, s) { g.beginPath(); g.moveTo(x - s * .18, y - s * .6); g.quadraticCurveTo(x - s * .45, y - s * .35, x - s * .3, y); g.lineTo(x + s * .3, y); g.quadraticCurveTo(x + s * .45, y - s * .35, x + s * .18, y - s * .6); g.closePath(); pf("clay", y - s * .6, y, "#5e3424");
  rp(x - s * .2, y - s * .7, s * .4, s * .12, "clay", "#5e3424"); g.strokeStyle = "#e0b48a"; g.lineWidth = Math.max(2, s * .02); g.beginPath(); g.moveTo(x - s * .32, y - s * .32); g.lineTo(x + s * .32, y - s * .32); g.stroke(); }
const TINT = { dusk: "rgba(238,148,108,.5)", night: "rgba(60,74,128,.72)", warm: "rgba(255,226,170,.28)", interior: "rgba(244,228,206,.22)", storm: "rgba(120,110,150,.35)" };
function timeTint(time) {
  const c = TINT[time]; if (!c) return;
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.globalCompositeOperation = "multiply"; g.fillStyle = c; g.fillRect(0, 0, CW, CH); g.restore();
}

// ======================================================================== VECTOR "what if" sets (library look 5, 2026-10-23): flat vector
// places with NO outlines, soft vertical gradients, warm window light and depth (far layers paler). o.time: "day" | "dusk" | "night".
const vR = (x, y, w, h2, c, top = .06, bot = -.08, r = 0) => rp(x, y, w, h2, c, false, r, top, bot);
const vP = (P0, c, top = .05, bot = -.08) => polyP(P0, c, false, top, bot);
function vTree(x, y, s, c = "#5f9a4c") {               // round vector tree: trunk + 3 overlapping blobs, lit top-left
  vR(x - s * .05, y - s * .45, s * .1, s * .45, "#6d4d3a");
  for (const [dx, dy, r2, k] of [[-.22, -.62, .3, -.06], [.2, -.6, .32, -.1], [0, -.85, .36, .04]]) { g.beginPath(); g.arc(x + dx * s, y + dy * s, r2 * s, 0, TAU); g.fillStyle = vgr(shade(c, k), y + (dy - r2) * s, y + (dy + r2) * s, .1, -.12); g.fill(); }
}
function vWindowSky(x, y, w, h2, time) {               // a window opening on a sky gradient (+ moon / stars at night)
  const sk = time === "night" ? ["#151c46", "#2c2f6a"] : time === "dusk" ? ["#7a6fb0", "#f4b27a"] : ["#8fc3e8", "#f3e2c0"];
  const gr = g.createLinearGradient(0, y, 0, y + h2); gr.addColorStop(0, sk[0]); gr.addColorStop(1, sk[1]); g.fillStyle = gr; g.fillRect(x, y, w, h2);
  if (time === "night") { g.fillStyle = "#f3f0d8"; for (let i = 0; i < 14; i++) { g.beginPath(); g.arc(x + rnd(i * 3.7 + x) * w, y + rnd(i * 5.1 + y) * h2 * .7, 2 + rnd(i) * 2.5, 0, TAU); g.fill(); }
    g.beginPath(); g.arc(x + w * .72, y + h2 * .25, Math.min(w, h2) * .09, 0, TAU); g.fill(); }
}
function vFrame(x, y, w, h2, c = "#efe4d4", bars = 1) { g.strokeStyle = c; g.lineWidth = 14; g.strokeRect(x, y, w, h2); g.lineWidth = 9; g.beginPath();
  for (let i = 1; i <= bars; i++) { g.moveTo(x + w * i / (bars + 1), y); g.lineTo(x + w * i / (bars + 1), y + h2); } g.moveTo(x, y + h2 * .5); g.lineTo(x + w, y + h2 * .5); g.stroke(); }
function vLight(x, y, w, h2, a = .18, c = "255,214,150") {   // a soft light shaft falling from a window
  g.save(); g.globalCompositeOperation = "lighter"; const gr = g.createLinearGradient(x, y, x + w * .4, y + h2); gr.addColorStop(0, "rgba(" + c + "," + a + ")"); gr.addColorStop(1, "rgba(" + c + ",0)");
  g.fillStyle = gr; g.beginPath(); g.moveTo(x, y); g.lineTo(x + w, y); g.lineTo(x + w * 1.5, y + h2); g.lineTo(x + w * .3, y + h2); g.closePath(); g.fill(); g.restore(); }
function vDesk(x, y, w = 330, c = "#8a6248") { vR(x - w / 2, y - 210, w, 26, c, .12, -.05, 6); g.fillStyle = shade(c, -.45); g.fillRect(x - w / 2 + 18, y - 186, 14, 186); g.fillRect(x + w / 2 - 32, y - 186, 14, 186); }
function vChair(x, y, c = "#5d4a3c") { g.fillStyle = shade(c, -.2); g.fillRect(x - 60, y - 150, 120, 18); g.fillRect(x - 56, y - 150, 10, 150); g.fillRect(x + 46, y - 150, 10, 150); g.fillRect(x + 44, y - 300, 12, 160); vR(x + 30, y - 300, 30, 110, c); }

PSETS.vec_classroom = (G, b, o) => {                  // purple-grey classroom: tall sunset windows with a tree outside, a chalkboard, desks
  const [x0, x1] = wX(o), t = o.time || "dusk", top = G - 1500;
  vR(x0, top, x1 - x0, G - top, "#6f5c78", .05, -.12); vR(x0, G - 380, x1 - x0, 380, "#5a4863", .02, -.08);
  g.fillStyle = "#4b3c53"; g.fillRect(x0, G - 392, x1 - x0, 14);
  for (const wx of [-560, -120, 1260]) { vWindowSky(wx, G - 1240, 340, 640, t); par(.6, () => vTree(wx + 230, G - 560, 420, "#5c9548")); vFrame(wx, G - 1240, 340, 640); vLight(wx, G - 600, 340, 600, .14); }
  vR(330, G - 1150, 760, 430, "#7a5a3f", .04, -.1, 10); vR(352, G - 1128, 716, 386, "#2f5a46", .04, -.1, 4);
  g.strokeStyle = "rgba(240,240,225,.75)"; g.lineWidth = 5; g.lineCap = "round";
  for (let i = 0; i < 4; i++) { const yy = G - 1080 + i * 80; g.beginPath(); g.moveTo(390, yy); for (let x = 390; x < 390 + 260 + rnd(i) * 260; x += 26) g.lineTo(x, yy + Math.sin(x * .09 + i) * 9); g.stroke(); }
  g.beginPath(); g.arc(1000, G - 1300, 46, 0, TAU); g.fillStyle = "#f2ece2"; g.fill(); g.strokeStyle = "#3a3040"; g.lineWidth = 6; g.stroke(); g.beginPath(); g.moveTo(1000, G - 1300); g.lineTo(1000, G - 1332); g.moveTo(1000, G - 1300); g.lineTo(1022, G - 1290); g.stroke();
  vR(x0, G, x1 - x0, 900, "#6a4d47", .04, -.12);
  if (o.desks !== false) for (const dx of o.desks || [-420, 1500]) { vDesk(dx, G); vChair(dx - 120, G); }
};
PSETS.vec_city = (G, b, o) => {                       // a city street in perspective at dusk: far towers with lit windows, shops + awnings, trees, a road
  const [x0, x1] = wX(o), t = o.time || "dusk", hz = G - 360, vx = o.vp ?? 540;
  const sk = t === "night" ? ["#141a40", "#3a3570"] : t === "day" ? ["#86bde6", "#f2e4c4"] : ["#5d4f94", "#f3a06e"];
  const gr = g.createLinearGradient(0, G - 1700, 0, hz); gr.addColorStop(0, sk[0]); gr.addColorStop(1, sk[1]); g.fillStyle = gr; g.fillRect(x0, G - 1900, x1 - x0, hz - G + 1900);
  par(.35, () => { for (let i = 0; i < 26; i++) { const bx = x0 + i * (x1 - x0) / 26, bw = 120 + rnd(i) * 90, bh = 380 + rnd(i * 3) * 620, c = t === "day" ? "#9ba7bf" : "#6c5d8f";
    vR(bx, hz - bh, bw, bh + 4, c, .04, -.06); g.fillStyle = t === "day" ? "rgba(255,255,255,.35)" : "rgba(255,214,140,.85)";
    for (let wy = hz - bh + 30; wy < hz - 30; wy += 46) for (let wx2 = bx + 18; wx2 < bx + bw - 22; wx2 += 34) if (rnd(wx2 * .7 + wy) > .45) g.fillRect(wx2, wy, 14, 20); } });
  vP([[x0, G + 600], [x1, G + 600], [vx + 70, hz], [vx - 70, hz]], "#4a4a58", .02, -.06);
  g.fillStyle = "#e9c25a"; for (let k = 0; k < 9; k++) { const u = k / 9, u2 = (k + .45) / 9, y1 = lerp(hz, G + 600, u * u), y2 = lerp(hz, G + 600, u2 * u2); g.beginPath();
    g.moveTo(vx - lerp(3, 16, u * u), y1); g.lineTo(vx + lerp(3, 16, u * u), y1); g.lineTo(vx + lerp(3, 16, u2 * u2), y2); g.lineTo(vx - lerp(3, 16, u2 * u2), y2); g.fill(); }
  for (const sd of [-1, 1]) {                         // sidewalks + facades on both sides
    vP([[vx + sd * 70, hz], [vx + sd * 150, hz], [vx + sd * 2200, G + 600], [vx + sd * 1500, G + 600]], "#8b7f86", .05, -.06);
    for (let k = 0; k < 6; k++) { const u = k / 6, u2 = (k + 1) / 6, xa = vx + sd * lerp(150, 2300, u * u), xb = vx + sd * lerp(150, 2300, u2 * u2),
      ya = lerp(hz, G + 600, u * u), yb = lerp(hz, G + 600, u2 * u2), ha = lerp(220, 2200, u * u), hb = lerp(220, 2200, u2 * u2), c = ["#a36b5c", "#7d6a86", "#c08a62", "#8b5e66"][k % 4];
      vP([[xa, ya], [xb, yb], [xb, yb - hb], [xa, ya - ha]], c, .06, -.1);
      const aw = ["#c9463d", "#3f8f6b", "#e0913c", "#3c6fa8"][k % 4]; vP([[xa, ya - ha * .32], [xb, yb - hb * .32], [xb + sd * hb * .05, yb - hb * .24], [xa + sd * ha * .05, ya - ha * .24]], aw, .1, -.05);
      g.fillStyle = t === "day" ? "rgba(210,230,245,.6)" : "rgba(255,210,140,.55)"; g.beginPath(); g.moveTo(lerp(xa, xb, .2), lerp(ya - ha * .6, yb - hb * .6, .2)); g.lineTo(lerp(xa, xb, .7), lerp(ya - ha * .6, yb - hb * .6, .7));
      g.lineTo(lerp(xa, xb, .7), lerp(ya - ha * .42, yb - hb * .42, .7)); g.lineTo(lerp(xa, xb, .2), lerp(ya - ha * .42, yb - hb * .42, .2)); g.fill(); }
    for (let k = 1; k < 5; k++) { const u = k / 5, xx = vx + sd * lerp(170, 1700, u * u), yy = lerp(hz, G + 600, u * u); vTree(xx, yy, lerp(60, 620, u * u), "#5f9a4c"); }
  }
  if (t !== "day") return () => glowAt(vx, hz - 40, 700, "255,170,110", .22);
};
PSETS.vec_campus = (G, b, o) => {                     // a red-brick campus building with a clock tower, lawn, trees and a path
  const [x0, x1] = wX(o), t = o.time || "day", hz = G - 300;
  const gr = g.createLinearGradient(0, G - 1800, 0, hz); gr.addColorStop(0, t === "dusk" ? "#7d6fb2" : "#9fc6e8"); gr.addColorStop(1, t === "dusk" ? "#f2b07c" : "#f1e7d1"); g.fillStyle = gr; g.fillRect(x0, G - 2000, x1 - x0, hz - G + 2000);
  par(.5, () => { vR(-500, hz - 640, 2000, 640, "#b45c46", .06, -.12); g.fillStyle = "#efe6d6"; g.fillRect(-500, hz - 660, 2000, 26);
    for (let i = 0; i < 12; i++) { vR(-440 + i * 165, hz - 560, 70, 120, "#f3e2b8", .1, -.1, 30); vR(-440 + i * 165, hz - 360, 70, 120, "#f3e2b8", .1, -.1, 4); }
    vR(400, hz - 1100, 280, 480, "#a8513e", .06, -.12); vP([[380, hz - 1100], [700, hz - 1100], [540, hz - 1300]], "#5a4a58");
    g.beginPath(); g.arc(540, hz - 960, 80, 0, TAU); g.fillStyle = "#f4ede0"; g.fill(); g.strokeStyle = "#3a2e33"; g.lineWidth = 7; g.stroke(); g.beginPath(); g.moveTo(540, hz - 960); g.lineTo(540, hz - 1015); g.moveTo(540, hz - 960); g.lineTo(580, hz - 945); g.stroke(); });
  vR(x0, hz, x1 - x0, G - hz + 900, "#7fae5a", .06, -.1); vP([[300, G + 600], [780, G + 600], [600, hz], [480, hz]], "#d8c4a0", .05, -.05);
  for (const tx of [-420, -80, 1160, 1480]) vTree(tx, hz + 40, 420);
};
PSETS.vec_park = (G, b, o) => {                       // a soft park: pale house silhouettes, round trees, a path, a bench, flowers
  const [x0, x1] = wX(o), hz = G - 380;
  const gr = g.createLinearGradient(0, G - 1800, 0, hz); gr.addColorStop(0, "#d9dde0"); gr.addColorStop(1, "#efe6d2"); g.fillStyle = gr; g.fillRect(x0, G - 2000, x1 - x0, hz - G + 2000);
  par(.4, () => { for (let i = 0; i < 18; i++) { const hx = x0 + i * 260 + rnd(i) * 60, hw = 220, hh = 260 + rnd(i * 2) * 140; vP([[hx, hz], [hx + hw, hz], [hx + hw, hz - hh], [hx + hw / 2, hz - hh - 110], [hx, hz - hh]], "#d6cfc6", .03, -.04); } });
  vR(x0, hz, x1 - x0, G - hz + 900, "#8db764", .06, -.1); vR(x0, G - 90, x1 - x0, 110, "#c9b08a", .06, -.06, 0);
  for (const tx of [-500, -150, 260, 900, 1300, 1620]) vTree(tx, hz + 30, 380 + rnd(tx) * 160, "#69a44e");
  vR(680, G - 230, 300, 26, "#7b5a3e", .1, -.05, 6); vR(680, G - 300, 300, 22, "#7b5a3e", .1, -.05, 6); g.fillStyle = "#4b3a2c"; g.fillRect(700, G - 210, 12, 120); g.fillRect(950, G - 210, 12, 120);
  for (let i = 0; i < 60; i++) { g.fillStyle = ["#f2d04a", "#e8708a", "#ffffff", "#e85a4a"][i % 4]; g.beginPath(); g.arc(x0 + rnd(i * 9.1) * (x1 - x0), G + 40 + rnd(i * 4.3) * 60, 8, 0, TAU); g.fill(); }
};

// ---- round 2 of the vector sets: clutter, screens, spotlights (the reference rooms are dense)
function vSpot(x, y, w, h2, a = .16, c = "255,236,200") {   // a cone of light from the ceiling
  g.save(); g.globalCompositeOperation = "lighter"; const gr = g.createLinearGradient(0, y, 0, y + h2); gr.addColorStop(0, "rgba(" + c + "," + a + ")"); gr.addColorStop(1, "rgba(" + c + ",0)");
  g.fillStyle = gr; g.beginPath(); g.moveTo(x - w * .12, y); g.lineTo(x + w * .12, y); g.lineTo(x + w / 2, y + h2); g.lineTo(x - w / 2, y + h2); g.closePath(); g.fill(); g.restore(); }
function vScreen(x, y, w, h2, kind, frame = "#d9b25a") {   // a glowing wall screen: ecg | dna | cell | chart
  vR(x, y, w, h2, "#0e1a2c", 0, 0, 6); g.strokeStyle = frame; g.lineWidth = 4; g.strokeRect(x, y, w, h2); g.lineCap = "round";
  const cx = x + w / 2, cy = y + h2 / 2;
  if (kind === "ecg") { g.strokeStyle = "#47e08a"; g.lineWidth = 5; g.beginPath(); g.moveTo(x + 14, cy); for (const [dx, dy] of [[.3, 0], [.36, -.3], [.42, .25], [.48, 0], [.95, 0]]) g.lineTo(x + w * dx, cy + h2 * dy); g.stroke(); }
  else if (kind === "dna") { for (let i = 0; i < 26; i++) { const xx = x + 20 + i * (w - 40) / 25, a = i * .5; g.fillStyle = "#e05a9a"; g.beginPath(); g.arc(xx, cy + Math.sin(a) * h2 * .3, 6, 0, TAU); g.fill();
    g.fillStyle = "#5ac8e0"; g.beginPath(); g.arc(xx, cy - Math.sin(a) * h2 * .3, 6, 0, TAU); g.fill(); if (i % 2) { g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = 2; g.beginPath(); g.moveTo(xx, cy + Math.sin(a) * h2 * .3); g.lineTo(xx, cy - Math.sin(a) * h2 * .3); g.stroke(); } } }
  else if (kind === "cell") { g.strokeStyle = "#5ac8e0"; g.lineWidth = 4; g.beginPath(); g.arc(cx - w * .12, cy, h2 * .32, 0, TAU); g.stroke(); g.fillStyle = "#e0a85a"; g.beginPath(); g.arc(cx - w * .16, cy - 8, h2 * .1, 0, TAU); g.fill();
    g.fillStyle = "#5ac8e0"; for (let i = 0; i < 4; i++) g.fillRect(cx + w * .18 + i * 18, cy + h2 * .25 - (i + 1) * 12, 12, (i + 1) * 12); }
  else { g.strokeStyle = "#5ac8e0"; g.lineWidth = 5; g.beginPath(); g.moveTo(x + 20, y + h2 - 20); g.quadraticCurveTo(cx, y + h2 - 30, x + w - 20, y + 24); g.stroke(); }
  glowAt(cx, cy, Math.max(w, h2) * .9, "90,180,255", .16);
}
function vClutter(x, G, n = 6) {                         // boxes, old monitors, books, a mug on the floor / desk line
  for (let i = 0; i < n; i++) { const bx = x + i * 120 + rnd(i * 7 + x) * 40, k = Math.floor(rnd(i * 3 + x) * 3);
    if (k === 0) vR(bx, G - 90, 110, 90, "#8a6a4a", .1, -.1, 4);
    else if (k === 1) { vR(bx, G - 120, 110, 100, "#c9c3b8", .1, -.12, 8); vR(bx + 14, G - 108, 82, 64, "#1f2a38", .1, -.05, 4); g.fillStyle = "#8a8579"; g.fillRect(bx + 30, G - 20, 50, 20); }
    else for (let j = 0; j < 4; j++) vR(bx, G - 22 * (j + 1), 100 - j * 8, 20, ["#c75a4a", "#e1b04a", "#4a86c7", "#6aa865"][j], .1, -.1, 3); }
}
PSETS.vec_room_night = (G, b, o) => {                 // a dark blue-violet bedroom lab at night: window + moon, a formula whiteboard, a calendar, glowing monitors, clutter
  const [x0, x1] = wX(o), top = G - 1500;
  vR(x0, top, x1 - x0, G - top, "#2c2a4c", .04, -.1); vR(x0, G - 260, x1 - x0, 260, "#25233f", .02, -.06);
  vWindowSky(-560, G - 1250, 420, 520, "night"); vFrame(-560, G - 1250, 420, 520, "#3d3a62");
  vR(-60, G - 1060, 520, 330, "#e9e6dc", .04, -.08, 6); g.strokeStyle = "#3a4a7a"; g.lineWidth = 4; g.lineCap = "round";
  for (let i = 0; i < 5; i++) { g.beginPath(); const yy = G - 1020 + i * 52; g.moveTo(-30, yy); for (let x = -30; x < 140 + rnd(i) * 90; x += 18) g.lineTo(x, yy + Math.sin(x * .12 + i) * 6); g.stroke(); }
  g.strokeStyle = "#c0473a"; g.beginPath(); g.ellipse(310, G - 900, 70, 34, 0, 0, TAU); g.moveTo(450, G - 900); g.ellipse(380, G - 900, 70, 34, 0, 0, TAU); g.stroke();
  vR(490, G - 1060, 130, 150, "#f2efe6", .04, -.08, 6); vR(490, G - 1060, 130, 40, "#c9463d", .05, -.05, 6); g.fillStyle = "#2a2838"; g.font = "bold 70px Inter, Arial"; g.textAlign = "center"; g.fillText(String(o.day || 17), 555, G - 935);
  vR(-860, G - 330, 640, 200, "#4a3f6c", .1, -.08, 30); vR(-860, G - 360, 160, 120, "#ded8ee", .08, -.08, 20);
  vR(560, G - 860, 640, 22, "#4c3f5e"); for (let i = 0; i < 14; i++) vR(580 + i * 42, G - 960, 32, 100 - rnd(i) * 30, ["#c75a4a", "#e1b04a", "#4a86c7", "#6aa865"][i % 4], .1, -.1);
  vDesk(780, G, 680, "#4c3f5e");
  for (const [mx, w2] of [[560, 220], [820, 260]]) { const my = G - 420; g.fillStyle = "#141a2a"; g.fillRect(mx + w2 / 2 - 8, my + 150, 16, 60); vR(mx, my, w2, 150, "#141a2a", 0, 0, 8); vR(mx + 10, my + 10, w2 - 20, 130, "#2a6f9a", .2, -.1, 4);
    g.strokeStyle = "rgba(160,240,255,.8)"; g.lineWidth = 4; g.beginPath(); for (let x = mx + 20; x < mx + w2 - 20; x += 12) g.lineTo(x, my + 70 - Math.sin(x * .07) * 20 * rnd(mx)); g.stroke(); }
  vR(1110, G - 330, 150, 110, "#bdb8ad", .08, -.1, 8); vR(1122, G - 318, 90, 80, "#1c2433", .1, -.05, 4);
  vR(1280, G - 280, 150, 60, "#d9d3c6", .06, -.08, 6); g.fillStyle = "#e1b04a"; g.beginPath(); g.moveTo(1300, G - 280); g.lineTo(1330, G - 380); g.lineTo(1360, G - 280); g.fill();
  vClutter(1460, G, 4); vClutter(-200, G, 3);
  vR(x0, G, x1 - x0, 900, "#231f36", .02, -.1); g.fillStyle = "rgba(120,100,170,.25)"; g.beginPath(); g.ellipse(300, G + 120, 700, 90, 0, 0, TAU); g.fill();
  return () => { glowAt(700, G - 350, 560, "90,190,255", .3); glowAt(-350, G - 1000, 420, "150,160,255", .18); glowAt(1330, G - 330, 300, "255,200,110", .35); };
};
PSETS.vec_hospital = (G, b, o) => {                   // pale blue hospital room: window with blinds + a plant, ceiling light rail, monitor, IV stand, a soft bed, a cabinet
  const [x0, x1] = wX(o), top = G - 1500;
  vR(x0, top, x1 - x0, G - top, "#c6d5e2", .06, -.08); vR(x0, G - 300, x1 - x0, 300, "#b0c2d1", .02, -.05);
  vR(x0, G - 1420, x1 - x0, 40, "#eef3f7", .05, -.05); vSpot(500, G - 1380, 1400, 1400, .14);
  vWindowSky(-640, G - 1220, 420, 520, "day"); g.fillStyle = "rgba(240,246,250,.85)"; for (let i = 0; i < 9; i++) g.fillRect(-640, G - 1220 + i * 58, 420, 30); vFrame(-640, G - 1220, 420, 520, "#eef3f7", 0);
  vR(-600, G - 760, 120, 90, "#d9785f", .1, -.1, 10); for (const [dx, c] of [[-20, "#6aa865"], [20, "#5c9548"], [0, "#e8708a"]]) { g.fillStyle = c; g.beginPath(); g.arc(-540 + dx, G - 800, 34, 0, TAU); g.fill(); }
  vR(-640, G - 520, 260, 520, "#eef3f7", .06, -.1, 10); for (const yy of [G - 400, G - 220]) { g.fillStyle = "#b9c7d3"; g.fillRect(-610, yy, 200, 6); }
  vR(560, G - 1120, 300, 190, "#26343f", .05, -.05, 12); g.strokeStyle = "#5fe07a"; g.lineWidth = 5; g.beginPath(); g.moveTo(580, G - 1020);
  for (const [dx, dy] of [[60, 0], [80, -50], [95, 40], [110, 0], [280, 0]]) g.lineTo(580 + dx, G - 1020 + dy); g.stroke(); g.fillStyle = "#5fe07a"; g.font = "bold 40px Inter, Arial"; g.textAlign = "left"; g.fillText("72", 790, G - 1080);
  vR(980, G - 1210, 110, 110, "#f2efe6", .04, -.06, 6); vR(980, G - 1210, 110, 30, "#c9463d", .05, -.05, 6);
  g.strokeStyle = "#8e9ba6"; g.lineWidth = 10; g.beginPath(); g.moveTo(1150, G); g.lineTo(1150, G - 1000); g.stroke(); vR(1110, G - 1000, 80, 120, "#e8f1f6", .05, -.05, 20);
  g.strokeStyle = "rgba(160,180,195,.8)"; g.lineWidth = 3; g.beginPath(); g.moveTo(1150, G - 880); g.quadraticCurveTo(1000, G - 600, 900, G - 470); g.stroke();
  vR(60, G - 440, 980, 140, "#f4f7fa", .08, -.08, 40); vR(60, G - 470, 240, 80, "#ffffff", .06, -.06, 36); vR(260, G - 450, 780, 70, "#bcd3ea", .1, -.06, 30);
  vR(40, G - 600, 34, 600, "#c4cfd8", .1, -.1, 12); vR(1030, G - 480, 30, 480, "#c4cfd8", .1, -.1, 12); vR(80, G - 300, 940, 14, "#9fb0bf");
  for (const wx of [140, 940]) { g.fillStyle = "#3a4450"; g.beginPath(); g.arc(wx, G - 18, 18, 0, TAU); g.fill(); }
  vR(x0, G, x1 - x0, 900, "#93a5b4", .03, -.08);
};
PSETS.vec_lab = (G, b, o) => {                        // a dark navy science lab: three glowing wall screens, a counter with flasks, a hologram cone, a warm wall lamp
  const [x0, x1] = wX(o), top = G - 1500;
  vR(x0, top, x1 - x0, G - top, "#16213a", .05, -.1); vR(x0, G - 520, x1 - x0, 30, "#22304e");
  for (let i = 0; i < 6; i++) vR(x0 + 300 + i * 600, G - 1180, 360, 18, "#c9d6e8", .2, 0, 6);
  vScreen(-300, G - 1060, 360, 250, "ecg"); vScreen(200, G - 1090, 400, 290, "dna"); vScreen(720, G - 1060, 360, 250, "cell");
  vR(x0, G - 520, x1 - x0, 60, "#2a3a5a", .1, -.06); vR(x0, G - 460, x1 - x0, 460, "#1b2640", .04, -.08);
  for (const [fx, c] of [[-420, "#47e08a"], [-360, "#e05a9a"], [1250, "#e1b04a"], [1300, "#5ac8e0"], [1350, "#e05a9a"]]) { vR(fx, G - 600, 34, 80, c, .15, -.1, 10); }
  g.fillStyle = "#c9d6e8"; g.beginPath(); g.moveTo(-760, G - 520); g.lineTo(-700, G - 680); g.lineTo(-660, G - 520); g.fill();
  vR(440, G - 300, 200, 300, "#22304e", .1, -.1, 8); g.save(); g.globalCompositeOperation = "lighter"; const gr = g.createLinearGradient(0, G - 900, 0, G - 300);
  gr.addColorStop(0, "rgba(90,200,255,0)"); gr.addColorStop(1, "rgba(90,200,255,.45)"); g.fillStyle = gr; g.beginPath(); g.moveTo(400, G - 900); g.lineTo(680, G - 900); g.lineTo(600, G - 300); g.lineTo(480, G - 300); g.closePath(); g.fill(); g.restore();
  g.strokeStyle = "rgba(140,230,255,.9)"; g.lineWidth = 6; g.beginPath(); g.ellipse(540, G - 300, 130, 26, 0, 0, TAU); g.stroke();
  vR(x0, G, x1 - x0, 900, "#121a2c", .02, -.1);
  return () => { glowAt(-1100, G - 1000, 380, "255,200,120", .4); glowAt(540, G - 600, 420, "90,200,255", .25); };
};

// ---- round 3: a stage set + denser rooms + haze (cinematic light)
function vHaze(x0, x1, G, c = "150,160,220", a = .12) {   // a low haze band + dust motes in the light
  g.save(); g.globalCompositeOperation = "lighter"; const gr = g.createLinearGradient(0, G - 700, 0, G); gr.addColorStop(0, "rgba(" + c + ",0)"); gr.addColorStop(1, "rgba(" + c + "," + a + ")");
  g.fillStyle = gr; g.fillRect(x0, G - 700, x1 - x0, 700); g.fillStyle = "rgba(255,255,255,.35)";
  for (let i = 0; i < 40; i++) { g.beginPath(); g.arc(x0 + rnd(i * 5.3) * (x1 - x0), G - 1300 + rnd(i * 8.1) * 1200, 2 + rnd(i) * 2, 0, TAU); g.fill(); } g.restore(); }
PSETS.vec_stage = (G, b, o) => {                      // a dark keynote stage: a giant screen with a banner (o.banner text, o.screen "portal" | "chart"), spotlights, a podium
  const [x0, x1] = wX(o), top = G - 1600;
  vR(x0, top, x1 - x0, G - top, "#14162a", .03, -.1);
  for (const sx of [-700, 1780]) vR(sx - 120, top, 240, G - top, "#1c1f38", .05, -.1);
  vR(-120, G - 1480, 1320, 640, "#0d1a36", .05, -.05, 10); g.strokeStyle = "#2a3a66"; g.lineWidth = 10; g.strokeRect(-120, G - 1480, 1320, 640);
  const sc = o.screen || "portal";
  if (sc === "portal") { for (const px of [180, 900]) { g.strokeStyle = "rgba(110,210,255,.9)"; g.lineWidth = 8; for (let i = 0; i < 3; i++) { g.beginPath(); g.ellipse(px, G - 1120, 190 - i * 50, 50 - i * 12, 0, 0, TAU); g.stroke(); } }
    g.fillStyle = "#0b0c14"; g.beginPath(); g.arc(540, G - 1300, 70, 0, TAU); g.fill(); g.fillRect(490, G - 1230, 100, 230); }
  else { g.strokeStyle = "#5ac8e0"; g.lineWidth = 10; g.beginPath(); g.moveTo(-40, G - 960); g.quadraticCurveTo(540, G - 980, 1120, G - 1420); g.stroke(); }
  vR(-120, G - 930, 1320, 90, "#d2452f", .1, -.05); g.fillStyle = "#ffffff"; g.font = "bold 58px Inter, Arial"; g.textAlign = "center";
  g.fillText(String(o.banner || "BREAKTHROUGH  ·  WORLD FIRST"), 540, G - 865);
  vR(440, G - 330, 200, 330, "#262a44", .1, -.12, 8); vR(430, G - 350, 220, 30, "#3a3f62", .1, -.05, 6);
  vR(x0, G, x1 - x0, 900, "#101222", .02, -.1); vR(x0, G - 40, x1 - x0, 40, "#20243e", .05, -.05);
  return () => { for (const [bx, rot] of [[-500, -22], [1580, 22]]) { g.save(); g.translate(bx, G - 1550); g.rotate(rot * Math.PI / 180); g.globalCompositeOperation = "lighter";
      const gr = g.createLinearGradient(0, 0, 0, 1700); gr.addColorStop(0, "rgba(255,240,210,.22)"); gr.addColorStop(1, "rgba(255,240,210,0)"); g.fillStyle = gr;
      g.beginPath(); g.moveTo(-40, 0); g.lineTo(40, 0); g.lineTo(380, 1700); g.lineTo(-380, 1700); g.closePath(); g.fill(); g.restore(); }
    glowAt(540, G - 1150, 900, "90,170,255", .22); vHaze(x0, x1, G, "120,140,220", .1); };
};
{ const base = PSETS.vec_room_night;                  // denser night room: portal platforms on the floor, a tower PC, a microwave, cables, a poster, a desk lamp
  PSETS.vec_room_night = (G, b, o) => { const post = base(G, b, o);
    vR(-120, G - 1260, 140, 200, "#7a3a4a", .1, -.1, 4); g.fillStyle = "#e1b04a"; g.beginPath(); g.arc(-50, G - 1170, 40, 0, TAU); g.fill();
    vR(1120, G - 470, 150, 140, "#d9d3c6", .08, -.1, 10); vR(1135, G - 455, 90, 100, "#1c2433", .05, -.05, 6); g.fillStyle = "#e05a4a"; g.beginPath(); g.arc(1180, G - 400, 18, 0, TAU); g.fill();
    vR(400, G - 520, 110, 320, "#1a1f2e", .08, -.08, 8); for (let i = 0; i < 3; i++) { g.fillStyle = ["#47e08a", "#5ac8e0", "#e05a9a"][i]; g.beginPath(); g.arc(455, G - 470 + i * 40, 9, 0, TAU); g.fill(); }
    g.strokeStyle = "#111520"; g.lineWidth = 9; g.lineCap = "round"; g.beginPath(); g.moveTo(455, G - 200); g.bezierCurveTo(470, G - 60, 700, G + 40, 980, G + 60); g.moveTo(600, G - 210); g.quadraticCurveTo(620, G - 40, 300, G + 80); g.stroke();
    if (o.portals !== false) { const P = PX.portal; for (const px of o.portals || [-430, 1330]) { g.save(); g.translate(px, G - 10); P({ size: 420 }, 0, 0); g.restore(); } }
    return () => { if (post) post(); glowAt(1330, G - 330, 260, "255,200,110", .3); vHaze(-1000, 2200, G, "130,140,230", .09); };
  };
}
{ const base = PSETS.vec_lab;                         // the lab gets haze + a warm practical lamp beam
  PSETS.vec_lab = (G, b, o) => { const post = base(G, b, o); return () => { if (post) post(); vHaze(-1000, 2200, G, "110,170,230", .1); }; };
}

// ======================================================================== Persia pack (2026-11-17): painted Persian / steppe places
// persepolis {ruin, columns}, persian_city {domes, walls, smoke}, mosque_square, palace_hall {throne_x, shelves, lamps}, yurt_camp,
// desert {oasis, mesas}, steppe. All take "time": day | dusk | night | warm (the engine tints them).
function domeP(cx, base, w, c = "#2f8fa0", drum = "#d9c9a3") {
  rp(cx - w * .42, base - w * .35, w * .84, w * .35, drum, "#7a6248", 0, .06, -.12);
  g.beginPath(); g.moveTo(cx - w * .48, base - w * .33); g.bezierCurveTo(cx - w * .52, base - w * 1.0, cx - w * .1, base - w * 1.1, cx, base - w * 1.25);
  g.bezierCurveTo(cx + w * .1, base - w * 1.1, cx + w * .52, base - w * 1.0, cx + w * .48, base - w * .33); g.closePath(); pf(c, base - w * 1.25, base - w * .33, shade(c, -.5), .12, -.18);
  g.save(); g.clip(); g.strokeStyle = "rgba(255,255,255,.25)"; g.lineWidth = Math.max(2, w * .02); g.beginPath();
  for (let k = -3; k <= 3; k++) { g.moveTo(cx + k * w * .14, base - w * .33); g.quadraticCurveTo(cx + k * w * .1, base - w * .9, cx, base - w * 1.25); } g.stroke(); g.restore();
  g.strokeStyle = "#7a6248"; g.lineWidth = 4; g.beginPath(); g.moveTo(cx, base - w * 1.25); g.lineTo(cx, base - w * 1.42); g.stroke();
  g.fillStyle = "#d6a83c"; g.beginPath(); g.arc(cx, base - w * 1.45, w * .04, 0, TAU); g.fill();
}
function minaretP(x, base, hgt, c = "#d9c9a3", tile = "#2f8fa0") {
  const w = hgt * .07; rp(x - w / 2, base - hgt, w, hgt, c, "#7a6248", 0, .06, -.14);
  for (const k of [.3, .55]) rp(x - w / 2, base - hgt * k - 10, w, 20, tile, "#235457");
  rp(x - w * .85, base - hgt * .82, w * 1.7, hgt * .05, c, "#7a6248");
  g.beginPath(); g.moveTo(x - w * .55, base - hgt); g.quadraticCurveTo(x, base - hgt - w * 2.2, x + w * .55, base - hgt); g.closePath(); pf(tile, base - hgt - w * 2, base - hgt, "#235457");
}
function archP(cx, base, w, hgt, c, frame, deep) {     // a pointed (Persian) arch niche: frame + dark inside
  rp(cx - w / 2 - w * .12, base - hgt - w * .12, w * 1.24, hgt + w * .12, frame, shade(frame, -.5), 0, .05, -.1);
  g.beginPath(); g.moveTo(cx - w / 2, base); g.lineTo(cx - w / 2, base - hgt + w * .55); g.quadraticCurveTo(cx - w / 2, base - hgt, cx, base - hgt - w * .08);
  g.quadraticCurveTo(cx + w / 2, base - hgt, cx + w / 2, base - hgt + w * .55); g.lineTo(cx + w / 2, base); g.closePath(); pf(deep || shade(c, -.35), base - hgt, base, shade(frame, -.5), .08, -.15);
}
function tileBand(x0, x1, y, hgt, a = "#2f8fa0", b = "#f1ebd6") {
  g.save(); g.beginPath(); g.rect(x0, y, x1 - x0, hgt); g.clip(); g.fillStyle = a; g.fillRect(x0, y, x1 - x0, hgt);
  g.fillStyle = b; for (let x = x0; x < x1; x += hgt) { g.beginPath(); g.moveTo(x + hgt / 2, y + hgt * .15); g.lineTo(x + hgt * .85, y + hgt / 2); g.lineTo(x + hgt / 2, y + hgt * .85); g.lineTo(x + hgt * .15, y + hgt / 2); g.closePath(); g.fill(); }
  g.restore(); g.strokeStyle = shade(a, -.5); g.lineWidth = 3; g.strokeRect(x0, y, x1 - x0, hgt);
}
function groundP(x0, x1, y0, c1, c2) { const gr = g.createLinearGradient(0, y0, 0, y0 + 1000); gr.addColorStop(0, c1); gr.addColorStop(1, c2); g.fillStyle = gr; g.fillRect(x0, y0, x1 - x0, 2400); }
function skyTime(o, x0, x1, y1 = 1150) {
  const t = o.time || "day";
  if (t === "night") skyP("#141c3a", "#36406a", -900, y1, x0, x1); else if (t === "dusk") skyP("#e7905a", "#f6d7a6", -900, y1, x0, x1); else skyP("#6fa8d0", "#e6eef0", -900, y1, x0, x1);
  if (t === "night") { g.fillStyle = "#f4f1d8"; for (let i = 0; i < 70; i++) { g.beginPath(); g.arc(x0 + rnd(i * 3.3) * (x1 - x0), y1 - 120 - rnd(i * 5.1) * 1300, 2 + rnd(i) * 2.5, 0, TAU); g.fill(); } }
  else if (t !== "dusk") par(.2, () => { cloudP(200, 320, 100); cloudP(1100, 250, 80); cloudP(-300, 420, 90); });
}
Object.assign(PSETS, {
  persepolis(G, b, o) {
    const [x0, x1] = wX(o); skyTime(o, x0, x1, 1120);
    par(.3, () => ridgeP([x0, -200, 200, 520, 860, 1300, x1], [930, 860, 900, 820, 880, 840, 930], 1200, mixC("#a98a6a", "#e6eef0", .35), false));
    groundP(x0, x1, 1150, "#d8bf92", "#b99a6a");
    rp(x0, 1040, x1 - x0, 110, "#cdb58e", "#7a6248", 0, .05, -.15);                       // the terrace + its relief frieze of marching figures
    g.strokeStyle = "#8a7050"; g.lineWidth = 4;
    for (let x = x0 + 30; x < x1; x += 70) { const y = 1130; g.beginPath(); g.arc(x, y - 62, 10, 0, TAU); g.moveTo(x, y - 52); g.lineTo(x, y - 22); g.lineTo(x - 12, y); g.moveTo(x, y - 22); g.lineTo(x + 12, y); g.moveTo(x, y - 45); g.lineTo(x + 26, y - 50); g.moveTo(x + 26, y - 82); g.lineTo(x + 26, y - 6); g.stroke(); }
    const stair = o.stair_x ?? 540;                     // the double stairway
    for (let i = 0; i < 6; i++) rp(stair - 220 + i * 16, 1150 - i * 18 - 18, 440 - i * 32, 18, "#d9c39c", "#7a6248");
    const cols = o.columns || [-420, -180, 60, 1020, 1260, 1500, 1740];
    cols.forEach((cx, i) => { const broken = o.ruin && i % 3 === 1, top = broken ? 640 + rnd(i) * 150 : 470;
      rp(cx - 26, top, 52, 1040 - top, "#e2cfa8", "#7a6248", 0, .08, -.16);
      g.strokeStyle = "rgba(122,98,72,.45)"; g.lineWidth = 3; g.beginPath(); for (const k of [-14, 0, 14]) { g.moveTo(cx + k, top + 10); g.lineTo(cx + k, 1030); } g.stroke();
      rp(cx - 46, 1010, 92, 30, "#d9c39c", "#7a6248");
      if (!broken) { rp(cx - 34, top - 60, 68, 60, "#d9c39c", "#7a6248");                // double-bull capital
        for (const s of [-1, 1]) { g.beginPath(); g.ellipse(cx + s * 62, top - 90, 52, 32, 0, 0, TAU); pf("#cdb58e", top - 122, top - 58, "#7a6248"); g.beginPath(); g.arc(cx + s * 100, top - 98, 14, 0, TAU); pf("#cdb58e", top - 112, top - 84, "#7a6248");
          g.strokeStyle = "#7a6248"; g.lineWidth = 5; g.beginPath(); g.moveTo(cx + s * 92, top - 112); g.quadraticCurveTo(cx + s * 100, top - 140, cx + s * 84, top - 146); g.stroke(); }
        if (!o.ruin && i < cols.length - 1 && cols[i + 1] - cx < 300) rp(cx - 60, top - 140, cols[i + 1] - cx + 120, 26, "#b8956a", "#6b5034"); }
      else { g.beginPath(); g.moveTo(cx - 26, top); g.lineTo(cx - 8, top - 30); g.lineTo(cx + 10, top - 6); g.lineTo(cx + 26, top - 24); g.lineTo(cx + 26, top); g.closePath(); pf("#e2cfa8", top - 30, top, "#7a6248"); }
    });
    if (o.gate !== false) { const gx = o.gate_x ?? 1640; rp(gx - 180, 600, 360, 440, "#d9c39c", "#7a6248", 0, .06, -.15);   // the Gate of All Nations with its winged bulls
      archP(gx, 1040, 170, 330, "#2a2420", "#d9c39c", "#3a2e26");
      for (const s of [-1, 1]) { g.beginPath(); g.moveTo(gx + s * 160, 1030); g.lineTo(gx + s * 160, 820); g.lineTo(gx + s * 110, 760); g.lineTo(gx + s * 100, 1030); g.closePath(); pf("#cdb58e", 760, 1030, "#7a6248");
        g.beginPath(); g.moveTo(gx + s * 110, 840); g.quadraticCurveTo(gx + s * 60, 700, gx + s * 140, 650); g.lineTo(gx + s * 150, 840); g.closePath(); pf("#e2cfa8", 650, 840, "#7a6248"); } }
  },
  persian_city(G, b, o) {
    const [x0, x1] = wX(o); skyTime(o, x0, x1, 1120); const night = o.time === "night";
    par(.25, () => ridgeP([x0, -100, 300, 700, 1100, 1500, x1], [900, 820, 870, 800, 860, 820, 900], 1150, mixC("#8a7a8a", night ? "#36406a" : "#e6eef0", .4), false));
    par(.5, () => { for (const [x, w] of [[-300, 260], [380, 360], [1300, 300]]) domeP(x, 1000, w, o.dome || "#2f8fa0"); minaretP(160, 1010, 560); minaretP(620, 1010, 480); minaretP(1560, 1010, 520);
      for (let i = 0; i < 18; i++) { const x = x0 + 120 + i * 190 + rnd(i) * 60, hh = 120 + rnd(i * 3) * 120; rp(x, 1010 - hh, 150, hh, ["#d9c39c", "#cdb58e", "#e2cfa8"][i % 3], "#7a6248", 0, .05, -.12);
        g.fillStyle = night ? "#ffd27a" : "#5a4636"; for (let k = 0; k < 2; k++) g.fillRect(x + 30 + k * 60, 1010 - hh + 30, 22, 34); } });
    if (o.walls !== false) { rp(x0, 1000, x1 - x0, 150, "#c9a77a", "#6b5034", 0, .05, -.18);                // mud-brick wall + battlements + a gate tower
      g.fillStyle = "#c9a77a"; g.strokeStyle = "#6b5034"; g.lineWidth = 4; for (let x = x0; x < x1; x += 70) { g.beginPath(); g.rect(x, 970, 40, 32); g.fill(); g.stroke(); }
      const gx = o.gate_x ?? 1100; rp(gx - 150, 860, 300, 290, "#bf9c6e", "#6b5034", 0, .05, -.16); archP(gx, 1150, 150, 200, "#2a2420", "#bf9c6e", "#2e241e");
      g.strokeStyle = "rgba(107,80,52,.4)"; g.lineWidth = 2; g.beginPath(); for (let y = 1020; y < 1150; y += 26) { g.moveTo(x0, y); g.lineTo(x1, y); } g.stroke(); }
    groundP(x0, x1, 1150, "#d9c29c", "#b69369");
    if (o.smoke) for (const [x, s] of [[200, 1], [900, 1.3], [1500, .9]]) { g.fillStyle = "rgba(60,52,50,.55)"; for (let k = 0; k < 6; k++) { g.beginPath(); g.arc(x + Math.sin(CURT + k) * 30 + k * 18, 960 - k * 110 * s, 60 + k * 22, 0, TAU); g.fill(); } }
    if (night) return () => { for (const x of [1100 - 120, 1100 + 120]) glowAt(x, 1000, 160); };
  },
  mosque_square(G, b, o) {
    const [x0, x1] = wX(o); skyTime(o, x0, x1, 1100);
    par(.5, () => { domeP(820, 760, 520, "#2f8fa0", "#e2cfa8"); minaretP(380, 1000, 640, "#e2cfa8"); minaretP(1260, 1000, 640, "#e2cfa8"); });
    rp(x0, 760, x1 - x0, 360, "#e2cfa8", "#7a6248", 0, .05, -.14);                         // the two-storey arcade around the square
    for (let x = x0 + 60, i = 0; x < x1; x += 150, i++) { if (Math.abs(x - 540) < 260) continue; archP(x, 1110, 90, 140, "#2a2420", "#e2cfa8", "#3a3a52"); archP(x, 930, 90, 120, "#2a2420", "#e2cfa8", "#3a3a52"); }
    tileBand(x0, x1, 760, 34);
    rp(540 - 260, 520, 520, 600, "#e2cfa8", "#7a6248", 0, .05, -.14);                        // the great portal (iwan)
    tileBand(540 - 260, 540 + 260, 520, 40, "#2f6db5"); tileBand(540 - 260, 540 - 220, 560, 560, "#2f8fa0"); tileBand(540 + 220, 540 + 260, 560, 560, "#2f8fa0");
    archP(540, 1110, 340, 500, "#2a2420", "#d9c39c", "#2f4f7a");
    g.save(); g.strokeStyle = "rgba(241,235,214,.55)"; g.lineWidth = 3; for (let r2 = 30; r2 < 170; r2 += 34) { g.beginPath(); g.arc(540, 700, r2, Math.PI, 0); g.stroke(); } g.restore();
    groundP(x0, x1, 1110, "#e2d3b2", "#c2a982");
    if (o.pool !== false) { g.beginPath(); g.moveTo(-240, 1160); g.lineTo(1320, 1160); g.lineTo(1450, 1345); g.lineTo(-370, 1345); g.closePath(); pf("#5aa0b8", 1160, 1345, "#7a6248");
      g.save(); g.clip(); g.globalAlpha = .35; domeP(820, 1170, 300, "#bfe6ee", "#e9f3f5"); g.restore(); }   // the pool lies behind the figures (feet ~1400-1560), never under them
  },
  palace_hall(G, b, o) {
    const [x0, x1] = wX(o), wall = o.wall || "#e2cfa8";
    rp(x0, -900, x1 - x0, 2100, wall, false, 0, .05, -.1);
    tileBand(x0, x1, 300, 46, o.tile || "#2f6db5");
    for (let x = x0 + 100, i = 0; x < x1; x += 330, i++) {
      archP(x, 1150, 220, 640, "#2a2420", shade(wall, -.06), o.shelves ? "#5a4636" : "#2f4f7a");
      if (o.shelves) { g.fillStyle = "#3b2a1c"; for (let y = 640; y < 1140; y += 95) { g.fillRect(x - 110, y, 220, 10); for (let k = 0; k < 9; k++) { g.fillStyle = ["#7d2e33", "#1f3d88", "#344910", "#c2a25f"][(k + i + y) % 4]; g.fillRect(x - 104 + k * 23, y - 70 + (k % 3) * 6, 18, 70 - (k % 3) * 6); } g.fillStyle = "#3b2a1c"; } }
      else { g.fillStyle = "rgba(255,255,255,.12)"; g.beginPath(); g.moveTo(x - 110, 1150); g.lineTo(x - 110, 650); g.quadraticCurveTo(x, 520, x + 110, 650); g.lineTo(x + 110, 1150); g.fill(); }
      if (o.lamps !== false && i % 2 === 0) { g.strokeStyle = "#5a4636"; g.lineWidth = 3; g.beginPath(); g.moveTo(x + 165, 346); g.lineTo(x + 165, 470); g.stroke(); g.beginPath(); g.ellipse(x + 165, 495, 26, 30, 0, 0, TAU); pf("#d6a83c", 465, 525, "#6b5034"); }
    }
    rp(x0, 1150, x1 - x0, 1300, "#9c7a52", "#5a4636", 0, .02, -.2);
    g.beginPath(); g.moveTo(-260, 1190); g.lineTo(1340, 1190); g.lineTo(1580, 1560); g.lineTo(-500, 1560); g.closePath(); pf(o.carpet || "#9c2f2f", 1190, 1560, "#5a2020");   // the carpet
    g.save(); g.clip(); g.strokeStyle = "#d6a83c"; g.lineWidth = 10; g.beginPath(); g.moveTo(-220, 1215); g.lineTo(1300, 1215); g.lineTo(1520, 1530); g.lineTo(-440, 1530); g.closePath(); g.stroke();
    g.fillStyle = "#1f3d88"; g.beginPath(); g.ellipse(540, 1370, 330, 95, 0, 0, TAU); g.fill(); g.fillStyle = "#d6a83c"; g.beginPath(); g.ellipse(540, 1370, 110, 34, 0, 0, TAU); g.fill(); g.restore();
    if (o.throne_x !== undefined) { g.save(); g.translate(o.throne_x, 1180); PX.throne({ size: 520 }); g.restore(); }
    if ((o.time || "interior") !== "day") return () => { for (let x = x0 + 100, i = 0; x < x1; x += 330, i++) if (o.lamps !== false && i % 2 === 0) glowAt(x + 165, 495, 140); };
  },
  yurt_camp(G, b, o) {
    const [x0, x1] = wX(o); skyTime(o, x0, x1, 1120);
    par(.25, () => { ridgeP([x0, -300, 100, 500, 900, 1400, x1], [820, 700, 780, 660, 760, 690, 820], 1150, "#8a96a8", false);
      ridgeP([-300, -200, -100], [700, 690, 730], 760, "#f4f4f4", false); ridgeP([400, 500, 600], [700, 660, 700], 720, "#f4f4f4", false); });
    groundP(x0, x1, 1080, "#b9b56a", "#8a8a4a");
    par(.6, () => { for (const [x, s] of [[-420, .55], [-120, .7], [1240, .65], [1560, .5], [160, .45]]) { g.save(); g.translate(x, 1130); PX.yurt({ size: 520 * s }); g.restore(); }
      for (const x of [-560, 980]) { g.save(); g.translate(x, 1130); PX.tug({ size: 520 }); g.restore(); } });
  },
  desert(G, b, o) {
    const [x0, x1] = wX(o); skyTime(o, x0, x1, 1120);
    if ((o.time || "day") === "day") { g.fillStyle = "#f6e6a6"; g.beginPath(); g.arc(o.sun_x ?? 1400, 520, 110, 0, TAU); g.fill(); }
    par(.25, () => { if (o.mesas !== false) for (const [x, w, hh] of [[-400, 380, 160], [700, 520, 220], [1500, 300, 130]]) { g.beginPath(); g.moveTo(x - w / 2, 1060); g.lineTo(x - w * .35, 1060 - hh); g.lineTo(x + w * .35, 1060 - hh); g.lineTo(x + w / 2, 1060); g.closePath(); pf("#c98a5a", 1060 - hh, 1060, "#8a5a3a"); } });
    par(.45, () => ridgeP([x0, -200, 300, 800, 1300, x1], [1100, 1040, 1080, 1030, 1075, 1100], 1300, "#e2b97a", false));
    groundP(x0, x1, 1110, "#ecc98e", "#c99a5e");
    g.strokeStyle = "rgba(160,110,60,.3)"; g.lineWidth = 4; g.beginPath(); for (let i = 0; i < 9; i++) { const y = 1180 + i * 70; g.moveTo(x0, y); for (let x = x0; x < x1; x += 200) g.quadraticCurveTo(x + 100, y - 18, x + 200, y); } g.stroke();
    if (o.oasis) { palm(o.oasis_x ?? 1350, 1140, 330); palm((o.oasis_x ?? 1350) + 170, 1150, 260); }
  },
  steppe(G, b, o) {
    const [x0, x1] = wX(o); skyTime(o, x0, x1, 1120);
    par(.25, () => ridgeP([x0, -300, 100, 500, 900, 1400, x1], [900, 820, 870, 800, 850, 810, 900], 1150, "#8a9aa8", false));
    groundP(x0, x1, 1100, "#a9b562", "#7d8a44");
    g.strokeStyle = "rgba(70,80,30,.35)"; g.lineWidth = 3; g.beginPath(); for (let i = 0; i < 60; i++) { const x = x0 + rnd(i * 2.3) * (x1 - x0), y = 1160 + rnd(i * 4.1) * 700; g.moveTo(x, y); g.lineTo(x - 8, y - 22); g.moveTo(x, y); g.lineTo(x + 8, y - 20); } g.stroke();
  },
});

// Persia pack, part 2: throne_room {curtain, braziers}, yurt_inside, library {window, teahouse}, garden {pool}, bazaar, theatre
Object.assign(PSETS, {
  throne_room(G, b, o) {
    const [x0, x1] = wX(o), wall = o.wall || "#7d2e33";
    rp(x0, -900, x1 - x0, 2100, wall, false, 0, .08, -.18);
    for (let x = x0 + 40; x < x1; x += 380) {                                              // tall fluted columns with bull capitals
      rp(x - 34, 300, 68, 860, "#e2cfa8", "#7a6248", 0, .08, -.16);
      g.strokeStyle = "rgba(122,98,72,.45)"; g.lineWidth = 3; g.beginPath(); for (const k of [-16, 0, 16]) { g.moveTo(x + k, 310); g.lineTo(x + k, 1150); } g.stroke();
      rp(x - 70, 250, 140, 56, "#d6a83c", "#6b5034"); rp(x - 52, 1120, 104, 36, "#d9c39c", "#7a6248");
    }
    if (o.curtain !== false) for (const s of [-1, 1]) { const cx = 540 + s * 560;            // heavy drapes at both sides
      g.beginPath(); g.moveTo(cx - 170, 200); g.lineTo(cx + 170, 200); g.quadraticCurveTo(cx + 60 * s, 700, cx + 120, 1160); g.lineTo(cx - 120, 1160); g.quadraticCurveTo(cx - 60 * s, 700, cx - 170, 200); g.closePath();
      pf(o.drape || "#c2a25f", 200, 1160, "#6b5034", .1, -.2); g.strokeStyle = "rgba(107,80,52,.4)"; g.lineWidth = 4; g.beginPath(); for (const k of [-80, 0, 80]) { g.moveTo(cx + k, 210); g.lineTo(cx + k * .7, 1150); } g.stroke(); }
    rp(x0, 180, x1 - x0, 70, "#d6a83c", "#6b5034");
    rp(x0, 1150, x1 - x0, 1300, "#6b4a35", "#3b2a1c", 0, .04, -.2);
    for (let i = 0; i < 3; i++) rp(540 - 420 + i * 40, 1150 + i * 26, 840 - i * 80, 26, "#d9c39c", "#7a6248");   // the dais
    if (o.braziers !== false) for (const x of [-250, 1330]) { rp(x - 50, 1080, 100, 80, "#d6a83c", "#6b5034"); g.fillStyle = "#f2a63a"; g.beginPath(); g.moveTo(x - 40, 1080); g.quadraticCurveTo(x, 960 + Math.sin(CURT * 9) * 12, x + 40, 1080); g.fill(); }
    return () => { for (const x of [-250, 1330]) if (o.braziers !== false) glowAt(x, 1040, 220); };
  },
  yurt_inside(G, b, o) {
    const [x0, x1] = wX(o);
    rp(x0, -900, x1 - x0, 2100, "#c9a77a", false, 0, .05, -.15);
    g.strokeStyle = "#8a5a3a"; g.lineWidth = 6;                                            // the lattice wall
    g.save(); g.beginPath(); g.rect(x0, 650, x1 - x0, 500); g.clip(); g.beginPath();
    for (let x = x0 - 600; x < x1 + 600; x += 70) { g.moveTo(x, 650); g.lineTo(x + 500, 1150); g.moveTo(x + 500, 650); g.lineTo(x, 1150); } g.stroke(); g.restore();
    g.strokeStyle = "#7a4a2a"; g.lineWidth = 9; g.beginPath(); for (let x = x0; x < x1; x += 120) { g.moveTo(x, 650); g.quadraticCurveTo(540 + (x - 540) * .5, 300, 540, 120); } g.stroke();   // roof poles to the crown
    rp(x0, 610, x1 - x0, 46, "#a7423a", "#5a2020"); tileBand(x0, x1, 620, 30, "#a7423a", "#d6a83c");
    g.beginPath(); g.ellipse(540, 120, 140, 60, 0, 0, TAU); pf("#f1ebd6", 60, 180, "#7a4a2a");
    rp(x0, 1150, x1 - x0, 1300, "#9c2f2f", "#5a2020", 0, .04, -.2);
    g.save(); g.beginPath(); g.rect(x0, 1150, x1 - x0, 1300); g.clip(); g.strokeStyle = "#d6a83c"; g.lineWidth = 8; for (let y = 1190; y < 2000; y += 90) { g.beginPath(); g.moveTo(x0, y); g.lineTo(x1, y); g.stroke(); } g.restore();
    if (o.fire !== false) { const fx = o.fire_x ?? 1350; rp(fx - 90, 1180, 180, 40, "#5a4636", "#2a2420"); g.fillStyle = "#f2a63a"; g.beginPath(); g.moveTo(fx - 70, 1180); g.quadraticCurveTo(fx, 1040 + Math.sin(CURT * 8) * 14, fx + 70, 1180); g.fill();
      return () => glowAt(fx, 1120, 300); }
  },
  library(G, b, o) {
    const [x0, x1] = wX(o), wood = o.wood || "#6b4228";
    rp(x0, -900, x1 - x0, 2100, o.wall || "#d9c39c", false, 0, .05, -.12);
    for (let x = x0 + 60; x < x1; x += 420) {                                              // wooden shelves full of books + scrolls
      if (o.window && Math.abs(x - 540) < 260) { archP(x + 170, 1000, 300, 560, "#2a2420", "#b8956a", "#9fd0e6"); continue; }
      rp(x, 380, 360, 780, wood, shade(wood, -.5), 0, .06, -.14);
      for (let y = 430; y < 1120; y += 120) { rp(x + 14, y + 96, 332, 14, shade(wood, -.2), false);
        for (let k = 0; k < 13; k++) { const bw = 20 + (k * 7 + y) % 9; g.fillStyle = ["#7d2e33", "#1f3d88", "#344910", "#c2a25f", "#5a3a6e"][(k + y / 120) % 5 | 0];
          if ((k + y) % 6 === 0) { g.beginPath(); g.ellipse(x + 30 + k * 25, y + 80, 12, 12, 0, 0, TAU); g.fillStyle = "#efe2c0"; g.fill(); g.strokeStyle = "#7a6248"; g.lineWidth = 2; g.stroke(); }
          else g.fillRect(x + 20 + k * 25, y + 20 + (k % 3) * 8, bw, 76 - (k % 3) * 8); } }
    }
    rp(x0, 1150, x1 - x0, 1300, o.teahouse ? "#9c2f2f" : "#8a6a4a", "#3b2a1c", 0, .03, -.2);
    if (o.teahouse) { g.save(); g.beginPath(); g.rect(x0, 1150, x1 - x0, 1300); g.clip(); g.strokeStyle = "#d6a83c"; g.lineWidth = 8; for (let y = 1200; y < 2000; y += 110) { g.beginPath(); g.moveTo(x0, y); g.lineTo(x1, y); g.stroke(); } g.restore();
      const sx = o.samovar_x ?? 1500; rp(sx - 60, 960, 120, 200, "#c9a24a", "#6b5034", 40); g.beginPath(); g.arc(sx, 940, 50, Math.PI, 0); pf("#c9a24a", 890, 940, "#6b5034"); }
    else { rp(540 - 330, 1080, 660, 40, wood, shade(wood, -.5)); rp(540 - 300, 1120, 30, 200, wood, shade(wood, -.5)); rp(540 + 270, 1120, 30, 200, wood, shade(wood, -.5)); }
    if (o.lamp !== false) return () => glowAt(o.window ? 710 : 540, 700, 360, "255,214,150", .35);
  },
  garden(G, b, o) {
    const [x0, x1] = wX(o); skyTime(o, x0, x1, 1080);
    par(.4, () => { rp(x0, 820, x1 - x0, 260, "#e2cfa8", "#7a6248", 0, .05, -.14); for (let x = x0 + 80; x < x1; x += 200) archP(x, 1080, 110, 170, "#2a2420", "#e2cfa8", "#2f4f7a");
      tileBand(x0, x1, 820, 28, "#2f8fa0"); domeP(540, 820, 300, "#2f8fa0", "#e2cfa8"); });
    groundP(x0, x1, 1080, "#9cbf6a", "#6f9a4a");
    for (const x of [-500, -150, 1230, 1580]) cypress(x, 1130, 380, "#3f5a32");
    g.beginPath(); g.moveTo(380, 1090); g.lineTo(700, 1090); g.lineTo(1100, 2000); g.lineTo(-20, 2000); g.closePath(); pf("#e2d3b2", 1090, 2000, "#a8865a");   // the walk
    if (o.pool !== false) { g.beginPath(); g.moveTo(470, 1100); g.lineTo(610, 1100); g.lineTo(697, 1350); g.lineTo(383, 1350); g.closePath(); pf("#5aa0b8", 1100, 1350, "#2f6f8a");   // the channel ends
      g.strokeStyle = "rgba(255,255,255,.4)"; g.lineWidth = 3; g.beginPath(); for (let y = 1150; y < 1350; y += 70) { g.moveTo(540 - (y - 1000) * .3, y); g.lineTo(540 + (y - 1000) * .3, y); } g.stroke(); }   // behind the figures' feet (~1400-1560): nobody stands in the water
    for (let i = 0; i < 26; i++) { const x = x0 + rnd(i * 2.7) * (x1 - x0), y = 1140 + rnd(i * 5.3) * 500; if (x > 200 && x < 900) continue;
      g.fillStyle = ["#e0463a", "#f2c45a", "#f4efe4", "#c98bb0"][i % 4]; g.beginPath(); g.arc(x, y, 14, 0, TAU); g.fill(); }
  },
  bazaar(G, b, o) {
    const [x0, x1] = wX(o);
    rp(x0, -900, x1 - x0, 2100, "#c9a77a", false, 0, .05, -.15);
    g.beginPath(); for (let x = x0; x < x1; x += 260) { g.moveTo(x, 300); g.quadraticCurveTo(x + 130, 120, x + 260, 300); } g.lineTo(x1, -900); g.lineTo(x0, -900); g.closePath(); pf("#b8956a", -900, 300, "#6b5034");   // vaulted roof
    for (let x = x0; x < x1; x += 260) { g.fillStyle = "rgba(255,240,200,.5)"; g.beginPath(); g.arc(x + 130, 230, 26, 0, TAU); g.fill(); }
    for (let x = x0 + 40, i = 0; x < x1; x += 300, i++) {                                   // stalls with awnings + goods
      rp(x, 640, 260, 520, "#5a4636", "#2a2420", 0, .04, -.2);
      const aw = ["#a7423a", "#2f8a7a", "#d6a83c", "#1f3d88"][i % 4];
      g.beginPath(); g.moveTo(x - 20, 640); g.lineTo(x + 280, 640); g.lineTo(x + 300, 740); g.lineTo(x - 40, 740); g.closePath(); pf(aw, 640, 740, shade(aw, -.5));
      g.save(); g.clip(); g.fillStyle = "rgba(255,255,255,.35)"; for (let k = 0; k < 8; k += 2) g.fillRect(x - 40 + k * 44, 640, 44, 100); g.restore();
      for (let k = 0; k < 5; k++) { g.beginPath(); g.arc(x + 30 + k * 50, 1080, 26, Math.PI, 0); pf(["#e0463a", "#f2c45a", "#7d9a5a", "#c98a3a", "#c98bb0"][(k + i) % 5], 1054, 1080, "#2a2420"); }
      rp(x + 10, 1080, 240, 80, "#8a6a4a", "#3b2a1c");
      for (let k = 0; k < 3; k++) { g.beginPath(); g.ellipse(x + 60 + k * 70, 820, 28, 40, 0, 0, TAU); pf(["#c98a3a", "#2f6db5", "#a7423a"][(k + i) % 3], 780, 860, "#2a2420"); }
    }
    rp(x0, 1160, x1 - x0, 1300, "#d9c29c", "#7a6248", 0, .03, -.18);
  },
  theatre(G, b, o) {
    const [x0, x1] = wX(o);
    rp(x0, -900, x1 - x0, 2100, "#2a1c1c", false);
    g.beginPath(); g.ellipse(540, 900, 900, 520, 0, 0, TAU); const gr = g.createRadialGradient(540, 900, 50, 540, 900, 900); gr.addColorStop(0, "rgba(255,226,170,.35)"); gr.addColorStop(1, "rgba(255,226,170,0)"); g.fillStyle = gr; g.fill();
    for (const s of [-1, 1]) { const cx = 540 + s * 820;                                    // red stage curtains
      g.beginPath(); g.moveTo(cx - 260, -200); g.lineTo(cx + 260, -200); g.lineTo(cx + 200 * -s + 60, 1200); g.lineTo(cx - 200 * s - 60 * s + 60, 1200); g.closePath(); pf("#a7262b", -200, 1200, "#5a1015", .1, -.25);
      g.strokeStyle = "rgba(60,10,14,.45)"; g.lineWidth = 6; g.beginPath(); for (const k of [-160, -60, 40, 140]) { g.moveTo(cx + k, -200); g.lineTo(cx + k * .6 - s * 80, 1190); } g.stroke(); }
    rp(x0, 120, x1 - x0, 110, "#a7262b", "#5a1015"); g.fillStyle = "#d6a83c"; for (let x = x0; x < x1; x += 60) { g.beginPath(); g.moveTo(x, 230); g.lineTo(x + 30, 270); g.lineTo(x + 60, 230); g.fill(); }
    rp(x0, 1150, x1 - x0, 90, "#8a5a3a", "#3b2a1c"); rp(x0, 1240, x1 - x0, 1300, "#5a3a26", "#2a1c14", 0, .02, -.25);
    return () => glowAt(540, 1000, 700, "255,226,170", .25);
  },
});

// ======================================================================== 1879 mission station (Rona Studio, 2026-12-09: the Rorke's Drift video)
// ward: a mud-brick hospital room seen from inside. o: {windows: [x, ...] (sky seen through them), door: x | false, holes: [x, ...] (hacked
// openings at floor level), fire: 0..1 (thatch burning: orange light from above, flames along the ceiling, smoke haze), night: true}
function thatchP(x0, x1, y0, y1, c = "#a98a52") {
  g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y0); g.lineTo(x1, y1); for (let x = x1; x >= x0; x -= 40) g.lineTo(x, y1 + (rnd(x * .07) - .3) * 26); g.closePath();
  pf(c, y0, y1, shade(c, -.5), .08, -.15);
  g.save(); g.clip(); g.strokeStyle = shade(c, -.28); g.lineWidth = 3; g.beginPath();
  for (let x = x0; x < x1; x += 14) { const j = rnd(x * .31) * 30; g.moveTo(x, y0); g.lineTo(x + 8 - j * .3, y1 + 20); } g.stroke(); g.restore();
}
function bricksP(x0, x1, y0, y1, c) {
  g.save(); g.strokeStyle = shade(c, -.3); g.globalAlpha = .45; g.lineWidth = 3; g.beginPath();
  for (let y = y0, r = 0; y < y1; y += 56, r++) { g.moveTo(x0, y); g.lineTo(x1, y); for (let x = x0 + (r % 2) * 60; x < x1; x += 120) { g.moveTo(x, y); g.lineTo(x, Math.min(y1, y + 56)); } }
  g.stroke(); g.restore();
}
PSETS.ward = (G, b, o) => {
  const [x0, x1] = wX(o), night = !!o.night || o.time === "night", fire = o.fire || 0, wall = night ? "#7c6448" : "#b99364", top = G - 1180, fl = G - 150;
  rp(x0, -1600, x1 - x0, fl + 1600, wall, false, 0, .06, -.2); bricksP(x0, x1, top, fl, wall);
  rp(x0, fl - 170, x1 - x0, 170, shade(wall, -.12), false, 0, .02, -.08);                         // the darker plastered dado
  const sky = fire > .3 ? "#e0773a" : night ? "#1f2b3c" : "#a9c9de";
  for (const wx of o.windows || [-260, 1340]) { rp(wx - 120, G - 960, 240, 270, sky, "#4a3826", 4);
    g.strokeStyle = "#4a3826"; g.lineWidth = 9; g.beginPath(); g.moveTo(wx, G - 960); g.lineTo(wx, G - 690); g.moveTo(wx - 120, G - 825); g.lineTo(wx + 120, G - 825); g.stroke(); }
  if (o.door !== false) { const dx = o.door ?? 880; rp(dx - 140, G - 720, 280, 570, night ? "#2a2018" : "#4a3624", "#2a1d12", 6); }
  for (const hx of o.holes || []) { g.beginPath(); const hb = fl + 4; g.moveTo(hx - 150, hb);
    for (let i = 0; i <= 12; i++) { const a = Math.PI + i / 12 * Math.PI, rr = 1 + (rnd(hx + i * 3.7) - .5) * .25; g.lineTo(hx + Math.cos(a) * 160 * rr, hb - 120 + Math.sin(a) * 330 * rr); }
    g.lineTo(hx + 150, hb); g.closePath(); pf(fire > .3 ? "#6a3a1e" : "#3b2c1e", hb - 450, hb, "#2a1d12");
    for (let i = 0; i < 5; i++) { const bx = hx - 200 + rnd(hx + i) * 400; rp(bx, fl + 20 + rnd(i * 9 + hx) * 60, 46, 30, wall, shade(wall, -.5), 4); } }
  g.beginPath(); g.moveTo(x0, fl); g.lineTo(x1, fl); g.lineTo(x1, G + 2400); g.lineTo(x0, G + 2400); g.closePath(); pf(night ? "#4e3c2a" : "#7d5f3d", fl, G + 400, false, .04, -.12);
  g.strokeStyle = "#3a2c1c"; g.lineWidth = 4; g.beginPath(); g.moveTo(x0, fl); g.lineTo(x1, fl); g.stroke();
  thatchP(x0, x1, -1600, top, night ? "#6e5a38" : "#a98a52");
  g.fillStyle = "#4a3826"; for (let x = x0 + 80; x < x1; x += 420) { g.beginPath(); g.rect(x, top - 60, 40, 90); g.fill(); }
  rp(x0, top - 20, x1 - x0, 46, "#5a4028", "#2a1d12", 0, .06, -.1);                               // the wall plate beam
  if (night || fire) timeTint(night && !fire ? "night" : null);
  return () => {
    if (fire) { const fk = .85 + .15 * Math.sin(CURT * 9) + .08 * Math.sin(CURT * 23);
      glowAt(540, top, 1500, "255,130,50", .5 * fire * fk);
      g.save(); g.globalAlpha = Math.min(1, fire * 1.2); for (let x = x0; x < x1; x += 90) { const hgt = (90 + rnd(x) * 120) * (1 + .25 * Math.sin(CURT * 7 + x));
        g.beginPath(); g.moveTo(x - 50, top + 20); g.quadraticCurveTo(x - 20, top + 20 + hgt * .5, x, top + 20 + hgt); g.quadraticCurveTo(x + 25, top + 20 + hgt * .45, x + 50, top + 20); g.closePath();
        g.fillStyle = "rgba(255,150,40,.9)"; g.fill(); g.beginPath(); g.moveTo(x - 22, top + 20); g.quadraticCurveTo(x, top + 20 + hgt * .55, x + 22, top + 20); g.fillStyle = "rgba(255,226,120,.95)"; g.fill(); }
      g.restore();
      g.save(); g.setTransform(1, 0, 0, 1, 0, 0); const hz2 = g.createLinearGradient(0, 0, 0, CH); hz2.addColorStop(0, `rgba(60,45,40,${.55 * fire})`); hz2.addColorStop(.6, `rgba(90,70,60,${.22 * fire})`); hz2.addColorStop(1, "rgba(90,70,60,0)");
      g.fillStyle = hz2; g.fillRect(0, 0, CW, CH); g.restore(); }
  };
};
// station: the mission station seen from the yard (flat_land + buildings on the horizon). o (plus every flat_land option): hosp: x | false
// (the thatched hospital), store: x | false (the storehouse), kraal: x | false (the stone animal pen), s (scale, 1), burn: 0..1 (the hospital
// roof on fire, orange sky glow), ruin: true (the hospital burned out: no roof, scorched walls with holes), mountain: true (the Oskarberg)
PSETS.station = (G, b, o) => {
  const night = !!o.night || o.time === "night";
  const ff = PSETS.flat_land(G, b, { sky: "#5d93c9", sky2: "#e3ecef", hills: o.hills || [["#7f97ad", 260, 40, 1], ["#4f6f45", 140, 30, 3], ["#3f5c3b", 60, 20, 5]],
    clouds: night ? [] : [[-200, G - 1150, 220], [1350, G - 1220, 180]], cloud_color: "#f3e6c4", cloud_flat: .5, cloud_line: 5, ...o });
  const hz = G - (o.horizon ?? 317), s = o.s || 1, wall = night ? "#6f5a42" : "#b99364", roof = night ? "#5d4c30" : "#a98a52";
  if (o.mountain !== false) polyP([[-700 - XP, hz], [-200, hz - 520 * s], [260, hz - 600 * s], [700, hz - 430 * s], [1100, hz - 200 * s], [1500, hz]], night ? "#3a4552" : "#8e9a8a", night ? "#20262e" : "#5f6a5c", .06, -.12);
  const bld = (cx, w, h, thatched, burned) => { const base = hz + 70 * s, top = base - h * s, W2 = w * s;
    rp(cx - W2 / 2, top, W2, h * s, burned ? "#4a3a2c" : wall, "#3a2c1c", 0, .05, -.15); if (!burned) bricksP(cx - W2 / 2, cx + W2 / 2, top + 10, base, wall);
    for (let i = 0; i < 3; i++) rp(cx - W2 * .35 + i * W2 * .3, top + h * s * .3, 34 * s, 44 * s, burned ? "#1c140e" : "#2e241a", "#1c140e");
    if (burned) { g.fillStyle = "#1c140e"; for (let i = 0; i < 3; i++) { const hx = cx - W2 * .3 + i * W2 * .3; g.beginPath(); g.ellipse(hx, base - 30 * s, 30 * s, 50 * s, 0, Math.PI, 0); g.fill(); } return; }
    if (thatched) { g.beginPath(); g.moveTo(cx - W2 * .58, top + 8); g.lineTo(cx - W2 * .38, top - 110 * s); g.lineTo(cx + W2 * .38, top - 110 * s); g.lineTo(cx + W2 * .58, top + 8); g.closePath(); pf(roof, top - 110 * s, top, shade(roof, -.5)); }
    else polyP([[cx - W2 * .56, top + 6], [cx, top - 90 * s], [cx + W2 * .56, top + 6]], night ? "#4a4038" : "#8a7a68", "#3a2c1c");
    return [cx, top - 110 * s]; };
  if (o.kraal !== false) { const kx = o.kraal ?? 1500, base = hz + 90 * s; for (let i = 0; i < 9; i++) rp(kx - 260 * s + i * 58 * s, base - 70 * s - rnd(i) * 10, 60 * s, 70 * s, "#8c8478", "#4a443c", 8); }
  if (o.store !== false) bld(o.store ?? 1050, 420, 150, false, false);
  let hp = null; if (o.hosp !== false) hp = bld(o.hosp ?? 120, 520, 140, true, !!o.ruin);
  const burn = o.burn || 0;
  return () => { if (ff) ff();
    if (burn && hp) { const fk = .85 + .15 * Math.sin(CURT * 8);
      glowAt(hp[0], hp[1], 900, "255,120,40", .6 * burn * fk);
      for (let i = 0; i < 9; i++) { const fx = hp[0] - 220 * s + i * 55 * s, hgt = (80 + rnd(i * 4) * 110) * s * (1 + .3 * Math.sin(CURT * 7 + i));
        g.beginPath(); g.moveTo(fx - 30 * s, hp[1] + 100 * s); g.quadraticCurveTo(fx, hp[1] + 60 * s - hgt, fx + 30 * s, hp[1] + 100 * s); g.fillStyle = i % 2 ? "rgba(255,200,90,.92)" : "rgba(244,120,40,.9)"; g.fill(); }
      g.save(); g.globalAlpha = .5 * burn; for (let i = 0; i < 6; i++) { const sy = hp[1] - 120 * s - ((CURT * 40 + i * 90) % 520) * s; g.fillStyle = "rgba(70,62,58,.8)"; g.beginPath(); g.arc(hp[0] + Math.sin(i + CURT * .5) * 80 * s, sy, (60 + i * 18) * s, 0, TAU); g.fill(); } g.restore(); }
  };
};
