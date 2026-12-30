/** Shadows without grain, and without the triangles that throw none. */
import { ShaderChunk, type BufferGeometry, type Mesh } from 'three'

/**
 * three.js reads a shadow at five places around each point and turns them by a random angle for each
 * pixel, so its soft edges are dots. These sixteen always lie in the same square, two texels apart.
 * The card blends the four texels at each, so together they are even and need no noise.
 */
const NOISY = /float phi = interleavedGradientNoise[\s\S]*?\) \* 0\.2;/
const EVEN = `
  shadow = 0.0;
  vec4 reach = vec4( -3.0, -1.0, 1.0, 3.0 ) * max( 1.0, shadowRadius * 0.25 );
  const vec4 share = vec4( 0.125, 0.375, 0.375, 0.125 );
  for ( int i = 0; i < 4; i ++ ) {
    for ( int j = 0; j < 4; j ++ ) {
      vec2 at = shadowCoord.xy + vec2( reach[ i ], reach[ j ] ) * texelSize;
      shadow += share[ i ] * share[ j ] * texture( shadowMap, vec3( at, shadowCoord.z ) );
    }
  }`
if (NOISY.test(ShaderChunk.shadowmap_pars_fragment)) {
  ShaderChunk.shadowmap_pars_fragment = ShaderChunk.shadowmap_pars_fragment.replace(NOISY, EVEN)
} else console.warn('board3d: this version of three.js has other shadows, with their grain')

/** What is not higher than this throws no shadow that anybody sees. */
const FLAT = 0.05

/** Sorts the triangles: first those that throw a shadow. `throwShadow` then draws only these. */
export function castersFirst(geometry: BufferGeometry): BufferGeometry {
  const { index } = geometry
  if (!index) return geometry
  const places = geometry.getAttribute('position')
  const high: number[] = []
  const flat: number[] = []
  for (let i = 0; i < index.count; i += 3) {
    const corners = [index.getX(i), index.getX(i + 1), index.getX(i + 2)]
    const isFlat = corners.every(corner => places.getY(corner) <= FLAT)
    ;(isFlat ? flat : high).push(...corners)
  }
  geometry.setIndex([...high, ...flat])
  geometry.userData.casters = high.length
  return geometry
}

export function throwShadow(mesh: Mesh) {
  mesh.castShadow = mesh.geometry.userData.casters !== 0
  mesh.onBeforeShadow = (_gl, _mesh, _eye, _light, geometry) =>
    geometry.setDrawRange(0, (geometry.userData.casters as number | undefined) ?? Infinity)
  mesh.onAfterShadow = (_gl, _mesh, _eye, _light, geometry) => geometry.setDrawRange(0, Infinity)
}
