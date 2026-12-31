import { Icon } from '@/components/Icon'
import { PaintedIcon } from '@/components/PaintedPicture'
import { PaintedCard } from '@/features/game/hand/art'
import { pictureUrl, type IconName } from '@/lib/art'
import type { Colour, MurallasCard, MurallasQuarter } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'

type SignName = IconName extends infer Name
  ? Name extends `murallas/${infer Own}`
    ? Own
    : never
  : never

/** An icon of this expansion, in the colour of the text. Decorative: the word is next to it. */
export const Sign = ({ name, className }: { name: SignName; className?: string }) => (
  <Icon name={`murallas/${name}`} className={cn('size-5', className)} />
)

export const EdictPicture = ({ card, className }: { card: MurallasCard; className?: string }) => (
  <PaintedCard name={`cards/murallas/${card.replaceAll('_', '-')}`} className={className} />
)

/** The painted medal of a landmark, or the laurel. For 32 px and more. */
export const Medal = ({
  name,
  className,
}: {
  name: MurallasQuarter | 'laurel'
  className?: string
}) => (
  <img
    src={pictureUrl(`murallas/award-${name}`)}
    alt=""
    draggable={false}
    className={cn('art size-9 shrink-0', className)}
  />
)

/** A trowel, an awning and a horn, on a field of 24 by 24. */
const DRAWING: Record<MurallasQuarter, React.ReactNode> = {
  works: (
    <>
      <path d="M4.5 5.5 15 9.2 9.2 15z" fill="currentColor" />
      <path d="m12.6 12.6 2.6 2.6" strokeWidth="2" />
      <path d="m15.8 15.8 3.4 3.4" strokeWidth="4" />
    </>
  ),
  fair: (
    <>
      <path d="M6 12v7.5M18 12v7.5M6 16.5h12" strokeWidth="2" />
      <path
        d="M5.5 4.5h13l1.8 6a2.1 2.1 0 0 1-4.1.4 2.1 2.1 0 0 1-4.2 0 2.1 2.1 0 0 1-4.2 0 2.1 2.1 0 0 1-4.1-.4z"
        fill="currentColor"
      />
    </>
  ),
  watch: (
    <>
      <path
        d="M19.5 4.5c-.6 7.6-5 12.6-12.3 13.2l-2.4-1.5.6-2.8c5.6-.4 8.1-3.3 8.6-8.2z"
        fill="currentColor"
      />
      <path d="M8.2 13.2v4.4M12.6 10.8l2.4 3.2" className="stroke-(--field)" strokeWidth="1.6" />
    </>
  ),
}
const FIELD: Record<MurallasQuarter, string> = {
  works: '[--field:var(--color-brick)] text-on-brick',
  fair: '[--field:var(--color-gold)] text-ink',
  watch: '[--field:var(--color-ore)] text-on-ore',
}
/** By its outline too: a square, a round and a shield. */
const SHAPE: Record<MurallasQuarter, string> = {
  works: 'M2.5 2.5h19v19h-19z',
  fair: 'M12 1.5a10.5 10.5 0 1 0 .01 0z',
  watch: 'M2.5 2h19v10.5c0 5-4 8-9.5 10-5.5-2-9.5-5-9.5-10z',
}

/** The sign of a quarter on the flat board, where a painted one would be too small. */
export const QuarterSign = ({
  quarter,
  className,
}: {
  quarter: MurallasQuarter
  className?: string
}) => (
  <svg
    aria-hidden
    viewBox="0 0 24 24"
    fill="none"
    strokeLinecap="round"
    strokeLinejoin="round"
    className={cn('art shrink-0', FIELD[quarter], className)}
  >
    <path d={SHAPE[quarter]} strokeWidth="1.5" className="fill-(--field) stroke-ink" />
    <g stroke="currentColor" transform="translate(3 2.5) scale(.75)">
      {DRAWING[quarter]}
    </g>
  </svg>
)

/** A quarter as a painted thing, for a panel. Closed, it is pale. */
export const QuarterPicture = ({
  quarter,
  closed = false,
  className,
}: {
  quarter: MurallasQuarter
  closed?: boolean
  className?: string
}) => (
  <PaintedIcon
    name={`murallas/${quarter}`}
    className={cn('size-7', closed && 'opacity-60 grayscale', className)}
  />
)

const CLOTH: Record<Colour, string> = {
  blue: 'fill-player-blue text-on-player-blue',
  red: 'fill-player-red text-on-player-red',
  orange: 'fill-player-orange text-on-player-orange',
  white: 'fill-player-white text-on-player-white',
  green: 'fill-player-green text-on-player-green',
  brown: 'fill-player-brown text-on-player-brown',
}
/** The marks of `Crest`, along the head of the cloth. */
const MARK: Record<Colour, React.ReactNode> = {
  blue: <path d="M10 6v6M16 6v6M22 6v6" strokeWidth="2.6" />,
  red: <path d="M8 9h16" strokeWidth="3" />,
  orange: <path d="m10 12 6-5 6 5" strokeWidth="2.6" />,
  white: <path d="M10 9h.01M16 9h.01M22 9h.01" strokeWidth="4" strokeLinecap="round" />,
  green: <path d="m16 4.5 5 4.5-5 4.5-5-4.5z" fill="currentColor" stroke="none" />,
  brown: <path d="m12 5.5 8 7m0-7-8 7" strokeWidth="2.6" />,
}

/** A banner with the colour and the mark of its owner, and its rank as a number. 4 by 5. */
export const BannerSign = ({
  colour,
  rank,
  isChosen = false,
  className,
}: {
  colour: Colour
  rank: number
  /** With a gold edge. */
  isChosen?: boolean
  className?: string
}) => (
  <svg aria-hidden viewBox="0 0 32 40" className={cn('art shrink-0', CLOTH[colour], className)}>
    <path
      d="M3 3h26v34l-13-6-13 6z"
      strokeWidth={isChosen ? 5 : 3}
      strokeLinejoin="round"
      className={isChosen ? 'stroke-gold' : 'stroke-ink'}
    />
    <g fill="none" stroke="currentColor">
      {MARK[colour]}
    </g>
    <text
      x="16"
      y="29.5"
      textAnchor="middle"
      className="fill-current font-sans text-[17px] font-bold"
      stroke="none"
    >
      {rank}
    </text>
  </svg>
)
