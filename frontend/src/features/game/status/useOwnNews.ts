import { partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import type { Board, GameEvent, Seat } from '@/lib/engine/contract'
import type { LoggedMove } from '@/lib/socket/machine'
import { useRecent } from '../trade/useRecent'
import { eventActor, eventSentence } from './event-sentence'

interface Input {
  log: LoggedMove[]
  names: string[]
  me: Seat | null
  board: Board
}

/** What an expansion wants this reader to see. */
const isExpansionNews = (event: GameEvent, me: Seat) =>
  (event.type === 'expansion' || event.type === 'expansion_secret') &&
  !!partsOf(event.event).isNews?.(event.event, me)

/** The last card I bought, or the last thing the clock did for me. */
function lastOwnNews({ log, names, me, board }: Input): { seq: number; text: string } | null {
  if (me === null) return null
  const say = (event: GameEvent) => eventSentence(event, { names, me, board })
  let last: { seq: number; text: string } | null = null
  let active: Seat | null = null
  for (const { seq, origin, events } of log) {
    const isEnd = events.some(({ type }) => type === 'turn_started')
    const mine = events.find(event => eventActor(event) === me)
    const bought = events
      .filter(event => event.type === 'development_bought_seen' || isExpansionNews(event, me))
      .at(-1)
    if (bought) last = { seq, text: say(bought) }
    else if (origin === 'timer' && isEnd && active === me)
      last = { seq, text: t.status.ownNews.turnOver }
    else if (origin === 'timer' && mine && mine.type !== 'turn_started')
      last = {
        seq,
        text:
          mine.type === 'cards_discarded'
            ? t.robber.discard.byTimer(mine.cards)
            : t.status.ownNews.byTimer(say(mine)),
      }
    for (const event of events) if (event.type === 'turn_started') active = event.seat
  }
  return last
}

/** What just happened to me and is easy to miss, for a few seconds. */
export const useOwnNews = (input: Input): string | null =>
  useRecent(lastOwnNews(input))?.text ?? null
