/**
 * The corsair on the 3D board, on the developer page: where something is on its hex already, it stands
 * beside that and hides none of it. What the rest of Mareas looks like there: look3d and the pictures of
 * mareas-game.spec.ts.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { expect, test, type Page } from './fixtures'
import { frameOf } from './support/frame'
import { atRest, boxAt, changed, groundOf, isLaid } from './support/table3d'

test.use({ boardView: 'low', viewport: { width: 640, height: 560 } })

const contract = fileURLToPath(new URL('../../contracts/board.json', import.meta.url))
const { spots } = frameOf(JSON.parse(readFileSync(contract, 'utf8')).frames.mareas_small)
const last = spots.corners.length - 1

async function table(page: Page, search: string) {
  await page.goto(`/dev/tablero3d?level=low&bare=true&${search}`)
  await isLaid(page)
  return atRest(page)
}

type Place = readonly [x: number, y: number, z: number]
/** From the middle of its hex: the corsair, and what was there before it. */
const SHARED: Record<string, { hex: number; corsair: Place; other: Place }> = {
  fort: { hex: 21, corsair: [0.52, 0.15, 0.3], other: [-0.1, 0.25, 0] },
  light: { hex: 21, corsair: [0.52, 0.15, 0.3], other: [0, 0.25, 0] },
  // The harbour lies before the western island, so the corsair is on the other side.
  harbour: { hex: 13, corsair: [0.52, 0.15, 0.3], other: [-0.43, 0.15, 0] },
}

for (const [name, { hex, corsair, other }] of Object.entries(SHARED)) {
  test(`${name}: the corsair stands beside it`, async ({ page }) => {
    // Two whole tables, and the processor draws them.
    test.setTimeout(150_000)
    await page.emulateMedia({ reducedMotion: 'reduce' })
    const full = await table(page, `position=mareas_${name}`)
    await test.info().attach(name, { body: await page.screenshot(), contentType: 'image/png' })
    const onScreen = await groundOf(page, spots.corners, [0, 4, last - 4, last])
    const plain = await table(page, `position=mareas_${name}&plain=true`)
    const share = (at: Place) => changed(full, plain, boxAt(onScreen, spots.hexes[hex], at, 0.1))
    expect.soft(share(corsair), 'the corsair').toBeGreaterThan(0.5)
    expect.soft(share(other), 'what was there').toBeLessThan(0.05)
  })
}
