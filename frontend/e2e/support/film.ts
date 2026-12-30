/**
 * What moves on the table. A scene lasts under a second, so no check looks for one while it plays:
 * the page itself writes down every step and every scene, and the checks read that later.
 */
import type { Page } from '../fixtures'
import { t } from '../../src/i18n/es'

export interface Scene {
  /** The data attributes of its element. */
  data: Record<string, string | undefined>
  /** What its animations change, on the piece of the board too. */
  changes: string[]
  /** Something goes from one place to another, turns or grows. */
  moves: boolean
  /** Where the board was at that moment. */
  board: string
  hasDialog: boolean
}
export interface Film {
  steps: string[]
  scenes: Scene[]
}

export const motion = (page: Page) => page.getByTestId('motion')

/** From now on the page writes down what the layer of the animations does. */
export async function film(page: Page) {
  await motion(page).evaluate(layer => {
    const film: Film = { steps: [], scenes: [] }
    Object.assign(window, { film })
    const boardBox = () =>
      JSON.stringify(document.querySelector('[data-table=board]')?.getBoundingClientRect())
    const describe = (scene: HTMLElement): Scene => {
      const { place } = scene.dataset
      const piece = place && document.querySelector(`[data-piece="${place}"]`)
      const frames = [scene, ...(piece ? [piece] : [])]
        .flatMap(element => element.getAnimations({ subtree: true }))
        .map(animation => (animation.effect as KeyframeEffect).getKeyframes())
      const settings = ['offset', 'computedOffset', 'easing', 'composite']
      const names = frames.flat().flatMap(frame => Object.keys(frame))
      return {
        data: { ...scene.dataset },
        changes: [...new Set(names)].filter(name => !settings.includes(name)).sort(),
        moves: frames.some(list => new Set(list.map(frame => frame.transform)).size > 1),
        board: boardBox(),
        hasDialog: document.querySelector('[role=dialog]') !== null,
      }
    }
    new MutationObserver(records => {
      const steps = records.filter(({ type }) => type === 'attributes')
      // Each record has the value before it, so several changes at once are all here.
      const values = [...steps.map(({ oldValue }) => oldValue), layer.getAttribute('data-step')]
      if (steps.length > 0) film.steps.push(...values.slice(1).map(String))
      for (const node of records.flatMap(({ addedNodes }) => [...addedNodes])) {
        if (node instanceof HTMLElement && node.dataset.motion) film.scenes.push(describe(node))
      }
    }).observe(layer, {
      childList: true,
      attributes: true,
      attributeFilter: ['data-step'],
      attributeOldValue: true,
    })
  })
}

export const filmed = (page: Page) =>
  page.evaluate(() => (window as unknown as { film: Film }).film)
export const scenes = async (page: Page, kind: string) =>
  (await filmed(page)).scenes.filter(({ data }) => data.motion === kind)

/** What a player does the moment the dice appear. A name is the button of the lesson with it. */
type Doing = 'watch' | 'tap' | 'key' | { press: string }
interface Thrown {
  ms: number
  ticks: number
  /** Whether the next words wait for the movement: when the dice came, and right after `doing`. */
  waits: [boolean, boolean]
}

/**
 * In the lesson: presses `button`, does something as soon as the dice are there, and waits until the
 * lesson says `then`. The page does that part, because a tap from here may come late. `ms` is from
 * the dice to those words. `ticks` counts the turns that the page itself had in between: a slow
 * machine has fewer in the same time, never more. Where one frame takes a second, as on the 3D table
 * here, a full wait has few too: `waits` tells there.
 */
export async function throwInLesson(page: Page, button: string, doing: Doing, then: string) {
  await motion(page).evaluate(
    (layer, { lesson, doing, then }) => {
      const coach = document.querySelector(`section[aria-label="${lesson}"]`)
      if (!coach) throw new Error('no lesson on screen')
      const thrown = new Promise<Thrown>(done => {
        let start: number | undefined
        let ticks = 0
        const tick = () => {
          ticks++
          if (ticks < 5000) setTimeout(tick)
        }
        const act = () => {
          if (doing === 'tap') document.body.click()
          else if (doing === 'key') {
            const key = new KeyboardEvent('keydown', { key: 'Shift', bubbles: true })
            document.body.dispatchEvent(key)
          } else if (doing !== 'watch') {
            coach.querySelector<HTMLElement>(`[aria-label="${doing.press}"]`)?.click()
          }
        }
        // What the words wait for is an animation of the layer itself.
        const isWaiting = () => layer.getAnimations().length > 0
        const waits: [boolean, boolean] = [false, false]
        const watcher = new MutationObserver(() => {
          if (start === undefined) {
            if (!layer.querySelector('[data-motion=dice]')) return
            start = performance.now()
            tick()
            waits[0] = isWaiting()
            act()
            waits[1] = isWaiting()
          }
          if (!coach.textContent?.includes(then)) return
          watcher.disconnect()
          done({ ms: performance.now() - start, ticks, waits })
        })
        watcher.observe(document.body, { subtree: true, childList: true, characterData: true })
      })
      Object.assign(window, { thrown })
    },
    { lesson: t.tutorial.title, doing, then }
  )
  await page.getByRole('button', { name: button, exact: true }).click()
  return page.evaluate(() => (window as unknown as { thrown: Promise<Thrown> }).thrown)
}
