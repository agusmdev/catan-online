/** Expansions (rules.md section 18): the room, and a game on a board with sea. */
import { later, t } from '../src/i18n/es'
import { authHeaders, createRoom, expect, gamePage, joinRoom, registerUser, test } from './fixtures'

const text = t.room.settings.expansion
const MAREAS = { type: 'mareas', scenario: 'dos_orillas' } as const
const MURALLAS = { type: 'murallas' } as const

test('a room offers no expansion that is not complete, and everybody reads the one it has', async ({
  api,
  loginAs,
}) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const plain = await createRoom(api, ana)
  const host = await loginAs(ana)
  await host.goto(`/sala/${plain.room_id}`)
  await expect(host.getByRole('heading', { name: t.room.settings.title })).toBeVisible()
  for (const { name } of [t.mareas, t.caravanas, t.murallas, t.voyages])
    await expect(host.getByRole('radio', { name })).toBeVisible()
  await expect(host.getByRole('radio', { name: t.voyages.name })).toHaveCount(0)

  const room = await createRoom(api, ana, { expansion: MAREAS })
  await joinRoom(api, luis, room.code)
  await host.goto(`/sala/${room.room_id}`)
  await expect(host.getByRole('radio', { name: t.mareas.name })).toBeChecked()
  await expect(host.getByLabel(t.mareas.scenario)).toHaveValue(MAREAS.scenario)
  await expect(host.getByRole('radio', { name: t.room.settings.board.fixed })).toBeDisabled()
  const friend = await loginAs(luis)
  await friend.goto(`/sala/${room.room_id}`)
  const { name } = t.mareas.scenarios[MAREAS.scenario]
  await expect(friend.getByText(`${t.mareas.name}: ${name}`)).toBeVisible()

  await host.locator('label').filter({ hasText: text.none }).click()
  await expect(friend.getByText(t.mareas.about)).toBeHidden()

  await host.locator('label').filter({ hasText: t.voyages.name }).click()
  await host.getByLabel(t.voyages.scenario).selectOption('watchfires')
  const dens = t.voyages.scenarios.watchfires.name
  await expect(friend.getByText(`${t.voyages.name}: ${dens}`)).toBeVisible()
})

test('only a room with an expansion downloads its code', async ({ api, loginAs }) => {
  const ana = await registerUser(api)
  const variants = { chronicles: false, truce: false, harbour_guild: false }
  const choices = [
    MAREAS,
    { type: 'caravanas', scenario: 'fair', variants },
    { type: 'voyages', scenario: 'first_light' },
    { type: 'murallas' },
  ] as const
  const page = await loginAs(ana)
  const scripts = new Set<string>()
  page.on('request', request => {
    if (request.resourceType() === 'script') scripts.add(request.url())
  })
  const open = async (choice: (typeof choices)[number] | null) => {
    const room = await createRoom(api, ana, { expansion: choice })
    await page.goto(`/sala/${room.room_id}`)
    await expect(page.getByRole('radio', { name: t.room.settings.board.variable })).toBeVisible()
    if (choice) await expect(page.getByRole('radio', { name: t[choice.type].name })).toBeChecked()
  }
  await open(null)
  // With the code of an expansion in a script that every room has, its room would ask for nothing new.
  for (const choice of choices) {
    const before = scripts.size
    await open(choice)
    expect(scripts.size, choice.type).toBeGreaterThan(before)
  }
})

test('the screen shows a board with sea, and says what lies where', async ({ api, loginAs }) => {
  const ana = await registerUser(api)
  const room = await createRoom(api, ana, { expansion: MAREAS, bots: 'easy' })
  const headers = authHeaders(ana)
  for (const seat of [1, 2, 3])
    await api.put(`/rooms/${room.room_id}/seats/${seat}/bot`, { headers, data: {} })
  const started = await api.post(`/rooms/${room.room_id}/start`, { headers })
  const { game_id } = (await started.json()) as { game_id: string }
  const page = await loginAs(ana)
  await page.goto(`/partida/${game_id}`)
  const board = page.getByRole('region', { name: t.board.label })
  await expect(board.getByRole('listitem').filter({ hasText: /^Fila 4:.*mar/ })).toHaveCount(1)
  await expect(board.getByText(new RegExp(t.terms.fair.one)).first()).toBeAttached()
})

test('a room for a duel has two places, and the open road needs a variant', async ({
  api,
  loginAs,
}) => {
  const ana = await registerUser(api)
  const variants = { chronicles: false, truce: false, harbour_guild: false }
  const fair = { type: 'caravanas', scenario: 'fair', variants } as const
  const room = await createRoom(api, ana, { expansion: fair })
  const host = await loginAs(ana)
  await host.goto(`/sala/${room.room_id}`)
  const scenario = host.getByLabel(t.caravanas.scenario)
  const seats = t.room.settings.players
  await scenario.selectOption('duel')
  await expect(host.getByText(seats.exactly(2))).toBeVisible()
  await expect(host.getByRole('radio', { name: seats.count(2), exact: true })).toBeChecked()

  await scenario.selectOption('open_road')
  await expect(host.getByRole('radio', { name: seats.count(3), exact: true })).toBeChecked()
  const chronicles = host.getByRole('switch', { name: t.caravanas.variants.chronicles.name })
  await expect(chronicles).toBeChecked()
  await expect(chronicles).toBeDisabled()
  await host.getByRole('switch', { name: t.caravanas.variants.harbour_guild.name }).click()
  await expect(chronicles).toBeEnabled()
})

test('from a new room to a duel of Caravanas, all by hand', async ({ api, loginAs }) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const room = await createRoom(api, ana)
  await joinRoom(api, luis, room.code)
  const [host, friend] = [await loginAs(ana), await loginAs(luis)]
  for (const page of [host, friend]) await page.goto(`/sala/${room.room_id}`)

  await host.locator('label').filter({ hasText: t.caravanas.name }).click()
  const { duel } = t.caravanas.scenarios
  await host.getByLabel(t.caravanas.scenario).selectOption({ label: duel.name })
  await host.getByRole('switch', { name: t.caravanas.variants.chronicles.name }).click()
  // The friend reads what they are about to play, and where to begin.
  const chosen = t.caravanas.summary(duel.name, [t.caravanas.variants.chronicles.name])
  await expect(friend.getByText(`${t.caravanas.name}: ${chosen}`)).toBeVisible()
  await friend.getByRole('button', { name: text.guide, exact: true }).click()
  const guide = friend.getByRole('dialog', { name: t.caravanas.name })
  await expect(guide).toContainText(duel.start)
  await guide.getByRole('button', { name: t.common.close }).click()

  // A duel has two places, and both are taken.
  await friend.getByRole('button', { name: t.room.ready.action, exact: true }).click()
  await host.getByRole('button', { name: t.room.begin.action, exact: true }).click()
  for (const page of [host, friend]) {
    await expect(page).toHaveURL(/\/partida\//)
    const { board } = gamePage(page)
    await expect(board.getByText(/de los colonos libres/)).toHaveCount(2)
  }
})

test('Murallas: a room says how it is won, and its game opens with the placement', async ({
  api,
  loginAs,
}) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const room = await createRoom(api, ana, { expansion: MURALLAS, bots: 'easy' })
  await joinRoom(api, luis, room.code)
  const friend = await loginAs(luis)
  await friend.goto(`/sala/${room.room_id}`)
  await expect(
    friend.getByText(`${t.murallas.name}: ${(await later.murallas()).summary}`)
  ).toBeVisible()
  await expect(friend.getByText(t.murallas.about)).toBeVisible()

  const headers = authHeaders(ana)
  for (const seat of [2, 3])
    await api.put(`/rooms/${room.room_id}/seats/${seat}/bot`, { headers, data: {} })
  await api.put(`/rooms/${room.room_id}/ready`, {
    headers: authHeaders(luis),
    data: { ready: true },
  })
  const started = await api.post(`/rooms/${room.room_id}/start`, { headers })
  const { game_id } = (await started.json()) as { game_id: string }
  const page = await loginAs(ana)
  await page.goto(`/partida/${game_id}`)
  await expect(page.getByRole('region', { name: t.board.label })).toBeVisible()
  await expect(page.getByRole('button', { name: t.status.turn.roll })).toBeVisible()
})
