import { CheckIcon } from 'lucide-react'
import { Crest } from '@/components/Crest'
import { t } from '@/i18n/es'
import type { Hex, Seat, View } from '@/lib/engine/contract'
import type { LoggedMove } from '@/lib/socket/machine'
import type { GamePlayer } from '@/lib/socket/messages'
import { cn } from '@/lib/utils'
import { SheetIcon } from '../hand/art'
import { isResource } from '../hand/resources'
import { eventSentence } from '../status/event-sentence'
import { ResourceSign } from '../trade/ResourceTiles'
import { useRecent } from '../trade/useRecent'
import { discardedSince, lastTheft, lastTimedDiscard, neighboursOf } from './robber-state'

const text = t.robber

interface RobberStripProps {
  view: View
  /** By seat, from `seatNames`. */
  names: string[]
  players: GamePlayer[]
  log: LoggedMove[]
  /** The hexagon the reader pointed at, not yet confirmed. */
  aimed: Hex | null
}

const Line = ({ children, className }: { children: React.ReactNode; className?: string }) => (
  <span className={cn('line-clamp-2 min-w-0 flex-1 text-sm leading-tight', className)}>
    {children}
  </span>
)

/**
 * The seven in one low line, beside the turn bar, which has the clocks, that never covers the board: who still discards, where the robber may
 * steal, who was robbed. Null when there is nothing to say.
 */
export function useRobberStrip(props: RobberStripProps): React.ReactNode {
  const { view, names, players, log, aimed } = props
  const { phase, players: seats, board } = view.public
  const me = view.type === 'seat' ? view.seat : null
  const theft = useRecent(lastTheft(log))
  const timed = useRecent(lastTimedDiscard(log, me))
  const isBot = (seat: Seat) => {
    const player = players.find(other => other.seat === seat)
    return player?.type === 'person' && player.control.type === 'bot'
  }
  if (phase.type === 'discard') {
    const done = discardedSince(log).filter(seat => !phase.owed.some(owed => owed.seat === seat))
    return (
      <>
        <span className="shrink-0 text-sm font-bold">{text.wait.seven}</span>
        <ul className="flex min-w-0 flex-1 items-center gap-x-3 overflow-x-auto">
          {phase.owed.map(({ seat, count }) => (
            <li key={seat} className="flex shrink-0 items-center gap-1">
              <Crest colour={seats[seat].colour} className="h-6" />
              <span className="sr-only">
                {text.wait.owes(names[seat], count)}
                {isBot(seat) && text.wait.bot(names[seat])}
              </span>
              <span aria-hidden className="flex items-center gap-0.5 text-sm font-bold">
                <SheetIcon name="discard" className="size-4.5" />
                {count}
              </span>
              {isBot(seat) && <SheetIcon name="bot" className="size-4.5" />}
            </li>
          ))}
          {done.map(seat => (
            <li key={seat} className="flex shrink-0 items-center gap-0.5">
              <Crest colour={seats[seat].colour} className="h-6" />
              <CheckIcon aria-hidden strokeWidth={2.5} className="size-4.5 text-success" />
              <span className="sr-only">{text.wait.done(names[seat])}</span>
            </li>
          ))}
        </ul>
      </>
    )
  }

  if (phase.type === 'move_robber') {
    const { active } = phase.turn
    if (active !== me) {
      return (
        <>
          <Crest colour={seats[active].colour} className="h-6" />
          <Line>
            {text.wait.moves(names[active], phase.cause)}{' '}
            {isBot(active) && text.wait.bot(names[active])}
          </Line>
        </>
      )
    }
    if (aimed === null) return <Line>{text.move.ask(phase.cause)}</Line>
    const near = neighboursOf(view, aimed, active)
    if (near.length === 0) return <Line>{text.move.nobody}</Line>
    const isEmpty = near.length === 1 && seats[near[0]].resource_cards === 0
    const onlyOne = isEmpty ? text.move.nothing : text.move.willSteal
    return (
      <>
        <span className="shrink-0 text-sm">{near.length === 1 ? onlyOne : text.move.canSteal}</span>
        <ul className="flex min-w-0 flex-1 gap-x-3 overflow-x-auto">
          {near.map(seat => (
            <li key={seat} className="flex min-w-0 items-center gap-1 text-sm">
              <Crest colour={seats[seat].colour} className="h-6" />
              <span className="min-w-0 truncate font-bold">{names[seat]}</span>
              <span className="flex shrink-0 items-center gap-0.5">
                <SheetIcon name="hand" className="size-4" />
                <span aria-hidden>{seats[seat].resource_cards}</span>
                <span className="sr-only">{text.steal.cards(seats[seat].resource_cards)}</span>
              </span>
            </li>
          ))}
        </ul>
      </>
    )
  }

  if (phase.type === 'steal') {
    const { active } = phase.turn
    // The turn asks for it, and the buttons are there: a line here would only cover the island.
    if (active === me) return null
    const targets = phase.targets.map(seat => (seat === me ? text.wait.you : names[seat]))
    return (
      <>
        <Crest colour={seats[active].colour} className="h-6" />
        <Line>
          {text.wait.steals(names[active], targets)} {isBot(active) && text.wait.bot(names[active])}
        </Line>
      </>
    )
  }

  if (theft) {
    const event = theft.theft
    return (
      <>
        <SheetIcon name="robber" className="size-6" />
        {event.type === 'theft_seen' && isResource(event.resource) && (
          <ResourceSign resource={event.resource} />
        )}
        <Line className={cn((event.thief === me || event.victim === me) && 'font-bold')}>
          {eventSentence(event, { names, me, board })}
        </Line>
      </>
    )
  }
  return timed ? <Line>{text.discard.byTimer(timed.cards)}</Line> : null
}
