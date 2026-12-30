#include <tonemapping_fragment>
{
  // Candles turn orange brown and blue black, and then nobody knows whose piece it is. So a piece takes
  // from the light how bright it is, and hardly its colour. What the light falls on has the full colour
  // of its player: an orange that is a little darker is already the brown of clay.
  const vec3 EYE = vec3(0.2126, 0.7152, 0.0722);
  float light = dot(gl_FragColor.rgb, EYE) / max(dot(ownColour * ownShade, EYE), 0.01);
  // Softer than it is carved: on a phone the joints between the stones would turn a whole wall brown.
  float carved = pow(ownShade, 0.6);
  float bright = min(1.0, carved * mix(1.02, 1.4, smoothstep(0.0, 0.8, light)));
  gl_FragColor.rgb = mix(gl_FragColor.rgb, ownColour * bright, 0.92);
}
