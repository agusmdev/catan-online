import { Crest } from '@/components/Crest'
import { hexName } from '@/features/board/names'
import { whoIs } from '@/features/game/status/names'
import type { Who } from '@/i18n/es/status'
import { useRecent } from '@/features/game/trade/useRecent'
import { useIsLargeText } from '@/hooks/useSize'
import type { MurallasView, PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { Expansion } from '../parts'
import { adviceOf, type Advice } from './advice'
import {
  citiesOf,
  groundOf,
  isHome,
  isOver,
  isTurnOf,
  murallasOf,
  namedOf,
  roundDays,
  siegeOf,
  type City,
  type Siege,
} from './facts'
import { lastAttack, type LastAttack } from './news'
import { SeatFacts } from './SeatNote'
import { QuarterPicture, Sign } from './signs'
import { RULES } from './rules'
import { words } from './texts'

const text = words.siege

type StatusProps = React.ComponentProps<NonNullable<Expansion<'murallas'>['Status']>>
interface PartProps extends Pick<StatusProps, 'view' | 'names' | 'me'> {
  all: MurallasView
  /** The attack to tell about, or null when it is old news. */
  last: LastAttack | null
  advice: Advice | null
}
/** So long the result of an attack stays beside the board. */
const NEWS_MS = 12_000

/** The raid beside the board: how near it is, for which city it comes, and what it would do today. */
export function Status({ view, names, me, hand, moves, brief, withSeats }: StatusProps) {
  const all = murallasOf(view)
  const last = lastAttack(moves)
  // A 7 may bring the attack, and then the line over the hand is about the robber.
  const fresh = useRecent(last, NEWS_MS)
  if (!all) return null
  const part = {
    view,
    names,
    me,
    all,
    last: withSeats || isOver(view) ? last : fresh,
    advice: adviceOf(view, me, hand),
  }
  if (brief) return <Brief {...part} />
  const siege = siegeOf(view)
  return (
    <div className={withSeats || view.players.length <= 4 ? 'space-y-1.5' : 'space-y-0.5'}>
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
          <Days
            day={all.raid.day}
            hasTarget={!!siege}
            perRound={roundDays(view)}
            isOver={isOver(view)}
          />
          {!isOver(view) &&
            (siege ? <Attack {...part} siege={siege} isWhole={withSeats} /> : <p>{text.nobody}</p>)}
        </>
      )}
      {part.last && <Last {...part} last={part.last} />}
      <Now {...part} />
      {withSeats && <Everybody {...part} />}
    </div>
  )
}

/** What the reader can do, in one sentence. The number that is missing stands beside it. */
function adviceText(advice: Advice, whoOf: (seat: number) => Who): string {
  const say = text.advice
  switch (advice.type) {
    case 'save':
      return say.save(advice.ways, advice.isAll, advice.wins)
    case 'ask_help':
      return say.ask_help(advice.most)
    case 'keep_laurel':
      return say.keep_laurel(advice.missing, advice.ways, advice.isAll)
    case 'take_laurel':
      return say.take_laurel(advice.ranks, advice.hasSome)
    case 'too_far':
      return say.too_far(advice.ranks, advice.most)
    case 'no_need':
      return say.no_need(whoOf(advice.owner))
  }
}

/** The same in a few words, or null where the result says enough. */
function adviceShort(advice: Advice | null): string | null {
  const say = text.adviceShort
  switch (advice?.type) {
    case 'save':
      return say.save(advice.missing, advice.ways, advice.isAll)
    case 'ask_help':
      return say.ask_help(advice.missing)
    case 'keep_laurel':
      return say.keep_laurel(advice.missing)
    case 'take_laurel':
      return say.take_laurel(advice.ranks, advice.hasSome)
    default:
      return null
  }
}

const isNear = (day: number) => day >= RULES.attackDay - 2

/** The way of the raid: six days, and the raven, which walks to the one it is on. Day 0 is before the first. */
function Track({ day, small }: { day: number; small?: boolean }) {
  const tone = isNear(day) ? 'bg-vermilion text-on-vermilion' : 'bg-gold text-ink'
  return (
    <span
      aria-hidden
      className={cn('relative flex items-center', small ? 'h-[17px] gap-[2px] px-1' : 'gap-1')}
    >
      {Array.from({ length: RULES.attackDay + 1 }, (_, step) => {
        const isPast = step < day
        const isLast = step === RULES.attackDay
        return (
          <span
            key={step}
            className={cn(
              'art grid shrink-0 place-items-center rounded-full border-[1.5px] border-quill',
              small ? 'size-[9px]' : 'h-7 min-w-0 flex-1',
              isPast && tone,
              // The day of the attack has a mark of its own.
              isLast && 'rounded-[3px] border-link'
            )}
          >
            {!small && <span className={cn('text-sm', !isPast && 'text-foreground')}>{step}</span>}
          </span>
        )
      })}
      <span
        className={cn(
          'art absolute grid place-items-center rounded-full border-[1.5px] border-quill transition-transform duration-[450ms] ease-in-out motion-reduce:transition-none',
          tone,
          // As wide as one of the seven, and the gap between them is in the step.
          small ? 'left-0 size-[17px]' : 'inset-y-0 left-0 w-[calc((100%-6*var(--spacing))/7)]'
        )}
        style={{
          transform: small
            ? `translateX(${day * 11}px)`
            : `translateX(calc(${day} * (100% + var(--spacing))))`,
        }}
      >
        <Sign name="raid" className={small ? 'size-[12px]' : 'size-5'} />
      </span>
    </span>
  )
}

const Days = ({
  day,
  hasTarget,
  perRound,
  isOver,
}: {
  day: number
  hasTarget: boolean
  perRound: number
  isOver: boolean
}) => (
  <div>
    <Track day={day} />
    <p
      className={cn('mt-1 text-sm leading-tight', isNear(day) && !isOver && 'font-bold text-link')}
    >
      <span className="sr-only">{text.day(day)}. </span>
      {!isOver && text.next(RULES.attackDay - day, hasTarget, perRound)}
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
  advice,
  isWhole,
}: PartProps & { siege: Siege; isWhole?: boolean }) {
  const { city, strength, defence, holds, laurel } = siege
  const owner = whoIs(names, me, city.seat)
  // Beside six plates there is no room: the end of the panel is what counts most, so it must fit.
  const isTight = !isWhole && view.players.length > 4
  const result =
    laurel === null
      ? (isWhole ? text.sacked : text.fallsShort)(strength - defence)
      : (isWhole ? text.laurel : text.holdsShort)(whoIs(names, me, laurel))
  return (
    <div>
      <p className={cn('flex items-center gap-1.5 leading-tight font-bold', !isWhole && 'text-sm')}>
        <Crest colour={view.players[city.seat].colour} seal className="h-6" />
        {/* Beside the board every line counts, and the crest says who it is too. */}
        <span className={cn('min-w-0', isWhole ? 'wrap-anywhere' : 'truncate')}>
          {text.goesFor(owner)}
        </span>
      </p>
      {/* The board marks the city too. */}
      {!isTight && <Ground view={view} corner={city.corner} />}
      <div
        className={cn(
          'rounded-md border-2 px-1.5',
          isTight ? 'mt-0.5' : 'mt-1 py-1',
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
            'text-center text-sm leading-tight font-bold',
            isTight ? 'truncate' : 'mt-1',
            holds ? 'text-success' : 'text-link'
          )}
        >
          {(isTight && adviceShort(advice)) || result}
        </p>
      </div>
      {advice && !(isTight && adviceShort(advice)) && (
        <p className={cn('leading-tight', isWhole ? 'mt-2' : 'mt-1 text-sm')}>
          {adviceText(advice, seat => whoIs(names, me, seat))}
        </p>
      )}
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
function Defence({
  view,
  names,
  me,
  siege,
}: Pick<PartProps, 'view' | 'names' | 'me'> & { siege: Siege }) {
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

const attackText = (last: LastAttack, whoOf: (seat: number) => Who) =>
  words.news.attack({
    ...last,
    owner: whoOf(last.seat),
    laurel: last.laurel === null ? null : whoOf(last.laurel),
  })

/** How the attack before this campaign went, and why. */
const Last = ({ names, me, last }: Pick<PartProps, 'names' | 'me'> & { last: LastAttack }) => (
  <p className="border-t border-line pt-1.5 text-sm leading-tight">
    <span className="font-bold">{text.last}:</span>{' '}
    {attackText(last, seat => whoIs(names, me, seat))}
  </p>
)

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
        {cities.length === 0 ? (
          <p>{words.seat.noCities}</p>
        ) : (
          // Closed, so that the help under it is not far away.
          <details>
            <summary className="focus-ring flex min-h-touch cursor-pointer items-center font-bold text-link">
              {words.seat.cities(cities.length)}
            </summary>
            <ul className="divide-y divide-line">
              {cities.map(city => (
                <li key={city.corner} className="py-1.5">
                  <CityLine view={view} city={city} />
                </li>
              ))}
            </ul>
          </details>
        )}
      </section>
    </>
  )
}

/** One city in a line: whose, where, and what it has. */
function CityLine({ view, city }: { view: PublicView; city: City }) {
  const { corner, seat, isRuin, hasWall, quarters, landmark, splendour } = city
  const isNamed = namedOf(view) === corner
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
            <QuarterPicture quarter={quarter} className="size-6" />
            <span className="sr-only">{words.quarters[quarter]}. </span>
          </span>
        ))}
      </span>
    </div>
  )
}

/**
 * Two lines for a phone: how near it is, and whose city would hold or fall. What the reader can do
 * comes before the rest of the second line, in a few words, or in a line of its own: on a tall phone,
 * and beside the board, where the strip is narrow. A phone on its side has room for neither.
 */
function Brief({ all, view, names, me, last, advice }: PartProps) {
  const { campaign, day } = all.raid
  const isLargeText = useIsLargeText()
  const siege = siegeOf(view)
  const left = RULES.attackDay - day
  const perRound = roundDays(view)
  const whole = advice && adviceText(advice, seat => whoIs(names, me, seat))
  const short = adviceShort(advice)
  const comesNow = !!siege && left <= perRound
  if (isHome(all)) {
    return (
      <span className="min-w-0 flex-1 text-sm leading-tight">
        {text.home} <span className="font-bold">{text.goal(all.points_to_win)}.</span>
        {last && (
          <span className={cn('block text-xs font-bold', last.held ? 'text-success' : 'text-link')}>
            {text.resultShort(whoIs(names, me, last.seat), last.held, last.strength, last.defence)}
          </span>
        )}
      </span>
    )
  }
  const tone = siege?.holds ? 'text-success' : 'text-link'
  return (
    <span className="min-w-0 flex-1 text-xs leading-[1.2rem] tracking-tight">
      <span className="sr-only">
        {text.title}. {text.campaign(campaign)}. {text.day(day)}.{' '}
        {!isOver(view) && text.next(left, !!siege, perRound)}{' '}
        {isOver(view) && last && attackText(last, seat => whoIs(names, me, seat))}
        {siege
          ? `${text.goesFor(whoIs(names, me, siege.city.seat))}. ${text.versus(siege.strength, siege.defence)} ${
              siege.laurel === null
                ? text.sacked(siege.strength - siege.defence)
                : text.laurel(whoIs(names, me, siege.laurel))
            } ${whole ?? ''}`
          : !isOver(view) && text.nobody}
      </span>
      <span aria-hidden className="flex flex-wrap items-center gap-x-1.5">
        <Track day={day} small />
        <span className={cn('whitespace-nowrap', comesNow && 'font-bold text-link')}>
          {text.brief(campaign, day)}
        </span>
      </span>
      {last ? (
        <span
          aria-hidden
          className={cn('block truncate font-bold', last.held ? 'text-success' : 'text-link')}
        >
          {text.resultShort(whoIs(names, me, last.seat), last.held, last.strength, last.defence)}
        </span>
      ) : (
        // One line: when to expect it gives way, because the track over it says that too.
        <span
          aria-hidden
          className={cn(
            'flex flex-wrap items-center gap-x-1.5',
            !isLargeText && 'h-[1.2rem] overflow-clip'
          )}
        >
          {siege ? (
            <span
              className={cn(
                'inline-flex max-w-full items-center gap-x-1 font-bold',
                short && !isLargeText ? 'tall:flex-wrap' : 'flex-wrap',
                tone
              )}
            >
              <Crest colour={view.players[siege.city.seat].colour} seal className="h-4" />
              <Sign name="raid" className="size-4" />
              {siege.strength}
              <Sign name="wall" className="size-4" />
              {siege.defence}
              {short && (
                <span className={cn('tall:hidden landscape:hidden', !isLargeText && 'truncate')}>
                  {short}
                </span>
              )}
              <span
                className={cn(
                  'items-center gap-x-1',
                  short ? 'hidden tall:inline-flex landscape:inline-flex' : 'inline-flex'
                )}
              >
                {siege.holds ? text.holds : text.falls}
                {siege.laurel !== null && (
                  <>
                    <Sign name="laurel" className="size-4" />
                    {siege.laurel === me && `+${RULES.laurelPoints}`}
                    <Crest colour={view.players[siege.laurel].colour} seal className="h-4" />
                  </>
                )}
              </span>
            </span>
          ) : (
            !isOver(view) && <span>{text.nobodyShort}</span>
          )}
          <span
            className={cn(
              'whitespace-nowrap',
              comesNow && 'font-bold text-link',
              short && 'hidden tall:inline landscape:inline'
            )}
          >
            {!isOver(view) && text.nextShort(left, !!siege, perRound)}
          </span>
        </span>
      )}
      {siege && whole && !last && (
        <span
          aria-hidden
          className="hidden font-bold tall:block landscape:[@media(min-height:501px)]:block"
        >
          {!siege.holds &&
            siege.city.seat === me &&
            `${text.missing(siege.strength - siege.defence)} `}
          {whole}
        </span>
      )}
    </span>
  )
}
