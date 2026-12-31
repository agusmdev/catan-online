import { useId, useState } from 'react'
import { GameIcon } from '@/components/GameIcon'
import { t } from '@/i18n/es'
import {
  CARD_KIND_VALUES,
  type CardKind,
  type DevelopmentCard,
  type LegalMoves,
  type Move,
  type PlayableCard,
  type SeatView,
} from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { isPicture, type PictureName } from '@/lib/art'
import { CardPicture, PlainCard } from '../hand/art'
import { kindsOf, ownCardsOf } from '../hand/kinds'
import { countOf } from '../hand/resources'
import { canPlay, heldCards, victoryCards } from '../hand/hand-state'
import { PlayCardDialog } from '../hand/PlayCardDialog'
import type { GameLayout } from '../screen/useLayout'

/** Cards drawn behind the first: enough to see that there are more. The number says how many. */
const BEHIND = 3

interface GroupProps {
  card: CardKind | DevelopmentCard | PictureName
  name: string
  /** Without it the card has no number: there is only this one. */
  count?: number
  /** Its place in the fan, from the middle. */
  at: number
  /** More kinds than five: where no name fits any more, on a phone, the sign takes its place. */
  isCrowded?: boolean
}

function Group({ card, name, count, at, isCrowded }: GroupProps) {
  const isResource = CARD_KIND_VALUES.some(kind => kind === card)
  const behind = Math.max(0, Math.min(BEHIND, (count ?? 1) - 1))
  return (
    <span
      aria-hidden
      className="t3-group block"
      style={{ '--at': at, paddingRight: `calc(${behind} * var(--peek))` } as React.CSSProperties}
    >
      {Array.from({ length: behind }, (_, index) => (
        <span
          key={index}
          data-enamel={isResource ? 'green' : 'plum'}
          className="t3-card t3-behind art"
          style={{ '--behind': behind - index } as React.CSSProperties}
        >
          <CardFace card={card} />
        </span>
      ))}
      <span
        data-enamel={isResource ? 'green' : 'plum'}
        className={cn(
          't3-card art relative',
          count === 0 && '[&>img]:opacity-30 [&>img]:grayscale'
        )}
      >
        <CardFace card={card} name={name} isCrowded={isCrowded} />
      </span>
      {count !== undefined && (
        <span
          className={cn(
            'surface-vellum absolute top-1.5 -left-1.5 grid h-7 min-w-7 place-items-center rounded-full border-[1.5px] border-quill px-1 text-base font-bold shadow-chip',
            count === 0 && 'border-line-strong text-faint'
          )}
        >
          {count}
        </span>
      )}
    </span>
  )
}

/** The name is real text on a band of the frame's enamel; no picture holds words. */
function CardFace({
  card,
  name,
  isCrowded,
}: Pick<GroupProps, 'card' | 'isCrowded'> & { name?: string }) {
  return (
    <>
      {isPicture(card) ? <PlainCard name={card} /> : <CardPicture card={card} />}
      {name && (
        <span className="t3-title text-sm leading-[1.1rem] tracking-tight">
          {isCrowded ? (
            <>
              <span className="@max-[34rem]:hidden">{name}</span>
              <GameIcon name={card as CardKind} className="ml-1 size-5 @min-[34rem]:hidden" />
            </>
          ) : (
            name
          )}
        </span>
      )}
    </>
  )
}

interface HandFanProps {
  view: SeatView
  legal: LegalMoves | null
  busy: boolean
  /** With the development cards. A phone has them behind the button "Cartas". */
  withDevelopments: boolean
  /** A piece goes on the board: the hand rests lower, with names, signs and numbers in view. */
  resting: boolean
  layout: GameLayout
  onMove: (move: Move) => void
  /** A resource card was touched: show what can be bought with it. */
  onAsk?: () => void
  /** A card of the expansion was touched. */
  onOwnCards?: () => void
  /** Over the hand, at its lower edge: the bar for placing a piece. */
  children?: React.ReactNode
}

/** The size of the cards, how far they turn, and how much of them stands behind the rail. */
const SHAPE: Record<GameLayout, string> = {
  column:
    'px-2 [--rest:46px] [@media(max-height:700px)]:[--rest:0px] [--sink:10px] [--arc:1px] [--card-least:54px] [--card-most:70px] md:[--card-most:92px] [--clear:0px] md:[--clear:1.75rem] [--fan:1.4deg] [--lift:16px] [--peek:3px]',
  side: '[--rest:0px] [--sink:clamp(6px,calc(300px_-_40vh),42px)] [--arc:1px] [--card-least:54px] [--card-most:80px] [--clear:1.75rem] [--fan:1.6deg] [--lift:48px] [--peek:4px]',
  wide: 'px-3 [--rest:calc(100%-22px)] [--name-up:14px] [--sink:40px] [--arc:1px] [--card-least:72px] [--card-most:94px] [--clear:3.25rem] [--fan:1.5deg] [--lift:54px] [--peek:5px]',
}

/**
 * My cards as I hold them: equal ones together, always in the same order, so that a hand of
 * twenty-five takes no more room than one of five. A card comes up when it is touched.
 */
export function HandFan({
  view,
  legal,
  busy,
  withDevelopments,
  resting,
  layout,
  onMove,
  onAsk,
  onOwnCards,
  children,
}: HandFanProps) {
  const text = t.hand.development
  const { resources } = view.own
  const id = useId()
  const isHidden = view.public.phase.type !== 'finished'
  const [chosen, setChosen] = useState<PlayableCard | null>(null)
  /** The card whose words are shown over the hand. */
  const [read, setRead] = useState<PlayableCard | 'victory_point' | null>(null)
  const held = withDevelopments ? heldCards(view, legal) : []
  const victory = withDevelopments ? victoryCards(view) : 0
  // The time ran out with the dialog open: forget it, or it would open again next turn.
  if (chosen && !canPlay(legal, chosen)) setChosen(null)

  const kinds = kindsOf(view.public)
  const own = (withDevelopments && ownCardsOf(view)) || []
  const total = kinds.length + held.length + own.length + (victory > 0 ? 1 : 0)
  const at = (index: number) => index - (total - 1) / 2
  const reading = held.find(({ card }) => card === read)
  const note =
    read === 'victory_point' && victory > 0
      ? { title: text.name('victory_point'), lines: [text.victory(victory, isHidden)] }
      : reading
        ? {
            title: text.name(reading.card),
            lines: [
              text.effect[reading.card],
              reading.reason ?? text.ready,
              ...(reading.playable && reading.bought > 0 ? [text.alsoNew(reading.bought)] : []),
            ],
          }
        : null
  const reads = (card: PlayableCard | 'victory_point') => ({
    onPointerEnter: (event: React.PointerEvent) => event.pointerType === 'mouse' && setRead(card),
    onPointerLeave: (event: React.PointerEvent) => event.pointerType === 'mouse' && setRead(null),
    onFocus: () => setRead(card),
    onBlur: () => setRead(null),
  })

  return (
    <div
      data-hand={view.seat}
      className={cn(
        '@container relative',
        SHAPE[layout],
        // As high as a hand of five kinds, because the bar for a piece counts on that room.
        kinds.length > 5 && layout === 'column' && '[--card-least:70px]'
      )}
    >
      <div
        data-resting={resting || undefined}
        inert={resting}
        style={{ '--kinds': total } as React.CSSProperties}
        className="t3-hand relative flex items-end justify-center"
      >
        <ul aria-label={t.hand.title} className="flex items-end">
          {kinds.map((resource, index) => (
            <li key={resource} data-card={resource} className="t3-solid relative">
              <span className="sr-only">{t.hand.held(resource, countOf(resources, resource))}</span>
              {/* A short way to the costs for the hand that is here already. "Construir" says it. */}
              <button
                type="button"
                tabIndex={-1}
                aria-hidden
                onClick={onAsk}
                className="block cursor-default text-left"
              >
                <Group
                  card={resource}
                  name={t.game.resource[resource]}
                  count={countOf(resources, resource)}
                  isCrowded={kinds.length > 5}
                  at={at(index)}
                />
              </button>
            </li>
          ))}
        </ul>
        {own.length > 0 && (
          <ul className="ml-(--clear) flex items-end">
            {own.map(({ id: key, name, picture, about }, index) => (
              <li key={key} className="t3-solid relative">
                <button
                  type="button"
                  aria-label={name}
                  aria-describedby={`${id}${key}`}
                  onClick={onOwnCards}
                  className="focus-ring block rounded-md text-left"
                >
                  <Group card={picture} name={name} at={at(kinds.length + index)} />
                </button>
                <span id={`${id}${key}`} className="sr-only">
                  {about}
                </span>
              </li>
            ))}
          </ul>
        )}
        {held.length + victory > 0 && (
          <ul aria-label={text.title} className="ml-(--clear) flex items-end">
            {held.map(({ card, count, playable, reason }, index) => (
              <li key={card} className="t3-solid relative">
                <button
                  type="button"
                  aria-label={text.playNamed(card)}
                  aria-disabled={!playable || busy}
                  aria-describedby={`${id}${card}`}
                  onClick={() => (playable && !busy ? setChosen(card) : setRead(card))}
                  className={cn(
                    'focus-ring block rounded-md text-left',
                    !playable && 'cursor-help'
                  )}
                  {...reads(card)}
                >
                  <Group
                    card={card}
                    name={text.name(card)}
                    count={count}
                    at={at(kinds.length + index)}
                  />
                </button>
                <span id={`${id}${card}`} className="sr-only">
                  {text.effect[card]} {reason}
                </span>
              </li>
            ))}
            {victory > 0 && (
              <li className="t3-solid relative">
                <button
                  type="button"
                  aria-label={text.copiesOf('victory_point', victory)}
                  aria-describedby={`${id}victory`}
                  onClick={() => setRead('victory_point')}
                  className="focus-ring block cursor-help rounded-md text-left"
                  {...reads('victory_point')}
                >
                  <Group
                    card="victory_point"
                    name={text.name('victory_point')}
                    count={victory}
                    at={at(total - 1)}
                  />
                </button>
                <span id={`${id}victory`} className="sr-only">
                  {text.victory(victory, isHidden)}
                </span>
              </li>
            )}
          </ul>
        )}
        {note && !chosen && (
          <div
            aria-hidden
            className="surface-vellum t3-sheet animate-fade-in pointer-events-none absolute right-0 bottom-[calc(100%+var(--lift)+1.2rem)] z-hud w-72 max-w-[calc(100vw-1.5rem)] px-3 py-2"
          >
            <p className="font-bold">{note.title}</p>
            {note.lines.map(line => (
              <p key={line} className="text-sm text-muted-foreground first-of-type:text-foreground">
                {line}
              </p>
            ))}
          </div>
        )}
        {chosen && legal && (
          <PlayCardDialog
            key={chosen}
            card={chosen}
            legal={legal}
            roadsLeft={view.public.players[view.seat].roads_left}
            busy={busy}
            onPlay={move => {
              setChosen(null)
              onMove(move)
            }}
            onClose={() => setChosen(null)}
          />
        )}
      </div>
      {/* Over the edge of the resting cards. */}
      <div className="absolute inset-x-0 bottom-(--rest)">{children}</div>
    </div>
  )
}
