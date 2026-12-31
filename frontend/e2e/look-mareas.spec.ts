import { readFileSync } from 'node:fs'
import { createGuest, registerUser, startGame, test } from './fixtures'
import { deal } from './support/game-state'

const example = (name: string) =>
  JSON.parse(
    readFileSync(`../contracts/examples/engine/State/mareas_${name}.json`, 'utf8')
  ) as object
const OUT = process.env.LOOK_OUT ?? '/tmp/look-mareas'
const all = (process.env.LOOK ?? 'dos_orillas').split(',')
const views = (process.env.VIEWS ?? 'flat').split(',') as ('flat' | 'low' | 'high')[]
for (const view of views)
  for (const [width, height] of [
    [1440, 900],
    [390, 844],
  ])
    test.describe(`${view} ${width}`, () => {
      test.use({ boardView: view, viewport: { width, height }, hasTouch: true })
      for (const scenario of all)
        test(`look ${scenario}`, async ({ api, loginAs }) => {
          test.setTimeout(240_000)
          const user = await registerUser(api)
          const others = await Promise.all([createGuest(api), createGuest(api)])
          const game = await startGame(api, [user, ...others], 'variable', {
            expansion: { type: 'mareas', scenario: scenario as 'faros' },
          })
          deal(game, state => Object.assign(state, example(scenario)))
          const page = await loginAs(user)
          page.on('pageerror', error => console.log('PAGE', error.message))
          page.on(
            'console',
            m => m.type() === 'error' && console.log('CONSOLE', m.text().slice(0, 300))
          )
          await page.emulateMedia({ reducedMotion: 'reduce' })
          await page.goto(`/partida/${game}`)
          if (view !== 'flat') await page.locator('canvas').waitFor({ timeout: 90_000 })
          await page.waitForTimeout(view === 'flat' ? 2500 : 15000)
          await page.screenshot({ path: `${OUT}/${scenario}-${view}-${width}.png` })
        })
    })
