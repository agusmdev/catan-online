/**
 * Moments of a game of Murallas for /dev/murallas. The views and their legal moves in `examples.json`
 * follow contracts/murallas.md: they were made before the engine plays the expansion.
 */
import { t } from '@/i18n/es'
import type {
  GameEvent,
  LegalMoves,
  MurallasEvent,
  PublicView,
  SeatView,
  View,
} from '@/lib/engine/contract'
import type { LiveGame } from '@/lib/socket/hooks'
import type { GamePlayer, SeatMoveEvents } from '@/lib/socket/messages'
import { murallasOf } from '../facts'
import json from './examples.json'
import type { Moment } from './moments'

const examples = json as unknown as Record<Moment, { view: View; legal: LegalMoves | null }>

/** In place of the rules engine: the moves that the example brings for its own view. */
export const loadExamples = async () => ({
  legal(view: SeatView) {
    const example = Object.values(examples).find(one => one.view === view)
    return example?.legal
      ? { type: 'ok' as const, legal: example.legal }
      : { type: 'error' as const, error: { code: 'invalid_input' as const, rule: null } }
  },
})

const AVATARS = ['lion', 'ship', 'oak', 'wolf', 'fox', 'owl'] as const

const player = (seat: number) =>
  ({
    type: 'person',
    seat,
    player: {
      user_id: `00000000-0000-4000-8000-00000000000${seat + 1}`,
      display_name: t.dev.walls.people[seat],
      avatar: AVATARS[seat],
      is_guest: seat === 2,
    },
    connected: true,
    control: { type: 'player' },
  }) as GamePlayer

const told = (event: MurallasEvent): GameEvent => ({
  type: 'expansion',
  event: { type: 'murallas', event },
})

/** Every kind of event, together with those that come with it (contracts/engine.md). */
export function stepsFor(view: PublicView): GameEvent[][] {
  const all = murallasOf(view)
  const corner = view.buildings.findIndex(building => building?.piece === 'city')
  const seat = view.buildings[corner]?.seat ?? 0
  const hex = all?.banners[0]?.hex ?? 0
  const board = all?.board ?? { works: 'masons', fair: 'toll', watch: 'levy' }
  const turn = { type: 'turn_started', seat: 1, number: 12 } as const
  const opened = Object.values(board).map(card => told({ type: 'edict_opened', card }))
  const last = told({ type: 'raid_moved', origin: 5, day: 6 })
  const next = told({
    type: 'campaign_started',
    campaign: 4,
    target: corner < 0 ? null : corner,
  })
  const attack = { type: 'raid_attacked', seat, corner: Math.max(0, corner), strength: 4 } as const
  return [
    [told({ type: 'good_made', seat, corner: Math.max(0, corner), good: 'tile' })],
    [told({ type: 'quarter_opened', seat, corner: Math.max(0, corner), quarter: 'fair' })],
    [told({ type: 'landmark_built', seat, corner: Math.max(0, corner), quarter: 'works' })],
    [told({ type: 'wall_built', seat, corner: Math.max(0, corner) })],
    [told({ type: 'city_repaired', seat, corner: Math.max(0, corner) })],
    [told({ type: 'banner_recruited', seat: 1, hex, rank: 1 })],
    [told({ type: 'banner_marched', seat: 1, origin: hex, to: hex + 1 })],
    [
      told({
        type: 'edict_proclaimed',
        seat: 1,
        edict: { type: 'town_feast', cards: ['tile', 'steel'] },
      }),
      told({
        type: 'cards_taken',
        seat: 1,
        cards: { wood: 0, brick: 0, wool: 0, wheat: 0, ore: 0, tile: 1, steel: 1 },
      }),
      told({ type: 'edict_opened', card: 'market_day' }),
    ],
    [turn, told({ type: 'raid_moved', origin: 3, day: 4 })],
    [
      turn,
      last,
      told({ ...attack, defence: 5, held: true }),
      told({ type: 'laurel_won', seat: 0 }),
      told({ type: 'banner_rose', seat: 1, hex, rank: 2 }),
      ...opened,
      next,
    ],
    [
      turn,
      last,
      told({ ...attack, defence: 2, held: false }),
      told({ type: 'city_ruined', seat, corner: Math.max(0, corner) }),
      told({ type: 'banner_lost', seat: 1, hex }),
      ...opened,
      next,
    ],
    [turn, last, ...opened, told({ type: 'raid_ended', points_to_win: 12 })],
  ]
}

const SERVER_TIME = 1798394400000

export function liveOf(moment: Moment, arrivedAt: number): LiveGame {
  const { view } = examples[moment]
  const log = (moment === 'tranquila' ? [] : stepsFor(view.public)).map(
    (events, index): SeatMoveEvents => ({ seq: index + 1, origin: 'player', events })
  )
  return {
    connection: 'online',
    following: { status: 'live' },
    pending: null,
    failure: null,
    reactions: [],
    game: {
      game_id: '00000000-0000-4000-8000-000000000300',
      seq: log.length,
      ranked: false,
      view,
      clocks: {
        server_time: SERVER_TIME,
        seats: view.public.must_act.map(seat => ({
          type: 'running',
          seat,
          deadline: SERVER_TIME + 600_000,
          total_ms: 600_000,
        })),
      },
      arrivedAt,
      players: view.public.players.map(({ seat }) => player(seat)),
      log,
      outcome: null,
      delay_ms: view.type === 'spectator' ? 120_000 : 0,
    },
  }
}
