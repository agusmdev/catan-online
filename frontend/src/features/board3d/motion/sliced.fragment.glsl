varying vec2 vInside;
void dropOutside() {
  if (min(vInside.x, vInside.y) < 0.0) discard;
}
