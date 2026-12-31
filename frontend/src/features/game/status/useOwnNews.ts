import { partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import type { GameEvent, PublicView, Seat } from '@/lib/engine/contract'
import type { LoggedMove } from '@/lib/socket/machine'
import { useRecent } from '../trade/useRecent'
import { eventActor, eventSentence } from './event-sentence'
import { whoIs } from './names'

interface Input {
  log: LoggedMove[]
  names: string[]
  me: Seat | null
  view: PublicView
}

/** What the expansion of the game wants this reader to see of one move. */
function expansionNews(events: GameEvent[], { names, me, view }: Input): string | null {
  const own = events.flatMap(event => (event.type === 'expansion' ? event.event : []))
  if (me === null || own.length === 0) return null
  return partsOf(own[0]).newsOf?.(own, me, seat => whoIs(names, me, seat), view) ?? null
}

/** The last card I bought, or the last thing the clock did for me. */
function lastOwnNews(input: Input): { seq: number; text: string } | null {
  const { log, names, me, view } = input
  if (me === null) return null
  const say = (event: GameEvent) => eventSentence(event, { names, me, board: view.board, view })
  let last: { seq: number; text: string } | null = null
  let active: Seat | null = null
  for (const { seq, origin, events } of log) {
    const isEnd = events.some(({ type }) => type === 'turn_started')
    const mine = events.find(event => eventActor(event) === me)
    const bought = events.find(({ type }) => type === 'development_bought_seen')
    const news = bought ? say(bought) : expansionNews(events, input)
    if (news) last = { seq, text: news }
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
