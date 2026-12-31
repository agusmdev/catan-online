import { PaintedIcon } from '@/components/PaintedPicture'
import { missingFrom, totalOf } from '@/features/game/hand/resources'
import type { Play } from '@/features/game/screen/table'
import { Price } from '@/features/game/table3d/CostBoard'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import type { MurallasQuarter, ResourceCounts } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { OwnPanel } from '../parts'
import {
  citiesOf,
  costOf,
  findMoves,
  isTurnOf,
  landmarkCost,
  makeCost,
  murallasOf,
  ownMoves,
  quarterCost,
  QUARTERS,
  type City,
  type OwnMove,
} from './facts'
import { Ground } from './Siege'
import { Medal, QuarterSign, Sign } from './signs'
import { words } from './texts'

const text = words.cities

/** One thing to do in a city. The crosses on its price say what is missing. */
function Act({
  play,
  move,
  cost,
  name,
  className,
  children,
}: {
  play: Play
  move: OwnMove | undefined
  cost: ResourceCounts
  /** With its verb, for a screen reader: "Abrir Obra". */
  name: string
  className?: string
  children: React.ReactNode
}) {
  const missing = missingFrom(play.view.own.resources, cost)
  return (
    <MoveButton
      variant="secondary"
      className={cn(
        'h-auto min-h-touch gap-x-2 gap-y-1 px-2 py-1.5',
        move && 'border-gold-ink',
        className
      )}
      aria-label={`${name}. ${text.cost(cost)}${totalOf(missing) > 0 ? ` ${text.missing(missing)}` : ''}`}
      move={move ?? null}
      terms={totalOf(cost)}
      busy={play.busy}
      onMove={play.send}
    >
      {children}
      <Price option={{ cost, missing, price: totalOf(cost) === 0 ? text.free : null }} />
    </MoveButton>
  )
}

function Workshop({ play, city, moves }: { play: Play; city: City; moves: OwnMove[] }) {
  const made = findMoves(moves, 'make').filter(({ own }) => own.corner === city.corner)
  return (
    <div>
      <p className="text-sm">
        <span className="font-bold">{text.workshop}.</span>{' '}
        {city.goods.length === 0 ? text.noGoods : city.hasWorked ? text.worked : text.ready}.
      </p>
      {city.goods.length > 0 && !city.hasWorked && (
        <div className="mt-1 flex flex-wrap gap-2">
          {city.goods.map(good => (
            <Act
              key={good}
              play={play}
              move={made.find(({ own }) => own.good === good)?.move}
              cost={makeCost(city, good)}
              name={text.make(good)}
              className="grow basis-[8.5rem]"
            >
              <ResourceSign resource={good} />
              <span className="leading-tight">{text.make(good)}</span>
            </Act>
          ))}
        </div>
      )}
    </div>
  )
}

function Quarter({
  play,
  city,
  quarter,
  moves,
}: {
  play: Play
  city: City
  quarter: MurallasQuarter
  moves: OwnMove[]
}) {
  const isOpen = city.quarters.includes(quarter)
  const name = words.quarters[quarter]
  if (isOpen || city.isRuin) {
    return (
      <span className="flex min-h-touch flex-col items-center justify-center gap-0.5 rounded-md bg-wash px-1 py-1.5 text-sm">
        <span className="flex items-center gap-1 font-bold">
          <QuarterSign quarter={quarter} closed={!isOpen} className="size-6" />
          {name}
        </span>
        <span className="text-xs">{isOpen && !city.isRuin ? text.isOpen : text.isClosed}</span>
      </span>
    )
  }
  const move = findMoves(moves, 'open_quarter').find(
    ({ own }) => own.corner === city.corner && own.quarter === quarter
  )?.move
  return (
    <Act
      play={play}
      move={move}
      cost={quarterCost(play.view.public, city, quarter)}
      name={text.open(quarter)}
      className="w-full flex-col px-1 text-sm"
    >
      <span className="flex items-center gap-1">
        <QuarterSign quarter={quarter} closed className="size-6" />
        {name}
      </span>
    </Act>
  )
}

/** What goes into or around a city: its landmark, its wall, or its repair. */
function Works({ play, city, moves }: { play: Play; city: City; moves: OwnMove[] }) {
  const all = murallasOf(play.view.public)
  const isHere = ({ own }: { own: { corner: number } }) => own.corner === city.corner
  if (!all) return null
  if (city.isRuin) {
    return (
      <Act
        play={play}
        move={findMoves(moves, 'repair').find(isHere)?.move}
        cost={costOf('repair')}
        name={text.repair}
        className="w-full justify-between"
      >
        <span className="flex items-center gap-2">
          <Sign name="repair" />
          {text.repair}
        </span>
      </Act>
    )
  }
  const free = city.landmark ? [] : city.quarters.filter(quarter => all.landmarks[quarter] === null)
  return (
    <>
      {!city.hasWall && (
        <Act
          play={play}
          move={findMoves(moves, 'build_wall').find(isHere)?.move}
          cost={costOf('wall')}
          name={text.wall}
          className="w-full justify-between"
        >
          <span className="flex min-w-0 items-center gap-2 text-left leading-tight">
            <Sign name="wall" />
            <span>
              {text.wall}
              <span className="block text-sm font-normal">{text.wallNote}</span>
            </span>
          </span>
        </Act>
      )}
      {free.map(quarter => (
        <Act
          key={quarter}
          play={play}
          move={
            findMoves(moves, 'build_landmark').find(
              found => isHere(found) && found.own.quarter === quarter
            )?.move
          }
          cost={landmarkCost(quarter)}
          name={text.landmark(quarter)}
          className="w-full justify-between"
        >
          <span className="flex min-w-0 items-center gap-2 text-left leading-tight">
            <Medal name={quarter} className="size-8" />
            <span>
              {words.landmarks[quarter]}
              <span className="block text-sm font-normal">{text.landmarkNote}</span>
            </span>
          </span>
        </Act>
      ))}
    </>
  )
}

function CityCard({ play, city, moves }: { play: Play; city: City; moves: OwnMove[] }) {
  const view = play.view.public
  const { corner, isRuin, hasWall, landmark, splendour, isThriving } = city
  const isNamed = murallasOf(view)?.raid.target === corner
  const facts = [
    ...(isRuin ? [] : [text.splendour(splendour)]),
    ...(isThriving ? [text.thriving] : []),
    ...(hasWall ? [text.hasWall] : []),
    ...(landmark && !isRuin ? [text.hasLandmark(landmark)] : []),
  ]
  return (
    <li data-city={corner} className="space-y-2 py-3">
      <div className="flex items-start gap-2">
        {isRuin ? (
          <Sign name="ruin" className="size-8" />
        ) : (
          <PaintedIcon name="city" className="size-8" />
        )}
        <div className="min-w-0 flex-1 leading-tight">
          <Ground view={view} corner={corner} />
          {facts.length > 0 && <p className="text-sm font-bold">{facts.join(' · ')}</p>}
          {isNamed && <p className="text-sm font-bold text-link">{text.named}.</p>}
        </div>
      </div>
      {isRuin ? <p className="text-sm">{text.ruined}</p> : <Workshop {...{ play, city, moves }} />}
      <div role="group" aria-label={text.quartersTitle} className="grid grid-cols-3 gap-1.5">
        {QUARTERS.map(quarter => (
          <Quarter key={quarter} {...{ play, city, quarter, moves }} />
        ))}
      </div>
      <Works {...{ play, city, moves }} />
    </li>
  )
}

/** The own cities, one under the other, each with everything that is done in it. */
export const Cities: OwnPanel['Panel'] = ({ view, play }) => {
  if (!play) return <p>{text.watching}</p>
  const cities = citiesOf(view, play.view.seat)
  const moves = ownMoves(play.legal?.expansion)
  return (
    <>
      {cities.length === 0 && <p className="pb-2">{text.empty}</p>}
      {cities.length > 0 && !isTurnOf(view, play.view.seat) && (
        <p className="text-sm text-muted-foreground">{text.waits}</p>
      )}
      <ul className="-mt-2 divide-y divide-line-strong">
        {cities.map(city => (
          <CityCard key={city.corner} {...{ play, city, moves }} />
        ))}
      </ul>
      <section className="border-t border-line-strong pt-2">
        <h3 className="font-bold">{text.gives}</h3>
        <ul className="mt-1 space-y-1.5 text-sm">
          {QUARTERS.map(quarter => (
            <li key={quarter} className="flex gap-2">
              <QuarterSign quarter={quarter} className="size-6" />
              <span>
                <span className="font-bold">{words.quarters[quarter]}.</span>{' '}
                {text.ability[quarter]}
              </span>
            </li>
          ))}
        </ul>
        <p className="mt-1.5 text-sm text-muted-foreground">{text.prices}</p>
      </section>
    </>
  )
}
