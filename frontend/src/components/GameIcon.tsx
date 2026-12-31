import { Icon } from '@/components/Icon'
import { pictureUrl, type IconName } from '@/lib/art'
import { painting } from '@/lib/painting'
import { GOOD_VALUES, type CardKind, type Good, type Resource } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'

/** The painted signs, the same ones as on the cards and the ships. */
const SIGNS: Resource[] = ['wood', 'brick', 'wool', 'wheat', 'ore']

/** Words of the game that the icon sheet has under another name. */
const ICONS = {
  robber: 'robber',
  knight: 'knight',
  resource: 'hand',
  expansion: 'trade',
} satisfies Record<string, IconName>

/** What the icon sheet does not have, drawn like it: a 24 x 24 grid and a line of 2. */
const DRAWINGS = {
  road: <path d="M3.5 17 17 3.5 20.5 7 7 20.5Z" />,
  settlement: <path d="M4.5 20.5V11L12 4l7.5 7v9.5h-5V15h-5v5.5Z" />,
  city: (
    <>
      <path d="M2.5 20.5V12L7 8l4 4V6l5-3.5L21.5 6v14.5Z" />
      <path d="M11 12v8.5M15 9.5h2.5M15 14h2.5" />
    </>
  ),
  development: (
    <>
      <path d="M5 2.5h14v19H5z" />
      <path d="m12 7.5 1.5 3 3 1.5-3 1.5-1.5 3-1.5-3-3-1.5 3-1.5Z" fill="currentColor" />
    </>
  ),
} satisfies Record<string, React.ReactNode>

export type GameIconName = CardKind | keyof typeof ICONS | keyof typeof DRAWINGS

const isSign = (name: GameIconName): name is Resource => SIGNS.some(sign => sign === name)
const isGood = (name: GameIconName): name is Good => GOOD_VALUES.some(good => good === name)
const isIcon = (name: GameIconName): name is keyof typeof ICONS => name in ICONS

/** A thing of the game. Decorative: the text or the label next to it says the word. */
export function GameIcon({ name, className }: { name: GameIconName; className?: string }) {
  if (isSign(name)) {
    return (
      <img
        {...painting(`resources/${name}`, 128)}
        sizes="44px"
        alt=""
        draggable={false}
        className={cn('art size-5 shrink-0 object-contain', className)}
      />
    )
  }
  if (isGood(name)) {
    return (
      <img
        src={pictureUrl(`resources/${name}`)}
        alt=""
        draggable={false}
        className={cn('art size-5 shrink-0 object-contain', className)}
      />
    )
  }
  if (isIcon(name)) return <Icon name={ICONS[name]} className={className} />
  return (
    <svg
      aria-hidden
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinejoin="round"
      strokeLinecap="round"
      className={cn('size-5 shrink-0', className)}
    >
      {DRAWINGS[name]}
    </svg>
  )
}
