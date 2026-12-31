import type { ReactNode } from 'react'
import { layoutOf, type Point } from '@/features/board/geometry'
import { boardStyle, Sprite, UNIT } from '@/features/board/Sprite'
import { BOARD_ART, pictureUrl, type Density, type SpriteName } from '@/lib/art'
import type { Hex, PublicView, VoyagesGame } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { leavingRaider, leavingShip } from './pieces'
import { SignOnHex } from './SignOnHex'

const ART = BOARD_ART.voyages
type Spot = readonly [x: number, y: number, scale: number]

/** Draws something at a spot of a hex, at the size of that spot. */
function At({
  centre,
  spot: [x, y, scale],
  piece,
  className,
  children,
}: {
  centre: Point
  spot: Spot
  piece?: string
  className?: string
  children: ReactNode
}) {
  return (
    <div
      data-piece={piece}
      className={cn('absolute size-0 origin-top-left', className)}
      style={{ ...boardStyle({ x: centre.x + x, y: centre.y + y }), scale }}
    >
      {children}
    </div>
  )
}

/** Everything that stands on a sea hex: ships in the order of the seats, and raiders. */
export function onSea({ players, raiders }: VoyagesGame, hex: Hex) {
  const ships = players.flatMap((player, seat) =>
    player.ships.flatMap((ship, number) => (ship.hex === hex ? [{ seat, number, ship }] : []))
  )
  return { ships, raider: raiders.indexOf(hex) }
}

/** Where each ship of a hex goes, by how many share it. */
export function shipSpots(count: number, withRaider: boolean): readonly Spot[] {
  const places = withRaider ? ART.shipsUnderRaider : ART.ships
  return places[String(count) as keyof typeof places] ?? []
}

/** Hexes that nobody has seen, the sites, and the crews at a den. The places come with the art. */
export function Ground({ view, density }: { view: PublicView; density: Density }) {
  const { board, players } = view
  const { hexCentres } = layoutOf(board)
  return (
    <>
      {board.hexes.map((content, hex) => {
        const centre = hexCentres[hex]
        switch (content.type) {
          case 'uncharted':
            // By its number, so that the picture says nothing of what lies there.
            return <Sprite key={hex} name={UNCHARTED[hex % 3]} {...centre} density={density} />
          case 'den': {
            const crews = content.crews.flatMap((count, seat) => Array<number>(count).fill(seat))
            const spots = ART.crews[String(content.strength) as keyof typeof ART.crews]
            return (
              <div key={hex}>
                <Sprite name="voyages/den" {...centre} density={density} />
                <At centre={centre} spot={ART.denToken}>
                  <Sprite name={`tokens/shield-${content.number}`} x={0} y={0} density={density} />
                </At>
                {spots.map((spot, place) => {
                  const seat = crews[place]
                  return (
                    <At key={place} centre={centre} spot={spot}>
                      {seat === undefined ? (
                        // A place that still waits for a crew.
                        <svg className="absolute overflow-visible" width="1" height="1">
                          <circle
                            cy={-0.09 * UNIT}
                            r={0.06 * UNIT}
                            className="fill-ink/40 stroke-vellum"
                            strokeWidth={0.012 * UNIT}
                            strokeDasharray={`${0.03 * UNIT}`}
                          />
                        </svg>
                      ) : (
                        <Sprite
                          name={`voyages/crew-${players[seat].colour}`}
                          x={0}
                          y={0}
                          density={density}
                        />
                      )}
                    </At>
                  )
                })}
              </div>
            )
          }
          case 'village':
            return (
              <div key={hex}>
                <Sprite name={`voyages/village-${content.people}`} {...centre} density={density} />
                <SignOnHex centre={centre}>
                  <img
                    src={pictureUrl(`resources/${content.wants}`)}
                    alt=""
                    className="size-full"
                  />
                </SignOnHex>
              </div>
            )
          case 'grove':
            return (
              <div key={hex}>
                <Sprite name="voyages/grove" {...centre} density={density} />
                <SignOnHex centre={centre}>
                  <svg viewBox="0 0 10 10" className="size-full">
                    <text
                      x="5"
                      y="8"
                      textAnchor="middle"
                      className="fill-ink font-display"
                      fontSize="9"
                    >
                      {content.blooms}
                    </text>
                  </svg>
                </SignOnHex>
              </div>
            )
          case 'infirmary':
            return <Sprite key={hex} name="voyages/infirmary" {...centre} density={density} />
          default:
            return null
        }
      })}
    </>
  )
}

/** Ships and raiders. What leaves its place turns pale while the player chooses where it goes. */
export function Layer({
  view,
  density,
  placing,
}: {
  view: PublicView
  density: Density
  placing: string | null
}) {
  if (view.expansion?.type !== 'voyages') return null
  const { game } = view.expansion
  const { board, players } = view
  const { hexCentres } = layoutOf(board)
  const active = 'turn' in view.phase ? view.phase.turn.active : null
  const [ship, raiderAway] = [leavingShip(placing), leavingRaider(placing)]
  return (
    <>
      {board.hexes.map((content, hex) => {
        if (content.type !== 'sea') return null
        const { ships, raider } = onSea(game, hex)
        if (ships.length === 0 && raider < 0) return null
        const spots = shipSpots(ships.length, raider >= 0)
        const centre = hexCentres[hex]
        return (
          <div key={hex}>
            {raider >= 0 && (
              <At
                centre={centre}
                spot={ships.length > 0 ? ART.raiderAmongShips : ART.raider}
                piece={`raider-${raider}`}
                className={cn(raider === raiderAway && 'opacity-50')}
              >
                <Sprite name="voyages/raider" x={0} y={0} density={density} />
              </At>
            )}
            {ships.map(({ seat, number }, place) => (
              <At
                key={seat}
                centre={centre}
                spot={spots[place]}
                piece={`ship-${seat}-${number}`}
                className={cn(seat === active && number === ship && 'opacity-50')}
              >
                <Sprite
                  name={`voyages/voyager-${players[seat].colour}`}
                  x={0}
                  y={0}
                  density={density}
                />
              </At>
            ))}
          </div>
        )
      })}
    </>
  )
}

const UNCHARTED: SpriteName[] = [
  'voyages/uncharted-a',
  'voyages/uncharted-b',
  'voyages/uncharted-c',
]
