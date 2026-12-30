import type { Colour } from '@/lib/engine/contract'
import { PaintedPicture } from '@/components/PaintedPicture'
import { t } from '@/i18n/es'
import { paintedCrest } from '@/lib/art3d'
import { cn } from '@/lib/utils'

const FIELD: Record<Colour, string> = {
  blue: 'fill-player-blue text-on-player-blue',
  red: 'fill-player-red text-on-player-red',
  orange: 'fill-player-orange text-on-player-orange',
  white: 'fill-player-white text-on-player-white',
  green: 'fill-player-green text-on-player-green',
  brown: 'fill-player-brown text-on-player-brown',
}

interface CrestProps {
  colour: Colour
  /** The round form. Use it below 32 px: its mark is larger. */
  seal?: boolean
  /** Leave out when the player's name is next to it. */
  labelled?: boolean
  className?: string
}

/** The sign of a player: colour and mark together, wherever the player appears. */
export function Crest({ colour, seal = false, labelled = false, className }: CrestProps) {
  return (
    <PaintedPicture
      picture={paintedCrest(colour, seal)}
      label={labelled ? t.design.parts.player[colour] : undefined}
      className={cn('aspect-square h-8 w-auto shrink-0', className)}
    />
  )
}

const BAND: Record<Colour, string> = {
  blue: 'bg-player-blue',
  red: 'bg-player-red',
  orange: 'bg-player-orange',
  white: 'bg-player-white',
  green: 'bg-player-green',
  brown: 'bg-player-brown',
}

/**
 * The player's colour painted along the upper rim of their plate, as full as on their pieces. It lies
 * on the rim, so it takes no room. The plate is `relative`, and has the crest too.
 */
export const PlayerBand = ({ colour }: { colour: Colour }) => (
  <span aria-hidden data-band={colour} className={cn('player-band art', BAND[colour])} />
)

/** The mark of each colour on roads and on the player's edge: bars, line, chevrons, dots, diamonds, crosses. */
const ROAD_MARK: Record<Colour, React.ReactNode> = {
  blue: <path d="M10 1v10M20 1v10M30 1v10M40 1v10M50 1v10" strokeWidth="3" />,
  red: <path d="M3 6h54" strokeWidth="2.5" />,
  orange: (
    <path
      d="m7 2.5 4 3.5-4 3.5M18 2.5l4 3.5-4 3.5M29 2.5l4 3.5-4 3.5M40 2.5l4 3.5-4 3.5M51 2.5l4 3.5-4 3.5"
      strokeWidth="2.2"
    />
  ),
  white: (
    <path
      d="M8 6h.01M19 6h.01M30 6h.01M41 6h.01M52 6h.01"
      strokeWidth="4.5"
      strokeLinecap="round"
    />
  ),
  green: (
    <path
      d="m8 2.5 3.5 3.5L8 9.5 4.5 6zM19 2.5l3.5 3.5-3.5 3.5-3.5-3.5zM30 2.5l3.5 3.5-3.5 3.5-3.5-3.5zM41 2.5l3.5 3.5-3.5 3.5-3.5-3.5zM52 2.5l3.5 3.5-3.5 3.5-3.5-3.5z"
      fill="currentColor"
      stroke="none"
    />
  ),
  brown: (
    <path
      d="m5 3 6 6m0-6-6 6M16 3l6 6m0-6-6 6M27 3l6 6m0-6-6 6M38 3l6 6m0-6-6 6M49 3l6 6m0-6-6 6"
      strokeWidth="2"
    />
  ),
}

export function RoadPattern({ colour, className }: { colour: Colour; className?: string }) {
  return (
    <svg
      aria-hidden
      viewBox="0 0 60 12"
      fill="none"
      className={cn('art h-[12px] w-[60px] shrink-0', FIELD[colour], className)}
    >
      <rect
        x="1"
        y="1"
        width="58"
        height="10"
        rx="1.5"
        className="stroke-quill"
        strokeWidth="1.5"
      />
      <g stroke="currentColor">{ROAD_MARK[colour]}</g>
    </svg>
  )
}
