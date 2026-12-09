// doc3d CASE FILE kit: a GENERIC 1960s-70s full-size American sedan / station wagon / taxi, drawn in code (no make, no badge, no
// real plate design). Body = the side silhouette extruded across the width with rounded edges, then bent: rounded corners in plan,
// a crowned hood, slight tumblehome; a glass greenhouse with painted pillars (thick C-pillar) and an optional vinyl roof; chrome
// bumpers, grille, quad headlamps, wide tail lamps, side trim, wheel-arch mouldings; door seams + handles + side markers in the
// side texture; wheels with hubcaps (whitewalls optional); a soft contact shadow. "lights": true = headlamps on (two real
// spot lights + their cones in the rain) and tail lamps lit.
// item: {"kind": "car", "style": "sedan" | "wagon" | "taxi", "color": "#5b3a29", "roof": "vinyl" | false, "whitewalls": true,
//        "lights": false, "brake": false, "plate": "ABC 123", "at": [x, z], "rot": deg}   front = -z
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { cone } from "./kit.js";

const DEG = THREE.MathUtils.degToRad;
const sm = (a, b, x) => { const k = Math.min(1, Math.max(0, (x - a) / (b - a))); return k * k * (3 - 2 * k); };
const PAL = ["#5b3a29", "#2f4a3a", "#7a1f1f", "#1f2a3d", "#c9b27a", "#d9d4c6", "#3b3b3b", "#6b5b2e", "#8a6a3a"];

function dense(pts, step = .12) {                                       // a polyline sampled every `step` metres (smooth bending later)
  const out = [];
  for (let i = 0; i < pts.length; i++) { const a = pts[i], b = pts[(i + 1) % pts.length]; const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(1, Math.ceil(L / step));
    for (let k = 0; k < n; k++) out.push([a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n]); }
  return out;
}
function arch(cz, r, y0, n = 14) { const p = []; for (let i = 0; i <= n; i++) { const a = Math.PI - i / n * Math.PI; p.push([cz + Math.cos(a) * r * (a > Math.PI / 2 ? 1 : 1), y0 + Math.sin(a) * r]); } return p; }

function sideTex(o, L) {                                                // the car's sides: paint, door seams, handles, markers, rocker
  const W = 2048, H = 512, c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d");
  const U = z => (z + L / 2) / L * W, V = y => (1 - y / 1.5) * H;
  g.fillStyle = "#ffffff"; g.fillRect(0, 0, W, H);                       // white = the paint colour (material.color tints it)
  const dark = "rgba(20,18,16,.85)";
  g.strokeStyle = dark; g.lineWidth = 3;
  const doors = o.style === "wagon" ? [[-.78, .42], [.42, 1.5]] : [[-.78, .46], [.46, 1.48]];
  for (const [a, b] of doors) { g.beginPath(); g.moveTo(U(a), V(.36)); g.lineTo(U(a), V(.9)); g.moveTo(U(b), V(.36)); g.lineTo(U(b), V(.9)); g.stroke(); }
  g.beginPath(); g.moveTo(U(-.78), V(.36)); g.lineTo(U(1.48), V(.36)); g.stroke();
  g.fillStyle = "#c8c8c4"; for (const [a, b] of doors) g.fillRect(U(b) - 70, V(.8), 46, 9);      // handles (pale = chrome in the tint)
  g.fillStyle = "rgba(0,0,0,.35)"; g.fillRect(0, V(.36), W, V(.28) - V(.36));                   // rocker shadow
  g.fillStyle = "rgba(0,0,0,.18)"; g.fillRect(0, V(.66), W, 6);                                   // the body crease
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  t.repeat.set(1 / L, 1 / 1.5); t.offset.set(.5, 0); return t;
}
function plateTex(text) {
  const c = document.createElement("canvas"); c.width = 256; c.height = 128; const g = c.getContext("2d");
  g.fillStyle = "#e8e2c8"; g.fillRect(0, 0, 256, 128); g.strokeStyle = "#2a3550"; g.lineWidth = 6; g.strokeRect(6, 6, 244, 116);
  g.fillStyle = "#2a3550"; g.font = "700 54px 'JetBrains Mono'"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(text || "KD 4417", 128, 70);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function grilleTex() {
  const c = document.createElement("canvas"); c.width = 512; c.height = 128; const g = c.getContext("2d");
  g.fillStyle = "#0b0b0c"; g.fillRect(0, 0, 512, 128); g.fillStyle = "#9d9d98"; for (let y = 8; y < 128; y += 16) g.fillRect(0, y, 512, 5);
  for (let x = 0; x < 512; x += 64) g.fillRect(x, 0, 4, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}
function shadowTex() {
  const c = document.createElement("canvas"); c.width = 128; c.height = 256; const g = c.getContext("2d");
  const gr = g.createRadialGradient(64, 128, 10, 64, 128, 128); gr.addColorStop(0, "rgba(0,0,0,.85)"); gr.addColorStop(.55, "rgba(0,0,0,.55)"); gr.addColorStop(1, "rgba(0,0,0,0)");
  g.fillStyle = gr; g.save(); g.scale(1, 1); g.fillRect(0, 0, 128, 256); g.restore(); return new THREE.CanvasTexture(c);
}
// an extruded silhouette (z, y) across the width W, centred on x, with rounded edges; `bend` deforms it
function extrudeSide(pts, W, bevel, bend, steps = 8) {
  const shape = new THREE.Shape(pts.map(([z, y]) => new THREE.Vector2(z, y)));
  const g = new THREE.ExtrudeGeometry(shape, { depth: W - bevel * 2, steps, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 6, curveSegments: 8 });
  g.rotateY(-Math.PI / 2); g.translate((W - bevel * 2) / 2, 0, 0);       // shape x -> z, extrusion -> -x, centred
  const P = g.attributes.position;
  for (let i = 0; i < P.count; i++) { const [x, y, z] = bend(P.getX(i), P.getY(i), P.getZ(i)); P.setXYZ(i, x, y, z); }
  g.computeVertexNormals(); return g;
}

export function car(s) {
  const o = Object.assign({ style: "sedan", lights: false }, s), grp = new THREE.Group();
  const wag = o.style === "wagon", L = wag ? 5.5 : 5.4, W = 2.0, HW = W / 2, wb = 3.07, rW = .37, ax = [-wb / 2 - .05, wb / 2 - .05];
  const col = o.style === "taxi" ? (o.color || "#d9a520") : (o.color || PAL[Math.abs(o._seed || 3) % PAL.length]);
  const paint = new THREE.MeshPhysicalMaterial({ color: col, roughness: .38, metalness: .35, clearcoat: 1, clearcoatRoughness: .08, envMapIntensity: 1.0 });
  const sidePaint = paint.clone(); sidePaint.map = sideTex(o, L);
  // panel lines in the paint (round 2): the hood's edges + its back edge, the trunk lid, the front fender seams - dark hairlines cut
  // into the clear coat from the car's own (object space) position, so they follow the crowned hood
  const LINES = `{ vec3 p = vCarP; float lw = .0045, d = 1.;
    if (p.y > .8) { if (p.z < -.86 && p.z > -uHz + .16) d = min(d, abs(abs(p.x) - .7)); d = min(d, abs(p.z + .86) + step(.72, abs(p.x)) * 9.);
      if (p.z > 1.62 && p.z < uHz - .12 && uWag < .5) { d = min(d, abs(abs(p.x) - .72)); d = min(d, abs(p.z - 1.62) + step(.74, abs(p.x)) * 9.); } }
    if (abs(p.x) > .9 && p.y > .36 && p.y < .88) d = min(d, abs(p.z + 1.12) + step(.6, abs(p.y - .62)) * 9.);
    float ln = 1. - smoothstep(lw * .4, lw, d); diffuseColor.rgb *= 1. - .78 * ln; }`;
  for (const m of [paint, sidePaint]) {
    m.onBeforeCompile = sh => { sh.uniforms.uHz = { value: L / 2 }; sh.uniforms.uWag = { value: o.style === "wagon" ? 1 : 0 };
      sh.vertexShader = sh.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vCarP;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvCarP = position;");
      sh.fragmentShader = sh.fragmentShader.replace("#include <common>", "#include <common>\nvarying vec3 vCarP; uniform float uHz, uWag;").replace("#include <map_fragment>", "#include <map_fragment>\n" + LINES); };
    m.customProgramCacheKey = () => "doc3d-carpaint";
  }
  const chrome = new THREE.MeshStandardMaterial({ color: "#d9dadb", roughness: .12, metalness: 1, envMapIntensity: 1.6 });
  const dark = new THREE.MeshStandardMaterial({ color: "#121212", roughness: .7, side: THREE.DoubleSide });
  // tinted glass you see INTO (the seats, the wheel, the dash), with a soft reflection - not a grey block of mirror: the env reflection
  // of a metallic, clear-coated glass read as a pale solid greenhouse at grazing angles
  const glass = new THREE.MeshPhysicalMaterial({ color: o.glass || "#1c2a30", roughness: .1, metalness: 0, specularIntensity: .45, clearcoat: .3, clearcoatRoughness: .08, envMapIntensity: .28,
    transparent: true, opacity: o.glassOpacity ?? .55, depthWrite: false, side: THREE.DoubleSide });   // both sides: an extruded cap faced in
  const inside = new THREE.MeshStandardMaterial({ color: o.interior || "#211c18", roughness: .85, envMapIntensity: .3 });
  // -- the lower body silhouette, wheel arches cut in
  const hz = L / 2, by = .3, beltY = .93;
  const front = [[-hz, .36], [-hz - .02, .62], [-hz + .02, .76], [-hz + .2, .84]];
  const hood = [[-hz + .7, .87], [-.85, .9]];
  const rear = wag ? [[hz - .15, beltY], [hz, .86], [hz + .01, .5], [hz - .03, .36]] : [[1.55, beltY + .01], [hz - .25, .92], [hz - .02, .88], [hz + .01, .52], [hz - .03, .36]];
  const archR = rW + .07;
  // walk round: front-bottom -> up the nose -> hood -> belt -> rear -> bottom (right to left) with the arches
  const outline = [...front, ...hood, [-.8, beltY], [wag ? hz - .15 : 1.5, beltY], ...rear,
    [hz - .2, by], [ax[1] + archR, by], ...arch(ax[1], archR, by).reverse().slice(1, -1), [ax[1] - archR, by], [ax[0] + archR, by], ...arch(ax[0], archR, by).reverse().slice(1, -1), [ax[0] - archR, by], [-hz + .12, by]];
  const pts = dense(outline, .1);
  const bendBody = (x, y, z) => {
    const ux = Math.abs(x) / HW, endK = sm(hz - .55, hz + .02, Math.abs(z));
    z -= Math.sign(z) * .2 * Math.pow(ux, 3) * endK;                       // rounded corners in plan
    if (y > .8) y += .025 * (1 - ux * ux) * sm(.8, .9, y);                // crowned hood / deck
    x *= 1 + .02 * Math.sin(Math.min(1, Math.max(0, (y - .3) / .6)) * Math.PI);   // the sides bow out a little at the crease (round 3:
    // the side is ONE triangulated cap - bending it harder faceted the shading; the roundness comes from the deeper bevel instead)
    return [x, y, z];
  };
  const body = new THREE.Mesh(extrudeSide(pts, W, .1, bendBody, 14), [sidePaint, paint]); body.castShadow = body.receiveShadow = true; grp.add(body);
  // -- the greenhouse (glass) + painted roof + pillars
  const gz0 = -.82, gz1 = wag ? hz - .2 : 1.52, roofY = 1.38;
  const gh = wag ? [[gz0, beltY], [-.12, roofY - .02], [hz - .45, roofY], [hz - .22, beltY + .02]] : [[gz0, beltY], [-.1, roofY - .02], [.95, roofY], [gz1, beltY + .01]];
  const tumble = (x, y, z) => [x * (1 - .17 * sm(beltY, roofY, y)), y, z];
  const ghGeo = extrudeSide(dense(gh, .08), W - .2, .05, tumble, 6);
  const ghM = new THREE.Mesh(ghGeo, [glass, glass]); ghM.position.y = -.01; ghM.renderOrder = 2; grp.add(ghM); ghM.castShadow = true;
  { const ib = (w, h, d, x, y, z, rx = 0) => { const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 2, Math.min(.04, h / 2 - 1e-3, d / 2 - 1e-3)), inside); m.position.set(x, y, z); m.rotation.x = rx; grp.add(m); return m; };
    ib(W - .34, .14, .3, 0, beltY - .02, gz0 + .2, -.15);                                 // the dashboard
    ib(W - .36, .46, .14, 0, beltY + .02, .32, -.12);                                     // the front bench's back
    ib(W - .36, .4, .14, 0, beltY - .01, wag ? 1.45 : 1.38, -.12);                         // the rear bench's back
    ib(W - .36, .12, .5, 0, .62, .1); ib(W - .36, .12, .5, 0, .6, 1.1);                    // seat cushions
    const sw = new THREE.Mesh(new THREE.TorusGeometry(.19, .016, 8, 32), inside); sw.position.set(-HW * .45, beltY + .06, gz0 + .48); sw.rotation.x = DEG(62); grp.add(sw);   // the wheel
    ib(.05, .05, .32, -HW * .45, beltY - .02, gz0 + .34, -.5);                            // the steering column
  }
  // the roof skin: the greenhouse's top faces again, a hair higher, in paint (or vinyl)
  const vinyl = new THREE.MeshPhysicalMaterial({ color: o.roofColor || "#151515", roughness: .75, sheen: .3, side: THREE.DoubleSide });
  const paintDS = paint.clone(); paintDS.side = THREE.DoubleSide;
  const roofM = o.roof === "vinyl" ? vinyl : paintDS;
  { const top = ghGeo.index ? ghGeo.clone().toNonIndexed() : ghGeo.clone(), P = top.attributes.position, N = top.attributes.normal, keep = [];
    for (let i = 0; i < P.count; i += 3) { const ny = (N.getY(i) + N.getY(i + 1) + N.getY(i + 2)) / 3; if (ny > .9) for (let k = 0; k < 3; k++) keep.push(P.getX(i + k), P.getY(i + k) + .006, P.getZ(i + k)); }
    const rg = new THREE.BufferGeometry(); rg.setAttribute("position", new THREE.Float32BufferAttribute(keep, 3)); rg.computeVertexNormals();
    const roof = new THREE.Mesh(rg, roofM); roof.position.y = -.01; roof.castShadow = true; grp.add(roof);
    const hl = new THREE.Mesh(rg, new THREE.MeshStandardMaterial({ color: o.headliner || "#8a8074", roughness: .95, side: THREE.DoubleSide }));   // the headliner:
    hl.position.y = -.045; hl.scale.set(.96, 1, .97); grp.add(hl); }                                     // seen through the side glass (no "convertible")
  const pillarPaint = paint.clone(); pillarPaint.envMapIntensity = .25; pillarPaint.clearcoat = .35;
  for (const sx of [1, -1]) {                                            // pillars: quads hugging the glass sides
    const xAt = y => sx * ((W - .2) / 2 * (1 - .17 * sm(beltY, roofY, y)) + .012);
    const quad = (a, b, c, d) => {                                       // painted outside, dark trim inside (the far pillars seen through
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute([...a, ...b, ...c, ...a, ...c, ...d], 3)); g.computeVertexNormals();   // the glass were
      if (Math.sign(g.attributes.normal.getX(0)) !== sx) { g.setIndex([0, 2, 1, 3, 5, 4]); g.computeVertexNormals(); }              // pale clear-coat)
      const m = new THREE.Mesh(g, pillarPaint); m.castShadow = true; grp.add(m);   // (leaning in, they mirrored the bright studio env as pale panels)
      const t = new THREE.Mesh(g, inside.clone()); t.material.side = THREE.BackSide; grp.add(t); };
    const P = (z, y) => [xAt(y), y - .01, z];
    if (!wag) {
      quad(P(.38, beltY + .02), P(.52, beltY + .02), P(.5, roofY - .03), P(.38, roofY - .03));                    // B
      quad(P(1.05, beltY + .02), P(1.55, beltY + .02), P(.98, roofY - .02), P(.82, roofY - .02));                 // C (wide)
    } else { quad(P(.36, beltY + .02), P(.48, beltY + .02), P(.47, roofY - .02), P(.36, roofY - .02)); quad(P(1.5, beltY + .02), P(1.62, beltY + .02), P(1.62, roofY - .02), P(1.5, roofY - .02)); quad(P(hz - .4, beltY + .02), P(hz - .25, beltY + .02), P(hz - .45, roofY - .02), P(hz - .55, roofY - .02)); }
    quad(P(gz0 + .02, beltY + .02), P(gz0 + .1, beltY + .02), P(-.06, roofY - .03), P(-.12, roofY - .03));       // A
    // chrome: belt trim, drip rail, side spear, wheel-arch mouldings
    const strip = (z0, z1, y, h = .012, out = .0) => { const m = new THREE.Mesh(new THREE.BoxGeometry(.012, h, z1 - z0), chrome); m.position.set(sx * (HW * 1.0 + .012 + out), y, (z0 + z1) / 2); grp.add(m); };
    strip(-1.9, hz - .3, .66, .018, .015);
    const belt = new THREE.Mesh(new THREE.BoxGeometry(.01, .012, gz1 - gz0), chrome); belt.position.set(xAt(beltY) * 1.0, beltY + .005, (gz0 + gz1) / 2); grp.add(belt);
    for (const az of ax) { const t = new THREE.Mesh(new THREE.TorusGeometry(archR + .01, .01, 6, 24, Math.PI), chrome); t.position.set(sx * (HW + .02), by, az); t.rotation.y = Math.PI / 2; grp.add(t); }
  }
  // -- round 2 details: a chrome drip rail along each side of the roof, a door mirror on a stalk (driver's side), an aerial on the front
  //    fender, a generic hood ornament (a plain chrome fin, no brand), amber parking lamps in the bumper, red side markers at the back
  for (const sx of [1, -1]) {
    const xr = sx * ((W - .2) / 2 * (1 - .17) + .016), z0 = wag ? -.12 : -.1, z1 = wag ? hz - .45 : .95;
    const rail = new THREE.Mesh(new THREE.BoxGeometry(.014, .014, z1 - z0 + .02), chrome); rail.position.set(xr, roofY - .035, (z0 + z1) / 2); grp.add(rail);
    const mk = new THREE.Mesh(new THREE.BoxGeometry(.012, .035, .09), new THREE.MeshStandardMaterial({ color: "#5a0d0d", emissive: "#ff2010", emissiveIntensity: o.lights ? 1 : .1, roughness: .3 }));
    mk.position.set(sx * (HW + .02), .62, hz - .32); grp.add(mk);
  }
  { const mir = new THREE.Group(); mir.position.set(-(HW + .05), beltY + .05, gz0 + .3); grp.add(mir);
    const stalk = new THREE.Mesh(new THREE.CylinderGeometry(.008, .01, .08, 8), chrome); stalk.rotation.z = Math.PI / 2.6; stalk.position.set(.03, -.02, 0); mir.add(stalk);
    const head = new THREE.Mesh(new THREE.CylinderGeometry(.055, .055, .03, 20), chrome); head.rotation.x = Math.PI / 2; head.position.set(-.02, .02, .0); mir.add(head);
    const glassM = new THREE.Mesh(new THREE.CircleGeometry(.05, 20), new THREE.MeshStandardMaterial({ color: "#8a949c", metalness: 1, roughness: .05 })); glassM.position.set(-.02, .02, .016); mir.add(glassM); }
  { const ae = new THREE.Mesh(new THREE.CylinderGeometry(.003, .004, .8, 6), chrome); ae.position.set(HW - .12, .88 + .4, -hz + 1.1); ae.rotation.x = -.08; grp.add(ae);
    const orn = new THREE.Mesh(new RoundedBoxGeometry(.018, .05, .14, 2, .008), chrome); orn.position.set(0, .93, -hz + .45); orn.rotation.x = -.15; grp.add(orn); }
  for (const sx of [1, -1]) { const pk = new THREE.Mesh(new THREE.BoxGeometry(.22, .05, .02), new THREE.MeshStandardMaterial({ color: "#8a5a10", emissive: "#ffa020", emissiveIntensity: o.lights ? 1.2 : .08, roughness: .3 }));
    pk.position.set(sx * HW * .55, .42, -hz - .14); grp.add(pk); }
  // -- round 3 details (the body read as a box with hubcaps): painted wheel-arch lips standing proud of the sides, real chrome door
  //    handles + key locks, a chrome rocker strip, a second (passenger) mirror, window frames in chrome round the side glass
  const paintLip = paint.clone(); paintLip.side = THREE.DoubleSide;
  for (const sx of [1, -1]) {
    for (const az of ax) { const lip = new THREE.Mesh(new THREE.TorusGeometry(archR + .028, .03, 8, 28, Math.PI), paintLip); lip.scale.set(1, 1, .6);
      lip.position.set(sx * (HW + .004), by, az); lip.rotation.y = Math.PI / 2; lip.castShadow = true; grp.add(lip); }
    const doors = wag ? [[-.78, .42], [.42, 1.5]] : [[-.78, .46], [.46, 1.48]];
    for (const [, b] of doors) { const hx = sx * (HW * 1.045 + .012);
      const hb = new THREE.Mesh(new RoundedBoxGeometry(.016, .028, .16, 2, .006), chrome); hb.position.set(hx, .8, b - .2); grp.add(hb);
      const ks = new THREE.Mesh(new THREE.CylinderGeometry(.011, .011, .012, 12).rotateZ(Math.PI / 2), chrome); ks.position.set(hx, .8, b - .32); grp.add(ks); }
    const rk = new THREE.Mesh(new THREE.BoxGeometry(.012, .03, ax[1] - ax[0] - archR * 2 - .1), chrome); rk.position.set(sx * (HW * .975 + .01), .34, (ax[0] + ax[1]) / 2); grp.add(rk);
  }
  { const mir = new THREE.Group(); mir.position.set(HW + .05, beltY + .05, gz0 + .3); grp.add(mir);
    const stalk = new THREE.Mesh(new THREE.CylinderGeometry(.008, .01, .08, 8), chrome); stalk.rotation.z = -Math.PI / 2.6; stalk.position.set(-.03, -.02, 0); mir.add(stalk);
    const head = new THREE.Mesh(new THREE.CylinderGeometry(.05, .05, .028, 20), chrome); head.rotation.x = Math.PI / 2; head.position.set(.02, .02, 0); mir.add(head); }
  // -- front: bumper, grille, quad lamps, parking lamps; rear: bumper, tail lamps, plate
  const bump = (z, sgn) => { const b = new THREE.Mesh(new RoundedBoxGeometry(W + .06, .15, .16, 3, .05), chrome); b.position.set(0, .42, z); b.castShadow = true; grp.add(b);
    for (const sx of [1, -1]) { const w = new THREE.Mesh(new RoundedBoxGeometry(.16, .15, .5, 3, .05), chrome); w.position.set(sx * (HW - .02), .42, z - sgn * .2); grp.add(w); } };
  bump(-hz - .06, -1); bump(hz + .06, 1);
  const gr = new THREE.Mesh(new THREE.PlaneGeometry(W * .56, .22), new THREE.MeshStandardMaterial({ map: grilleTex(), roughness: .4, metalness: .6 })); gr.position.set(0, .64, -hz - .025); gr.rotation.y = Math.PI; grp.add(gr);
  const frame = new THREE.Mesh(new THREE.BoxGeometry(W * .58, .25, .02), chrome); frame.position.set(0, .64, -hz - .012); frame.scale.set(1, 1, 1); grp.add(frame);
  const lamp = new THREE.MeshStandardMaterial({ color: "#d9d6c8", emissive: "#fff3d6", emissiveIntensity: o.lights ? 6 : 0, roughness: .1, metalness: .2 });
  for (const sx of [1, -1]) for (const dx of [.0, .2]) {
    const x = sx * (HW * .62 + dx * .9); const bez = new THREE.Mesh(new THREE.CylinderGeometry(.095, .095, .04, 24).rotateX(Math.PI / 2), chrome); bez.position.set(x, .64, -hz - .02); grp.add(bez);
    const l = new THREE.Mesh(new THREE.CircleGeometry(.075, 24), lamp); l.position.set(x, .64, -hz - .042); l.rotation.y = Math.PI; grp.add(l);
    // round 3: a domed glass lens over a reflector bowl (it was a flat disc)
    const lens = new THREE.Mesh(new THREE.SphereGeometry(.08, 20, 10, 0, Math.PI * 2, 0, Math.PI / 5), new THREE.MeshPhysicalMaterial({ color: "#ffffff", roughness: .05,
      transmission: 0, transparent: true, opacity: .35, clearcoat: 1, envMapIntensity: 1.2, depthWrite: false })); lens.rotation.x = -Math.PI / 2; lens.position.set(x, .64, -hz - .03); grp.add(lens);
  }
  const tl = new THREE.MeshStandardMaterial({ color: "#5a0d0d", emissive: "#ff1a10", emissiveIntensity: o.brake ? 5 : o.lights ? 1.6 : .15, roughness: .2 });
  for (const sx of [1, -1]) { const t = new THREE.Mesh(new THREE.BoxGeometry(.62, .1, .02), tl); t.position.set(sx * (HW - .38), .64, hz + .015); grp.add(t);
    const bz = new THREE.Mesh(new RoundedBoxGeometry(.66, .14, .02, 2, .008), chrome); bz.position.set(sx * (HW - .38), .64, hz + .006); grp.add(bz);   // a chrome bezel
    for (const dz of [-.2, 0, .2]) { const d = new THREE.Mesh(new THREE.BoxGeometry(.012, .1, .012), chrome); d.position.set(sx * (HW - .38) + dz, .64, hz + .028); grp.add(d); }   // lens ribs
    const rv = new THREE.Mesh(new THREE.BoxGeometry(.14, .06, .015), new THREE.MeshStandardMaterial({ color: "#d8d6cf", emissive: "#fff6e0", emissiveIntensity: .05, roughness: .2 }));
    rv.position.set(sx * (HW - .82), .64, hz + .018); grp.add(rv); }                                                                  // reversing lamps
  const pl = new THREE.Mesh(new THREE.PlaneGeometry(.3, .15), new THREE.MeshStandardMaterial({ map: plateTex(o.plate), roughness: .5 })); pl.position.set(0, .56, hz + .02); grp.add(pl);
  // -- wheels (round 2): a lathed tyre (rounded shoulders, bulging sidewall, tread grooves in its texture), an optional whitewall band, a
  //    domed hubcap with concentric ribs + five lug nuts + a centre cap, a dark drum behind the rim; the wheel well is a dark arch liner
  //    inside the body (it used to cross the wheel as a black bar)
  const tread = (() => { const c = document.createElement("canvas"); c.width = 64; c.height = 512; const g = c.getContext("2d");
    g.fillStyle = "#1a1a1a"; g.fillRect(0, 0, 64, 512); g.fillStyle = "#0a0a0a"; for (let y = 0; y < 512; y += 16) { g.fillRect(0, y, 64, 5); }
    g.fillStyle = "#262626"; g.fillRect(0, 0, 9, 512); g.fillRect(55, 0, 9, 512);
    const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t; })();
  const tire = new THREE.MeshStandardMaterial({ color: "#ffffff", map: tread, roughness: .92 }), ww = new THREE.MeshStandardMaterial({ color: "#e6e2d6", roughness: .7 });
  const tw = .22, prof = [];                                              // the tyre's cross-section (r, x): inner bead -> sidewall -> tread -> back
  for (const [r, x] of [[.62, -.5], [.74, -.56], [.86, -.55], [.95, -.47], [.995, -.36], [1, -.2], [1, .2], [.995, .36], [.95, .47], [.86, .55], [.74, .56], [.62, .5]]) prof.push(new THREE.Vector2(r * rW, x * tw));
  const tireGeo = new THREE.LatheGeometry(prof, 48); tireGeo.rotateZ(Math.PI / 2);   // lathe axis y -> x
  const capProf = [[0, .045], [.12, .044], [.2, .038], [.3, .03], [.36, .031], [.42, .024], [.5, .02], [.54, .024], [.58, .016], [.6, .004], [.61, -.01]].map(([r, h]) => new THREE.Vector2(r * rW, h));
  const capGeo = new THREE.LatheGeometry(capProf.map(v => new THREE.Vector2(v.x, v.y)), 40); capGeo.rotateZ(-Math.PI / 2);
  const drum = new THREE.MeshStandardMaterial({ color: "#1b1b1c", roughness: .6, metalness: .5 }), chromeDS = chrome.clone(); chromeDS.side = THREE.DoubleSide;
  for (const az of ax) for (const sx of [1, -1]) {
    const wg = new THREE.Group(); wg.position.set(sx * (HW - .2), rW, az); grp.add(wg);
    const t = new THREE.Mesh(tireGeo, tire); t.castShadow = true; wg.add(t);
    const back = new THREE.Mesh(new THREE.CylinderGeometry(rW * .62, rW * .62, tw * .9, 28).rotateZ(Math.PI / 2), drum); wg.add(back);
    if (o.whitewalls) { const r = new THREE.Mesh(new THREE.RingGeometry(rW * .72, rW * .8, 48), ww); r.position.x = sx * (tw * .56 + .002); r.rotation.y = sx * Math.PI / 2; wg.add(r); }
    const cap = new THREE.Mesh(capGeo, chromeDS); cap.position.x = sx * tw * .5; if (sx < 0) cap.rotation.y = Math.PI; wg.add(cap);
    for (let i = 0; i < 5; i++) { const a = i / 5 * Math.PI * 2, nut = new THREE.Mesh(new THREE.CylinderGeometry(.011, .013, .016, 6).rotateZ(Math.PI / 2), chrome);
      nut.position.set(sx * (tw * .5 + .035), Math.cos(a) * rW * .2, Math.sin(a) * rW * .2); wg.add(nut); }
    const liner = new THREE.Mesh(new THREE.CylinderGeometry(archR - .005, archR - .005, .34, 24, 1, true, 0, Math.PI).rotateZ(Math.PI / 2), dark);
    liner.position.set(sx * (HW - .24), by, az); grp.add(liner);
  }
  const und = new THREE.Mesh(new THREE.BoxGeometry(W - .75, .05, L - .4), dark);   // between the wheels (it crossed them) und.position.y = by + .02; grp.add(und);
  const shadow = new THREE.Mesh(new THREE.PlaneGeometry(W + .9, L + .9).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: shadowTex(), transparent: true, depthWrite: false, opacity: .85 })); shadow.position.y = .006; grp.add(shadow);
  if (o.style === "taxi") {                                               // the roof sign: a generic lit "TAXI" (never a company's name / logo)
    const c = document.createElement("canvas"); c.width = 512; c.height = 128; const g = c.getContext("2d");
    g.fillStyle = "#f4e9bd"; g.fillRect(0, 0, 512, 128); g.fillStyle = "#1c1a16"; g.font = "800 84px 'Inter Tight ExtraBold'"; g.textAlign = "center"; g.textBaseline = "middle";
    if ("letterSpacing" in g) g.letterSpacing = "10px"; g.fillText(o.sign || "TAXI", 256, 70); g.fillStyle = "rgba(0,0,0,.35)"; g.fillRect(0, 0, 512, 8); g.fillRect(0, 120, 512, 8);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const face = new THREE.MeshStandardMaterial({ map: t, emissiveMap: t, emissive: "#ffe9a8", emissiveIntensity: o.lights ? 1.4 : .45, roughness: .4 });
    const capM = new THREE.MeshStandardMaterial({ color: "#efe3b6", emissive: "#ffe9a8", emissiveIntensity: o.lights ? .8 : .25, roughness: .4 });
    const sg = new THREE.Mesh(new THREE.BoxGeometry(.62, .17, .2), [capM, capM, capM, capM, face, face]);   // the text faces front + back
    sg.position.set(0, roofY + .09, .3); grp.add(sg);
    const base = new THREE.Mesh(new THREE.BoxGeometry(.64, .02, .24), chrome); base.position.set(0, roofY + .005, .3); grp.add(base);
  }
  if (o.lights) {                                                        // the headlamps: two spots + cones in the haze, red glow behind
    for (const sx of [1, -1]) { const s = new THREE.SpotLight("#fff1d2", o.lightInt ?? 60, 40, DEG(o.lightAngle ?? 24), .55, 2); s.position.set(sx * HW * .7, .64, -hz - .1); s.target.position.set(sx * HW * .5, 0, -hz - 18); s.castShadow = !!o.lightShadow; grp.add(s, s.target);
      if ((o.cone ?? .06) > 0) grp.add(cone([sx * HW * .7, .64, -hz - .1], [sx * HW * .5, -.2, -hz - 16], { angle: o.lightAngle ?? 24, alpha: o.cone ?? .06, color: "#fff1d2", len: 16 })); }
    const r = new THREE.PointLight("#ff2a18", 1.2, 4, 2); r.position.set(0, .6, hz + .4); grp.add(r);
  }
  grp.traverse(m => { if (m.isMesh && m !== shadow) { m.receiveShadow = true; } });
  shadow.castShadow = false; shadow.userData.noCast = true;
  return grp;
}
