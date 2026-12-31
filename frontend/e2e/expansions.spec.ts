/** Expansions (rules.md section 18): the room, the frames of their boards, and the game screen. */
import { geometryOf } from '../src/features/board/frames'
import { layoutOf } from '../src/features/board/geometry'
import { t } from '../src/i18n/es'
import { BOARD } from '../src/lib/engine/contract'
import {
  authHeaders,
  createRoom,
  expect,
  gamePage,
  joinRoom,
  registerUser,
  test,
} from './fixtures'

const text = t.room.settings.expansion
const MAREAS = { type: 'mareas', scenario: 'dos_orillas' } as const

test('the frames that the browser works out are those of the rules', () => {
  const { frames, large, ...small } = BOARD
  for (const [rows, known] of [
    [frames.small, small],
    [frames.large, large],
  ] as const) {
    const { hexes, corners, edges } = known
    expect(geometryOf(rows)).toEqual({ hexes, corners, edges })
  }
  const land = { type: 'desert' } as const
  for (const rows of [frames.mareas_small, frames.mareas_large]) {
    const hexes = rows.flatMap(count => Array.from({ length: count }, () => land))
    expect(layoutOf({ hexes }).map.hexes).toHaveLength(hexes.length)
  }
})

test('a room offers no expansion that is not complete, and everybody reads the one it has', async ({
  api,
  loginAs,
}) => {
  const [ana, luis] = [await registerUser(api), await registerUser(api)]
  const plain = await createRoom(api, ana)
  const host = await loginAs(ana)
  await host.goto(`/sala/${plain.room_id}`)
  await expect(host.getByRole('heading', { name: t.room.settings.title })).toBeVisible()
  await expect(host.getByText(text.label, { exact: true })).toBeHidden()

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
  await page.goto(gamePage(game_id))
  const board = page.getByRole('region', { name: t.board.label })
  await expect(board.getByRole('listitem').filter({ hasText: /^Fila 4:.*mar/ })).toHaveCount(1)
  await expect(board.getByText(/feria/).first()).toBeAttached()
})
