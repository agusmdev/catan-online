import type { DevelopmentCard, Resource } from '@/lib/engine/contract'
import type { PictureName } from '@/lib/art'
import { painting } from '@/lib/painting'
import { cn } from '@/lib/utils'

/** `development` and `back` are the backs of the two decks. */
export type CardKind = Resource | DevelopmentCard | 'development' | 'back'

const PICTURE: Record<CardKind, PictureName> = {
  wood: 'cards/wood',
  brick: 'cards/brick',
  wool: 'cards/wool',
  wheat: 'cards/wheat',
  ore: 'cards/ore',
  knight: 'cards/knight',
  road_building: 'cards/road-building',
  year_of_plenty: 'cards/year-of-plenty',
  monopoly: 'cards/monopoly',
  victory_point: 'cards/victory-point-fountain',
  development: 'cards/back-development',
  back: 'cards/back-resource',
}

interface CardFaceProps {
  kind: CardKind
  /** Under the picture, because no picture holds words. */
  name: string
  /** Another picture of the same kind: there are five of the victory point. */
  picture?: PictureName
  /** How many there are, on the picture. */
  count?: number
  /** For the picture alone, without the name. */
  pictureClassName?: string
  className?: string
}

/** A painted card, 2:3, and its name. It dims at night like the board. */
export function CardFace({
  kind,
  name,
  picture = PICTURE[kind],
  count,
  pictureClassName,
  className,
}: CardFaceProps) {
  return (
    <span className={cn('block', className)}>
      <span className={cn('relative mx-auto block', pictureClassName)}>
        <img
          {...painting(picture, 210)}
          sizes="112px"
          alt=""
          width={210}
          height={315}
          draggable={false}
          className="art block h-auto w-full rounded-md shadow-chip in-disabled:opacity-45 in-disabled:shadow-none in-disabled:grayscale"
        />
        {/* Not in the top left corner: the sign of the card is there. */}
        {count !== undefined && (
          <span className="surface-vellum absolute right-0.5 bottom-0.5 grid h-6 min-w-6 place-items-center rounded-full border-[1.5px] border-quill px-1 text-sm font-bold">
            {count}
          </span>
        )}
      </span>
      <span className="mt-0.5 block px-1 text-center text-xs font-bold tracking-tight">{name}</span>
    </span>
  )
}

export interface HandCard {
  kind: CardKind
  name: string
  count: number
  /** What a screen reader says: "3 de madera". */
  label: string
}

interface CardFanProps {
  label: string
  cards: HandCard[]
  /** Kinds that are chosen: they stand up from the fan. */
  selected?: CardKind[]
  disabled?: boolean
  onPick: (kind: CardKind) => void
  className?: string
}

const TILT = 2.5

/**
 * A hand of cards, one stack for each kind, held like a fan. `--card` is the width of a card, in
 * px: with large text the pictures stay, the names grow and the stacks take a second line.
 */
export function CardFan({
  label,
  cards,
  selected = [],
  disabled = false,
  onPick,
  className,
}: CardFanProps) {
  const middle = (cards.length - 1) / 2
  return (
    <ul
      aria-label={label}
      className={cn(
        'flex flex-wrap justify-center gap-y-3 pt-1 pl-1.5 [--card:60px] sm:[--card:76px]',
        className
      )}
    >
      {cards.map((card, index) => {
        const offset = index - middle
        const isSelected = selected.includes(card.kind)
        return (
          <li
            key={card.kind}
            className="-ml-1.5 min-w-(--card) hover:z-piece"
            style={{ transform: `translateY(${offset * offset}px) rotate(${offset * TILT}deg)` }}
          >
            <button
              type="button"
              disabled={disabled || card.count === 0}
              aria-pressed={isSelected}
              aria-label={card.label}
              onClick={() => onPick(card.kind)}
              className={cn(
                'focus-ring block w-full rounded-md transition-transform duration-quick ease-out',
                'pointer-fine:not-disabled:hover:-translate-y-1.5 not-disabled:active:-translate-y-0.5',
                isSelected && '-translate-y-3 pointer-fine:not-disabled:hover:-translate-y-3'
              )}
            >
              <CardFace
                kind={card.kind}
                name={card.name}
                count={card.count}
                pictureClassName={cn(
                  'w-(--card) rounded-md',
                  isSelected && 'outline-3 outline-gold'
                )}
              />
            </button>
          </li>
        )
      })}
    </ul>
  )
}
