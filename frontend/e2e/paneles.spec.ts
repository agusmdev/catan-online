/**
 * The panels around the board (features/game/hand and features/game/status), on
 * the developer page that shows them with sample data. Every text is read from
 * the page, and what a panel sends is read from "Último envío".
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { type Page, test, expect } from './fixtures'
import { t } from '../src/i18n/es'

interface Options {
  fase?: string
  papel?: 'active' | 'other' | 'spectator'
  caso?: string
}

async function open(
  page: Page,
  { fase = 'main', papel = 'active', caso = 'normal' }: Options = {}
) {
  await page.goto(`/dev/paneles?fase=${fase}&papel=${papel}&caso=${caso}`)
  await expect(page.getByTestId('status')).toBeVisible()
}

const sent = async (page: Page) => JSON.parse(await page.locator('output').innerText())
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const turn = (page: Page) => page.getByRole('region', { name: t.status.turn.label, exact: true })
const plates = (page: Page) =>
  page.getByRole('list', { name: t.status.player.list }).getByRole('listitem')

test('the sample data is the same as the contract examples', () => {
  const read = (path: string) =>
    JSON.parse(readFileSync(fileURLToPath(new URL(path, import.meta.url)), 'utf8'))
  const samples = read('../src/routes/dev/-paneles/examples.json')
  for (const type of ['View', 'LegalMoves', 'GameEvent']) {
    for (const [name, sample] of Object.entries(samples[type]))
      expect(sample, `${type}/${name}`).toEqual(
        read(`../../contracts/examples/engine/${type}/${name}.json`)
      )
  }
  const message = (name: string) =>
    read(`../../contracts/examples/socket/ServerMessage/${name}.json`).players
  expect(samples.players).toEqual({
    normal: message('seat_snapshot'),
    grace: message('game_status.grace'),
    left: message('game_status.idle_and_left'),
  })
})

test.describe('buying', () => {
  test('a piece starts with its place, and the board has the way back', async ({ page }) => {
    await open(page)
    await button(page, 'Construir carretera').click()
    expect(await sent(page)).toEqual({ type: 'place', item: 'road' })
    await expect(page.getByText('Elige el lugar en el tablero.')).toBeVisible()
    await expect(button(page, 'Construir carretera')).toBeDisabled()
    await expect(page.getByRole('button', { name: /^Cancelar/ })).toHaveCount(0)
  })

  test('a development card is bought after a question', async ({ page }) => {
    await open(page)
    await button(page, 'Comprar carta de desarrollo').click()
    const dialog = page.getByRole('alertdialog')
    await expect(dialog).toContainText('Pagas 1 de lana, 1 de cereales y 1 de mineral.')
    await dialog.getByRole('button', { name: 'Cancelar' }).click()
    await expect(page.locator('output')).toHaveText('Nada')
    await button(page, 'Comprar carta de desarrollo').click()
    await dialog.getByRole('button', { name: 'Comprar' }).click()
    expect(await sent(page)).toEqual({ type: 'buy_development' })
  })

  test('says how many of my pieces are left before they run out', async ({ page }) => {
    const row = (item: 'road' | 'settlement' | 'development') =>
      page.getByRole('listitem').filter({ has: button(page, t.hand.buy.actionNamed(item)) })
    await open(page)
    await expect(row('road').getByText('Te quedan 10', { exact: true })).toBeVisible()
    // The deck is everybody's, not mine.
    await expect(row('development').getByText(/^Quedan \d+$/)).toBeVisible()
    await open(page, { caso: 'all-cards' })
    await expect(row('road').getByText('Te queda 1', { exact: true })).toBeVisible()
  })

  test('says what is missing, and that nothing is left', async ({ page }) => {
    await open(page, { caso: 'cards-1' })
    await expect(page.getByText('Te faltan 1 de madera y 1 de arcilla.')).toBeVisible()
    await expect(button(page, 'Construir carretera')).toBeDisabled()

    await open(page, { caso: 'nothing-left' })
    for (const text of [
      'No te quedan carreteras.',
      'No te quedan poblados.',
      'No te quedan ciudades.',
    ])
      await expect(page.getByText(text)).toBeVisible()
    await expect(page.getByText('Ya no quedan cartas de desarrollo.').first()).toBeVisible()
  })

  test('says when it will be possible', async ({ page }) => {
    await open(page, { papel: 'other' })
    await expect(page.getByText('Podrás construir y comprar en tu turno.')).toBeVisible()
    await open(page, { fase: 'roll' })
    await expect(page.getByText('Primero tira los dados.')).toBeVisible()
    // The fixed board has no setup (R-FIX-8), so nothing may speak of one.
    await open(page, { fase: 'first_player' })
    await expect(page.getByText(t.hand.buy.notNow.first)).toBeVisible()
    await open(page, { fase: 'roll' })
    for (const item of ['carretera', 'poblado', 'ciudad'])
      await expect(button(page, `Construir ${item}`)).toBeDisabled()
  })

  test('the bank never shows an exact number, and shows my best rate', async ({ page }) => {
    await open(page, { caso: 'short-supply' })
    const bank = page.getByRole('region', { name: 'Reserva' })
    await expect(bank).toContainText('Lana: queda una carta.')
    await expect(bank).toContainText('Madera: no queda ninguna carta.')
    await open(page, { caso: 'ports' })
    await expect(bank).toContainText(
      'Lana: quedan dos o más cartas. Puedes cambiar 2, 3 o 4 por 1.'
    )
    await expect(bank.getByText('2:1')).toBeVisible()
  })
})

test.describe('development cards', () => {
  test('Knight and Road Building ask before they are spent', async ({ page }) => {
    await open(page, { caso: 'all-cards' })
    const dialog = page.getByRole('dialog')
    await button(page, 'Jugar Caballero').click()
    await expect(dialog).toContainText('La carta se gasta.')
    await dialog.getByRole('button', { name: 'Cancelar' }).click()
    await expect(page.locator('output')).toHaveText('Nada')
    await button(page, 'Jugar Caballero').click()
    await dialog.getByRole('button', { name: 'Jugar Caballero' }).click()
    expect(await sent(page)).toEqual({ type: 'play_knight' })

    await button(page, 'Jugar Carreteras').click()
    await expect(dialog).toContainText('Solo te queda 1 carretera: colocarás una.')
    await dialog.getByRole('button', { name: 'Jugar Carreteras' }).click()
    expect(await sent(page)).toEqual({ type: 'play_road_building' })
  })

  test('Invention takes two cards, the same or different', async ({ page }) => {
    await open(page, { caso: 'all-cards' })
    await button(page, 'Jugar Invento').click()
    const dialog = page.getByRole('dialog')
    const play = dialog.getByRole('button', { name: 'Jugar Invento' })
    await dialog.getByRole('button', { name: /^Agregar lana/ }).click()
    await expect(play).toBeDisabled()
    await dialog.getByRole('button', { name: /^Agregar lana/ }).click()
    await expect(dialog).toContainText('2 de 2')
    await play.click()
    expect(await sent(page)).toEqual({
      type: 'play_year_of_plenty',
      cards: { wood: 0, brick: 0, wool: 2, wheat: 0, ore: 0 },
    })
  })

  test('Invention takes fewer when the bank is short, and none when it is empty', async ({
    page,
  }) => {
    await open(page, { caso: 'short-supply' })
    await button(page, 'Jugar Invento').click()
    const dialog = page.getByRole('dialog')
    await expect(dialog).toContainText('Solo queda 1 carta en la reserva.')
    // aria-disabled, so a player can still press it: nothing happens.
    await dialog.getByRole('button', { name: /^Agregar madera/ }).click({ force: true })
    await expect(dialog).toContainText('0 de 1')
    await dialog.getByRole('button', { name: /^Agregar lana/ }).click()
    await dialog.getByRole('button', { name: 'Jugar Invento' }).click()
    expect((await sent(page)).cards.wool).toBe(1)

    await open(page, { caso: 'empty-supply' })
    await button(page, 'Jugar Invento').click()
    await expect(dialog).toContainText('La reserva no tiene cartas: la carta no tendrá efecto.')
    await dialog.getByRole('button', { name: 'Jugar Invento' }).click()
    expect((await sent(page)).cards.wool).toBe(0)
  })

  test('Monopoly takes one resource', async ({ page }) => {
    await open(page, { caso: 'all-cards' })
    await button(page, 'Jugar Monopolio').click()
    const dialog = page.getByRole('dialog')
    const play = dialog.getByRole('button', { name: 'Jugar Monopolio' })
    await expect(play).toBeDisabled()
    await dialog.getByRole('radio', { name: 'Madera' }).focus()
    await page.keyboard.press('ArrowRight')
    await expect(dialog.getByRole('radio', { name: 'Arcilla' })).toBeChecked()
    await play.click()
    expect(await sent(page)).toEqual({ type: 'play_monopoly', resource: 'brick' })
  })

  test('says why a card cannot be played', async ({ page }) => {
    await open(page, { caso: 'bought-now' })
    await expect(button(page, 'Jugar Caballero')).toBeEnabled()
    await expect(page.getByText('1 comprada este turno.')).toBeVisible()
    await expect(button(page, 'Jugar Monopolio')).toBeDisabled()
    await expect(page.getByText('Comprada este turno. Podrás jugarla')).toBeVisible()

    await open(page, { caso: 'played-one' })
    await expect(page.getByText('Ya jugaste una carta este turno.')).toHaveCount(4)
    await expect(button(page, 'Jugar Caballero')).toBeDisabled()

    await open(page, { papel: 'other' })
    await expect(page.getByText('Podrás jugarla en tu turno.')).toBeVisible()
  })

  test('only I see my victory points', async ({ page }) => {
    await open(page)
    await expect(page.getByText('Suma 1 punto. Solo tú lo sabes.')).toBeVisible()
    await expect(plates(page).first()).toContainText('5 puntos y 1 punto que solo ves tú.')
    await open(page, { papel: 'spectator' })
    await expect(page.getByText('Suma 1 punto.')).toBeHidden()
    await expect(plates(page).first()).not.toContainText('que solo ves tú')
  })
})

test('the card picker works by pointer and by keyboard, and keeps its limits', async ({ page }) => {
  await open(page)
  const picker = page.getByRole('group', { name: 'Elige 4 cartas' })
  const add = (name: string) => picker.getByRole('button', { name: new RegExp(`^Agregar ${name}`) })
  await add('madera').click()
  await add('madera').click()
  // The hand has 2: the third press does nothing, and the button keeps the focus.
  await add('madera').click({ force: true })
  await expect(add('madera')).toHaveAccessibleName('Agregar madera: 2 de 2')

  // The hand has 1 of brick: the second press does nothing and the focus stays.
  await page.keyboard.press('ArrowRight')
  await page.keyboard.press('ArrowUp')
  await page.keyboard.press('ArrowUp')
  await expect(add('arcilla')).toBeFocused()
  await expect(add('arcilla')).toHaveAccessibleName('Agregar arcilla: 1 de 1')

  // From the first to the last, and no more than 4 in all.
  await page.keyboard.press('ArrowLeft')
  await page.keyboard.press('ArrowLeft')
  await page.keyboard.press('Enter')
  await page.keyboard.press('Enter')
  await expect(add('mineral')).toHaveAccessibleName('Agregar mineral: 1 de 4')
  await expect(picker).toContainText('4 de 4')

  await picker.getByRole('button', { name: 'Quitar madera' }).click()
  await expect(picker).toContainText('3 de 4')
})

test.describe('turn', () => {
  /** What the page says to who must act, and to everyone else. */
  const PROMPTS: Record<string, [mine: string, theirs: string]> = {
    first_player: ['Tira los dados. Empieza quien saque más.', 'Falta que tire Ana (blanco).'],
    setup_settlement: ['Coloca tu primer poblado.', 'Invitado 4821 coloca su primer poblado.'],
    setup_road: ['Coloca una carretera junto a ese poblado.', 'Ana coloca una carretera.'],
    roll: ['Tira los dados o juega una carta de desarrollo.', 'Ana (azul) va a tirar los dados.'],
    discard: ['Salió un 7. Descarta 5 cartas.', 'Falta que descarten Ana (azul) y Bruno.'],
    move_robber: ['Mueve el ladrón a otro terreno.', 'Ana (azul) mueve el ladrón.'],
    steal: ['Elige a quién robarle: ', 'Ana (azul) elige a quién robarle.'],
    main: ['Construye, comercia o termina tu turno.', 'Es el turno de Ana (azul).'],
    request: [
      'Construye, comercia o termina tu turno.',
      'Ana (azul) busca un trato. Puedes proponerle uno.',
    ],
    road_building: ['Coloca ', 'Ana (azul) coloca carreteras gratis.'],
    finished: ['¡Ganaste la partida!', 'Ana (azul) ganó la partida.'],
  }
  for (const [phase, [mine, theirs]] of Object.entries(PROMPTS)) {
    test(`says what to do, or whom the game waits for: ${phase}`, async ({ page }) => {
      await open(page, { fase: phase })
      await expect(turn(page)).toContainText(mine)
      await open(page, { fase: phase, papel: 'other' })
      await expect(turn(page)).toContainText(theirs)
      await open(page, { fase: phase, papel: 'spectator' })
      const seen = phase === 'request' ? 'Es el turno de Ana (azul).' : theirs
      await expect(turn(page)).toContainText(seen)
      await expect(turn(page).getByRole('button')).toHaveCount(0)
    })
  }

  test('the main action rolls or ends the turn', async ({ page }) => {
    await open(page, { fase: 'first_player' })
    await button(page, 'Tirar los dados').click()
    expect(await sent(page)).toEqual({ type: 'roll_first' })
    await open(page, { fase: 'roll' })
    await button(page, 'Tirar los dados').click()
    expect(await sent(page)).toEqual({ type: 'roll_dice' })
    await open(page)
    await button(page, 'Terminar turno').click()
    expect(await sent(page)).toEqual({ type: 'end_turn' })
  })

  test('the clock counts down and warns near the end', async ({ page }) => {
    await open(page, { caso: 'ending' })
    const clock = turn(page).getByRole('timer')
    const secondsLeft = async () => Number(/0:(\d\d)/.exec(await clock.innerText())?.[1])
    // The warning is the fill of the clock. In a game it is also said aloud: see the next test.
    const look = () =>
      clock.evaluate(element => ({
        fill: getComputedStyle(element).backgroundColor,
        text: element.textContent,
      }))
    const calm = await look()
    expect(calm.fill).toBe('rgba(0, 0, 0, 0)')
    expect(await secondsLeft()).toBeGreaterThan(15)
    await expect.poll(async () => (await look()).fill, { timeout: 20_000 }).not.toBe(calm.fill)
    expect(await secondsLeft()).toBeLessThanOrEqual(15)
    await expect(clock).toHaveAccessibleName(/^Tu tiempo: (1[0-5]|\d) segundos$/)
  })

  test('a page that was busy when the time got short still says so', async ({ page }) => {
    await page.goto('/dev/tratos?caso=hurry')
    const warning = page.getByTestId('aloud').getByRole('alert')
    await expect(warning).toBeAttached()
    // Two seconds after it opens the warning is due, and nothing runs on the page then.
    await page.evaluate(() => {
      const end = performance.now() + 3000
      while (performance.now() < end);
    })
    // What to do is said with it when both came during the busy time.
    await expect(warning).toHaveText(/(^|\. )Se acaba tu tiempo: \d+ segundos\.$/)
  })

  test('each player who must act has a clock, and a game may have none', async ({ page }) => {
    await open(page, { fase: 'discard' })
    await expect(turn(page).getByRole('timer')).toHaveCount(2)
    await expect(turn(page).getByRole('timer').last()).toHaveAccessibleName(/^Tiempo de Bruno: /)
    await open(page, { caso: 'no-timer' })
    await expect(page.getByRole('timer')).toHaveCount(0)
  })

  test('a lost connection pauses the clock and shows the time that is left', async ({ page }) => {
    await open(page, { caso: 'grace', papel: 'other' })
    await expect(turn(page).getByRole('timer')).toHaveAccessibleName(
      'El reloj de Ana (azul) está en pausa con 38 segundos'
    )
    await expect(turn(page).getByRole('timer')).toHaveText('0:38')
    await expect(plates(page).first()).toContainText(/Un bot jugará en 5\d segundos/)
  })

  test('says who is away before a bot is on its way, and when the game was stopped', async ({
    page,
  }) => {
    await open(page, { caso: 'offline', papel: 'other' })
    await expect(plates(page).first()).toContainText('Sin conexión')
    await expect(turn(page).getByRole('timer')).toHaveText('0:38')
    await open(page, { caso: 'stopped' })
    await expect(turn(page)).toContainText('La partida se detuvo. Nadie ganó.')
    await expect(button(page, 'Terminar turno')).toHaveCount(0)
    await expect(plates(page).first()).not.toContainText('Juega')
  })

  test('I can take my seat back from the bot', async ({ page }) => {
    await open(page, { caso: 'bot-plays' })
    await expect(turn(page)).toContainText('Un bot juega por ti.')
    await expect(button(page, 'Terminar turno')).toHaveCount(0)
    await button(page, 'Volver a jugar').click()
    expect(await sent(page)).toEqual({ type: 'resume_play' })
  })
})

test('players: seat order, equal names, awards and every number with its word', async ({
  page,
}) => {
  await open(page)
  const names = ['Ana (azul)', 'Bruno', 'Invitado 4821', 'Ana (blanco)']
  for (const [seat, name] of names.entries())
    await expect(plates(page).nth(seat)).toContainText(name)
  await expect(plates(page).nth(0)).toHaveAttribute('aria-current', 'true')
  await expect(plates(page).nth(0)).toContainText('Mayor ruta comercial')
  await expect(plates(page).nth(1)).toContainText('Mayor ejército')
  await expect(plates(page).nth(1)).toContainText('8 cartas en la mano')

  await button(page, 'Ver detalles de Bruno').click()
  const dialog = page.getByRole('dialog', { name: 'Bruno' })
  await expect(dialog).toContainText('Caballeros jugados3')
  await expect(dialog.getByRole('list', { name: 'Premios' })).toContainText('Mayor ejército')
  await expect(dialog).toContainText('13 carreteras, 3 poblados y 4 ciudades')
  await page.keyboard.press('Escape')
  await expect(dialog).toBeHidden()

  await open(page, { caso: 'bot-plays' })
  await button(page, 'Ver detalles de Bot').click()
  await expect(page.getByRole('dialog')).toContainText('Un bot de nivel medio')
})

test.describe('log', () => {
  test('tells every event, in second person for me', async ({ page }) => {
    await open(page)
    const log = page.getByRole('region', { name: 'Qué pasó' })
    await expect(log.getByRole('listitem')).toHaveCount(36)
    for (const text of [
      'Le robaste 1 de cereales a Bruno.',
      'Cambiaste 2 de mineral por 1 de cereales con Invitado 4821.',
      'Te quedaste con todos los cereales: 2 de Bruno y 2 de Invitado 4821.',
      'La Mayor ruta comercial ahora es tuya: 2 puntos.',
      'La reserva solo tenía 1 de arcilla, todo para Bruno.',
      'Compraste una carta de desarrollo: ',
      '(Se acabó el tiempo)',
    ])
      await expect(log, text).toContainText(text)
    await expect(log).not.toContainText(/undefined|NaN|null|\[object/)
  })

  test('the note of the clock is not on the line of the next player', async ({ page }) => {
    await open(page)
    const turns = page
      .getByRole('region', { name: 'Qué pasó' })
      .getByRole('listitem')
      .filter({ hasText: /^Turno \d/ })
    await expect(turns.first()).toBeAttached()
    await expect(turns.filter({ hasText: t.status.log.byTimer })).toHaveCount(0)
  })

  test('hides from the others what only I may know', async ({ page }) => {
    await open(page, { papel: 'spectator' })
    const log = page.getByRole('region', { name: 'Qué pasó' })
    await expect(log).toContainText('Ana (azul) le robó una carta a Bruno.')
    await expect(log).toContainText('Ana (azul) compró una carta de desarrollo.')
    await expect(log).not.toContainText(/robó 1 de|desarrollo: /)
  })

  test('follows the newest event unless I scrolled up', async ({ page }) => {
    await open(page)
    const items = page.getByRole('region', { name: 'Qué pasó' }).getByRole('listitem')
    await page.getByTestId('log').scrollIntoViewIfNeeded()
    await expect(items.last()).toBeInViewport()
    await items.first().scrollIntoViewIfNeeded()
    await button(page, 'Agregar suceso').click()
    await expect(items).toHaveCount(37)
    await expect(items.first()).toBeInViewport()
    await button(page, 'Ir a lo más reciente').click()
    await expect(items.last()).toBeInViewport()
    await expect(button(page, 'Ir a lo más reciente')).toBeHidden()
  })
})

test('every card has its picture', async ({ page }) => {
  await open(page, { caso: 'all-cards' })
  const pictures = page.getByTestId('hand').locator('img')
  // One of each resource and of each development card. The rest are the signs of the shop and the bank.
  await expect(page.getByTestId('hand').locator('img[src*="/cards/"]')).toHaveCount(10)
  for (const picture of await pictures.all())
    await expect
      .poll(() => picture.evaluate((image: HTMLImageElement) => image.naturalWidth))
      .toBeGreaterThan(0)
})

test('reactions: one at a time, with a rest, and a bubble on the plate', async ({ page }) => {
  await open(page, { caso: 'full-table' })
  await expect(plates(page).nth(1)).toContainText('No me conviene')
  await expect(plates(page).nth(2)).toContainText('Sorpresa')

  await button(page, t.status.reaction.open).click()
  await button(page, 'Buena jugada').click()
  expect(await sent(page)).toEqual({ type: 'phrase', key: 'nice_move' })
  await expect(button(page, 'Buena jugada')).toBeHidden()
  await button(page, t.status.reaction.open).click()
  await expect(button(page, 'Aplauso')).toBeDisabled()
  await expect(button(page, 'Aplauso')).toBeEnabled()
  await button(page, 'Aplauso').click()
  expect(await sent(page)).toEqual({ type: 'emote', key: 'applause' })
})

for (const caso of ['normal', 'full-table', 'grace', 'offline', 'bot-plays']) {
  test(`nothing is wider than the page or its plate, at any width: ${caso}`, async ({ page }) => {
    // From the narrowest on: a log that gets narrower is not at its end any more, and offers a
    // small button for that.
    await page.setViewportSize({ width: 360, height: 900 })
    await open(page, { fase: caso === 'grace' ? 'discard' : 'main', caso })
    for (const width of [360, 768, 1440]) {
      await page.setViewportSize({ width, height: 900 })
      const { overflowing, small } = await page.evaluate(() => ({
        overflowing: [
          document.documentElement,
          ...document.querySelectorAll('[data-testid=status] li'),
        ]
          .filter(element => element.scrollWidth > element.clientWidth + 1)
          .map(element => element.textContent?.slice(0, 80)),
        small: [...document.querySelectorAll('[data-testid] button')]
          .map(element => ({ name: element.textContent, box: element.getBoundingClientRect() }))
          .filter(({ box }) => box.width > 0 && (box.width < 44 || box.height < 44))
          .map(({ name }) => name),
      }))
      expect(overflowing, `${width} px`).toEqual([])
      expect(small, `smaller than 44 px at ${width} px`).toEqual([])
    }
  })
}
