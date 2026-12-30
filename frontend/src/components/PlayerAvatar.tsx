import type { Colour } from '@/lib/engine/contract'
import type { Avatar } from '@/types/user'
import { Crest } from '@/components/Crest'
import { isPaintedAvatar, PaintedAvatar } from '@/components/PaintedPicture'
import { cn } from '@/lib/utils'

/** The frame of a portrait, by the colour of its player. */
export const FRAME: Record<Colour, string> = {
  blue: 'border-player-blue',
  red: 'border-player-red',
  orange: 'border-player-orange',
  white: 'border-player-white',
  green: 'border-player-green',
  brown: 'border-player-brown',
}

interface PlayerAvatarProps {
  name: string
  /** Their colour in this game. Without it, a plain frame. */
  colour?: Colour
  /** The picture they chose. Without it, the first letter of the name. */
  avatar?: Avatar
  /** For more than 48 px: the sharp sheet. */
  large?: boolean
  className?: string
}

/** The player's picture (or initial) in a painted frame, with the crest on its corner. The name goes next to it. */
export function PlayerAvatar({
  name,
  colour,
  avatar,
  large = false,
  className,
}: PlayerAvatarProps) {
  // The key comes from the server: a newer one than this page knows shows the letter.
  return (
    <span aria-hidden className={cn('relative inline-block size-12 shrink-0', className)}>
      <span
        className={cn(
          'art grid size-full place-items-center overflow-clip rounded-md border-4 bg-desert text-ink outline-2 -outline-offset-1 outline-quill',
          colour ? FRAME[colour] : 'border-gold'
        )}
      >
        {avatar && isPaintedAvatar(avatar) ? (
          <PaintedAvatar large={large} name={avatar} className="size-full" />
        ) : (
          <span className="font-display text-xl leading-none">{name.charAt(0).toUpperCase()}</span>
        )}
      </span>
      {colour && <Crest seal colour={colour} className="absolute -right-2 -bottom-2 h-[28px]" />}
    </span>
  )
}
