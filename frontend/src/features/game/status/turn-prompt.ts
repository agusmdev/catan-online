import type { LegalMoves, Move, PublicView, Seat } from '@/lib/engine/contract'
import { mayMixFree, partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import { isPartnerPart } from './partner'

export interface TurnPrompt {
  text: string
  /** The game waits for the reader. */
  mine: boolean
}

interface PromptInput {
  view: PublicView
  /** By seat, from `seatNames`. */
  names: string[]
  /** The seat of the reader, or null for a spectator. */
  me: Seat | null
  /** The reader's moves: they decide whether a card or an answer is mentioned. */
  legal: LegalMoves | null
}

const CARD_MOVES: Move['type'][] = [
  'play_knight',
  'play_road_building',
  'play_year_of_plenty',
  'play_monopoly',
]

/** What the reader must do now, or whom the game waits for. */
export function turnPrompt({ view, names, me, legal }: PromptInput): TurnPrompt {
  const { mine, theirs } = t.status.turn
  const { phase, must_act: mustAct } = view
  const can = (types: Move['type'][]) =>
    legal?.moves.some(({ type }) => types.includes(type)) ?? false
  const isMine = me !== null && mustAct.includes(me)
  const waitingFor = mustAct.map(seat => names[seat])
  const prompt = (own: string, other: string): TurnPrompt => ({
    text: isMine ? own : other,
    mine: isMine,
  })

  if (phase.type === 'setup_settlement' || phase.type === 'setup_road') {
    const own = view.expansion && partsOf(view.expansion).setupPrompt?.(phase, names)
    if (own) return prompt(own.own, own.other)
  }
  switch (phase.type) {
    case 'first_player':
      return prompt(mine.first_player, theirs.first_player(waitingFor))
    case 'setup_settlement':
      return prompt(
        mine.setup_settlement(phase.round),
        theirs.setup_settlement(names[phase.active], phase.round)
      )
    case 'setup_road':
      return prompt(mine.setup_road, theirs.setup_road(names[phase.active]))
    case 'finished':
      return {
        text: phase.winner === me ? mine.finished : theirs.finished(names[phase.winner]),
        mine: false,
      }
  }

  const active = names[phase.turn.active]
  switch (phase.type) {
    case 'roll':
      return prompt(can(CARD_MOVES) ? mine.rollOrPlay : mine.roll, theirs.roll(active))
    case 'discard': {
      const owed = phase.owed.find(({ seat }) => seat === me)
      return prompt(mine.discard(owed?.count ?? 0), theirs.discard(waitingFor))
    }
    case 'move_robber':
      return prompt(mine.move_robber, theirs.move_robber(active))
    case 'steal':
      return prompt(mine.steal(phase.targets.map(seat => names[seat])), theirs.steal(active))
    case 'road_building':
      return mayMixFree(view)
        ? prompt(mine.free_pieces[phase.remaining], theirs.free_pieces(active))
        : prompt(mine.road_building[phase.remaining], theirs.road_building(active))
    case 'expansion': {
      const { own, other } = partsOf(phase.phase).prompt(phase.phase, { view, names, me })
      return prompt(own, other)
    }
    case 'main': {
      const { offer } = phase.trade
      const hasAnswered = offer?.type === 'offer' && offer.answers.some(({ seat }) => seat === me)
      const hasProposed = phase.trade.proposals.some(({ seat }) => seat === me)
      if (!isMine && !hasAnswered && !hasProposed) {
        if (can(['accept_trade'])) return { text: theirs.offer(active), mine: false }
        if (offer?.type === 'request' && legal?.limit?.type === 'propose_trade')
          return { text: theirs.request(active), mine: false }
      }
      if (isPartnerPart(view)) return prompt(mine.partner, theirs.partner(active))
      return prompt(mine.main, theirs.main(active))
    }
  }
}
