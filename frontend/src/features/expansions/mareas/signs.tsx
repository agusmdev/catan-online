import { Icon } from '@/components/Icon'
import type { IconName } from '@/lib/art'

type SignName = Extract<IconName, `mareas/${string}`> extends `mareas/${infer Name}` ? Name : never

/** An icon of Mareas, in the colour of the text. Decorative: the word is next to it. */
export const Sign = ({ name, className }: { name: SignName; className?: string }) => (
  <Icon name={`mareas/${name}`} className={className} />
)

/** For the rows of what can be built. */
export const ShipSign = ({ className }: { className?: string }) => (
  <Sign name="ship" className={className} />
)

export const FortSign = ({ className }: { className?: string }) => (
  <Sign name="lair" className={className} />
)
