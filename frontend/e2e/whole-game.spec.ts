/**
 * People with a browser each sign in, meet and play on the real server, which runs as in production:
 * two processes behind the supervisor. support/whole-game/game.ts plays and checks.
 *
 * CI plays the beginning of a game. Whole games take many minutes, so they are a command, for one game
 * at a time: `tools/whole-game`, which sets the variables below.
 */
import { join } from 'node:path'
import { expect, test } from './fixtures'
import { playOf, readChoice } from './support/whole-game/expansion'
import { WholeGame } from './support/whole-game/game'
import type { Meeting } from './support/whole-game/people'
import { Site } from './support/whole-game/site'
import { Lines, Restarts } from './support/whole-game/trouble'
import { Turns } from './support/whole-game/turns'

interface Plan extends Omit<Meeting, 'expansion' | 'players'> {
  /** As the command line has it: see readChoice. */
  expansion: string | null
  /** Null: as many as the expansion is for, or 4. */
  players: number | null
  trouble: 'lines' | 'restarts' | null
  seed: number
}
const PLAN = process.env.WHOLE_GAME && (JSON.parse(process.env.WHOLE_GAME) as Plan)
function meetingOf(plan: Plan): Meeting {
  const expansion = plan.expansion ? readChoice(plan.expansion) : null
  const seats = expansion && playOf(expansion)!.seats(expansion)
  return { ...plan, expansion, players: plan.players ?? seats?.[0] ?? 4 }
}
const FOLDER = process.env.WHOLE_GAME_FOLDER ?? ''

// The record of so many steps would fill the memory. The folder has the pictures and the log.
test.use({ trace: 'off' })

if (PLAN) {
  test('one whole game', async ({ browser }) => {
    test.setTimeout(0)
    const turns = new Turns()
    // With the clock of the queue nobody can wait in the middle of a game for a turn at the machine.
    const isHurried = PLAN.by === 'queue'
    await turns.wait(isHurried ? 25 * 60 : undefined)
    const lines = PLAN.trouble === 'lines' ? new Lines(PLAN.seed) : null
    const restarts = PLAN.trouble === 'restarts' ? new Restarts() : null
    const site = await Site.open(join(FOLDER, 'server.log'))
    try {
      const game = await WholeGame.open({ browser, site, plan: meetingOf(PLAN), folder: FOLDER })
      try {
        await game.play({
          beforeMove: async () => {
            // Of the phases with a clock, only this one gives the whole time of a turn (WS-CLOCK-3).
            const isPatient = PLAN.turnSeconds === null || game.table.phase.type === 'main'
            if (!isHurried && isPatient) await turns.wait()
            await lines?.beforeMove(game)
            await restarts?.beforeMove(game)
          },
        })
        await lines?.end()
      } finally {
        const {
          byHand,
          faults,
          winner,
          points,
          turns: count,
          minutes,
          missing,
        } = await game.finish()
        const said = { winner, points, turns: count, minutes, byHand, missing, faults }
        console.log(JSON.stringify(said, null, 1))
        await game.close()
      }
      expect(game.isOver).toBe(true)
      expect(game.faults).toEqual([])
    } finally {
      turns.end()
      await site.close()
    }
  })
} else {
  test('a game goes on through a lost line, a reload and a killed server', async ({ browser }) => {
    // It takes less than a minute, and four times as long on a machine that many share.
    test.setTimeout(300_000)
    const site = await Site.open(FOLDER && join(FOLDER, 'server.log'))
    try {
      // The beginner board has its first pieces already, and one of the three has a phone.
      const plan = { players: 3, board: 'fixed', bots: 0, by: 'code', turnSeconds: 600 } as const
      const game = await WholeGame.open({ browser, site, plan, folder: FOLDER })
      const [first, second, third] = game.people
      first.doubles = true
      const lines = new Lines(1)
      const begin = lines.start(game, 'line lost with the move on it', second)
      const turn = (number: number) => ({
        until: ({ phase }: typeof game.table) => 'turn' in phase && phase.turn.number > number,
      })
      await game.play(turn(1))
      await lines.start(game, 'reload', third)
      // Everybody rolled for the first turn, so the lost line had its move.
      await game.play(turn(2))
      await begin
      await new Restarts().restart(game, 'kill', 0, 'kill')
      await game.play(turn(3))
      const { byHand } = await game.finish()
      expect(game.faults).toEqual([])
      expect(byHand.roll_dice).toBeGreaterThanOrEqual(3)
      await game.close()
    } finally {
      await site.close()
    }
  })
}
