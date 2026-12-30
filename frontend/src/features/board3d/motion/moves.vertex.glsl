// What the materials of motion/materials.ts add to the place of each point.
uniform float uClock;
uniform float uAmount;
#ifdef MOVE_SLICED
attribute vec2 cut;
varying vec2 vInside;
#endif
#ifdef MOVE_HOPPING
attribute vec2 hop;
#endif

void moveIt(inout vec3 transformed) {
#ifdef MOVE_SLICED
  // Both apart: a triangle can be longer than the slice.
  vInside = vec2(position.x - cut.x, cut.y - position.x);
#endif
#ifdef MOVE_WAVING
  // The further from its yard, the more.
  float loose = clamp((0.88 - position.y) * 2.0, 0.0, 1.0);
  transformed.z += sin(position.y * 13.0 + position.x * 9.0 + uClock * 6.0) * 0.022 * loose;
  transformed.x += sin(position.y * 5.0 + uClock * 2.6) * 0.016 * loose;
#endif
#ifdef MOVE_HOPPING
  float beat = fract(uClock * 1.9 + hop.x);
  transformed.y += hop.y * uAmount * max(0.0, sin(beat * 6.2832)) * 0.13;
#endif
#ifdef MOVE_BENDING
  // The wind goes over the land from one side to the other.
  float tall = max(0.0, position.y) * uAmount * BEND_FAR;
  float wave = sin(uClock * BEND_FAST - (position.x + position.z * 0.45) * BEND_CLOSE);
  transformed.x += tall * (0.45 + wave);
  transformed.z += tall * 0.4 * wave;
  transformed.y -= tall * 0.22 * abs(0.45 + wave);
#endif
}
