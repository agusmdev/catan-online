import {
  PAINTED_AVATARS,
  paintedAvatar,
  paintedIcon,
  type PaintedAvatar as AvatarName,
  type PaintedIcon as IconName,
  type PaintedPicture as Picture,
} from '@/lib/art3d'
import { cn } from '@/lib/utils'

interface PaintedPictureProps {
  picture: Picture
  /** What a screen reader says. Leave it out when a word next to it says the same. */
  label?: string
  className?: string
}

/** One picture of the painted sheets, at any size. It dims with the page at night. */
export function PaintedPicture({ picture, label, className }: PaintedPictureProps) {
  return (
    <span
      {...(label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true })}
      style={picture.style}
      className={cn('art inline-block bg-no-repeat align-top', className)}
    />
  )
}

export const isPaintedAvatar = (key: string): key is AvatarName =>
  PAINTED_AVATARS.some(name => name === key)

/** A portrait. `large` for more than 48 px. */
export function PaintedAvatar({
  name,
  large = false,
  ...props
}: Omit<PaintedPictureProps, 'picture'> & { name: AvatarName; large?: boolean }) {
  return <PaintedPicture picture={paintedAvatar(name, !large)} {...props} />
}

/** A thing of the game as a painted object, for 20 to 48 px: assets/src3d/icons/README.md. */
export function PaintedIcon({
  name,
  className,
  ...props
}: Omit<PaintedPictureProps, 'picture'> & { name: IconName }) {
  return (
    <PaintedPicture
      picture={paintedIcon(name)}
      className={cn('size-8 shrink-0', className)}
      {...props}
    />
  )
}
