import { useState } from 'react'
import { t } from '@/i18n/es'
import type { Seat, View } from '@/lib/engine/contract'
import type { GamePlayer, Reaction } from '@/lib/socket/messages'
import type { GameLayout } from '../screen/useLayout'
import type { ArrivedClocks } from '../status/clocks'
import { whoIs } from '../status/names'
import { pointsOf } from '../status/points'
import { PlayerDialog } from '../status/PlayerList'
import { answersOf, hasOpenTrades } from '../trade/OpenTrades'
import { OwnTag, Place } from './Place'
import { sidesOf } from './seats'

interface PlacesProps {
  view: View
  players: GamePlayer[]
  /** By seat, from `seatNames`. */
  names: string[]
  clocks: ArrivedClocks
  reactions: Partial<Record<Seat, Reaction>>
  stopped: boolean
  /** The places of a phone. */
  small: boolean
  layout: GameLayout
  /** Large text: what goes on takes a line of the seat itself. */
  large: boolean
  /** The game on the server, for blocks and reports. */
  gameId?: string
  hideRivals?: boolean
  /** My own tag makes room for the line of news on a phone. */
  hideOwn?: boolean
}

/** Everybody at their side of the table. The grid of table3d.css puts each one in its place. */
export function Places({
  view,
  players,
  names,
  clocks,
  reactions,
  stopped,
  small,
  layout,
  large,
  gameId,
  hideRivals = false,
  hideOwn = false,
}: PlacesProps) {
  const [open, setOpen] = useState<Seat | null>(null)
  const me = view.type === 'seat' ? view.seat : null
  const opened = players.find(({ seat }) => seat === open)
  const answers = hasOpenTrades(view) ? answersOf(view) : []

  const seats = sidesOf(view.public.players, me).flatMap(({ seat, side }) => {
    const player = players.find(other => other.seat === seat)
    if (!player || (seat === me ? hideOwn : hideRivals)) return []
    return [{ seat, side, player, who: whoIs(names, me, seat) }]
  })
  const hidden =
    view.type === 'seat' ? Math.max(0, view.own.points - pointsOf(view.public, view.seat)) : 0
  const isWide = layout === 'wide'
  // On a small screen my own seat is only a tag, and the others are the list.
  const listed = isWide ? seats : seats.filter(({ seat }) => seat !== me)
  const tag = isWide ? undefined : seats.find(({ seat }) => seat === me)

  // Only who watches sees somebody on the near side. There, and in the rows of a phone, the line has a
  // place of its own in the plate.
  const hangs = (side: string) => {
    if (large || side === 'near' || (me === null && layout === 'column')) return undefined
    return layout === 'column' ? 'below' : 'beside'
  }

  const list = (
    <ol aria-label={t.status.player.list} className="contents">
      {listed.map(({ seat, side, player, who }) => (
        <li
          key={seat}
          data-place={side}
          data-tab={(small && hangs(side) === 'below') || undefined}
          data-covers={side === 'near' ? undefined : layout === 'side' ? 'left' : 'top'}
          style={{ '--place': side } as React.CSSProperties}
          className="t3-seat"
        >
          <Place
            {...{ view, player, who, clocks, stopped, small }}
            brief={!isWide}
            roomy={small && me === null}
            // Only who watches sees somebody on the near side. There, and in the rows of a phone, the
            // line has a place of its own in the plate.
            hangs={hangs(side)}
            hiddenPoints={seat === me ? hidden : 0}
            answer={answers.find(other => other.seat === seat)?.answer}
            reaction={reactions[seat]}
            onOpen={() => setOpen(seat)}
          />
        </li>
      ))}
    </ol>
  )

  return (
    <>
      {isWide || listed.length === 0 ? (
        listed.length > 0 && list
      ) : (
        <section
          aria-label={me === null ? t.game.screen.players : t.game.screen.rivals}
          className="contents"
        >
          {list}
        </section>
      )}
      {tag && (
        <div
          data-place="near"
          style={{ '--place': 'near' } as React.CSSProperties}
          className="t3-seat"
        >
          <OwnTag
            view={view}
            who={{ ...tag.who, seat: tag.seat }}
            hiddenPoints={hidden}
            onOpen={() => setOpen(tag.seat)}
          />
        </div>
      )}
      <PlayerDialog {...{ view, names, gameId }} player={opened} onClose={() => setOpen(null)} />
    </>
  )
}
