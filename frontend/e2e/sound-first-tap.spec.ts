/**
 * A browser allows sound only after a tap. Playwright looks at a page with the rights of a tap, also
 * for the pictures of its trace, so this file has no trace: a page that was never touched. The rest
 * is in sound.spec.ts.
 */
import { expect, test } from './fixtures'
import { allHeard, happen, listen, names } from './support/sound'

test.use({ trace: 'off' })

test('nothing sounds before the first tap, and then there is no burst', async ({ page }) => {
  const problems: string[] = []
  page.on('console', message => {
    if (['error', 'warning'].includes(message.type())) problems.push(message.text())
  })
  // That the table is there says the file it asks for: a look at the page would count as a tap.
  const isThere = page.waitForRequest(/effects[^/]*\.mp3/)
  await page.goto('/dev/movimiento3d?level=flat')
  await isThere
  await listen(page)
  const early = await happen(page, 'cosecha', 1300)
  expect(early.length).toBeGreaterThan(4)
  expect(new Set(early.map(({ outcome }) => outcome))).toEqual(new Set(['blocked']))
  const before = (await allHeard(page)).length

  await page.keyboard.press('Shift')
  await expect
    .poll(async () => (await happen(page, 'road', 160)).at(-1)?.outcome, { timeout: 20_000 })
    .toBe('played')
  // Only the roads of just now were asked for since the tap.
  const later = (await allHeard(page)).slice(before).filter(({ sound }) => sound !== 'time')
  expect(new Set(names(later))).toEqual(new Set(['road']))
  expect(problems.filter(problem => /audio/i.test(problem))).toEqual([])
})
