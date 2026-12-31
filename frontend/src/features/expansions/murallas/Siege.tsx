import { Crest } from '@/components/Crest'
import { hexName } from '@/features/board/names'
import { whoIs } from '@/features/game/status/names'
import type { MurallasView, PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { Expansion } from '../parts'
import {
  citiesOf,
  groundOf,
  isHome,
  isTurnOf,
  murallasOf,
  siegeOf,
  type City,
  type Siege,
} from './facts'
import { SeatFacts } from './SeatNote'
import { QuarterSign, Sign } from './signs'
import { RULES } from './rules'
import { words } from './texts'

const text = words.siege

type StatusProps = React.ComponentProps<NonNullable<Expansion<'murallas'>['Status']>>
interface PartProps extends Pick<StatusProps, 'view' | 'names' | 'me'> {
  all: MurallasView
}

/** The raid beside the board: how near it is, for which city it comes, and what it would do today. */
export function Status({ view, names, me, brief, withSeats }: StatusProps) {
  const all = murallasOf(view)
  if (!all) return null
  const part = { view, names, me, all }
  if (brief) return <Brief {...part} />
  const siege = siegeOf(view)
  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3">
        <h2 className="font-sans text-base font-bold">{text.title}</h2>
        {!isHome(all) && (
          <p className="text-sm">
            <span className="sr-only">{text.campaign(all.raid.campaign)}</span>
            <span aria-hidden>{text.campaignShort(all.raid.campaign)}</span>
          </p>
        )}
      </div>
      {isHome(all) ? (
        <p>
          {text.home} <span className="font-bold">{text.homeGoal(all.points_to_win)}</span>
        </p>
      ) : (
        <>
          <Days day={all.raid.day} hasTarget={!!siege} />
          {siege ? <Attack {...part} siege={siege} isWhole={withSeats} /> : <p>{text.nobody}</p>}
        </>
      )}
      <Now {...part} />
      {withSeats && <Everybody {...part} />}
    </div>
  )
}

const isNear = (day: number) => day >= RULES.attackDay - 2

/** The way of the raid: six days, and the raven on the one it is on. Day 0 is before the first. */
function Track({ day, small }: { day: number; small?: boolean }) {
  return (
    <span aria-hidden className={cn('flex items-center', small ? 'gap-[2px]' : 'gap-1')}>
      {Array.from({ length: RULES.attackDay + 1 }, (_, step) => {
        const isHere = step === day
        const isPast = step < day
        const isLast = step === RULES.attackDay
        return (
          <span
            key={step}
            className={cn(
              'art grid shrink-0 place-items-center rounded-full border-[1.5px] border-quill',
              small ? 'size-[9px]' : 'h-7 min-w-0 flex-1',
              (isPast || isHere) &&
                (isNear(day) ? 'bg-vermilion text-on-vermilion' : 'bg-gold text-ink'),
              small && isHere && 'size-[17px]',
              // The day of the attack has a mark of its own.
              isLast && 'rounded-[3px] border-link'
            )}
          >
            {isHere ? (
              <Sign name="raid" className={small ? 'size-[12px]' : 'size-5'} />
            ) : (
              !small && <span className={cn('text-sm', !isPast && 'text-foreground')}>{step}</span>
            )}
          </span>
        )
      })}
    </span>
  )
}

const Days = ({ day, hasTarget }: { day: number; hasTarget: boolean }) => (
  <div>
    <Track day={day} />
    <p className={cn('mt-1 text-sm leading-tight', isNear(day) && 'font-bold text-link')}>
      <span className="sr-only">{text.day(day)}. </span>
      {text.next(RULES.attackDay - day, hasTarget)}
    </p>
  </div>
)

const Amount = ({
  icon,
  label,
  value,
}: {
  icon: 'raid' | 'wall'
  label: string
  value: number
}) => (
  <span className="flex items-center gap-1.5">
    <Sign name={icon} className="text-muted-foreground" />
    <span className="font-display text-2xl leading-none">{value}</span>
    <span className="text-xs text-muted-foreground">{label}</span>
  </span>
)

/** Whose city, strength against defence, and in words what would happen. */
function Attack({
  view,
  names,
  me,
  siege,
  isWhole,
}: PartProps & { siege: Siege; isWhole?: boolean }) {
  const { city, strength, defence, holds, laurel } = siege
  const owner = whoIs(names, me, city.seat)
  return (
    <div>
      <p className={cn('flex items-center gap-1.5 leading-tight font-bold', !isWhole && 'text-sm')}>
        <Crest colour={view.players[city.seat].colour} seal className="h-6" />
        <span className="min-w-0 wrap-anywhere">{text.goesFor(owner)}</span>
      </p>
      {/* Beside six plates there is no room, and the board marks the city. */}
      {(isWhole || view.players.length <= 4) && <Ground view={view} corner={city.corner} />}
      <div
        className={cn(
          'mt-1 rounded-md border-2 px-1.5 py-1',
          holds ? 'border-success' : 'border-link'
        )}
      >
        <p className="sr-only">{text.versus(strength, defence)}</p>
        <div aria-hidden className="flex flex-wrap items-center justify-center gap-x-4">
          <Amount icon="raid" label={text.strength} value={strength} />
          <Amount icon="wall" label={text.defence} value={defence} />
        </div>
        <p
          className={cn(
            'mt-1 text-center text-sm leading-tight font-bold',
            holds ? 'text-success' : 'text-link'
          )}
        >
          {laurel === null
            ? (isWhole ? text.sacked : text.fallsShort)(strength - defence)
            : (isWhole ? text.laurel : text.holdsShort)(whoIs(names, me, laurel))}
        </p>
      </div>
      {isWhole && <Defence {...{ view, names, me, siege }} />}
    </div>
  )
}

/** Where a city is, by the hexes that it touches and their numbers. */
export const Ground = ({ view, corner }: { view: PublicView; corner: number }) => (
  <p className="text-sm leading-tight text-muted-foreground">
    {words.ground(groundOf(view, corner).map(hex => hexName(view.board, hex)))}
  </p>
)

/** Where the defence comes from, for who wants to know how to change it. */
function Defence({ view, names, me, siege }: Omit<PartProps, 'all'> & { siege: Siege }) {
  const { city, shares } = siege
  const all = murallasOf(view)
  const rows = [
    ...(city.hasWall ? [{ key: 'wall', label: text.wall, value: RULES.wallDefence }] : []),
    ...(city.quarters.includes('watch')
      ? [{ key: 'watch', label: text.watch, value: RULES.watchDefence }]
      : []),
    ...shares.map(({ seat, ranks }) => ({
      key: `${seat}`,
      label: text.banners(whoIs(names, me, seat)),
      value: ranks,
    })),
  ]
  return (
    <section className="mt-3">
      <h3 className="font-bold">{text.from}</h3>
      {rows.length === 0 && <p>{text.fromNothing}</p>}
      <ul className="divide-y divide-line">
        {rows.map(({ key, label, value }) => (
          <li key={key} className="flex justify-between gap-3 py-1">
            <span className="min-w-0 wrap-anywhere">{label}</span>
            <span className="font-bold">+{value}</span>
          </li>
        ))}
      </ul>
      {all?.raid.ambushed && <p className="mt-1 font-bold">{text.ambushed}</p>}
      <p className="mt-1 text-sm text-muted-foreground">
        {text.strengthNote} {text.ground}
      </p>
    </section>
  )
}

/** What the edicts of the reader left for the rest of their turn. */
function Now({ all, view, me }: PartProps) {
  if (me === null || !isTurnOf(view, me)) return null
  const { road_crew, masons, market_day, free_marches } = all.turn
  const { now } = words
  const lines = [
    ...(road_crew ? [now.road_crew] : []),
    ...(masons ? [now.masons] : []),
    ...(market_day ? [now.market_day] : []),
    ...(free_marches > 0 ? [now.marches(free_marches)] : []),
  ]
  if (lines.length === 0) return null
  return (
    <p className="border-t border-line pt-1.5 text-sm">
      <span className="font-bold">{now.title}:</span> {lines.join('. ')}.
    </p>
  )
}

/** Everybody's numbers and cities, in the sheet with the help. */
function Everybody({ all, view, names, me }: PartProps) {
  const cities = citiesOf(view)
  return (
    <>
      <p className="border-t border-line pt-2 font-bold text-gold-ink">
        {text.goal(all.points_to_win)}
      </p>
      <section>
        <h3 className="font-bold">{words.seat.title}</h3>
        <ul className="divide-y divide-line">
          {view.players.map(({ seat, colour }) => (
            <li key={seat} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-1.5">
              <Crest colour={colour} seal className="h-6" />
              <span className="min-w-24 flex-1 wrap-anywhere">{whoIs(names, me, seat).name}</span>
              <SeatFacts view={view} seat={seat} />
            </li>
          ))}
        </ul>
      </section>
      <section>
        <h3 className="font-bold">{words.seat.cities}</h3>
        {cities.length === 0 && <p>{words.seat.noCities}</p>}
        <ul className="divide-y divide-line">
          {cities.map(city => (
            <li key={city.corner} className="py-1.5">
              <CityLine view={view} city={city} />
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}

/** One city in a line: whose, where, and what it has. */
function CityLine({ view, city }: { view: PublicView; city: City }) {
  const { corner, seat, isRuin, hasWall, quarters, landmark, splendour } = city
  const isNamed = murallasOf(view)?.raid.target === corner
  return (
    <div className="flex items-start gap-2">
      <Crest colour={view.players[seat].colour} seal labelled className="h-6" />
      <div className="min-w-0 flex-1 text-sm">
        <Ground view={view} corner={corner} />
        <p>
          {[
            isRuin ? words.cities.ruined : words.cities.splendour(splendour),
            ...(hasWall ? [words.cities.hasWall] : []),
            ...(landmark ? [words.landmarks[landmark]] : []),
          ].join(' · ')}
        </p>
        {isNamed && <p className="font-bold text-link">{words.cities.named}</p>}
      </div>
      <span className={cn('flex shrink-0 gap-0.5', isRuin && 'opacity-60 grayscale')}>
        {quarters.map(quarter => (
          <span key={quarter}>
            <QuarterSign quarter={quarter} className="size-6" />
            <span className="sr-only">{words.quarters[quarter]}. </span>
          </span>
        ))}
      </span>
    </div>
  )
}

/** Two lines for a phone: how near it is, and whose city would hold or fall. */
function Brief({ all, view, names, me }: PartProps) {
  const { campaign, day } = all.raid
  const siege = siegeOf(view)
  const left = RULES.attackDay - day
  if (isHome(all)) {
    return (
      <span className="min-w-0 flex-1 text-sm leading-tight">
        {text.home} <span className="font-bold">{text.goal(all.points_to_win)}.</span>
      </span>
    )
  }
  const tone = siege?.holds ? 'text-success' : 'text-link'
  return (
    <span className="min-w-0 flex-1 text-xs leading-[1.2rem] tracking-tight">
      <span className="sr-only">
        {text.title}. {text.campaign(campaign)}. {text.day(day)}. {text.next(left, !!siege)}{' '}
        {siege
          ? `${text.goesFor(whoIs(names, me, siege.city.seat))}. ${text.versus(siege.strength, siege.defence)} ${
              siege.laurel === null
                ? text.sacked(siege.strength - siege.defence)
                : text.laurel(whoIs(names, me, siege.laurel))
            }`
          : text.nobody}
      </span>
      <span aria-hidden className="flex flex-wrap items-center gap-x-1.5">
        <Track day={day} small />
        <span className="whitespace-nowrap">{text.brief(campaign, day)}</span>
      </span>
      <span aria-hidden className="flex flex-wrap items-center gap-x-1.5">
        {siege ? (
          <span className={cn('inline-flex flex-wrap items-center gap-x-1 font-bold', tone)}>
            <Crest colour={view.players[siege.city.seat].colour} seal className="h-4" />
            <Sign name="raid" className="size-4" />
            {siege.strength}
            <Sign name="wall" className="size-4" />
            {siege.defence}
            <span>{siege.holds ? text.holds : text.falls}</span>
            {siege.laurel !== null && (
              <>
                <Sign name="laurel" className="size-4" />
                <Crest colour={view.players[siege.laurel].colour} seal className="h-4" />
              </>
            )}
          </span>
        ) : (
          <span>{text.nobodyShort}</span>
        )}
        <span className={cn('whitespace-nowrap', left === 1 && 'font-bold text-link')}>
          {text.nextShort(left, !!siege)}
        </span>
      </span>
    </span>
  )
}
