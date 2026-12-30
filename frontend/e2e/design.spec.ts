import { writeFileSync } from 'node:fs'
import { type Page, test, expect, gamePage } from './fixtures'
import { t } from '../src/i18n/es'

const { page: texts, parts, sample } = t.design
const game = t.game.screen
const WIDTHS = [360, 768, 1440]
const MODES = ['light', 'dark'] as const

/**
 * The design page, once it answers to clicks and keys. Before that it may still load again, when the
 * network of the machine changes under it (src/lib/page-files.ts), and take a measurement with it.
 */
async function openDesign(page: Page) {
  await page.goto('/diseno')
  await expect(page.getByRole('radio', { name: parts.theme.day })).toBeEnabled()
}

/** [colour, ground, least contrast]: every pair the design system allows on a surface. */
const GROUNDS = ['background', 'raised', 'sunken']
const SURFACE_PAIRS: [string, string, number][] = [
  ...['foreground', 'muted-foreground', 'faint', 'link', 'gold-ink', 'success', 'info'].flatMap(
    text => GROUNDS.map((ground): [string, string, number] => [`--${text}`, `--${ground}`, 4.5])
  ),
  // A dangerous button under the pointer, and a tooltip.
  ['--background', '--link', 4.5],
  ['--background', '--foreground', 4.5],
  // Edges of controls, focus and the outline of pigments.
  ...['line-strong', 'ring', 'quill'].flatMap(line =>
    GROUNDS.map((ground): [string, string, number] => [`--${line}`, `--${ground}`, 3])
  ),
]
const PIGMENT_PAIRS: [string, string, number][] = [
  ...['wood', 'brick', 'wool', 'wheat', 'ore'].map((name): [string, string, number] => [
    `--color-on-${name}`,
    `--color-${name}`,
    4.5,
  ]),
  ...['blue', 'red', 'orange', 'white'].map((name): [string, string, number] => [
    `--color-on-player-${name}`,
    `--color-player-${name}`,
    4.5,
  ]),
  ['--color-on-vermilion', '--color-vermilion', 4.5],
  ['--color-on-vermilion', '--color-vermilion-deep', 4.5],
  ['--color-ink', '--color-gold', 4.5],
]

/** The contrast of each pair as the browser paints it, on one surface. */
function measure(page: Page, surface: string, pairs: [string, string, number][]) {
  return page.evaluate(
    ([surface, pairs]) => {
      const probe = document.createElement('div')
      probe.className = surface
      document.body.append(probe)
      const context = document.createElement('canvas').getContext('2d', {
        willReadFrequently: true,
      })!
      const luminance = (token: string) => {
        probe.style.color = `var(${token})`
        context.fillStyle = getComputedStyle(probe).color
        context.fillRect(0, 0, 1, 1)
        const [r, g, b] = [...context.getImageData(0, 0, 1, 1).data].map(value => {
          const c = value / 255
          return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
        })
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
      }
      const results = pairs.map(([text, ground, least]) => {
        const [high, low] = [luminance(text), luminance(ground)].sort((a, b) => b - a)
        return { text, ground, least, ratio: (high + 0.05) / (low + 0.05) }
      })
      probe.remove()
      return results
    },
    [surface, pairs] as const
  )
}

/** Every visible text on the page whose contrast with what is behind it is too low. */
function lowContrastTexts(page: Page) {
  return page.evaluate(() => {
    const context = document.createElement('canvas').getContext('2d', {
      willReadFrequently: true,
    })!
    type Rgb = [number, number, number]
    const paint = (color: string, under: Rgb): Rgb => {
      context.fillStyle = `rgb(${under.join(' ')})`
      context.fillRect(0, 0, 1, 1)
      context.fillStyle = color
      context.fillRect(0, 0, 1, 1)
      const [r, g, b] = context.getImageData(0, 0, 1, 1).data
      return [r, g, b]
    }
    const luminance = (rgb: Rgb) => {
      const [r, g, b] = rgb.map(value => {
        const c = value / 255
        return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
      })
      return 0.2126 * r + 0.7152 * g + 0.0722 * b
    }
    /** The colours behind an element, from the page up to it. */
    const ground = (element: Element) => {
      const layers: string[] = []
      for (let el: Element | null = element; el; el = el.parentElement) {
        layers.unshift(getComputedStyle(el).backgroundColor)
      }
      return layers.reduce<Rgb>((under, color) => paint(color, under), [255, 255, 255])
    }

    const low: string[] = []
    let checked = 0
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    while (walker.nextNode()) {
      const element = walker.currentNode.parentElement!
      const text = walker.currentNode.textContent!.trim()
      if (!text || element.closest('script, style, .sr-only')) continue
      if (!element.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue
      const style = getComputedStyle(element)
      // Text in an SVG sits on the shape's own fill: PIGMENT_PAIRS measures those.
      if (element.closest('svg')) continue
      const under = ground(element)
      const [a, b] = [luminance(paint(style.color, under)), luminance(under)].sort((x, y) => y - x)
      const ratio = (a + 0.05) / (b + 0.05)
      const size = parseFloat(style.fontSize)
      const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700)
      checked++
      if (ratio < (large ? 3 : 4.5)) low.push(`${ratio.toFixed(2)} "${text}"`)
    }
    return { low, checked }
  })
}

/** Controls that are smaller than a finger, with the touch area of small buttons (::after). */
function smallTargets(page: Page) {
  return page.evaluate(() =>
    [
      ...document.querySelectorAll<HTMLElement>(
        'main button, main select, main label:has(input), main a'
      ),
    ]
      .filter(element => element.checkVisibility())
      .map(element => {
        const after = getComputedStyle(element, '::after')
        const grow = after.position === 'absolute' ? -parseFloat(after.top) * 2 || 0 : 0
        const { width, height } = element.getBoundingClientRect()
        return { text: element.textContent, width: width + grow, height: height + grow }
      })
      .filter(({ width, height }) => width < 43.5 || height < 43.5)
  )
}

const overflow = (page: Page) =>
  page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)

for (const mode of MODES) {
  test(`every colour pair reads well (${mode})`, async ({ page }) => {
    await page.emulateMedia({ colorScheme: mode })
    await openDesign(page)
    const results = []
    for (const surface of ['surface-table', 'surface-vellum', 'surface-hall']) {
      for (const pair of await measure(page, surface, SURFACE_PAIRS)) {
        results.push({ surface, ...pair })
      }
    }
    for (const pair of await measure(page, 'surface-vellum', PIGMENT_PAIRS)) {
      results.push({ surface: 'any', ...pair })
    }
    writeFileSync(
      test.info().outputPath('contrast.txt'),
      results
        .map(
          r => `${mode} ${r.surface} ${r.text} on ${r.ground}: ${r.ratio.toFixed(2)} (${r.least})`
        )
        .join('\n')
    )
    expect(results.filter(({ ratio, least }) => ratio < least)).toEqual([])
  })

  for (const width of WIDTHS) {
    test(`the design page and the sample game work at ${width} px (${mode})`, async ({ page }) => {
      await page.emulateMedia({ colorScheme: mode })
      await page.setViewportSize({ width, height: width === 360 ? 740 : 1000 })

      await openDesign(page)
      await expect(page.getByRole('heading', { name: texts.title })).toBeVisible()
      for (const title of Object.values(texts.sections)) {
        await expect(page.getByRole('region', { name: title })).toBeVisible()
      }
      expect(await overflow(page)).toBeLessThanOrEqual(0)
      expect(await smallTargets(page)).toEqual([])
      const pageTexts = await lowContrastTexts(page)
      expect(pageTexts.checked).toBeGreaterThan(100)
      expect(pageTexts.low).toEqual([])

      // The real game screen: game-screen.spec.ts tests what it does.
      await page.goto('/diseno/partida')
      await expect(page.getByRole('region', { name: t.board.label })).toBeInViewport({ ratio: 1 })
      await expect(gamePage(page).hand).toBeInViewport({ ratio: 0.95 })
      const actions = page.getByRole('group', { name: game.actions.label })
      await expect(actions).toBeInViewport({ ratio: 1 })
      expect(await overflow(page)).toBeLessThanOrEqual(0)
      expect(await smallTargets(page)).toEqual([])
      expect((await lowContrastTexts(page)).low).toEqual([])

      // From 1280 px the shop is always there, and there is no sheet.
      if (width >= 1280) return
      await actions.getByRole('button', { name: game.actions.build }).click()
      const sheet = page.getByRole('dialog', { name: t.hand.buy.title })
      await expect(sheet).toBeVisible()
      expect((await lowContrastTexts(page)).low).toEqual([])
      await page.keyboard.press('Escape')
      await expect(sheet).toBeHidden()
    })
  }
}

/** Texts and controls that stick out of the screen, or out of a parent that cuts them. */
function cutOff(page: Page) {
  return page.evaluate(() => {
    const cut: string[] = []
    for (const element of document.querySelectorAll<HTMLElement>('main *')) {
      if (!element.checkVisibility() || element.closest('.sr-only, svg')) continue
      const isText = [...element.childNodes].some(
        node => node.nodeType === Node.TEXT_NODE && node.textContent!.trim()
      )
      if (!isText && !element.matches('button, a, input, select, textarea, img')) continue
      // What scrolls by itself, such as a wide table, can be reached.
      if (element.closest('.overflow-x-auto')) continue
      const range = document.createRange()
      range.selectNodeContents(element)
      const { left, right } = (isText ? range : element).getBoundingClientRect()
      const box = element.getBoundingClientRect()
      const isWide = isText && element.matches('button, a, label') && right > box.right + 1
      if (left < -1 || right > window.innerWidth + 1 || isWide) {
        cut.push(`${element.tagName} "${element.textContent}" ${left.toFixed()} ${right.toFixed()}`)
      }
    }
    return cut
  })
}

const enlargeText = (page: Page) =>
  page.evaluate(() => {
    document.documentElement.style.fontSize = '200%'
  })

for (const width of WIDTHS) {
  test(`every component survives text at 200% at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 })
    await openDesign(page)
    await enlargeText(page)
    expect(await overflow(page)).toBeLessThanOrEqual(0)
    expect(await cutOff(page)).toEqual([])
    expect(await smallTargets(page)).toEqual([])
  })
}

test('the sample game keeps its board and its actions with text at 200%', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await page.goto('/diseno/partida')
  const board = page.getByRole('region', { name: t.board.label })
  await expect(board).toBeVisible()
  await enlargeText(page)
  expect(await overflow(page)).toBeLessThanOrEqual(0)
  expect((await board.boundingBox())?.height).toBeGreaterThanOrEqual(230)
  for (const button of await page
    .getByRole('group', { name: game.actions.label })
    .getByRole('button')
    .all()) {
    await expect(button).toBeInViewport({ ratio: 1 })
  }
})

for (const [width, height] of [
  [667, 375],
  [844, 390],
  [932, 430],
  [1024, 600],
]) {
  test(`a phone on its side: board, hand and actions fit at ${width}x${height}`, async ({
    page,
  }) => {
    await page.setViewportSize({ width, height })
    await page.goto('/diseno/partida')
    const board = page.getByRole('region', { name: t.board.label })
    await expect(board).toBeInViewport({ ratio: 1 })
    expect((await board.boundingBox())?.height).toBe(height)
    await expect(gamePage(page).hand).toBeInViewport({ ratio: 0.95 })
    await expect(page.getByRole('group', { name: game.actions.label })).toBeInViewport({ ratio: 1 })
    expect(await smallTargets(page)).toEqual([])

    await openDesign(page)
    expect(await overflow(page)).toBeLessThanOrEqual(0)
  })
}

test('the hand shows its cards painted, chosen and disabled', async ({ page }) => {
  await openDesign(page)
  const hand = page.getByRole('list', { name: texts.hands.open })
  const wood = hand.getByRole('button', { name: sample.handOf('wood', 3) })
  await wood.click()
  await expect(wood).toHaveAttribute('aria-pressed', 'true')
  await expect(hand.getByRole('button', { name: sample.handOf('ore', 0) })).toBeDisabled()
  const still = page.getByRole('list', { name: texts.hands.disabled }).getByRole('button')
  for (const card of await still.all()) await expect(card).toBeDisabled()
  // Fails for a picture that does not exist.
  await page
    .locator('main img')
    .evaluateAll(pictures => Promise.all(pictures.map(img => (img as HTMLImageElement).decode())))
})

test('interface motion stays under 300 ms', async ({ page }) => {
  await openDesign(page)
  const longest = (selector: string) =>
    page.locator(selector).evaluate(element => {
      const style = getComputedStyle(element)
      return Math.max(
        ...`${style.transitionDuration},${style.animationDuration}`.split(',').map(parseFloat)
      )
    })
  await page.getByRole('button', { name: texts.panels.toastError }).click()
  expect(await longest('[data-sonner-toast]')).toBeLessThan(0.3)
  await page.setViewportSize({ width: 360, height: 740 })
  await page.getByRole('button', { name: texts.panels.openSheet }).click()
  await expect(page.getByRole('dialog', { name: texts.panels.roomTitle })).toBeVisible()
  expect(await longest('[role=dialog]')).toBeLessThan(0.3)
})

test('pages travel compressed, and whole', async ({ request }) => {
  const small = await request.get('/diseno', { headers: { 'Accept-Encoding': 'gzip' } })
  expect(small.headers()['content-encoding']).toBe('gzip')
  expect(small.headers()['vary']).toContain('Accept-Encoding')
  expect(await small.text()).toContain('</html>')
  const plain = await request.get('/diseno', { headers: { 'Accept-Encoding': 'identity' } })
  expect(plain.headers()['content-encoding']).toBeUndefined()
  expect(await plain.text()).toContain('</html>')
})

test('the player can choose day or night, and the choice stays', async ({ page }) => {
  await page.emulateMedia({ colorScheme: 'light' })
  await openDesign(page)
  const root = page.locator('html')
  const ground = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor)
  const day = await ground()

  // The label is what a player touches: it covers the radio button.
  await page.getByText(parts.theme.night, { exact: true }).click()
  await expect(root).toHaveAttribute('data-theme', 'night')
  expect(await ground()).not.toBe(day)

  await page.reload()
  await expect(root).toHaveAttribute('data-theme', 'night')
  await expect(page.getByRole('radio', { name: parts.theme.night })).toBeChecked()

  await page.getByText(parts.theme.system, { exact: true }).click()
  await expect(root).not.toHaveAttribute('data-theme')
  expect(await ground()).toBe(day)
})

test('dialogs, notices and tabs work with the keyboard', async ({ page }) => {
  const { panels } = texts
  await openDesign(page)

  await page.getByRole('button', { name: panels.openDialog }).press('Enter')
  const dialog = page.getByRole('alertdialog', { name: panels.dialogTitle })
  await expect(dialog.getByRole('button', { name: panels.stay })).toBeFocused()
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()

  await page.getByRole('button', { name: panels.openPopover }).press('Enter')
  const cost = page.getByText(panels.popoverTitle, { exact: true })
  await expect(cost).toBeVisible()
  await page.keyboard.press('Escape')
  await expect(cost).toBeHidden()

  await page.getByRole('tab', { name: sample.offers }).press('ArrowRight')
  await expect(page.getByRole('tab', { name: sample.log })).toBeFocused()
  await expect(page.getByRole('tabpanel', { name: sample.log })).toBeVisible()

  // The buttons are on show twice: on the table and on vellum.
  await page.getByRole('button', { name: texts.buttons.settings }).first().focus()
  await expect(page.getByRole('tooltip')).toHaveText(texts.buttons.settingsHint)

  await page.getByRole('button', { name: panels.toastError }).click()
  const reason = page.getByText(panels.toastErrorText)
  await expect(reason).toBeVisible()
  expect((await lowContrastTexts(page)).low).toEqual([])
})
