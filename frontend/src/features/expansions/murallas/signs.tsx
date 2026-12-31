import { Icon } from '@/components/Icon'
import { PlainCard } from '@/features/game/hand/art'
import { pictureUrl, type IconName, type PictureName, type SpriteName } from '@/lib/art'
import type {
  Colour,
  MurallasActionCard,
  MurallasBranch,
  MurallasFace,
} from '@/lib/engine/contract'
import { cn } from '@/lib/utils'

export type SignName = IconName extends infer Name
  ? Name extends `murallas/${infer Own}`
    ? Own
    : never
  : never

/** An icon of this expansion, in the colour of the text. Decorative: the word is next to it. */
export const Sign = ({ name, className }: { name: SignName; className?: string }) => (
  <Icon name={`murallas/${name}`} className={cn('size-5', className)} />
)

const code = (name: string) => name.replaceAll('_', '-')

export const actionPicture = (card: MurallasActionCard) =>
  `murallas/action-${code(card)}` as PictureName
export const ActionPicture = ({
  card,
  className,
}: {
  card: MurallasActionCard
  className?: string
}) => <PlainCard name={actionPicture(card)} className={className} />

/** The painted medal of a landmark, or the laurel. For 32 px and more. */
export const Medal = ({
  name,
  className,
}: {
  name: MurallasBranch | 'laurel'
  className?: string
}) => (
  <img
    src={pictureUrl(`murallas/award-${name}`)}
    alt=""
    draggable={false}
    className={cn('art size-9 shrink-0', className)}
  />
)

export const faceSprite = (face: MurallasFace) => `murallas/die-${code(face)}` as SpriteName
export const DIE_FRAMES = [1, 2, 3].map(frame => `murallas/die-roll-${frame}` as SpriteName)

export const bannerSprite = (rank: number, ready: boolean, colour: Colour | 'selected') =>
  `murallas/banner-${rank}-${ready ? 'ready' : 'resting'}-${colour}` as SpriteName
