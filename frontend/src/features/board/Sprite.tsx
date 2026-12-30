import { memo, type CSSProperties } from 'react'
import { cn } from '@/lib/utils'
import { HEX_PX, shadowOf, sprite, type Density, type SpriteName } from '@/lib/art'
import type { Point } from './geometry'

/**
 * Size of a hexagon in the world's own pixels. The camera scales the world, so this number is
 * not a size on screen; at 160 the 1x files sit on whole pixels.
 */
export const UNIT = HEX_PX

/** Puts an absolute element of the world with its top left corner on a point of the board. */
export const boardStyle = ({ x, y }: Point): CSSProperties => ({ left: x * UNIT, top: y * UNIT })

interface SpriteProps {
  name: SpriteName
  /** The anchor, in W. */
  x: number
  y: number
  density: Density
}

/** One painted image with its anchor on a point of the board, and its shadow under it. */
export const Sprite = memo(function Sprite({ name, x, y, density }: SpriteProps) {
  const shadow = shadowOf(name)
  return (
    <>
      {shadow && <Picture name={shadow} x={x} y={y} density={density} />}
      <Picture name={name} x={x} y={y} density={density} />
    </>
  )
})

/** The image alone. */
export function Picture({ name, x, y, density, className }: SpriteProps & { className?: string }) {
  const { box, style } = sprite(name, density)
  const [left, top, right, bottom] = box
  return (
    <div
      data-sprite={name}
      className={cn('absolute', className)}
      style={{
        ...style,
        left: (x + left) * UNIT,
        top: (y + top) * UNIT,
        width: (right - left) * UNIT,
        height: (bottom - top) * UNIT,
      }}
    />
  )
}
