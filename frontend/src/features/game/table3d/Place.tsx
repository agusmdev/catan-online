import { PaintedIcon } from '@/components/PaintedPicture'
import { UserIcon } from 'lucide-react'
import { Crest, PlayerBand } from '@/components/Crest'
import { GameIcon } from '@/components/GameIcon'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { t } from '@/i18n/es'
import type { Who } from '@/i18n/es/status'
import type { PublicPlayer, View } from '@/lib/engine/contract'
import type { GamePlayer, Reaction } from '@/lib/socket/messages'
import type { Avatar } from '@/types/user'
import { cn } from '@/lib/utils'
import { SheetIcon } from '../hand/art'
import { ClockBadge } from '../status/ClockBadge'
import { clockText, useSecondsUntil, type ArrivedClocks } from '../status/clocks'
import { isBot, isOnTurn } from '../status/PlayerPlate'
import { pointsOf } from '../status/points'
import { ReactionBubble } from '../status/Reactions'
import { hasBaseExtras, hasDevelopments } from '@/features/expansions/registry'
import { hasSeatNote, SeatNote } from '../status/SeatNote'
import { AnswerSign, type Answer } from '../trade/OpenTrades'
import { CardBacks } from './CardBacks'

interface PlaceProps {
  view: View
  player: GamePlayer
  who: Who
  clocks: ArrivedClocks
  /** Points of my hidden cards: only for the reader's own place. */
  hiddenPoints?: number
  stopped?: boolean
  reaction?: Reaction | null
  /** What this player says to the open offer. */
  answer?: Answer | null
  /** The small one of a phone: every number is a tap away. */
  small?: boolean
  /** The plate is narrow: the short word for an answer. */
  brief?: boolean
  /** For who only watches: a small one with room for the whole name and for what goes on. */
  roomy?: boolean
  /** Where the tab with what goes on hangs over the scene, so that the board stays low. */
  hangs?: 'below' | 'beside'
  onOpen: () => void
}

function Stat({
  icon,
  value,
  label,
  award,
}: {
  icon: React.ReactNode
  value: number
  label: string
  /** The name of the award that this number holds. */
  award?: string | false
}) {
  return (
    <span
      className={cn(
        'inline-flex h-6 items-center gap-0.5 rounded-sm text-sm',
        award && 'art border border-ink bg-gold px-1 font-bold text-ink'
      )}
    >
      <span
        className={cn(
          'grid [&>svg]:size-4 [&>span]:size-[22px]',
          !award && 'text-muted-foreground'
        )}
      >
        {icon}
      </span>
      <span aria-hidden>{value}</span>
      <span className="sr-only">
        {label}. {award && `${award}.`}
      </span>
    </span>
  )
}

function Grace({ botAt, clocks }: { botAt: number; clocks: ArrivedClocks }) {
  const seconds = useSecondsUntil(botAt, clocks)
  return (
    <>
      <span aria-hidden>{t.status.player.botIn(clockText(seconds))}</span>
      <span className="sr-only">{t.status.player.botInLabel(t.status.clock.spoken(seconds))}</span>
    </>
  )
}

/** The one most urgent thing about this player, in one line that always has its room. */
function State({
  view,
  player,
  who,
  clocks,
  stopped,
  answer,
  small,
  brief = small,
  hangs,
}: Omit<PlaceProps, 'onOpen' | 'reaction' | 'hiddenPoints'>) {
  const text = t.status.player
  const { phase, must_act: mustAct } = view.public
  const { seat } = player
  if (stopped) return null
  if (phase.type === 'finished') {
    return phase.winner === seat ? (
      <span className="font-bold text-gold-ink">{text.winner}</span>
    ) : null
  }
  const isAway = player.type === 'person' && !player.connected
  if (isAway && player.control.type !== 'bot') {
    return (
      <span className="inline-flex min-w-0 items-center gap-1 font-bold text-link">
        <SheetIcon name="connection-lost" className="size-4" />
        {player.control.type === 'grace' ? (
          <Grace botAt={player.control.bot_at} clocks={clocks} />
        ) : (
          text.offline
        )}
      </span>
    )
  }
  // That a bot plays for somebody is news: no answer to an offer and no turn hides it.
  const isTakenOver = player.type === 'person' && isBot(player)
  if (answer && answer !== 'waiting') {
    return (
      <span className="inline-flex min-w-0 items-center gap-1 font-bold">
        {/* There is room for one sign, and the word says the answer. */}
        {isTakenOver ? (
          <>
            <SheetIcon name="bot" className="size-4" />
            <span className="sr-only">{text.botPlays}.</span>
          </>
        ) : (
          <AnswerSign answer={answer} />
        )}
        <span className="truncate">
          {brief && answer === 'proposes' ? t.trade.answers.proposesShort : t.trade.answers[answer]}
        </span>
      </span>
    )
  }
  const onTurn = isOnTurn(view.public, seat)
  const isWaitedFor = mustAct.includes(seat)
  const kind = isBot(player)
    ? {
        icon: <SheetIcon name="bot" className="size-4" />,
        word: player.type === 'bot' ? text.bot : text.botPlays,
      }
    : player.type === 'person' && player.player.is_guest && !small
      ? { icon: <UserIcon aria-hidden className="size-4 shrink-0" />, word: text.guest }
      : null
  // One word fits on a phone.
  const doing = (onTurn || isWaitedFor) && !(small && isTakenOver)
  // Beside the plate it would lie on a harbour for the whole game: gold says whose turn it is, and a
  // sign before the name that a bot plays. The words are for a screen reader.
  if (small && hangs === 'beside' && (onTurn || !isWaitedFor)) {
    return (
      <span className="sr-only">
        {doing && `${text.onTurn}. `}
        {kind?.word}
      </span>
    )
  }
  return (
    <>
      {doing && <span className="truncate font-bold">{onTurn ? text.onTurn : text.pending}</span>}
      {kind && !(small && doing) && (
        <span
          className={cn(
            'inline-flex min-w-0 items-center gap-1',
            isTakenOver ? 'font-bold' : 'text-muted-foreground'
          )}
        >
          {kind.icon}
          {/* Beside "Juega" and a clock the sign is enough for the eye. */}
          <span className={doing ? 'sr-only' : 'truncate'}>{kind.word}</span>
        </span>
      )}
      {/* The large clock beside the actions is mine. */}
      {isWaitedFor && !small && !who.me && <ClockBadge seat={seat} who={who} clocks={clocks} />}
    </>
  )
}

/**
 * One player at their side of the table: a board of oak with who they are, their cards from behind,
 * and what everybody may count. On their turn gold and candle light are round it.
 */
export function Place(props: PlaceProps) {
  const {
    view,
    player,
    who,
    hiddenPoints = 0,
    stopped,
    reaction,
    small = false,
    roomy = false,
    hangs,
    onOpen,
  } = props
  const text = t.status.player
  const { seat } = player
  const facts: PublicPlayer = view.public.players[seat]
  const isLit =
    !stopped &&
    (view.public.phase.type === 'finished'
      ? view.public.phase.winner === seat
      : isOnTurn(view.public, seat))
  const awards = {
    knight: view.public.largest_army === seat && t.game.award.largest_army,
    road: view.public.longest_road === seat && t.game.award.longest_road,
  }
  const shownPoints = pointsOf(view.public, seat)
  const points = (
    <p className="flex shrink-0 items-baseline font-display text-2xl leading-none text-gold-ink">
      <span aria-hidden>
        {shownPoints}
        {hiddenPoints > 0 && <span className="font-sans text-sm">+{hiddenPoints}</span>}
      </span>
      <span className="sr-only">
        {text.points(shownPoints)}
        {hiddenPoints > 0 && ` ${text.hiddenPoints(hiddenPoints)}`}.
      </span>
    </p>
  )
  const avatar = player.type === 'person' ? (player.player.avatar as Avatar) : undefined
  const hasExtras = hasBaseExtras(view.public)
  const hasCards = hasDevelopments(view.public)
  const knights = hasCards && (
    <Stat
      icon={small ? <SheetIcon name="knight" /> : <PaintedIcon name="knight" />}
      value={facts.played.knight}
      label={text.knights(facts.played.knight)}
      award={awards.knight}
    />
  )
  const route = hasExtras && (
    <Stat
      icon={small ? <GameIcon name="road" /> : <PaintedIcon name="road-length" />}
      value={facts.route_length}
      label={text.routeLength(facts.route_length)}
      award={awards.road}
    />
  )

  return (
    <section
      aria-label={who.name}
      data-plate={seat}
      aria-current={isLit || undefined}
      className={cn(
        'surface-table t3-oak t3-solid relative h-full',
        isLit && 't3-lit',
        small ? 'px-1.5 py-1' : 'px-3 py-2'
      )}
    >
      <PlayerBand colour={facts.colour} />
      {small ? (
        <>
          <div className={cn('flex items-center gap-1.5', roomy && 't3-who')}>
            <Crest seal colour={facts.colour} className="h-[24px]" />
            {hangs === 'beside' && player.type === 'person' && isBot(player) && (
              <SheetIcon name="bot" className="size-4 shrink-0" />
            )}
            <p
              className={cn(
                'min-w-0 flex-1 text-sm font-bold',
                roomy ? 't3-whole-name leading-tight wrap-anywhere' : 'truncate'
              )}
            >
              {who.name}
            </p>
            {points}
          </div>
          <div
            className={cn(
              't3-stats flex min-h-6 items-center justify-between *:gap-px *:px-0 *:text-xs *:tracking-tight [&_svg]:size-[0.8125rem]',
              hasSeatNote(view.public) && 'flex-wrap gap-x-1.5'
            )}
          >
            <Stat
              icon={<SheetIcon name="hand" />}
              value={facts.resource_cards}
              label={text.handCards(facts.resource_cards)}
            />
            {hasCards && (
              <Stat
                icon={<GameIcon name="development" />}
                value={facts.development_cards}
                label={text.development(facts.development_cards)}
              />
            )}
            {knights}
            {(awards.road || !awards.knight) && route}
            <SeatNote view={view.public} seat={seat} />
          </div>
          <div
            className={cn(
              'flex min-h-5 items-center gap-1 text-sm',
              hangs &&
                'surface-table absolute border border-ink px-2 pb-0.5 shadow-panel empty:hidden',
              hangs === 'below' &&
                'top-[calc(100%+4px)] left-0.5 max-w-[calc(100%-4px)] rounded-b-md border-t-0 px-1.5',
              hangs === 'beside' &&
                'has-[>.sr-only:only-child]:contents top-1.5 left-[calc(100%+3px)] w-max max-w-44 rounded-r-md border-l-0'
            )}
          >
            <State {...props} />
          </div>
        </>
      ) : (
        <>
          <div className="flex items-center gap-4">
            <span className="relative shrink-0">
              <PlayerAvatar name={who.name} avatar={avatar} className="block size-10" />
              <Crest colour={facts.colour} className="absolute -right-2.5 -bottom-1.5 h-[27px]" />
            </span>
            <div className="min-w-0 flex-1">
              <p className="leading-5 font-bold wrap-anywhere">{who.name}</p>
              <div className="flex h-6 items-center gap-2 text-sm">
                <State {...props} />
              </div>
            </div>
            {points}
          </div>
          <div className="mt-1.5 flex flex-wrap items-end justify-between gap-x-2">
            <span className="flex items-end gap-1.5">
              <CardBacks
                kind="resource"
                count={props.brief ? Math.min(4, facts.resource_cards) : facts.resource_cards}
              />
              <Count value={facts.resource_cards} label={text.handCards(facts.resource_cards)} />
            </span>
            {hasCards && (
              <span className="flex items-end gap-1.5">
                <CardBacks kind="development" count={Math.min(3, facts.development_cards)} />
                <Count
                  value={facts.development_cards}
                  label={text.development(facts.development_cards)}
                />
              </span>
            )}
            {knights}
            {route}
            <SeatNote view={view.public} seat={seat} />
          </div>
        </>
      )}
      <button
        type="button"
        aria-label={text.details(who.name)}
        onClick={onOpen}
        className="focus-ring absolute inset-0 rounded-lg transition-colors duration-press hover:bg-wash"
      />
      {reaction && !small && <ReactionBubble reaction={reaction} name={who.name} />}
    </section>
  )
}

function Count({ value, label }: { value: number; label: string }) {
  return (
    <span className="leading-6 font-bold">
      <span aria-hidden>{value}</span>
      <span className="sr-only">{label}.</span>
    </span>
  )
}

/** My own place on a small screen: crest and points on a tag beside the hand. */
export function OwnTag({
  view,
  who,
  hiddenPoints,
  onOpen,
}: {
  view: View
  who: Who & { seat: number }
  hiddenPoints: number
  onOpen: () => void
}) {
  const facts = view.public.players[who.seat]
  const shownPoints = pointsOf(view.public, who.seat)
  return (
    <button
      type="button"
      data-plate={who.seat}
      onClick={onOpen}
      className="surface-table t3-oak t3-solid focus-ring flex min-h-touch items-center gap-2 px-2.5 text-left"
    >
      <PlayerBand colour={facts.colour} />
      <Crest seal colour={facts.colour} className="h-[26px]" />
      <span className="font-bold">
        <span className="mr-1 font-display text-2xl leading-none text-gold-ink">
          {shownPoints + hiddenPoints}
        </span>
        {t.game.screen.points(shownPoints + hiddenPoints)}
      </span>
      {view.public.largest_army === who.seat && (
        <SheetIcon name="knight" className="size-4.5 text-gold-ink" />
      )}
      {view.public.longest_road === who.seat && (
        <GameIcon name="road" className="size-4.5 text-gold-ink" />
      )}
    </button>
  )
}
