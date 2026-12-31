import {
  GOOD_VALUES,
  type Award,
  type CardKind,
  type DevelopmentCard,
  type Good,
  type Resource,
} from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { iconUrl, pictureUrl, type IconName, type PictureName } from '@/lib/art'
import { painting } from '@/lib/painting'

/** The only door to the art of the panels. No picture holds words: write the name next to it. */

const VICTORY_POINTS = [
  'cards/victory-point-fountain',
  'cards/victory-point-belfry',
  'cards/victory-point-bridge',
  'cards/victory-point-inn',
  'cards/victory-point-dovecote',
] as const satisfies PictureName[]

const CARDS = {
  wood: 'cards/wood',
  brick: 'cards/brick',
  wool: 'cards/wool',
  wheat: 'cards/wheat',
  ore: 'cards/ore',
  knight: 'cards/knight',
  road_building: 'cards/road-building',
  year_of_plenty: 'cards/year-of-plenty',
  monopoly: 'cards/monopoly',
} as const satisfies Record<Resource | Exclude<DevelopmentCard, 'victory_point'>, PictureName>

interface CardPictureProps {
  card: CardKind | DevelopmentCard
  /** Which of my victory point cards: the first always has the first picture. */
  copy?: number
  className?: string
}

const isGood = (card: CardKind | DevelopmentCard): card is Good =>
  GOOD_VALUES.some(good => good === card)

/** A card that is one drawing, without a painting in two sizes: those of an expansion. */
export const PlainCard = ({ name, className }: { name: PictureName; className?: string }) => (
  <img
    src={pictureUrl(name)}
    alt=""
    draggable={false}
    className={cn('art block aspect-2/3 w-full select-none', className)}
  />
)

/** The face of a card, 2:3, as wide as its container. */
export function CardPicture({ card, copy = 0, className }: CardPictureProps) {
  if (isGood(card)) return <PlainCard name={`murallas/good-${card}`} className={className} />
  const name = card === 'victory_point' ? VICTORY_POINTS[copy % VICTORY_POINTS.length] : CARDS[card]
  return (
    <img
      {...painting(name, 210)}
      // A card is at most this wide, also in a dialog.
      sizes="104px"
      alt=""
      draggable={false}
      className={cn('art block aspect-2/3 w-full select-none', className)}
    />
  )
}

const AWARDS = {
  longest_road: 'awards/longest-road',
  largest_army: 'awards/largest-army',
} as const satisfies Record<Award, PictureName>

export function AwardPicture({ award, className }: { award: Award; className?: string }) {
  return (
    <img
      {...painting(`${AWARDS[award]}-small`, 64)}
      sizes="44px"
      alt=""
      className={cn('art size-11 shrink-0', className)}
    />
  )
}

/** An icon in the colour of the text around it. Decorative: the word is next to it. */
export function SheetIcon({ name, className }: { name: IconName; className?: string }) {
  return (
    <svg aria-hidden viewBox="0 0 24 24" className={cn('size-5 shrink-0', className)}>
      <use href={iconUrl(name)} />
    </svg>
  )
}
