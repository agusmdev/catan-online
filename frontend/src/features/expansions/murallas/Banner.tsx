import { UNIT } from '@/features/board/Sprite'
import type { PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { bannerPlace } from './places'
import { BannerSign } from './signs'

/** One banner on its place of a hex of the flat board. */
export function Banner({
  view,
  hex,
  seat,
  rank,
  isChosen,
  className,
  signClassName,
  onGone,
}: {
  view: PublicView
  hex: number
  seat: number
  rank: number
  isChosen?: boolean
  className?: string
  signClassName?: string
  /** It leaves the board: when that has been seen. */
  onGone?: () => void
}) {
  const { x, y, width } = bannerPlace(view, hex, seat)
  const height = width * 1.25
  return (
    <span
      data-banner={onGone ? undefined : `${hex}-${seat}`}
      onAnimationEnd={onGone}
      className={cn('absolute top-0 left-0 block', className)}
      style={{
        transform: `translate(${(x - width / 2) * UNIT}px, ${(y - height / 2) * UNIT}px)`,
        width: width * UNIT,
        height: height * UNIT,
      }}
    >
      <BannerSign
        colour={view.players[seat].colour}
        rank={rank}
        isChosen={isChosen}
        className={cn('size-full', signClassName)}
      />
    </span>
  )
}
