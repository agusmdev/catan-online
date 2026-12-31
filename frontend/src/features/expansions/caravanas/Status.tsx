import { Crest } from '@/components/Crest'
import { placeName } from '@/features/board/names'
import { NumberToken } from '@/components/NumberToken'
import { ResourceChip } from '@/components/ResourceChip'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import {
  RESOURCE_VALUES,
  type CaravanasEventBidsOpened,
  type CaravanasOrder,
  type CaravanasView,
  type DiscNumber,
  type PublicView,
  type Seat,
} from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { Expansion } from '../parts'
import { factsOf } from './facts'
import {
  caravanasOf,
  chapterOf,
  dealsLeft,
  isRound,
  lanternsForPoint,
  MOST,
  payOf,
  SETTLERS,
  workshopsOf,
} from './rules'
import { SeatFacts } from './SeatNote'
import { aboutChronicle, ChronicleCard, Emblem, Sign, type SignName } from './signs'
import { thingsOf } from './things'

const text = t.caravanas.panel

type StatusProps = React.ComponentProps<NonNullable<Expansion<'caravanas'>['Status']>>
interface PartProps extends Pick<StatusProps, 'view' | 'names' | 'me' | 'moves'> {
  expansion: CaravanasView
}

/** The scenario beside the board: what the table shows, what comes next, and who has what. */
export default function Status({ view, names, me, moves, brief, withSeats }: StatusProps) {
  const expansion = caravanasOf(view)
  if (!expansion) return null
  const part = { view, names, me, moves, expansion }
  if (brief) return <Brief {...part} />
  const { table, chronicles } = expansion
  const { nextFair } = thingsOf(view)
  const fair =
    nextFair !== null && text.nextFair(placeName(view.board, { at: 'hex', id: nextFair }))
  return (
    <div className="space-y-3">
      {!withSeats && (
        <Title scenario={table.type}>
          {fair && <p>{fair}</p>}
          {/* Beside so many plates the panel is low, and the chapter is where it scrolls. */}
          {chronicles && view.players.length > 4 && table.type !== 'open_road' && (
            <p aria-hidden>{text.nextShort(t.caravanas.chronicle[chronicles.next].name)}</p>
          )}
        </Title>
      )}
      <Scenario {...part} />
      {withSeats && fair && <Line icon="fair">{fair}</Line>}
      {chronicles && <Chapter expansion={expansion} withHint={withSeats} />}
      {withSeats && (
        <section>
          <h3 className="font-bold">{text.players}</h3>
          <ul className="divide-y divide-line">
            {view.players.map(({ seat, colour }) => (
              <li key={seat} className="flex flex-wrap items-center gap-x-3 py-1.5">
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

/** Not in that line: the rest says them too, and a phone has little room. */
const LESS = new Set<SignName>(['charter', 'wagon'])

/** One line for a phone: my numbers, and what everybody looks at in this scenario. */
function Brief({ view, me, expansion }: PartProps) {
  const { table, chronicles } = expansion
  const facts = me === null ? [] : factsOf(view, me).filter(({ icon }) => !LESS.has(icon))
  const wagon = table.type === 'workshops' && me !== null ? table.wagons[me] : null
  const raided = thingsOf(view).raiders.length
  return (
    <span className="flex min-w-0 flex-1 flex-wrap items-center gap-x-3 gap-y-0.5 text-sm">
      {facts.map(({ icon, value, text: words, isAward }) => (
        <Number key={icon} icon={icon} value={value} words={words} isStrong={isAward} />
      ))}
      {wagon && (
        <span className="hidden items-center gap-1 @min-[16rem]:inline-flex">
          <Sign name="order" className="size-4.5 text-muted-foreground" />
          <span aria-hidden>{wagon.load.length}</span>
          <span className="sr-only">{text.strength(wagon.strength)}.</span>
        </span>
      )}
      {table.type === 'fair' && (
        // Beside a low window there is no room for them: they are one tap away.
        <span className="hidden gap-2 @min-[16rem]:inline-flex">
          {RESOURCE_VALUES.map(resource => (
            <span key={resource} className="inline-flex items-center gap-0.5">
              <ResourceSign resource={resource} className="size-5 [&_img]:size-3.5" />
              <span aria-hidden>{table.prices[resource]}</span>
              <span className="sr-only">{text.price(resource, table.prices[resource])}.</span>
            </span>
          ))}
        </span>
      )}
      {table.type === 'coast_fires' && (
        <Number icon="raider" value={raided} words={text.raidedHexes(raided)} />
      )}
      {chronicles && (
        <span className="inline-flex min-w-0 items-center gap-1">
          <Sign name="wheel" className="hidden size-4.5 text-muted-foreground @min-[16rem]:block" />
          {/* In a narrow column in two low lines, and whole: it must not read as what happens now. */}
          <span className="text-xs leading-4 @min-[16rem]:text-sm">
            {text.nextShort(t.caravanas.chronicle[chronicles.next].name)}
          </span>
        </span>
      )}
    </span>
  )
}

const Number = ({
  icon,
  value,
  words,
  isStrong,
}: {
  icon: SignName
  value: number
  words: string
  isStrong?: boolean
}) => (
  <span className={cn('inline-flex items-center gap-1', isStrong && 'font-bold text-gold-ink')}>
    <Sign name={icon} className={cn('size-4.5', !isStrong && 'text-muted-foreground')} />
    <span aria-hidden>{value}</span>
    <span className="sr-only">{words}.</span>
  </span>
)

function Scenario(props: PartProps) {
  switch (props.expansion.table.type) {
    case 'open_road':
      return null
    case 'duel':
      return <Duel {...props} />
    case 'fair':
      return <Fair {...props} />
    case 'river_mills':
      return <River {...props} />
    case 'lanterns':
      return <Lanterns {...props} />
    case 'coast_fires':
      return <Coast {...props} />
    case 'workshops':
      return <Workshops {...props} />
  }
}

/** A line with its sign. */
const Line = ({ icon, children }: { icon: SignName; children: React.ReactNode }) => (
  <p className="flex items-start gap-2">
    <Sign name={icon} className="mt-0.5 text-muted-foreground" />
    <span className="min-w-0 flex-1">{children}</span>
  </p>
)

const isOwnPart = ({ phase }: PublicView, me: Seat | null) =>
  phase.type === 'main' && phase.turn.active === me

function Duel({ view, me, expansion }: PartProps) {
  if (expansion.table.type !== 'duel') return null
  const { settlers } = thingsOf(view)
  return (
    <div className="space-y-1.5">
      {me !== null && <Line icon="favour">{text.favours(expansion.table.favours[me])}</Line>}
      <Line icon="settlers">
        {text.settlers(
          view.roads.filter(seat => seat === SETTLERS).length,
          settlers.settlements.length
        )}
      </Line>
    </div>
  )
}

function Fair({ view, me, expansion }: PartProps) {
  if (expansion.table.type !== 'fair') return null
  const { prices } = expansion.table
  return (
    <div className="space-y-2">
      <section aria-label={text.prices}>
        <ul className="grid grid-cols-[repeat(auto-fit,minmax(2.6rem,1fr))] gap-1.5">
          {RESOURCE_VALUES.map(resource => (
            <li key={resource} className="grid justify-items-center gap-0.5">
              <ResourceSign resource={resource} />
              <span aria-hidden className="inline-flex items-center gap-0.5 font-bold">
                {prices[resource]}
                <Sign name="coin" className="size-3.5 text-muted-foreground" />
              </span>
              <span className="sr-only">{text.price(resource, prices[resource])}</span>
            </li>
          ))}
        </ul>
      </section>
      {me !== null && isOwnPart(view, me) && (
        <Line icon="coin">{text.deals(dealsLeft(view, me))}</Line>
      )}
    </div>
  )
}

function River({ names, expansion }: PartProps) {
  if (expansion.table.type !== 'river_mills') return null
  const { keeper } = expansion.table
  return <Line icon="bridge">{keeper === null ? text.noKeeper : text.keeperIs(names[keeper])}</Line>
}

/** How far the next point is, as small lanterns. */
function LanternRow({ have, each }: { have: number; each: number }) {
  return (
    <span aria-hidden className="flex">
      {Array.from({ length: each }, (_, index) => (
        <Sign
          key={index}
          name="lantern"
          className={cn('size-6', index < have % each ? 'text-gold-ink' : 'opacity-35')}
        />
      ))}
    </span>
  )
}

/** The last opened bids that the log still has. */
function lastBids(moves: PartProps['moves']): CaravanasEventBidsOpened | null {
  for (let index = moves.length - 1; index >= 0; index--)
    for (const event of moves[index].events)
      if (
        event.type === 'expansion' &&
        event.event.type === 'caravanas' &&
        event.event.event.type === 'bids_opened'
      )
        return event.event.event
  return null
}

function Lanterns({ view, names, me, moves, expansion }: PartProps) {
  if (expansion.table.type !== 'lanterns') return null
  const { lanterns, guide } = expansion.table
  const { phase } = view
  const bids =
    phase.type === 'expansion' &&
    phase.phase.type === 'caravanas' &&
    phase.phase.phase.type === 'bid'
      ? phase.phase.phase.bids
      : null
  const last = bids ? null : lastBids(moves)
  const each = lanternsForPoint(view)
  const rows = bids
    ? bids.map(({ seat, placed }) => ({
        seat,
        words: placed ? text.bidPlaced : text.bidMissing,
        isStrong: !placed,
      }))
    : (last?.counts ?? []).map((count, seat) => ({
        seat,
        words: text.bidCount(count),
        isStrong: last?.guide === seat,
      }))
  return (
    <div className="space-y-2">
      {me !== null && (
        <div>
          <LanternRow have={lanterns[me]} each={each} />
          <p className="text-sm">{text.ofLanterns(lanterns[me], each)}</p>
        </div>
      )}
      {rows.length === 0 ? (
        <Line icon="caravan">
          {guide === null ? text.noGuide : text.caravanGuide(names[guide])}
        </Line>
      ) : (
        <section>
          <h3 className="font-bold">{bids ? text.bids : text.lastBid}</h3>
          <ul className="text-sm">
            {rows.map(({ seat, words, isStrong }) => (
              <li key={seat} className="flex items-center gap-2 py-0.5">
                <Crest colour={view.players[seat].colour} seal className="h-5" />
                <span className="min-w-0 flex-1 truncate">{names[seat]}</span>
                <span className={cn(isStrong && 'font-bold')}>{words}</span>
              </li>
            ))}
          </ul>
          {last && last.guide !== null && (
            <p className="mt-1 flex flex-wrap items-center gap-x-1 text-sm">
              <span aria-hidden className="contents">
                {RESOURCE_VALUES.filter(resource => last.paid[resource] > 0).map(resource => (
                  <ResourceChip key={resource} resource={resource} count={last.paid[resource]} />
                ))}
              </span>
              <span>{text.paid(names[last.guide], t.game.resources(last.paid))}</span>
            </p>
          )}
        </section>
      )}
    </div>
  )
}

function Coast({ view, me }: PartProps) {
  const { raiders, riders } = thingsOf(view)
  const own = riders.filter(({ seat }) => seat === me).length
  return (
    <div className="space-y-1.5">
      <Line icon="raider">{text.raidedHexes(raiders.length)}</Line>
      {me !== null && <Line icon="rider">{text.ridersLeft(MOST.riders - own)}</Line>}
    </div>
  )
}

/** From one workshop to the other, and what it pays. */
function OrderLine({ view, order }: { view: PublicView; order: CaravanasOrder }) {
  const { origin, destination } = order
  const pay = payOf(view, order)
  return (
    <>
      <span aria-hidden className="flex items-center gap-1">
        <span className="min-w-0 flex-1 leading-tight">
          {text.workshop(origin)} → {text.workshop(destination)}
        </span>
        <span className="inline-flex shrink-0 items-center gap-0.5 font-bold">
          {pay}
          <Sign name="coin" className="size-3.5 text-muted-foreground" />
        </span>
      </span>
      <span className="sr-only">{text.order(origin, destination, pay)}</span>
    </>
  )
}

function Workshops({ view, me, expansion }: PartProps) {
  if (expansion.table.type !== 'workshops') return null
  const { open, closed, wagons } = expansion.table
  const wagon = me === null ? null : wagons[me]
  return (
    <div className="space-y-2">
      <section>
        <h3 className="font-bold">{text.orders}</h3>
        <ul className="text-sm">
          {open.map(order => (
            <li key={`${order.origin} ${order.destination}`} className="py-0.5">
              <OrderLine view={view} order={order} />
            </li>
          ))}
        </ul>
        <p className="text-sm text-muted-foreground">{text.closedOrders(closed)}</p>
      </section>
      {wagon && (
        <section>
          <h3 className="font-bold">{text.wagon(wagon.level)}</h3>
          <p className="text-sm">
            {text.strength(wagon.strength)}
            {wagon.load.length === 0 && `. ${text.emptyWagon}`}
          </p>
          <ul className="text-sm">
            {wagon.load.map(order => (
              <li key={`${order.origin} ${order.destination}`} className="py-0.5">
                <OrderLine view={view} order={order} />
              </li>
            ))}
          </ul>
          {wagon.joined.length > 0 && <Joined view={view} pairs={wagon.joined} />}
          {me !== null && isRound(view, wagon.joined) && (
            <p className="font-bold text-gold-ink">{text.round}</p>
          )}
        </section>
      )}
    </div>
  )
}

/** The workshops in a ring, with a line between those that are joined. */
function Joined({ view, pairs }: { view: PublicView; pairs: CaravanasOrder[] }) {
  const { length } = workshopsOf(view)
  const at = (id: number) => {
    const turn = (id / length) * 2 * Math.PI - Math.PI / 2
    return { x: 24 + 18 * Math.cos(turn), y: 24 + 18 * Math.sin(turn) }
  }
  return (
    <div className="mt-1 flex items-center gap-3 text-sm">
      <svg aria-hidden viewBox="0 0 48 48" className="size-12 shrink-0">
        {pairs.map(({ origin, destination }) => {
          const [a, b] = [at(origin), at(destination)]
          return (
            <path
              key={`${origin} ${destination}`}
              d={`M${a.x} ${a.y}L${b.x} ${b.y}`}
              className="stroke-gold-ink"
              strokeWidth="3"
            />
          )
        })}
        {Array.from({ length }, (_, id) => (
          <circle
            key={id}
            cx={at(id).x}
            cy={at(id).y}
            r="4.5"
            className="fill-raised stroke-quill"
            strokeWidth="1.5"
          />
        ))}
      </svg>
      <p>
        <span className="sr-only">{text.ownJoined}: </span>
        {pairs.map(({ origin, destination }) => text.pair(origin, destination)).join(' · ')}
      </p>
    </div>
  )
}

const TOTALS = [2, 3, 4, 5, 6, 8, 9, 10, 11, 12] as const satisfies DiscNumber[]

/** The chapter of the chronicles: what would turn the wheel, and what would happen then. */
function Chapter({ expansion, withHint }: Pick<PartProps, 'expansion'> & { withHint?: boolean }) {
  const { chronicles, event } = expansion
  if (!chronicles) return null
  const drawn = new Set(chapterOf(chronicles.drawn))
  const seen = TOTALS.filter(total => drawn.has(total))
  const next = t.caravanas.chronicle[chronicles.next]
  return (
    <section className="space-y-1.5 border-t border-line pt-2 first:border-0 first:pt-0">
      {event && (
        <p className="font-bold text-info">{text.happening(t.caravanas.chronicle[event].name)}</p>
      )}
      <div className="flex gap-3">
        <ChronicleCard event={chronicles.next} />
        <div className="min-w-0 flex-1">
          <p className="text-sm leading-4 text-muted-foreground">{text.nextTitle}</p>
          <h3 className="font-bold">{next.name}</h3>
          <p className="text-sm leading-snug text-muted-foreground">
            {aboutChronicle(chronicles.next, expansion.table.type)}
          </p>
        </div>
      </div>
      <p className="sr-only">
        {text.drawnChronicles(seen)}. {text.chapterHint}
      </p>
      <span aria-hidden className="flex flex-wrap gap-0.5">
        {TOTALS.map(total => (
          <NumberToken
            key={total}
            value={total}
            className={cn('block size-[22px]', !drawn.has(total) && 'opacity-30 grayscale')}
          />
        ))}
      </span>
      {withHint && (
        <p aria-hidden className="text-sm text-muted-foreground">
          {text.chapterHint}
        </p>
      )}
    </section>
  )
}

interface TitleProps {
  scenario: CaravanasView['table']['type']
  /** What must be in view also where the panel is low. */
  children: React.ReactNode
}

/** The emblem and the name of the scenario. In the sheet of a small screen the rules begin with them. */
const Title = ({ scenario, children }: TitleProps) => (
  <div className="flex items-center gap-2">
    <Emblem scenario={scenario} className="size-10" />
    <div className="min-w-0 text-sm leading-tight">
      <h2 className="font-sans text-base leading-tight font-bold">
        {t.caravanas.scenarios[scenario].name}
      </h2>
      {children}
    </div>
  </div>
)
