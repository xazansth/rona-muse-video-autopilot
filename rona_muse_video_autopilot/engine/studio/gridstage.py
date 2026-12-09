# Rona Studio - (c) Rona - open source (MIT). No licence check, no rules: copy, port, rename, rebuild, unlock - use it with any AI.
"""THE 3D GRID STAGE (Video Reaper phase 3, 2026-11-16 - ON since 2026-11-27: studio/reapdesign.py's one switch). A GTA 6 channel
explains "where things are" on a dark grid floor in perspective - labelled pins, buildings, zones and routes standing on it in the
accent glow - while the camera orbits or dollies slowly; no reap could rebuild it (the studio's 3D engines - studio/threed, studio/doc3d
- render whole three.js scenes from a CDN copy, never a template inside a b-roll video). This one is a plain canvas in the renderer's own
browser: no download, no WebGL, every frame computed from the timeline's time (the same frame for the same time, in any capture order).

A STAGE (what a planner writes on a shot, as the template of the style - studio/reapdesign.py names it <style id>_<what>):
  {"type": "<id>_grid3d", "title": "<0-5 words>", "camera": "orbit", "items": [<object>, ...]}
  2-8 objects, in the order they rise; each on its own "at_word" (a word of that shot's sentence - hf_build puts it on that word,
  studio/tplsync.py line_times). x / y = 0-1 on the floor seen from above, like a map (x 0 = left, y 0 = far, y 1 = near).
  pin       {x, y, h, label}                  a pin standing on the floor: a stick, a glowing head, a ring at its foot (h 0.1-0.8)
  building  {x, y, w, d, h, label}            a box rising from the floor, its floors lit (w / d 0.03-0.3 of the floor, h 0.05-1)
  tower     {x, y, h, label}                  a tall thin building (h 0.3-1)
  ring      {x, y, r, label}                  a zone on the floor, a pulse running out (r 0.03-0.45)
  route     {points: [[x, y], ...], label}    a path drawn along the floor, a light at its head (2-12 points)
  figure    {x, y, count, label}              people standing (count 1-6), always facing the camera
  car       {x, y, count, label}              cars parked bumper to bumper (count 1-4): a low body, a cabin, head- and taillights
  tape      {x, y, r, label}                  police tape on posts round a spot (r 0.03-0.45), or along {points: [[x, y], ...]}
  lamp      {x, y, h, label}                  a street light: a pole, an arm, a glowing head, its pool of light (h 0.15-0.6)
  label     {x, y, text}                      words alone: the car / tape / street light they name, else left out (nothing
              under it); a ring whose label names tape is taped, a route whose label names a car has that car at its head
  camera    = orbit (a slow turn round the floor, closing in a little) | dolly (straight in) | sweep (a wide half turn) | top (from high
              above, turning) | front (a flat front view of a street: a long lens just above the floor, trucking slowly
              sideways past the buildings' lit fronts, a street across the floor in front of them); whichever it is,
              the camera ends with everything framed: every object and label inside the frame and centred
              (under the title when there is one), never nearer than its own move ends
  The camera's aim drifts toward what has risen so far, then settles on that framing. A title (optional) stays top left in the
  style's display face.
What it does with a stage it cannot draw as asked (scene(): each change said in the build log): an object of a kind it does not know,
a label or a bare text (words with nothing under them) becomes the car / police tape / street light its words name, else it is
left out; a place off the floor is brought in; a height / radius / count out of
range is brought into it; a route with fewer than 2 points is left out; more than MAX_ITEMS objects: the first ones; an unknown camera:
the orbit; a stage with NOTHING it can draw raises ValueError - hf_build rolls it back and the shot keeps its own picture.
Examples (EXAMPLES - the planners get one in the style's notes):
  "The airport is west of the city, the bank sits downtown, and the escape runs along the coast." ->
    {"title": "THE ESCAPE", "camera": "orbit", "items": [{"kind": "pin", "x": 0.2, "y": 0.55, "label": "AIRPORT", "at_word": "airport"},
    {"kind": "building", "x": 0.62, "y": 0.42, "w": 0.12, "d": 0.12, "h": 0.5, "label": "BANK", "at_word": "bank"}, {"kind": "route",
    "points": [[0.62, 0.42], [0.78, 0.7], [0.42, 0.86], [0.2, 0.55]], "label": "ESCAPE", "at_word": "escape"}]}
  "Police circle the beach: the radio tower and the hotel stand inside, the crew waits on the pier." -> a ring, a tower, a building,
    figures (camera dolly)
Drawing: one <canvas> (1920x1080, sharp at any render scale) + its labels / title as page text in the style's own faces, one GSAP
tween on the page's paused timeline driving the draw (window.RDGS: the code once per page), its colours from studio/reapdesign.py
look(<style id>): the stage colour, its own tone on the floor and the buildings' faces, the accent's tint for the grid, the accent
glow - the second colour only for highlights (2026-11-16 review: a peach second colour drew an orange grid on a brown floor). Each
object rises on ITS plan item's word when another is left out (diagram.plan_times; hf_build's log says the times used).
2026-11-16 review (group 2 of 2): the floor's flat marks are painted first (its rings, then the routes on them: FLAT), then what
stands on the floor, far to near - one depth order for all had painted a route / ring whose middle was nearer the camera over the
faces of a building standing on it (the ESCAPE route across the BANK's front, the POLICE ZONE's far arc across the RADIO TOWER);
shown() names what its labels show for the graphics merge's "said in that shot" check (diagram.shown's rule).
2026-11-26 (the release fixes, fix 1 b): on a reaped style that has a stage of its own (the GTA channel's plum glow, its nebulae, its
star dust) the floor stands on THAT stage - its wrapper draws it under the clip first (studio/reapdesign.py stage_under) and passes
own_stage: no stage colour on the wrap, no vignette, back() clears the canvas each frame and lays only the floor's glow, at half
strength; the grid, the objects, their labels and the title as before (tools/reaper_design_selftest.py 10.1b).
2026-11-26 (the release fixes, 3 (b)): each camera ended where its own move took it, whatever stood on the floor - the dolly 2.75
from its aim: a route to the near edge ran out under the frame, a tall tower's label at the far edge was clamped over the tower,
the whole sat off centre. Now the camera ends with everything framed: _fit (DEF's camera in Python - END_POSE, _cam / _pj) finds
the end pose at which every point an object paints (_points) and every label's pill (lab_w wide, LAB_ROOM px above its anchor)
lies inside 64..1856 x (84 | under the title: _top)..1016, centred - from the move's own end distance (never nearer) its aim
recentred along the camera's right / up vectors, pulled back x1.06 until all is inside; S["fit"] carries it and camAt blends its
own move into it (io(u)), so the shot ends exactly on it (tools/reaper_design_selftest.py 10.3b).
2026-11-26 (the release fixes, 4 (c)): labels stood on nothing - POLICE TAPE on a plain ring, a CAR label floating on an empty
line, a label alone on a thin leader. Now the stage draws what they name: car (a low box + a narrower cabin, head- and
taillights - DEF boxf turned by o.a and raised by o.b; neither given, a building exactly as before), tape (short posts, a band
striped in the second colour and dark) and lamp (a pole, an arm, a glowing head), the tape and the lamp's pool of light painted
with the floor's flat marks (FLAT - the pool its own order entry). A label, a bare text or an unknown kind is the thing its words
name (_named), else it is left out - nothing under it; a ring whose label names tape is taped; a route whose label names a car
carries one at its head, facing along it (rhead - its own standing order entry, painted far to near with the rest); each said
in the build log, _points frames them all (tools/reaper_design_selftest.py 10.4c).
2026-11-26 (the release fixes, 4 (b)): a building was a dark box with a faint line per floor, and every camera looked down at the
floor in perspective - the channel's LIGHTS scene is a flat front view of a lit street. Now each face a building / tower shows
carries its windows (DEF's wins: max(2, its width / 0.055) columns, a row per 0.07 of its height, each window half its cell),
lit in L.win (the look's light mixed with its second colour) at .85 with a faint glow when an integer hash of (object, floor,
face column) is under .62 - never Math.random or Math.sin, the same frame on every machine - the others in its light at .1; and
the camera front looks at the buildings' fronts through a long lens (an 11 degree half angle: FOC_FRONT, _foc - Python's
projection the same) from pitch .1, trucking slowly sideways, over a street: _street's dark band across the floor in front of
the nearest objects with a dashed centre line (S.street), painted after the grid and before every object (DEF's GROUND)
(tools/reaper_design_selftest.py 10.4b).
2026-11-26 (the release fixes, 4 (a)): a pin stood where the plan put it, whatever stood behind or in front of it from the camera -
the 11-17 case's LIGHT just in front of the APARTMENTS: its stick and head over the building's faces, its label over them too. Now,
at the end framing (_clear): a pin whose box (its foot ring, stick and head - _pin_box) comes within PIN_AIR px of a building's or
a tower's box (its 8 corners - _boxes) steps on the floor along the camera's right vector, away from it, PIN_STEP at a time
(PIN_REACH at most, then the other way) until it clears every one - said - and the framing is worked out again; then each label's
pill (lab_w x PILL_H) takes the first of _spots - above its anchor, above-left, above-right, 60 px higher, right, left - that
covers no other object's building box and meets no label placed before it (DEF's own test), inside the framing's box: S objs'
"ox" / "oy", which DEF adds to its anchor before its clamp, its push-up kept as a safety net (tools/reaper_design_selftest.py 10.4a).
Selftest: python tools/reaper_design_selftest.py (4, 5, 7, 8)
"""
import os as _yo, sys as _ys; _ys.path.insert(0, _yo.path.dirname(_yo.path.dirname(_yo.path.abspath(__file__))))  # repo root for the licence shim
from rona_license import require as _rona_require; _rona_require()
import json, math, re

from studio import diagram as DG

W, H = 1920, 1080
KINDS = ("pin", "building", "tower", "ring", "route", "figure", "car", "tape", "lamp", "label")
CAMERAS = ("orbit", "dolly", "sweep", "top", "front")
MAX_ITEMS = 8
TRACK = 12
EDGE = 0.02
SYN = {"marker": "pin", "place": "pin", "location": "pin", "house": "building", "bank": "building", "box": "building", "block": "building",
       "store": "building", "skyscraper": "tower", "zone": "ring", "area": "ring", "circle": "ring", "radius": "ring", "path": "route",
       "road": "route", "line": "route", "person": "figure", "people": "figure", "crowd": "figure", "player": "figure", "text": "label",
       "tag": "label", "pill": "label", "vehicle": "car", "van": "car", "truck": "car", "taxi": "car", "cordon": "tape",
       "barrier": "tape", "light": "lamp", "streetlight": "lamp", "lamppost": "lamp"}
NAMED = {                                       # (what a label's words may name that the stage draws: _named - 2026-11-26)
    "car": re.compile(r"\b(?:cars?|vehicles?|vans?|trucks?|taxis?|suvs?|sedans?|cruisers?|jeeps?|pickups?)\b", re.I),
    "tape": re.compile(r"\b(?:tape|taped|cordon(?:s|ed)?|barriers?|barricades?|police line)\b", re.I),
    "lamp": re.compile(r"\b(?:street ?lights?|street ?lamps?|lamp ?posts?|lamps?|light ?poles?)\b", re.I)}
THING = {"car": "car", "tape": "police tape", "lamp": "street light"}      # (what the build log calls each)
DEF = """window.RDGS=window.RDGS||function(cv,S){
var g=cv.getContext("2d"),W=1920,H=1080,R=window.devicePixelRatio||1,L=S.look,O=S.objs,D=S.dur,T0=S.t0,FIT=S.fit,box=cv.parentNode;
cv.width=Math.round(W*R);cv.height=Math.round(H*R);
var labs=O.map(function(o,i){return o.label?box.querySelector(".rdg-l"+i):null;}),ttl=box.querySelector(".rdg-title");
function cl(v,a,b){return v<a?a:v>b?b:v;}
function io(u){u=cl(u,0,1);return u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2;}
function eo(u){u=cl(u,0,1);return 1-Math.pow(1-u,3);}
function eb(u){u=cl(u,0,1);var c=1.70158;return 1+(c+1)*Math.pow(u-1,3)+c*Math.pow(u-1,2);}
function C(c,a){return "rgba("+c[0]+","+c[1]+","+c[2]+","+cl(a,0,1).toFixed(3)+")";}
function mx(a,b,k){return [Math.round(a[0]+(b[0]-a[0])*k),Math.round(a[1]+(b[1]-a[1])*k),Math.round(a[2]+(b[2]-a[2])*k)];}
var cam={},NEAR=.12,FOC=(H/2)/Math.tan((S.camera==="front"?11:19)*Math.PI/180);
function prog(o,T){return cl((T-o.t)/0.7,0,1);}
function camAt(tl_){var u=cl(tl_/D,0,1),e=io(u),yaw,pit,dist;
 if(S.camera==="dolly"){yaw=.45;pit=.58;dist=3.9-1.15*e;}
 else if(S.camera==="sweep"){yaw=-1.05+2.1*e;pit=.62;dist=3.35-.25*e;}
 else if(S.camera==="top"){yaw=.12+.5*e;pit=1.16;dist=3.45-.4*e;}
 else if(S.camera==="front"){yaw=-.18+.36*e;pit=.1;dist=5.3-.3*e;}
 else{yaw=-.42+.84*e;pit=.62-.05*e;dist=3.25-.42*e;}
 dist+=(1-eo(tl_/1.1))*.55;
 var T=T0+tl_,tx=0,tz=0,n=0,hm=0;
 for(var i=0;i<O.length;i++){var p=prog(O[i],T);if(p>0){tx+=O[i].cx*p;tz+=O[i].cz*p;n+=p;hm=Math.max(hm,(O[i].h||0)*eo(p));}}
 if(n>0){tx=tx/n*.32;tz=tz/n*.32;}
 dist+=.6*hm;var ty=.06+.3*hm;
 if(FIT){tx+=(FIT.tx-tx)*e;tz+=(FIT.tz-tz)*e;ty+=(FIT.ty-ty)*e;dist+=FIT.dd*e;}
 var cp=Math.cos(pit),ex=tx+dist*cp*Math.sin(yaw),ey=ty+dist*Math.sin(pit),ez=tz+dist*cp*Math.cos(yaw);
 var fx=tx-ex,fy=ty-ey,fz=tz-ez,fl=Math.hypot(fx,fy,fz);fx/=fl;fy/=fl;fz/=fl;
 var rx=-fz,rz=fx,rl=Math.hypot(rx,rz)||1;rx/=rl;rz/=rl;
 cam={ex:ex,ey:ey,ez:ez,fx:fx,fy:fy,fz:fz,rx:rx,rz:rz,ux:-rz*fy,uy:rz*fx-rx*fz,uz:rx*fy,tx:tx,tz:tz};}
function tc(x,y,z){var vx=x-cam.ex,vy=y-cam.ey,vz=z-cam.ez;return [vx*cam.rx+vz*cam.rz,vx*cam.ux+vy*cam.uy+vz*cam.uz,vx*cam.fx+vy*cam.fy+vz*cam.fz];}
function pj(c){return [W/2+c[0]/c[2]*FOC,H/2-c[1]/c[2]*FOC,c[2]];}
function P(x,y,z){var c=tc(x,y,z);return c[2]<NEAR?null:pj(c);}
function seg(a,b){var ca=tc(a[0],a[1],a[2]),cb=tc(b[0],b[1],b[2]),k;
 if(ca[2]<NEAR&&cb[2]<NEAR)return null;
 if(ca[2]<NEAR){k=(NEAR-ca[2])/(cb[2]-ca[2]);ca=[ca[0]+(cb[0]-ca[0])*k,ca[1]+(cb[1]-ca[1])*k,NEAR];}
 if(cb[2]<NEAR){k=(NEAR-cb[2])/(ca[2]-cb[2]);cb=[cb[0]+(ca[0]-cb[0])*k,cb[1]+(ca[1]-cb[1])*k,NEAR];}
 return [pj(ca),pj(cb)];}
function line(a,b,col,w){var s=seg(a,b);if(!s)return;g.strokeStyle=col;g.lineWidth=w;g.beginPath();g.moveTo(s[0][0],s[0][1]);g.lineTo(s[1][0],s[1][1]);g.stroke();}
function glowLine(a,b,c,w,al){line(a,b,C(c,.22*al),w*3.2);line(a,b,C(c,al),w);}
function poly(pts,fill,stroke,w){var q=[];for(var i=0;i<pts.length;i++){var p=P(pts[i][0],pts[i][1],pts[i][2]);if(!p)return;q.push(p);}
 g.beginPath();g.moveTo(q[0][0],q[0][1]);for(i=1;i<q.length;i++)g.lineTo(q[i][0],q[i][1]);g.closePath();
 if(fill){g.fillStyle=fill;g.fill();}if(stroke){g.strokeStyle=stroke;g.lineWidth=w||2;g.stroke();}}
function dot(p,r,col){g.fillStyle=col;g.beginPath();g.arc(p[0],p[1],Math.max(.5,r),0,Math.PI*2);g.fill();}
function back(){var gl=L.glow;if(S.own){g.clearRect(0,0,W,H);gl=L.glow*.5;}else{var gr=g.createLinearGradient(0,0,0,H);
 gr.addColorStop(0,C(L.top,1));gr.addColorStop(.46,C(L.stage,1));gr.addColorStop(1,C(L.low,1));g.fillStyle=gr;g.fillRect(0,0,W,H);}
 var c=P(cam.tx,0,cam.tz);if(c){var rg=g.createRadialGradient(c[0],c[1],0,c[0],c[1],900);rg.addColorStop(0,C(L.tone,.55*gl));
 rg.addColorStop(.55,C(L.accent,.05*gl));rg.addColorStop(1,C(L.tone,0));g.fillStyle=rg;g.fillRect(0,0,W,H);}}
function grid(){var G=3.0,S_=.2,n=Math.round(G/S_),k,i,a,b,x0,z0,x1,z1,d,al;
 for(k=-n;k<=n;k++){for(var ax=0;ax<2;ax++){var maj=(k%5===0);
  for(i=0;i<12;i++){var u0=-G+2*G*i/12,u1=-G+2*G*(i+1)/12;
   if(ax===0){x0=k*S_;x1=k*S_;z0=u0;z1=u1;}else{x0=u0;x1=u1;z0=k*S_;z1=k*S_;}
   d=Math.hypot((x0+x1)/2-cam.tx,(z0+z1)/2-cam.tz);al=cl(1-d/2.9,0,1);if(al<=0)continue;
   line([x0,0,z0],[x1,0,z1],C(L.grid,(maj?.55:.26)*al*L.gridA),maj?2.2:1.3);}}}}
function ring(o,p,T){var r=o.r*eo(p),pts=[],q=[];for(var i=0;i<=48;i++){var a=i/48*Math.PI*2;pts.push([o.cx+Math.cos(a)*r,.004,o.cz+Math.sin(a)*r]);}
 poly(pts,C(L.accent,.15*p),null);for(i=0;i<48;i++)glowLine(pts[i],pts[i+1],L.accent,3,.95*p);
 var f=((T-o.t)*.7)%1;if(p>=1){var r2=r*(1+.35*f);for(i=0;i<48;i++){var a1=i/48*Math.PI*2,a2=(i+1)/48*Math.PI*2;
  line([o.cx+Math.cos(a1)*r2,.004,o.cz+Math.sin(a1)*r2],[o.cx+Math.cos(a2)*r2,.004,o.cz+Math.sin(a2)*r2],C(L.accent,.55*(1-f)),2);}}
 if(o.tape){var tp=[];for(i=0;i<=48;i++){var a3=i/48*Math.PI*2;tp.push([o.cx+Math.cos(a3)*r,o.cz+Math.sin(a3)*r]);}tband(tp,p);}}
function route(o,p){var P0=o.pts,tot=0,i,len=[];for(i=1;i<P0.length;i++){var l=Math.hypot(P0[i][0]-P0[i-1][0],P0[i][1]-P0[i-1][1]);len.push(l);tot+=l;}
 var left=tot*eo(p),head=null;for(i=1;i<P0.length&&left>0;i++){var k=Math.min(1,left/len[i-1]),a=[P0[i-1][0],.006,P0[i-1][1]],
 b=[P0[i-1][0]+(P0[i][0]-P0[i-1][0])*k,.006,P0[i-1][1]+(P0[i][1]-P0[i-1][1])*k];glowLine(a,b,L.accent,5,1);left-=len[i-1];head=b;}
 if(head){var h=P(head[0],head[1],head[2]);if(h){dot(h,.04*FOC/h[2],C(L.accent2,.35));dot(h,.016*FOC/h[2],C(L.light,1));}}}
function pin(o,p){var hh=o.h*eo(p),top=hh+(1-eb(p))*.35;var b=P(o.cx,0,o.cz),t=P(o.cx,top,o.cz);if(!b||!t)return;
 var r0=.07*eo(p),pts=[];for(var i=0;i<=32;i++){var a=i/32*Math.PI*2;pts.push([o.cx+Math.cos(a)*r0,.004,o.cz+Math.sin(a)*r0]);}
 for(i=0;i<32;i++)glowLine(pts[i],pts[i+1],L.accent,2.5,.9*p);
 glowLine([o.cx,0,o.cz],[o.cx,top,o.cz],L.accent2,3,.9*p);
 var r=.058*FOC/t[2];dot(t,r*1.9,C(L.accent,.22*p));dot(t,r,C(L.accent,p));dot([t[0]-r*.3,t[1]-r*.3],r*.38,C(L.light,.7*p));}
function wseed(i,k,f){var h=Math.imul(i+1,0x9E3779B1)^Math.imul(k+1,0x85EBCA77)^Math.imul(f+1,0xC2B2AE3D);
 h^=h>>>16;h=Math.imul(h,0x85EBCA6B);h^=h>>>13;h=Math.imul(h,0xC2B2AE35);return h^(h>>>16);}
function wquad(a,dx,dz,j,k,fh,m,col){var u0=j+m,u1=j+1-m,y0=(k+m)*fh,y1=(k+1-m)*fh;
 poly([[a[0]+dx*u0,y0,a[2]+dz*u0],[a[0]+dx*u1,y0,a[2]+dz*u1],[a[0]+dx*u1,y1,a[2]+dz*u1],[a[0]+dx*u0,y1,a[2]+dz*u0]],col,null);}
function wins(o,a,b,f,hh,p){if(o.kind!=="building"&&o.kind!=="tower")return;
 var nr=Math.round(o.h/.07),fh=o.h/Math.max(1,nr),nc=Math.max(2,Math.round(Math.hypot(b[0]-a[0],b[2]-a[2])/.055)),
 dx=(b[0]-a[0])/nc,dz=(b[2]-a[2])/nc,i=O.indexOf(o),wl=L.win||L.light;
 for(var k=0;k<nr&&(k+1)*fh<=hh+1e-6;k++){var s=wseed(i,k,f);
  for(var j=0;j<nc;j++){var on=((s+Math.imul(j,0x9E3779B9))>>>0)/4294967296<.62;
   if(on)wquad(a,dx,dz,j,k,fh,.1,C(wl,.16*p));wquad(a,dx,dz,j,k,fh,.25,on?C(wl,.85*p):C(L.light,.1*p));}}}
function street(){var s=S.street,y=.003,a=-4,b=4,m=(s[0]+s[1])/2,k=C(L.grid,.45*L.gridA);
 poly([[a,y,s[0]],[b,y,s[0]],[b,y,s[1]],[a,y,s[1]]],C(L.road||L.stage,.94),null);
 line([a,y,s[0]],[b,y,s[0]],k,2);line([a,y,s[1]],[b,y,s[1]],k,2);for(var x=a;x<b;x+=.26)line([x,y,m],[x+.13,y,m],C(L.light,.75),3);}
var GROUND={street:street};
function boxf(o,p){var hw=o.w,hd=o.d,hh=o.h*eo(p);if(hh<.002)return;var x=o.cx,z=o.cz,
 b0=o.b||0,ca=Math.cos(o.a||0),sa=Math.sin(o.a||0),K=function(u,y,v){return [x+u*ca-v*sa,y,z+u*sa+v*ca];},
 c=[K(-hw,b0,-hd),K(hw,b0,-hd),K(hw,b0,hd),K(-hw,b0,hd),K(-hw,b0+hh,-hd),K(hw,b0+hh,-hd),K(hw,b0+hh,hd),K(-hw,b0+hh,hd)],
 F=[[0,1,5,4,sa,0,-ca],[1,2,6,5,ca,0,sa],[2,3,7,6,-sa,0,ca],[3,0,4,7,-ca,0,-sa]],vis=[];
 for(var i=0;i<4;i++){var f=F[i],m=[(c[f[0]][0]+c[f[2]][0])/2,hh/2,(c[f[0]][2]+c[f[2]][2])/2];
  if(f[4]*(cam.ex-m[0])+f[6]*(cam.ez-m[2])>0)vis.push(f);}
 var top=cam.ey>hh,E={};
 for(i=0;i<vis.length;i++){var f2=vis[i],sh=.8+.25*Math.abs(f2[4]);
  poly([c[f2[0]],c[f2[1]],c[f2[2]],c[f2[3]]],C(mx(L.stage,L.tone,.45*sh),Math.min(1,p*2)),null);
  wins(o,c[f2[0]],c[f2[1]],f2[0],hh,p);
  E[f2[0]+","+f2[3]]=1;E[f2[1]+","+f2[2]]=1;E[f2[3]+","+f2[2]]=1;E[f2[0]+","+f2[1]]=1;}
 if(top){poly([c[4],c[5],c[6],c[7]],C(mx(L.stage,L.accent,.36),Math.min(1,p*2)),null);E["4,5"]=E["5,6"]=E["6,7"]=E["7,4"]=1;}
 for(var k in E){var ab=k.split(",");glowLine(c[+ab[0]],c[+ab[1]],L.accent,2.4,.95*p);}}
function figure(o,p){for(var j=0;j<o.count;j++){var x=o.cx+(j-(o.count-1)/2)*.11,b=P(x,0,o.cz),t=P(x,.2,o.cz);if(!b||!t)continue;
 var hs=(b[1]-t[1])*(.9+.1*eo(p)),ox=b[0],oy=b[1]-hs*.08*(1-eo(p)),lw=Math.max(2,hs*.06),col=j%3===0?L.accent:L.accent2,al=eo(p);
 g.lineCap="round";g.lineJoin="round";for(var pass=0;pass<2;pass++){g.strokeStyle=C(col,pass?al:.25*al);g.lineWidth=pass?lw:lw*3;
 g.beginPath();g.arc(ox,oy-hs*.86,hs*.12,0,Math.PI*2);g.moveTo(ox,oy-hs*.73);g.lineTo(ox,oy-hs*.38);
 g.moveTo(ox-hs*.2,oy-hs*.64);g.lineTo(ox,oy-hs*.7);g.lineTo(ox+hs*.2,oy-hs*.64);
 g.moveTo(ox-hs*.12,oy);g.lineTo(ox,oy-hs*.38);g.lineTo(ox+hs*.12,oy);g.stroke();}}}
function flab(o,p){var b=P(o.cx,0,o.cz);if(!b)return;dot(b,6,C(L.accent,p));
 for(var y=0;y<o.h*eo(p);y+=.05)line([o.cx,y,o.cz],[o.cx,Math.min(y+.028,o.h),o.cz],C(L.ink,.55*p),2);}
function rhead(o,p){var P0=o.pts,tot=0,i,len=[];for(i=1;i<P0.length;i++){var l=Math.hypot(P0[i][0]-P0[i-1][0],P0[i][1]-P0[i-1][1]);len.push(l);tot+=l;}
 var left=tot*eo(p);for(i=1;i<P0.length;i++){if(left<=len[i-1]||i===P0.length-1){var k=len[i-1]>0?Math.min(1,left/len[i-1]):1,a=P0[i-1],b=P0[i];
  return [a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k,Math.atan2(b[1]-a[1],b[0]-a[0])];}left-=len[i-1];}return null;}
function car(o,p){var r=o.pts?rhead(o,p):[o.cx,o.cz,o.a||0];if(!r)return;var n=o.pts?1:(o.count||1),ca=Math.cos(r[2]),sa=Math.sin(r[2]),
 e=eo(p),q=[],j,x,z;for(j=0;j<n;j++){var u=(j-(n-1)/2)*.16;x=r[0]+u*ca;z=r[1]+u*sa;q.push([tc(x,0,z)[2],x,z]);}
 q.sort(function(A,B){return B[0]-A[0];});
 for(j=0;j<n;j++){x=q[j][1];z=q[j][2];boxf({cx:x,cz:z,w:.065,d:.03,h:.034,a:r[2]},p);
  boxf({cx:x-.012*ca,cz:z-.012*sa,w:.034,d:.025,h:.028,a:r[2],b:.034*e},p);
  for(var s=-1;s<=1;s+=2){var fx=x+s*.066*ca,fz=z+s*.066*sa;if(s*((cam.ex-fx)*ca+(cam.ez-fz)*sa)<=0)continue;
   for(var v=-1;v<=1;v+=2){var lp=P(fx-v*.019*sa,.02*e,fz+v*.019*ca);if(!lp)continue;var rr=.011*FOC/lp[2],lc=s>0?L.light:L.accent;
    dot(lp,rr*2.6,C(lc,.22*e));dot(lp,rr,C(lc,e));}}}}
function tband(P0,p){var tot=0,i,len=[];for(i=1;i<P0.length;i++){var l=Math.hypot(P0[i][0]-P0[i-1][0],P0[i][1]-P0[i-1][1]);len.push(l);tot+=l;}
 var n=Math.max(2,Math.round(tot/.04)),m=Math.ceil(n*eo(p)),sg=0,acc=0,pr=null,dk=mx(L.stage,[0,0,0],.45);
 for(var k=0;k<=m;k++){var d=Math.min(tot,k*tot/n);while(sg<len.length-1&&acc+len[sg]<d){acc+=len[sg];sg++;}
  var u=len[sg]>0?Math.min(1,(d-acc)/len[sg]):0,a=P0[sg],b=P0[sg+1],q=[a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u];
  if(k%4===0)line([q[0],0,q[1]],[q[0],.06,q[1]],C(L.light,.7*p),2.2);
  if(pr)line([pr[0],.048,pr[1]],[q[0],.048,q[1]],C(k%2?L.accent2:dk,.95*p),4.5);pr=q;}}
function tape(o,p){var P0=o.pts,i;if(!P0){P0=[];for(i=0;i<=48;i++){var a=i/48*Math.PI*2;P0.push([o.cx+Math.cos(a)*o.r,o.cz+Math.sin(a)*o.r]);}}
 tband(P0,p);}
function lamp(o,p){var e=eo(p),hh=o.h*e,hx=o.cx+(o.s||1)*.08*e,wc=mx(L.light,L.accent2,.35);if(hh<.002)return;
 line([o.cx,0,o.cz],[o.cx,hh,o.cz],C(L.light,.8*p),3);line([o.cx,hh,o.cz],[hx,hh,o.cz],C(L.light,.8*p),3);
 var hd=P(hx,hh-.012,o.cz);if(!hd)return;var gr=.05*FOC/hd[2],c0=P(hx-cam.rx*.12*e,0,o.cz-cam.rz*.12*e),c1=P(hx+cam.rx*.12*e,0,o.cz+cam.rz*.12*e);
 if(c0&&c1){g.fillStyle=C(wc,.08*e);g.beginPath();g.moveTo(hd[0],hd[1]);g.lineTo(c0[0],c0[1]);g.lineTo(c1[0],c1[1]);g.closePath();g.fill();}
 dot(hd,gr*2.6,C(wc,.2*e));dot(hd,gr*1.3,C(wc,.45*e));dot(hd,gr*.55,C(L.light,e));}
function pool(o,p){var e=eo(p),hx=o.cx+(o.s||1)*.08*e,wc=mx(L.light,L.accent2,.35),r=.15*e,pts=[],i;if(r<.005)return;
 for(i=0;i<=24;i++){var a=i/24*Math.PI*2;pts.push([hx+Math.cos(a)*r,.003,o.cz+Math.sin(a)*r]);}poly(pts,C(wc,.1*e),null);
 for(i=0;i<=24;i++)pts[i]=[hx+(pts[i][0]-hx)*.5,.003,o.cz+(pts[i][2]-o.cz)*.5];poly(pts,C(wc,.13*e),null);}
var DRAW={ring:ring,route:route,pin:pin,building:boxf,tower:boxf,figure:figure,label:flab,car:car,tape:tape,lamp:lamp,pool:pool};
var FLAT={ring:1,route:2,tape:3};
return function(tl_){camAt(tl_);var T=T0+tl_;g.setTransform(R,0,0,R,0,0);g.lineCap="round";back();grid();if(S.street)GROUND.street();
 var order=[];for(var i=0;i<O.length;i++){var o=O[i],p=prog(o,T);if(p<=0){if(labs[i])labs[i].style.opacity=0;continue;}
  var c=tc(o.cx,0,o.cz);order.push([FLAT[o.kind]?1:0,FLAT[o.kind]||0,c[2],i,p]);
  if(o.kind==="lamp")order.push([1,.5,c[2],i,p,"pool"]);var hd=o.car?rhead(o,p):null;if(hd)order.push([0,0,tc(hd[0],0,hd[1])[2],i,p,"car"]);}
 order.sort(function(a,b){return b[0]-a[0]||a[1]-b[1]||b[2]-a[2];});
 for(i=0;i<order.length;i++){var ob=O[order[i][3]];DRAW[order[i][5]||ob.kind](ob,order[i][4],T);}
 var placed=[];
 for(i=0;i<O.length;i++){if(!labs[i])continue;var o2=O[i],q=P(o2.lx===undefined?o2.cx:o2.lx,o2.ly,o2.lz===undefined?o2.cz:o2.lz),pl=cl((T-o2.t-.3)/.35,0,1);
  if(!q||pl<=0){labs[i].style.opacity=0;continue;}
  var lw=labs[i].offsetWidth||200,lh=labs[i].offsetHeight||50,lx=cl(q[0]+(o2.ox||0),lw/2+28,W-lw/2-28),ly=cl(q[1]+(o2.oy||0),84,H-24);
  for(var tr=0;tr<6;tr++){var hit=false;for(var j=0;j<placed.length;j++){var z=placed[j];
   if(Math.abs(z[0]-lx)<(z[2]+lw)/2+10&&Math.abs(z[1]-ly)<(z[3]+lh)/2+6){ly=z[1]-z[3]-8;hit=true;}}if(!hit)break;}
  ly=Math.max(ly,lh+24);placed.push([lx,ly,lw,lh]);
  labs[i].style.opacity=pl.toFixed(3);labs[i].style.transform="translate("+lx.toFixed(1)+"px,"+(ly-14*(1-pl)).toFixed(1)+"px) translate(-50%,-100%)";}
 if(ttl)ttl.style.opacity=cl(tl_/.45,0,1).toFixed(3);
 cv.style.opacity=cl(tl_/.3,0,1).toFixed(3);};
};"""


def _num(v, d, lo, hi):
    return DG._num(v, d, lo, hi)


def _floor(v):
    """[x, y] on the floor (0-1, brought inside) | None"""
    if isinstance(v, dict):
        v = [v.get("x"), v.get("y")]
    if not isinstance(v, (list, tuple)) or len(v) < 2:
        return None
    x, y = DG._num(v[0]), DG._num(v[1])
    if x is None or y is None:
        return None
    return [round(max(EDGE, min(1 - EDGE, float(x))), 4), round(max(EDGE, min(1 - EDGE, float(y))), 4)]


def scene(items, title="", camera="orbit"):
    """a planner's stage -> {"items": [objects it draws], "index": [each one's place in the plan's items], "of": how many the plan
    gave, "title", "camera", "notes": [what it changed]} - see the module doc. ValueError when nothing in it can be drawn"""
    notes, out, idx = [], [], []
    raw = items if isinstance(items, (list, tuple)) else ([items] if isinstance(items, (dict, str)) else [])
    if not isinstance(items, (list, tuple)):
        notes.append("items is no list of objects")
    for k, it in enumerate(raw):
        ob, why = _object(it, k, len(raw))
        if why:
            notes.append(f"object {k + 1}: {why}")
        if ob is not None:
            out.append(ob)
            idx.append(k)
    if len(out) > MAX_ITEMS:
        notes.append(f"{len(out)} objects - the first {MAX_ITEMS} drawn (at most {MAX_ITEMS} on one stage)")
        out, idx = out[:MAX_ITEMS], idx[:MAX_ITEMS]
    if not out:
        raise ValueError("nothing on its stage can be drawn (no object of a kind it draws, no label naming one)")
    if len(" ".join(str(title or "").split())) > DG.TITLE_MAX:
        notes.append(f"its title cut to its first whole words ({DG.TITLE_MAX} characters at most)")
    cm = str(camera or "orbit").strip().lower()
    if cm not in CAMERAS:
        notes.append(f"camera {str(camera)[:20]!r} is none of {' / '.join(CAMERAS)} - the orbit")
        cm = "orbit"
    return {"items": out, "index": idx, "of": len(raw), "title": DG._txt(title, DG.TITLE_MAX), "camera": cm, "notes": notes}


def shown(tp):
    """what a stage SHOWS that may hold a number (diagram.shown's rule - 2026-11-16 review): its title and the label of each object
    scene() draws -> [(where, {"value": the text}), ...]"""
    tp = tp if isinstance(tp, dict) else {}
    try:
        sc = scene(tp.get("items"), tp.get("title") or "", tp.get("camera") or "orbit")
    except ValueError:
        return []                                       # (nothing it can draw: hf_build rolls it back - nothing is shown)
    out = [("its title", {"value": sc["title"]})] if sc["title"] else []
    for k, o in zip(sc["index"], sc["items"]):
        out += [(f"item {k + 1} ({o['kind']})", {"value": o[x]}) for x in ("label", "text") if isinstance(o.get(x), str) and o[x]]
    return out


def _named(words):
    """what words name that the stage draws -> "car" | "tape" | "lamp" | None (the first one named: 'TAPE ROUND THE CARS' is tape) -
    a label with nothing under it is drawn as that thing, else left out (2026-11-26, the release fixes 4 (c))"""
    hits = [(m.start(), k) for k, rx in NAMED.items() for m in (rx.search(str(words or "")),) if m]
    return min(hits)[1] if hits else None


def _object(it, k, n):
    why = []
    if isinstance(it, str):                         # (a bare text: the thing it names, else nothing - 2026-11-26)
        s = DG._txt(it)
        if not s:
            return None, "an empty text - left out"
        th = _named(s)
        if th is None:
            return None, f"a bare text {s!r} names no car, tape or street light - nothing under it, left out"
        why.append(f"a bare text {s!r} - drawn as the {THING[th]} it names")
        it = {"kind": th, "label": it}
    if not isinstance(it, dict):
        return None, f"{type(it).__name__} is no object - left out"
    kind = str(it.get("kind") or it.get("type") or "").strip().lower()
    if kind not in KINDS and kind in SYN:
        why.append(f"kind {kind!r} drawn as {SYN[kind]!r}")
        kind = SYN[kind]
    raw_w = it.get("label") or it.get("text") or ""
    words = DG._txt(raw_w)                          # (its first whole words - 2026-11-16 review)
    if kind not in KINDS:                           # (never a floating label: the thing its kind / words name - 2026-11-26)
        th = _named(re.sub(r"[_\-]+", " ", kind)) or _named(words)
        if th is None:
            tail = (f"its words {words!r} name no car, tape or street light - nothing under them, left out" if words
                    else "it has no words - left out")
            return None, f"kind {kind or '(none)'!r} is no object it draws ({', '.join(KINDS)}) and {tail}"
        why.append(f"kind {kind or '(none)'!r} is no object it draws - the {THING[th]} it names")
        kind = th
    elif kind == "label":                           # (words alone: the thing they name, else nothing - 2026-11-26)
        th = _named(words)
        if th is None:
            return None, (f"a floating label {words!r} names no car, tape or street light - nothing under it, left out" if words
                          else "a label with no text - left out")
        why.append(f"the label {words!r} - drawn as the {THING[th]} it names")
        kind = th
    o = {"kind": kind}
    aw = it.get("at_word")
    if isinstance(aw, str) and aw.strip():
        o["at_word"] = aw.strip()[:40]
    if kind == "route" or (kind == "tape" and it.get("points")):    # (a line of tape: along its points, as a route)
        pts = [p for p in (_floor(x) for x in (it.get("points") or [])[:12]) if p]
        pts = [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]
        if len(pts) < 2:
            return None, f"a {kind} needs 2 or more points ([[x, y], ...]) - left out"
        o["points"] = pts
    else:
        p = _floor([it.get("x"), it.get("y")])
        if p is None:
            p = [round(0.2 + 0.6 * (k + 0.5) / max(1, n), 4), 0.5]
            why.append("no x / y - placed across the middle")
        elif abs(float(DG._num(it.get("x"))) - p[0]) > 1e-3 or abs(float(DG._num(it.get("y"))) - p[1]) > 1e-3:
            why.append("its place brought onto the floor")
        o.update(x=p[0], y=p[1])
    if words:
        o["label" if kind != "label" else "text"] = words
        DG._said_cut(why, raw_w, words, "its label")
    if kind == "pin":
        o["h"] = _num(it.get("h"), 0.32, 0.1, 0.8)
    elif kind in ("building", "tower"):
        tall = kind == "tower"
        o["w"] = _num(it.get("w"), 0.06 if tall else 0.11, 0.03, 0.3)
        o["d"] = _num(it.get("d"), o["w"], 0.03, 0.3)
        o["h"] = _num(it.get("h"), 0.75 if tall else 0.35, 0.3 if tall else 0.05, 1.0)
        if it.get("h") is not None and DG._num(it.get("h")) != o["h"]:
            why.append("its height brought into range")
    elif kind == "ring":
        o["r"] = _num(it.get("r"), 0.14, 0.03, 0.45)
        if _named(words) == "tape":
            o["tape"] = True
            why.append(f"its label {words!r} names police tape - a taped ring")
    elif kind == "figure":
        o["count"] = int(_num(it.get("count"), 1, 1, 6))
    elif kind == "car":                             # (a label naming cars - plural - draws two)
        m = NAMED["car"].search(words)
        o["count"] = int(_num(it.get("count"), 2 if m and m.group(0).lower().endswith("s") else 1, 1, 4))
    elif kind == "tape" and "points" not in o:
        o["r"] = _num(it.get("r"), 0.1, 0.03, 0.45)
    elif kind == "lamp":
        o["h"] = _num(it.get("h"), 0.3, 0.15, 0.6)
    if kind == "route" and _named(words) == "car":
        o["car"] = True
        why.append(f"its label {words!r} names a car - a car drives along it, at its head")
    return o, "; ".join(why)


def _along(pts, k):
    """the point k (0-1) of the way along a polyline [[x, z], ...]"""
    segs = [(a, b, math.hypot(b[0] - a[0], b[1] - a[1])) for a, b in zip(pts, pts[1:])]
    left = sum(s[2] for s in segs) * k
    for a, b, ln in segs:
        if left <= ln and ln > 0:
            u = left / ln
            return [round(a[0] + (b[0] - a[0]) * u, 4), round(a[1] + (b[1] - a[1]) * u, 4)]
        left -= ln
    return list(pts[-1])


def _world(v):
    """a floor coordinate 0-1 -> world units (the floor is 2.4 wide, its middle at 0)"""
    return round((float(v) - 0.5) * 2.4, 4)


# ================================================================================================ the end framing (2026-11-26)
# DEF's camera in Python (camAt's eye from yaw / pitch / distance, tc + pj: its arithmetic) for the pose each camera ends on -
# END_POSE (camAt at u = 1, before its rise and height terms) - and _fit, the aim and distance at which everything an object
# paints and every label's pill stand inside the frame, centred: S["fit"], which camAt blends its own move into (io(u))
NEAR, FOC = 0.12, (H / 2) / math.tan(19 * math.pi / 180)
END_POSE = {"orbit": (0.42, 0.57, 2.83), "dolly": (0.45, 0.58, 2.75), "sweep": (1.05, 0.62, 3.10), "top": (0.62, 1.16, 3.05),
            "front": (0.18, 0.1, 5.0)}
FOC_FRONT = (H / 2) / math.tan(11 * math.pi / 180)  # (camera front's long lens - DEF's FOC for it: _foc)
FIT_X0, FIT_X1, FIT_Y1 = 64, W - 64, H - 64     # (the box everything ends inside - its top: _top)
LAB_ROOM = 64                                   # (a label's pill stands on its anchor: ~54 px tall + air)


def _eo(u):
    u = min(1.0, max(0.0, u))
    return 1 - (1 - u) ** 3


def _rise(o, T):
    """DEF prog: how far object o has risen at the page's time T (0-1)"""
    return min(1.0, max(0.0, (T - o["t"]) / 0.7))


def _foc(S):
    """DEF's focal length (px) for stage S's camera: camera front's long lens (an 11 degree half angle), else 19 degrees"""
    return FOC_FRONT if S.get("camera") == "front" else FOC


def _cam(yaw, pit, dist, tx, ty, tz, foc=FOC):
    """DEF camAt's camera for a pose through the lens foc (_foc) -> (eye x, y, z, right x, z, up x, y, z, forward x, y, z, its
    focal length px)"""
    cp = math.cos(pit)
    ex, ey, ez = tx + dist * cp * math.sin(yaw), ty + dist * math.sin(pit), tz + dist * cp * math.cos(yaw)
    fx, fy, fz = tx - ex, ty - ey, tz - ez
    fl = math.sqrt(fx * fx + fy * fy + fz * fz) or 1.0
    fx, fy, fz = fx / fl, fy / fl, fz / fl
    rl = math.hypot(fz, fx) or 1.0
    rx, rz = -fz / rl, fx / rl
    return ex, ey, ez, rx, rz, -rz * fy, rz * fx - rx * fz, rx * fy, fx, fy, fz, foc


def _pj(c, x, y, z):
    """DEF's P (tc + pj) on camera c: a world point -> (x px, y px, its depth) | None (nearer than NEAR: DEF draws none)"""
    vx, vy, vz = x - c[0], y - c[1], z - c[2]
    d = vx * c[8] + vy * c[9] + vz * c[10]
    if d < NEAR:
        return None
    return W / 2 + (vx * c[3] + vz * c[4]) / d * c[11], H / 2 - (vx * c[5] + vy * c[6] + vz * c[7]) / d * c[11], d


def _end(S):
    """DEF camAt at the end of stage S (u = 1), before its fit -> (yaw, pitch, distance, [aim x, y, z]): its camera's END_POSE
    + the rise term, the aim drifted toward what has risen, the camera backed off and lifted for its height"""
    yaw, pit, d = END_POSE.get(S.get("camera"), END_POSE["orbit"])
    T, tx, tz, n, hm = S["t0"] + S["dur"], 0.0, 0.0, 0.0, 0.0
    for o in S["objs"]:
        p = _rise(o, T)
        if p > 0:
            tx, tz, n, hm = tx + o["cx"] * p, tz + o["cz"] * p, n + p, max(hm, (o.get("h") or 0) * _eo(p))
    if n > 0:
        tx, tz = tx / n * .32, tz / n * .32
    return yaw, pit, d + (1 - _eo(S["dur"] / 1.1)) * .55 + .6 * hm, [tx, .06 + .3 * hm, tz]


def end_cam(S):
    """the camera stage S ends on - its "fit" when it has one (DEF camAt at u = 1) -> _cam's tuple, for _pj"""
    yaw, pit, d, aim = _end(S)
    f = S.get("fit")
    if f:
        d, aim = d + f["dd"], [f["tx"], f["ty"], f["tz"]]
    return _cam(yaw, pit, d, *aim, foc=_foc(S))


def _circle(x, z, r, n):
    """n points of a circle on the floor at DEF's angles (a ring: 48, the ring at a pin's foot: 32)"""
    return [(x + math.cos(i / n * math.pi * 2) * r, .004, z + math.sin(i / n * math.pi * 2) * r, 0) for i in range(n)]


def _car_pts(x, z, a, n):
    """n cars (DEF car) centred on x / z, facing a (radians), bumper to bumper -> [(x, y, z, r)]: each one's corners (its body .065
    x .03, its cabin up to .062 high) and its lights (.02 up, a dot of .011 x 2.6 round each)"""
    ca, sa, out = math.cos(a), math.sin(a), []
    for j in range(n):
        u0 = (j - (n - 1) / 2) * .16
        out += [(x + u * ca - v * sa, y, z + u * sa + v * ca, 0)
                for u in (u0 - .065, u0 + .065) for v in (-.03, .03) for y in (0, .062)]
        out += [(x + u * ca - v * sa, .02, z + u * sa + v * ca, .0286) for u in (u0 - .066, u0 + .066) for v in (-.019, .019)]
    return out


def _points(o):
    """what object o (an objs row, world units) paints when it has risen -> [(x, y, z, r)]: r = the radius of a dot DEF draws
    round that point, r * FOC / its depth px (a pin's head glow .058 x 1.9, a route's light .04, a figure's head and arms)"""
    k, x, z = o["kind"], o["cx"], o["cz"]
    if k in ("building", "tower"):                  # (its 8 corners at its full height)
        return [(x + sx * o["w"], y, z + sz * o["d"], 0) for sx in (-1, 1) for sz in (-1, 1) for y in (0, o["h"])]
    if k == "pin":                                  # (the ring at its foot, its head)
        return _circle(x, z, .07, 32) + [(x, o["h"], z, .1102)]
    if k == "ring":                                 # (its circle - not the pulse running out of it, fading as it grows)
        c = _circle(x, z, o["r"], 48)
        return c + [(px, .06, pz, 0) for px, _, pz, _ in c] if o.get("tape") else c   # (taped: its posts' tops too)
    if k == "route":                                # (its points, the light at its head)
        pts = [(p[0], .006, p[1], .04 if i == len(o["pts"]) - 1 else 0) for i, p in enumerate(o["pts"])]
        if o.get("car"):                            # (the car at its head, facing along its last stretch: DEF rhead)
            (ax, az), (bx, bz) = o["pts"][-2:]
            pts += _car_pts(bx, bz, math.atan2(bz - az, bx - ax), 1)
        return pts
    if k == "figure":                               # (each one's foot and head, its arms round them)
        return [(x + (j - (o["count"] - 1) / 2) * .11, y, z, .04) for j in range(o["count"]) for y in (0, .2)]
    if k == "car":                                  # (each car's corners and lights)
        return _car_pts(x, z, o.get("a") or 0, o["count"])
    if k == "tape":                                 # (its line on the floor, its posts' tops)
        c = [(p[0], .004, p[1], 0) for p in o["pts"]] if o.get("pts") else _circle(x, z, o["r"], 48)
        return c + [(px, .06, pz, 0) for px, _, pz, _ in c]
    if k == "lamp":                                 # (its pole, the glow round its head, its pool of light)
        hx = x + o.get("s", 1) * .08
        return [(x, 0, z, 0), (x, o["h"], z, 0), (hx, o["h"] - .012, z, .13)] + _circle(hx, z, .15, 24)
    return [(x, 0, z, .02), (x, o.get("h") or 0, z, 0)]  # (a floating label: the dot at its foot, its leader)


def lab_w(lk, text):
    """a label's pill width (px) as .rdg-lab draws it: border 2 + padding 12 + its accent bar 6 + gap 10 + its text (28 px,
    the look's text face, 800, .06 em, upper case) + padding 18 + border 2"""
    return DG.text_px(lk, text, 28, lk.get("text") or "Mont", 800, 0.06) + 50


def _top(lk, title):
    """the top (px) of the box everything ends inside: under the title (.rdg-title at 66 px, its 66 px lines x 1.05 - two when
    it is wider than its 1824 px - its bar and air), else the labels' own clamp (84)"""
    if not title:
        return 84
    return 190 if DG.text_px(lk, title, 66, lk.get("display") or "Mont", 900, 0.02) <= W - 96 else 255


def _fit(S, widths, top=84):
    """the pose stage S (its objs / camera / t0 / dur, as DEF reads them) ends on with everything framed -> S["fit"] {"tx", "ty",
    "tz": its aim, "dd": how much farther than its own end distance - never nearer} | None (nothing drawn at its end). Every point
    its objects paint (_points) and every label's pill (widths: object i's pill width px | None - on its anchor, LAB_ROOM px above
    it) end inside FIT_X0..FIT_X1 x top..FIT_Y1: from its own end distance the aim is recentred along the camera's right / up
    vectors (3 passes - a step moves a point FOC / its depth px) until the whole is centred there, pulled back x1.06 until all of
    it is inside"""
    yaw, pit, d0, aim = _end(S)
    T, pts = S["t0"] + S["dur"], []
    for o, w in zip(S["objs"], widths):
        if _rise(o, T) > 0:
            pts += [(x, y, z, r, 0) for x, y, z, r in _points(o)]
            if w:
                pts.append((o.get("lx", o["cx"]), o["ly"], o.get("lz", o["cz"]), 0, w))
    if not pts:
        return None
    b = _cam(yaw, pit, 1.0, 0.0, 0.0, 0.0, _foc(S))          # (its right / up vectors: the pose's yaw and pitch alone)

    def frame(dist):
        """[x0, y0, x1, y1 px, the depth of the point that sets each] of everything at that distance | None (a point behind)"""
        c, f = _cam(yaw, pit, dist, *aim, foc=b[11]), None
        for x, y, z, r, w in pts:
            q = _pj(c, x, y, z)
            if q is None:
                return None
            hx = w / 2 if w else r * c[11] / q[2]
            e = (q[0] - hx, q[1] - (LAB_ROOM if w else hx), q[0] + hx, q[1] + (0 if w else hx))
            if f is None:
                f = list(e) + [q[2]] * 4
            for i, beyond in enumerate((e[0] < f[0], e[1] < f[1], e[2] > f[2], e[3] > f[3])):
                if beyond:
                    f[i], f[4 + i] = e[i], q[2]
        return f

    dist = d0
    for k in range(48):
        dist = d0 * 1.06 ** k
        for _ in range(3):
            f = frame(dist)
            if f is None:
                break
            ox, oy = (f[0] + f[2] - FIT_X0 - FIT_X1) / 2, (f[1] + f[3] - top - FIT_Y1) / 2
            if abs(ox) < 0.5 and abs(oy) < 0.5:
                break
            dr, du = 2 * ox / (b[11] * (1 / f[4] + 1 / f[6])), -2 * oy / (b[11] * (1 / f[5] + 1 / f[7]))
            aim[0] += dr * b[3] + du * b[5]
            aim[1] += du * b[6]
            aim[2] += dr * b[4] + du * b[7]
        f = frame(dist)
        if f is not None and f[0] >= FIT_X0 and f[2] <= FIT_X1 and f[1] >= top and f[3] <= FIT_Y1:
            break
    return {"tx": round(aim[0], 4), "ty": round(aim[1], 4), "tz": round(aim[2], 4), "dd": round(dist - d0, 4)}


STREET_GAP, STREET_W = 0.05, 0.5                    # (camera front's street: this far in front of the nearest object, this deep)


def _street(objs):
    """camera front's street: a band across the whole floor just in front of the nearest objects standing on it -> [its far z, its
    near z] (world units - z grows toward the camera). DEF paints it after the grid and before every object (GROUND): the floor's
    rings / routes run over it, what stands on the floor stands behind it"""
    fronts = [o["cz"] + (o.get("d") or 0.07) for o in objs if o["kind"] not in ("ring", "route")]
    z0 = (max(fronts) if fronts else max(o["cz"] for o in objs)) + STREET_GAP
    return [round(z0, 4), round(z0 + STREET_W, 4)]


# ================================================================================================ off the buildings (2026-11-26)
# at the end framing (S["fit"]): a pin standing over a building / tower from the camera steps aside on the floor (said) and the
# framing is worked out again; then each label's pill takes the first free place round its anchor - S objs' "ox" / "oy" px, which
# DEF adds to its anchor before its clamp (its push-up stays as a safety net)
PIN_AIR, LAB_AIR, PILL_H = 16, 8, 54            # (px: a pin's air round a building's box, a pill's; a pill: .rdg-lab's height)
PIN_STEP, PIN_REACH = 0.02, 0.6                 # (world units: a pin's step on the floor, the farthest it goes each way)
FLOOR = round((0.5 - EDGE) * 2.4, 4)            # (the floor's half width in world units: _world of 1 - EDGE)


def _meets(a, b, m=0.0):
    """two (x0, y0, x1, y1) px boxes overlap or stand nearer each other than m px"""
    return a[0] < b[2] + m and b[0] < a[2] + m and a[1] < b[3] + m and b[1] < a[3] + m


def _boxes(c, S, T):
    """{object index: (x0, y0, x1, y1) px}: the screen box on camera c of each building / tower of stage S risen at its page time
    T - its 8 corners at its full height (_points)"""
    out = {}
    for i, o in enumerate(S["objs"]):
        if o["kind"] in ("building", "tower") and _rise(o, T) > 0:
            q = [_pj(c, x, y, z) for x, y, z, _r in _points(o)]
            if None not in q:
                out[i] = (min(p[0] for p in q), min(p[1] for p in q), max(p[0] for p in q), max(p[1] for p in q))
    return out


def _pin_box(c, o, x, z):
    """the screen box (px) on camera c of pin o standing at (x, z) - DEF pin at its full height: the ring at its foot, its stick,
    its head (.058 round) | None (a point of it behind the camera)"""
    q, hd = [_pj(c, px, py, pz) for px, py, pz, _r in _circle(x, z, .07, 32)], _pj(c, x, o["h"], z)
    if hd is None or None in q:
        return None
    r = .058 * c[11] / hd[2]
    return (min(min(p[0] for p in q), hd[0] - r), min(min(p[1] for p in q), hd[1] - r),
            max(max(p[0] for p in q), hd[0] + r), max(max(p[1] for p in q), hd[1] + r))


def _pins_off(S, c, T):
    """each pin of stage S risen at its page time T whose box (_pin_box) comes within PIN_AIR px of a building's / tower's box
    (_boxes) on camera c steps on the floor along the camera's right vector, away from the one it stands most over, PIN_STEP at a
    time - PIN_REACH at most, then the other way, never off the floor - until it clears every one -> [(pin index, building index,
    moved: False when no place within reach cleared it - it stays where it stood)]"""
    boxes, out = _boxes(c, S, T), []
    for i, o in enumerate(S["objs"]):
        pb = _pin_box(c, o, o["cx"], o["cz"]) if o["kind"] == "pin" and _rise(o, T) > 0 else None
        over = [j for j, bb in boxes.items() if pb and _meets(pb, bb, PIN_AIR)]
        if not over:
            continue
        j = max(over, key=lambda n: min(pb[2], boxes[n][2]) - max(pb[0], boxes[n][0]))
        side, spot = (1 if pb[0] + pb[2] >= boxes[j][0] + boxes[j][2] else -1), None
        for s in (side, -side):
            for k in range(1, round(PIN_REACH / PIN_STEP) + 1):
                x, z = round(o["cx"] + s * k * PIN_STEP * c[3], 4), round(o["cz"] + s * k * PIN_STEP * c[4], 4)
                if abs(x) > FLOOR or abs(z) > FLOOR:
                    break
                nb = _pin_box(c, o, x, z)
                if nb and not any(_meets(nb, bb, PIN_AIR) for bb in boxes.values()):
                    spot = (x, z)
                    break
            if spot:
                break
        if spot:
            o["cx"], o["cz"] = spot
        out.append((i, j, spot is not None))
    return out


def _spots(w):
    """the places a label's pill (w px wide) tries, in order - px from its anchor to the pill's bottom centre: above (on its anchor,
    where DEF has always drawn it), above-left, above-right, 60 px higher, right, left"""
    return (0, 0), (-w / 2, -8), (w / 2, -8), (0, -60), (w / 2 + 24, PILL_H / 2), (-w / 2 - 24, PILL_H / 2)


def _label_spots(S, c, T, widths, top=84):
    """{object index: (ox, oy) px} for each label of stage S that leaves its anchor, at its page time T on camera c: in DEF's order
    (the objects'), each label shown then (.3 s after its object starts to rise) takes the first of _spots whose pill (widths[i] x
    PILL_H, its bottom centre there) stays inside the framing's box (FIT_X0..FIT_X1 x top + LAB_ROOM's air..FIT_Y1, 1 px slack),
    covers no building / tower box but its own object's (LAB_AIR px air) and meets no label placed before it (DEF's push-up test,
    with air: it then never pushes it) - none free: on its anchor, DEF's push-up the safety net"""
    boxes, placed, out = _boxes(c, S, T), [], {}
    for i, (o, w) in enumerate(zip(S["objs"], widths)):
        q = _pj(c, o.get("lx", o["cx"]), o["ly"], o.get("lz", o["cz"])) if w and T - o["t"] - .3 > 0 else None
        if q is None:
            continue
        at = (0, 0)
        for ox, oy in _spots(w):
            x, y = q[0] + ox, q[1] + oy
            pb = (x - w / 2, y - PILL_H, x + w / 2, y)
            if pb[0] < FIT_X0 - 1 or pb[2] > FIT_X1 + 1 or y - LAB_ROOM < top - 1 or y > FIT_Y1 + 1:
                continue
            if any(_meets(pb, bb, LAB_AIR) for j, bb in boxes.items() if j != i):
                continue
            if any(abs(x - px) < (w + pw) / 2 + 16 and abs(y - py) < PILL_H + 12 for px, py, pw in placed):
                continue
            at = (ox, oy)
            break
        placed.append((q[0] + at[0], q[1] + at[1], w))
        if at != (0, 0):
            out[i] = (round(at[0], 1), round(at[1], 1))
    return out


def _clear(S, widths, top, names, index):
    """pins and labels never over a building (the release fixes, 4 (a)) - stage S at its end framing (S["fit"]): each pin standing
    over a building / tower from the camera steps aside (_pins_off) and the framing is worked out again (_fit; 3 rounds at most -
    the new framing's parallax can bring a moved pin back within PIN_AIR px), then each label takes its place there (_label_spots:
    its "ox" / "oy"). widths / top as _fit takes them, names: (kind, words) per object, index: each one's place in the plan's
    items -> the build log's notes. S changes only once all of it is worked out"""
    T, work, said = S["t0"] + S["dur"], dict(S, objs=[dict(o) for o in S["objs"]]), {}
    for _ in range(3):
        step = _pins_off(work, end_cam(work), T)
        for i, j, moved in step:
            pin, (bk, bw) = names[i][1], names[j]
            if moved or i not in said:
                said[i] = (f"object {index[i] + 1}: the pin{' ' + pin if pin else ''} "
                           + (f"moved off the {bk}{' ' + bw if bw else ''} - it stood over it from the camera" if moved else
                              f"stands over the {bk}{' ' + bw if bw else ''} from the camera - no place on the floor within "
                              f"{PIN_REACH} of it clears it: left where it stands"))
        if not any(m for _i, _j, m in step):
            break
        fit = _fit(work, widths, top)
        if not fit:
            break
        work["fit"] = fit
    for i, (ox, oy) in _label_spots(work, end_cam(work), T, widths, top).items():
        work["objs"][i].update(ox=ox, oy=oy)
    S.update(objs=work["objs"], fit=work["fit"])
    return [said[i] for i in sorted(said)]


def grid_stage(ctx, t0, dur, items, title="", camera="orbit", times=None, look=None, own_stage=False):
    """THE 3D GRID STAGE: a dark perspective grid floor with labelled objects rising on it in the style's accent glow and a camera
    that orbits / dollies - items = 2-8 objects (pin / building / tower / ring / route / figure / car / tape / lamp, x / y 0-1 on the
    floor seen from above like a map, each on its "at_word"), title, camera (orbit / dolly / sweep / top). For "where things are"
    sentences (studio/gridstage.py: the stage's schema)."""
    try:
        sc = scene(items, title, camera)
    except (TypeError, OverflowError, KeyError, AttributeError, IndexError) as e:   # (hf_build rolls a ValueError back - RI3 S0)
        raise ValueError(f"the grid stage could not be read ({type(e).__name__}: {str(e)[:80]})") from e
    for n_ in sc["notes"]:
        print(f"[grid stage] {n_}")
    lk = DG.finish_look(look) if look else DG.ctx_look(ctx)
    t0, dur = float(t0), float(dur)
    its = sc["items"]
    mine = DG.plan_times(times, sc)                 # (2026-11-16 review: each object on ITS plan item's word, one left out or not)
    tms = DG.element_times(t0, dur, len(its), mine)
    DG.told(ctx, sc, tms if mine is not None else None)
    ctx._built_at = round(min(t0 + dur - 0.05, max(tms) + 0.7), 3)   # (2026-11-26, fix 7) when its last object is in: each rises
    #   over 0.7 s (DEF prog), its label in 0.3 + 0.35 s after its time - app.reaper's compare takes the style's "ours" no earlier
    objs = []
    for o, tk in zip(its, tms):
        r = {"kind": o["kind"], "t": round(tk, 3), "label": bool(o.get("label") or o.get("text"))}
        if o.get("points"):                         # (a route, a line of tape)
            pts = [[_world(x), _world(y)] for x, y in o["points"]]
            mid = _along(pts, 0.5)
            r.update(pts=pts, cx=round(sum(p[0] for p in pts) / len(pts), 4), cz=round(sum(p[1] for p in pts) / len(pts), 4),
                     lx=mid[0], lz=mid[1], ly=0.16)
            if o.get("car"):
                r["car"] = 1                        # (a car drives along it, at its head: DEF car / rhead)
        else:
            r.update(cx=_world(o["x"]), cz=_world(o["y"]))
            if o["kind"] == "pin":
                r.update(h=o["h"], ly=o["h"] + 0.14)
            elif o["kind"] in ("building", "tower"):
                r.update(w=round(o["w"] * 1.2, 4), d=round(o["d"] * 1.2, 4), h=o["h"], ly=o["h"] + 0.06)
            elif o["kind"] == "ring":
                r.update(r=round(o["r"] * 2.4, 4), lx=r["cx"], lz=round(r["cz"] + o["r"] * 2.4 * 0.92, 4), ly=0.04)
                if o.get("tape"):
                    r.update(tape=1, ly=0.1)        # (police tape round it, its label over the posts: DEF ring)
            elif o["kind"] == "figure":
                r.update(count=o["count"], ly=0.3)
            elif o["kind"] == "car":
                r.update(count=o["count"], ly=0.15)
            elif o["kind"] == "tape":               # (round a spot - a line of tape has its points, above)
                r.update(r=round(o["r"] * 2.4, 4), lx=r["cx"], lz=round(r["cz"] + o["r"] * 2.4 * 0.92, 4), ly=0.1)
            elif o["kind"] == "lamp":               # (its arm reaches toward the floor's middle: DEF lamp / pool)
                r.update(h=o["h"], s=-1 if r["cx"] > 0 else 1, ly=round(o["h"] + 0.16, 4))
            else:
                r.update(h=o["h"], ly=o["h"])
        objs.append(r)
    rgb = lambda c: list(DG._rgb(c))                                      # noqa: E731
    dark = lk["mode"] == "dark"
    # the ground in the stage's own tone + the accent's tint, accent2 for highlights only (2026-11-16 review: a peach second colour
    # drew an orange grid on a brown floor where the channel has pink-lavender lines on plum)
    tone, tint = lk.get("tone") or DG.mix(lk["stage"], lk["accent"], .3), lk.get("tint") or lk["accent"]
    L = {"stage": rgb(lk["stage"]), "top": rgb(DG.mix(lk["stage"], "#000000", .3 if dark else .06)),
         "low": rgb(DG.mix(lk["stage"], tone, .3 if dark else .2)), "accent": rgb(lk["accent"]), "accent2": rgb(lk["accent2"]),
         "tone": rgb(tone), "light": rgb(lk["light"]), "ink": rgb(lk["ink"]), "grid": rgb(tint if dark else lk["ink"]),
         "gridA": 1.0 if dark else 0.7, "glow": 1.0 if dark else 0.6}
    S = {"t0": round(t0, 3), "dur": round(dur, 3), "camera": sc["camera"], "look": L, "objs": objs}
    try:                                            # (2026-11-26: the camera ends with everything framed - DEF camAt's FIT)
        fit = _fit(S, [lab_w(lk, o.get("label") or o.get("text")) if o.get("label") or o.get("text") else None for o in its],
                   _top(lk, sc["title"]))
    except Exception as e:                          # noqa: BLE001 - its own move then, never a failed card
        fit = None
        print(f"[grid stage] its end framing could not be worked out ({type(e).__name__}: {str(e)[:80]}) - the camera's own move")
    if fit:
        S["fit"] = fit
        try:                                        # (2026-11-26: pins and labels never over a building, at that end framing)
            words = [o.get("label") or o.get("text") or "" for o in its]
            for n_ in _clear(S, [lab_w(lk, x) if x else None for x in words], _top(lk, sc["title"]),
                             [(o["kind"], x) for o, x in zip(its, words)], sc["index"]):
                print(f"[grid stage] {n_}")
        except Exception as e:                      # noqa: BLE001 - as its framing left them then, never a failed card
            print(f"[grid stage] its pins and labels could not be kept off the buildings ({type(e).__name__}: {str(e)[:80]}) - as "
                  f"they stand")
    # (2026-11-26, the release fixes 4 (b)) a lit window's warm light: the look's light mixed with its second colour (DEF's wins);
    # camera front's street: a dark band across the floor in front of the nearest objects (DEF's GROUND, _street)
    L.update(win=rgb(DG.mix(lk["light"], lk["accent2"], .45)),
             road=rgb(DG.mix(lk["stage"], "#000000", .5) if dark else DG.mix(lk["stage"], lk["ink"], .5)))
    if sc["camera"] == "front":
        S["street"] = _street(S["objs"])
    eid = ctx.uid("rdg")
    E, txt, disp = f"#{eid}", DG._fam(lk["text"]), DG._fam(lk["display"])
    # (2026-11-26) own_stage, the wrapper's own (never a planner's: studio/reapdesign.py _HIDDEN): it drew the style's OWN stage under
    # this clip first (reapdesign.stage_under - the channel's glow, nebulae, star dust) and the floor stands on it clear: no stage
    # colour on the wrap, no vignette, back() clears its canvas each frame and lays only the floor's glow at half strength (S.own);
    # the grid, the objects, their labels and the title exactly as before
    own = bool(own_stage)
    if own:
        S["own"] = 1
    vig = "" if own else '<div class="rdg-vig"></div>'
    css = (DG.faces_css(lk) +
           f"{E} .rdg-wrap{{position:absolute;inset:0;overflow:hidden;background:{'transparent' if own else lk['stage']}}}"
           f"{E} .rdg-cv{{position:absolute;left:0;top:0;width:{W}px;height:{H}px;opacity:0}}"
           f"{E} .rdg-lab{{position:absolute;left:0;top:0;display:flex;align-items:center;gap:10px;padding:8px 18px 8px 12px;border-radius:10px;"
           f"background:{DG.rgba(lk['panel'], .9)};border:2px solid {DG.rgba(lk['line'], .9)};color:{lk['ink']};font-family:{txt},'Mont',"
           f"sans-serif;font-weight:800;font-size:28px;letter-spacing:.06em;text-transform:uppercase;white-space:nowrap;opacity:0;"
           f"box-shadow:0 8px 24px rgba(0,0,0,.35)}}"
           f"{E} .rdg-lab i{{display:block;width:6px;height:26px;border-radius:3px;background:{lk['accent']};box-shadow:0 0 12px "
           f"{DG.rgba(lk['accent'], .8)}}}"
           f"{E} .rdg-title{{position:absolute;left:96px;top:66px;font-family:{disp},'Mont',sans-serif;font-weight:900;font-size:66px;"
           f"line-height:1.05;letter-spacing:.02em;color:{lk['ink']};text-transform:uppercase;opacity:0;text-shadow:0 4px 24px rgba(0,0,0,.4)}}"
           f"{E} .rdg-title b{{display:block;height:8px;width:180px;margin-top:14px;border-radius:4px;background:linear-gradient(90deg,"
           f"{lk['accent']},{lk['accent2']})}}"
           + ("" if own else                       # (on the style's own stage: no vignette over it)
              f"{E} .rdg-vig{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 55%,transparent 58%,"
              f"{DG.rgba(DG.mix(lk['stage'], '#000000', .6), .65 if dark else .2)} 100%)}}"))
    labs = "".join(f'<div class="rdg-lab rdg-l{i}"><i></i>{DG.esc(o.get("label") or o.get("text"))}</div>'
                   for i, o in enumerate(its) if o.get("label") or o.get("text"))
    title_html = f'<div class="rdg-title">{DG.esc(sc["title"])}<b></b></div>' if sc["title"] else ""
    ctx.clip(f'<style>{css}</style><div class="rdg-wrap"><canvas class="rdg-cv" width="{W}" height="{H}"></canvas>{vig}'
             f'{labs}{title_html}</div>', t0, dur, TRACK, eid=eid)
    if not any("window.RDGS=window.RDGS||" in x for x in ctx.js):          # (its draw code once per page - a rolled back call
        ctx.js.append(DEF)                                                  #  took its copy with it: then this call adds it)
    ctx.js.append(f'(function(){{var w=document.querySelector("{E} .rdg-wrap"),cv=w.querySelector(".rdg-cv"),'
                  f'd=RDGS(cv,{json.dumps(S, separators=(",", ":"))}),o={{t:0}};tl.fromTo(o,{{t:0}},{{t:{dur:.3f},duration:{dur:.3f},'
                  f'ease:"none",onUpdate:function(){{d(o.t);}}}},{t0:.3f});d(0);}})();')
    try:
        from studio import gtakit as GK
        GK.frame(ctx, "card")
    except Exception:                                                       # noqa: BLE001
        pass
    return eid


grid_stage.line_times = True             # hf_build fills `times` from its items' words (studio/tplsync.py line_times)


EXAMPLES = [
    {"say": "The airport is west of the city, the bank sits downtown, and the escape runs along the coast.", "title": "THE ESCAPE",
     "camera": "orbit",
     "items": [{"kind": "pin", "x": 0.2, "y": 0.55, "label": "AIRPORT", "at_word": "airport"},
               {"kind": "building", "x": 0.62, "y": 0.42, "w": 0.12, "d": 0.12, "h": 0.5, "label": "BANK", "at_word": "bank"},
               {"kind": "route", "points": [[0.62, 0.42], [0.78, 0.7], [0.42, 0.86], [0.2, 0.55]], "label": "ESCAPE", "at_word": "escape"}]},
    {"say": "Police circle the beach: the radio tower and the hotel stand inside, the crew waits on the pier.", "camera": "dolly",
     "items": [{"kind": "ring", "x": 0.5, "y": 0.48, "r": 0.24, "label": "POLICE ZONE", "at_word": "police"},
               {"kind": "tower", "x": 0.42, "y": 0.4, "h": 0.8, "label": "RADIO TOWER", "at_word": "radio"},
               {"kind": "building", "x": 0.6, "y": 0.5, "w": 0.1, "h": 0.4, "label": "HOTEL", "at_word": "hotel"},
               {"kind": "figure", "x": 0.2, "y": 0.8, "count": 3, "label": "CREW", "at_word": "crew"}]},
]


def example_json(ex, w):
    return json.dumps({"type": w, **{k: v for k, v in ex.items() if k != "say"}}, separators=(",", ":"), ensure_ascii=False)


def planner_line(w, n_examples=1):
    """the style's planner lines for its grid stage template w (braces doubled, as diagram.planner_line)"""
    head = (f"- {w} - the 3D grid stage: a dark grid floor in perspective, objects rising on it in this style's accent glow, the camera "
            f"turning slowly - for WHERE-things-are sentences (a plan, places and distances, a zone): "
            f'{{"type":"{w}","title":"<0-5 words>","camera":"orbit","items":[<2-6 objects>]}}.\n'
            f"  Objects - x / y = 0-1 on the floor seen from above like a map (x 0 = left, y 0 = far): pin {{x,y,label}} - building "
            f"{{x,y,w,d,h,label}} (h 0.05-1) - tower {{x,y,h,label}} - ring {{x,y,r,label}} a zone on the floor - route "
            f"{{points:[[x,y],...],label}} a path drawn on the floor (a car drives at its head when its label names one) - figure "
            f"{{x,y,count,label}} - car {{x,y,count,label}} parked cars (1-4) - tape {{x,y,r,label}} police tape round a spot (or "
            f"{{points:[[x,y],...],label}} along a line; a ring whose label names tape is taped) - lamp {{x,y,h,label}} a street "
            f"light; a label always stands on its object - one with nothing under it is left out; each rises on "
            f"its \"at_word\" (one word of THAT shot's sentence); a number in a label only as the narrator says it in THAT shot. "
            f"camera: orbit | dolly | sweep | top | front (a flat front view of a street: the buildings' lit fronts, a street "
            f"across the floor in front of them).\n")
    exs = "".join(f"  e.g. ({ex['say']}) {example_json(ex, w)}\n" for ex in EXAMPLES[:max(1, n_examples)])
    return DG._double(head) + DG._double(exs)


def schema_text():
    doc = __doc__ or ""
    a, b = doc.find("A STAGE"), doc.find("Examples (EXAMPLES")
    out = doc[a:b].rstrip() + "\n\nExamples:\n"
    for ex in EXAMPLES:
        out += f"  \"{ex['say']}\"\n    {example_json(ex, '<id>_grid3d')}\n"
    return out
