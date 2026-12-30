#include <common>
attribute float pattern;
#ifdef USE_MARK_UV
attribute vec2 uv1;
#endif
varying vec2 vPatternUv;
varying float vPattern;
varying vec3 vPatternAt;
varying vec3 vPatternFacing;
