/**
 * People with a browser each play one game on the real server, only by what a page shows and lets them
 * press. After every move each page is compared with its own player's view, and at the end with the
 * stored game (stored.ts).
 *
 *   const game = await WholeGame.open({ browser, site, plan })   // from signing in to the first roll
 *   await game.play()                                            // to the end, or `until` something
 *   await game.finish()                                          // the stored game, and what differs
 *   expect(game.faults).toEqual([])
 */
import { appendFileSync, mkdirSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { t } from '../../../src/i18n/es'
import { expect, gamePage, type Browser, type Page } from '../../fixtures'
import type { Move, PublicView } from '../../../src/types/play'
import { Advisor } from './advisor'
import { playOf, type ExpansionPlay } from './expansion'
import { perform, tidy } from './hands'
import { gather, PATIENCE, type Meeting, type Person } from './people'
import { compareScreen } from './screen'
import type { Site } from './site'
import { compareStored, countMoves, readStored } from './stored'
import { askEngine, newMemory, nextMove } from './strategy'

/** The log and all the players are behind a button: they are opened every so many turns. */
const READ_LOG_EVERY = 12
/** After as many faults of one kind, the rest are only counted. */
const ENOUGH = 3
/** Longer than any grace, clock or pause of a bot: then the game is stuck. */
const STUCK = 150_000

export interface PlayOptions {
  /** Looked at before every move. Without it, to the end of the game. */
  until?: (view: PublicView) => boolean
  /** Something may happen between two moves. */
  beforeMove?: (game: WholeGame) => Promise<void>
}

interface OpenOptions {
  browser: Browser
  site: Site
  plan: Meeting
  /** A folder for the pictures and the log. Without it there are no files. */
  folder?: string
}

const sorted = (value: object) => JSON.stringify(Object.entries(value).sort())
const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })

export class WholeGame {
  readonly faults: string[] = []
  /** Bad things that happened on purpose, by name. */
  readonly troubles: Record<string, number> = {}
  moves = 0
  private readonly memory = newMemory(true)
  private readonly seen = new Map<string, number>()
  private readonly pictures = new Set<string>()
  private readonly logsRead = new Set<number>()
  private readonly started = Date.now()
  readonly expansion: ExpansionPlay | null
  /** Decides where the players have no plan of their own: see strategy.ts. */
  private readonly advisor: Advisor | null

  private constructor(
    /** Only the people, not the bots. */
    readonly people: Person[],
    readonly id: string,
    readonly site: Site,
    readonly plan: Meeting,
    private readonly folder?: string
  ) {
    this.expansion = playOf(plan.expansion)
    this.advisor = this.expansion || plan.players > 4 ? new Advisor() : null
  }

  static async open({ browser, site, plan, folder }: OpenOptions): Promise<WholeGame> {
    if (folder) mkdirSync(folder, { recursive: true })
    const people = await gather(browser, site, plan)
    await Promise.all(
      people.map(async person => {
        await expect(gamePage(person.page).board).toBeVisible({ timeout: PATIENCE })
        await expect.poll(() => person.watcher.view !== null).toBe(true)
        person.seat = person.watcher.now.seat
      })
    )
    const id = new URL(people[0].page.url()).pathname.split('/')[2]
    const game = new WholeGame(people, id, site, plan, folder)
    const names = game.namesOf(people[0])
    for (const person of people) {
      person.names = names
      person.look = what => game.picture(what, person)
      game.note(`seat ${person.seat} is ${person.name}${person.isGuest ? ', a guest' : ''}`)
    }
    people.sort((a, b) => a.seat - b.seat)
    await game.check()
    return game
  }

  /** By seat. Two bots are told apart by their colour. */
  private namesOf({ watcher }: Person): string[] {
    const { bot, withColour, colour } = t.status.player
    const names = watcher.players.map(one => (one.type === 'bot' ? bot : one.player.display_name))
    return names.map((name, seat) =>
      names.filter(other => other === name).length > 1
        ? withColour(name, colour[watcher.now.public.players[seat].colour])
        : name
    )
  }

  // ------------------------------------------------------------------------- the game

  get here() {
    return this.people.filter(({ isAway }) => !isAway)
  }
  /** The newest of the pages that somebody sits at. */
  get newest(): Person {
    return this.here.reduce((top, one) => (one.watcher.seq > top.watcher.seq ? one : top))
  }
  get table(): PublicView {
    return this.newest.watcher.now.public
  }
  get isOver() {
    return this.table.phase.type === 'finished'
  }

  private views() {
    const { players } = this.table
    return players.map(({ seat }) => {
      const person = this.here.find(one => one.seat === seat)
      const who = person?.watcher.players.find(one => one.seat === seat)
      const isMine = who?.type === 'person' && who.control.type !== 'bot'
      return person && isMine ? person.watcher.now : null
    })
  }

  /** Who does something now, and what. */
  private next() {
    const views = this.views()
    if (!this.advisor) return nextMove(views, this.memory)
    return askEngine(views, this.memory, this.advisor, this.expansion)
  }

  async play({ until = () => false, beforeMove }: PlayOptions = {}): Promise<void> {
    let failures = 0
    let idleSince = Date.now()
    while (!this.isOver && !until(this.table)) {
      await beforeMove?.(this)
      if (this.isOver) break
      const { seq } = this.newest.watcher
      const next = await this.next()
      if (!next) {
        // A bot, a clock or somebody who is away decides now.
        if (Date.now() - idleSince > STUCK)
          throw new Error(`stuck in ${JSON.stringify(this.table.phase)}`)
        await expect
          .poll(() => this.newest.watcher.seq > seq, { timeout: 1000, intervals: [50] })
          .toBe(true)
          .catch(() => {})
        if (this.newest.watcher.seq === seq) continue
      } else {
        const mover = this.people.find(({ seat }) => seat === next.seat)!
        const isDone = await this.make(mover, next.move)
        failures = isDone ? 0 : failures + 1
        if (failures === 4) throw new Error(`stuck: ${this.faults.slice(-3).join('\n')}`)
        const kind = isDone && this.expansion?.kindOf(next.move)
        if (kind) this.memory.made.add(kind)
        if (next.move.type === 'offer_trade' && this.plan.bots > 0) await this.waitForBots()
      }
      idleSince = Date.now()
      await this.check()
    }
    if (this.isOver) await this.checkEnd()
  }

  /** Bots think for a second before they answer an offer. Nobody has to wait for them (O-TRADE-8). */
  private async waitForBots() {
    const { seq } = this.newest.watcher
    await expect
      .poll(() => this.newest.watcher.seq >= seq + this.plan.bots, { timeout: 3000 })
      .toBe(true)
      .catch(() => {})
  }

  /** Makes one move by hand and waits until it counts. False if it did not. */
  private async make(mover: Person, move: Move): Promise<boolean> {
    const { watcher, seat } = mover
    const { seq } = watcher
    const sent = watcher.sent.length
    this.note(`${seq + 1}  seat ${seat}  ${JSON.stringify(move)}`)
    const mine = () => watcher.sent[sent]
    const { reloads } = mover
    const isLeft = () => mover.reloads > reloads && !mover.isAway
    try {
      if (this.advisor && this.expansion) mover.legal = await this.advisor.legal(watcher.now)
      await perform(mover, watcher.now, move)
      await expect
        .poll(() => (!!mine() && watcher.seq > seq) || watcher.rejected.length > 0 || isLeft(), {
          timeout: PATIENCE,
        })
        .toBe(true)
      if (isLeft() && watcher.seq === seq) {
        // The move may have reached the server before the page was loaded again, or not.
        await expect
          .poll(() => watcher.seq > seq, { timeout: 3000 })
          .toBe(true)
          .catch(() => this.note('  the move was lost with the page'))
        return true
      }
      const rejected = watcher.rejected.splice(0)
      if (rejected.length > 0) throw new Error(`rejected: ${rejected.join()}`)
    } catch (error) {
      watcher.rejected.splice(0)
      await tidy(mover).catch(() => {})
      // Somebody else, a bot or a clock was faster: the player looks at the table and decides again.
      if (this.newest.watcher.seq > seq || mover.isAway) {
        this.note(`  too late: ${(error as Error).message.split('\n')[0]}`)
        return true
      }
      await this.fault(mover, `cannot ${move.type}`, (error as Error).message)
      return false
    }
    this.moves++
    const made = watcher.sent.slice(sent)
    if (made.length !== 1 || sorted(made[0].move) !== sorted(move))
      await this.fault(mover, 'sent another move', JSON.stringify(made))
    // What the game opens by itself stays: the discard, and the results.
    const { type } = watcher.now.public.phase
    if (!['discard', 'finished', 'expansion'].includes(type)) await tidy(mover)
    return true
  }

  // ------------------------------------------------------------------------- the checks

  /** Waits until every page shows the latest move, and says what is wrong with a page. */
  async check(): Promise<void> {
    const latest = this.newest.watcher.seq
    await Promise.all(
      this.here.map(async person => {
        await expect
          .poll(() => person.watcher.seq >= latest || person.isAway, { timeout: PATIENCE })
          .toBe(true)
          .catch(() => this.fault(person, 'behind', `at ${person.watcher.seq} of ${latest}`))
      })
    )
    await Promise.all(this.here.map(person => this.checkScreen(person)))
    await this.pictureNew()
    const { phase } = this.table
    const turn = 'turn' in phase ? phase.turn.number : 0
    const isCalm = phase.type === 'roll' || phase.type === 'main'
    if (isCalm && turn > 0 && turn % READ_LOG_EVERY === 0 && !this.logsRead.has(turn)) {
      this.logsRead.add(turn)
      if (this.plan.turnSeconds === null && this.plan.by === 'code') await this.readLogs()
    }
  }

  async checkScreen(person: Person) {
    const { page, names, isFlat } = person
    let wrong: string[] = []
    const isKnown = () => wrong.every(one => (this.seen.get(kindOf(one)) ?? 0) >= ENOUGH)
    const end = Date.now() + PATIENCE
    do wrong = await compareScreen(page, person.watcher, names, isFlat, this.expansion)
    while (wrong.length > 0 && Date.now() < end && !isKnown() && !person.isAway)
    if (person.isAway) return
    for (const what of [...wrong, ...person.watcher.takeFaults()]) await this.fault(person, what)
  }

  /** The whole log on every page, and on the small ones the large plates of all the players. */
  async readLogs() {
    const { screen } = t.game
    for (const person of this.here) {
      const { page, touch, wide } = person
      const press = (name: string, role: 'button' | 'tab' = 'button') => {
        const target = page.getByRole(role, { name, exact: true })
        return touch ? target.tap() : target.click()
      }
      const scroll = page.locator(`section[aria-label="${screen.log}"]`)
      const log = page.locator(`[role=region][aria-label="${t.status.log.title}"]`)
      if (wide) await page.locator('button[aria-controls][aria-expanded="false"]').first().click()
      else await press(screen.tableTalk)
      await expect(log).toBeVisible()
      await this.checkScreen(person)
      await this.picture('log', person)
      if (wide) {
        await scroll.getByRole('button', { name: t.common.close, exact: true }).click()
        await expect(log).toBeHidden()
      } else {
        await press(screen.players, 'tab')
        await this.checkScreen(person)
        await this.picture('players', person)
        await tidy(person)
      }
    }
  }

  /** The results on every page, and after them the board with the last move. */
  private async checkEnd() {
    const { phase } = this.table
    if (phase.type !== 'finished') return
    const { over } = t.game.screen
    for (const person of this.here) {
      const { page, seat, names, touch } = person
      const { winner, results } = phase
      const title = winner === seat ? over.youWon : over.won(names[winner])
      const sheet = page.getByRole('dialog', { name: title })
      try {
        await expect(sheet).toBeVisible({ timeout: PATIENCE })
        await expect(sheet.getByRole('listitem')).toHaveCount(results.length)
        const rows = await sheet.getByRole('listitem').evaluateAll(all =>
          all.map(row => ({
            text: row.querySelector('p')?.textContent,
            points: Number(row.querySelector('[role=img][aria-label*="punto"]')?.textContent),
          }))
        )
        const right = [...results]
          .sort((a, b) => b.points - a.points)
          .map(one => ({
            text: one.seat === seat ? over.you(names[one.seat]) : names[one.seat],
            points: one.points,
          }))
        expect(rows).toEqual(right)
        const { result } = this.expansion?.screen ?? {}
        for (const { seat: other } of result ? results : [])
          await expect(
            sheet.getByRole('listitem').filter({ hasText: names[other] }).first()
          ).toContainText(result!(this.table, other))
        await expect.poll(() => person.watcher.isOver).toBe(true)
        await this.picture('results', person)
        const board = button(page, over.board)
        await (touch ? board.tap() : board.click())
        await expect(sheet).toBeHidden()
      } catch (error) {
        await this.fault(person, 'results', (error as Error).message)
      }
    }
    await this.check()
    await this.readLogs()
    for (const person of this.here) await this.picture('the-end', person)
  }

  /** Reads the stored game, compares every page with it, and says what happened. */
  async finish() {
    const stored = await readStored(this.site, this.id)
    for (const fault of compareStored(stored, this.people, this.expansion))
      this.report(`stored: ${fault}`, fault)
    const { phase } = stored.steps.at(-1)!.views[0].public
    const { end } = stored
    const summary = {
      plan: this.plan,
      people: this.people.map(({ seat, name, isGuest, isFlat }) => ({
        seat,
        name,
        isGuest,
        view: isFlat ? 'flat' : '3D, low',
      })),
      turns: 'turn' in phase ? phase.turn.number : 0,
      moves: end.last,
      minutes: end.minutes ?? (Date.now() - this.started) / 60_000,
      winner: end.winner,
      points: end.seats.map(({ points }) => points),
      ...countMoves(stored, this.expansion),
      /** Kinds of move of the expansion that no person made. */
      missing: (this.plan.expansion
        ? (this.expansion?.kinds(this.plan.expansion) ?? [])
        : []
      ).filter(kind => !this.memory.made.has(kind)),
      troubles: this.troubles,
      faults: this.faults,
    }
    if (this.folder)
      writeFileSync(join(this.folder, 'summary.json'), JSON.stringify(summary, null, 2))
    return summary
  }

  async close() {
    this.advisor?.close()
    await Promise.all(
      this.people.map(async ({ context, line }) => {
        await context.close()
        await line.close()
      })
    )
  }

  // ------------------------------------------------------------------------- what is kept

  note(line: string) {
    if (!this.folder) return
    const seconds = ((Date.now() - this.started) / 1000).toFixed(1).padStart(7)
    appendFileSync(join(this.folder, 'log.txt'), `${seconds}  ${line}\n`)
  }

  private report(line: string, what: string): boolean {
    const kind = kindOf(what)
    const times = (this.seen.get(kind) ?? 0) + 1
    this.seen.set(kind, times)
    if (times > ENOUGH) return false
    this.faults.push(line)
    this.note(`FAULT  ${line}`)
    return true
  }

  /** Keeps what is wrong with a page, with a picture. */
  async fault({ page, seat, screen, watcher }: Person, what: string, more = '') {
    const line = `move ${watcher.seq}, seat ${seat} on the ${screen}: ${what} ${more}`.trim()
    if (!this.report(line, `${screen} ${what}`) || !this.folder) return
    const path = join(this.folder, `fault-${this.faults.length}-${screen}.png`)
    await page.screenshot({ path }).catch(() => {})
  }

  /** One picture of each kind of moment on each screen. */
  async picture(what: string, { page, screen, isFlat }: Person) {
    const name = `${what}-${screen}.png`
    // The 3D table needs seconds for one here: only the end and the middle of the game.
    if (!this.folder || this.pictures.has(name) || (!isFlat && !/end|turn/.test(what))) return
    this.pictures.add(name)
    await page
      .screenshot({ path: join(this.folder, name), animations: 'disabled' })
      .catch(() => this.pictures.delete(name))
  }

  private async pictureNew() {
    const { phase } = this.table
    if (!('turn' in phase) || phase.turn.number % 20 !== 0) return
    for (const person of this.here) await this.picture(`turn-${phase.turn.number}`, person)
  }
}

/** The same fault at another moment, or about other cards, is the same kind. */
const kindOf = (what: string) => what.split(/: |, line/)[0].replace(/\d+/g, 'n')
