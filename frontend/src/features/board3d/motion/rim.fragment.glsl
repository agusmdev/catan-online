// Warm light on the edge of a thing in the air, so that it stands out from the land below it.
vec3 withRim(vec3 light, vec3 facing, vec3 eye) {
  float edge = 1.0 - abs(dot(normalize(facing), normalize(eye)));
  return light + vec3(1.0, 0.74, 0.36) * smoothstep(0.45, 1.0, edge) * 0.55;
}
