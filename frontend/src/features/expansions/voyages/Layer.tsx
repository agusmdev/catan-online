import type { ReactNode } from 'react'
import { layoutOf, type Point } from '@/features/board/geometry'
import { Blocked } from '@/features/board/layers'
import { boardStyle, Sprite, UNIT } from '@/features/board/Sprite'
import { BOARD_ART, pictureUrl, type Density, type SpriteName } from '@/lib/art'
import type { PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { RESOURCE_OF } from './terrain'
import { leavingRaider, leavingShip, onSea, sickbed } from './pieces'
import { SignOnHex } from './SignOnHex'

const ART = BOARD_ART.voyages
/** What a den gives lies beside its number, from where a village has its plaque. */
const DEN_SIGN = { x: 0.3, y: -0.39 }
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

/** Where each ship of a hex goes, by how many share it. */
function shipSpots(count: number, withRaider: boolean): readonly Spot[] {
  const places = withRaider ? ART.shipsUnderRaider : ART.ships
  return places[String(count) as keyof typeof places] ?? []
}

/** Hexes that nobody has seen, the sites, and the garrison of a den. The places come with the art. */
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
            const { holder, crews } = content
            return (
              <div key={hex}>
                <Sprite name="voyages/den" {...centre} density={density} />
                <At centre={centre} spot={ART.denToken}>
                  <Sprite name={`tokens/shield-${content.number}`} x={0} y={0} density={density} />
                </At>
                <SignOnHex centre={{ x: centre.x + DEN_SIGN.x, y: centre.y + DEN_SIGN.y }}>
                  <span className="grid size-full scale-125 place-items-center rounded-full bg-parchment ring-1 ring-ink">
                    <img
                      src={pictureUrl(`resources/${RESOURCE_OF[content.terrain]}`)}
                      alt=""
                      className="size-4/5"
                    />
                  </span>
                </SignOnHex>
                {ART.crews[2].map((spot, place) => (
                  <At key={place} centre={centre} spot={spot}>
                    {place >= crews ? (
                      // Room for one more crew.
                      <svg className="absolute overflow-visible" width="1" height="1">
                        <circle
                          cy={-0.09 * UNIT}
                          r={0.06 * UNIT}
                          className="fill-ink/40 stroke-parchment"
                          strokeWidth={0.012 * UNIT}
                          strokeDasharray={`${0.03 * UNIT}`}
                        />
                      </svg>
                    ) : (
                      // The garrison of nobody has the colour of no player.
                      <div className={cn(holder === null && 'brightness-[0.55] grayscale')}>
                        <Sprite
                          name={`voyages/crew-${holder === null ? 'white' : players[holder].colour}`}
                          x={0}
                          y={0}
                          density={density}
                        />
                      </div>
                    )}
                  </At>
                ))}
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
          default:
            return null
        }
      })}
    </>
  )
}

/** Fevers, ships and raiders. What leaves its place turns pale while the player chooses where it goes. */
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
      {game.fevers.map(hex => (
        <div key={`fever-${hex}`} data-piece={`fever-${hex}`}>
          <Blocked at={hexCentres[hex]} />
          <Sprite name="voyages/fever" {...sickbed(hexCentres[hex])} density={density} />
        </div>
      ))}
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
