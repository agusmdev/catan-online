import type { LiveGame } from '@/lib/socket/hooks'
import { positions } from '@/features/board/dev/positions'
import { liveAt } from './-tratos'
import { sampleFor, type Extra, type PhaseId, type Role } from './-paneles/cases'

/** The important moments of a game for /dev/mesa3d, from the samples of the other pages. */
export const MOMENTS = [
  'empieza',
  'espera',
  'apurado',
  'colocar',
  'tirar',
  'turno',
  'construir',
  'avanzada',
  'trato',
  'oferta',
  'descartar',
  'ladron',
  'robar',
  'cartas',
  'gratis',
  'ausente',
  'llena',
  'mirar',
  'fin',
] as const
export type Moment = (typeof MOMENTS)[number]

function sample(phase: PhaseId, role: Role, extra: Extra, arrivedAt: number): LiveGame {
  const { view, players, clocks, moves, reactions } = sampleFor(phase, role, extra)
  return {
    connection: 'online',
    following: { status: 'live' },
    pending: null,
    failure: null,
    reactions: Object.entries(reactions).flatMap(([seat, reaction]) =>
      reaction ? [{ id: Number(seat), seat: Number(seat), reaction, at: arrivedAt }] : []
    ),
    game: {
      game_id: '00000000-0000-4000-8000-000000000200',
      seq: moves.length,
      ranked: false,
      view,
      clocks,
      arrivedAt,
      players,
      log: moves,
      outcome: null,
      delay_ms: role === 'spectator' ? 120_000 : 0,
    },
  }
}

/** The game begins: everybody rolls for who starts, and I have this long. */
function beginning(at: number, left: number): LiveGame {
  const live = sample('first_player', 'active', 'normal', at)
  const { game } = live
  if (!game || game.view.type !== 'seat') return live
  const { server_time } = game.clocks
  const clock = { type: 'running', seat: game.view.seat, total_ms: 30_000 } as const
  const clocks = { server_time, seats: [{ ...clock, deadline: server_time + left }] }
  return { ...live, game: { ...game, seq: 0, log: [], clocks } }
}

/** Turn 89 of a real game, with nearly every piece on the board. */
function crowded(at: number): LiveGame {
  const live = sample('main', 'active', 'normal', at)
  return { ...live, game: live.game && { ...live.game, view: positions.crowded, log: [] } }
}

/** I wait, and the one whose turn it is lost the connection. */
function away(at: number): LiveGame {
  const live = liveAt('accepted', 1, at)
  const { players, clocks } = sampleFor('main', 'other', 'grace')
  return { ...live, game: live.game && { ...live.game, players, clocks } }
}

export function liveOf(moment: Moment, at: number): LiveGame {
  switch (moment) {
    case 'empieza':
      return beginning(at, 600_000)
    case 'espera':
      return sample('first_player', 'other', 'normal', at)
    case 'apurado':
      return beginning(at, 12_000)
    case 'colocar':
      return sample('setup_settlement', 'active', 'normal', at)
    case 'tirar':
      return sample('roll', 'active', 'normal', at)
    case 'turno':
    case 'construir':
      return liveAt('nothing', 0, at)
    case 'avanzada':
      return crowded(at)
    case 'trato':
      return liveAt('mine', 2, at)
    case 'oferta':
      return liveAt('asked', 2, at)
    case 'descartar':
      return liveAt('discard', 0, at)
    case 'ladron':
      return liveAt('seven', 0, at)
    case 'robar':
      return liveAt('steal', 0, at)
    case 'cartas':
      return sample('roll', 'active', 'all-cards', at)
    case 'gratis':
      return sample('road_building', 'active', 'normal', at)
    case 'ausente':
      return away(at)
    case 'llena':
      return sample('main', 'active', 'full-table', at)
    case 'mirar':
      return sample('main', 'spectator', 'normal', at)
    case 'fin':
      return sample('finished', 'active', 'normal', at)
  }
}
