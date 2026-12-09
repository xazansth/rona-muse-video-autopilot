// doc3d depth of field: a gather bokeh from the scene's depth (object / figure shots) or a tilt-shift band (dioramas, maps:
// the "miniature" look - sharp around a horizontal line of the frame, softer above and below). Volumetric light cones and dust
// live on layer 1 and stay out of the depth pass, so they never punch holes in the focus.
import * as THREE from "three";
import { Pass, FullScreenQuad } from "three/addons/postprocessing/Pass.js";

const VS = "varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}";
const FS = `
#include <packing>
uniform sampler2D tColor, tDepth; uniform vec2 res; uniform float focus, aperture, maxblur, near, far, tilt, tiltCenter;
varying vec2 vUv;
float viewZ(vec2 uv){ float d = unpackRGBAToDepth(texture2D(tDepth, uv)); return -perspectiveDepthToViewZ(d, near, far); }
float coc(vec2 uv){
  if (tilt > 0.) { float dy = abs(uv.y - tiltCenter); return clamp(smoothstep(.06, .5, dy) * tilt, 0., 1.); }
  float z = viewZ(uv); return clamp(abs(z - focus) / max(z, .001) * aperture, 0., 1.);
}
void main(){
  float c0 = coc(vUv);
  vec4 base = texture2D(tColor, vUv);
  if (c0 * maxblur < .5) { gl_FragColor = base; return; }
  vec3 acc = base.rgb; float wsum = 1.;
  const int N = 48; const float GA = 2.39996323;
  for (int i = 1; i < N; i++) {
    float r = sqrt(float(i) / float(N)); float a = float(i) * GA;
    vec2 o = vec2(cos(a), sin(a)) * r * c0 * maxblur / res;
    vec2 uv = vUv + o;
    float cs = coc(uv); vec3 tap = texture2D(tColor, uv).rgb;         // one read per tap (software GL pays for every fetch)
    float w = smoothstep(r - .25, r + .05, cs / max(c0, .001)) * (1. + 2.5 * smoothstep(.85, 1.2, dot(tap, vec3(.33))));   // brighter taps bloom into round bokeh
    acc += tap * w; wsum += w;
  }
  gl_FragColor = vec4(acc / wsum, base.a);
}`;

export class DOF {
  constructor(scene, camera, w, h) {
    this.scene = scene; this.camera = camera;
    this.depthRT = new THREE.WebGLRenderTarget(w, h);
    this.depthMat = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, blending: THREE.NoBlending });
    const mat = new THREE.ShaderMaterial({ uniforms: { tColor: { value: null }, tDepth: { value: this.depthRT.texture }, res: { value: new THREE.Vector2(w, h) },
      focus: { value: 10 }, aperture: { value: 1 }, maxblur: { value: 8 }, near: { value: .05 }, far: { value: 2000 }, tilt: { value: 0 }, tiltCenter: { value: .55 } },
      vertexShader: VS, fragmentShader: FS });
    const self = this;
    this.pass = new (class extends Pass {
      constructor() { super(); this.fsQuad = new FullScreenQuad(mat); this.needsSwap = true; }
      render(renderer, writeBuffer, readBuffer) {
        const U = mat.uniforms;
        if (U.tilt.value <= 0 && U.aperture.value <= 0) {           // no blur: pass through
          U.maxblur.value = 0;
        } else if (U.tilt.value <= 0) {                               // depth for the bokeh (layer 0 only: no light cones, no dust)
          const cam = self.camera, layers = cam.layers.mask, ov = self.scene.overrideMaterial, bg = self.scene.background, fog = self.scene.fog;
          cam.layers.set(0); self.scene.overrideMaterial = self.depthMat; self.scene.background = null; self.scene.fog = null;
          renderer.setRenderTarget(self.depthRT); renderer.setClearColor(0xffffff, 1); renderer.clear();
          renderer.render(self.scene, cam);
          cam.layers.mask = layers; self.scene.overrideMaterial = ov; self.scene.background = bg; self.scene.fog = fog;
        }
        U.tColor.value = readBuffer.texture; U.near.value = self.camera.near; U.far.value = self.camera.far;
        renderer.setRenderTarget(this.renderToScreen ? null : writeBuffer); this.fsQuad.render(renderer);
      }
    })();
    this.mat = mat;
  }
  set(o) { const U = this.mat.uniforms; U.focus.value = o.focus; U.aperture.value = o.aperture; U.maxblur.value = o.maxblur; U.tilt.value = o.tilt || 0; U.tiltCenter.value = o.tiltCenter ?? .55; }
}
