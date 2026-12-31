import { Icon } from '@/components/Icon'
import { pictureUrl, sprite, type IconName, type PictureName, type SpriteName } from '@/lib/art'
import type { CaravanasScenario, ChronicleEvent } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'

export type SignName = Extract<
  IconName,
  | 'coin'
  | 'lantern'
  | 'beacon'
  | 'favour'
  | 'mill'
  | 'bridge'
  | 'rider'
  | 'wagon'
  | 'order'
  | 'caravan'
  | 'bundle'
  | 'fair'
  | 'chronicle'
  | 'charter'
  | 'gift'
  | 'settlers'
  | 'harbour-guild'
  | 'seal-link'
  | 'wheel'
  | 'hand'
>

/** An icon of this expansion, in the colour of the text. Decorative: the word is next to it. */
export const Sign = ({ name, className }: { name: SignName; className?: string }) => (
  <Icon name={name} className={cn('size-5', className)} />
)

const code = (name: string) => name.replaceAll('_', '-')

/** The emblem of a scenario. For 40 px and more. */
export const Emblem = ({
  scenario,
  className,
}: {
  scenario: CaravanasScenario
  className?: string
}) => (
  <img
    src={pictureUrl(`scenarios/${code(scenario)}` as PictureName)}
    alt=""
    draggable={false}
    className={cn('art size-12 shrink-0', className)}
  />
)

/** A workshop as it stands on the board, for a list that names it. Decorative: the name is next to it. */
export function WorkshopPicture({ id, className }: { id: number; className?: string }) {
  const { size, style } = sprite(`caravanas/workshop-${id + 1}` as SpriteName, '2x')
  return (
    <span
      aria-hidden
      data-workshop={id}
      className={cn('art inline-block h-7 shrink-0', className)}
      style={{ aspectRatio: `${size[0]} / ${size[1]}`, ...style }}
    />
  )
}

/** `quiet` when nothing else happens. */
export const chroniclePicture = (event: ChronicleEvent | 'quiet') =>
  `cards/chronicle-${code(event)}` as PictureName

/** The card of an event of the chronicles, 2:3. */
export const ChronicleCard = ({
  event,
  className,
}: {
  event: ChronicleEvent
  className?: string
}) => (
  <img
    src={pictureUrl(chroniclePicture(event))}
    alt=""
    draggable={false}
    className={cn('art block aspect-2/3 w-10 shrink-0', className)}
  />
)
