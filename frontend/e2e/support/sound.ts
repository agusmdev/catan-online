/** Which sounds a page asked for, and what became of them: the page writes that down itself. */
import type { t } from '../../src/i18n/es'
import type { Page } from '../fixtures'

export type Scene = keyof typeof t.dev.motion3d.scenes

export interface Heard {
  sound: string
  outcome: string
  /** In ms from the move that it belongs to. */
  after: number
}

/** The files of sounds that this page asked the server for. */
export function downloads(page: Page) {
  const files: string[] = []
  page.on('request', request => {
    const file = /\/(effects|hall)[^/]*\.mp3/.exec(request.url())
    if (file) files.push(file[1])
  })
  return files
}

/** From now on the page writes down each sound that was asked for. */
export const listen = (page: Page) =>
  page.evaluate(() => {
    const heard: Heard[] = []
    Object.assign(window, { heard })
    window.addEventListener('comarca-sound', event => {
      const { sound, outcome, at } = (event as CustomEvent).detail
      heard.push({ sound, outcome, after: at })
    })
  })
export const allHeard = (page: Page) =>
  page.evaluate(() => (window as unknown as { heard: Heard[] }).heard)
export const soundsWith = async (page: Page, outcome: string) =>
  (await allHeard(page)).filter(heard => heard.outcome === outcome).map(({ sound }) => sound)

/** How often `happen` looks at the time, in ms. */
const TICK = 20

/**
 * Plays a happening of the page of movements, and returns what was asked for within `ms`. A page
 * that stood still, on a full machine, gets that time back: its sounds could not come either.
 */
export const happen = (page: Page, name: Scene, ms: number, tapAfter?: number) =>
  page.evaluate(
    ({ name, ms, tapAfter, TICK }) =>
      new Promise<Heard[]>(done => {
        const { play } = window as unknown as { play: (name: string) => void }
        const heard: Heard[] = []
        const start = performance.now()
        const write = (event: Event) => {
          const { sound, outcome, at } = (event as CustomEvent).detail
          heard.push({ sound, outcome, after: at - start })
        }
        window.addEventListener('comarca-sound', write)
        play(name)
        if (tapAfter !== undefined) setTimeout(() => document.body.click(), tapAfter)
        let left = ms
        let last = start
        const timer = setInterval(() => {
          const now = performance.now()
          left -= Math.min(now - last, 2 * TICK)
          last = now
          if (left > 0) return
          clearInterval(timer)
          window.removeEventListener('comarca-sound', write)
          // The clock of the sample game runs, and may warn meanwhile.
          done(heard.filter(({ sound }) => sound !== 'time'))
        }, TICK)
      }),
    { name, ms, tapAfter, TICK }
  )
export const names = (heard: Heard[]) => heard.map(({ sound }) => sound)
