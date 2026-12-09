/* Reaper scenes QA, in-page part (studio/scenes.py `qa` builds the page; scenes_qa.js drives it). scenesQA(case) puts case.html in
 * #stage, runs its script on a fresh paused timeline, seeks it every 1/30 s forward, then backward, then FRESH (the page rebuilt and
 * seeked straight to a time: a capture worker starts anywhere), and measures every element of the clip: its on-screen box (every
 * ancestor transform), its opacity (the product up to the stage) and a leaf's text. A difference between the passes is the
 * immediateRender class of bug (a later tween's start written at creation) or any other seek-order dependence. At rest (0.45 s
 * before the cut) every visible text must sit inside the 1920x1080 frame. Nothing here is used by a render.
 * (RI3 SC4) A case may carry its own parameters (case.step / rest / tol_px / tol_op - the defaults are the constants below) and
 * says its profile, camera and closing fade: the QA reports the LAST frame that changes before that fade and the still time after
 * it (what Fast export captures as a hold: 2 frames); a held camera must be still from 0.4 s before the cut (reaper_scene's own
 * rule); a lite case draws no filter, box / text shadow or backdrop filter anywhere; a full case keeps its glow; the vignette never
 * moves.
 * (RI3 R2g-2) Text FX (studio/textfx.py): a case's preset calls are queued (textfx.queue_js) - each build runs them on its own
 * timeline after the case script, as the page hook does once the fonts loaded (scenes_qa.js waited for them), and counts the
 * tweens they add. Every element's filter and colour are measured too, and a letter's (.ch) own transform: how far it moves the
 * letter's 4 corners (px). A case with case.tfx ([{id, lines, end}]: its units), case.box and case.tfx_cost is read letter by
 * letter: each unit done changing by its IN's end (its subtree's forward snaps - the camera's own move is no change of its text),
 * and at rest every letter shown whole (opacity 1, no filter, no transform from the letter up to its unit's root), each line as
 * written, every letter inside case.box (a unit under the camera, mapped back through its scale) or the frame (a title: draw_layer
 * lays it over the camera, which never moves it), the presets' run-time tweens within case.tfx_cost. */
(function () {
  var STEP = 1 / 30, W = 1920, H = 1080, TOL_PX = 0.75, TOL_OP = 0.004, REST = 0.45;
  var runTw = 0;                                      // (RI3 R2g-2) the tweens the last build's queued Text FX calls added

  function build(c) {
    var stage = document.getElementById("stage");
    if (window.tl) window.tl.kill();                  // (SC4d: the last build's timeline let go - 47 cases x 8 builds in one Chrome)
    stage.innerHTML = c.html;
    window.tl = gsap.timeline({ paused: true });
    window.__rsTfx = [];                              // (RI3 R2g-2: a Text FX unit queues its preset call here - textfx.queue_js)
    (new Function("tl", c.js))(window.tl);
    var n0 = window.tl.getChildren(true, true, true).length;
    window.__rsTfx.splice(0).forEach(function (f) {   // (run as textfx.PAGE_HOOK runs them once the fonts loaded: no argument)
      try { f(); } catch (e) { console.error("[textfx] queued call: " + e); }
    });
    runTw = window.tl.getChildren(true, true, true).length - n0;   // (the tweens the presets added at run time)
    return stage.firstElementChild;
  }
  function opac(e, stage) {
    var o = 1;
    while (e && e !== stage) { o *= parseFloat(getComputedStyle(e).opacity || "1"); e = e.parentElement; }
    return o;
  }
  function snap(root, stage) {
    var els = [root].concat(Array.prototype.slice.call(root.querySelectorAll("*")));
    return els.map(function (e) {
      var r = e.getBoundingClientRect(), cs = getComputedStyle(e);
      var clip = ((cs.clipPath || "").match(/-?[\d.]+/g) || []).map(parseFloat);   // (a wipe: its clip-path numbers)
      var sdo = parseFloat(cs.strokeDashoffset || "0") || 0;                       // (a gauge arc / a line chart drawing)
      var tf = /(^|\s)ch(\s|$)/.test(e.getAttribute("class") || "") ? corners(e, cs) : [];   // (RI3 R2g-2: a letter's own transform)
      return [r.left, r.top, r.width, r.height, opac(e, stage), e.children.length ? "" : (e.textContent || ""), clip, sdo,
              cs.filter || "none", cs.color || "", tf];   // (RI3 R2g-2: and every element's filter and colour)
    });
  }
  function diff(a, b, tolPx, tolOp) {
    if (a.length !== b.length) return "element count " + a.length + " / " + b.length;
    for (var i = 0; i < a.length; i++) {
      for (var k = 0; k < 4; k++) if (Math.abs(a[i][k] - b[i][k]) > tolPx) return "element " + i + " box[" + k + "] " + a[i][k].toFixed(2) + " / " + b[i][k].toFixed(2);
      if (Math.abs(a[i][4] - b[i][4]) > tolOp) return "element " + i + " opacity " + a[i][4].toFixed(3) + " / " + b[i][4].toFixed(3);
      if (a[i][5] !== b[i][5]) return "element " + i + " text '" + a[i][5].slice(0, 30) + "' / '" + b[i][5].slice(0, 30) + "'";
      if (a[i][6].length !== b[i][6].length) return "element " + i + " clip-path " + a[i][6].join(",") + " / " + b[i][6].join(",");
      for (k = 0; k < a[i][6].length; k++) if (Math.abs(a[i][6][k] - b[i][6][k]) > tolPx) return "element " + i + " clip-path " + a[i][6].join(",") + " / " + b[i][6].join(",");
      if (Math.abs(a[i][7] - b[i][7]) > tolPx) return "element " + i + " stroke-dashoffset " + a[i][7].toFixed(1) + " / " + b[i][7].toFixed(1);
      if (a[i][8] !== b[i][8]) return "element " + i + " filter " + a[i][8].slice(0, 40) + " / " + b[i][8].slice(0, 40);   // (RI3 R2g-2)
      if (a[i][9] !== b[i][9]) return "element " + i + " colour " + a[i][9] + " / " + b[i][9];
      var ta = a[i][10], tb = b[i][10];               // (a letter's own transform: its corners, within the px tolerance)
      if (ta.length !== tb.length) return "element " + i + " transform " + ta.length + " / " + tb.length + " numbers";
      for (k = 0; k < ta.length; k++) if (Math.abs(ta[k] - tb[k]) > tolPx)
        return "element " + i + " transform: a corner " + Math.abs(ta[k] - tb[k]).toFixed(2) + " px apart";
    }
    return null;
  }
  function name(e) { return ((e.getAttribute("class") || e.tagName) + "").slice(0, 40); }
  function lite(root, problems) {                     // (RI3 SC4) lite draws no filter / shadow anywhere - the first one found
    var els = [root].concat(Array.prototype.slice.call(root.querySelectorAll("*")));
    for (var i = 0; i < els.length; i++) {
      var cs = getComputedStyle(els[i]);
      var bad = cs.filter && cs.filter !== "none" ? "a filter (" + cs.filter.slice(0, 40) + ")"
        : cs.boxShadow && cs.boxShadow !== "none" ? "a box shadow" : cs.textShadow && cs.textShadow !== "none" ? "a text shadow"
        : cs.backdropFilter && cs.backdropFilter !== "none" ? "a backdrop filter" : "";
      if (bad) { problems.push("lite: '" + name(els[i]) + "' has " + bad); return; }
    }
  }
  function mat(s) {                                   // (RI3 R2g-2) a computed transform -> its 16 numbers (matrix3d order),
    var m = /matrix(3d)?\(([^)]*)\)/.exec(s || ""), v = m ? m[2].split(",").map(parseFloat) : [];   //  none -> the identity
    if (v.length === 6) return [v[0], v[1], 0, 0, v[2], v[3], 0, 0, 0, 0, 1, 0, v[4], v[5], 0, 1];
    return v.length === 16 ? v : [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
  }
  function corners(e, cs) {                           // (RI3 R2g-2) how far an element's own transform moves each of its 4 corners
    var m = mat(cs.transform), o = (cs.transformOrigin || "").split(" ").map(parseFloat), w = e.offsetWidth, h = e.offsetHeight;
    var ox = o[0] || 0, oy = o[1] || 0, z = -(o[2] || 0), out = [];   // (x, y px about its origin, in its parent's plane - a turn
    [[0, 0], [w, 0], [0, h], [w, h]].forEach(function (p) {           //  or a flip its box never shows is read too; none: all 0)
      var x = p[0] - ox, y = p[1] - oy, q = m[3] * x + m[7] * y + m[11] * z + m[15];
      if (!(q > 1e-6)) q = 1e-6;                                      // (a corner behind the eye: far off)
      out.push((m[0] * x + m[4] * y + m[8] * z + m[12]) / q - x, (m[1] * x + m[5] * y + m[9] * z + m[13]) / q - y);
    });
    return out;
  }
  function camAt(cam) {                               // (RI3 R2g-2) the camera on screen: [left, top, x / y scale] - the axis check's k
    var r = cam.getBoundingClientRect();
    return [r.left, r.top, cam.offsetWidth ? r.width / cam.offsetWidth : 1, cam.offsetHeight ? r.height / cam.offsetHeight : 1];
  }
  function uncam(s, m) {                              // (RI3 R2g-2) a snap row, its box mapped back through the camera m (camAt)
    return m ? [(s[0] - m[0]) / m[2], (s[1] - m[1]) / m[3], s[2] / m[2], s[3] / m[3]].concat(s.slice(4)) : s;
  }
  function tfxOf(c, root) {                           // (RI3 R2g-2) a Text FX case's units in this build: where each root's subtree
    if (!c.tfx || !c.tfx.length) return null;         //  sits in snap()'s list (right after it), whether the camera moves it
    var all = [root].concat(Array.prototype.slice.call(root.querySelectorAll("*"))), cam = root.querySelector(".rdz-cam");
    return { cam: cam, list: c.tfx.map(function (u) {
      var e = document.getElementById(u.id), i = e ? all.indexOf(e) : -1;
      return { u: u, i0: i, i1: i < 0 ? -1 : i + 1 + e.querySelectorAll("*").length, cam: !!(cam && e && cam.contains(e)), last: null };
    }) };
  }
  function tfxRest(c, r3, stage, fx, tolPx, problems) {   // (RI3 R2g-2) a Text FX case at rest (r3 on the stage), unit by unit
    var cam = r3.querySelector(".rdz-cam"), cm = cam ? camAt(cam) : null, st = stage.getBoundingClientRect(), cl = [0, 0];
    for (var p = cam; p && p !== stage; p = p.offsetParent) { cl[0] += p.offsetLeft; cl[1] += p.offsetTop; }   // (its layout place)
    fx.list.forEach(function (x) {
      var u = x.u, e = document.getElementById(u.id), tag = "text fx " + u.id + ": ", bad = {};
      var chs = e && r3.contains(e) ? Array.prototype.slice.call(e.querySelectorAll(".ch")) : [];
      if (!chs.length) { problems.push(tag + "not drawn"); return; }
      var under = !!(cam && cam.contains(e));         // (a unit under the camera: case.box; a title - over the camera: the frame)
      var B = under ? (c.box || [0, 0, W, H]) : [0, 0, W, H];
      chs.forEach(function (ch) {
        var s = "'" + ch.textContent + "'", hid = false;
        for (var a = ch; a; a = a === e ? null : a.parentElement) {   // (the letter up to its unit's root: .ch, .wd, .ln, the root)
          var ca = getComputedStyle(a), dm = Math.max.apply(null, corners(a, ca).map(Math.abs));
          hid = hid || ca.display === "none" || ca.visibility !== "visible";
          if (!bad.fi && ca.filter && ca.filter !== "none")
            bad.fi = s + " still has a filter (" + name(a) + ": " + ca.filter.slice(0, 40) + ")";
          if (!bad.tf && dm > tolPx) bad.tf = s + " is still transformed (" + name(a) + ": a corner " + dm.toFixed(1) + " px off)";
        }
        var o = hid ? 0 : opac(ch, stage);
        if (!bad.op && o < 0.999) bad.op = s + " is not shown whole (opacity " + o.toFixed(3) + (hid ? ", hidden" : "") + ")";
        var b = ch.getBoundingClientRect(), q = under   // (under the camera: mapped back through its scale, as the axis check)
          ? [b.left - cm[0], b.top - cm[1], b.right - cm[0], b.bottom - cm[1]].map(function (v, i) {
            return cl[i % 2] + v / cm[2 + i % 2];
          })
          : [b.left - st.left, b.top - st.top, b.right - st.left, b.bottom - st.top];
        if (!bad.bx && (q[0] < B[0] - 2 || q[1] < B[1] - 2 || q[2] > B[2] + 2 || q[3] > B[3] + 2))
          bad.bx = s + " lies outside its box (" + q.map(Math.round).join(", ") + " - box " + B.map(Math.round).join(", ") + ")";
      });
      ["op", "fi", "tf", "bx"].forEach(function (k) { if (bad[k]) problems.push(tag + "at rest " + bad[k]); });
      var lns = e.querySelectorAll(".ln"), want = u.lines || [], norm = function (v) { return String(v).replace(/\s+/g, " ").trim(); };
      if (lns.length !== want.length) problems.push(tag + "lines drawn " + lns.length + ", written " + want.length);
      else for (var j = 0; j < want.length; j++) if (norm(lns[j].textContent) !== norm(want[j]))
        problems.push(tag + "line " + (j + 1) + " reads '" + norm(lns[j].textContent).slice(0, 40) + "', not '"
                      + norm(want[j]).slice(0, 40) + "'");
    });
    if (c.tfx_cost != null && runTw > c.tfx_cost)
      problems.push("text fx: the presets added " + runTw + " tweens at run time - more than the " + c.tfx_cost + " estimated");
  }

  window.scenesQA = function (c) {
    var errs = [], cerr = console.error;
    console.error = function () { errs.push(Array.prototype.join.call(arguments, " ")); };
    var problems = [], n = 0, last = null, hold = null, glows = null, liteBad = false;
    var step = c.step || STEP, rest = c.rest != null ? c.rest : REST, tolPx = c.tol_px || TOL_PX, tolOp = c.tol_op || TOL_OP;
    try {
      var stage = document.getElementById("stage");
      var root = build(c), ts = [], fwd = [], bwd = [];
      var fx = tfxOf(c, root), camF = [];             // (RI3 R2g-2: a Text FX case's units, else null; the camera each frame)
      for (var t = c.t0; t <= c.t0 + c.dur + 1e-9; t += step) ts.push(Math.round(t * 1000) / 1000);
      n = ts.length;
      ts.forEach(function (t) { window.tl.seek(t, false); fwd.push(snap(root, stage)); if (fx && fx.cam) camF.push(camAt(fx.cam)); });
      for (var i = ts.length - 1; i >= 0; i--) { window.tl.seek(ts[i], false); bwd[i] = snap(root, stage); }
      for (i = 0; i < ts.length; i++) {
        var d = diff(fwd[i], bwd[i], tolPx, tolOp);
        if (d) { problems.push("forward != backward at " + ts[i] + " s: " + d); break; }
      }
      var body = c.t0 + c.dur - (c.fade || 0) - 1e-6;  // (RI3 SC4: the last change before the closing fade, the still time after it -
      var endI = -1;                                    //  SC4d: against the END state, so a slow tail under a pixel a frame counts)
      for (i = 0; i < ts.length; i++) if (ts[i] < body) endI = i;
      last = c.t0;
      for (i = 0; i < endI; i++) if (diff(fwd[i], fwd[endI], tolPx, tolOp)) last = ts[i + 1];
      hold = Math.max(0, Math.round((body - last) * 1000) / 1000);
      if (fx) fx.list.forEach(function (x) {          // (RI3 R2g-2: each Text FX unit done changing by its IN's end - its subtree's
        if (x.i0 < 0 || endI < 0) return;             //  forward snaps against the END state, as above; under the camera mapped
        var at = function (j) {                       //  back through it: the camera's own move is no change of its text)
          return fwd[j].slice(x.i0, x.i1).map(function (s) { return uncam(s, x.cam ? camF[j] : null); });
        };
        var e0 = at(endI);
        x.last = c.t0;
        for (var j = 0; j < endI; j++) if (diff(at(j), e0, tolPx, tolOp)) x.last = ts[j + 1];
        if (typeof x.u.end === "number" && x.last > x.u.end + step + 1e-6)
          problems.push("text fx " + x.u.id + ": still changing at " + x.last.toFixed(3) + " s - its IN ends at "
                        + x.u.end.toFixed(3) + " s");
      });
      if (c.camera === "still" && last > c.t0 + c.dur - 0.4 + step + 1e-6)
        problems.push("still changing at " + last.toFixed(3) + " s - a held scene is done 0.4 s before its cut (" + (c.t0 + c.dur - 0.4).toFixed(3) + " s)");
      [0, Math.floor(ts.length / 4), Math.floor(ts.length / 2), Math.floor(3 * ts.length / 4), ts.length - 1].forEach(function (j) {
        var r2 = build(c);
        window.tl.seek(ts[j], false);
        var d2 = diff(fwd[j], snap(r2, stage), tolPx, tolOp);
        if (d2) problems.push("fresh != forward at " + ts[j] + " s: " + d2);
        if (c.profile === "lite" && !liteBad) { var n0 = problems.length; lite(r2, problems); liteBad = problems.length > n0; }
      });
      var r4 = build(c), vig0 = null, vg = r4.querySelector(".rdz-vig");
      window.tl.seek(c.t0 + 0.05, false);
      if (vg) vig0 = [getComputedStyle(vg).opacity, getComputedStyle(vg).transform, getComputedStyle(vg).backgroundImage].join("|");
      var r3 = build(c);
      window.tl.seek(c.t0 + c.dur - rest, false);
      vg = r3.querySelector(".rdz-vig");
      if (vg && vig0 !== null && [getComputedStyle(vg).opacity, getComputedStyle(vg).transform, getComputedStyle(vg).backgroundImage].join("|") !== vig0)
        problems.push("the vignette moved (it is a still picture)");
      if (c.profile === "lite") { if (!liteBad) lite(r3, problems); }
      else if (c.profile === "full") {
        var gl = r3.querySelectorAll(".rdz-glow");
        glows = gl.length;
        for (var gi = 0; gi < gl.length; gi++) if (getComputedStyle(gl[gi]).filter === "none") { problems.push("full: a glow has no filter"); break; }
      }
      Array.prototype.forEach.call(r3.querySelectorAll("*"), function (e) {   // (RI3 R2a-2: a text broken by <br> is a text too)
        var kids = Array.prototype.filter.call(e.children, function (c) { return c.tagName !== "BR"; });
        if (kids.length || !/\S/.test(e.textContent || "") || opac(e, stage) < 0.5) return;
        var b = e.getBoundingClientRect();
        if (b.left < -2 || b.top < -2 || b.right > W + 2 || b.bottom > H + 2)
          problems.push("at rest '" + e.textContent.slice(0, 24) + "' is off the frame (" + [b.left, b.top, b.right, b.bottom].map(function (x) { return Math.round(x); }).join(", ") + ")");
      });
      Array.prototype.forEach.call(r3.querySelectorAll(".rdz-row .rdz-disp, .rdz-event .rdz-disp, .rdz-event .rdz-txt, .rdz-side .rdz-disp, .rdz-side .rdz-txt, .rdz-xitem .rdz-disp, .rdz-xitem .rdz-txt"), function (e) {   // (RI3 R2a-2 / R2b: measured
        if (e.scrollWidth > e.clientWidth + 2)                                                  //  in Python - its words as the
          problems.push("at rest the row '" + e.textContent.slice(0, 24) + "' is wider than its box (" + e.scrollWidth + " > " +   // browser
                        e.clientWidth + " px)");                                                 //  draws them fit its box)
      });
      Array.prototype.forEach.call(r3.querySelectorAll(".rdz-axis i"), function (e) {   // (RI3 R2b-2: a timeline's axis - every
        var cam = e.closest(".rdz-cam"), b = e.getBoundingClientRect();                 //  piece drawn whole at rest, in the frame)
        var k = cam && cam.offsetWidth ? cam.getBoundingClientRect().width / cam.offsetWidth : 1;
        if (Math.abs(b.width - e.offsetWidth * k) > 2 || b.left < -2 || b.right > W + 2)
          problems.push("at rest a piece of the axis is not drawn whole in the frame (" + Math.round(b.width) + " of " + Math.round(e.offsetWidth * k) + " px)");
      });
      Array.prototype.forEach.call(r3.querySelectorAll(".rdz-vsh, .rdz-vsa"), function (e) {   // (RI3 R2c-2: a versus's arrow -
        var cam = e.closest(".rdz-cam"), b = e.getBoundingClientRect();                   //  its shaft and its head drawn whole at
        var k = cam && cam.offsetWidth ? cam.getBoundingClientRect().width / cam.offsetWidth : 1;   // rest, in the frame)
        if (Math.abs(b.width - e.offsetWidth * k) > 2 || b.left < -2 || b.right > W + 2)
          problems.push("at rest a piece of the versus arrow is not drawn whole in the frame (" + Math.round(b.width) + " of " + Math.round(e.offsetWidth * k) + " px)");
      });
      Array.prototype.forEach.call(r3.querySelectorAll(".rdz-xsh, .rdz-xsa"), function (e) {   // (RI3 R2d: an explain arrow - its
        var cam = e.closest(".rdz-cam"), b = e.getBoundingClientRect();                   //  shaft and its head drawn whole at rest
        var k = cam && cam.offsetWidth ? cam.getBoundingClientRect().width / cam.offsetWidth : 1;   // (turned: its box's diagonal),
        var want = Math.hypot(e.offsetWidth, e.offsetHeight) * k, got = Math.hypot(b.width, b.height);   // in the frame; R2d-2:
        var m = (getComputedStyle(e).transform || "").match(/matrix\(([^)]*)\)/), s = 1;   // its own scale 1 at rest - never a
        if (m) { var q = m[1].split(",").map(parseFloat); s = Math.min(Math.hypot(q[0], q[1]), Math.hypot(q[2], q[3])); }   // shaft
        if (s < 0.99 || got < want - 3 || b.left < -2 || b.right > W + 2 || b.top < -2 || b.bottom > H + 2)   // a little short)
          problems.push("at rest a piece of an explain arrow is not drawn whole in the frame (" + Math.round(got) + " of " + Math.round(want) + " px)");
      });
      var its = Array.prototype.filter.call(r3.querySelectorAll(".rdz-el"), function (e) {
        return /(^|\s)rdz-e\d+(\s|$)/.test(e.getAttribute("class") || "");
      });
      var bx = its.map(function (it) {                    // (RI3 SC1b: at rest, no two items over each other)
        var u = null;
        Array.prototype.forEach.call(it.querySelectorAll("*"), function (e) {
          if (/(^|\s)rdz-svg(\s|$)/.test(e.getAttribute("class") || "")) return;   // (a chart's full-frame svg: its bars / line bound it)
          if (opac(e, stage) < 0.5) return;
          var b = e.getBoundingClientRect();
          if (b.width < 1 || b.height < 1) return;
          u = u ? [Math.min(u[0], b.left), Math.min(u[1], b.top), Math.max(u[2], b.right), Math.max(u[3], b.bottom)]
                : [b.left, b.top, b.right, b.bottom];
        });
        return u;
      });
      for (var p = 0; p < bx.length; p++) for (var q = p + 1; q < bx.length; q++) {
        var A = bx[p], B = bx[q];
        if (A && B && Math.min(A[2], B[2]) - Math.max(A[0], B[0]) > 8 && Math.min(A[3], B[3]) - Math.max(A[1], B[1]) > 8)
          problems.push("at rest items " + (p + 1) + " and " + (q + 1) + " overlap");
      }
      if (fx) tfxRest(c, r3, stage, fx, tolPx, problems);   // (RI3 R2g-2: each Text FX unit read letter by letter at rest)
    } catch (ex) {
      problems.push("the case threw: " + ex);
    }
    console.error = cerr;
    var res = { id: c.id, n: n, problems: problems, errors: errs, last: last, hold: hold, glows: glows };
    if (fx) {                                         // (RI3 R2g-2: what a Text FX case measured - its presets' run-time tweens
      res.tfx_tweens = runTw;                         //  and each unit's last change; any other case's result as it was)
      res.tfx_last = {};
      fx.list.forEach(function (x) { res.tfx_last[x.u.id] = x.last; });
    }
    return res;
  };
})();
