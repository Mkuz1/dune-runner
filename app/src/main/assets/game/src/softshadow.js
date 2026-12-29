/* ------------------------------------------------------------------
   softshadow.js — contact-hardening sun shadows (desktop High/Ultra).

   Real sunlight comes from a disc, so a shadow is crisp where the object
   touches the ground and blurs with distance from it. three's filters use
   one fixed width everywhere. This replaces the PCF branch of the shadow
   chunk with a blocker search (how far above the ground is whatever casts
   this shadow?) followed by a filter whose width follows that distance.
------------------------------------------------------------------ */
import * as THREE from '../libs/three/three.module.js';

/** Call once, before any material compiles. `extent` is the half-width in
    metres of the sun's shadow box; needs PCFShadowMap. */
export function installSoftShadows(extent) {
  const mark = '#if defined( SHADOWMAP_TYPE_PCF )';
  const src = THREE.ShaderChunk.shadowmap_pars_fragment;
  if (src.includes('dunePenumbra') || !src.includes(mark)) return false;
  const M2UV = (1 / (2 * extent)).toFixed(7);
  THREE.ShaderChunk.shadowmap_pars_fragment = src.replace(mark, `
    #if defined( SHADOWMAP_TYPE_PCF )
      // dunePenumbra: Vogel-disc PCSS, rotated per pixel to hide the pattern
      vec2 texel = 1.0 / shadowMapSize;
      float rot = 6.2831853 * fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) );
      float blockers = 0.0, zSum = 0.0;
      for ( int i = 0; i < 10; i ++ ) {
        float a = float( i ) * 2.3999632 + rot;
        vec2 o = vec2( cos( a ), sin( a ) ) * sqrt( ( float( i ) + 0.5 ) / 10.0 ) * 0.45 * ${M2UV};
        float z = unpackRGBAToDepth( texture2D( shadowMap, shadowCoord.xy + o ) );
        if ( z < shadowCoord.z ) { blockers += 1.0; zSum += z; }
      }
      if ( blockers > 0.0 ) {
        // depth difference -> metres (the light's range is about 1400 m)
        float gap = ( shadowCoord.z - zSum / blockers ) * 1400.0;
        float width = clamp( gap * 0.035, 0.035, 0.45 ) * ${M2UV};
        width = max( width, texel.x * 1.2 );
        shadow = 0.0;
        for ( int i = 0; i < 18; i ++ ) {
          float a = float( i ) * 2.3999632 + rot;
          vec2 o = vec2( cos( a ), sin( a ) ) * sqrt( ( float( i ) + 0.5 ) / 18.0 ) * width;
          shadow += texture2DCompare( shadowMap, shadowCoord.xy + o, shadowCoord.z );
        }
        shadow /= 18.0;
      }
    #elif 0`);
  return true;
}
