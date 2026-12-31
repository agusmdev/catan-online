import { GameIcon } from '@/components/GameIcon'
import { RESOURCE_FILL } from '@/components/ResourceChip'
import { t } from '@/i18n/es'
import { GOOD_VALUES, RESOURCE_VALUES, type CardKind } from '@/lib/engine/contract'
import { countOf, totalOf } from '../hand/resources'
import { cn } from '@/lib/utils'
import type { CardsReceived, SeatStatistics } from '@/types/finished-game'
import type { EndPlayer } from './players'
import { SeatTable } from './SeatTable'

const SOURCES = [
  'starting',
  'produced',
  'year_of_plenty',
  'monopoly',
] as const satisfies (keyof CardsReceived)[]

const sum = (values: number[]) => values.reduce((total, value) => total + value, 0)
const received = ({ received: from }: SeatStatistics, kind: CardKind) =>
  sum(SOURCES.map(source => countOf(from[source], kind)))

interface CardTablesProps {
  seats: SeatStatistics[]
  players: EndPlayer[]
}

/** Which cards came in, and what for. */
export function ReceivedCards({ seats, players }: CardTablesProps) {
  const text = t.end.received
  // Goods only where a game had them.
  const kinds: CardKind[] = [
    ...RESOURCE_VALUES,
    ...GOOD_VALUES.filter(good => seats.some(seat => received(seat, good) > 0)),
  ]
  const most = Math.max(
    1,
    ...seats.flatMap(seat => kinds.map(resource => received(seat, resource)))
  )
  const hasWalls = seats.some(({ murallas }) => murallas)
  return (
    <div className="space-y-6">
      <SeatTable
        caption={text.title}
        head={text.resource}
        players={players}
        rows={[
          ...kinds.map(resource => ({
            key: resource,
            label: (
              <span className="flex items-center gap-2">
                <GameIcon name={resource} className="size-6" />
                {t.game.resource[resource]}
              </span>
            ),
            values: seats.map(seat => {
              const value = received(seat, resource)
              return (
                <>
                  {value}
                  <span aria-hidden className="mx-auto mt-0.5 flex h-[8px] w-10 justify-center">
                    {value > 0 && (
                      <span
                        className={cn(
                          'art rounded-xs border border-quill',
                          RESOURCE_FILL[resource]
                        )}
                        style={{ width: `${(value / most) * 100}%` }}
                      />
                    )}
                  </span>
                </>
              )
            }),
          })),
          {
            key: 'total',
            label: text.total,
            strong: true,
            values: seats.map(seat => sum(kinds.map(resource => received(seat, resource)))),
          },
        ]}
      />
      <SeatTable
        caption={text.source}
        head={text.source}
        players={players}
        rows={SOURCES.map(source => ({
          key: source,
          label: source === 'produced' && hasWalls ? text.producedWalls : text[source],
          values: seats.map(seat => totalOf(seat.received[source])),
        }))}
      />
    </div>
  )
}

/** What the robber, a 7 and the trades did. */
export function MovedCards({ seats, players }: CardTablesProps) {
  const text = t.end.moved
  const rows: [label: string, value: (seat: SeatStatistics) => number][] = [
    [text.stolen, seat => seat.stolen],
    [text.lost, seat => seat.lost_to_theft],
    [text.lostToMonopoly, seat => totalOf(seat.lost_to_monopoly)],
    [text.discarded, seat => totalOf(seat.discarded)],
    [text.playerTrades, seat => seat.player_trades.count],
    [text.supplyTrades, seat => seat.supply_trades.count],
    [text.given, seat => totalOf(seat.player_trades.given) + totalOf(seat.supply_trades.given)],
    [text.got, seat => totalOf(seat.player_trades.received) + totalOf(seat.supply_trades.received)],
  ]
  return (
    <SeatTable
      caption={text.title}
      head={text.what}
      players={players}
      rows={rows.map(([label, value]) => ({ key: label, label, values: seats.map(value) }))}
    />
  )
}

/** What each player had in the end of a game with Murallas. */
export function WallsTable({ seats, players }: CardTablesProps) {
  const text = t.end.walls
  return (
    <SeatTable
      caption={text.title}
      head={text.what}
      players={players}
      rows={(['laurels', 'landmarks', 'thriving', 'ruins'] as const).map(what => ({
        key: what,
        label: text[what],
        values: seats.map(({ murallas }) => murallas?.[what] ?? 0),
      }))}
    />
  )
}
