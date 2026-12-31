import { ArrowDownIcon, FlagIcon } from 'lucide-react'
import { Crest } from '@/components/Crest'
import { GameIcon } from '@/components/GameIcon'
import { Button } from '@/components/ui/button'
import { partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { GameEvent, PublicView, Seat } from '@/lib/engine/contract'
import type { GamePlayer, MoveOrigin, SeatMoveEvents } from '@/lib/socket/messages'
import { SheetIcon } from '../hand/art'
import { useFollowEnd } from '../useFollowEnd'
import { eventActor, eventSentence } from './event-sentence'

const DICE = <SheetIcon name="dice" />
const FLAG = <FlagIcon aria-hidden className="size-5" />
const CARDS = <SheetIcon name="hand" />
const ROBBER = <SheetIcon name="robber" />
const DEVELOPMENT = <GameIcon name="development" />
const TRADE = <SheetIcon name="trade" />
const CROWN = <SheetIcon name="host" />

/** By event of the base game. An expansion has its own signs. */
const ICON: Record<
  Exclude<GameEvent['type'], 'expansion' | 'expansion_secret'>,
  React.ReactNode
> = {
  first_player_rolled: DICE,
  first_player_tied: DICE,
  first_player_chosen: FLAG,
  turn_started: FLAG,
  dice_rolled: DICE,
  resources_produced: CARDS,
  starting_resources: CARDS,
  cards_discarded: CARDS,
  robber_moved: ROBBER,
  theft_empty: ROBBER,
  theft_hidden: ROBBER,
  theft_seen: ROBBER,
  road_built: <GameIcon name="road" />,
  settlement_built: <GameIcon name="settlement" />,
  city_built: <GameIcon name="city" />,
  development_bought_hidden: DEVELOPMENT,
  development_bought_seen: DEVELOPMENT,
  development_played: DEVELOPMENT,
  year_of_plenty_taken: CARDS,
  monopoly_taken: CARDS,
  supply_traded: TRADE,
  offer_made: TRADE,
  offer_cancelled: TRADE,
  offer_accepted: TRADE,
  offer_declined: TRADE,
  proposal_made: TRADE,
  proposal_withdrawn: TRADE,
  trade_completed: TRADE,
  award_changed: CROWN,
  game_finished: CROWN,
}

function EventSign({ event }: { event: GameEvent }) {
  if (event.type !== 'expansion' && event.type !== 'expansion_secret') return ICON[event.type]
  const { EventIcon } = partsOf(event.event)
  return <EventIcon event={event.event} />
}

interface EventLogProps {
  /** Oldest first, as the server sends them. A spectator's moves fit too. */
  moves: SeatMoveEvents[]
  view: PublicView
  /** By seat, from `seatNames`. */
  names: string[]
  players: GamePlayer[]
  /** The seat of the reader, or null for a spectator. */
  me: Seat | null
  className?: string
}

/** Who played instead of the person, for the first line of a move. */
export function noteOf(origin: MoveOrigin, event: GameEvent, players: GamePlayer[]): string | null {
  const text = t.status.log
  // The line of a new turn is about the next player, not about the one whose turn was ended.
  if (origin === 'player' || event.type === 'turn_started') return null
  if (origin === 'timer') return text.byTimer
  const actor = players.find(({ seat }) => seat === eventActor(event))
  return actor?.type === 'person' ? text.byBot : null
}

/**
 * What happened, oldest first. It follows the newest line, unless the reader
 * scrolled up. It says nothing aloud: announcements use `eventSentence`.
 * Size: fills its container, which must have a height.
 */
export function EventLog({ moves, view, names, players, me, className }: EventLogProps) {
  const text = t.status.log
  const { list, onScroll, isBehind, goToEnd } = useFollowEnd(moves.at(-1)?.seq)

  if (moves.length === 0) return <p className="text-muted-foreground">{text.empty}</p>

  return (
    <div className={cn('relative h-full min-h-0', className)}>
      <div
        ref={list}
        role="region"
        aria-label={text.title}
        // A region that scrolls must be reachable with the keyboard.
        // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
        tabIndex={0}
        onScroll={onScroll}
        className="focus-ring h-full overflow-y-auto overscroll-contain rounded-sm"
      >
        <ol className="space-y-1.5 text-sm">
          {moves.flatMap(({ seq, origin, events }, place) =>
            events.map((event, index) => {
              const actor = eventActor(event)
              const isTurn = event.type === 'turn_started'
              const note = index === 0 && noteOf(origin, event, players)
              return (
                <li
                  key={`${seq}-${index}`}
                  className={cn(
                    'flex items-start gap-2',
                    isTurn && 'mt-3 border-t border-line pt-3 font-bold first:mt-0 first:border-0'
                  )}
                >
                  <span className="text-muted-foreground">
                    <EventSign event={event} />
                  </span>
                  <span className="grid w-5 shrink-0 justify-items-center">
                    {actor !== null && (
                      <Crest colour={view.players[actor].colour} className="h-5" />
                    )}
                  </span>
                  <span className="min-w-0 wrap-anywhere">
                    {eventSentence(event, {
                      names,
                      me,
                      board: view.board,
                      view,
                      later: () => [
                        ...events.slice(index + 1),
                        ...moves.slice(place + 1).flatMap(move => move.events),
                      ],
                    })}
                    {note && <span className="text-muted-foreground"> ({note})</span>}
                  </span>
                </li>
              )
            })
          )}
        </ol>
      </div>
      {isBehind && (
        <Button
          variant="secondary"
          size="sm"
          onClick={goToEnd}
          className="absolute inset-x-0 bottom-2 mx-auto w-fit"
        >
          <ArrowDownIcon aria-hidden />
          {text.latest}
        </Button>
      )}
    </div>
  )
}
