// ------------------------------------------------------------------ props + effects for the themes (included into engine.js at build time)
// Props are item types ({"type": "katana", "x", "y", "size"}), drawn around (0, 0) = the item's x / y; "on": fig + "at": "hand" carries
// them, "follow": "arm" turns them with the forearm, "drop": {"t", "to": [x, y] | "<fig id>", "dur"} hands them over (release -> travel
// -> receive). Effects are {"type": "fx", "kind": "<kind>", ...} (or the kind as the type). Everything is drawn in code; no text in props.
const OLP = 4;                                         // prop outline width
function cel(c, x, y, w, h2, r = 0) {                  // a cel-shaded block: base + darker side + outline
  g.beginPath(); r ? g.roundRect(x, y, w, h2, r) : g.rect(x, y, w, h2); g.fillStyle = col(c); g.fill();
  g.save(); g.clip(); g.fillStyle = shade(c, -.25); if (LIGHT > 0) g.fillRect(x, y, w * .28, h2); else g.fillRect(x + w * .72, y, w * .28, h2); g.restore();
  g.strokeStyle = INK; g.lineWidth = OLP; g.stroke();
}
function pathFill(c, o = INK, lw2 = OLP) { g.fillStyle = col(c); g.fill(); if (o) { g.strokeStyle = col(o); g.lineWidth = lw2; g.lineJoin = "round"; g.stroke(); } }
const PX = {
  // soft irregular colour blob behind an entry icon / number (compilation entry cards): "size", "color" (default a light page tone), "seed"
  blob(p) { const r = (p.size || 600) / 2, sd = p.seed || 3; g.fillStyle = col(p.color || "rgba(214,200,160,.45)"); g.beginPath();
    for (let i = 0; i <= 10; i++) { const a = i / 10 * TAU, q = r * (.78 + rnd(sd + i % 10) * .3), x = Math.cos(a) * q * 1.18, y = Math.sin(a) * q * .9;
      if (!i) g.moveTo(x, y); else { const a0 = (i - .5) / 10 * TAU, q0 = r * (.82 + rnd(sd + 20 + i) * .32); g.quadraticCurveTo(Math.cos(a0) * q0 * 1.25, Math.sin(a0) * q0 * .95, x, y); } }
    g.closePath(); g.fill();
    g.beginPath(); g.ellipse(-r * 1.0, -r * .72, r * .2, r * .15, 0, 0, TAU); g.ellipse(-r * .62, -r * .95, r * .12, r * .09, 0, 0, TAU); g.fill(); },
  // ---------------------------------------------------------------- sky / time props (2026-10-23): moon (phase 0 new .. .5 half .. 1 full, "waxing"),
  // stick (a straight branch, its foot at y + size / 2 = put y = ground - size / 2), sundial (a stone disc + its pointer, seen from the side-top)
  moon(p) { const r = (p.size || 200) / 2, ph = p.phase ?? 1, bgc = col(p.bg || "bg");
    g.fillStyle = "#f6f1cf"; g.strokeStyle = INK; g.lineWidth = Math.max(3, r * .04); g.beginPath(); g.arc(0, 0, r, 0, TAU); g.fill();
    if (ph < .98) { g.save(); g.beginPath(); g.arc(0, 0, r, 0, TAU); g.clip(); g.fillStyle = shade(bgc === "#ffffff" ? "#d9d9d9" : bgc, 0); g.beginPath();
      const d = (ph < .02 ? 0 : ph) ; g.arc(-r * 2 * d * (p.waxing === false ? -1 : 1), 0, r * 1.02, 0, TAU); g.fill(); g.restore(); }
    g.beginPath(); g.arc(0, 0, r, 0, TAU); g.stroke(); },
  stick(p) { const s = p.size || 300; g.strokeStyle = col(p.color || "#7a5230"); g.lineWidth = s * .045; g.lineCap = "round";
    g.beginPath(); g.moveTo(0, s / 2); g.lineTo(s * .03, -s / 2); g.stroke(); g.lineWidth = s * .03; g.beginPath(); g.moveTo(s * .015, -s * .1); g.lineTo(s * .14, -s * .24); g.stroke(); },
  // campaign scenery (all drawn around 0,0 with the BASE at y + size / 2: put y = ground - size / 2): tent (canvas army tent, open
  // flap, poles; color), windmill (stone tower, wooden cap, sails turning: spin turns per second, default .08), cannon (bronze barrel
  // on a wooden carriage, dir 1 | -1, fire_t: "@word" = recoil + muzzle flash + smoke)
  tent(p, k, lt) { const s = p.size || 520, c = p.color || "#e8dcc0", w = s * 1.25, b = s / 2, top = -s / 2;
    g.beginPath(); g.moveTo(-w / 2, b); g.lineTo(-w * .12, top); g.lineTo(w * .12, top); g.lineTo(w / 2, b); g.closePath(); pathFill(c);
    g.beginPath(); g.moveTo(-w * .12, top); g.lineTo(-w * .2, b); g.lineTo(w * .08, b); g.closePath(); pathFill(shade(c, -.3));
    g.beginPath(); g.moveTo(-w * .12, top); g.lineTo(w * .08, b); g.lineTo(w * .18, b); g.closePath(); pathFill(shade(c, -.1));
    g.strokeStyle = shade(c, -.25); g.lineWidth = OLP * .6; g.beginPath(); for (const x of [-.32, .3]) { g.moveTo(x * w, b); g.lineTo(x * w * .35, top + s * .04); } g.stroke();
    g.strokeStyle = "#5a3d24"; g.lineWidth = s * .025; g.lineCap = "round"; g.beginPath(); g.moveTo(-w * .12, top - s * .08); g.lineTo(-w * .12, top + s * .02); g.moveTo(w * .12, top - s * .08); g.lineTo(w * .12, top + s * .02); g.stroke();
    g.strokeStyle = INK; g.lineWidth = OLP * .7; g.beginPath(); g.moveTo(-w / 2, b); g.lineTo(-w * .62, b + s * .02); g.moveTo(w / 2, b); g.lineTo(w * .62, b + s * .02); g.stroke(); },
  windmill(p, k, lt) { const s = p.size || 700, b = s / 2, tw = s * .34, th = s * .62, ty = b - th, sp = (p.spin ?? .08) * T_ABS(p) * TAU;
    g.beginPath(); g.moveTo(-tw / 2, b); g.lineTo(-tw * .36, ty); g.lineTo(tw * .36, ty); g.lineTo(tw / 2, b); g.closePath(); pathFill(p.color || "#b5ab99");
    g.save(); g.clip(); g.strokeStyle = "rgba(60,50,40,.35)"; g.lineWidth = 3; g.beginPath(); for (let j = 1; j < 8; j++) { const y = ty + th * j / 8; g.moveTo(-tw, y); g.lineTo(tw, y);
      for (let i = -3; i <= 3; i++) { const x = i * tw * .18 + (j % 2) * tw * .09; g.moveTo(x, y); g.lineTo(x, y - th / 8); } } g.stroke(); g.restore();
    g.beginPath(); g.roundRect(-tw * .12, b - th * .26, tw * .24, th * .26, [tw * .12, tw * .12, 0, 0]); pathFill("#6b4a2b");
    g.beginPath(); g.moveTo(-tw * .46, ty + 4); g.quadraticCurveTo(0, ty - s * .2, tw * .46, ty + 4); g.closePath(); pathFill("#7a5233");
    const hx = 0, hy = ty - s * .02; g.save(); g.translate(hx, hy); g.rotate(sp);
    for (let i = 0; i < 4; i++) { g.save(); g.rotate(i * Math.PI / 2); g.strokeStyle = INK; g.lineWidth = s * .018; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -s * .52); g.stroke();
      g.beginPath(); g.rect(s * .015, -s * .5, s * .11, s * .4); pathFill("#e6d8b4"); g.strokeStyle = "#8b6a44"; g.lineWidth = 2.5; g.beginPath();
      for (let j = 1; j < 6; j++) { g.moveTo(s * .015, -s * .5 + j * s * .08); g.lineTo(s * .125, -s * .5 + j * s * .08); } g.moveTo(s * .07, -s * .5); g.lineTo(s * .07, -s * .1); g.stroke(); g.restore(); }
    g.restore(); g.beginPath(); g.arc(hx, hy, s * .03, 0, TAU); pathFill("#3a2a1c"); },
  cannon(p, k, lt) { const s = p.size || 360, d = p.dir || 1, ft = typeof p.fire_t === "number" ? T_ABS(p) - p.fire_t : -1;
    g.save(); g.scale(d, 1); const b = s / 2, kick = ft > 0 && ft < .4 ? -s * .06 * Math.sin(ft / .4 * Math.PI) : 0; g.translate(kick, 0);
    g.save(); g.translate(-s * .05, b - s * .32); g.rotate(-.12); g.beginPath(); g.roundRect(-s * .38, -s * .075, s * .9, s * .15, s * .07); pathFill(p.color || "#a8813e");
    g.beginPath(); g.arc(-s * .4, 0, s * .06, 0, TAU); pathFill(shade(p.color || "#a8813e", -.25)); g.restore();
    g.beginPath(); g.moveTo(-s * .45, b - s * .02); g.lineTo(-s * .2, b - s * .38); g.lineTo(s * .12, b - s * .3); g.lineTo(s * .02, b - s * .12); g.closePath(); pathFill("#6b4a2b");
    g.beginPath(); g.arc(-s * .02, b - s * .14, s * .14, 0, TAU); pathFill("#7a5233"); g.strokeStyle = INK; g.lineWidth = OLP * .7; g.beginPath();
    for (let i = 0; i < 6; i++) { const a = i * Math.PI / 3; g.moveTo(-s * .02, b - s * .14); g.lineTo(-s * .02 + Math.cos(a) * s * .14, b - s * .14 + Math.sin(a) * s * .14); } g.stroke();
    if (ft > 0 && ft < 1.6) { const mx = s * .5, my = b - s * .43, u = ft / 1.6;
      if (ft < .18) { g.beginPath(); for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5 - Math.PI / 2 + Math.PI / 2, r2 = (i % 2 ? .07 : .2) * s; g.lineTo(mx + s * .06 + Math.cos(a - Math.PI / 2) * r2, my + Math.sin(a - Math.PI / 2) * r2); } g.closePath(); pathFill("#ffd25a", "#c0471f", 3); }
      g.globalAlpha = .8 * (1 - u); for (let i = 0; i < 5; i++) { g.beginPath(); g.arc(mx + s * (.1 + i * .12) * (.4 + u), my - s * .05 * i * u, s * (.08 + .05 * i) * (.5 + u), 0, TAU); pathFill("#e9e6df", null); } g.globalAlpha = 1; }
    g.restore(); },
  // fog: soft white banks drifting sideways (size = width, h = height, alpha .55, drift px / s 30, color); put it in front of the hills
  // and behind / in front of figures by item order (later items draw on top)
  // vector "what if" props: portal (a glowing floor ring platform, rings turn; size = width, color "r,g,b"), audience (rows of dark
  // head-and-shoulder silhouettes seen from behind, for the FOREGROUND: put it last; size = width, n, rows, k = head size, phones: n raised phone screens),
  // beam (a soft cinematic light cone from x / y downwards: size = length, w = spread, rot = degrees, color "r,g,b", alpha)
  portal(p, k, lt) { const w = p.size || 420, c = p.color || "120,220,255", a = T_ABS(p) * (p.spin ?? .6);
    g.save(); g.fillStyle = "#1a2236"; g.beginPath(); g.ellipse(0, 0, w / 2, w * .13, 0, 0, TAU); g.fill();
    g.strokeStyle = "#3a4a66"; g.lineWidth = w * .03; g.stroke();
    for (let i = 0; i < 3; i++) { g.strokeStyle = "rgba(" + c + "," + (.85 - i * .22) + ")"; g.lineWidth = w * .012; g.setLineDash([w * .08, w * .04]); g.lineDashOffset = (i % 2 ? -1 : 1) * a * w * .2;
      g.beginPath(); g.ellipse(0, 0, w * (.42 - i * .1), w * (.11 - i * .026), 0, 0, TAU); g.stroke(); }
    g.setLineDash([]); g.restore(); glowAt(0, 0, w * .7, c, .32); },
  audience(p, k, lt) { const w = p.size || 2600, n = p.n || 14, rows = p.rows || 2, ph = p.phones ?? 3;
    for (let r = rows - 1; r >= 0; r--) for (let i = 0; i < n; i++) { const x = -w / 2 + (i + (r % 2) * .5) * w / n + (rnd(i * 3 + r) - .5) * 30, y = r * 70, s = (p.k || 1) * (1 + r * .25 - rnd(i + r * 7) * .12);
      g.fillStyle = r ? "#0b0c14" : "#141624"; g.beginPath(); g.ellipse(x, y + 40 * s, 95 * s, 70 * s, 0, Math.PI, TAU); g.fill(); g.beginPath(); g.arc(x, y - 50 * s, 52 * s, 0, TAU); g.fill();
      if (r === 0 && i % Math.max(1, Math.round(n / Math.max(1, ph))) === 1) { g.fillStyle = "#0b0c14"; g.fillRect(x + 40 * s, y - 150 * s, 14 * s, 90 * s);
        g.save(); g.translate(x + 50 * s, y - 175 * s); g.rotate(-.08); g.fillStyle = "#0b0c14"; g.fillRect(-26 * s, -44 * s, 52 * s, 88 * s); g.fillStyle = "#cfe6ff"; g.fillRect(-21 * s, -38 * s, 42 * s, 74 * s); g.restore();
        glowAt(x + 50 * s, y - 175 * s, 90 * s, "200,230,255", .3); } } },
  beam(p, k, lt) { const L = p.size || 1500, sw = p.w || 700, c = p.color || "255,236,200", al = p.alpha ?? .2;
    g.save(); g.rotate((p.rot || 0) * Math.PI / 180); g.globalCompositeOperation = "lighter"; const gr = g.createLinearGradient(0, 0, 0, L); gr.addColorStop(0, "rgba(" + c + "," + al + ")"); gr.addColorStop(1, "rgba(" + c + ",0)");
    g.fillStyle = gr; g.beginPath(); g.moveTo(-sw * .06, 0); g.lineTo(sw * .06, 0); g.lineTo(sw / 2, L); g.lineTo(-sw / 2, L); g.closePath(); g.fill(); g.restore(); glowAt(0, 0, sw * .25, c, al * 1.6); },
  fog(p, k, lt) { const w = p.size || 2600, hh = p.h || 260, al = p.alpha ?? .55, dr = (p.drift ?? 30) * T_ABS(p), c = p.color || "236,236,232";
    g.save(); for (let i = 0; i < 9; i++) { const fx = ((i / 9 - .5) * w * 1.3 + dr + rnd(i * 7.1) * 300) % (w * 1.3), x = fx < -w * .65 ? fx + w * 1.3 : fx > w * .65 ? fx - w * 1.3 : fx,
      y = (rnd(i * 3.3) - .5) * hh * .5, rx = w * (.16 + rnd(i * 5.7) * .12), ry = hh * (.35 + rnd(i * 2.9) * .3);
      const gr = g.createRadialGradient(x, y, 0, x, y, rx); gr.addColorStop(0, `rgba(${c},${al})`); gr.addColorStop(.6, `rgba(${c},${al * .55})`); gr.addColorStop(1, `rgba(${c},0)`);
      g.fillStyle = gr; g.save(); g.translate(x, y); g.scale(1, ry / rx); g.beginPath(); g.arc(0, 0, rx, 0, TAU); g.fill(); g.restore(); } g.restore(); },
  // scythe: a long wooden pole with a curved steel blade at the top (carry it: "on": "<fig>", "at": "hand"); size = pole length
  scythe(p, k, lt) { const s = p.size || 900, d = p.dir || 1; g.save(); g.scale(d, 1); g.lineCap = "round";
    g.strokeStyle = INK; g.lineWidth = s * .03 + OLP * 1.6; g.beginPath(); g.moveTo(0, s * .5); g.lineTo(0, -s * .5); g.stroke();
    g.strokeStyle = "#7a5233"; g.lineWidth = s * .03; g.stroke();
    g.beginPath(); g.moveTo(-s * .01, -s * .48); g.quadraticCurveTo(s * .2, -s * .66, s * .5, -s * .5); g.quadraticCurveTo(s * .26, -s * .54, s * .02, -s * .38); g.closePath();
    pathFill("#c9ced6"); g.strokeStyle = "rgba(255,255,255,.7)"; g.lineWidth = s * .008; g.beginPath(); g.moveTo(s * .06, -s * .5); g.quadraticCurveTo(s * .22, -s * .6, s * .42, -s * .52); g.stroke();
    g.restore(); },
  sundial(p, k, lt) { const s = p.size || 420, a = p.hour ?? -.6;
    g.fillStyle = "#c9c2b4"; g.strokeStyle = INK; g.lineWidth = 4; g.beginPath(); g.ellipse(0, s * .08, s * .5, s * .17, 0, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#b3ab9b"; g.beginPath(); g.rect(-s * .5, s * .08, s, s * .1); g.fill(); g.beginPath(); g.ellipse(0, s * .18, s * .5, s * .17, 0, 0, Math.PI); g.fill(); g.stroke();
    g.beginPath(); g.moveTo(-s * .5, s * .08); g.lineTo(-s * .5, s * .18); g.moveTo(s * .5, s * .08); g.lineTo(s * .5, s * .18); g.stroke();
    g.strokeStyle = "rgba(20,20,20,.55)"; g.lineWidth = 3; g.beginPath(); for (let i = 0; i < 9; i++) { const q = Math.PI * (1 + i / 8); g.moveTo(Math.cos(q) * s * .12, s * .08 + Math.sin(q) * s * .04); g.lineTo(Math.cos(q) * s * .44, s * .08 + Math.sin(q) * s * .15); } g.stroke();
    g.fillStyle = "rgba(30,30,30,.4)"; g.beginPath(); g.moveTo(0, s * .08); g.lineTo(Math.cos(Math.PI + .5 + a) * s * .42, s * .08 + Math.sin(Math.PI + .5 + a) * s * .14 + s * .02); g.lineTo(Math.cos(Math.PI + .62 + a) * s * .4, s * .08 + Math.sin(Math.PI + .62 + a) * s * .13); g.closePath(); g.fill();
    g.fillStyle = "#8f8778"; g.strokeStyle = INK; g.lineWidth = 4; g.beginPath(); g.moveTo(-s * .02, s * .08); g.lineTo(s * .02, s * .08); g.lineTo(s * .02, -s * .3); g.closePath(); g.fill(); g.stroke(); },
  // ---------------------------------------------------------------- presenter whiteboard (the "storytime" look): a framed board on a tray, its
  // words hand-written ("text": "a|two-line note", "font": "hand"); "pointer": [x, y] (world) = a red stick from the board edge to that point
  whiteboard(p, k, lt) { const w = p.size || 700, h2 = w * .66;
    g.fillStyle = "#b9bdc3"; g.beginPath(); g.roundRect(-w / 2, -h2 / 2, w, h2, w * .012); g.fill(); g.strokeStyle = "#8d9197"; g.lineWidth = 3; g.stroke();
    const gr = g.createLinearGradient(0, -h2 / 2, 0, h2 / 2); gr.addColorStop(0, "#ffffff"); gr.addColorStop(1, "#eef1f4"); g.fillStyle = gr; g.fillRect(-w / 2 + w * .018, -h2 / 2 + w * .018, w - w * .036, h2 - w * .036);
    g.fillStyle = "#c9ccd1"; g.fillRect(-w * .17, h2 / 2, w * .34, w * .016);
    if (p.text) { const sz = p.text_size || w * .1; String(p.text).split("|").forEach((ln, i, a) => label(ln, 0, (i - (a.length - 1) / 2) * sz * 1.05, sz, p.text_color || "ink", null, p.font || "hand", false)); }
    if (p.strike) { g.strokeStyle = col("red"); g.lineWidth = w * .012; g.lineCap = "round"; const q = cl((lt - (p.strike_t || 0)) / .35); if (q > 0) { g.beginPath(); g.moveTo(-w * .32, -h2 * .14); g.lineTo(-w * .32 + w * .64 * q, h2 * .16 - h2 * .3 * (1 - q) * 0); g.stroke(); } } },
  // ---------------------------------------------------------------- Style 5 era props
  katana(p) { const s = p.size || 420, dr = p.drawn;
    if (dr) { g.beginPath(); g.moveTo(-s * .2, -s * .018); g.quadraticCurveTo(s * .2, -s * .04, s * .52, -s * .06); g.lineTo(s * .5, -s * .02); g.quadraticCurveTo(s * .2, s * .01, -s * .2, s * .018); g.closePath(); pathFill("#c9d2da");
      g.strokeStyle = "#ffffff"; g.lineWidth = 3; g.beginPath(); g.moveTo(-s * .18, -s * .01); g.quadraticCurveTo(s * .2, -s * .03, s * .48, -s * .05); g.stroke(); }
    else { g.beginPath(); g.roundRect(-s * .2, -s * .022, s * .72, s * .044, s * .02); pathFill("#141418"); g.strokeStyle = "rgba(255,255,255,.2)"; g.lineWidth = 3; g.beginPath(); g.moveTo(-s * .18, -s * .01); g.lineTo(s * .5, -s * .01); g.stroke(); }
    g.beginPath(); g.roundRect(-s * .48, -s * .022, s * .27, s * .044, s * .015); pathFill("#1d1d22");
    g.strokeStyle = "#e9e2d0"; g.lineWidth = 3; g.beginPath(); for (let i = 0; i < 5; i++) { const x = -s * .46 + i * s * .052; g.moveTo(x, -s * .018); g.lineTo(x + s * .026, s * .018); g.moveTo(x + s * .026, -s * .018); g.lineTo(x, s * .018); } g.stroke();
    g.beginPath(); g.ellipse(-s * .205, 0, s * .014, s * .05, 0, 0, TAU); pathFill("#c9a24a"); },
  abacus(p, k, lt) { const w = p.size || 520, h2 = w * .5, rods = p.rods || 9;
    cel("#7a4a2a", -w / 2, -h2 / 2, w, h2, w * .03); g.beginPath(); g.rect(-w / 2 + w * .05, -h2 / 2 + w * .05, w * .9, h2 - w * .1); g.fillStyle = "#3a2618"; g.fill();
    g.fillStyle = "#6b4228"; g.fillRect(-w / 2 + w * .05, -h2 * .2, w * .9, w * .03);
    for (let i = 0; i < rods; i++) { const x = -w * .41 + i * w * .82 / (rods - 1);
      g.strokeStyle = "#a88a5a"; g.lineWidth = 3; g.beginPath(); g.moveTo(x, -h2 / 2 + w * .05); g.lineTo(x, h2 / 2 - w * .05); g.stroke();
      const flick = p.slide !== false && lt > .3 ? (Math.floor((lt - .3) * 3.2 + i * .7) % 3 === 0 ? 1 : 0) : 0, up = (i * 7) % 5;
      const bead = (y) => { g.beginPath(); g.moveTo(x - w * .038, y); g.lineTo(x, y - w * .022); g.lineTo(x + w * .038, y); g.lineTo(x, y + w * .022); g.closePath(); pathFill(i % 2 ? "#c9a24a" : "#b38a3c", "#2a1c10", 2.5); };
      bead(-h2 * .33 + (flick ? w * .03 : 0));
      for (let j = 0; j < 4; j++) bead(-h2 * .02 + w * .05 + j * w * .046 + (j < (up % 4) ? 0 : w * .03)); } },
  scroll(p) { const w = p.size || 520, h2 = w * .62;
    g.beginPath(); g.rect(-w / 2, -h2 / 2, w, h2); pathFill("#f1e6cc"); g.save(); g.clip(); g.fillStyle = "rgba(160,130,90,.15)"; g.fillRect(-w / 2, -h2 / 2, w * .25, h2); g.restore();
    g.strokeStyle = "rgba(90,70,50,.55)"; g.lineWidth = 2.5; g.beginPath(); for (let i = 1; i < 8; i++) { const x = -w / 2 + i * w / 8; g.moveTo(x, -h2 * .4); g.lineTo(x, h2 * .4); } g.stroke();
    g.strokeStyle = "#1b1612"; g.lineCap = "round"; const sd = seedOf(p.id || "scroll");                  // abstract brush strokes, never readable glyphs
    for (let i = 0; i < 4; i++) { const x = -w * .3 + i * w * .16; g.lineWidth = w * .022; g.beginPath(); g.moveTo(x, -h2 * .3); g.quadraticCurveTo(x + w * .03 * (rnd(sd + i) - .5), -h2 * .05, x - w * .01, h2 * (.1 + .2 * rnd(sd + i + 9))); g.stroke(); }
    g.fillStyle = "#b8312f"; g.fillRect(w * .28, -h2 * .36, w * .07, w * .07); g.fillRect(w * .28, h2 * .22, w * .06, w * .06);
    for (const sx of [-1, 1]) { g.beginPath(); g.roundRect(sx * w / 2 - w * .025, -h2 / 2 - w * .03, w * .05, h2 + w * .06, w * .02); pathFill("#6b4228"); } },
  brush(p) { const s = p.size || 260; g.beginPath(); g.roundRect(-s * .5, -s * .03, s * .78, s * .06, s * .03); pathFill("#c8a96a"); g.strokeStyle = "#8a6a3a"; g.lineWidth = 2; g.beginPath(); for (const x of [-.3, -.05, .2]) { g.moveTo(s * x, -s * .03); g.lineTo(s * x, s * .03); } g.stroke();
    g.beginPath(); g.moveTo(s * .28, -s * .04); g.quadraticCurveTo(s * .45, -s * .05, s * .52, 0); g.quadraticCurveTo(s * .45, s * .05, s * .28, s * .04); g.closePath(); pathFill("#141414"); },
  sack(p) { const s = p.size || 220; g.beginPath(); g.moveTo(-s * .12, -s * .36); g.quadraticCurveTo(-s * .5, -s * .2, -s * .44, s * .3); g.quadraticCurveTo(0, s * .48, s * .44, s * .3); g.quadraticCurveTo(s * .5, -s * .2, s * .12, -s * .36); g.closePath(); pathFill(p.color || "rice");
    g.save(); g.clip(); g.fillStyle = shade(p.color || "rice", -.2); g.fillRect(-s * .5, -s * .5, s * .3, s); g.restore();
    g.beginPath(); g.moveTo(-s * .12, -s * .36); g.lineTo(-s * .2, -s * .5); g.lineTo(s * .2, -s * .5); g.lineTo(s * .12, -s * .36); pathFill(p.color || "rice"); g.strokeStyle = "#5a3d2e"; g.lineWidth = s * .03; g.beginPath(); g.moveTo(-s * .14, -s * .38); g.lineTo(s * .14, -s * .38); g.stroke(); },
  fan(p, k, lt) { const s = p.size || 260, op = p.open === "anim" ? eOut(cl(lt / .5)) : p.open === false ? .08 : 1, a0 = -Math.PI / 2 - 1.1 * op, a1 = -Math.PI / 2 + 1.1 * op;
    g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, s * .5, a0, a1); g.closePath(); pathFill("#efe4c8"); g.beginPath(); g.arc(0, 0, s * .14, a0, a1); g.lineTo(0, 0); g.closePath(); pathFill("#6b4228");
    g.strokeStyle = "rgba(107,66,40,.6)"; g.lineWidth = 2.5; g.beginPath(); for (let i = 0; i <= 10; i++) { const a = lerp(a0, a1, i / 10); g.moveTo(Math.cos(a) * s * .14, Math.sin(a) * s * .14); g.lineTo(Math.cos(a) * s * .5, Math.sin(a) * s * .5); } g.stroke(); },
  lantern(p, k, lt) { lanternP(0, 0, (p.size || 120) / 1.4, p.lit); if (p.lit) glowAt(0, 0, (p.size || 120) * 3, "255,180,90", .5 + .06 * Math.sin(lt * 9)); },
  mummy(p) { const s = p.size || 300; g.beginPath(); g.ellipse(0, 0, s * .5, s * .17, 0, 0, TAU); pathFill("#e9dcc0"); g.beginPath(); g.arc(s * .45, -s * .06, s * .14, 0, TAU); pathFill("#e9dcc0");
    for (const dx of [.38, .52]) { g.beginPath(); g.moveTo(s * dx - s * .05, -s * .16); g.lineTo(s * dx, -s * .3); g.lineTo(s * dx + s * .05, -s * .16); pathFill("#e9dcc0"); }
    g.save(); g.beginPath(); g.ellipse(0, 0, s * .5, s * .17, 0, 0, TAU); g.clip(); g.strokeStyle = "#a99470"; g.lineWidth = 3; g.beginPath(); for (let i = -6; i < 7; i++) { g.moveTo(i * s * .08, -s * .2); g.lineTo(i * s * .08 + s * .1, s * .2); g.moveTo(i * s * .08 + s * .1, -s * .2); g.lineTo(i * s * .08, s * .2); } g.stroke(); g.restore(); },
  jar(p) { jarAt(0, (p.size || 200) * .3, p.size || 200); },
  gladius(p) { const s = p.size || 320; g.beginPath(); g.moveTo(-s * .1, -s * .035); g.lineTo(s * .42, -s * .035); g.lineTo(s * .5, 0); g.lineTo(s * .42, s * .035); g.lineTo(-s * .1, s * .035); g.closePath(); pathFill("#c9d2da");
    g.beginPath(); g.roundRect(-s * .14, -s * .08, s * .05, s * .16, 4); pathFill("bronze"); g.beginPath(); g.roundRect(-s * .4, -s * .03, s * .26, s * .06, 6); pathFill("#6b4228"); g.beginPath(); g.arc(-s * .42, 0, s * .045, 0, TAU); pathFill("bronze"); },
  shield(p) { const s = p.size || 360, w = s * .62; g.beginPath(); g.roundRect(-w / 2, -s / 2, w, s, w * .12); pathFill("roman"); g.save(); g.clip(); g.fillStyle = shade("roman", -.25); g.fillRect(-w / 2, -s / 2, w * .25, s); g.restore();
    g.strokeStyle = col("bronze"); g.lineWidth = s * .025; g.beginPath(); g.roundRect(-w / 2 + s * .04, -s / 2 + s * .04, w - s * .08, s - s * .08, w * .1); g.stroke();
    g.beginPath(); g.moveTo(-w * .32, 0); g.lineTo(w * .32, 0); g.moveTo(0, -s * .38); g.lineTo(0, s * .38); g.stroke();
    g.beginPath(); g.arc(0, 0, s * .09, 0, TAU); pathFill("bronze"); },
  desk(p) { const w = p.w || 560, hh = p.h || 140, c = p.color || "#6b4228"; cel(c, -w / 2, -hh * .15, w, hh * .2, 6); cel(shade(c, -.1), -w * .44, hh * .05, w * .07, hh * .95); cel(shade(c, -.1), w * .37, hh * .05, w * .07, hh * .95);
    cel(shade(c, -.2), -w * .44, hh * .75, w * .88, hh * .1); },
  cart(p) { const s = p.size || 360; cel("#8a6a45", -s * .4, -s * .2, s * .8, s * .1); for (const xx of [-.25, .25]) { g.beginPath(); g.arc(xx * s, 0, s * .14, 0, TAU); pathFill("#6b4f33"); g.beginPath(); g.arc(xx * s, 0, s * .03, 0, TAU); pathFill("#2a1c16"); } },
  // ---------------------------------------------------------------- Style 4 everyday props
  mug(p, k, lt) { const s = p.size || 120; g.beginPath(); g.roundRect(-s * .35, -s * .4, s * .7, s * .8, s * .08); pathFill(p.color || "#c99a2e", "ink");
    g.strokeStyle = col("ink"); g.lineWidth = OLP; g.beginPath(); g.arc(s * .38, 0, s * .17, -Math.PI / 2, Math.PI / 2); g.stroke();
    if (p.steam !== false) { g.strokeStyle = "rgba(255,255,255,.75)"; g.lineWidth = s * .05; g.lineCap = "round"; for (const dx of [-.12, .12]) { g.beginPath(); const ph2 = lt * 2 + dx * 10;
      g.moveTo(dx * s, -s * .5); g.bezierCurveTo(dx * s + Math.sin(ph2) * s * .12, -s * .75, dx * s - Math.sin(ph2) * s * .12, -s * .9, dx * s, -s * 1.1); g.stroke(); } } },
  notebook(p) { const s = p.size || 300; if (p.open !== false) { for (const sx of [-1, 1]) { g.beginPath(); g.moveTo(0, -s * .3); g.quadraticCurveTo(sx * s * .25, -s * .36, sx * s * .5, -s * .3); g.lineTo(sx * s * .5, s * .3); g.quadraticCurveTo(sx * s * .25, s * .26, 0, s * .3); g.closePath(); pathFill("#efebda", "ink"); }
      g.strokeStyle = "rgba(100,120,140,.4)"; g.lineWidth = 2; g.beginPath(); for (let i = 0; i < 6; i++) for (const sx of [-1, 1]) { g.moveTo(sx * s * .06, -s * .18 + i * s * .08); g.lineTo(sx * s * .44, -s * .18 + i * s * .08); } g.stroke(); }
    else { g.beginPath(); g.roundRect(-s * .32, -s * .42, s * .64, s * .84, s * .04); pathFill(p.color || "#c75f4a", "ink"); } },
  pen(p) { const s = p.size || 160; g.beginPath(); g.roundRect(-s * .5, -s * .04, s * .85, s * .08, s * .04); pathFill(p.color || "#2d3c4f", "ink"); g.beginPath(); g.moveTo(s * .35, -s * .04); g.lineTo(s * .5, 0); g.lineTo(s * .35, s * .04); g.closePath(); pathFill("#e9dcc0", "ink"); },
  table(p) { const w = p.w || 420, c = p.color || "#9fb8ac"; g.beginPath(); g.ellipse(0, 0, w / 2, w * .12, 0, 0, TAU); pathFill(c, shade(c, -.5)); g.beginPath(); g.rect(-w * .03, w * .1, w * .06, w * .62); pathFill(shade(c, -.2), shade(c, -.5));
    g.beginPath(); g.ellipse(0, w * .74, w * .2, w * .05, 0, 0, TAU); pathFill(shade(c, -.2), shade(c, -.5)); },
  chair(p) { const s = p.size || 360, c = p.color || "#7d9a92", fc = p.face || 1; g.save(); g.scale(fc, 1); g.strokeStyle = shade(c, -.45); g.lineWidth = s * .035; g.lineCap = "round";
    g.beginPath(); g.moveTo(-s * .25, -s * .55); g.lineTo(-s * .25, s * .45); g.moveTo(-s * .25, 0); g.lineTo(s * .25, 0); g.lineTo(s * .25, s * .45); g.stroke();
    g.strokeStyle = c; g.lineWidth = s * .02; g.stroke(); g.restore(); },
  // ---------------------------------------------------------------- Style 1B dark props
  cage(p, k, lt) { const w = p.w || 820, hh = p.h || 900, d = (p.depth ?? .22) * w, bars = p.bars || 10, rc = col(p.color || "red"), dk2 = shade(rc, -.35);
    const cl2 = p.close ? eOut(cl((T_ABS(p) - (p.close.t ?? p.t)) / (p.close.dur || .35))) : 1;
    const tw = p.twist ? eIO(cl((T_ABS(p) - p.twist.t) / (p.twist.dur || 1))) : 0;
    const bar = (x0, y0, x1, y1, w2, c) => { const wv = tw * Math.sin(y0 * .01 + x0 * .02) * 60; g.strokeStyle = c; g.lineWidth = w2; g.lineCap = "round"; g.beginPath(); g.moveTo(x0, y0); g.bezierCurveTo(x0 + wv, lerp(y0, y1, .33), x1 - wv, lerp(y0, y1, .66), x1, y1); g.stroke(); };
    for (let i = 0; i <= bars; i++) { const x = -w / 2 + d * .5 + i * (w - d) / bars; bar(x, -hh / 2, x, hh / 2 - d * .5, 12, dk2); }       // back wall
    for (const sx of [-1, 1]) for (let j = 0; j < 4; j++) { const y = -hh / 2 + j * (hh - d * .5) / 3; bar(sx * (w / 2 - d * .5), y, sx * w / 2, y + d * .5, 14, dk2); }
    const half = (sx) => { const off = (1 - cl2) * w * .7 * sx; g.save(); g.translate(off, 0);
      for (let i = 0; i <= bars / 2; i++) { const x = sx * (w / 2 - i * w / bars); bar(x, -hh / 2 + d * .5, x, hh / 2, 20, rc); }
      for (let j = 0; j < 4; j++) { const y = -hh / 2 + d * .5 + j * (hh - d * .5) / 3; bar(0, y, sx * w / 2, y, 22, rc); } g.restore(); };
    half(-1); half(1);
    if (p.lock !== false && cl2 > .95) { g.beginPath(); g.roundRect(-w * .07, -hh * .02, w * .14, w * .12, 8); pathFill(rc, dk2); g.strokeStyle = rc; g.lineWidth = 12; g.beginPath(); g.arc(0, -hh * .02, w * .045, Math.PI, 0); g.stroke();
      g.fillStyle = "#1a0505"; g.beginPath(); g.arc(0, w * .03, w * .015, 0, TAU); g.fill(); g.fillRect(-w * .007, w * .03, w * .014, w * .04); } },
  envelope(p) { const s = p.size || 340; g.beginPath(); g.rect(-s / 2, -s * .32, s, s * .64); pathFill("#e8e8e8", "#8a8a8a", 3); g.strokeStyle = "#9a9a9a"; g.lineWidth = 3; g.beginPath(); g.moveTo(-s / 2, -s * .32); g.lineTo(0, s * .05); g.lineTo(s / 2, -s * .32); g.stroke(); },
  document(p) { const s = p.size || 340; g.save(); g.rotate(p.angle ?? -.12); g.beginPath(); g.rect(-s * .42, -s * .3, s * .84, s * .6); pathFill("#f4f4f4", "#8a8a8a", 3);
    g.strokeStyle = "#9c9c9c"; g.lineWidth = 5; g.beginPath(); for (let i = 0; i < 6; i++) { g.moveTo(-s * .32, -s * .18 + i * s * .075); g.lineTo(s * (i % 3 === 2 ? .12 : .32), -s * .18 + i * s * .075); } g.stroke(); g.restore(); },
  stamp_fist(p, k, lt) { const s = p.size || 360, slam = cl((lt - .25) / .12), lift = cl((lt - .55) / .3), y = -s * .55 * (1 - eIn(slam)) - s * .12 * eOut(lift);
    PX.document({ size: s * 1.1 });
    if (lt > .37) { g.save(); g.translate(0, s * .05); brushX(s * .45, cl((lt - .37) / .2), "red"); g.restore(); }
    g.save(); g.translate(s * .05, y - s * .25); g.beginPath(); g.ellipse(0, s * .22, s * .2, s * .05, 0, 0, TAU); pathFill("#3a2a20", "#120c08", 3); g.beginPath(); g.roundRect(-s * .06, -s * .02, s * .12, s * .22, 6); pathFill("#6b4228", "#2a1c10", 3);
    g.beginPath(); g.roundRect(-s * .17, -s * .3, s * .38, s * .3, s * .08); pathFill("red", shade("red", -.4), 3);
    for (let i = 0; i < 3; i++) { g.beginPath(); g.roundRect(-s * .17 + i * s * .1, -s * .33, s * .11, s * .12, s * .05); pathFill(shade("red", -.08), shade("red", -.45), 3); }
    g.beginPath(); g.roundRect(s * .1, -s * .62, s * .5, s * .3, s * .1); pathFill("red", shade("red", -.4), 3); g.restore(); },
  // ---------------------------------------------------------------- Style 1A light props
  frame(p) { const w = p.w || 640, hh = p.h || 820, bd = (p.band || .09) * Math.max(w, hh);
    g.beginPath(); g.rect(-w / 2, -hh / 2, w, hh); g.rect(-w / 2 + bd, -hh / 2 + bd, w - bd * 2, hh - bd * 2); g.fillStyle = "#2a2a2a"; g.fill("evenodd");
    g.strokeStyle = "#d8d8d8"; g.lineWidth = 1.8; g.strokeRect(-w / 2 + bd * .2, -hh / 2 + bd * .2, w - bd * .4, hh - bd * .4); g.strokeRect(-w / 2 + bd * .8, -hh / 2 + bd * .8, w - bd * 1.6, hh - bd * 1.6);
    g.beginPath(); for (let i = 0; i < 40; i++) { const u = i / 40; for (const [x, y] of [[lerp(-w / 2, w / 2, u), -hh / 2 + bd * .5], [lerp(-w / 2, w / 2, u), hh / 2 - bd * .5]]) { g.moveTo(x + 3, y); g.arc(x, y, 3, 0, TAU); } } g.stroke();
    for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const cx = sx * (w / 2 - bd * .5), cy = sy * (hh / 2 - bd * .5); g.beginPath();
      for (const q of [1, 2]) { g.moveTo(cx, cy); g.bezierCurveTo(cx - sx * bd * .3 * q, cy - sy * bd * .9, cx - sx * bd * 1.2 * q, cy + sy * bd * .2, cx - sx * bd * .6 * q, cy + sy * bd * .4); }
      g.moveTo(cx + bd * .25, cy); g.arc(cx, cy, bd * .25, 0, TAU); g.stroke(); }
    for (const [cx, cy] of [[0, -hh / 2 + bd * .5], [0, hh / 2 - bd * .5], [-w / 2 + bd * .5, 0], [w / 2 - bd * .5, 0]]) { g.beginPath(); g.ellipse(cx, cy, bd * .45, bd * .3, 0, 0, TAU); g.stroke(); } },
  gavel(p, k, lt) { const s = p.size || 700, sw = p.swing || {}, ta = T_ABS(p), u = sw.t !== undefined ? cl((ta - sw.t) / (sw.dur || .35)) : 1,
      ang = (lerp(sw.from ?? -70, sw.to ?? 0, eIn(u)) + (sw.up && ta > (sw.t ?? 0) + (sw.dur || .35) + .3 ? -lerp(0, sw.up, eOut(cl((ta - (sw.t ?? 0) - (sw.dur || .35) - .3) / .5))) : 0)) * Math.PI / 180;
    // the item's x / y = the end of the handle (the pivot); the head sits at -0.62 size along the handle, swinging around the pivot
    const one = (a, al) => { g.save(); g.globalAlpha *= al; g.rotate(a); g.translate(-s * .62, 0); const rc = col(p.color || "accent");
      g.beginPath(); g.roundRect(0, -s * .03, s * .62, s * .06, s * .03); pathFill(rc, false); g.beginPath(); g.roundRect(-s * .13, -s * .16, s * .26, s * .32, s * .06); pathFill(rc, false);
      g.fillStyle = shade(rc, -.12); g.fillRect(s * .04, -s * .16, s * .04, s * .32); g.fillRect(-s * .08, -s * .16, s * .04, s * .32);
      g.beginPath(); g.roundRect(-s * .15, -s * .2, s * .3, s * .06, s * .02); pathFill(shade(rc, -.08), false); g.beginPath(); g.roundRect(-s * .15, s * .14, s * .3, s * .06, s * .02); pathFill(shade(rc, -.08), false); g.restore(); };
    if (u > 0 && u < 1) for (const [d, al] of [[.18, .08], [.12, .15], [.06, .25]]) one(ang - d * ((sw.to ?? 0) - (sw.from ?? -70) > 0 ? 1 : -1), al);
    one(ang, 1); },
  paper_stack(p) { const s = p.size || 260; for (let i = 0; i < 5; i++) { g.save(); g.translate((rnd(i + 2) - .5) * s * .1, -i * s * .07); g.rotate((rnd(i) - .5) * .15); g.beginPath(); g.rect(-s * .5, -s * .05, s, s * .1); pathFill("#ffffff", "#181818", 2); g.restore(); } },
  // ---------------------------------------------------------------- Style 3 prehistoric props
  spear(p) { const s = p.size || 520; g.strokeStyle = "#7a5a34"; g.lineWidth = s * .025; g.lineCap = "round"; g.beginPath(); g.moveTo(-s * .5, 0); g.lineTo(s * .38, 0); g.stroke(); g.strokeStyle = INK; g.lineWidth = 2; g.stroke();
    g.beginPath(); g.moveTo(s * .36, -s * .035); g.lineTo(s * .52, 0); g.lineTo(s * .36, s * .035); g.lineTo(s * .32, 0); g.closePath(); pathFill("#8f8a82");
    g.strokeStyle = "#c9a46a"; g.lineWidth = 3; g.beginPath(); for (let i = 0; i < 4; i++) { g.moveTo(s * (.3 + i * .012), -s * .02); g.lineTo(s * (.31 + i * .012), s * .02); } g.stroke(); },
  spears(p, k, lt) { const n = Math.round(p.n_to ? lerp(p.n || 2, p.n_to, cl(lt / (p.grow || 2))) : (p.n || 5)), s = p.size || 520;
    for (let i = 0; i < n; i++) { g.save(); g.rotate(-Math.PI / 2 + (i - (n - 1) / 2) * .07); g.translate(0, (i - (n - 1) / 2) * 6); PX.spear({ size: s }); g.restore(); }
    g.strokeStyle = "#c9a46a"; g.lineWidth = 8; g.beginPath(); g.moveTo(-n * 9, s * .05); g.lineTo(n * 9, s * .05); g.stroke(); },
  club(p) { const s = p.size || 300; g.beginPath(); g.moveTo(-s * .5, -s * .03); g.quadraticCurveTo(0, -s * .05, s * .3, -s * .12); g.quadraticCurveTo(s * .55, -s * .12, s * .5, s * .05); g.quadraticCurveTo(s * .3, s * .12, 0, s * .04); g.lineTo(-s * .5, s * .03); g.closePath(); pathFill("#8a5a30"); },
  meat(p) { const s = p.size || 200; g.beginPath(); g.ellipse(s * .1, 0, s * .32, s * .26, 0, 0, TAU); pathFill("#b8473a"); g.beginPath(); g.ellipse(s * .16, -s * .06, s * .14, s * .1, 0, 0, TAU); g.fillStyle = "#e07a62"; g.fill();
    g.beginPath(); g.roundRect(-s * .5, -s * .05, s * .35, s * .1, s * .04); pathFill("#f3ead8"); for (const dy of [-1, 1]) { g.beginPath(); g.arc(-s * .5, dy * s * .06, s * .06, 0, TAU); pathFill("#f3ead8"); } },
  bone(p) { const s = p.size || 160; g.beginPath(); g.roundRect(-s * .4, -s * .07, s * .8, s * .14, s * .05); pathFill("#f3ead8"); for (const sx of [-1, 1]) for (const dy of [-1, 1]) { g.beginPath(); g.arc(sx * s * .42, dy * s * .07, s * .09, 0, TAU); pathFill("#f3ead8"); } },
  boulder(p, k, lt) { const s = p.size || 420, R = p.roll ? eIO(cl((T_ABS(p) - (p.roll.t ?? p.t)) / (p.roll.dur || 1.2))) : 0;
    if (p.roll) { const to = p.roll.to || [0, 0]; g.translate((to[0] - p.x) * R, (to[1] - p.y) * R); g.rotate(R * (to[0] - p.x) / (s * .5)); }
    g.beginPath(); for (let i = 0; i < 14; i++) { const a = i / 14 * TAU, rr2 = s * .5 * (.9 + .12 * rnd(i + 3)); i ? g.lineTo(Math.cos(a) * rr2, Math.sin(a) * rr2 * .92) : g.moveTo(Math.cos(a) * rr2, Math.sin(a) * rr2 * .92); } g.closePath();
    g.fillStyle = vgr("#c2aa86", -s * .5, s * .5, .1, -.2); g.fill(); g.strokeStyle = INK; g.lineWidth = OLP; g.stroke();
    g.strokeStyle = "rgba(90,70,50,.35)"; g.lineWidth = 3; g.beginPath(); g.arc(-s * .1, -s * .05, s * .2, .3, 1.6); g.moveTo(s * .2, s * .2); g.arc(s * .15, s * .15, s * .08, 0, 2); g.stroke(); },
  strawbed(p) { const s = p.size || 520; g.beginPath(); g.roundRect(-s / 2, -s * .05, s, s * .12, s * .03); pathFill("#6b4a2a");
    g.beginPath(); g.ellipse(0, -s * .07, s * .52, s * .07, 0, 0, TAU); pathFill("#d19f50"); g.strokeStyle = "#9a7230"; g.lineWidth = 3; g.beginPath(); for (let i = 0; i < 26; i++) { const x = -s * .48 + i * s * .037; g.moveTo(x, -s * .1); g.lineTo(x + s * .03, -s * .02); } g.stroke(); },
  torch(p, k, lt) { const s = p.size || 260; g.strokeStyle = "#6b4a2a"; g.lineWidth = s * .06; g.lineCap = "round"; g.beginPath(); g.moveTo(0, s * .4); g.lineTo(0, -s * .1); g.stroke(); flame(0, -s * .12, s * .45, lt); glowAt(0, -s * .3, s * 1.6, "255,170,80", .35); },
  fire(p, k, lt) { const s = p.size || 220; g.fillStyle = "#6f665e"; for (let i = 0; i < 7; i++) { const a = Math.PI * (i / 6), x = Math.cos(a) * s * .5; g.beginPath(); g.ellipse(x, s * .05, s * .1, s * .07, 0, 0, TAU); pathFill("#7c736a"); }
    g.strokeStyle = "#4a3426"; g.lineWidth = s * .06; g.beginPath(); g.moveTo(-s * .3, s * .02); g.lineTo(s * .3, -s * .06); g.moveTo(-s * .3, -s * .06); g.lineTo(s * .3, s * .02); g.stroke();
    flame(0, -s * .02, s, lt); if (p.light !== 0) glowAt(0, -s * .3, s * (2.2 + (p.light || .6) * 2), "255,160,70", .28 + .05 * Math.sin(lt * 11)); },
  // ---------------------------------------------------------------- Style 2A tech props
  lightpen(p) { const s = p.size || 150; g.beginPath(); g.roundRect(-s * .5, -s * .05, s * .9, s * .1, s * .05); pathFill("#63c1dc", "#2a6c80", 3); g.beginPath(); g.arc(s * .45, 0, s * .06, 0, TAU); g.fillStyle = "#fff"; g.shadowColor = "#63c1dc"; g.shadowBlur = 18; g.fill(); g.shadowBlur = 0; },
  glass(p, k, lt) { const w = p.w || 620, tiles = p.tiles || 4, dpt = p.depth || 26, so = p.solidify ? eOut(cl((T_ABS(p) - (p.solidify.t ?? p.t)) / (p.solidify.dur || .5))) : 1;
    g.save(); g.globalAlpha *= so; g.beginPath(); g.moveTo(-w / 2, 0); g.lineTo(w / 2, 0); g.lineTo(w / 2 - 14, -dpt); g.lineTo(-w / 2 + 14, -dpt); g.closePath(); g.fillStyle = "rgba(157,218,236,.75)"; g.fill();
    g.fillStyle = "#6dacc2"; g.fillRect(-w / 2, 0, w, 14); g.strokeStyle = "rgba(255,255,255,.8)"; g.lineWidth = 3; g.beginPath(); for (let i = 1; i < tiles; i++) { const x = -w / 2 + i * w / tiles; g.moveTo(x, 0); g.lineTo(x - 6, -dpt); } g.stroke();
    g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = 6; g.beginPath(); for (let i = 0; i < tiles; i++) { const x = -w / 2 + (i + .3) * w / tiles; g.moveTo(x, -4); g.lineTo(x + 30, -dpt + 4); } g.stroke(); g.restore(); },
  // ---------------------------------------------------------------- inserts: a big hand holding a pen / brush that draws a stroke
  // {"type": "hand", "x", "y", "size", "angle" (rad, the way the fingers point), "holds": "pen" | "brush" | <prop>, "glove": false + "color" (Style 4 navy hand),
  //  "sleeve": <colour> (the arm reaching in), "draw": {"path": [[x, y], ...] (world points), "dur", "color", "width"} - the tool tip follows the path, leaving the line}
  hand(p, k, lt) { const s = p.size || 260, path = p.draw && p.draw.path, du = (p.draw && p.draw.dur) || 1.2, u = eIO(cl(lt / du));
    let tip = [0, 0];
    if (path) { const rel = path.map(([x, y]) => [x - (p.x ?? 540), y - (p.y ?? 960)]); g.strokeStyle = col((p.draw && p.draw.color) || (p.holds === "brush" ? "#141414" : "ink")); g.lineWidth = (p.draw && p.draw.width) || (p.holds === "brush" ? 16 : 7); g.lineCap = g.lineJoin = "round";
      if (p.draw.line === false) { g.save(); g.globalAlpha = 0; tip = partial(rel, u).tip; g.restore(); } else tip = partial(rel, u).tip; }   // "line": false = the hand just moves (flicking beads)
    g.save(); g.translate(...tip); g.rotate(p.angle ?? -.6);
    if (p.holds === "brush") PX.brush({ size: s * 1.1 }); else if (p.holds) (PX[p.holds] || PROPS[p.holds] || (() => {}))({ size: s * .7 }, 1, lt);
    const glove = p.glove !== false, c = glove ? "#ffffff" : col(p.color || "ink");
    if (p.sleeve) { g.beginPath(); g.roundRect(-s * 3.2, -s * .25, s * 2.75, s * .5, s * .12); pathFill(p.sleeve, "ink", 5);      // the arm reaching in from off-frame
      g.save(); g.clip(); g.fillStyle = shade(p.sleeve, -.25); g.fillRect(-s * 3.2, s * .08, s * 2.75, s * .2); g.restore(); }
    g.translate(-s * .2, s * .02); g.beginPath(); g.ellipse(0, 0, s * .2, s * .15, 0, 0, TAU); pathFill(c, "ink", 5);
    for (let i = 0; i < 3; i++) { g.beginPath(); g.ellipse(s * .16, -s * .1 + i * s * .07, s * .08, s * .045, .3, 0, TAU); pathFill(c, "ink", 5); }
    g.beginPath(); g.roundRect(-s * .55, -s * .09, s * .38, s * .18, s * .06); pathFill(glove ? "#ffffff" : c, "ink", 5); g.restore(); },
  // ---------------------------------------------------------------- animals
  cat(p, k, lt) { const s = p.size || 260, fc = p.dir || (typeof p.face === "number" ? p.face : 1), act = p.act || "sit", c = col(p.color || "#1b1b1f"), ol = "#050507";
    g.save(); g.scale(fc, 1); const wk = act === "walk" ? Math.sin(lt * 9) : 0, rub = act === "rub" ? Math.sin(lt * 3) * .06 : 0;
    g.rotate(rub);
    const legs = act === "sit" ? [[-.15, .05, .35], [-.05, .05, .35]] : [[-.28, .02 + wk * .06, .3], [-.18, .02 - wk * .06, .3], [.18, .02 - wk * .06, .3], [.28, .02 + wk * .06, .3]];
    g.strokeStyle = c; g.lineCap = "round"; g.lineWidth = s * .07;
    g.beginPath(); if (act === "sit") { g.moveTo(-s * .25, -s * .1); g.bezierCurveTo(-s * .55, -s * .05, -s * .6, -s * .5, -s * .45, -s * .6); }
    else { g.moveTo(-s * .32, -s * .3); g.bezierCurveTo(-s * .6, -s * .35, -s * .55, -s * .75 + Math.sin(lt * 2.5) * s * .06, -s * .4, -s * .8); } g.stroke();
    for (const [lx, dx, ll] of legs) { g.lineWidth = s * .065; g.beginPath(); g.moveTo(lx * s, -s * .25); g.lineTo(lx * s + dx * s, 0); g.stroke(); }
    g.beginPath(); if (act === "sit") g.ellipse(-s * .05, -s * .28, s * .2, s * .3, -.2, 0, TAU); else g.ellipse(0, -s * .32, s * .36, s * .15, 0, 0, TAU); g.fillStyle = c; g.fill();
    const hx = act === "sit" ? s * .08 : s * .36, hy = act === "sit" ? -s * .6 : -s * .44;
    g.beginPath(); g.arc(hx, hy, s * .14, 0, TAU); g.fill();
    for (const ex of [-.08, .07]) { g.beginPath(); g.moveTo(hx + ex * s - s * .05, hy - s * .08); g.lineTo(hx + ex * s, hy - s * .22); g.lineTo(hx + ex * s + s * .05, hy - s * .1); g.closePath(); g.fill(); }
    g.fillStyle = "#c97a8a"; for (const ex of [-.08, .07]) { g.beginPath(); g.moveTo(hx + ex * s - s * .025, hy - s * .1); g.lineTo(hx + ex * s, hy - s * .18); g.lineTo(hx + ex * s + s * .025, hy - s * .11); g.closePath(); g.fill(); }
    const shut = act === "rub" || p.mood === "content";
    g.fillStyle = "#9ccf6a"; g.strokeStyle = "#9ccf6a"; g.lineWidth = s * .015;
    for (const ex of [-.03, .07]) { if (shut) { g.beginPath(); g.arc(hx + ex * s, hy - s * .01, s * .03, Math.PI * 1.1, Math.PI * 1.9); g.stroke(); } else { g.beginPath(); g.ellipse(hx + ex * s, hy - s * .01, s * .03, s * .036, 0, 0, TAU); g.fill();
      g.fillStyle = "#050507"; g.beginPath(); g.ellipse(hx + ex * s + s * .005, hy - s * .01, s * .008, s * .03, 0, 0, TAU); g.fill(); g.fillStyle = "#9ccf6a"; } }
    g.restore(); },
};
function flame(x, y, s, lt) {                          // 3 layered flame tongues flickering on seeded noise
  for (const [c, k2] of [["#f07a2a", 1], ["#f6a63a", .72], ["#f6cb45", .45]]) { g.beginPath(); const fl = Math.sin(lt * 13 + k2 * 5) * .08, hh = s * .75 * k2 * (1 + .1 * Math.sin(lt * 17 + k2 * 3));
    g.moveTo(x - s * .32 * k2, y); g.bezierCurveTo(x - s * .4 * k2, y - hh * .5, x + fl * s, y - hh * .7, x + fl * s * 2, y - hh); g.bezierCurveTo(x + s * .15 * k2, y - hh * .6, x + s * .4 * k2, y - hh * .4, x + s * .32 * k2, y);
    g.closePath(); g.fillStyle = c; g.fill(); }
}
function brushX(s, k, c) {                             // a red brush X (two ragged strokes drawn one after the other)
  g.strokeStyle = col(c); g.lineCap = "round"; g.lineWidth = s * .16;
  partial([[-s, -s * .8], [s, s * .8]], eOut(cl(k * 2)));
  if (k > .5) partial([[s, -s * .8], [-s, s * .8]], eOut(cl(k * 2 - 1)));
  g.lineWidth = s * .05; g.globalAlpha *= .6; partial([[-s * .9, -s * .62], [s * .9, s * .98]], eOut(cl(k * 2))); g.globalAlpha /= .6;
}
const T_ABS = p => CURT;
const FXL = {};                                       // one reusable offscreen layer for heavy effects (drawn once, blurred once)
function fxLayer() { if (!FXL.c) { FXL.c = document.createElement("canvas"); FXL.c.width = CW; FXL.c.height = CH; FXL.x = FXL.c.getContext("2d"); } return FXL; }
function onLayer(fn, blur, ga) {                       // draw fn() on the fx layer without per-shape shadows, then ONE blurred copy (the glow) + the sharp layer
  const L = fxLayer(), T0 = g.getTransform(), g0 = g, al = g.globalAlpha;
  L.x.setTransform(1, 0, 0, 1, 0, 0); L.x.clearRect(0, 0, CW, CH); L.x.setTransform(T0); L.x.globalAlpha = 1; L.x.filter = "none"; g = L.x;
  try { fn(); } finally { g = g0; }
  g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
  if (blur) { g.globalAlpha = al * (ga ?? .85); g.filter = `blur(${blur}px)`; g.drawImage(L.c, 0, 0); g.filter = "none"; }
  g.globalAlpha = al; g.drawImage(L.c, 0, 0); g.restore();
}                               // props with absolute-time keys (close / swing / roll / solidify) read the frame time

// ---------------------------------------------------------------- effects: {"type": "fx", "kind": ...} (deterministic per frame)
const FXK = {
  rays(p, lt) { const n = p.n || 7, sp = (p.spread || 70) * Math.PI / 180, al = (p.alpha ?? .3) * (p.grow ? eOut(cl((CURT - (p.grow.t ?? p.t)) / (p.grow.dur || 1.5))) : 1), L = p.len || 2600, dir = p.dir ?? (Math.PI / 2 + (p.tilt || 0));
    g.save(); g.globalCompositeOperation = "lighter"; const cc = hexA(p.color || "#fff4d6");
    for (let i = 0; i < n; i++) { const a = dir + (i - (n - 1) / 2) * sp / n + Math.sin(lt * .4 + i) * .01, w2 = sp / n * (.25 + .3 * rnd(i + 1)), gr = g.createRadialGradient(0, 0, 0, 0, 0, L);
      gr.addColorStop(0, rgbS(cc, al)); gr.addColorStop(1, rgbS(cc, 0)); g.fillStyle = gr; g.beginPath(); g.moveTo(0, 0); g.arc(0, 0, L, a - w2, a + w2); g.closePath(); g.fill(); }
    g.restore(); },
  glow(p, lt) { glowAt(0, 0, p.r || 300, (hexA(p.color || "#ffbe6e")).join(","), (p.alpha ?? .5) * (p.flicker ? 1 + .1 * Math.sin(lt * 11) : 1)); },
  shaft(p) { const w = p.w || 260, L = p.len || 1600, a = p.angle ?? .5; g.save(); g.rotate(a); g.globalCompositeOperation = "lighter"; const gr = g.createLinearGradient(0, 0, 0, L); gr.addColorStop(0, `rgba(255,244,220,${p.alpha ?? .22})`); gr.addColorStop(1, "rgba(255,244,220,0)");
    g.fillStyle = gr; g.beginPath(); g.moveTo(-w / 2, 0); g.lineTo(w / 2, 0); g.lineTo(w, L); g.lineTo(-w, L); g.closePath(); g.fill(); g.restore(); },
  tangle(p, lt) {                                      // violet scribble tangle: seeded curves drawn outward from the thought dot, then fill / fly through
    const n = p.n || 140, c = col(p.color || "violet"), grow = eOut(cl(lt / (p.grow || 1.2))), sd = seedOf(p.id || "tangle"), fill = p.fill_t !== undefined ? eIO(cl((CURT - p.fill_t) / (p.fill_dur || .8))) : 0;
    const fly = p.fly ? eIn(cl((CURT - p.fly.t) / (p.fly.dur || .9))) : 0, spread = (p.spread || 520) * (1 + fill * 2.6);
    if (lt < .25 && !fill) { g.fillStyle = c; g.beginPath(); g.arc(0, 0, 14 * (1 + .3 * Math.sin(lt * 20)), 0, TAU); g.fill(); }
    // the strands go on their own layer, the glow is ONE blurred copy of it (a shadowBlur per strand cost 1.4-4.5 s a frame in the renderer)
    const L = fxLayer(), T0 = g.getTransform(), g0 = g, al = g.globalAlpha;
    L.x.setTransform(1, 0, 0, 1, 0, 0); L.x.clearRect(0, 0, CW, CH); L.x.setTransform(T0); g = L.x;
    try {
      g.lineCap = "round"; g.strokeStyle = c;
      for (let i = 0; i < n; i++) { const z = .4 + rnd(sd + i * 7) * 1.2, zz = z - fly * 1.1; if (zz <= .05) continue; const sc = 1 / zz;
        const pts2 = []; for (let j = 0; j < 7; j++) pts2.push([(rnd(sd + i * 31 + j) - .5) * 2.2 * spread * sc + Math.sin(lt * .5 + i + j) * 12, (rnd(sd + i * 17 + j + 3) - .5) * 2.2 * spread * 1.35 * sc + Math.cos(lt * .4 + j) * 12]);
        g.lineWidth = (3 + 9 * (z < .8 ? 1 - z : 0)) * sc; g.globalAlpha = Math.min(1, .55 + .45 * (1 - z / 1.6));
        const k2 = cl(grow * 1.4 - rnd(sd + i) * .4); if (k2 <= 0) continue; partial(smoothPts(pts2.map(q => VM(q, k2 * .3 + .7 * Math.min(1, grow * 1.2)))), k2); }
    } finally { g = g0; }
    g.save(); g.setTransform(1, 0, 0, 1, 0, 0);
    if (p.glow !== false) { g.globalAlpha = al * .8; g.filter = "blur(9px)"; g.drawImage(L.c, 0, 0); g.filter = "none"; }
    g.globalAlpha = al; g.drawImage(L.c, 0, 0); g.restore(); },
  vines(p, lt) { const c = col(p.color || "red"), n = p.n || 5, k2 = eOut(cl(lt / (p.dur || 1.2))), sd = seedOf(p.id || "vines"), w2 = p.w || 360, hh = p.h || 520;
    g.strokeStyle = c; g.lineCap = "round";
    for (let i = 0; i < n; i++) { const x0 = (i / (n - 1) - .5) * w2 * 2, pts2 = []; for (let j = 0; j <= 10; j++) { const u = j / 10; pts2.push([lerp(x0, (i % 2 ? 1 : -1) * 30, u) + Math.sin(u * 9 + i) * 70 * (1 - u * .5), -u * hh * (.6 + .4 * rnd(sd + i))]); }
      g.lineWidth = 16 - i; partial(pts2, k2); }
    if (k2 > .6) for (let j = 0; j < 3; j++) { g.lineWidth = 10; g.beginPath(); g.ellipse(0, -30 - j * 40, 90, 28, 0, Math.PI * .1, Math.PI * (.1 + 1.8 * cl((k2 - .6) / .4))); g.stroke(); } },
  beam(p, lt) { const c = col(p.color || "gold"), k2 = eOut(cl(lt / (p.dur || .4))), L = p.len || 1600, wd = p.width || 22;
    g.save(); g.rotate(p.angle || 0); g.shadowColor = c; g.shadowBlur = 30; g.strokeStyle = c; g.lineWidth = wd; g.lineCap = "round"; g.beginPath(); g.moveTo(-L / 2, 0); g.lineTo(-L / 2 + L * k2, 0); g.stroke();
    g.strokeStyle = "#fff8e0"; g.lineWidth = wd * .35; g.stroke(); g.restore(); },
  shockwave(p, lt) { const c = col(p.color || "gold"), u = cl(lt / (p.dur || .7)), R = (p.r || 700) * eOut(u); g.strokeStyle = c; g.globalAlpha *= 1 - u; g.lineWidth = 24 * (1 - u) + 3;
    g.shadowColor = c; g.shadowBlur = 20; g.beginPath(); g.ellipse(0, 0, R, R * (p.flat ?? .22), 0, 0, TAU); g.stroke(); g.shadowBlur = 0; },
  burst(p, lt) { onLayer(() => { const n = p.n || 80, c = col(p.color || "gold"), dir = p.dir || [0, 0], sp = p.speed || 900, sd = seedOf(p.id || "burst"); g.fillStyle = c; 
    for (let i = 0; i < n; i++) { const a = rnd(sd + i) * TAU, v = sp * (.3 + .7 * rnd(sd + i + 50)), x = (Math.cos(a) * v + dir[0] * sp) * lt, y = (Math.sin(a) * v + dir[1] * sp) * lt + 300 * lt * lt * (p.gravity ?? 0), s = (p.size || 14) * (.5 + rnd(sd + i * 3)) * (1 - cl(lt / (p.life || 1.6)));
      if (s <= .5) continue; g.save(); g.translate(x, y); if ((p.shape || "star") === "star") { g.rotate(lt * 3 + i); g.beginPath(); for (let j = 0; j < 10; j++) { const r2 = j % 2 ? s * .45 : s; g.lineTo(Math.cos(j * Math.PI / 5) * r2, Math.sin(j * Math.PI / 5) * r2); } g.closePath(); g.fill(); }
      else { g.beginPath(); g.arc(0, 0, s * .5, 0, TAU); g.fill(); } g.restore(); }   }, 7); },
  spiral(p, lt) { onLayer(() => { const n = p.n || 4, c = col(p.color || "violet"), r0 = p.r || 120; g.strokeStyle = c; g.lineWidth = p.width || 8; 
    for (let i = 0; i < n; i++) { g.save(); g.translate((rnd(i + 1) - .5) * (p.spread || 600), (rnd(i + 5) - .5) * (p.spread || 600) * .8); g.rotate(lt * (1.5 + i * .3) * (i % 2 ? -1 : 1)); g.beginPath();
      for (let a = 0; a < TAU * 3; a += .2) { const r2 = r0 * a / (TAU * 3); g.lineTo(Math.cos(a) * r2, Math.sin(a) * r2); } g.stroke(); g.restore(); }   }, 8); },
  treadmill(p, lt) { const w = p.w || 1400, sp = p.speed || 500, off = (lt * sp * (p.dir ?? -1)) % 120; g.fillStyle = col(p.color || "#2a2440"); g.fillRect(-w / 2, 0, w, p.h || 60);
    g.save(); g.beginPath(); g.rect(-w / 2, 0, w, p.h || 60); g.clip();             // the belt's stripes stay on the belt
    g.strokeStyle = col(p.line || "violet"); g.lineWidth = 6; g.beginPath(); for (let x = -w / 2 - 120 + off; x < w / 2; x += 120) { g.moveTo(x, 0); g.lineTo(x + 40, p.h || 60); } g.stroke(); g.restore(); },
  shatter(p, lt) { const w = p.w || 600, hh = p.h || 600, n = p.pieces || 14, c = col(p.color || "violet"), sd = seedOf(p.id || "sh"), u = cl(lt / (p.dur || 1.2));
    for (let i = 0; i < n; i++) { const cx = (rnd(sd + i) - .5) * w, cy = (rnd(sd + i + 30) - .5) * hh, s = w / Math.sqrt(n) * .9; g.save(); g.translate(cx + cx * u * 1.6, cy + cy * u * 1.2 + 600 * u * u); g.rotate((rnd(sd + i * 5) - .5) * 4 * u);
      g.globalAlpha *= 1 - u * .7; g.beginPath(); g.moveTo(-s / 2, -s / 3); g.lineTo(s / 2, -s / 2); g.lineTo(s / 3, s / 2); g.lineTo(-s / 2, s / 3); g.closePath(); g.fillStyle = alphaC(c, .5); g.fill(); g.strokeStyle = c; g.lineWidth = 3; g.stroke(); g.restore(); } },
  debris(p, lt) { const n = p.n || 10, sd = seedOf(p.id || "deb"), gv = p.gravity || 2600, s0 = p.size || 90, c = col(p.color || "#141414");
    for (let i = 0; i < n; i++) { const vx = (rnd(sd + i) - .5) * 1400, vy = -400 - rnd(sd + i + 20) * 900, t2 = Math.min(lt, 1.6); let x = vx * t2, y = vy * t2 + gv * t2 * t2 / 2; const fl = p.floor ?? 380;
      if (y > fl) y = fl; const s = s0 * (.5 + rnd(sd + i * 3)); g.save(); g.translate(x, y); g.rotate(y >= fl ? (rnd(i) - .5) : lt * (rnd(sd + i * 9) - .5) * 9);
      g.beginPath(); g.moveTo(-s / 2, -s / 3); g.lineTo(s / 2, -s / 2.5); g.lineTo(s / 2.4, s / 2); g.lineTo(-s / 2.2, s / 3); g.closePath(); g.fillStyle = c; g.fill(); g.strokeStyle = "#e6e6e6"; g.lineWidth = 1.6; g.stroke(); g.restore(); } },
  cracks(p, lt) { const n = p.n || 6, L = p.len || 420, sd = seedOf(p.id || "cr"), k2 = eOut(cl(lt / (p.draw || .25))); g.strokeStyle = col(p.color || "ink"); g.lineWidth = p.width || 3; g.lineJoin = "round";
    for (let i = 0; i < n; i++) { let a = (p.up ? Math.PI : 0) + (rnd(sd + i) - .5) * Math.PI * (p.spread || 1), x = 0, y = 0; const pts2 = [[0, 0]];
      for (let j = 0; j < 8; j++) { a += (rnd(sd + i * 13 + j) - .5) * .9; x += Math.cos(a) * L / 8; y += Math.sin(a) * L / 8 * (p.flat ?? .35); pts2.push([x, y]); } partial(pts2, k2);
      if (k2 > .4) { const b0 = pts2[3]; partial([b0, [b0[0] + Math.cos(a + 1) * L * .2, b0[1] + Math.sin(a + 1) * L * .07]], cl((k2 - .4) / .6)); } } },
  puff(p, lt) { const n = p.n || 2, s = p.size || 70, u = cl(lt / (p.dur || .7)); g.globalAlpha *= 1 - u;
    for (let i = 0; i < n; i++) { const dx = (i - (n - 1) / 2) * s * 1.6 + (i % 2 ? 1 : -1) * u * s * 1.4, dy = -u * s * .6;
      for (let j = 0; j < 4; j++) { g.beginPath(); g.arc(dx + (j - 1.5) * s * .35, dy - (j % 2) * s * .2, s * (.35 + .15 * u), 0, TAU); g.fillStyle = col(p.color || "#ffffff"); g.fill(); g.strokeStyle = "rgba(150,155,165,.5)"; g.lineWidth = 2; g.stroke(); } } },
  ripple(p, lt) { onLayer(() => { const c = col(p.color || "light"), rings = p.rings || 4, per = p.every_s || .55, n2 = p.every === "step" ? 3 : 1;
    g.save(); g.strokeStyle = c; g.lineCap = "round"; if (p.dashed !== false) g.setLineDash([30, 18]);
    for (let q = 0; q < n2; q++) { const u = ((lt - q * per) % (per * n2)) / (per * n2); if (lt - q * per < 0) continue;
      for (let r2 = 0; r2 < rings; r2++) { const R = (p.r || 260) * (u + r2 * .22); g.globalAlpha = Math.max(0, (1 - u) * (1 - r2 * .2)); g.lineWidth = 6; g.beginPath(); g.ellipse(0, 0, R, R * (p.persp ?? .25), 0, 0, TAU); g.stroke(); } }
    g.restore();  }, 9); },
  glowpath(p, lt) { onLayer(() => { const c = col(p.color || "light"); g.save(); g.strokeStyle = c; g.lineCap = "round";
    (p.steps || []).forEach(([x0, y0, x1, y1], i) => { const k2 = eOut(cl((lt - i * (p.stagger ?? .18)) / .35)); if (k2 <= 0) return; g.lineWidth = p.width || 7; g.globalAlpha = k2;
      g.beginPath(); g.moveTo(x0 - (p.x ?? 540), y0 - (p.y ?? 960)); g.lineTo(lerp(x0, x1, k2) - (p.x ?? 540), lerp(y0, y1, k2) - (p.y ?? 960)); g.stroke(); }); g.restore();  }, 10); },
  alert(p, lt) { const n = p.n || 6, c = col(p.color || "accent"), sd = seedOf(p.id || "al"); g.save(); g.shadowColor = c; g.shadowBlur = 10;
    for (let i = 0; i < n; i++) { const a = -Math.PI * .9 + i * Math.PI * 1.3 / n + Math.sin(lt * 2 + i) * .05, R = (p.r || 150) * (.8 + .4 * rnd(sd + i)), x = Math.cos(a) * R, y = Math.sin(a) * R * .9, s = 18 + rnd(sd + i * 3) * 20, pk = p.pulse === false ? 1 : 1 + .12 * Math.sin(lt * 7 + i);
      const pop = cl((lt - i * .08) / .25); if (pop <= 0) continue; g.save(); g.translate(x, y); g.scale(back(pop) * pk, back(pop) * pk); g.fillStyle = c;
      if (i % 3 === 2) { g.beginPath(); g.moveTo(0, -s); g.lineTo(s * .9, s * .6); g.lineTo(-s * .9, s * .6); g.closePath(); g.fill(); }
      else { g.beginPath(); g.arc(0, 0, s * .7, 0, TAU); g.fill(); g.strokeStyle = alphaC(c, .5); g.lineWidth = 2; const ring = (lt * 1.2 + i * .3) % 1; g.globalAlpha *= 1 - ring; g.beginPath(); g.arc(0, 0, s * (.9 + ring * 1.2), 0, TAU); g.stroke(); }
      g.restore(); } g.restore(); },
  steam(p, lt) { g.strokeStyle = "rgba(255,255,255,.7)"; g.lineWidth = p.width || 8; g.lineCap = "round"; for (let i = 0; i < 3; i++) { const ph2 = lt * 2 + i * 2, u = ((lt * .5 + i / 3) % 1);
    g.globalAlpha = 1 - u; g.beginPath(); g.moveTo((i - 1) * 18, -u * 120); g.bezierCurveTo((i - 1) * 18 + Math.sin(ph2) * 20, -u * 120 - 40, (i - 1) * 18 - Math.sin(ph2) * 20, -u * 120 - 70, (i - 1) * 18, -u * 120 - 100); g.stroke(); } g.globalAlpha = 1; },
  halo(p, lt) { FXK.rays({ ...p, n: 14, spread: 360, alpha: .35, color: "#ffd86a", len: p.r || 420 }, lt); glowAt(0, 0, (p.r || 420) * .7, "255,216,106", .45); },
  smoke(p, lt) { for (let i = 0; i < 9; i++) { const u = ((lt * .25 + i / 9) % 1), x = Math.sin(lt * .8 + i) * 30 * u + u * (p.drift || 60), y = -u * (p.h || 900), r2 = 40 + u * 140;
    g.globalAlpha = .35 * (1 - u); g.fillStyle = col(p.color || "#8e8e92"); g.beginPath(); g.arc(x, y, r2, 0, TAU); g.fill(); } g.globalAlpha = 1; },
  embers(p, lt) { const sd = seedOf(p.id || "em"); g.fillStyle = "#ffb347"; g.shadowColor = "#ff8a2a"; g.shadowBlur = 8; for (let i = 0; i < (p.n || 16); i++) { const u = ((lt * (.4 + rnd(sd + i) * .3) + rnd(sd + i + 9)) % 1);
    g.globalAlpha = 1 - u; g.beginPath(); g.arc(Math.sin(lt * 2 + i) * 40 + (rnd(sd + i * 3) - .5) * 120, -u * (p.h || 500), 4, 0, TAU); g.fill(); } g.globalAlpha = 1; g.shadowBlur = 0; },
  lines(p, lt) { const n = p.n || 4, L = p.len || 60, a0 = (p.angle ?? 180) * Math.PI / 180, k2 = eOut(cl(lt / .15)) * (1 - cl((lt - .5) / .3)); g.strokeStyle = col(p.color || "ink"); g.lineWidth = p.width || 9; g.lineCap = "round";
    for (let i = 0; i < n; i++) { const a = a0 + (i - (n - 1) / 2) * .35, r0 = p.r || 40; g.beginPath(); g.moveTo(Math.cos(a) * r0, Math.sin(a) * r0); g.lineTo(Math.cos(a) * (r0 + L * k2), Math.sin(a) * (r0 + L * k2)); g.stroke(); } },
  shiver(p, lt) { FXK.lines({ ...p, n: 3, len: 40 }, (lt % .5)); },
  lightning(p, lt) { const L = p.len || 900, sd = seedOf(p.id || "lt") + Math.floor(lt * 12); if (lt > .45) return; g.strokeStyle = "#f4f2ff"; g.shadowColor = "#b9b4ff"; g.shadowBlur = 24; g.lineWidth = 9; g.beginPath(); g.moveTo(0, 0);
    let x = 0; for (let i = 1; i <= 9; i++) { x += (rnd(sd + i) - .5) * 140; g.lineTo(x, i * L / 9); } g.stroke(); g.shadowBlur = 0;
    if (lt < .08) { g.save(); g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = "rgba(255,255,255,.55)"; g.fillRect(0, 0, CW, CH); g.restore(); } },
  sparkle(p, lt) { const sd = seedOf(p.id || "sp"); g.fillStyle = col(p.color || "#fff6c8"); for (let i = 0; i < (p.n || 8); i++) { const u = (lt * 1.5 + rnd(sd + i)) % 1, s = 18 * Math.sin(u * Math.PI);
    g.save(); g.translate((rnd(sd + i * 3) - .5) * (p.spread || 400), (rnd(sd + i * 5) - .5) * (p.spread || 400) * .7); g.beginPath(); g.moveTo(0, -s); g.lineTo(s * .25, 0); g.lineTo(0, s); g.lineTo(-s * .25, 0); g.closePath(); g.fill();
    g.beginPath(); g.moveTo(-s, 0); g.lineTo(0, s * .25); g.lineTo(s, 0); g.lineTo(0, -s * .25); g.closePath(); g.fill(); g.restore(); } },
  speedlines(p, lt) { const sd = seedOf(p.id || "sl"); g.strokeStyle = col(p.color || "rgba(255,255,255,.7)"); g.lineWidth = 4; for (let i = 0; i < (p.n || 14); i++) { const y = (rnd(sd + i) - .5) * (p.h || 1200), x = ((lt * 2400 + rnd(sd + i * 3) * 3000) % 3000) - 1500;
    g.beginPath(); g.moveTo(x * (p.dir ?? -1), y); g.lineTo(x * (p.dir ?? -1) + 260 * (p.dir ?? -1) * -1, y); g.stroke(); } },
  whiteout(p, lt) { const u = eIn(cl(lt / (p.dur || .8))); g.save(); g.globalCompositeOperation = "lighter"; const R = 200 + u * 2600, gr = g.createRadialGradient(0, 0, 0, 0, 0, R); gr.addColorStop(0, `rgba(255,252,240,${u})`); gr.addColorStop(.6, `rgba(255,252,240,${u * .8})`); gr.addColorStop(1, "rgba(255,252,240,0)");
    g.fillStyle = gr; g.fillRect(-R, -R, R * 2, R * 2); g.restore(); },
  splash(p, lt) { const c = col(p.color || "accent"), sd = seedOf(p.id || "spl"), k2 = eOut(cl(lt / .3)); g.strokeStyle = c; g.lineCap = "round"; g.lineWidth = 18;
    for (let i = 0; i < 3; i++) { const pts2 = []; for (let j = 0; j < 6; j++) pts2.push([(rnd(sd + i * 9 + j) - .5) * 260, (rnd(sd + i * 7 + j + 2) - .5) * 160]); partial(smoothPts(pts2), k2); }
    g.fillStyle = c; for (let i = 0; i < 16; i++) { const a = rnd(sd + i) * TAU, v = 200 + rnd(sd + i + 40) * 300; g.beginPath(); g.arc(Math.cos(a) * v * k2, Math.sin(a) * v * k2 + 120 * lt * lt, 6 + rnd(i) * 8, 0, TAU); g.fill(); } },
  dots(p, lt) { const to = p.to || [0, 0]; g.fillStyle = col(p.color || "#ffffff"); for (let i = 0; i < 3; i++) { const u = (i + 1) / 4; g.beginPath(); g.arc(lerp(0, to[0] - (p.x ?? 540), u), lerp(0, to[1] - (p.y ?? 960), u), (p.size || 26) * (1 - i * .25), 0, TAU); g.fill(); } },
};
function smoothPts(P0) { const out = []; for (let i = 0; i < P0.length - 1; i++) { const a = P0[i], b = P0[i + 1]; for (let k = 0; k < 6; k++) { const u = k / 6, a0 = P0[Math.max(0, i - 1)], b1 = P0[Math.min(P0.length - 1, i + 2)];
  const u2 = u * u, u3 = u2 * u; out.push([.5 * ((2 * a[0]) + (-a0[0] + b[0]) * u + (2 * a0[0] - 5 * a[0] + 4 * b[0] - b1[0]) * u2 + (-a0[0] + 3 * a[0] - 3 * b[0] + b1[0]) * u3),
  .5 * ((2 * a[1]) + (-a0[1] + b[1]) * u + (2 * a0[1] - 5 * a[1] + 4 * b[1] - b1[1]) * u2 + (-a0[1] + 3 * a[1] - 3 * b[1] + b1[1]) * u3)]); } } out.push(P0[P0.length - 1]); return out; }
for (const k in PX) PROPS[k] = PX[k];
PROPS.fx = (p, k, lt) => { const f = FXK[p.kind || p.name]; if (f) f(p, lt); };
for (const k in FXK) if (!PROPS[k]) PROPS[k] = (p, k2, lt) => FXK[k](p, lt);
const PHONE0 = PROPS.phone;                            // "down": true | "down_t": "@word" = the phone lying face down (from that word on)
PROPS.phone = (p, k, lt, A) => { if (!(p.down === true || (p.down_t !== undefined && CURT >= p.down_t))) return PHONE0(p, k, lt, A); const s = p.size || 220; g.fillStyle = "#2b2b30"; rr(-s * .55, -s * .1, s * 1.1, s * .2, s * .06); g.fill(); g.strokeStyle = shade("#2b2b30", .3); g.lineWidth = 3; g.stroke(); };
const CROSS0 = PROPS.cross;
PROPS.cross = (p, k, lt, A) => { if (p.style !== "brush") return CROSS0(p, k, lt, A); brushX((p.size || 200) / 2, cl(lt / .45), p.color || "red"); };
const CHECK0 = PROPS.check;
PROPS.check = (p, k, lt, A) => { const s = (p.size || 200) / 2, c = p.color || "accent";
  if (p.ring) { stroke(c, 6); g.beginPath(); g.ellipse(0, s * .55, s * 1.1, s * .3, 0, 0, TAU * eOut(cl(lt / .3))); g.stroke(); }
  if (p.float) g.translate(0, -eOut(cl(lt / .6)) * s * .8);
  stroke(c, p.width || 34); partial([[-s, 0], [-s * .3, s * .65], [s, -s * .7]], eOut(cl(lt / .35))); };
const RING0 = PROPS.ring;
PROPS.ring = (p, k, lt, A) => { if (p.style !== "brush") return RING0(p, k, lt, A);
  const s = (p.size || 600) / 2, ry = s * (p.flat ?? .2), half = p._half, k2 = eOut(cl(lt / (p.draw || .4))), c = col(p.color || "accent");   // a tapered brush ellipse around a figure
  g.save(); g.rotate(-.08); g.fillStyle = c; const a0 = -Math.PI * .1, a1 = a0 + TAU * .92 * k2;
  for (let a = a0; a < a1; a += .03) { const front = Math.sin(a) > 0; if (half === "back" && front || half === "front" && !front) continue; const w = 4 + 18 * Math.sin(cl((a - a0) / (TAU * .92)) * Math.PI);
    g.beginPath(); g.arc(Math.cos(a) * s, Math.sin(a) * ry, w / 2, 0, TAU); g.fill(); }
  if (half !== "back" && k2 >= 1) for (let i = 0; i < (p.specks ?? 5); i++) { g.beginPath(); g.arc(Math.cos(a1 + .3 + i * .15) * s * (1.05 + i * .03), Math.sin(a1 + .3 + i * .15) * ry - i * 8, 5 - i * .6, 0, TAU); g.fill(); }
  g.restore(); };
const BUBBLE0 = PROPS.bubble;
PROPS.bubble = (p, k, lt, A) => { if (p.style === "flat") { const s = p.size || 90, w = s * 1.9, h2 = s * 1.15; g.fillStyle = col(p.color || "accent"); rr(-w / 2, -h2 / 2, w, h2, h2 * .18); g.fill();
    g.beginPath(); g.moveTo(-w * .32, h2 / 2 - 2); g.lineTo(-w * .42, h2 / 2 + s * .35); g.lineTo(-w * .14, h2 / 2 - 2); g.closePath(); g.fill(); return; }
  if (p.text === undefined && !p.icon) p = { ...p, text: "" }; BUBBLE0(p, k, lt, A); };
for (const k of ["katana", "abacus", "scroll", "brush", "sack", "fan", "lantern", "mummy", "jar", "gladius", "shield", "desk", "cart", "mug", "notebook", "pen", "table", "chair",
  "cage", "envelope", "document", "frame", "paper_stack", "spear", "spears", "club", "meat", "bone", "boulder", "strawbed", "torch", "fire", "lightpen", "glass", "cat"]) POP.add(k);

// ------------------------------------------------------------------ era pack props (2026-11-17, Persia video)
// horse: {"type": "horse", x, y = the ground under its hooves, size = body length (~700), color, mane, saddle, gallop: true | speed,
//   armor: "<colour>" (a cataphract blanket), flip: true = facing left}. A rider = a fig with act "sit" at y = horse y - .715 * size
//   (x +- 20); to ride along, give the fig's "sit" act "to" + "dur" and the horse "move": {"to", "t", "dur", "ease": "linear"}.
// throne: {"type": "throne", x, y = ground, size, color}; carpet: {"type": "carpet", x, y, size, color}; cylinder: the clay Cyrus cylinder
// (size = length); old_coin: an old silver coin with a crowned bust (size, color) - "coin" stays the gold money coin (engine.js, money rain /
// pipes, bubble / hand icons); peacock_throne: a jewelled gold throne with a peacock fan.
PX.horse = (p) => {
  const s = p.size || 700, c = col(p.color || "#8a5a3a"), mane = col(p.mane || "#2b1d12"), dk = shade(c, -.22), t = CURT;
  const run = p.gallop ? (p.gallop === true ? 2.6 : p.gallop) : 0, ph = t * run * TAU, bob = run ? Math.abs(Math.sin(ph)) * s * .025 : 0;
  g.save(); g.translate(0, -bob); g.lineJoin = "round"; g.lineCap = "round";
  const leg = (hx, hy, a1, a2, colr) => {                // thigh + shin with a hoof, angles in rad from straight down
    const k1 = [hx + Math.sin(a1) * s * .27, hy + Math.cos(a1) * s * .27], k2 = [k1[0] + Math.sin(a2) * s * .29, k1[1] + Math.cos(a2) * s * .29];
    g.strokeStyle = INK; g.lineWidth = s * .075 + OLP * 2; g.beginPath(); g.moveTo(hx, hy); g.lineTo(...k1); g.lineTo(...k2); g.stroke();
    g.strokeStyle = colr; g.lineWidth = s * .075; g.stroke();
    g.fillStyle = "#2a2422"; g.beginPath(); g.roundRect(k2[0] - s * .045, k2[1] - s * .02, s * .09, s * .045, s * .012); g.fill(); g.strokeStyle = INK; g.lineWidth = OLP; g.stroke();
  };
  const sw = run ? .55 : 0, A = Math.sin(ph) * sw, B = Math.sin(ph + Math.PI) * sw;
  leg(-s * .3, -s * .58, A * .8 + .05, A * 1.1 - .05 + (run ? -.3 * Math.max(0, Math.cos(ph)) : 0), dk);
  leg(s * .27, -s * .58, B * .8, B * .9 + (run ? .35 * Math.max(0, Math.cos(ph + Math.PI)) : 0), dk);
  g.fillStyle = mane; g.strokeStyle = INK; g.lineWidth = OLP;                       // tail
  g.beginPath(); g.moveTo(-s * .44, -s * .78); g.quadraticCurveTo(-s * .7, -s * .7 + Math.sin(ph) * s * .03, -s * .66, -s * .38); g.quadraticCurveTo(-s * .58, -s * .58, -s * .42, -s * .68); g.closePath(); g.fill(); g.stroke();
  g.fillStyle = c; g.beginPath(); g.ellipse(0, -s * .72, s * .45, s * .18, 0, 0, TAU); g.fill(); g.stroke();            // body
  g.fillStyle = mane; g.beginPath(); g.moveTo(s * .2, -s * .84); g.quadraticCurveTo(s * .3, -s * 1.08, s * .5, -s * 1.24); g.lineTo(s * .58, -s * 1.2); g.quadraticCurveTo(s * .4, -s * 1.02, s * .3, -s * .82); g.closePath(); g.fill(); g.stroke();   // mane (behind the neck edge)
  g.fillStyle = c; g.beginPath(); g.moveTo(s * .24, -s * .82); g.quadraticCurveTo(s * .34, -s * 1.05, s * .55, -s * 1.2); g.lineTo(s * .68, -s * 1.1); g.quadraticCurveTo(s * .56, -s * .86, s * .47, -s * .62); g.closePath(); g.fill(); g.stroke();   // neck
  g.save(); g.translate(s * .7, -s * 1.02); g.rotate(1.05); g.beginPath(); g.ellipse(s * .04, 0, s * .17, s * .075, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = INK; g.beginPath(); g.arc(s * .17, s * .02, s * .012, 0, TAU); g.fill(); g.restore();                                                // head + nostril
  g.fillStyle = c; g.beginPath(); g.moveTo(s * .58, -s * 1.17); g.lineTo(s * .6, -s * 1.29); g.lineTo(s * .66, -s * 1.15); g.closePath(); g.fill(); g.stroke();               // ear
  g.fillStyle = INK; g.beginPath(); g.arc(s * .69, -s * 1.08, s * .014, 0, TAU); g.fill();                                                             // eye
  if (p.armor) { g.fillStyle = col(p.armor); g.beginPath(); g.ellipse(0, -s * .7, s * .43, s * .17, 0, Math.PI * .02, Math.PI * .98); g.closePath(); g.fill(); g.stroke();
    g.save(); g.clip(); g.fillStyle = shade(p.armor, -.3); for (let x = -s * .45; x < s * .45; x += s * .06) for (let y = -s * .7; y < -s * .5; y += s * .05) { g.beginPath(); g.arc(x + ((y / s * 20) % 2 ? s * .03 : 0), y, s * .018, 0, Math.PI); g.fill(); } g.restore(); }
  g.fillStyle = col(p.saddle || "#a7423a"); g.beginPath(); g.roundRect(-s * .16, -s * .92, s * .3, s * .2, s * .03); g.fill(); g.stroke();                    // saddle cloth
  g.fillStyle = "#d6a83c"; g.fillRect(-s * .16, -s * .76, s * .3, s * .025);
  leg(-s * .26, -s * .6, B * .8 - .05, B * 1.1 + (run ? -.3 * Math.max(0, Math.cos(ph + Math.PI)) : 0), c);
  leg(s * .3, -s * .6, A * .8, A * .9 + (run ? .35 * Math.max(0, Math.cos(ph)) : 0), c);
  g.restore();
};
PX.throne = (p) => {
  const s = p.size || 520, c = col(p.color || "#d6a83c"), cl2 = col(p.cloth || "#7d2e33");
  cel(shade(c, -.1), -s * .5, -s * .14, s, s * .14, 6);                                   // step
  cel(c, -s * .36, -s * 1.15, s * .1, s * 1.0, 6); cel(c, s * .26, -s * 1.15, s * .1, s * 1.0, 6);   // back posts
  cel(c, -s * .36, -s * 1.12, s * .72, s * .16, 8);                                        // top rail
  cel(cl2, -s * .3, -s * .96, s * .6, s * .5, 4);                                          // back cushion
  cel(c, -s * .42, -s * .5, s * .84, s * .14, 6); cel(cl2, -s * .38, -s * .58, s * .76, s * .1, 6);   // seat
  cel(c, -s * .4, -s * .36, s * .08, s * .22, 3); cel(c, s * .32, -s * .36, s * .08, s * .22, 3);    // legs
  g.fillStyle = col(c); g.strokeStyle = INK; g.lineWidth = OLP; for (const x of [-.31, .31]) { g.beginPath(); g.arc(x * s, -s * 1.2, s * .06, 0, TAU); g.fill(); g.stroke(); }
};
PX.peacock_throne = (p) => {
  const s = p.size || 560;
  g.strokeStyle = INK; g.lineWidth = OLP;
  for (let i = 0; i < 9; i++) { const a = -Math.PI * (.12 + .76 * i / 8), x = Math.cos(a) * s * .62, y = -s * .7 + Math.sin(a) * s * .55;      // the fan
    g.fillStyle = "#2f8a7a"; g.beginPath(); g.ellipse(x, y, s * .1, s * .2, a + Math.PI / 2, 0, TAU); g.fill(); g.stroke();
    g.fillStyle = "#2f6db5"; g.beginPath(); g.arc(x + Math.cos(a) * s * .05, y + Math.sin(a) * s * .05, s * .045, 0, TAU); g.fill(); g.stroke(); }
  PX.throne({ size: s * .9, color: "#e2b84a", cloth: "#2f6db5" });
  for (const [x, y, cc] of [[-.25, -.7, "#c0262b"], [0, -.82, "#2f9a5a"], [.25, -.7, "#c0262b"], [0, -.55, "#f4efe4"]]) { g.fillStyle = cc; g.beginPath(); g.arc(x * s, y * s, s * .03, 0, TAU); g.fill(); g.stroke(); }
};
PX.carpet = (p) => {
  const s = p.size || 700, w = s, hh = s * .32, c = col(p.color || "#9c2f2f");
  g.save(); g.transform(1, 0, -.35, 1, 0, 0); g.beginPath(); g.rect(-w / 2, -hh / 2, w, hh); g.fillStyle = c; g.fill(); g.strokeStyle = INK; g.lineWidth = OLP; g.stroke();
  g.strokeStyle = "#d6a83c"; g.lineWidth = s * .018; g.strokeRect(-w / 2 + s * .04, -hh / 2 + s * .04, w - s * .08, hh - s * .08);
  g.fillStyle = "#1f3d88"; g.beginPath(); g.ellipse(0, 0, w * .2, hh * .26, 0, 0, TAU); g.fill(); g.fillStyle = "#d6a83c"; g.beginPath(); g.ellipse(0, 0, w * .07, hh * .1, 0, 0, TAU); g.fill(); g.restore();
};
PX.cylinder = (p) => {
  const s = p.size || 260, c = "#c9a77a";
  g.save(); g.rotate(p.angle || -.08); g.beginPath(); g.roundRect(-s / 2, -s * .2, s, s * .4, s * .2); pathFill(c);
  g.save(); g.clip(); g.fillStyle = shade(c, -.2); g.fillRect(-s / 2, s * .08, s, s * .14); g.strokeStyle = shade(c, -.4); g.lineWidth = Math.max(1.5, s * .008);
  for (let row = 0; row < 5; row++) for (let i = 0; i < 16; i++) { const x = -s * .44 + i * s * .055, y = -s * .13 + row * s * .055; g.beginPath(); g.moveTo(x, y); g.lineTo(x + s * .02, y + s * .015); g.moveTo(x + s * .01, y); g.lineTo(x + s * .01, y + s * .025); g.stroke(); }
  g.restore(); g.beginPath(); g.ellipse(s / 2 - s * .02, 0, s * .05, s * .2, 0, 0, TAU); pathFill(shade(c, .08)); g.restore();
};
PX.old_coin = (p) => {
  const s = p.size || 220, c = col(p.color || "#c9ced6");
  g.beginPath(); g.arc(0, 0, s / 2, 0, TAU); pathFill(c); g.strokeStyle = shade(c, -.35); g.lineWidth = s * .03; g.beginPath(); g.arc(0, 0, s * .42, 0, TAU); g.stroke();
  g.fillStyle = shade(c, -.28); g.beginPath(); g.arc(-s * .02, -s * .02, s * .16, 0, TAU); g.fill();                  // the crowned bust in profile
  g.beginPath(); g.moveTo(-s * .18, -s * .12); g.lineTo(-s * .16, -s * .3); g.lineTo(-s * .08, -s * .2); g.lineTo(0, -s * .32); g.lineTo(.08 * s, -s * .2); g.lineTo(.16 * s, -s * .3); g.lineTo(.17 * s, -s * .12); g.closePath(); g.fill();
  g.beginPath(); g.moveTo(-s * .2, s * .3); g.quadraticCurveTo(-s * .02, s * .08, s * .2, s * .3); g.closePath(); g.fill();
  g.fillStyle = "rgba(255,255,255,.35)"; g.beginPath(); g.ellipse(-s * .22, -s * .22, s * .08, s * .04, -.6, 0, TAU); g.fill();
};
PX.yurt = (p) => {
  const s = p.size || 520, c = col(p.color || "#efe6d2");
  cel(c, -s * .5, -s * .45, s, s * .45, 6);
  g.beginPath(); g.moveTo(-s * .54, -s * .44); g.quadraticCurveTo(0, -s * 1.0, s * .54, -s * .44); g.closePath(); pathFill(shade(c, -.04));
  g.strokeStyle = "#a7423a"; g.lineWidth = s * .03; g.beginPath(); g.moveTo(-s * .5, -s * .3); g.lineTo(s * .5, -s * .3); g.stroke();
  cel("#c0262b", -s * .1, -s * .32, s * .2, s * .32, 3); g.fillStyle = "#d6a83c"; g.fillRect(-s * .1, -s * .33, s * .2, s * .03);
  g.beginPath(); g.ellipse(0, -s * .72, s * .1, s * .03, 0, 0, TAU); pathFill("#6b4a35");
};
PX.tug = (p) => {                                      // a steppe banner: a pole with horse-tail plumes
  const s = p.size || 600; g.strokeStyle = INK; g.lineWidth = s * .022 + OLP * 2; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, -s); g.stroke(); g.strokeStyle = "#7a5a34"; g.lineWidth = s * .022; g.stroke();
  const sw = Math.sin(CURT * 2.5) * s * .03; g.fillStyle = col(p.color || "#f1ebd6");
  for (let i = 0; i < 5; i++) { g.beginPath(); g.moveTo(-s * .02, -s * .9); g.quadraticCurveTo(-s * .1 + i * s * .04 + sw, -s * .75, -s * .12 + i * s * .06 + sw, -s * .55); g.lineTo(-s * .06 + i * s * .06 + sw, -s * .56); g.quadraticCurveTo(-s * .02 + i * s * .03, -s * .76, s * .02, -s * .9); g.closePath(); pathFill(p.color || "#f1ebd6"); }
  g.beginPath(); g.moveTo(-s * .05, -s); g.lineTo(0, -s * 1.12); g.lineTo(s * .05, -s); g.closePath(); pathFill("#d6a83c");
};
PX.skulls = (p) => {                                   // a tower of skulls (Timur) - drawn simply, no gore
  const s = p.size || 420, rows = 6;
  for (let r2 = 0; r2 < rows; r2++) { const n = rows - r2, w = s * .16; for (let i = 0; i < n; i++) { const x = (i - (n - 1) / 2) * w, y = -w * .5 - r2 * w * .82;
    g.beginPath(); g.arc(x, y, w * .45, 0, TAU); pathFill("#e9e2d0"); g.fillStyle = "#3a3330"; g.beginPath(); g.arc(x - w * .15, y, w * .1, 0, TAU); g.arc(x + w * .15, y, w * .1, 0, TAU); g.fill(); } }
};
for (const k of ["throne", "peacock_throne", "carpet", "cylinder", "old_coin", "yurt", "tug", "skulls"]) { PROPS[k] = PX[k]; POP.add(k); }
PROPS.horse = PX.horse;

PX.cauldron = (p) => {                                 // the Janissaries' big soup kettle (kazan); "beat": true = a spoon striking it
  const s = p.size || 360, c = p.color || "#3a3532";
  g.beginPath(); g.moveTo(-s * .5, -s * .45); g.quadraticCurveTo(-s * .55, s * .1, -s * .25, s * .25); g.lineTo(s * .25, s * .25); g.quadraticCurveTo(s * .55, s * .1, s * .5, -s * .45); g.closePath(); pathFill(c);
  g.beginPath(); g.ellipse(0, -s * .45, s * .52, s * .1, 0, 0, TAU); pathFill(shade(c, .15));
  g.fillStyle = "rgba(255,255,255,.18)"; g.beginPath(); g.ellipse(-s * .25, -s * .15, s * .06, s * .2, .2, 0, TAU); g.fill();
  for (const sx of [-1, 1]) { g.strokeStyle = INK; g.lineWidth = OLP * 2.5; g.beginPath(); g.arc(sx * s * .55, -s * .32, s * .08, -Math.PI / 2, Math.PI / 2, sx < 0); g.stroke(); }
  if (p.beat) { const k = Math.abs(Math.sin(CURT * 9)); g.save(); g.translate(s * .35, -s * .7); g.rotate(-.6 - k * .5); g.strokeStyle = "#7a5a34"; g.lineWidth = s * .04; g.lineCap = "round"; g.beginPath(); g.moveTo(0, 0); g.lineTo(0, s * .45); g.stroke(); g.restore(); }
};
PROPS.cauldron = PX.cauldron; POP.add("cauldron");

// ------------------------------------------------------------------ ocean pack (2026-11-18: drawn sea-life looks)
// Drawn sea-life explainers (a member's reaped look: vector sea creatures on painted underwater backdrops). Everything drawn in code.
// Sets (PSETS, painted in SCREEN space behind the world):
//   "ocean"  {"tint": "blue"|"deep"|"dark"|"green"|"red"|"abyss"|"night", "rays": true, "surface": false | y px, "sky": [top, bottom], "floor": "none"|"silt"|"sponges"|"reef",
//             "school": n small fish far away, "light": 1}
//   "shore"  {"pal": "sand"|"green"|"dusk"|"sky", "trees": [x px, ...], "tree": "conifer"|"palm", "sun": [x, y] | false, "moon": [x, y]}
//   "coast"  top-down coast: sand above, layered waves, deep water below ({"y": px of the sand line})
// World items (move with the camera): {"type": "creature", "kind": "shark"|"orca"|"ichthyo"|"whale"|"armored"|"longfish"|"ammonite"|"school",
//   "x", "y", "size" (length px), "dir": 1 | -1 (faces right | left), "vx" (px/s drift), "angle" (deg), "mouth": "open" | {"t": "@word"} (a bite),
//   "eye": "glow", "sil": true (dark silhouette), "alpha", "colors": {"top", "belly", "fin"}, "scars": false, "n" + "spread" (school)}
//   {"type": "crown", "size", "text": "KING?", "cracked", "glow"}  a gold crown badge over a creature
//   {"type": "xmark", "size"}  a red hand-drawn X drawn on stroke by stroke;  {"type": "hring", "w", "h", "color"}  a highlight loop drawn on
// Screen items (the OVER types below - "screen": true or not - px of the 1920x1080 frame, drawn over the world, never pushed by the camera;
//   any other item keeps its own keys, so a phone's "screen" colour still draws the phone in the world):
//   namelabel {text, x, y, size 40}   sizebar {x1, x2, y, label}   kw {text "almost *NOTHING.*", y, hot "orange"|"red", size; "wt" = word times}
//   period {kicker, title, sub, icon, y}   score {vals [r, s, d], focus 0|1|2, seq}   tracker {vals [r, s, d]}   verdict {icon check|skull|crown, text}
//   depth {value m, from m, max 1200}   map {shape islands|pangaea|split|world, label, ice}   dial {from deg, to deg, wedge} (a plain hub, never a logo)
const RW = "RalewayX, 'Segoe UI', sans-serif", MW = "MontX, 'Segoe UI', sans-serif";
const OC = { ink: "#161c22", orange: "#f5b046", red: "#e65a4c", label: "#dde2e6", rule: "#c99a4a", teal: "#2b9a8b" };
const OTINT = { blue: ["#3f8193", "#1c4b5d", "#071820"], deep: ["#24505f", "#123444", "#050f15"], dark: ["#16303c", "#0c1f29", "#04090d"],
  green: ["#4b8b7d", "#245650", "#0a1d1b"], red: ["#7a4044", "#432026", "#150709"], abyss: ["#241b17", "#140f0d", "#070505"] };
function scr(fn) { const T0 = g.getTransform(); g.setTransform(1, 0, 0, 1, 0, 0); try { fn(); } finally { g.setTransform(T0); } }
function oceanBG(o) {
  const tn = OTINT[o.tint || "blue"] || OTINT.blue, gr = g.createLinearGradient(0, 0, 0, CH);
  gr.addColorStop(0, tn[0]); gr.addColorStop(.5, tn[1]); gr.addColorStop(1, tn[2]); g.fillStyle = gr; g.fillRect(0, 0, CW, CH);
  const px = (CAM.x - 540) * .06;
  if (o.rays !== false) {                                // soft slanted light shafts from the surface, swaying slowly
    g.save(); g.globalCompositeOperation = "lighter"; const L = o.light ?? 1;
    for (let i = 0; i < 9; i++) { const x0 = -200 + i * 270 + rnd(i * 7) * 120 - px + Math.sin(CURT * .25 + i) * 18, w = 70 + rnd(i * 3) * 170, sl = 120 + rnd(i * 5) * 90;
      const a = (.05 + rnd(i * 11) * .07) * L, rg = g.createLinearGradient(0, 0, 0, CH * .85); rg.addColorStop(0, `rgba(170,225,235,${a})`); rg.addColorStop(1, "rgba(170,225,235,0)");
      g.fillStyle = rg; g.beginPath(); g.moveTo(x0, -10); g.lineTo(x0 + w, -10); g.lineTo(x0 + w * 1.5 - sl, CH * .85); g.lineTo(x0 - sl, CH * .85); g.closePath(); g.fill(); }
    g.restore(); }
  if (o.surface !== undefined && o.surface !== false) {   // the water surface seen from below: a bright sky band + a glowing line
    const sy = o.surface === true ? 150 : o.surface, sg = g.createLinearGradient(0, 0, 0, sy);
    sg.addColorStop(0, (o.sky || [])[0] || "#d9eef2"); sg.addColorStop(1, (o.sky || [])[1] || "#a9d4dd"); g.fillStyle = sg; g.fillRect(0, 0, CW, sy);
    const wg = g.createLinearGradient(0, sy, 0, sy + 160); wg.addColorStop(0, "rgba(220,245,250,.55)"); wg.addColorStop(1, "rgba(220,245,250,0)"); g.fillStyle = wg; g.fillRect(0, sy, CW, 160);
    g.strokeStyle = "rgba(255,255,255,.35)"; g.lineWidth = 2; for (let j = 0; j < 4; j++) { g.beginPath(); for (let x = 0; x <= CW; x += 40) g.lineTo(x, sy + 14 + j * 16 + Math.sin(x * .02 + CURT * 1.5 + j) * 3); g.stroke(); } }
  if (o.school) for (let i = 0; i < o.school; i++) {     // a far school of small dark fish
    const x = 80 + rnd(i * 13) * 420 + Math.sin(CURT * .6 + i) * 8 + CURT * 6, y = 240 + rnd(i * 17) * 140; g.fillStyle = "rgba(20,45,58,.55)";
    g.beginPath(); g.ellipse(x, y, 18, 5, 0, 0, TAU); g.moveTo(x - 16, y); g.lineTo(x - 27, y - 6); g.lineTo(x - 27, y + 6); g.closePath(); g.fill(); }
  g.fillStyle = "rgba(190,225,235,.35)";                 // drifting specks
  for (let i = 0; i < 70; i++) { const x = ((rnd(i) * CW - px * 1.5 + CURT * (3 + rnd(i * 2) * 5)) % CW + CW) % CW, y = (rnd(i * 9) * CH - CURT * (4 + rnd(i * 4) * 6) + CH * 40) % CH;
    g.globalAlpha = .25 + rnd(i * 3) * .5; g.beginPath(); g.arc(x, y, 1.2 + rnd(i * 5) * 2.2, 0, TAU); g.fill(); }
  g.globalAlpha = 1;
  const fl = o.floor || "none";
  if (fl !== "none") { const fy = o.floor_y || 990; g.fillStyle = shade(tn[2], .08); g.fillRect(0, fy, CW, CH - fy);
    g.fillStyle = "rgba(0,0,0,.25)"; g.fillRect(0, fy, CW, 6);
    if (fl === "sponges") for (let i = 0; i < 16; i++) { const x = 40 + i * 122 + rnd(i) * 40, h = 40 + rnd(i * 3) * 70, w = 22 + rnd(i * 5) * 14;
      g.beginPath(); g.moveTo(x - w * .5, fy); g.lineTo(x - w * .7, fy - h); g.lineTo(x + w * .7, fy - h); g.lineTo(x + w * .5, fy); g.closePath(); g.fillStyle = "#7a5a3c"; g.fill(); g.strokeStyle = OC.ink; g.lineWidth = 3; g.stroke();
      g.beginPath(); g.ellipse(x, fy - h, w * .7, 5, 0, 0, TAU); g.fillStyle = "#4a3624"; g.fill(); g.stroke(); }
    if (fl === "reef") for (let i = 0; i < 6; i++) { const x = 120 + i * 320 + rnd(i * 2) * 80, c = ["#d4553f", "#e6a93a", "#c94a6a"][i % 3], h = 170 + rnd(i) * 90;
      g.strokeStyle = c; g.lineCap = "round"; g.lineWidth = 16; g.beginPath(); g.moveTo(x, fy); g.lineTo(x, fy - h);
      for (const [dx, dy] of [[-60, -h * .55], [55, -h * .7], [-30, -h * .95], [35, -h * 1.05]]) { g.moveTo(x, fy + dy * .45); g.lineTo(x + dx, fy + dy); } g.stroke();
      g.beginPath(); g.ellipse(x + 150, fy, 60, 34, 0, Math.PI, 0); g.fillStyle = ["#e7b36a", "#c98ab0", "#d9a07a"][i % 3]; g.fill(); g.strokeStyle = OC.ink; g.lineWidth = 3; g.stroke(); } }
  const vg = g.createRadialGradient(CW / 2, CH * .45, CH * .45, CW / 2, CH * .45, CH * 1.05); vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,.45)");
  g.fillStyle = vg; g.fillRect(0, 0, CW, CH);
}
PSETS.ocean = (G, b, o) => { scr(() => oceanBG(o)); };
const SHPAL = { sand: { sky: ["#f2c989", "#ecd4a4"], far: "#d9b47d", near: "#c9a16a", ground: "#d6ae74" }, green: { sky: ["#9ebfc4", "#d8e8e0"], far: "#9aa98b", near: "#738759", ground: "#4f5e39" },
  dusk: { sky: ["#6f6c8c", "#efa780"], far: "#a5928e", near: "#8a7c7a", ground: "#a18b7e" }, sky: { sky: ["#7fb6d3", "#e2f1f4"], far: "#9fb08f", near: "#6f8a5a", ground: "#5d7444" } };
function jag(y, amp, seed, step) { const P0 = []; for (let x = -40, i = 0; x <= CW + 160; x += step, i++) P0.push([x, y - (i % 2 ? amp * (.4 + rnd(seed + i) * .6) : rnd(seed + i * 3) * amp * .3)]); return P0; }
function ridge(P0, base, c) { g.beginPath(); g.moveTo(P0[0][0], base); for (const q of P0) g.lineTo(q[0], q[1]); g.lineTo(P0[P0.length - 1][0], base); g.closePath(); g.fillStyle = c; g.fill();
  g.strokeStyle = OC.ink; g.lineWidth = 2.5; g.beginPath(); P0.forEach((q, i) => i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1])); g.stroke(); }
function treeP(x, base, h, kind) {
  g.strokeStyle = OC.ink; g.lineWidth = 3;
  if (kind === "palm") { g.beginPath(); g.moveTo(x, base); g.quadraticCurveTo(x + 30, base - h * .5, x + 10, base - h); g.lineWidth = 16; g.strokeStyle = "#6e5236"; g.stroke();
    for (let i = 0; i < 6; i++) { const a = -Math.PI / 2 + (i - 2.5) * .55; g.beginPath(); g.moveTo(x + 10, base - h); g.quadraticCurveTo(x + 10 + Math.cos(a) * 90, base - h + Math.sin(a) * 60 - 20, x + 10 + Math.cos(a) * 160, base - h + Math.sin(a) * 40 + 60);
      g.lineWidth = 14; g.strokeStyle = "#3f6a35"; g.stroke(); } return; }
  g.fillStyle = "#6e4a30"; g.fillRect(x - 7, base - h, 14, h); g.strokeRect(x - 7, base - h, 14, h);
  for (let i = 0; i < 6; i++) { const y = base - h * .3 - i * h * .13, w = 150 - i * 18;
    for (const s of [-1, 1]) { g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + s * w * .6, y - 38, x + s * w, y); g.closePath(); g.fillStyle = i % 2 ? "#3d7a3a" : "#4b8a44"; g.fill(); g.stroke(); } }
}
PSETS.shore = (G, b, o) => { scr(() => {
  const P = SHPAL[o.pal || "sand"] || SHPAL.sand, sg = g.createLinearGradient(0, 0, 0, 650); sg.addColorStop(0, P.sky[0]); sg.addColorStop(1, P.sky[1]); g.fillStyle = sg; g.fillRect(0, 0, CW, CH);
  if (o.sun) { const [sx, sy] = o.sun, rg = g.createRadialGradient(sx, sy, 10, sx, sy, 160); rg.addColorStop(0, "rgba(255,250,220,.95)"); rg.addColorStop(1, "rgba(255,250,220,0)"); g.fillStyle = rg; g.fillRect(sx - 170, sy - 170, 340, 340); }
  if (o.moon) { const [mx, my] = o.moon; g.fillStyle = "#f3eedc"; g.beginPath(); g.arc(mx, my, 80, 0, TAU); g.fill(); g.fillStyle = "#cfc6ad"; for (const [dx, dy, r] of [[-25, -15, 16], [20, 20, 12], [28, -28, 8]]) { g.beginPath(); g.arc(mx + dx, my + dy, r, 0, TAU); g.fill(); } }
  ridge(jag(520, 70, 3, 150), 700, P.far); ridge(jag(610, 30, 9, 110), 700, P.near);
  g.fillStyle = P.ground; g.fillRect(0, 650, CW, 300); g.strokeStyle = OC.ink; g.lineWidth = 2.5; g.beginPath(); g.moveTo(0, 650); g.lineTo(CW, 650); g.stroke();
  for (const x of o.trees || []) treeP(x, o.tree === "palm" ? 700 : 765, o.tree === "palm" ? 330 : 520, o.tree);
  const wy = o.water ?? 905, wv = x => wy + Math.sin(x * .012 + CURT * 1.2) * 4, wg = g.createLinearGradient(0, wy, 0, CH); wg.addColorStop(0, "#2f7f96"); wg.addColorStop(1, "#16465a"); g.fillStyle = wg;
  g.beginPath(); g.moveTo(0, CH); for (let x = 0; x <= CW; x += 30) g.lineTo(x, wv(x)); g.lineTo(CW, CH); g.closePath(); g.fill();
  g.strokeStyle = "rgba(220,240,240,.8)"; g.lineWidth = 3; g.beginPath(); for (let x = 0; x <= CW; x += 30) g.lineTo(x, wv(x)); g.stroke();
  const vg = g.createRadialGradient(CW / 2, CH * .45, CH * .5, CW / 2, CH * .45, CH * 1.1); vg.addColorStop(0, "rgba(0,0,0,0)"); vg.addColorStop(1, "rgba(0,0,0,.35)"); g.fillStyle = vg; g.fillRect(0, 0, CW, CH);
}); };
PSETS.coast = (G, b, o) => { scr(() => {
  const sy = o.y ?? 230; g.fillStyle = "#1f5f73"; g.fillRect(0, 0, CW, CH); g.fillStyle = "#c9a76c"; g.fillRect(0, 0, CW, sy + 40);
  for (const [k, c] of [[0, "#2e8a92"], [1, "#24727f"], [2, "#1f5f73"]]) { g.fillStyle = c; g.beginPath(); g.moveTo(0, CH);
    for (let x = 0; x <= CW + 40; x += 40) g.lineTo(x, sy + k * 55 + Math.sin(x * .006 + k * 1.3 + CURT * .5) * 30); g.lineTo(CW, CH); g.closePath(); g.fill(); }
}); };
// ------------------------------------------------------------------ creatures: one fish-body generator + per-kind fins, faces, colours
const CREAT = {
  shark: { d: .12, a: 1.25, b: .8, bk: .92, top: "#56626c", belly: "#e8edef", fin: "#3e4952", gills: 5, teeth: 1, wave: 1, dorsal: "shark", tail: "shark", pect: "shark", eye: "small" },
  orca: { d: .125, a: 1.3, b: .8, bk: .95, chin: 1, top: "#15181c", belly: "#eef1f2", fin: "#121418", dorsal: "orca", tail: "fluke", pect: "paddle", eye: "patch" },
  ichthyo: { d: .12, a: 1.6, b: 1.1, bk: 1, snout: .26, top: "#5e7082", belly: "#d9d5c6", fin: "#2c3a48", teeth: 1, dorsal: "tri", tail: "lunate", pect: "flipper", eye: "big", scars: 1 },
  whale: { d: .16, a: .55, b: 1.0, bk: .9, top: "#5b6670", belly: "#8d969e", fin: "#3c454e", dorsal: "nub", tail: "fluke", pect: "paddle", eye: "small", blunt: 1, teeth: 1 },
  armored: { d: .17, a: .7, b: 1.2, bk: .9, top: "#7a6f62", belly: "#9a8f80", fin: "#3e352c", dorsal: "tri", tail: "shark", pect: "paddle", eye: "big", blunt: 1, plates: 1 },
  longfish: { d: .045, a: .9, b: .7, bk: 1, snout: .06, top: "#7d8a92", belly: "#b8c0c4", fin: "#4a555c", dorsal: "none", tail: "fluke", pect: "paddle", eye: "small", teeth: 1 },
};
const U0 = -.36, U1 = .5;
function bodyFn(pr) {                                   // half-depth (fraction of length) along u (tail -.36 .. nose .5)
  const pk = pr.a / (pr.a + pr.b), nrm = Math.pow(pk, pr.a) * Math.pow(1 - pk, pr.b);
  return u => { const x = (u - U0) / (U1 - U0); let f = Math.pow(Math.max(x, 0), pr.a) * Math.pow(Math.max(1 - x, 0), pr.b) / nrm;
    if (pr.blunt) f = Math.min(1, Math.pow(Math.max(x, 0), pr.a) / Math.pow(pk, pr.a)) * (x > .9 ? Math.sqrt(Math.max(0, (1 - x) / .1)) * .4 + .6 : 1);
    if (pr.snout && x > 1 - pr.snout * 1.4) { const s = (x - (1 - pr.snout * 1.4)) / (pr.snout * 1.4); f *= lerp(1, .12, Math.min(1, s * 1.6)); }
    return Math.max(f, x < .04 ? .16 : x > .95 ? .03 : .12) * pr.d; };
}
function bodyPath(L, pr) { const f = bodyFn(pr), N = 48, top = [], bot = [];
  for (let i = 0; i <= N; i++) { const u = lerp(U0, U1, i / N), h = f(u); top.push([u * L, -h * L]); bot.push([u * L, h * L * pr.bk]); }
  g.beginPath(); g.moveTo(...top[0]); for (const q of top.slice(1)) g.lineTo(...q); for (const q of bot.slice().reverse()) g.lineTo(...q); g.closePath(); }
function finP(P0, c, lw) { g.beginPath(); g.moveTo(P0[0][0], P0[0][1]); for (let i = 1; i < P0.length; i++) { const q = P0[i], q0 = P0[i - 1]; g.quadraticCurveTo(q0[0], q0[1], (q0[0] + q[0]) / 2, (q0[1] + q[1]) / 2); }
  g.lineTo(...P0[P0.length - 1]); g.closePath(); g.fillStyle = c; g.fill(); g.strokeStyle = OC.ink; g.lineWidth = lw; g.lineJoin = "round"; g.stroke(); }
function drawCreature(p, lt) {
  const pr = { ...(CREAT[p.kind] || CREAT.shark), ...(p.colors || {}) }, L = p.size || 900, T = CURT, lw = Math.max(2.5, L * .0035), sil = p.sil;   // an unknown kind: a shark (build warns)
  const C = k => sil ? (typeof sil === "string" ? sil : "#09141c") : pr[k];
  const sway = Math.sin(T * 2.4 + (p.x || 0)) * .09, bob = Math.sin(T * 1.3 + (p.x || 0) * .01) * L * .006;
  g.translate((p.vx || 0) * lt * (p.dir || 1), bob + (p.vy || 0) * lt); if (p.angle) g.rotate(p.angle * Math.PI / 180); if ((p.dir || 1) < 0) g.scale(-1, 1);
  if (p.alpha !== undefined) g.globalAlpha *= p.alpha;
  const f = bodyFn(pr), yT = u => -f(u) * L, yB = u => f(u) * L * pr.bk, d = pr.d;
  const pect = (dx, c) => { const u = .2, y0 = yB(u) * .7;
    if (pr.pect === "shark") finP([[u * L + dx, y0], [(u - .12) * L + dx, y0 + L * .02], [(u - .15) * L + dx, y0 + L * .24], [(u - .1) * L + dx, y0 + L * .25], [(u + .04) * L + dx, y0 + L * .02]], c, lw);
    else if (pr.pect === "flipper") finP([[u * L + dx, y0], [(u - .08) * L + dx, y0 + L * .02], [(u - .14) * L + dx, y0 + L * .13], [(u - .09) * L + dx, y0 + L * .14], [(u + .03) * L + dx, y0 + L * .01]], c, lw);
    else finP([[u * L + dx, y0], [(u - .07) * L + dx, y0 + L * .01], [(u - .1) * L + dx, y0 + L * .09], [(u - .03) * L + dx, y0 + L * .09], [(u + .03) * L + dx, y0]], c, lw); };
  pect(-L * .045, sil ? C("fin") : shade(pr.fin, -.25));                  // the far pectoral, behind the body
  if (pr.pect === "flipper") { g.save(); g.translate(-L * .42, 0); pect(0, sil ? C("fin") : shade(pr.fin, -.25)); g.restore(); }
  g.save(); g.translate(U0 * L + L * .01, 0); g.rotate(sway);             // the tail sways about the peduncle
  if (pr.tail === "shark") finP([[L * .01, -L * .025], [-L * .07, -L * .1], [-L * .15, -L * .24], [-L * .13, -L * .02], [-L * .1, L * .12], [-L * .055, L * .07], [L * .01, L * .02]], C("fin"), lw);
  else if (pr.tail === "lunate") finP([[L * .01, -L * .02], [-L * .1, -L * .2], [-L * .065, -L * .015], [-L * .1, L * .19], [L * .01, L * .02]], C("fin"), lw);
  else finP([[L * .01, -L * .018], [-L * .09, -L * .055], [-L * .14, -L * .035], [-L * .08, 0], [-L * .14, L * .035], [-L * .09, L * .055], [L * .01, L * .018]], C("fin"), lw);
  g.restore();
  const dp = { shark: [[.1, 0], [.04, -.19], [-.02, -.2], [-.08, 0]], orca: [[.05, 0], [-.02, -.32], [-.05, -.32], [-.12, 0]], tri: [[.06, 0], [-.02, -.13], [-.06, -.13], [-.1, 0]], nub: [[-.12, 0], [-.16, -.04], [-.2, 0]] }[pr.dorsal];
  if (dp) finP(dp.map(([u, v], i) => [u * L, i === 0 || i === dp.length - 1 ? yT(u) * .9 : yT(u) * .96 + v * L]), C("fin"), lw);
  if (pr.dorsal === "shark") { finP([[-.25 * L, yT(-.25) * .9], [-.27 * L, yT(-.27) - L * .04], [-.29 * L, yT(-.29) * .9]], C("fin"), lw);
    finP([[-.11 * L, yB(-.11) * .9], [-.15 * L, yB(-.15) + L * .055], [-.19 * L, yB(-.18) * .9]], C("fin"), lw); finP([[-.25 * L, yB(-.25) * .9], [-.27 * L, yB(-.27) + L * .045], [-.3 * L, yB(-.29) * .9]], C("fin"), lw); }
  bodyPath(L, pr); g.fillStyle = C("top"); g.fill();                      // body: top colour, countershaded belly, outline
  if (!sil) { g.save(); g.clip(); const bg = g.createLinearGradient(0, -d * L, 0, d * L); bg.addColorStop(0, shade(pr.top, .12)); bg.addColorStop(1, shade(pr.top, -.15)); g.fillStyle = bg; g.fillRect(-L, -L, 2 * L, 2 * L);
    g.beginPath(); g.moveTo(-L, L); for (let u = U0 - .02; u <= U1 + .02; u += .01) g.lineTo(u * L, (pr.wave ? .012 * Math.sin(u * 42) + .012 : pr.chin ? .012 + .05 * Math.sin(cl((.5 - u) / .55) * Math.PI / 2) : .02) * L); g.lineTo(L, L); g.closePath();
    g.fillStyle = pr.belly; g.fill();
    if (p.kind === "orca") { g.fillStyle = pr.belly; g.beginPath(); g.ellipse(.315 * L, -.047 * L, .05 * L, .016 * L, -.12, 0, TAU); g.fill();
      g.beginPath(); g.moveTo(-.04 * L, .03 * L); g.quadraticCurveTo(-.16 * L, .005 * L, -.24 * L, -.035 * L); g.quadraticCurveTo(-.2 * L, .03 * L, -.08 * L, .06 * L); g.closePath(); g.fill();
      g.fillStyle = "rgba(160,168,176,.45)"; g.beginPath(); g.ellipse(-.1 * L, -.085 * L, .07 * L, .018 * L, .08, 0, TAU); g.fill(); }
    g.restore();
    g.save(); g.strokeStyle = shade(pr.top, .45); g.lineWidth = lw * .5; g.globalAlpha *= .55;                // scars + lateral line
    if (p.scars !== false && (pr.gills || pr.scars)) { g.beginPath(); for (const [u0, v0, u1, v1] of [[.12, -.07, -.02, -.045], [.1, -.08, .02, -.06], [.04, -.075, -.05, -.05], [0, -.065, -.06, -.04]]) { g.moveTo(u0 * L, v0 * L); g.quadraticCurveTo((u0 + u1) / 2 * L, (v0 - .015) * L, u1 * L, v1 * L); } g.stroke(); }
    if (p.kind !== "orca") { g.beginPath(); g.moveTo(.22 * L, .006 * L); g.lineTo(-.28 * L, .01 * L); g.stroke(); } g.restore();
    if (pr.plates) { g.strokeStyle = OC.ink; g.lineWidth = lw * .8; for (let u = .25; u > -.3; u -= .085) { g.beginPath(); g.moveTo(u * L, yT(u) * .98); g.quadraticCurveTo((u - .02) * L, 0, u * L, yB(u) * .98); g.stroke(); } }
    if (pr.gills) { g.strokeStyle = OC.ink; g.lineWidth = lw * .75; for (let i = 0; i < pr.gills; i++) { const u = .3 - i * .018; g.beginPath(); g.moveTo(u * L, -.045 * L); g.lineTo((u - .004) * L, .045 * L); g.stroke(); } } }
  bodyPath(L, pr); g.strokeStyle = OC.ink; g.lineWidth = lw; g.lineJoin = "round"; g.stroke();
  pect(0, C("fin"));
  const eu = pr.snout ? .5 - pr.snout - .02 : pr.blunt ? .38 : .4, ey = pr.blunt ? -.05 * L : -.03 * L, ex = eu * L;   // face
  if (sil) { if (p.eye === "glow") eyeGlow(ex, ey, L); return; }
  if (p.eye === "glow") eyeGlow(ex, ey, L);
  else if (pr.eye === "big") { g.fillStyle = "#e8e2cf"; g.beginPath(); g.arc(ex, ey, L * .017, 0, TAU); g.fill(); g.strokeStyle = OC.ink; g.lineWidth = lw * .7; g.stroke();
    g.fillStyle = "#5a4a30"; g.beginPath(); g.arc(ex + L * .003, ey, L * .011, 0, TAU); g.fill(); g.fillStyle = "#0c0c0c"; g.beginPath(); g.arc(ex + L * .004, ey, L * .0055, 0, TAU); g.fill();
    g.lineWidth = lw * 1.2; g.beginPath(); g.moveTo(ex - L * .02, ey - L * .022); g.quadraticCurveTo(ex, ey - L * .03, ex + L * .02, ey - L * .016); g.stroke(); }
  else if (pr.eye !== "patch") { g.fillStyle = "#0c0f12"; g.beginPath(); g.arc(ex, ey, L * .0065, 0, TAU); g.fill(); g.strokeStyle = OC.ink; g.lineWidth = lw * .8; g.beginPath(); g.moveTo(ex - L * .014, ey - L * .014); g.lineTo(ex + L * .013, ey - L * .007); g.stroke(); }
  else { g.fillStyle = "#0c0f12"; g.beginPath(); g.arc(.4 * L, -.035 * L, L * .005, 0, TAU); g.fill(); }
  if (!pr.teeth) return;
  const mo = p.mouth === "open" ? 1 : p.mouth && typeof p.mouth.t === "number" ? eOut(cl((T - p.mouth.t) / .25)) * (p.mouth.dur ? cl((p.mouth.t + p.mouth.dur - T) / .2) : 1) : 0;
  const nx = (pr.snout ? .49 : pr.blunt ? .47 : .465) * L, ny = (pr.blunt ? .03 : .02) * L, hx = (pr.snout ? .5 - pr.snout - .03 : .33) * L, hy = .055 * L, ang = mo * .45;
  if (mo > .02) { const jx = hx + (nx - hx) * Math.cos(ang) - (ny - hy) * Math.sin(ang), jy = hy + (nx - hx) * Math.sin(ang) + (ny - hy) * Math.cos(ang);
    g.beginPath(); g.moveTo(nx, ny - L * .01); g.lineTo(hx, hy); g.lineTo(jx, jy); g.closePath(); g.fillStyle = "#8a1d25"; g.fill(); g.strokeStyle = OC.ink; g.lineWidth = lw; g.stroke();
    teeth(nx, ny - L * .01, hx, hy, L, 1); teeth(jx, jy, hx, hy, L, -1); }
  else { g.strokeStyle = OC.ink; g.lineWidth = lw * .8; g.beginPath(); g.moveTo(nx, ny); g.quadraticCurveTo((nx + hx) / 2, (ny + hy) / 2 + L * .006, hx, hy); g.stroke(); teeth(nx, ny, hx + (nx - hx) * .25, hy - L * .006, L, 1); }
}
function teeth(x0, y0, x1, y1, L, s) { const n = Math.max(6, Math.round(Math.hypot(x1 - x0, y1 - y0) / (L * .011))); g.fillStyle = "#f3ecd6"; g.strokeStyle = OC.ink; g.lineWidth = Math.max(1, L * .0013);
  g.beginPath(); for (let i = 0; i < n; i++) { const k0 = i / n, k1 = (i + 1) / n, ax = lerp(x0, x1, k0), ay = lerp(y0, y1, k0), bx = lerp(x0, x1, k1), by = lerp(y0, y1, k1);
    g.moveTo(ax, ay); g.lineTo((ax + bx) / 2, (ay + by) / 2 + s * L * .016); g.lineTo(bx, by); } g.fill(); g.stroke(); }
function eyeGlow(x, y, L) { const r = L * .03, rg = g.createRadialGradient(x, y, 0, x, y, r * 2.4); rg.addColorStop(0, "rgba(255,170,90,1)"); rg.addColorStop(.35, "rgba(240,90,40,.7)"); rg.addColorStop(1, "rgba(240,90,40,0)");
  g.fillStyle = rg; g.beginPath(); g.arc(x, y, r * 2.4, 0, TAU); g.fill(); g.fillStyle = "#fff1d0"; g.beginPath(); g.arc(x, y, r * .35, 0, TAU); g.fill(); }
function ammonite(s) { g.fillStyle = "#c98c4a"; g.strokeStyle = OC.ink; g.lineWidth = Math.max(2, s * .03); g.beginPath(); g.arc(0, 0, s * .5, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); for (let a = 0; a < 5.5 * Math.PI; a += .2) { const r = s * .5 * (1 - a / (6 * Math.PI)); g.lineTo(Math.cos(a) * r * .9, Math.sin(a) * r * .9); } g.stroke();
  g.strokeStyle = "#b88466"; g.lineWidth = s * .04; for (let i = 0; i < 4; i++) { g.beginPath(); g.moveTo(s * .45, s * (.05 + i * .04)); g.quadraticCurveTo(s * .65, s * (.1 + i * .05), s * .78 + Math.sin(CURT * 3 + i) * s * .03, s * (.02 + i * .07)); g.stroke(); } }
PROPS.creature = (p, k, lt) => {
  if (p.kind === "ammonite") { g.translate((p.vx || 0) * lt * (p.dir || 1), Math.sin(CURT * 1.5 + (p.x || 0)) * 6); if ((p.dir || 1) < 0) g.scale(-1, 1); ammonite(p.size || 80); return; }
  if (p.kind === "school") { const n = p.n || 14, sp = p.spread || 360; g.fillStyle = p.color || "#18303c";
    for (let i = 0; i < n; i++) { const x = (rnd(i * 7) - .5) * sp + (p.vx ?? 40) * lt * (p.dir || 1) + Math.sin(CURT * 2 + i) * 5, y = (rnd(i * 3) - .5) * sp * .35, s = (p.size || 30) * (.7 + rnd(i) * .5);
      g.save(); g.translate(x, y); if ((p.dir || 1) < 0) g.scale(-1, 1); g.beginPath(); g.ellipse(0, 0, s * .5, s * .15, 0, 0, TAU); g.moveTo(-s * .42, 0); g.lineTo(-s * .72, -s * .18); g.lineTo(-s * .72, s * .18); g.closePath(); g.fill(); g.restore(); } return; }
  drawCreature(p, lt);
};
function crownG(s, cracked) { const w = s, h = s * .58; g.save(); g.translate(0, -h * .1);
  g.beginPath(); g.moveTo(-w * .46, h * .3); g.lineTo(-w * .5, -h * .45); g.lineTo(-w * .22, -h * .05); g.lineTo(0, -h * .62); g.lineTo(w * .22, -h * .05); g.lineTo(w * .5, -h * .45); g.lineTo(w * .46, h * .3); g.closePath();
  const gg = g.createLinearGradient(0, -h * .6, 0, h * .3); gg.addColorStop(0, "#f7c95a"); gg.addColorStop(1, "#d99a2b"); g.fillStyle = gg; g.fill(); g.strokeStyle = "#3a2510"; g.lineWidth = s * .045; g.lineJoin = "round"; g.stroke();
  g.beginPath(); g.rect(-w * .46, h * .3, w * .92, h * .16); g.fillStyle = "#c98a2a"; g.fill(); g.stroke();
  for (const [x, y] of [[-w * .5, -h * .45], [0, -h * .62], [w * .5, -h * .45]]) { g.beginPath(); g.arc(x, y - s * .03, s * .045, 0, TAU); g.fillStyle = "#f7c95a"; g.fill(); g.stroke(); }
  for (const [x, c] of [[-w * .22, "#d9443b"], [0, "#3a86d0"], [w * .22, "#d9443b"]]) { g.beginPath(); g.arc(x, h * .12, s * .05, 0, TAU); g.fillStyle = c; g.fill(); }
  if (cracked) { g.strokeStyle = "#3a2510"; g.lineWidth = s * .03; g.beginPath(); g.moveTo(0, -h * .6); g.lineTo(-w * .05, -h * .2); g.lineTo(w * .04, 0); g.lineTo(-w * .02, h * .46); g.stroke(); }
  g.restore(); }
PROPS.crown = (p, k, lt) => { const s = p.size || 140, u = cl(lt / .35); g.globalAlpha *= eOut(u); g.translate(0, (1 - eOut(u)) * 20);
  if (p.glow) { const rg = g.createRadialGradient(0, 0, 0, 0, 0, s * .8); rg.addColorStop(0, "rgba(245,180,70,.35)"); rg.addColorStop(1, "rgba(245,180,70,0)"); g.fillStyle = rg; g.beginPath(); g.arc(0, 0, s * .8, 0, TAU); g.fill(); }
  crownG(s, p.cracked); if (p.text) { g.font = `800 ${p.text_size || 64}px ${RW}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = OC.orange; g.shadowColor = "rgba(0,0,0,.35)"; g.shadowBlur = 10; g.fillText(p.text, 0, s * .62); } };
PROPS.xmark = (p, k, lt) => { const s = (p.size || 160) / 2; g.strokeStyle = p.color || "#e2564a"; g.lineCap = "round"; g.lineWidth = s * .07;
  [[[-s, -s], [s, s]], [[s, -s], [-s, s]]].forEach(([a, b2], i) => { const u = eOut(cl((lt - i * .18) / .2)); if (u <= 0) return; g.beginPath(); g.moveTo(...a); g.lineTo(lerp(a[0], b2[0], u), lerp(a[1], b2[1], u)); g.stroke(); }); };
PROPS.hring = (p, k, lt) => { const w = (p.w || 300) / 2, h = (p.h || 120) / 2, u = eIO(cl(lt / .55)); g.strokeStyle = p.color || "#e8c75a"; g.lineWidth = p.width || 5; g.lineCap = "round";
  g.beginPath(); for (let a = 0; a <= u * TAU * 1.08; a += .05) { const r = 1 + .04 * Math.sin(a * 3); g.lineTo(Math.cos(a - .3) * w * r, Math.sin(a - .3) * h * r * (1 + a * .01)); } g.stroke(); };
// ------------------------------------------------------------------ screen overlays (px of the frame, drawn after the world, before the chapter card)
function ofade(p, t, lt, inD = .3, outD = .3) { return eOut(cl(lt / inD)) * cl((p.until - t) / outD); }
function tracked(txt, x, y, sp, align) { try { g.letterSpacing = sp + "px"; } catch (e) {} if (align === "center") { const w = g.measureText(txt).width; g.textAlign = "left"; g.fillText(txt, x - w / 2 + sp / 2, y); } else g.fillText(txt, x, y); try { g.letterSpacing = "0px"; } catch (e) {} }
function iconG(kind, s, c) { g.save();
  if (kind === "check") { g.fillStyle = c || OC.teal; g.beginPath(); g.arc(0, 0, s / 2, 0, TAU); g.fill(); g.strokeStyle = "#ffffff"; g.lineWidth = s * .12; g.lineCap = g.lineJoin = "round"; g.beginPath(); g.moveTo(-s * .2, 0); g.lineTo(-s * .05, s * .15); g.lineTo(s * .22, -s * .14); g.stroke(); }
  else if (kind === "skull") { g.fillStyle = c || "#efe6d4"; g.beginPath(); g.arc(0, -s * .08, s * .45, Math.PI * .82, Math.PI * 2.18); g.lineTo(s * .24, s * .42); g.lineTo(-s * .24, s * .42); g.closePath(); g.fill(); g.strokeStyle = "#20170f"; g.lineWidth = s * .04; g.stroke();
    g.fillStyle = "#20170f"; for (const x of [-.17, .17]) { g.beginPath(); g.ellipse(x * s, -s * .05, s * .12, s * .13, 0, 0, TAU); g.fill(); } g.beginPath(); g.moveTo(0, s * .1); g.lineTo(-s * .05, s * .2); g.lineTo(s * .05, s * .2); g.closePath(); g.fill();
    g.lineWidth = s * .035; for (const x of [-.12, 0, .12]) { g.beginPath(); g.moveTo(x * s, s * .3); g.lineTo(x * s, s * .42); g.stroke(); } }
  else if (kind === "crown") crownG(s * 1.6);
  else { g.strokeStyle = OC.orange; g.lineWidth = s * .09; g.fillStyle = "#1b1f22"; g.beginPath(); g.arc(0, 0, s / 2, 0, TAU); g.fill(); g.stroke(); g.fillStyle = OC.orange;
    g.beginPath(); if (kind === "fish") { g.ellipse(s * .04, 0, s * .2, s * .08, 0, 0, TAU); g.moveTo(-s * .14, 0); g.lineTo(-s * .26, -s * .09); g.lineTo(-s * .26, s * .09); }
    else if (kind === "shell") { g.arc(0, 0, s * .2, 0, TAU); } else if (kind === "tooth") { g.moveTo(-s * .16, -s * .16); g.lineTo(s * .16, -s * .16); g.lineTo(0, s * .2); }
    else if (kind === "leaf") { g.ellipse(0, 0, s * .22, s * .1, -.6, 0, TAU); } else { g.moveTo(-s * .2, s * .14); g.lineTo(s * .05, -s * .2); g.lineTo(s * .18, s * .14); } g.closePath(); g.fill(); }
  g.restore(); }
function eraGlyph(i, s) { g.beginPath(); g.lineCap = g.lineJoin = "round";
  switch (i % 12) {
    case 0: for (let k = -1; k <= 1; k++) { g.moveTo(-s, k * s * .5); for (let x = -s; x <= s; x += s / 4) g.lineTo(x, k * s * .5 + Math.sin(x / s * 6) * s * .15); } break;
    case 1: g.moveTo(-s * .55, 0); g.lineTo(s * .55, 0); g.moveTo(-s * .55 + s * .25, 0); g.arc(-s * .7, 0, s * .25, 0, TAU); g.moveTo(s * .95, 0); g.arc(s * .7, 0, s * .25, 0, TAU); break;
    case 2: g.ellipse(0, 0, s * .65, s * .85, 0, 0, TAU); g.moveTo(-s * .6, -s * .2); g.lineTo(s * .6, -s * .2); g.moveTo(-s * .6, s * .25); g.lineTo(s * .6, s * .25); g.moveTo(0, -s * .85); g.lineTo(0, s * .85); break;
    case 3: for (let a = 0; a < 5 * Math.PI; a += .2) { const r = s * .9 * (1 - a / (5.4 * Math.PI)); g.lineTo(Math.cos(a) * r, Math.sin(a) * r); } break;
    case 4: g.moveTo(-s * .3, s * .8); g.quadraticCurveTo(s * .9, s * .2, -s * .2, -s * .9); g.quadraticCurveTo(s * .2, 0, -s * .3, s * .8); g.moveTo(-s * .3, s * .8); g.lineTo(s * .4, s * .9); break;
    case 5: g.moveTo(-s * .2, s * .9); g.lineTo(0, -s * .9); g.lineTo(s * .2, s * .9); g.closePath(); for (let k = 1; k < 5; k++) { g.moveTo(-s * .2 + k * .03 * s, s * .9 - k * s * .35); g.lineTo(s * .2 - k * .03 * s, s * .9 - k * s * .35); } break;
    case 6: g.moveTo(-s, s * .3); g.lineTo(s, -s * .3); for (let k = -2; k <= 2; k++) { const x = k * s * .35, y = -k * s * .1; g.moveTo(x, y); g.lineTo(x - s * .25, y - s * .35); g.moveTo(x, y); g.lineTo(x - s * .1, y + s * .35); } break;
    case 7: g.arc(0, -s * .1, s * .55, Math.PI, 0); g.lineTo(-s * .55, -s * .1); for (const x of [-.35, 0, .35]) { g.moveTo(x * s, -s * .1); g.quadraticCurveTo(x * s + s * .15, s * .4, x * s, s * .85); } break;
    case 8: g.moveTo(-s * .6, -s * .7); g.lineTo(s * .6, -s * .7); g.lineTo(0, s * .8); g.closePath(); break;
    case 9: g.moveTo(s * .6, -s * .9); g.lineTo(-s * .2, s * .3); for (let k = 0; k < 6; k++) { g.moveTo(-s * .2, s * .3); g.lineTo(-s * .9 + k * s * .2, s * .85); } break;
    case 10: g.ellipse(0, 0, s * .9, s * .45, -.5, 0, TAU); g.moveTo(-s * .75, s * .4); g.lineTo(s * .75, -s * .4); break;
    default: g.moveTo(-s * .8, s * .6); g.quadraticCurveTo(0, -s * 1.2, s * .8, s * .6); g.closePath(); for (const x of [-.4, 0, .4]) { g.moveTo(0, s * .6); g.lineTo(x * s * 1.6, -s * .2); } }
  g.stroke(); }
const OVER = {
  namelabel(p, t, lt) { const s = p.size || 40, a = ofade(p, t, lt, .3); g.globalAlpha = a; g.font = `700 ${s}px ${RW}`; g.textAlign = "left"; g.textBaseline = "alphabetic";
    g.shadowColor = "rgba(0,0,0,.35)"; g.shadowBlur = 8; g.fillStyle = OC.label; g.fillText(p.text, p.x - (1 - eOut(cl(lt / .3))) * 14, p.y); g.shadowBlur = 0;
    const w = Math.min(g.measureText(p.text).width * .65, p.rule_w || 260) * eOut(cl((lt - .1) / .4)); g.fillStyle = OC.rule; g.fillRect(p.x, p.y + s * .45, w, 3); },
  sizebar(p, t, lt) { const u = eOut(cl(lt / .5)), x2 = lerp(p.x1, p.x2, u), y = p.y, c = p.color || "#e6da6a"; g.globalAlpha = cl((p.until - t) / .3);
    g.strokeStyle = c; g.lineWidth = 4; g.lineCap = "butt"; g.beginPath(); g.moveTo(p.x1, y); g.lineTo(x2, y); g.moveTo(p.x1, y - 22); g.lineTo(p.x1, y + 22); if (u > .97) { g.moveTo(p.x2, y - 22); g.lineTo(p.x2, y + 22); } g.stroke();
    g.globalAlpha *= eOut(cl((lt - .3) / .3)); g.font = `700 ${p.size || 44}px ${RW}`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillStyle = "#f0de6c"; g.fillText(p.label || "", (p.x1 + p.x2) / 2, y + 62); },
  kw(p, t, lt) { const sz = p.size || 62, hs = Math.round(sz * 1.4), y = p.y ?? 940, hot = p.hot === "red" ? OC.red : OC.orange, words = String(p.text).split(" ");
    const wt = p.wt && p.wt.length >= words.length ? p.wt : words.map((_, i) => p.t + i * (p.step || .24)), A = cl((p.until - t) / .25);
    const parts = []; let on = false; for (const w of words) { if (w.startsWith("*")) on = true; parts.push({ w: w.replace(/\*/g, ""), hot: on }); if (w.endsWith("*")) on = false; }
    const vis = parts.filter((q, i) => t >= wt[i] - .02); if (!vis.length) return; const fz = q => q.hot ? `800 ${hs}px ${RW}` : `500 ${sz}px ${RW}`;
    let tw = 0; vis.forEach((q, i) => { g.font = fz(q); q.ww = g.measureText(q.hot ? q.w.toUpperCase() : q.w).width; tw += q.ww + (i ? sz * .3 : 0); });
    let x = MID - tw / 2; g.textBaseline = "alphabetic"; g.textAlign = "left"; g.shadowColor = "rgba(0,0,0,.45)"; g.shadowBlur = 14;
    vis.forEach(q => { const j = parts.indexOf(q), a = cl((t - wt[j]) / .15); g.globalAlpha = A * a; g.font = fz(q); g.fillStyle = q.hot ? hot : "#eef2f4"; g.fillText(q.hot ? q.w.toUpperCase() : q.w, x, y + sz * .35); x += q.ww + sz * .3; });
    g.shadowBlur = 0; },
  period(p, t, lt) { const y = p.y ?? 475, A = cl((p.until - t) / .45), sz = p.size || 127, sub = p.sub || "PERIOD";
    g.font = `800 ${sz}px ${RW}`; const w1 = g.measureText(p.title).width; g.font = `300 ${sz}px ${RW}`; const w2 = g.measureText(" " + sub).width, ic = sz * .98, gap = sz * .4, tot = ic + gap + w1 + w2;
    let x = MID - tot / 2; const x0 = x; g.textBaseline = "middle"; const pk = Math.max(.01, back(cl(lt / .35)));
    g.save(); g.globalAlpha = A * eOut(cl(lt / .3)); g.translate(x + ic / 2, y); g.scale(pk, pk); iconG(p.icon || "fish", ic); g.restore(); x += ic + gap;
    const u = eOut(cl((lt - .05) / .4)); g.globalAlpha = A * u; g.textAlign = "left"; g.font = `800 ${sz}px ${RW}`; g.fillStyle = "#f3f4f4"; g.shadowColor = "rgba(0,0,0,.4)"; g.shadowBlur = 14; g.shadowOffsetY = 3; g.fillText(p.title, x - (1 - u) * 24, y);
    g.globalAlpha = A * eOut(cl((lt - .3) / .45)); g.font = `300 ${sz}px ${RW}`; g.fillStyle = "#f2a640"; g.fillText(" " + sub, x + w1, y); g.shadowBlur = 0; g.shadowOffsetY = 0;
    if (p.kicker) { const ks = Math.round(sz * .3), kk = String(p.kicker).toUpperCase(), n = Math.ceil(kk.length * eIO(cl((lt - .35) / .6))); g.globalAlpha = A * .92; g.font = `600 ${ks}px ${RW}`; g.fillStyle = "#eef1f2";
      g.textAlign = "left"; try { g.letterSpacing = Math.round(ks * .36) + "px"; } catch (e) {} const kw2 = g.measureText(kk).width; g.fillText(kk.slice(0, n), x0 + tot / 2 - kw2 / 2, y - sz * .72); try { g.letterSpacing = "0px"; } catch (e) {} } },
  score(p, t, lt) { const xs = p.xs || [553, 960, 1367], y = p.y ?? 430, vals = p.vals || [0, 0, 0], L = p.labels || ["RULED", "SURVIVED", "DIED"], cs = [OC.orange, "#3fa99b", "#d24f50"];
    const ic = ["crown", "check", "skull"], A = cl((p.until - t) / .35);
    xs.forEach((x, i) => { const st = p.seq ? i * (p.step || .45) : 0, u = eOut(cl((lt - st) / .35)), dim = p.focus !== undefined && p.focus !== null && p.focus !== i ? .32 : 1;
      if (u <= 0) return; g.save(); g.globalAlpha = A * u * dim; g.translate(x, y + (1 - u) * 18);
      if (p.focus === i) { g.strokeStyle = "rgba(240,240,240,.35)"; g.lineWidth = 5; g.beginPath(); g.arc(0, 0, 74, 0, TAU); g.stroke(); }
      iconG(ic[i], 112); g.restore(); g.save(); g.globalAlpha = A * u * dim; g.textAlign = "center"; g.textBaseline = "middle";
      g.font = `800 ${p.num_size || 112}px ${RW}`; g.fillStyle = cs[i]; g.fillText(String(vals[i]), x, y + 175 + (1 - u) * 18);
      g.font = `800 ${p.label_size || 42}px ${MW}`; g.fillStyle = "#f2f4f5"; tracked(L[i], x, y + 270, 9, "center"); g.restore(); }); },
  tracker(p, t, lt) { const vals = p.vals || [0, 0, 0], A = ofade(p, t, lt, .3), x1 = p.x ?? 1838, y = p.y ?? 86, s = p.size || 36; g.globalAlpha = A * (p.alpha ?? 1);
    g.font = `800 ${s}px ${RW}`; const iw = [s * 1.4, s * .95, s * .95], seg = vals.map((v, i) => iw[i] + s * .25 + g.measureText(String(v)).width + (i < 2 ? s * 1.3 : 0)), w = seg.reduce((a, b2) => a + b2, 0) + s * 1.45, x0 = x1 - w;
    g.fillStyle = "rgba(9,18,21,.78)"; rr(x0, y - s * 1.43, w, s * 2.86, s * .62); g.fill();
    let x = x0 + s * .72; const cs = ["#f4f4f2", "#f4f4f2", "#f4f4f2"], ic = ["crown", "check", "skull"];
    vals.forEach((v, i) => { g.save(); g.translate(x + iw[i] / 2, y); iconG(ic[i], i === 0 ? s * .88 : s * .95, i === 1 ? "#2b9a8b" : undefined); g.restore();
      g.fillStyle = cs[i]; g.textAlign = "left"; g.textBaseline = "middle"; g.font = `800 ${s}px ${RW}`; g.fillText(String(v), x + iw[i] + s * .25, y + 2); x += seg[i]; }); },
  verdict(p, t, lt) { const y = p.y ?? 470, A = ofade(p, t, lt, .3), u = Math.max(.01, back(cl(lt / .35))); g.globalAlpha = A; g.save(); g.translate(MID, y - 50); g.scale(u, u);
    if (p.icon === "crown") crownG(150); else iconG(p.icon || "check", 120); g.restore();
    g.globalAlpha = A * eOut(cl((lt - .2) / .3)); g.font = `800 ${p.size || 44}px ${MW}`; g.textAlign = "center"; g.textBaseline = "middle";
    g.fillStyle = p.color ? col(p.color) : p.icon === "skull" ? OC.red : p.icon === "crown" ? OC.orange : "#5cc9b8"; g.fillText(String(p.text || "").toUpperCase(), MID, y + 60); },
  depth(p, t, lt) { const x = p.x ?? 1775, y0 = p.y0 ?? 100, y1 = p.y1 ?? 978, mx = p.max || 1200, A = ofade(p, t, lt, .35); g.globalAlpha = A;
    g.strokeStyle = "rgba(200,190,185,.55)"; g.lineWidth = 2; g.beginPath(); g.moveTo(x, y0); g.lineTo(x, y1); g.stroke(); g.font = `600 26px ${RW}`; g.fillStyle = "rgba(210,205,200,.75)"; g.textAlign = "right"; g.textBaseline = "middle";
    for (let m = 0; m <= mx; m += p.step || 200) { const yy = lerp(y0, y1, m / mx); g.beginPath(); g.moveTo(x, yy); g.lineTo(x - 14, yy); g.stroke(); g.fillText(`${m} m`, x - 26, yy); }
    const v = lerp(p.from || 0, p.value || 0, eIO(cl((lt - .2) / (p.dur || 2.2)))), yy = lerp(y0, y1, v / mx), c = p.color ? col(p.color) : v > (p.warn ?? 500) ? "#e05a4c" : "#f0a44a";
    g.fillStyle = c; g.beginPath(); g.moveTo(x + 10, yy); g.lineTo(x + 34, yy - 13); g.lineTo(x + 34, yy + 13); g.closePath(); g.fill();
    g.font = `800 44px ${RW}`; g.textAlign = "right"; g.fillText(`${Math.round(v)} m`, x - 120, yy); },
  map(p, t, lt) { const x = p.x ?? 368, y = p.y ?? 398, w = p.w ?? 1184, h = p.h ?? 520, A = ofade(p, t, lt, .4); g.globalAlpha = A;
    rr(x, y, w, h, 14); g.fillStyle = "#1f6170"; g.fill(); g.save(); g.clip(); g.strokeStyle = "rgba(140,200,210,.14)"; g.lineWidth = 2;
    for (let gx = x; gx < x + w; gx += 60) { g.beginPath(); g.moveTo(gx, y); g.lineTo(gx, y + h); g.stroke(); } for (let gy = y; gy < y + h; gy += 60) { g.beginPath(); g.moveTo(x, gy); g.lineTo(x + w, gy); g.stroke(); }
    const SH = { islands: [[.12, .3, .1, .3], [.38, .62, .12, .12], [.55, .55, .08, .08], [.68, .45, .06, .06], [.82, .32, .1, .07], [.3, .75, .09, .09]],
      pangaea: [[.42, .45, .22, .3], [.6, .35, .18, .14], [.33, .7, .12, .1], [.55, .7, .1, .1]], split: [[.35, .35, .12, .15], [.55, .3, .2, .12], [.4, .65, .1, .14], [.6, .62, .09, .1], [.72, .5, .06, .07]],
      world: [[.2, .3, .1, .14], [.27, .62, .05, .14], [.48, .3, .05, .06], [.5, .55, .07, .14], [.66, .3, .16, .12], [.8, .7, .06, .05]] }[p.shape || "islands"] || [];
    for (const [cx, cy, rx, ry] of SH) { g.beginPath(); for (let a = 0; a <= TAU + .01; a += .3) { const q = 1 + .18 * Math.sin(a * 3 + cx * 9) + .1 * Math.sin(a * 5 + cy * 7); g.lineTo(x + (cx + Math.cos(a) * rx * q) * w, y + (cy + Math.sin(a) * ry * q) * h); }
      g.closePath(); g.fillStyle = "#b8a66d"; g.fill(); g.strokeStyle = "#8fd3d0"; g.lineWidth = 5; g.stroke(); }
    if (p.ice) { g.fillStyle = "rgba(240,248,250,.9)"; rr(x + 10, y + h - 30, w - 20, 22, 11); g.fill(); }
    g.restore(); if (p.label) { g.font = `600 26px ${RW}`; g.fillStyle = "#e9eef0"; g.textAlign = "left"; g.textBaseline = "middle"; g.fillText(p.label, x + (p.lx ?? .38) * w, y + (p.ly ?? .2) * h); } },
  dial(p, t, lt) { const cx = p.x ?? 1296, cy = p.y ?? 540, r = p.r ?? 430, A = ofade(p, t, lt, .4); g.globalAlpha = A;
    const rg = g.createRadialGradient(cx, cy, r * .1, cx, cy, r); rg.addColorStop(0, "#7f8d93"); rg.addColorStop(1, "#5b686e"); g.fillStyle = rg; g.beginPath(); g.arc(cx, cy, r, 0, TAU); g.fill();
    g.strokeStyle = "#1e2529"; g.lineWidth = 10; g.stroke(); g.lineWidth = 1.6; g.strokeStyle = "rgba(25,32,36,.6)";
    for (let i = 0; i < 120; i++) { const a = i * TAU / 120, l = i % 10 ? 18 : 42; g.beginPath(); g.moveTo(cx + Math.cos(a) * (r - 8), cy + Math.sin(a) * (r - 8)); g.lineTo(cx + Math.cos(a) * (r - 8 - l), cy + Math.sin(a) * (r - 8 - l)); g.stroke(); }
    g.beginPath(); g.arc(cx, cy, r * .82, 0, TAU); g.stroke(); g.beginPath(); g.arc(cx, cy, r * .55, 0, TAU); g.strokeStyle = "rgba(220,170,110,.4)"; g.stroke();
    g.strokeStyle = "rgba(25,32,36,.35)"; for (let k = 1; k < 6; k++) { g.beginPath(); g.arc(cx, cy, r * .09 * k, 0, TAU); g.stroke(); }
    const a0 = (p.from ?? -20) * Math.PI / 180, a1 = (p.to ?? 25) * Math.PI / 180, a = lerp(a0, a1, eIO(cl((lt - .3) / (p.dur || 1.6))));
    if (p.wedge !== false && lt > .3) { g.fillStyle = "rgba(240,160,70,.75)"; g.beginPath(); g.moveTo(cx, cy); g.arc(cx, cy, r - 8, a - .26, a + .26); g.closePath(); g.globalAlpha = A * cl((lt - .3) / .4); g.fill(); g.globalAlpha = A; }
    g.strokeStyle = "#1e2529"; g.lineWidth = 2; for (let i = 0; i < 12; i++) { const q = i * TAU / 12; g.beginPath(); g.moveTo(cx + Math.cos(q) * r * .55, cy + Math.sin(q) * r * .55); g.lineTo(cx + Math.cos(q) * r * .82, cy + Math.sin(q) * r * .82); g.stroke();
      const qa = q + TAU / 24; g.save(); g.translate(cx + Math.cos(qa) * r * .69, cy + Math.sin(qa) * r * .69); g.lineWidth = 3; eraGlyph(i, r * .07); g.restore(); }
    g.strokeStyle = "#141a1d"; g.lineWidth = 7; g.lineCap = "round"; g.beginPath(); g.moveTo(cx - Math.cos(a) * r * .12, cy - Math.sin(a) * r * .12); g.lineTo(cx + Math.cos(a) * (r - 30), cy + Math.sin(a) * (r - 30)); g.stroke();
    g.fillStyle = "#d6b27c"; g.beginPath(); g.arc(cx, cy, 20, 0, TAU); g.fill(); },
};
function drawScreen(p, t) { const lt = t - p.t; if (lt < 0 || t >= p.until || !OVER[p.type]) return; g.save(); try { OVER[p.type](p, t, lt); } finally { g.restore(); } }
function isOverlay(p) { return Object.prototype.hasOwnProperty.call(OVER, p.type); }   // drawn by drawScreen in frame px (engine.js drawScene), never as a world item
// ------------------------------------------------------------------ ocean pack, look 2 (2026-11-18): flat outline-less creatures on a navy
// backdrop with soft bokeh, heavy caps type (Archivo Black). Creatures: "flat": true on any kind (no ink outline, a soft dark edge), kind
// "sperm" (box head, wrinkles, knuckles), kind "diver" (scuba diver); prop "ship" (whaler under sail). Screen: title2, chip, options, pie,
// doc, statbox, grid (icon rows / grids), stamp; sizebar "style": "dim" (a thin white line + an Archivo label). Set ocean "bokeh": true | n.
const AB = "ArchivoBlackX, 'Arial Black', sans-serif";
OTINT.night = ["#14272f", "#0b1a22", "#04080b"];
const OCEAN1 = PSETS.ocean;
PSETS.ocean = (G, b, o) => { OCEAN1(G, b, o); if (o.bokeh) scr(() => {          // big soft out-of-focus specks (look 2)
  for (let i = 0; i < (o.bokeh === true ? 14 : o.bokeh); i++) { const x = rnd(i * 31) * CW + Math.sin(CURT * .2 + i) * 20, y = ((rnd(i * 37) * CH - CURT * 3) % CH + CH) % CH, r = 18 + rnd(i * 5) * 34;
    const rg = g.createRadialGradient(x, y, 0, x, y, r); rg.addColorStop(0, "rgba(160,200,215,.07)"); rg.addColorStop(1, "rgba(160,200,215,0)"); g.fillStyle = rg; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); } }); };
function drawSperm(p, lt) {
  const L = p.size || 1200, cc = p.colors || {}, c = cc.top || "#4e4f4e", rim = cc.rim || "#7f8c92", sw = Math.sin(CURT * 2 + (p.x || 0)) * .06;
  g.translate((p.vx || 0) * lt * (p.dir || 1), Math.sin(CURT * 1.2 + (p.x || 0) * .01) * L * .004 + (p.vy || 0) * lt); if (p.angle) g.rotate(p.angle * Math.PI / 180); if ((p.dir || 1) < 0) g.scale(-1, 1);
  if (p.alpha !== undefined) g.globalAlpha *= p.alpha;
  const H = L * .2, x1 = L * .5, xh = L * .05, xt = -L * .32;
  g.save(); g.translate(xt, 0); g.rotate(sw);                                  // fluke
  g.beginPath(); g.moveTo(L * .02, -L * .018); g.lineTo(-L * .11, -L * .075); g.lineTo(-L * .175, -L * .065); g.lineTo(-L * .135, 0); g.lineTo(-L * .175, L * .065); g.lineTo(-L * .11, L * .075); g.lineTo(L * .02, L * .018); g.closePath();
  g.fillStyle = shade(c, -.12); g.fill(); g.restore();
  const body = () => { g.beginPath(); g.moveTo(xt, -L * .025); g.quadraticCurveTo(-L * .1, -H * .4, xh, -H * .5); g.lineTo(x1 - L * .02, -H * .52); g.quadraticCurveTo(x1 + L * .01, -H * .5, x1, -H * .2);
    g.lineTo(x1, H * .25); g.quadraticCurveTo(x1, H * .45, x1 - L * .03, H * .46); g.lineTo(xh + L * .05, H * .5); g.quadraticCurveTo(-L * .1, H * .35, xt, L * .022); g.closePath(); };
  body(); g.fillStyle = c; g.fill(); g.save(); g.clip();
  g.strokeStyle = shade(c, -.18); g.lineWidth = Math.max(1, L * .0013);                 // wrinkles
  for (let i = 0; i < 46; i++) { const x = lerp(-L * .22, L * .32, i / 46) + rnd(i) * 6; g.beginPath(); g.moveTo(x, -H * (.15 + rnd(i * 3) * .2)); g.lineTo(x + rnd(i * 7) * 4, H * (.05 + rnd(i * 5) * .3)); g.stroke(); }
  g.restore();
  g.strokeStyle = rim; g.lineWidth = Math.max(2, L * .004); g.beginPath(); g.moveTo(xt, -L * .025); g.quadraticCurveTo(-L * .1, -H * .4, xh, -H * .5); g.lineTo(x1 - L * .02, -H * .52); g.quadraticCurveTo(x1 + L * .01, -H * .5, x1, -H * .2); g.lineTo(x1, H * .25); g.stroke();
  g.fillStyle = shade(c, -.08); for (let i = 0; i < 4; i++) { const x = -L * (.06 + i * .05); g.beginPath(); g.ellipse(x, -H * (.42 - i * .07), L * .012, L * .007, 0, Math.PI, 0); g.fill(); }   // knuckles
  g.beginPath(); g.moveTo(-L * .02, -H * .48); g.quadraticCurveTo(L * .04, -H * .7, L * .07, -H * .5); g.fill();                         // hump
  g.beginPath(); g.moveTo(L * .28, H * .28); g.lineTo(L * .2, H * .48); g.lineTo(L * .32, H * .38); g.closePath(); g.fillStyle = shade(c, -.15); g.fill();   // pectoral
  g.strokeStyle = shade(c, -.4); g.lineWidth = Math.max(1.5, L * .0025); g.beginPath(); g.moveTo(L * .27, H * .32); g.lineTo(x1 - L * .01, H * .14); g.stroke();   // jaw
  if (p.mouth === "open") { g.fillStyle = "#e9e3d2"; for (let i = 0; i < 8; i++) { const x = L * (.32 + i * .022); g.beginPath(); g.moveTo(x, H * .27 - i * H * .016); g.lineTo(x + L * .006, H * .16 - i * H * .016); g.lineTo(x + L * .012, H * .27 - i * H * .016); g.fill(); } }
  g.fillStyle = "#0a0a0a"; g.beginPath(); g.arc(L * .36, H * .1, Math.max(2.5, L * .005), 0, TAU); g.fill();
  if (p.eye === "glow") eyeGlow(L * .36, H * .1, L);
}
function drawDiver(p, lt) {
  const s = p.size || 800, k = Math.sin(CURT * 4 + (p.x || 0)) * .12;
  g.translate((p.vx || 0) * lt * (p.dir || 1), Math.sin(CURT * 1.4) * s * .01); if (p.angle) g.rotate(p.angle * Math.PI / 180); if ((p.dir || 1) < 0) g.scale(-1, 1);
  const suit = p.color || "#1f2428", fin = p.fin || "#d1a12c";
  for (const [dy, ph] of [[.035, 0], [-.005, Math.PI]]) { g.save(); g.translate(-s * .12, s * dy); g.rotate(Math.sin(CURT * 4 + ph) * .14);
    g.fillStyle = suit; g.beginPath(); g.roundRect(-s * .3, -s * .022, s * .3, s * .045, s * .02); g.fill();
    g.fillStyle = fin; g.beginPath(); g.moveTo(-s * .29, -s * .025); g.lineTo(-s * .5, -s * .055); g.lineTo(-s * .52, s * .035); g.lineTo(-s * .29, s * .025); g.closePath(); g.fill();
    g.strokeStyle = shade(fin, -.35); g.lineWidth = 2; g.beginPath(); g.moveTo(-s * .33, 0); g.lineTo(-s * .48, -s * .01); g.stroke(); g.restore(); }
  g.fillStyle = suit; g.beginPath(); g.roundRect(-s * .14, -s * .06, s * .36, s * .1, s * .05); g.fill();
  g.fillStyle = "#121518"; g.beginPath(); g.roundRect(-s * .02, -s * .045, s * .15, s * .08, s * .02); g.fill(); g.fillStyle = "#3fb3d0"; g.fillRect(-s * .01, -s * .008, s * .13, s * .008);
  g.fillStyle = "#e8eaeb"; g.beginPath(); g.roundRect(-s * .03, -s * .115, s * .24, s * .06, s * .03); g.fill();
  g.strokeStyle = suit; g.lineWidth = s * .03; g.lineCap = "round"; g.beginPath(); g.moveTo(s * .17, -s * .02); g.lineTo(s * .3, s * .02 + k * s * .05); g.lineTo(s * .4, s * .05); g.stroke();
  g.fillStyle = "#d7d2c4"; g.fillRect(s * .4, s * .035, s * .06, s * .03); g.fillStyle = "#fff4cc"; g.beginPath(); g.arc(s * .465, s * .05, s * .014, 0, TAU); g.fill();
  if (p.torch) { const rg = g.createRadialGradient(s * .47, s * .05, 0, s * .47, s * .05, s * .5); rg.addColorStop(0, "rgba(255,245,200,.35)"); rg.addColorStop(1, "rgba(255,245,200,0)"); g.fillStyle = rg; g.beginPath(); g.moveTo(s * .47, s * .05); g.arc(s * .47, s * .05, s * .5, -.35, .35); g.closePath(); g.fill(); }
  g.fillStyle = suit; g.beginPath(); g.arc(s * .25, -s * .07, s * .055, 0, TAU); g.fill();
  g.fillStyle = "#11161a"; g.beginPath(); g.roundRect(s * .26, -s * .1, s * .065, s * .04, s * .01); g.fill(); g.fillStyle = "#7fc4d8"; g.fillRect(s * .268, -s * .094, s * .05, s * .026);
  g.strokeStyle = "rgba(200,230,240,.6)"; g.lineWidth = 2; for (let i = 0; i < 4; i++) { const u = (CURT * .6 + i * .25) % 1; g.beginPath(); g.arc(s * .3 + Math.sin(i * 3) * 8, -s * .12 - u * s * .25, 4 + i, 0, TAU); g.stroke(); }
}
const CREATURE1 = PROPS.creature;
PROPS.creature = (p, k, lt) => {
  if (p.kind === "sperm") return drawSperm(p, lt);
  if (p.kind === "diver") return drawDiver(p, lt);
  if (p.flat && !p.sil) { const o = OC.ink, pr = CREAT[p.kind || "shark"] || CREAT.shark; OC.ink = shade((p.colors || {}).top || pr.top, -.35); try { CREATURE1(p, k, lt); } finally { OC.ink = o; } return; }
  CREATURE1(p, k, lt);
};
PROPS.ship = (p, k, lt) => { const s = p.size || 500; g.translate((p.vx || 0) * lt, Math.sin(CURT * 1.1) * s * .01); if ((p.dir || 1) < 0) g.scale(-1, 1); g.rotate(Math.sin(CURT * .9) * .015 + (p.tilt || 0) * Math.PI / 180);
  g.fillStyle = "#3a2618"; g.beginPath(); g.moveTo(-s * .5, -s * .02); g.lineTo(s * .52, -s * .05); g.quadraticCurveTo(s * .45, s * .12, s * .3, s * .14); g.lineTo(-s * .4, s * .14); g.closePath(); g.fill();
  g.fillStyle = "#e9e4d6"; g.fillRect(-s * .48, s * .01, s * .96, s * .025);
  for (const [x, h] of [[-s * .22, .78], [s * .08, .9], [s * .34, .7]]) { g.fillStyle = "#2a1c12"; g.fillRect(x - 4, -s * h, 8, s * h);
    for (let j = 0; j < 3; j++) { const yy = -s * h + j * s * h * .3 + s * .04, w = s * (.19 - j * .015); g.fillStyle = "#efe9da"; g.beginPath(); g.moveTo(x - w / 2, yy); g.quadraticCurveTo(x, yy + s * .03, x + w / 2, yy);
      g.lineTo(x + w / 2 + 4, yy + s * h * .26); g.quadraticCurveTo(x, yy + s * h * .3, x - w / 2 - 4, yy + s * h * .26); g.closePath(); g.fill(); g.strokeStyle = "#b8ad94"; g.lineWidth = 2; g.stroke(); } } };
function capsText(txt, x, y, size, color, align) { g.font = `${size}px ${AB}`; g.textAlign = align || "center"; g.textBaseline = "middle"; g.fillStyle = color; g.fillText(txt, x, y); }
const SIZEBAR1 = OVER.sizebar;
Object.assign(OVER, {
  sizebar(p, t, lt) { if (p.style !== "dim") return SIZEBAR1(p, t, lt);                  // look 2: a thin white line + an Archivo label
    const u = eOut(cl(lt / .5)), A = cl((p.until - t) / .3); g.globalAlpha = A; g.fillStyle = "rgba(235,235,230,.85)"; const xm = (p.x1 + p.x2) / 2, hw = (p.x2 - p.x1) / 2 * u;
    g.fillRect(xm - hw, p.y - 1.5, hw * 2, 3); g.globalAlpha = A * eOut(cl((lt - .3) / .3)); g.shadowColor = "rgba(0,0,0,.5)"; g.shadowBlur = 8; capsText(String(p.label || "").toUpperCase(), xm, p.y + 54, p.size || 48, "#f2eee6"); g.shadowBlur = 0; },
  title2(p, t, lt) { const sz = p.size || 56, y = p.y ?? 133, red = (p.color || "red") === "red", c = red ? "#df4a43" : "#efe9de", u = eOut(cl(lt / .3)), txt = String(p.text).toUpperCase(); g.globalAlpha = ofade(p, t, lt, .3);
    g.shadowColor = "rgba(0,0,0,.5)"; g.shadowBlur = 10; capsText(txt, p.x ?? MID, y + (1 - u) * 10, sz, c, p.align); g.shadowBlur = 0;
    if (p.underline ?? red) { g.font = `${sz}px ${AB}`; const tw = g.measureText(txt).width, x0 = p.align === "left" ? p.x : (p.x ?? MID) - tw / 2;
      g.fillStyle = c; g.fillRect(x0, y + sz * .7, tw * eOut(cl((lt - .15) / .35)), Math.max(3, sz * .07)); } },
  chip(p, t, lt) { const sz = p.size || 32, words = String(p.text).toUpperCase().split(" "), x = p.x ?? 1003, y = p.y ?? 270, A = ofade(p, t, lt, .25);
    g.font = `${sz}px ${AB}`; const full = g.measureText(words.join(" ")).width, w = p.w || full + sz * 3.6, h = sz * 3.25;
    g.globalAlpha = A * .9; g.fillStyle = "rgba(36,48,54,.82)"; rr(x, y, w, h, sz * .3); g.fill();
    const wt = p.wt && p.wt.length >= words.length ? p.wt : words.map((_, i) => p.t + .15 + i * (p.step || .16)); let xx = x + sz * .95;
    words.forEach((wd, i) => { const a = cl((t - wt[i]) / .2); g.globalAlpha = A * (.25 + .75 * a); capsText(wd, xx, y + h / 2, sz, "#efe9de", "left"); xx += g.measureText(wd + " ").width; }); },
  options(p, t, lt) { const items = p.items || [], x = p.x ?? 490, y0 = p.y ?? 295, step = p.step || 143, sz = p.size || 52, A = ofade(p, t, lt, .3); g.globalAlpha = A;
    capsText(String(p.title || "YOUR OPTIONS").toUpperCase(), p.tx ?? 960, p.ty ?? 142, p.title_size || 50, "#e9e3d8");
    items.forEach((it, i) => { const y = y0 + i * step, st = (p.struck || []).includes(i), on = p.pick === i, a = eOut(cl((lt - .15 - i * .12) / .3)), txt = `${i + 1}. ${String(it).toUpperCase()}`; g.globalAlpha = A * a * (st ? .45 : 1);
      if (on) { g.fillStyle = "rgba(90,30,30,.55)"; rr(x - 62, y - sz * .9, p.box_w || 1060, sz * 1.8, 10); g.fill(); g.strokeStyle = "#c7403c"; g.lineWidth = 4; g.stroke(); }
      capsText(txt, x, y, sz, on ? "#f2ede4" : "#cfc9be", "left");
      if (st) { g.font = `${sz}px ${AB}`; g.fillStyle = "#c7403c"; g.fillRect(x, y - 2, g.measureText(txt).width * eOut(cl((lt - .2) / .35)), 5); } }); },
  pie(p, t, lt) { const x = p.x ?? 550, y = p.y ?? 560, r = p.r ?? 305, sl = p.slices || [{ v: 75, color: "#c9463e" }, { v: 25, color: "#4b86a0" }], A = ofade(p, t, lt, .3), tot = sl.reduce((a, q) => a + q.v, 0), u = eIO(cl(lt / .9));
    g.globalAlpha = A; if (p.title) capsText(String(p.title).toUpperCase(), p.tx ?? x, p.ty ?? 160, p.title_size || 42, "#e3ddd2");
    let a0 = -Math.PI / 2; for (const q of sl) { const a1 = a0 + q.v / tot * TAU * u; g.beginPath(); g.moveTo(x, y); g.arc(x, y, r, a0, a1); g.closePath(); g.fillStyle = q.color; g.fill();
      if (q.label && u > .95) { const am = (a0 + a1) / 2; capsText(String(q.label).toUpperCase(), x + Math.cos(am) * r * .55, y + Math.sin(am) * r * .55, p.label_size || 30, "#f1ece2"); } a0 += q.v / tot * TAU; } },
  doc(p, t, lt) { const x = p.x ?? 960, y = p.y ?? 540, w = p.w ?? 860, h = p.h ?? 830, A = ofade(p, t, lt, .35), u = eOut(cl(lt / .4)); g.globalAlpha = A; g.save(); g.translate(x, y + (1 - u) * 40); g.rotate((p.rot ?? -1) * Math.PI / 180);
    g.shadowColor = "rgba(0,0,0,.5)"; g.shadowBlur = 30; g.fillStyle = "#d9d3c5"; g.fillRect(-w / 2, -h / 2, w, h); g.shadowBlur = 0;
    if (p.kicker) capsText(String(p.kicker).toUpperCase(), 0, -h / 2 + 85, 28, "#2a2a2a");
    String(p.title || "").toUpperCase().split("|").forEach((ln, i) => capsText(ln, 0, -h / 2 + 210 + i * 70, 50, "#1e1e1e"));
    g.fillStyle = "rgba(60,60,60,.35)"; for (let i = 0; i < 6; i++) g.fillRect(-w * .38, -h / 2 + 380 + i * 46, w * (i % 3 === 2 ? .45 : .76), 10);
    if (p.foot) capsText(String(p.foot).toUpperCase(), 0, h / 2 - 105, 32, "#3a3a3a");
    if (p.stamp) { const su = cl((t - (p.stamp_t ?? p.t + .8)) / .25); if (su > 0) { g.save(); g.translate(w * .14, h * .12); g.rotate(-.18); const ss = lerp(1.6, 1, eOut(su)); g.scale(ss, ss); g.globalAlpha = A * su;
      g.strokeStyle = p.stamp_color || "#2e8b4f"; g.lineWidth = 7; g.strokeRect(-190, -52, 380, 104); capsText(String(p.stamp).toUpperCase(), 0, 2, 62, p.stamp_color || "#2e8b4f"); g.restore(); } }
    g.restore(); },
  statbox(p, t, lt) { const x = p.x ?? 690, y = p.y ?? 940, w = p.w ?? 420, h = p.h ?? 150, A = ofade(p, t, lt, .3); g.globalAlpha = A; g.fillStyle = "rgba(36,48,54,.82)"; rr(x - w / 2, y - h / 2, w, h, 12); g.fill();
    capsText(String(p.value), x, y - 18, p.size || 64, p.color ? col(p.color) : "#df4a43"); capsText(String(p.label || "").toUpperCase(), x, y + 42, 22, "#d8d2c6"); },
  grid(p, t, lt) { const n = p.n || 10, cols = p.cols || n, s = p.size || 110, gx = p.gap_x ?? s * 1.25, gy = p.gap_y ?? s * .7, x0 = p.x ?? (MID - (cols - 1) * gx / 2), y0 = p.y ?? 900, lit = p.lit ?? n, A = ofade(p, t, lt, .3);
    for (let i = 0; i < n; i++) { const c = i % cols, r = Math.floor(i / cols), a = cl((lt - i * (p.step ?? Math.min(.08, 1.2 / n))) / .2); if (a <= 0) continue;
      g.save(); g.globalAlpha = A * a; g.translate(x0 + c * gx, y0 + r * gy); gridGlyph(p.glyph || "whale", s, i < lit ? (p.color || "#d8dbdc") : (p.dim || "#7a2a2a")); g.restore(); } },
  stamp(p, t, lt) { const u = cl(lt / .25), A = cl((p.until - t) / .3); g.globalAlpha = A * u; g.save(); g.translate(p.x ?? 960, p.y ?? 905); g.rotate((p.rot ?? -4) * Math.PI / 180); const sc = lerp(1.5, 1, eOut(u)); g.scale(sc, sc);
    g.font = `${p.size || 54}px ${AB}`; const w = g.measureText(String(p.text).toUpperCase()).width + 60, c = p.color ? col(p.color) : "#e0473f";
    g.fillStyle = "rgba(120,20,20,.35)"; g.fillRect(-w / 2, -45, w, 90); g.strokeStyle = c; g.lineWidth = 6; g.strokeRect(-w / 2, -45, w, 90); capsText(String(p.text).toUpperCase(), 0, 3, p.size || 54, c); g.restore(); },
});
function gridGlyph(kind, s, c) { g.fillStyle = c; g.beginPath();
  if (kind === "elephant") { g.ellipse(0, 0, s * .45, s * .3, 0, 0, TAU); g.moveTo(s * .58, -s * .12); g.arc(s * .38, -s * .12, s * .2, 0, TAU); g.fill(); g.beginPath();
    for (const x of [-.32, -.12, .1, .26]) g.rect(x * s, s * .15, s * .12, s * .28); g.moveTo(s * .55, -s * .05); g.quadraticCurveTo(s * .68, s * .25, s * .55, s * .42); g.lineTo(s * .5, s * .4); g.quadraticCurveTo(s * .6, s * .2, s * .48, 0); }
  else if (kind === "squid") { g.ellipse(-s * .15, 0, s * .32, s * .12, 0, 0, TAU); for (let i = 0; i < 4; i++) { g.moveTo(s * .15, -s * .05 + i * s * .03); g.lineTo(s * .5, -s * .12 + i * s * .08); g.lineTo(s * .5, -s * .1 + i * s * .08); } }
  else { g.moveTo(s * .45, -s * .12); g.lineTo(-s * .25, -s * .12); g.quadraticCurveTo(-s * .4, 0, -s * .3, s * .04); g.lineTo(s * .45, s * .12); g.quadraticCurveTo(s * .5, 0, s * .45, -s * .12);
    g.moveTo(-s * .3, 0); g.lineTo(-s * .5, -s * .1); g.lineTo(-s * .47, s * .1); g.closePath(); }
  g.fill(); }

// ======================================================================== Rorke's Drift pack (Rona Studio, 2026-12-09)
// orb: the glowing life light above a head ({"type": "orb", "x", "y", "size": 46, "color": "green" | "red" | "#hex", "flicker": true |
//   {"t": "@word", "dur", "to": "green" | "red"} (flickers between its colour and "to", then settles on "to"), "dim": 0..1}
// barricade: a wall of mealie bags and biscuit boxes ({"type": "barricade", "x" = its middle, "y" = its foot on the ground, "w": 1600,
//   "rows": 3, "kind": "bags" | "boxes" | "mix", "build": {"t", "dur"} (rows rise one after another)})
// medal: the Victoria Cross on its crimson ribbon ({"type": "medal", "size": 260})
const ORBC = { green: "#47d46a", red: "#e0423a", gold: "#e6c25a", grey: "#9a9a96" };
PX.orb = (p, k, lt) => { const s = p.size || 46, F = p.flicker; let c = ORBC[p.color] || p.color || ORBC.green;
  if (F) { const ft = typeof F === "object" && typeof F.t === "number" ? CURT - F.t : CURT, dur = (F && F.dur) || 1.6, to = ORBC[F.to] || F.to || ORBC.red;
    if (typeof F !== "object" || ft >= 0) c = ft > dur && typeof F === "object" ? to : (Math.sin(CURT * 17) > 0 ? c : to); }
  const dim = 1 - (p.dim || 0), [r, g2, b2] = hexA(c), pulse = .9 + .1 * Math.sin(CURT * 3.1 + (p.x || 0));
  glowAt(0, 0, s * 2.6, `${r},${g2},${b2}`, .7 * dim * pulse);
  g.save(); g.globalAlpha = .35 + .65 * dim; g.beginPath(); g.arc(0, 0, s * .5, 0, TAU); g.fillStyle = c; g.fill();
  g.beginPath(); g.arc(-s * .12, -s * .12, s * .22, 0, TAU); g.fillStyle = "rgba(255,255,255,.75)"; g.fill(); g.restore(); };
PX.barricade = (p, k, lt) => { const w = p.w || 1600, rows = p.rows || 3, kind = p.kind || "mix", B = p.build;
  for (let r = 0; r < rows; r++) { let vis = 1; if (B) { const bt = CURT - (B.t || 0), per = (B.dur || 2) / rows; vis = Math.max(0, Math.min(1, (bt - r * per) / per)); }
    if (vis <= 0) continue; const y = -(r + 1) * 70 * vis, n = Math.ceil(w / 130);
    for (let i = 0; i < n; i++) { const x = -w / 2 + i * 130 + (r % 2) * 65; if (x > w / 2 - 60) continue; const box = kind === "boxes" || (kind === "mix" && rnd(i * 7 + r * 3) > .62);
      if (box) { cel("#b98a52", x, y, 120, 70, 3); g.strokeStyle = "rgba(60,40,20,.5)"; g.lineWidth = 3; g.beginPath(); g.moveTo(x + 8, y + 35); g.lineTo(x + 112, y + 35); g.stroke(); }
      else { g.beginPath(); g.roundRect(x - 4, y + 4, 132, 68, 30); pathFill("#ddd0ac"); g.strokeStyle = "rgba(90,70,40,.45)"; g.lineWidth = 3; g.beginPath(); g.moveTo(x + 20, y + 30); g.quadraticCurveTo(x + 60, y + 22, x + 110, y + 32); g.stroke(); } } } };
PX.medal = (p) => { const s = p.size || 260;
  g.beginPath(); g.rect(-s * .16, -s * .62, s * .32, s * .4); pathFill("#8c1d2c"); g.beginPath(); g.rect(-s * .22, -s * .24, s * .44, s * .08); pathFill("#8a6a3a");
  g.beginPath(); for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2; g.save(); g.rotate(a); g.moveTo(-s * .07, s * .07); g.lineTo(-s * .17, s * .34); g.lineTo(s * .17, s * .34); g.lineTo(s * .07, s * .07); g.restore(); }
  g.save(); g.translate(0, s * .1); g.beginPath();
  for (let i = 0; i < 4; i++) { const a = i * Math.PI / 2, c2 = Math.cos(a), s2 = Math.sin(a), P = [[-.07, .07], [-.17, .32], [.17, .32], [.07, .07]];
    P.forEach(([u, v], j) => { const X = (u * c2 - v * s2) * s, Y = (u * s2 + v * c2) * s; j ? g.lineTo(X, Y) : g.moveTo(X, Y); }); g.closePath(); }
  pathFill("#7a5a32"); g.beginPath(); g.arc(0, 0, s * .1, 0, TAU); pathFill("#9a7642"); g.restore(); };
for (const k of ["orb", "barricade", "medal"]) { PROPS[k] = PX[k]; POP.add(k); }
// crate: a wooden biscuit / tinned-meat box ({"type": "crate", "x", "y" = its middle, "size": 160})
PX.crate = (p) => { const s = p.size || 160, h = s * .62; cel("#b98a52", -s / 2, -h / 2, s, h, 3);
  g.strokeStyle = "rgba(60,40,20,.6)"; g.lineWidth = Math.max(2, s * .02); g.beginPath(); g.moveTo(-s / 2 + 6, 0); g.lineTo(s / 2 - 6, 0);
  g.moveTo(-s / 2 + 6, -h / 2 + 6); g.lineTo(s / 2 - 6, h / 2 - 6); g.stroke(); };
PROPS.crate = PX.crate; POP.add("crate");
