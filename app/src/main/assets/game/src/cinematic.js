/* ------------------------------------------------------------------
   cinematic.js — the desktop High/Ultra effects that need the scene's
   depth: ambient occlusion (GTAO), volumetric sun shafts and camera
   motion blur. Phones, tablets, iOS, Low and Medium never load it.

   ScenePass renders the scene once into its own target, which keeps the
   colour *and* a depth texture, then hands the colour to the composer.
   Every later pass reads that depth. A dedicated target (rather than a
   depth texture on the composer's ping-pong buffers) means no pass ever
   samples a depth texture that is attached to the buffer it draws into.
------------------------------------------------------------------ */

import * as THREE from '../libs/three/three.module.js';
import { Pass, FullScreenQuad } from '../libs/three/addons/postprocessing/Pass.js';
import { CopyShader } from '../libs/three/addons/shaders/CopyShader.js';
import { GTAOPass } from '../libs/three/addons/postprocessing/GTAOPass.js';

/* ============================== scene ============================== */
export class ScenePass extends Pass {
  constructor(scene, camera, samples) {
    super();
    this.scene = scene;
    this.camera = camera;
    this.needsSwap = true;
    this.depth = new THREE.DepthTexture(1, 1);
    this.depth.type = THREE.UnsignedIntType;
    this.rt = new THREE.WebGLRenderTarget(1, 1, {
      type: THREE.HalfFloatType, samples, depthTexture: this.depth
    });
    this.copy = new FullScreenQuad(new THREE.ShaderMaterial({
      uniforms: THREE.UniformsUtils.clone(CopyShader.uniforms),
      vertexShader: CopyShader.vertexShader, fragmentShader: CopyShader.fragmentShader,
      depthTest: false, depthWrite: false
    }));
  }
  setSize(w, h) { this.rt.setSize(w, h); }
  render(renderer, writeBuffer) {
    renderer.setRenderTarget(this.rt);
    renderer.clear();
    renderer.render(this.scene, this.camera);
    this.copy.material.uniforms.tDiffuse.value = this.rt.texture;
    renderer.setRenderTarget(this.renderToScreen ? null : writeBuffer);
    this.copy.render(renderer);
  }
}

/* ======================= ambient occlusion ======================== */
/* GTAO from the scene depth (normals reconstructed from depth), so
   alpha-tested leaves and wind-bent grass occlude exactly as drawn. The
   stock pass would re-render the scene with one override material, which
   ignores both. */
export function makeAO(scene, camera, depthTexture, w, h, quality) {
  const ao = new GTAOPass(scene, camera, w, h, { depthTexture });
  ao.updateGtaoMaterial({
    radius: 1.6,              // metres: contact shadows under the truck, rocks, tree bases, ruts
    distanceExponent: 1.4,
    thickness: 1.6,
    scale: 1.15,
    samples: quality.tier === 'ultra' ? 16 : 10,
    distanceFallOff: 1.0,
    screenSpaceRadius: false
  });
  ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, radiusExponent: 1, rings: 2, samples: 12 });
  ao.blendIntensity = 0.9;
  return ao;
}

/* ===================== volumetric sun shafts ====================== */
/* Screen-space light shafts: march from each pixel towards the sun and
   collect the sky that is not blocked by terrain, trees or the truck.
   Where ridges and canopies break the sun, they cast visible shafts
   through the haze. */
const GodRaysShader = {
  uniforms: {
    tDiffuse: { value: null }, tDepth: { value: null },
    uSun: { value: new THREE.Vector2(0.5, 0.5) },
    uColor: { value: new THREE.Color(1, 0.9, 0.75) },
    uIntensity: { value: 0 },
    uAspect: { value: 1 }
  },
  vertexShader: /* glsl */`
    varying vec2 vUv;
    void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }`,
  fragmentShader: /* glsl */`
    precision highp float;
    uniform sampler2D tDiffuse, tDepth;
    uniform vec2 uSun;
    uniform vec3 uColor;
    uniform float uIntensity, uAspect;
    varying vec2 vUv;
    const int STEPS = 36;
    float sky( vec2 uv ){
      if ( uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0 ) return 0.0;
      return step( 0.99999, texture2D( tDepth, uv ).x );
    }
    void main(){
      vec4 base = texture2D( tDiffuse, vUv );
      if ( uIntensity <= 0.0 ) { gl_FragColor = base; return; }
      vec2 d = ( uSun - vUv ) / float( STEPS ) * 0.92;
      // jitter the start per pixel so 36 steps read as smooth light, not bands
      float j = fract( sin( dot( vUv, vec2( 12.9898, 78.233 ) ) ) * 43758.5453 );
      vec2 p = vUv + d * j;
      float acc = 0.0, w = 1.0;
      for ( int i = 0; i < STEPS; i++ ){
        acc += sky( p ) * w;
        w *= 0.955;
        p += d;
      }
      acc /= float( STEPS ) * 0.45;
      // strongest near the sun, fading out across the screen
      vec2 r = ( vUv - uSun ) * vec2( uAspect, 1.0 );
      float fall = exp( -dot( r, r ) * 2.2 );
      // open sky already carries its own glare: light the air in front of
      // things, not the empty sky, or the whole picture just hazes over
      acc *= mix( 1.0, 0.18, sky( vUv ) );
      gl_FragColor = vec4( base.rgb + uColor * acc * fall * uIntensity, base.a );
    }`
};

export class GodRaysPass extends Pass {
  constructor(depthTexture) {
    super();
    this.mat = new THREE.ShaderMaterial({
      uniforms: THREE.UniformsUtils.clone(GodRaysShader.uniforms),
      vertexShader: GodRaysShader.vertexShader, fragmentShader: GodRaysShader.fragmentShader,
      depthTest: false, depthWrite: false
    });
    this.mat.uniforms.tDepth.value = depthTexture;
    this.quad = new FullScreenQuad(this.mat);
    this._v = new THREE.Vector3();
    this._f = new THREE.Vector3();
  }
  /** Place the sun on screen and set how strong the shafts are. */
  update(camera, env) {
    const U = this.mat.uniforms;
    const sd = env.sunDir;
    camera.getWorldDirection(this._f);
    const facing = this._f.dot(sd);                     // 1 = looking straight at the sun
    this._v.copy(camera.position).addScaledVector(sd, 1000).project(camera);
    U.uSun.value.set(this._v.x * 0.5 + 0.5, this._v.y * 0.5 + 0.5);
    U.uAspect.value = camera.aspect;
    const day = THREE.MathUtils.smoothstep(sd.y, -0.02, 0.12) * (1 - env.night);
    const golden = 1 - THREE.MathUtils.smoothstep(sd.y, 0.05, 0.45);
    U.uIntensity.value = facing > 0 ? day * (0.16 + 0.22 * golden) * THREE.MathUtils.smoothstep(facing, 0.15, 0.75) : 0;
    U.uColor.value.copy(env.sunColor);
  }
  render(renderer, writeBuffer, readBuffer) {
    this.mat.uniforms.tDiffuse.value = readBuffer.texture;
    renderer.setRenderTarget(this.renderToScreen ? null : writeBuffer);
    this.quad.render(renderer);
  }
}

/* ========================== motion blur =========================== */
/* Camera motion blur from depth and the previous frame's camera. Near
   pixels (the truck itself, which moves with the camera) are left sharp;
   the world rushing past at speed, and the edges of a fast turn, blur. */
const MotionBlurShader = {
  uniforms: {
    tDiffuse: { value: null }, tDepth: { value: null },
    uInvViewProj: { value: new THREE.Matrix4() },
    uPrevViewProj: { value: new THREE.Matrix4() },
    uStrength: { value: 0 },
    uNear: { value: 0.35 }, uFar: { value: 5000 }
  },
  vertexShader: GodRaysShader.vertexShader,
  fragmentShader: /* glsl */`
    precision highp float;
    uniform sampler2D tDiffuse, tDepth;
    uniform mat4 uInvViewProj, uPrevViewProj;
    uniform float uStrength, uNear, uFar;
    varying vec2 vUv;
    float linearDepth( float z ){
      float n = uNear, f = uFar;
      return ( 2.0 * n * f ) / ( f + n - ( z * 2.0 - 1.0 ) * ( f - n ) );
    }
    void main(){
      vec4 base = texture2D( tDiffuse, vUv );
      if ( uStrength <= 0.0 ) { gl_FragColor = base; return; }
      float z = texture2D( tDepth, vUv ).x;
      vec4 ndc = vec4( vUv * 2.0 - 1.0, z * 2.0 - 1.0, 1.0 );
      vec4 wp = uInvViewProj * ndc; wp /= wp.w;
      vec4 prev = uPrevViewProj * wp;
      vec2 puv = prev.xy / prev.w * 0.5 + 0.5;
      vec2 vel = ( vUv - puv ) * uStrength;
      // keep the truck and the ground right around it sharp
      float dist = z >= 0.99999 ? 1e6 : linearDepth( z );
      vel *= smoothstep( 14.0, 30.0, dist );
      float len = length( vel );
      if ( len < 0.0008 ) { gl_FragColor = base; return; }
      vel *= min( 1.0, 0.035 / len );               // never smear more than ~3.5% of the screen
      vec3 acc = base.rgb;
      for ( int i = 1; i < 8; i++ ){
        float t = float( i ) / 7.0 - 0.5;
        acc += texture2D( tDiffuse, vUv + vel * t ).rgb;
      }
      gl_FragColor = vec4( acc / 8.0, base.a );
    }`
};

export class MotionBlurPass extends Pass {
  constructor(depthTexture) {
    super();
    this.mat = new THREE.ShaderMaterial({
      uniforms: THREE.UniformsUtils.clone(MotionBlurShader.uniforms),
      vertexShader: MotionBlurShader.vertexShader, fragmentShader: MotionBlurShader.fragmentShader,
      depthTest: false, depthWrite: false
    });
    this.mat.uniforms.tDepth.value = depthTexture;
    this.quad = new FullScreenQuad(this.mat);
    this.prev = new THREE.Matrix4();
    this.cur = new THREE.Matrix4();
    this.has = false;
  }
  /** Call once per frame, after the camera moved and before rendering. */
  update(camera, speed, dt) {
    const U = this.mat.uniforms;
    camera.updateMatrixWorld();
    this.cur.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    U.uInvViewProj.value.copy(this.cur).invert();
    U.uPrevViewProj.value.copy(this.has ? this.prev : this.cur);
    U.uNear.value = camera.near; U.uFar.value = camera.far;
    /* a 1/60 s shutter regardless of frame rate, and only when it is
       noticeable — faster than a brisk drive */
    const shutter = dt > 0 ? Math.min(1.5, (1 / 60) / dt) : 1;
    U.uStrength.value = THREE.MathUtils.smoothstep(speed, 12, 40) * 0.85 * shutter;
    this.prev.copy(this.cur);
    this.has = true;
  }
  render(renderer, writeBuffer, readBuffer) {
    this.mat.uniforms.tDiffuse.value = readBuffer.texture;
    renderer.setRenderTarget(this.renderToScreen ? null : writeBuffer);
    this.quad.render(renderer);
  }
}
