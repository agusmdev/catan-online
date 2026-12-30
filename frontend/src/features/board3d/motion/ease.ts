/** Curves of time. Each takes and gives 0 to 1. */
export const clamp = (value: number, low = 0, high = 1) => Math.min(high, Math.max(low, value))
export const mix = (from: number, to: number, part: number) => from + (to - from) * part

/** How much of a stretch of time has passed. */
export const during = (ms: number, start: number, length: number) => clamp((ms - start) / length)

export const easeOut = (t: number) => 1 - (1 - t) ** 3
export const easeIn = (t: number) => t ** 3
export const easeInOut = (t: number) => (t < 0.5 ? 4 * t ** 3 : 1 - (2 - 2 * t) ** 3 / 2)
/** A little too far, and back. */
export const overshoot = (t: number) => 1 + 2.4 * (t - 1) ** 3 + 1.4 * (t - 1) ** 2
/** Up and down again. */
export const hill = (t: number) => Math.sin(clamp(t) * Math.PI)
/** Falls, touches at `touch`, and springs once, a little. 1 is the start, 0 the ground. */
export function drop(t: number, touch = 0.78, spring = 0.06) {
  if (t < touch) return 1 - (t / touch) ** 2
  return spring * hill((t - touch) / (1 - touch))
}
/** Numbers from 0 to 1 that look random and are the same every time. */
export const scatter = (seed: number) => {
  const wild = Math.sin(seed * 127.1 + 11.7) * 43758.5453
  return wild - Math.floor(wild)
}
