/**
 * The browser's side of contracts/socket.md, rule by rule, on its page for developers. The page runs
 * the state machine of the app over a written script. The messages are the examples of the contract.
 * Real connections to the real server are in game.spec.ts.
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { t } from '../src/i18n/es'
import { test, expect, type Page } from './fixtures'

const examples = fileURLToPath(new URL('../../contracts/examples/socket', import.meta.url))
const example = (name: string) =>
  JSON.parse(readFileSync(`${examples}/ServerMessage/${name}.json`, 'utf8'))
const text = t.connection.dev

const GAME = '00000000-0000-4000-8000-000000000100'
const MOVE = '00000000-0000-4000-8000-0000000000a1'
const watchGame = { type: 'watch', target: { type: 'game', game_id: GAME } }

const got = (name: string, changes: object = {}) => ({
  type: 'message',
  message: { ...example(name), ...changes },
})
const wait = (ms: number) => ({ type: 'wait', ms })
const token = (value: string | null) => ({ type: 'token', token: value })
const follow = { type: 'follow', target: watchGame.target }
const opened = { type: 'opened' }
const closed = { type: 'closed' }
const move = { type: 'move', client_move_id: MOVE, move: { type: 'end_turn' } }

/** Signed in, the game open, the first snapshot (seq 41) here. */
const connected = [token('one'), follow, opened, got('welcome')]
const playing = [...connected, got('seat_snapshot')]
const update = (seq: number) => got('seat_update', { seq })
const accepted = (seq: number) => got('move_accepted', { client_move_id: MOVE, seq })
const rejected = (name: string) => got(`move_rejected.${name}`, { client_move_id: MOVE })

interface Done {
  at: number
  effect: { do: string; message?: { type: string } & Record<string, unknown> }
}

/** Runs a script. `sent` leaves out the opening lines that every connection has. */
async function run(page: Page, script: object[]) {
  if (!page.url().includes('/dev/partida')) await page.goto('/dev/partida')
  const read = async (label: string) =>
    JSON.parse(await page.getByRole('region', { name: label }).locator('pre').innerText())
  await page.getByLabel(text.script).fill(JSON.stringify(script))
  const state = await read(text.state)
  const trace: Done[] = await read(text.trace)
  const sent = trace.flatMap(({ at, effect }) =>
    effect.message && effect.message.type !== 'hello' ? [{ at, ...effect.message }] : []
  )
  return { state, trace, sent, did: trace.map(({ effect }) => effect.do) }
}

const times = (sent: { at: number; type: string }[], type: string) =>
  sent.filter(message => message.type === type).map(({ at }) => at)

test('says hello first, then asks for the game (WS-AUTH-2, WS-WATCH-1)', async ({ page }) => {
  const before = await run(page, connected.slice(0, 3))
  expect(before.trace.at(-1)?.effect.message).toEqual({ type: 'hello', protocol: 5, token: 'one' })

  const { state, sent } = await run(page, playing)
  expect(sent).toEqual([{ at: 0, ...watchGame }])
  expect(state.following).toEqual({ status: 'live' })
  expect(state.game.seq).toBe(41)
  expect(state.user.user_id).toBe(example('welcome').user_id)
})

test('waits longer each time, and only a snapshot starts the waits again (WS-CONN-1)', async ({
  page,
}) => {
  const attempt = [opened, closed, wait(10_000)]
  const { trace } = await run(page, [token('one'), follow, ...Array(7).fill(attempt).flat()])
  const opens = trace.filter(({ effect }) => effect.do === 'open').map(({ at }) => at)
  // Each attempt fails 10 s after the last one began to wait.
  expect(opens.map((at, index) => at - Math.max(0, index - 1) * 10_000)).toEqual([
    0, 500, 1000, 2000, 4000, 8000, 10_000, 10_000,
  ])

  const welcomed = await run(page, [
    ...connected,
    closed,
    wait(500),
    opened,
    got('welcome'),
    closed,
  ])
  expect(welcomed.state.attempt).toBe(2)
  const steady = await run(page, [...connected, got('pong'), wait(9_000), got('pong'), closed])
  expect(steady.state.attempt).toBe(1)
  const shown = await run(page, [token('one'), follow, opened, closed, wait(500), opened,
    got('welcome'), got('seat_snapshot'), closed]) // prettier-ignore
  expect(shown.state.attempt).toBe(1)
  const restart = await run(page, [...playing, got('closing.server_restart')])
  expect(restart.state.due.connect).toBe(2400)
})

test('tries at once when asked, but not before the server allows it (WS-CONN-1)', async ({
  page,
}) => {
  const now = { type: 'connect_now' }
  const lost = await run(page, [...playing, closed, wait(100), now])
  expect(lost.state.link.at).toBe('connecting')
  const restart = await run(page, [...playing, got('closing.server_restart'), wait(100), now])
  expect(restart.state.link.at).toBe('waiting')
  expect(restart.state.due.connect).toBe(restart.state.link.notBefore)
  expect((await run(page, [...playing, now])).state.link.at).toBe('open')
})

test('asks for a pong after silence, and connects again without one (WS-CONN-2)', async ({
  page,
}) => {
  const quiet = await run(page, [...playing, wait(15_000)])
  expect(quiet.sent.at(-1)).toEqual({ at: 15_000, type: 'ping' })
  const dead = await run(page, [...playing, wait(20_000)])
  expect(dead.state.link.at).toBe('waiting')
  const alive = await run(page, [...playing, wait(16_000), got('pong'), wait(14_000)])
  expect(alive.state.link.at).toBe('open')
  const back = await run(page, [...playing, wait(3_000), { type: 'wake' }])
  expect(back.sent.at(-1)).toEqual({ at: 3_000, type: 'ping' })

  const unanswered = await run(page, [...connected, wait(10_000)])
  expect(unanswered.state.link.at).toBe('waiting')
  const move10 = await run(page, [...playing, move, wait(10_000)])
  expect(move10.state.link.at).toBe('waiting')
})

test('applies the next update, ignores old ones and fills a gap once (WS-SEQ-1)', async ({
  page,
}) => {
  const next = await run(page, [...playing, update(42), update(42), update(41)])
  expect(next.state.game.seq).toBe(42)
  expect(next.state.game.log.map(({ seq }: { seq: number }) => seq)).toEqual([40, 41, 42])
  expect(next.sent).toHaveLength(1)

  const gap = [...playing, update(43), update(44), update(42)]
  const waiting = await run(page, gap)
  expect(waiting.state.game.seq).toBe(41)
  expect(times(waiting.sent, 'watch')).toHaveLength(2)
  const filled = await run(page, [...gap, got('seat_snapshot', { seq: 44 }), update(45)])
  expect(filled.state.game.seq).toBe(45)
})

test('takes what a game_status says of its own time (WS-SEQ-2)', async ({ page }) => {
  const same = await run(page, [...playing, got('game_status.grace', { seq: 41 })])
  expect(same.state.game.players[0].control.type).toBe('grace')
  expect(same.state.game.clocks.seats[0].type).toBe('paused')
  const late = await run(page, [...playing, got('game_status.grace', { seq: 40 })])
  expect(late.state.game.players[0].control.type).toBe('grace')
  expect(late.state.game.clocks.seats[0].type).toBe('running')
  const early = await run(page, [...playing, got('game_status.grace', { seq: 42 })])
  expect(early.state.game.players[0].control.type).toBe('player')
  expect(times(early.sent, 'watch')).toHaveLength(2)
})

test('ignores news about anything but the last target (WS-WATCH-1)', async ({ page }) => {
  const other = '00000000-0000-4000-8000-000000000999'
  const { state } = await run(page, [...playing, got('seat_update', { seq: 42, game_id: other })])
  expect(state.game.seq).toBe(41)
  const left = await run(page, [...playing, { type: 'follow', target: null }, update(42)])
  expect(left.sent.at(-1)).toEqual({ at: 0, type: 'watch', target: null })
  expect(left.state.game).toBeNull()
})

test('a failed watch is sent again, or final (WS-WATCH-5)', async ({ page }) => {
  for (const code of ['rate_limited', 'server_error']) {
    const failed = got('error.not_found', { code, about: 'watch' })
    const { sent } = await run(page, [...connected, failed, wait(5_000)])
    expect(times(sent, 'watch')).toEqual([0, 1000])
  }
  const gone = [...connected, got('error.not_found', { about: 'watch' }), wait(5_000)]
  const { state, sent } = await run(page, gone)
  expect(state.following).toEqual({ status: 'not_found' })
  expect(times(sent, 'watch')).toEqual([0])
  const again = await run(page, [...gone, { type: 'try_again' }])
  expect(times(again.sent, 'watch')).toEqual([0, 5_000])
})

test('a move ends when it is accepted and on screen, in either order (WS-MOVE-3)', async ({
  page,
}) => {
  const sent = await run(page, [...playing, move, { ...move, client_move_id: GAME }])
  expect(times(sent.sent, 'move')).toHaveLength(1)
  expect(sent.sent.at(-1)).toMatchObject({ expected_seq: 41, client_move_id: MOVE })
  expect((await run(page, [...playing, move, accepted(42)])).state.pending.accepted).toBe(42)
  expect((await run(page, [...playing, move, update(42)])).state.pending.accepted).toBeNull()
  for (const answers of [
    [accepted(42), update(42)],
    [update(42), accepted(42)],
  ]) {
    expect((await run(page, [...playing, move, ...answers])).state.pending).toBeNull()
  }
  const other = got('move_rejected.rules', { client_move_id: GAME })
  expect((await run(page, [...playing, move, other])).state.pending).not.toBeNull()
})

test('the same move goes again on the next connection (WS-CONN-1, WS-MOVE-4)', async ({ page }) => {
  const back = [closed, wait(600), opened, got('welcome')]
  const { sent } = await run(page, [...playing, move, ...back])
  const [first, second] = sent.filter(({ type }) => type === 'move')
  expect(second).toEqual({ ...first, at: 600 })
  expect(sent.map(({ type }) => type)).toEqual(['watch', 'move', 'watch', 'move'])
})

test('a final rejection drops the move, a reason nobody knows too (WS-MOVE-5, WS-VER-3)', async ({
  page,
}) => {
  for (const name of ['out_of_date', 'bot_playing', 'id_reused', 'not_a_player', 'rules']) {
    const { state } = await run(page, [...playing, move, rejected(name), wait(9_000)])
    expect(state.pending).toBeNull()
    expect(state.failure.why).toEqual(rejected(name).message.rejection)
  }
  const unknown = { ...rejected('rules').message, rejection: { type: 'server', reason: 'new' } }
  const { state } = await run(page, [...playing, move, { type: 'message', message: unknown }])
  expect(state.pending).toBeNull()
  const unread = got('error.invalid_message', { about: 'move' })
  expect((await run(page, [...playing, move, unread])).state.failure.why.type).toBe('request')
})

test('a move that is not judged goes again after 1, 2 and 4 s, then never (WS-MOVE-8)', async ({
  page,
}) => {
  const no = rejected('server_error')
  const { state, sent } = await run(page, [...playing, move, no, wait(1000), no, wait(2000),
    no, wait(4000), no, wait(9000)]) // prettier-ignore
  expect(times(sent, 'move')).toEqual([0, 1000, 3000, 7000])
  expect(times(sent, 'watch')).toEqual([0, 7000])
  expect(state.failure.why).toEqual({ type: 'gave_up' })

  // A reconnection does not reset the count.
  const back = [closed, wait(600), opened, got('welcome'), got('seat_snapshot')]
  const count = await run(page, [...playing, move, no, wait(1000), no, ...back])
  expect(count.state.pending.failures).toBe(2)
  expect(times(count.sent, 'move')).toEqual([0, 1000])
})

test('does what closing says, also for a reason nobody knows (WS-CLOSE-1, WS-CLOSE-2)', async ({
  page,
}) => {
  const replaced = await run(page, [...playing, move, got('closing.replaced'), wait(60_000)])
  expect(replaced.state.link).toEqual({ at: 'stopped', reason: 'replaced' })
  expect(replaced.state.pending).toBeNull()
  expect(replaced.state.game.seq).toBe(41)
  expect(replaced.did.filter(effect => effect === 'open')).toHaveLength(1)
  const here = await run(page, [...playing, got('closing.replaced'), { type: 'try_again' }])
  expect(here.did.filter(effect => effect === 'open')).toHaveLength(2)

  // A close with no word: again, but not when the message was too big.
  const lost = await run(page, [...playing, move, { ...closed, code: 1006 }])
  expect(lost.state.link.at).toBe('waiting')
  expect(lost.state.pending).not.toBeNull()
  const big = await run(page, [...playing, move, { ...closed, code: 1009 }, wait(60_000)])
  expect(big.state.link).toEqual({ at: 'stopped', reason: 'message_too_large' })
  expect(big.state.pending).toBeNull()

  const strange = await run(page, [...playing, got('closing.replaced', { reason: 'new' })])
  expect(strange.state.link.at).toBe('stopped')
  const limited = await run(page, [...playing, got('closing.rate_limited')])
  expect(limited.state.due.connect).toBe(30_000)
  const slow = await run(page, [...playing, got('closing.too_slow')])
  expect(slow.state.link.at).toBe('waiting')
})

test('a page that is too old asks for a reload and shows the button (WS-VER-2)', async ({
  page,
}) => {
  const old = [token('one'), follow, opened, got('closing.outdated_client')]
  const first = await run(page, [...old, wait(60_000)])
  expect(first.trace.at(-1)?.effect).toEqual({ do: 'reload', asked: false })
  expect(first.state.link.at).toBe('outdated')
  const pressed = await run(page, [...old, { type: 'try_again' }])
  expect(pressed.trace.at(-1)?.effect).toEqual({ do: 'reload', asked: true })

  const restart = [opened, got('closing.server_restart'), wait(12_000)]
  const four = await run(page, [token('one'), follow, ...Array(4).fill(restart).flat()])
  expect(four.did).not.toContain('reload')
  const five = await run(page, [token('one'), follow, ...Array(5).fill(restart).flat()])
  expect(five.did).toContain('reload')
})

test('a session that ended uses the stored one, or shows the login (WS-AUTH-4)', async ({
  page,
}) => {
  const ended = [...playing, got('closing.session_ended')]
  const waits = await run(page, ended)
  expect(waits.did.at(-1)).toBe('await_sign_in')
  const settled = { type: 'sign_in_settled' }
  const gone = await run(page, [...ended, settled])
  expect(gone.trace.at(-1)?.effect).toEqual({ do: 'forget_token', token: 'one' })

  const guest = [...ended, token('two'), settled, opened, got('welcome'), got('seat_snapshot')]
  const stays = await run(page, guest)
  expect(stays.state.link).toMatchObject({ at: 'open', token: 'two' })
  expect(stays.state.game.seq).toBe(41)
  const later = await run(page, [...ended, settled, token(null), token('two')])
  expect(later.state.link).toEqual({ at: 'connecting', token: 'two' })
})

test('forgets the hand when the person signs out or changes', async ({ page }) => {
  expect((await run(page, [...playing, token(null)])).state.game).toBeNull()
  const someoneElse = got('welcome', { user_id: GAME })
  const { state } = await run(page, [...playing, move, token('two'), opened, someoneElse])
  expect(state.game).toBeNull()
  expect(state.pending).toBeNull()
})

test('keeps the newest version of a room (WS-ROOM-2)', async ({ page }) => {
  const room = example('room.waiting').room
  const watching = [token('one'), { type: 'follow', target: { type: 'room', room_id: room.room_id } },
    opened, got('welcome')] // prettier-ignore
  const version = (value: number) => got('room.waiting', { room: { ...room, version: value } })
  const { state } = await run(page, [...watching, version(5), version(4)])
  expect(state.room.version).toBe(5)
  const http = { type: 'room_answer', room: { ...room, version: 6 } }
  expect((await run(page, [...watching, version(5), http])).state.room.version).toBe(6)
  // The same version with another `connected`: from the socket it is news, from HTTP it is late.
  const [first, ...seats] = room.seats
  const away = { ...first, occupant: { ...first.occupant, connected: false } }
  const same = { ...room, version: 5, seats: [away, ...seats] }
  const isConnected = async (...script: object[]) =>
    (await run(page, [...watching, version(5), ...script])).state.room.seats[0].occupant.connected
  expect(await isConnected()).toBe(true)
  expect(await isConnected(got('room.waiting', { room: same }))).toBe(false)
  expect(await isConnected({ type: 'room_answer', room: same })).toBe(true)
  const ended = await run(page, [...watching, version(5),
    got('room_ended.removed', { room_id: room.room_id })]) // prettier-ignore
  expect(ended.state.following).toEqual({ status: 'room_ended', reason: 'removed' })
})

test('only a tab that shows the queue opens the game (WS-QUEUE-1)', async ({ page }) => {
  const matched = got('queue.matched')
  const elsewhere = await run(page, [...playing, matched])
  expect(elsewhere.state.queue.status).toEqual({ type: 'idle' })
  expect(elsewhere.state.user.game_id).toBe(matched.message.status.game_id)
  const shown = { type: 'show_queue', shown: true }
  const here = await run(page, [token('one'), shown, opened, got('welcome'), matched])
  expect(here.state.queue.status).toEqual(matched.message.status)
})

test('the end can come again with a rematch, and a stopped game too (WS-END-1)', async ({
  page,
}) => {
  const { state } = await run(page, [...playing, got('game_over'), got('game_over.rematch')])
  expect(state.game.outcome).toEqual(example('game_over.rematch').outcome)
  const stopped = await run(page, [...playing, got('game_over.stopped')])
  expect(stopped.state.game.outcome.ending).toBe('stopped')
  expect(stopped.state.game.view.public.phase.type).toBe('main')
})

test('who left for good is not followed again (WS-WATCH-2)', async ({ page }) => {
  const status = got('game_status.idle_and_left', { seq: 41 })
  status.message.players[0].control = { type: 'bot', reason: 'left' }
  const back = [closed, wait(600), opened, got('welcome')]
  const { state, sent } = await run(page, [...playing, status, ...back])
  expect(state.following).toEqual({ status: 'left' })
  expect(times(sent, 'watch')).toEqual([0])
})

test('takes the seat back only when the person asks (WS-AWAY-3)', async ({ page }) => {
  const bot = [...playing, got('game_status.bot_took_over', { seq: 41 })]
  const back = [closed, wait(600), opened, got('welcome'), got('seat_snapshot')]
  expect(times((await run(page, [...bot, ...back])).sent, 'resume_play')).toEqual([])
  const { sent } = await run(page, [...bot, { type: 'resume_play' }])
  expect(sent.at(-1)).toEqual({ at: 0, type: 'resume_play', game_id: GAME })
})

test('ignores a message it does not know (WS-VER-3)', async ({ page }) => {
  const news = { type: 'message', message: { type: 'weather', game_id: GAME, sun: true } }
  expect((await run(page, [...playing, news])).state.game.seq).toBe(41)
})
