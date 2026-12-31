import { Crest } from '@/components/Crest'
import { handLimitOf } from '@/features/game/hand/kinds'
import { whoIs } from '@/features/game/status/names'
import type { MurallasView, PublicView, Seat } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { Expansion } from '../parts'
import { defenceOf, murallasOf, outcomeOf } from './facts'
import { SeatFacts } from './SeatNote'
import { Sign, type SignName } from './signs'
import { RULES } from './rules'
import { words } from './texts'

const text = words.raid

type StatusProps = React.ComponentProps<NonNullable<Expansion<'murallas'>['Status']>>
interface PartProps extends Pick<StatusProps, 'view' | 'names' | 'me'> {
  all: MurallasView
}

/** The raid beside the board: how near it is, and whether the island would hold today. */
export function Status({ view, names, me, brief, withSeats }: StatusProps) {
  const all = murallasOf(view)
  if (!all) return null
  const part = { view, names, me, all }
  if (brief) return <Brief {...part} />
  return (
    <div className={withSeats ? 'space-y-4' : 'space-y-2'}>
      {!withSeats && (
        <h2 className="flex items-center gap-2 font-sans text-base font-bold">
          <Sign name="raid" className="size-6" />
          {text.title}
        </h2>
      )}
      <Days day={all.raid.day} />
      <Balance {...part} isWhole={withSeats} />
      <Shares {...part} />
      {me !== null && <Own {...part} me={me} />}
      {withSeats && (
        <section>
          <h3 className="font-bold">{words.seat.title}</h3>
          <ul className="divide-y divide-line">
            {view.players.map(({ seat, colour }) => (
              <li key={seat} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-1.5">
                <Crest colour={colour} seal className="h-6" />
                <span className="min-w-24 flex-1 wrap-anywhere">{names[seat]}</span>
                <SeatFacts view={view} seat={seat} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}

const isNear = (day: number) => day >= RULES.attackDay - 2

/** The way of the raid: six days, and the raven on the one it is on. */
function Track({ day, small }: { day: number; small?: boolean }) {
  return (
    <span aria-hidden className={cn('flex items-center', small ? 'gap-[2px]' : 'gap-1')}>
      {Array.from({ length: RULES.attackDay }, (_, index) => {
        const isHere = index + 1 === day
        const isPast = index < day
        return (
          <span
            key={index}
            className={cn(
              'art grid shrink-0 place-items-center rounded-full border-[1.5px] border-quill',
              small ? 'size-[13px]' : 'h-7 min-w-0 flex-1',
              isPast ? (isNear(day) ? 'bg-vermilion text-on-vermilion' : 'bg-gold text-ink') : '',
              small && isHere && 'size-[20px]'
            )}
          >
            {isHere ? (
              <Sign name="raid" className={small ? 'size-[14px]' : 'size-5'} />
            ) : (
              !small && (
                <span className={cn('text-sm', !isPast && 'text-muted-foreground')}>
                  {index + 1}
                </span>
              )
            )}
          </span>
        )
      })}
    </span>
  )
}

const Days = ({ day }: { day: number }) => (
  <div>
    <Track day={day} />
    <p className={cn('mt-1 text-sm', isNear(day) && 'font-bold text-link')}>
      <span className="sr-only">{text.day(day)}. </span>
      {text.away(RULES.attackDay - day)}
    </p>
  </div>
)

const Number = ({
  icon,
  label,
  value,
  isStrong,
}: {
  icon: SignName
  label: string
  value: number
  isStrong: boolean
}) => (
  <span className="flex min-w-0 flex-col items-center">
    <span className="flex items-center gap-1.5">
      <Sign name={icon} className="size-6 text-muted-foreground" />
      <span className={cn('font-display text-3xl leading-none', isStrong && 'text-gold-ink')}>
        {value}
      </span>
    </span>
    <span className="text-sm text-muted-foreground">{label}</span>
  </span>
)

/** Strength against defence, and in words who would win. */
function Balance({ all, view, isWhole }: PartProps & { isWhole?: boolean }) {
  const { strength, attacks } = all.raid
  const defence = defenceOf(all)
  const holds = outcomeOf(view)?.holds ?? false
  return (
    <div>
      <p className="sr-only">{text.versus(strength, defence)}</p>
      <div
        className={cn('rounded-md border-2 px-2 py-1.5', holds ? 'border-success' : 'border-link')}
      >
        <div aria-hidden className="grid grid-cols-[1fr_auto_1fr] items-center gap-2">
          <Number icon="raid" label={text.strength} value={strength} isStrong={!holds} />
          <span className="text-sm text-muted-foreground">{text.against}</span>
          <Number icon="wall" label={text.defence} value={defence} isStrong={holds} />
        </div>
        <p className={cn('mt-0.5 text-center font-bold', holds ? 'text-success' : 'text-link')}>
          {holds ? text.safe : text.danger}
        </p>
      </div>
      {isWhole && (
        <p className="mt-1 text-sm text-muted-foreground">{text.strengthOf(strength, attacks)}</p>
      )}
    </div>
  )
}

/** What an attack today would mean for this player, in words. */
function fateOf(view: PublicView, seat: Seat): { words: string; isBad: boolean } | null {
  const outcome = outcomeOf(view)
  if (outcome?.sacked.includes(seat)) return { words: text.worst, isBad: true }
  if (outcome?.best.includes(seat))
    return { words: outcome.isLaurel ? text.best : text.tied, isBad: false }
  return null
}

function Shares({ all, view, names, me }: PartProps) {
  const { shares } = all.raid
  const most = Math.max(1, ...shares)
  return (
    <section>
      <h3 className="font-bold">{text.shares}</h3>
      <ul>
        {shares.map((share, seat) => {
          const { name } = whoIs(names, me, seat)
          const fate = fateOf(view, seat)
          return (
            <li key={seat} className="py-1">
              <span className="sr-only">
                {text.share(name, share)}
                {fate && `, ${fate.words}`}.
              </span>
              <span aria-hidden className="flex items-center gap-2 text-sm">
                <Crest colour={view.players[seat].colour} seal className="h-5 shrink-0" />
                <span className="min-w-0 flex-1">
                  <span className="flex justify-between gap-2">
                    <span className={cn('truncate', seat === me && 'font-bold')}>{name}</span>
                    {fate && (
                      <span
                        className={cn(
                          'shrink-0 text-xs font-bold',
                          fate.isBad ? 'text-link' : 'text-gold-ink'
                        )}
                      >
                        {fate.words}
                      </span>
                    )}
                  </span>
                  <span className="mt-0.5 block h-[7px] rounded-full bg-sunken">
                    <span
                      className={cn(
                        'art block h-full rounded-full border border-quill',
                        fate?.isBad ? 'bg-vermilion' : 'bg-gold',
                        share === 0 && 'hidden'
                      )}
                      style={{ width: `${(share / most) * 100}%` }}
                    />
                  </span>
                </span>
                <span className="w-4 text-right text-base font-bold">{share}</span>
              </span>
            </li>
          )
        })}
      </ul>
    </section>
  )
}

/** What holds for the reader: the hand limit, and what an action card left behind. */
function Own({ all, view, me }: PartProps & { me: Seat }) {
  const { phase } = view
  const isTurn = 'turn' in phase && phase.turn.active === me
  const lines = [
    all.safe.includes(me) ? text.protected : text.limit(handLimitOf(view, me)),
    ...(isTurn && all.turn.road_crew ? [text.roadCrew] : []),
    ...(isTurn && all.turn.market_day ? [text.marketDay] : []),
  ]
  return (
    <ul className="space-y-1 border-t border-line pt-2 text-sm">
      {lines.map(line => (
        <li key={line}>{line}</li>
      ))}
    </ul>
  )
}

/** One line for a phone: the days, strength against defence, and what I add. */
function Brief({ all, view, me }: PartProps) {
  const { day, strength, shares } = all.raid
  const defence = defenceOf(all)
  const holds = outcomeOf(view)?.holds ?? false
  const isSacked = me !== null && fateOf(view, me)?.isBad
  return (
    <span className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-0.5 text-sm">
      <span className="sr-only">
        {text.title}. {text.day(day)}. {text.versus(strength, defence)}{' '}
        {holds ? text.safe : text.danger}. {me !== null && text.ownShare(shares[me])}
        {isSacked && `, ${text.worst}`}.
      </span>
      <Track day={day} small />
      <span
        aria-hidden
        className={cn(
          'inline-flex items-center gap-1 font-bold',
          holds ? 'text-success' : 'text-link'
        )}
      >
        <Sign name="raid" className="size-4.5" />
        {strength}
        <Sign name="wall" className="ml-1 size-4.5" />
        {defence}
      </span>
      <span aria-hidden className={cn('font-bold', holds ? 'text-success' : 'text-link')}>
        {holds ? text.holds : text.falls}
      </span>
      {me !== null && (
        <span
          aria-hidden
          className={cn(
            // Beside a low window there is no room for it: it is one tap away.
            'hidden items-center gap-1 @min-[14rem]:inline-flex',
            isSacked && 'font-bold text-link'
          )}
        >
          <Sign name="banner" className="size-4.5" />
          {text.mine(shares[me])}
        </span>
      )}
    </span>
  )
}
