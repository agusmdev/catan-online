/**
 * What the 3D table looks like, as far as numbers can say it: the pictures and the cost are measured
 * on the developer page. The browsers draw with the processor, so the windows are small.
 */
import { t } from '../src/i18n/es'
import { expect, test, type Page } from './fixtures'
import { difference, middle, rgbOf, sights, type Rgb } from './support/colour'

interface Box {
  x: number
  y: number
  width: number
  height: number
}

/** The pixels of a picture, four numbers for each, row by row. As text: as numbers they take seconds. */
async function decoded(page: Page, picture: Buffer) {
  const pixels = await page.evaluate(async text => {
    const bytes = Uint8Array.from(atob(text), letter => letter.charCodeAt(0))
    const image = await createImageBitmap(new Blob([bytes]))
    const brush = new OffscreenCanvas(image.width, image.height).getContext('2d')!
    brush.drawImage(image, 0, 0)
    const { data } = brush.getImageData(0, 0, image.width, image.height)
    let letters = ''
    for (const value of data) letters += String.fromCharCode(value)
    return btoa(letters)
  }, picture.toString('base64'))
  return Buffer.from(pixels, 'base64')
}

/** How light each pixel is, from 0 to 255, row by row. */
async function lightOf(page: Page, clip: Box): Promise<number[]> {
  const data = await decoded(page, await page.screenshot({ clip, scale: 'css' }))
  return Array.from({ length: data.length / 4 }, (_, i) =>
    Math.round(data[i * 4] * 0.3 + data[i * 4 + 1] * 0.59 + data[i * 4 + 2] * 0.11)
  )
}

/** The same, once two pictures in a row are equal: everything has arrived and nothing moves. */
async function lightAtRest(page: Page, clip: Box) {
  let last = ''
  await expect(async () => {
    const now = (await lightOf(page, clip)).join()
    const isStill = now === last
    last = now
    expect(isStill).toBe(true)
  }).toPass({ timeout: 25_000, intervals: [400] })
  return last.split(',').map(Number)
}

const isLaid = (page: Page) =>
  expect(page.locator('[data-ready=true]')).toBeVisible({ timeout: 90_000 })

for (const colorScheme of ['light', 'dark'] as const) {
  test.describe(colorScheme === 'light' ? 'by day' : 'by night', () => {
    test.use({ boardView: 'low', colorScheme, viewport: { width: 360, height: 640 } })

    test('the robber stands out on forest and rock on a phone', async ({ page }) => {
      test.setTimeout(75_000)
      await page.emulateMedia({ reducedMotion: 'reduce', colorScheme })
      await page.goto('/dev/tablero3d?position=late&offer=hexes&level=low')
      await isLaid(page)
      for (const land of [t.board.terrain.forest, t.board.terrain.mountains]) {
        const place = page.getByRole('button', { name: new RegExp(`^${land} `, 'i') }).first()
        const name = await place.getAttribute('aria-label')
        // The robber stands to the left of the number: ART3D.md, "Measures".
        const [x, y, unit] = await page.locator('[data-parts]').evaluate((frame, name) => {
          const place = document.querySelector(`[data-target][aria-label="${name}"]`)!
          const { x, y, width, height } = place.getBoundingClientRect()
          const [left, , right] = JSON.parse((frame as HTMLElement).dataset.parts!)[54] as number[]
          return [x + width / 2, y + height / 2, (right - left) / 0.6]
        }, name)
        const clip = {
          x: Math.round(x - unit * 0.64),
          y: Math.round(y - unit * 0.55),
          width: Math.round(unit * 0.38),
          height: Math.round(unit * 0.68),
        }
        const before = await lightAtRest(page, clip)
        await place.focus()
        await page.keyboard.press('Enter')
        await page.getByRole('button', { name: t.board.dev.place }).click()
        await expect(page.getByRole('region', { name: t.board.label })).toContainText(
          t.board.description.blocked(name!)
        )
        // His edge is bright where it was not before. The lamp at his feet alone is a few pixels.
        const edge = async () =>
          (await lightOf(page, clip)).filter((light, i) => light >= 205 && before[i] <= 160).length
        await expect
          .poll(edge, { message: `${name}, bright pixels around him`, timeout: 20_000 })
          .toBeGreaterThanOrEqual(14)
      }
    })
  })
}

/** The whole window, one colour for each CSS pixel, once two pictures in a row are equal. */
async function colours(page: Page) {
  let picture = Buffer.alloc(0)
  await expect(async () => {
    const before = picture
    picture = await page.screenshot({ scale: 'css' })
    expect(picture.equals(before)).toBe(true)
  }).toPass({ timeout: 30_000, intervals: [400] })
  const data = await decoded(page, picture)
  const { width } = page.viewportSize()!
  return (x: number, y: number): Rgb => {
    const at = (y * width + x) * 4
    return [data[at], data[at + 1], data[at + 2]]
  }
}

/** The colour of a player in the light and in the shade: a wall is darker than a roof. */
const shadesOf = (paint: string) =>
  [1, 0.85, 0.7, 0.55, 0.42].map(
    share => rgbOf(paint).map(value => value * share) as unknown as Rgb
  )

for (const colorScheme of ['light', 'dark'] as const) {
  test.describe(colorScheme === 'light' ? 'by day' : 'by night', () => {
    test.use({ boardView: 'low', colorScheme, viewport: { width: 360, height: 640 } })

    test('whose each house is shows on a phone, on every land', async ({ page }) => {
      test.setTimeout(75_000)
      await page.emulateMedia({ reducedMotion: 'reduce', colorScheme })
      await page.goto('/dev/tablero3d?position=crowded&level=low')
      await isLaid(page)
      const buildings = JSON.parse(
        (await page.locator('[data-buildings]').getAttribute('data-buildings'))!
      ) as { corner: number; piece: string; colour: string; paint: string }[]
      const withPieces = await colours(page)
      const parts = await page.locator('[data-parts]').evaluate(frame => {
        const { x, y } = frame.getBoundingClientRect()
        const boxes = JSON.parse((frame as HTMLElement).dataset.parts!) as number[][]
        return boxes.map(box => box.map((side, i) => Math.round(side + (i % 2 ? y : x))))
      })
      await page
        .getByRole('combobox', { name: t.board.dev.position })
        .selectOption({ label: t.board.dev.positions.cleared })
      await expect(page).toHaveURL(/cleared/)
      await isLaid(page)
      const bare = await colours(page)

      const drawn = new Map<string, Rgb[]>()
      for (const { corner, piece: kind, colour, paint } of buildings) {
        const name = `${colour} ${kind} on corner ${corner}`
        const [left, top, right, bottom] = parts[corner]
        const unit = (right - left) / 0.4 // docs/ART3D.md, "Measures": the side of a hexagon.
        const piece: Rgb[] = []
        const ground: Rgb[] = []
        for (let y = Math.round((top + bottom) / 2 - unit * 0.5); y <= bottom; y++) {
          for (let x = left; x <= right; x++) {
            const [now, land] = [withPieces(x, y), bare(x, y)]
            if (difference(now, land) < 5) continue
            piece.push(now)
            ground.push(land)
          }
        }
        const shades = shadesOf(paint)
        const own = piece.filter(pixel => shades.some(shade => difference(pixel, shade) < 11))
        // Measured on 28 December 2026. Before, a coloured roof on a brown house had 25 to 70 pixels
        // where 90 are asked for now, no pale line by night, and orange was 6 from wheat and clay.
        const pale = piece.filter(([r, g, b]) => Math.min(r, g, b) > 150)
        const apart = difference(middle(own), middle(ground))
        expect(own.length, `${name}, pixels in its colour`).toBeGreaterThan(unit ** 2 * 0.1)
        expect(own.length / piece.length, `${name}, share of its colour`).toBeGreaterThan(0.4)
        expect(pale.length / piece.length, `${name}, its pale line`).toBeGreaterThan(0.12)
        expect(apart, `${name}, from the ground`).toBeGreaterThan(12)
        drawn.set(colour, [...(drawn.get(colour) ?? []), ...own])
      }

      const seen = [...drawn].map(([colour, pixels]) => [colour, middle(pixels)] as const)
      expect(seen).toHaveLength(4)
      for (const [i, [colour, pixel]] of seen.entries()) {
        for (const [other, otherPixel] of seen.slice(i + 1)) {
          for (const sight of sights) {
            const apart = difference(pixel, otherPixel, sight)
            expect(apart, `${colour} and ${other}, ${sight}`).toBeGreaterThan(18)
          }
        }
      }
    })
  })
}

/** docs/ART3D.md, "How it is built": of one frame, with its shadow pass. */
const BUDGETS = {
  low: { triangles: 80_000, calls: 60 },
  // Of high. It has the same models and one shadow map too, but the processor takes minutes for it.
  medium: { triangles: 250_000, calls: 150 },
}
/** Draws the table a few times, waits for each, and gives its cost. Then the picture is the newest. */
async function measured(page: Page) {
  await page.getByRole('button', { name: t.board.dev.measure }).press('Enter')
  const cost = page.getByRole('status', { name: t.board.dev.measured })
  await expect(cost).toContainText('withShadows', { timeout: 45_000 })
  return JSON.parse(await cost.innerText()).withShadows as { triangles: number; calls: number }
}
function keepsBudget(cost: { triangles: number; calls: number }, level: keyof typeof BUDGETS) {
  expect(cost.triangles).toBeLessThanOrEqual(BUDGETS[level].triangles)
  expect(cost.calls).toBeLessThanOrEqual(BUDGETS[level].calls)
  // The models are all there, not only the frame around them.
  expect(cost.triangles).toBeGreaterThan(30_000)
}

test.describe('in the low level', () => {
  test.use({ boardView: 'low', viewport: { width: 240, height: 320 } })

  for (const [what, position] of [
    ['the fullest table', 'late'],
    ['a table of Voyages with everything on it', 'voyagesFull'],
  ] as const) {
    test(`${what} keeps its budget`, async ({ page }) => {
      test.setTimeout(75_000)
      await page.goto(`/dev/tablero3d?position=${position}&level=low`)
      await isLaid(page)
      keepsBudget(await measured(page), 'low')
    })
  }
})

test.describe('with shadows, on the largest map', () => {
  // The cost is the same in every window, and a small one is drawn sooner.
  test.use({ boardView: 'medium', viewport: { width: 240, height: 320 } })

  // Its maps have up to 40 hexes that are not water, where the base game has 19 or 30.
  test('a table of Voyages with everything on it keeps its budget', async ({ page }) => {
    test.setTimeout(240_000)
    await page.goto('/dev/tablero3d?position=voyagesFull&level=medium')
    await isLaid(page)
    keepsBudget(await measured(page), 'medium')
  })
})

test.describe('with shadows', () => {
  test.use({ boardView: 'medium', colorScheme: 'dark', viewport: { width: 260, height: 460 } })

  test('the fullest table keeps its budget, and its shadows have no grain', async ({ page }) => {
    test.setTimeout(170_000)
    await page.emulateMedia({ reducedMotion: 'reduce', colorScheme: 'dark' })
    await page.goto('/dev/tablero3d?position=late&level=medium')
    await isLaid(page)
    const closer = page.getByRole('button', { name: t.board.zoom.in })
    for (let step = 0; step < 4; step++) await closer.press('Enter')
    keepsBudget(await measured(page), 'medium')

    // The table alone, without the buttons over its right side. The cost above it moved it a little,
    // and until it is drawn again there it is empty.
    const box = await page.locator('canvas').boundingBox()
    if (!box) throw new Error('not on screen')
    const [width, height] = [190, 160]
    const clip = { x: box.x, y: Math.ceil(box.y), width, height }
    let light: number[] = []
    await expect
      .poll(
        async () => {
          light = await lightAtRest(page, clip)
          return Math.max(...light) - Math.min(...light)
        },
        { timeout: 40_000 }
      )
      .toBeGreaterThan(150)
    // A dot is a little lighter or a little darker than all four pixels around it.
    let dots = 0
    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        const at = y * width + x
        const steps = [-1, 1, -width, width].map(way => light[at] - light[at + way])
        const isDot = [1, -1].some(sign => steps.every(d => d * sign >= 3 && d * sign <= 30))
        if (isDot) dots++
      }
    }
    expect(dots / (width * height)).toBeLessThan(0.03)
  })
})
