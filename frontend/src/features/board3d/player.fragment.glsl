#include <color_fragment>
{
  // The mark of the player, one every 0.15 along a road or a roof: assets/src3d/pieces/README.md.
#ifdef USE_MARK_UV
  vec2 at = vPatternUv;
#else
  // A simple shape has no map for it: painted from the side that each face looks to.
  vec3 facing = abs(vPatternFacing);
  vec2 at = facing.y > 0.4 ? vPatternAt.xz : facing.z > facing.x ? vPatternAt.xy : vPatternAt.zy;
  at.y = mod(at.y + 0.065, 0.13) - 0.065;
#endif
  vec2 p = vec2(mod(at.x + 0.075, 0.15) - 0.075, at.y);
  float d;
  if (vPattern < 0.5) d = max(abs(abs(abs(p.x) - 0.0175) - 0.0175) - 0.0065, abs(p.y) - 0.034);
  else if (vPattern < 1.5) d = max(abs(at.y) - 0.013, abs(at.x) - 0.26);
  else if (vPattern < 2.5) d = max(abs(p.y + abs(p.x) * 0.8 - 0.016) - 0.014, abs(p.x) - 0.042);
  else if (vPattern < 3.5) d = length(p) - 0.027;
  else if (vPattern < 4.5) d = (abs(p.x) + abs(p.y) - 0.036) * 0.707;
  else d = max(min(abs(p.x - p.y), abs(p.x + p.y)) * 0.707 - 0.0085, max(abs(p.x), abs(p.y)) - 0.03);
  float soft = fwidth(d) + 1e-5;
  vec3 ink = vPattern < 1.5 || vPattern > 4.5 ? vec3(0.98, 0.91, 0.74) : vec3(0.012, 0.007, 0.014);
  ownShade = 1.0;
#ifdef USE_MAP
  ownShade = texture2D(map, vMapUv).g;
#endif
  ownColour = mix(diffuseColor.rgb / max(ownShade, 0.01), ink, 1.0 - smoothstep(-soft, soft, d));
  diffuseColor.rgb = ownColour * ownShade;
}
