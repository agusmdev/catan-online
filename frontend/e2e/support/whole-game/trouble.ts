/**
 * What goes wrong for people in the middle of a game, on purpose. `Lines` is about one of them at a
 * time: reloads, second tabs, lost, dead and slow lines, messages that come twice and presses that do.
 * `Restarts` is about the server, and so about everybody. The others go on playing meanwhile, and
 * game.ts compares every page as soon as its person is back.
 */
import { t } from '../../../src/i18n/es'
import { expect, gamePage } from '../../fixtures'
import type { ViewPhase } from '../../../src/types/play'
import type { WholeGame } from './game'
import type { MoveFault } from './line'
import { openPage, PATIENCE, type Person } from './people'
import { Random } from './random'
import type { Restart } from './site'

const SECOND = 1000
/** WS-AWAY-1: so long may a person be away at once, and in the whole game, before a bot plays. */
const GRACE = 60 * SECOND
const GRACE_IN_ALL = 180 * SECOND
/** WS-CONN-2: so late the server may notice that a silent line is lost. */
const NOTICED = 20 * SECOND
/** How far the times of this program and of the server may be apart. */
const ABOUT = 8 * SECOND
/** The same for a clock, which came with the time of the server. */
const NEAR = 2.5 * SECOND

const pause = (ms: number) => new Promise<void>(done => setTimeout(done, ms))

type Kind =
  | 'reload'
  | 'reload right after a press'
  | 'second tab'
  | 'line cut for 5 to 20 s'
  | 'line cut for 20 to 50 s'
  | 'line cut for 75 to 90 s'
  | 'dead line for 25 s'
  | 'slow line'
  | 'every message twice'
  | 'double presses'
  | 'line lost with the move on it'
  | 'answer lost after the move counted'

/** Each of them once, then again from the start, in another order for each seed. */
const KINDS: Kind[] = [
  'reload',
  'double presses',
  'line cut for 5 to 20 s',
  'reload right after a press',
  'answer lost after the move counted',
  'second tab',
  'line lost with the move on it',
  'slow line',
  'line cut for 20 to 50 s',
  'every message twice',
  'dead line for 25 s',
  'line cut for 75 to 90 s',
]

export class Lines {
  /** What goes on now. The game may not end before it is over. */
  private running: Promise<void> | null = null
  private failure: unknown = null
  private next = 0
  private movesUntil = 3
  private readonly random: Random
  private readonly order: Kind[]
  /** The grace that each person has used, by the least and by the most that it can be. */
  private readonly used = new Map<Person, [number, number]>()

  constructor(seed: number) {
    this.random = new Random('lines', seed)
    this.order = [...KINDS].sort(() => this.random.next() - 0.5)
  }

  /** For `beforeMove`: now and then something begins. It goes on beside the game. */
  beforeMove = async (game: WholeGame) => {
    if (this.failure) throw this.failure
    if (this.running || this.movesUntil-- > 0) return
    const kind = this.order[this.next++ % this.order.length]
    this.movesUntil = this.random.between(2, 5)
    this.running = this.happen(game, kind)
      .catch((error: unknown) => {
        this.failure = error
      })
      .finally(() => {
        this.running = null
      })
    // These three happen to the next move, or change the page under the hand of the player.
    if (kind === 'reload' || kind === 'second tab') await this.running
  }

  async end() {
    await this.running
    if (this.failure) throw this.failure
  }

  /** One of them now, to this person. It ends when their page is right again. */
  start = (game: WholeGame, kind: Kind, person: Person) => this.happen(game, kind, person)

  private async happen(game: WholeGame, kind: Kind, person = this.random.pick(game.people)) {
    game.note(`TROUBLE  ${kind}, for ${person.name}`)
    game.troubles[kind] = (game.troubles[kind] ?? 0) + 1
    const { line, watcher } = person
    const span = (from: number, to: number) => this.random.between(from * SECOND, to * SECOND)
    switch (kind) {
      case 'reload':
        return this.reload(game, person)
      case 'second tab':
        return this.secondTab(game, person)
      case 'line cut for 5 to 20 s':
        return this.away(game, person, span(5, 20))
      case 'line cut for 20 to 50 s':
        return this.away(game, person, span(20, 50))
      case 'line cut for 75 to 90 s':
        return this.away(game, person, span(75, 90))
      case 'dead line for 25 s':
        return this.away(game, person, 25 * SECOND, true)
      case 'slow line':
        line.latency = [300, 1000]
        await this.moves(game, 8)
        line.latency = [0, 0]
        return
      case 'every message twice': {
        const { snapshots } = watcher
        person.isTroubled = true
        line.repeats = true
        // From the first word of a connection on.
        line.cut()
        await expect.poll(() => watcher.snapshots, { timeout: PATIENCE }).toBeGreaterThan(snapshots)
        await this.moves(game, 8)
        line.repeats = false
        person.isTroubled = false
        return
      }
      case 'double presses':
        person.doubles = true
        await this.moves(game, 12)
        person.doubles = false
        return
      case 'reload right after a press': {
        const sent = watcher.sent.length
        await expect
          .poll(() => watcher.sent.length > sent, { timeout: 120 * SECOND, intervals: [5] })
          .toBe(true)
        return this.reload(game, person)
      }
      case 'line lost with the move on it':
        return this.faultyMove(game, person, 'lost')
      case 'answer lost after the move counted':
        return this.faultyMove(game, person, 'unanswered')
    }
  }

  private async moves(game: WholeGame, count: number) {
    const { seq } = game.newest.watcher
    await expect
      .poll(() => game.isOver || game.newest.watcher.seq >= seq + count, { timeout: 0 })
      .toBe(true)
  }

  private async reload(game: WholeGame, person: Person) {
    const { page, watcher } = person
    const { snapshots } = watcher
    await this.gone(person, async () => {
      watcher.leave()
      person.reloads++
      await page.reload()
      await expect(gamePage(page).board).toBeVisible({ timeout: PATIENCE })
      await expect.poll(() => watcher.snapshots, { timeout: PATIENCE }).toBeGreaterThan(snapshots)
    })
    this.stillPlays(game, person)
  }

  /** Nobody plays for this person, and nobody looks at the page, while this goes on. */
  private async gone(person: Person, what: () => Promise<void>) {
    person.isAway = person.isTroubled = true
    try {
      await what()
    } finally {
      person.isAway = person.isTroubled = false
    }
  }

  private stillPlays(game: WholeGame, person: Person) {
    const me = person.watcher.players.find(({ seat }) => seat === person.seat)
    if (me?.type !== 'person' || me.control.type !== 'player')
      game.faults.push(`${person.name} lost the seat: ${JSON.stringify(me)}`)
  }

  /** The game opens in a second tab, and one of the two goes on (WS-TAB-1). */
  private async secondTab(game: WholeGame, person: Person) {
    const { page: first, watcher: old } = person
    const { replaced } = t.connection
    await this.gone(person, async () => {
      old.leave()
      const second = await openPage(person, game.site)
      const { watcher } = person
      await second.goto(`/partida/${game.id}`)
      await expect(gamePage(second).board).toBeVisible({ timeout: PATIENCE })
      await expect.poll(() => watcher.snapshots, { timeout: PATIENCE }).toBeGreaterThan(0)
      await expect(first.getByText(replaced.title)).toBeVisible()
      if (this.random.chance(0.5)) return first.close()
      const { snapshots } = old
      await first.getByRole('button', { name: replaced.action }).click()
      await expect(second.getByText(replaced.title)).toBeVisible()
      await expect.poll(() => old.snapshots, { timeout: PATIENCE }).toBeGreaterThan(snapshots)
      await second.close()
      person.page = first
      person.watcher = old
    })
    this.stillPlays(game, person)
  }

  /** The line is lost, or silent, for a time. The clock of the server decides whether a bot plays. */
  private async away(game: WholeGame, person: Person, ms: number, isSilent = false) {
    const { line, page, watcher } = person
    const { snapshots } = watcher
    const [least, most] = this.used.get(person) ?? [0, 0]
    const start = Date.now()
    let isBot = false
    await this.gone(person, async () => {
      if (isSilent) line.stall()
      else line.down()
      const note = page.getByText(t.connection.note.reconnecting).first()
      if (ms > 22 * SECOND || !isSilent) await expect(note).toBeVisible({ timeout: 24 * SECOND })
      await pause(start + ms - Date.now())
      if (isSilent) line.cut()
      line.up()
      await expect
        .poll(() => watcher.snapshots, { timeout: 40 * SECOND })
        .toBeGreaterThan(snapshots)
      await expect(note).toBeHidden({ timeout: PATIENCE })
    })
    const gone = Date.now() - start
    // Once a bot plays, no more grace is used.
    const noticed = Math.max(0, ms - (isSilent ? NOTICED : 0))
    this.used.set(person, [least + Math.min(GRACE, noticed), most + Math.min(GRACE, gone)])
    const me = watcher.players.find(({ seat }) => seat === person.seat)
    isBot = me?.type === 'person' && me.control.type === 'bot'
    game.note(`${person.name} is back after ${gone} ms${isBot ? ', and a bot plays' : ''}`)
    if (game.isOver) return
    if (isBot && gone < Math.min(GRACE, GRACE_IN_ALL - most) - ABOUT)
      game.faults.push(`a bot took the seat of ${person.name} after ${gone} ms`)
    if (!isBot && noticed > Math.min(GRACE, GRACE_IN_ALL - least) + ABOUT)
      game.faults.push(`${person.name} was away for ${gone} ms, and no bot played`)
    if (!isBot) return
    // WS-AWAY-3: only the person takes the seat back.
    await game.checkScreen(person)
    const button = page.getByRole('button', { name: t.status.turn.resume })
    await (person.touch ? button.tap() : button.click())
    await expect(button).toBeHidden()
    game.note(`${person.name} plays again`)
  }

  /** The next move of this person meets a line that fails at that very moment (WS-MOVE-4). */
  private async faultyMove(game: WholeGame, person: Person, fault: MoveFault) {
    const { line } = person
    const caught = line.onNextMove(fault)
    let isCaught = false
    void caught.then(() => {
      isCaught = true
      person.isTroubled = true
    })
    await expect.poll(() => isCaught || game.isOver, { timeout: 0, intervals: [50] }).toBe(true)
    if (!isCaught) return line.forgetFault()
    await pause(this.random.between(500, 4000))
    if (fault === 'unanswered') line.cut()
    line.up()
    // The move counts once: `make` waits for it, and stored.ts looks for a second one.
    await this.moves(game, 1)
    person.isTroubled = false
  }
}

type Moment = ViewPhase['type'] | 'open offer'

/** The server ends in a phase of each kind, and each of the three ways comes twice. */
const PLAN_OF_RESTARTS: { at: Moment[]; how: Restart; away: number }[] = [
  { at: ['setup_road', 'setup_settlement', 'roll'], how: 'kill', away: 3 * SECOND },
  { at: ['open offer'], how: 'stop', away: 5 * SECOND },
  { at: ['move_robber', 'discard'], how: 'kill', away: 20 * SECOND },
  { at: ['main'], how: 'replace', away: 0 },
  { at: ['open offer'], how: 'kill', away: 8 * SECOND },
  { at: ['roll'], how: 'stop', away: 25 * SECOND },
  { at: ['steal', 'road_building', 'discard', 'move_robber'], how: 'replace', away: 0 },
]

export class Restarts {
  private next = 0
  private notBefore = 0

  beforeMove = async (game: WholeGame) => {
    const plan = PLAN_OF_RESTARTS[this.next]
    const { phase } = game.table
    const { seq } = game.newest.watcher
    if (!plan || seq < this.notBefore) return
    const isOffer = phase.type === 'main' && phase.trade.offer !== null
    if (!plan.at.includes(isOffer ? 'open offer' : phase.type)) return
    this.next++
    this.notBefore = seq + 15
    const name = `${plan.how} in ${isOffer ? 'main with an open offer' : phase.type}`
    game.note(`TROUBLE  ${name}`)
    game.troubles[name] = (game.troubles[name] ?? 0) + 1
    await this.restart(game, plan.how, plan.away, name)
  }

  async restart(game: WholeGame, how: Restart, away: number, name: string) {
    await game.check()
    const before = game.people.map(({ watcher }) => ({
      view: JSON.stringify(watcher.now),
      seq: watcher.seq,
      snapshots: watcher.snapshots,
      clocks: clocksOf(watcher),
    }))
    for (const person of game.people) person.isTroubled = true
    const start = Date.now()
    const signs = await game.site.restart(how, away)
    const up = Date.now()
    const took = up - start
    // WS-CLOCK-4: no time counts between the last sign of life and the new servers. Each server gives
    // its own every 5 s, and whoever is back first has their time from that of their old server. While
    // others take over, the clocks go on until the old server of the person ends.
    const [least, most] = signs === null ? [-took, 0] : [start - signs[1], start - signs[0]]
    game.note(
      `the servers are up after ${took} ms, and gave the last signs ${most} and ${least} ms before the end`
    )
    await Promise.all(
      game.people.map(async ({ watcher, page }, index) => {
        await expect
          .poll(() => watcher.snapshots, { timeout: 60 * SECOND })
          .toBeGreaterThan(before[index].snapshots)
        await expect(page.getByText(t.connection.note.reconnecting)).toHaveCount(0)
        await expect(page.getByText(t.connection.note.restarting)).toHaveCount(0)
      })
    )
    for (const person of game.people) person.isTroubled = false
    game.people.forEach((person, index) => {
      const { watcher, name: who } = person
      const was = before[index]
      // A bot or a clock may have moved since. The cards of that are judged in stored.ts.
      if (watcher.seq === was.seq && JSON.stringify(watcher.now) !== was.view)
        game.faults.push(`${name}: ${who} has another table`)
      if (watcher.seq < was.seq) game.faults.push(`${name}: the game went back for ${who}`)
      if (watcher.seq > was.seq && game.plan.bots === 0)
        game.faults.push(`${name}: the game went on by itself for ${who}`)
      for (const player of watcher.players)
        if (player.type === 'person' && player.control.type === 'bot')
          game.faults.push(`${name}: a bot has seat ${player.seat}`)
      if (watcher.seq !== was.seq) return
      const now = clocksOf(watcher)
      for (const [seat, left] of was.clocks) {
        const more = (now.get(seat) ?? -Infinity) - left
        // Since the person is back their clock runs, and that may have been at once.
        const ran = Date.now() - up
        game.note(`${name}: the clock of seat ${seat} had ${left} ms, and has ${more} ms more`)
        if (more < least - ran - NEAR || more > most + NEAR)
          game.faults.push(
            `${name}: ${who} sees ${more} ms more for seat ${seat}, not ${least - ran} to ${most}`
          )
      }
    })
    await game.check()
  }
}

/** The time that each seat has left now, by the clocks as they came. */
function clocksOf({ clocks }: Person['watcher']): Map<number, number> {
  if (!clocks) return new Map()
  const { message, at } = clocks
  return new Map(
    message.seats.map(one => [
      one.seat,
      Math.round(
        one.type === 'paused'
          ? one.remaining_ms
          : one.deadline - message.server_time - (performance.now() - at)
      ),
    ])
  )
}
