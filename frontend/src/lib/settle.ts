/**
 * A press this soon after something new appears was on its way to what was there before. Shorter
 * than a person needs to see it and decide, longer than a double tap.
 */
export const SETTLE_MS = 500

/**
 * Tells when what is in the page now has been drawn, on the clock of `event.timeStamp`. A slow
 * device can take longer than `SETTLE_MS` for that, and nobody can mean what they do not see yet.
 * The first frame draws it, and the second one can only begin after that.
 */
export function onceDrawn(tell: (drawnAt: number) => void): () => void {
  let frame = requestAnimationFrame(() => {
    frame = requestAnimationFrame(() => tell(performance.now()))
  })
  return () => cancelAnimationFrame(frame)
}

/**
 * Whether the player made this press after they could see what was drawn at `drawnAt`. The event
 * knows when the finger moved: a busy page may hear of it much later.
 */
export const isMeantFor = (event: { timeStamp: number }, drawnAt: number) =>
  event.timeStamp - drawnAt >= SETTLE_MS
