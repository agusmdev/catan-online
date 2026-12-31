/** Murallas on the flat board: landmark, city or ruin, wall, quarters, banners and the siege. */
import { hexPath, layoutOf } from '@/features/board/geometry'
import { boardStyle, UNIT } from '@/features/board/Sprite'
import type { SpriteName } from '@/lib/art'
import type { PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { Expansion, FlatParts, Standing } from '../parts'
import { citiesOf, murallasOf, siegeOf } from './facts'
import { bannerPlace, besideCity } from './places'
import { BannerSign, QuarterSign, Sign } from './signs'

/** On the same corner a landmark is behind its city, and a wall before it. */
const BEHIND = -0.01
const BEFORE = 0.01
/** The banner that marches is chosen: `march-from:12`. */
export const FROM = 'march-from:'
/** The size of the sign of a quarter, in widths of a hexagon. */
const QUARTER = 0.17

type LayerProps = React.ComponentProps<NonNullable<Expansion<'murallas'>['Layer']>>

/** Under the buildings: the city that the raid has named in a ring, and its ground, where banners count. */
export function Layer({ view }: LayerProps) {
  const siege = siegeOf(view)
  if (!siege) return null
  const { hexCentres, cornerPoints } = layoutOf(view.board)
  const { x, y } = cornerPoints[siege.city.corner]
  return (
    <svg className="absolute top-0 left-0 size-px overflow-visible" strokeLinejoin="round">
      {siege.ground.map(hex => (
        <path
          key={hex}
          data-ground={hex}
          d={hexPath(0.9 * UNIT)}
          transform={`translate(${hexCentres[hex].x * UNIT} ${hexCentres[hex].y * UNIT})`}
          className="fill-vermilion/15 stroke-vermilion"
          strokeWidth={6}
          strokeDasharray="16 9"
        />
      ))}
      <circle
        cx={x * UNIT}
        cy={(y - 0.04) * UNIT}
        r={0.37 * UNIT}
        className="fill-vermilion/45 stroke-parchment"
        strokeWidth={17}
      />
      <circle
        cx={x * UNIT}
        cy={(y - 0.04) * UNIT}
        r={0.37 * UNIT}
        className="fill-none stroke-vermilion"
        strokeWidth={10}
      />
    </svg>
  )
}

export const Banner = ({
  view,
  hex,
  seat,
  rank,
  isChosen,
  className,
}: {
  view: PublicView
  hex: number
  seat: number
  rank: number
  isChosen?: boolean
  className?: string
}) => {
  const { x, y, width } = bannerPlace(view, hex, seat)
  const height = width * 1.25
  return (
    <span
      data-banner={`${hex}-${seat}`}
      className={cn('absolute block', className)}
      style={{
        ...boardStyle({ x: x - width / 2, y: y - height / 2 }),
        width: width * UNIT,
        height: height * UNIT,
      }}
    >
      <BannerSign
        colour={view.players[seat].colour}
        rank={rank}
        isChosen={isChosen}
        className="size-full"
      />
    </span>
  )
}

/** Over the buildings: the quarters at the foot of each city, the banners, and the mark of the siege. */
function Above({ view, placing }: LayerProps) {
  const all = murallasOf(view)
  if (!all) return null
  const { cornerPoints } = layoutOf(view.board)
  const { target } = all.raid
  return (
    <>
      {citiesOf(view).map(({ corner, quarters, isRuin }) => (
        <span
          key={corner}
          data-quarters={corner}
          className={cn('absolute flex -translate-x-1/2', isRuin && 'opacity-60 grayscale')}
          style={boardStyle({ x: cornerPoints[corner].x, y: cornerPoints[corner].y + 0.15 })}
        >
          {quarters.map(quarter => (
            <span key={quarter} style={{ width: QUARTER * UNIT, height: QUARTER * UNIT }}>
              <QuarterSign quarter={quarter} className="size-full" />
            </span>
          ))}
        </span>
      ))}
      {all.banners.map(({ hex, seat, rank }) => (
        <Banner
          key={`${hex}-${seat}`}
          {...{ view, hex, seat, rank }}
          isChosen={placing === FROM + hex && view.players[seat].seat === chooser(view)}
          className="animate-fade-in"
        />
      ))}
      {target !== null && <Named view={view} corner={target} />}
    </>
  )
}

/** Only who has the turn can march. */
const chooser = ({ phase }: PublicView) => ('turn' in phase ? phase.turn.active : null)

/** The raven of the raid on a pole, planted at the named city. */
function Named({ view, corner }: { view: PublicView; corner: number }) {
  const { isAbove, ...at } = besideCity(view, corner)
  const size = 0.33 * UNIT
  return (
    <span
      data-named={corner}
      className="absolute grid -translate-1/2 place-items-center"
      style={{ ...boardStyle(at), width: size, height: size }}
    >
      <svg aria-hidden viewBox="0 0 48 48" className="absolute inset-0 size-full overflow-visible">
        <g transform={isAbove ? undefined : 'rotate(180 24 24)'}>
          <path d="M24 44v18" className="stroke-parchment" strokeWidth="9" strokeLinecap="round" />
          <path d="M24 44v18" className="stroke-vermilion" strokeWidth="4" strokeLinecap="round" />
        </g>
        <circle
          cx="24"
          cy="24"
          r="23"
          className="fill-vermilion stroke-parchment"
          strokeWidth="3"
        />
      </svg>
      <Sign name="raid" className="relative size-[70%] text-on-vermilion" />
    </span>
  )
}

export const flat: FlatParts = {
  art: 'murallas',
  Above,
  building(view, corner) {
    const building = view.buildings[corner]
    return building && murallasOf(view)?.ruins.includes(corner)
      ? `murallas/ruin-${view.players[building.seat].colour}`
      : null
  },
  standing(view) {
    const { cornerPoints } = layoutOf(view.board)
    const thing = (key: string, corner: number, sprite: SpriteName, order: number): Standing => ({
      key,
      sprites: [sprite],
      at: cornerPoints[corner],
      foot: cornerPoints[corner].y + order,
    })
    return citiesOf(view).flatMap(({ corner, landmark, hasWall }) => [
      ...(landmark
        ? [thing(`landmark-${landmark}`, corner, `murallas/landmark-${landmark}`, BEHIND)]
        : []),
      ...(hasWall ? [thing(`wall-${corner}`, corner, 'murallas/wall', BEFORE)] : []),
    ])
  },
}
