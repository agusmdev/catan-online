import type { ReactNode } from 'react'
import type { Point } from '@/features/board/geometry'
import { boardStyle, UNIT } from '@/features/board/Sprite'
import { BOARD_ART } from '@/lib/art'

const [x, y, size] = BOARD_ART.voyages.plaque

/** A small sign on the plaque of a village or a grove. */
export function SignOnHex({ centre, children }: { centre: Point; children: ReactNode }) {
  const corner = { x: centre.x + x - size / 2, y: centre.y + y - size / 2 }
  return (
    <div
      className="absolute"
      style={{ ...boardStyle(corner), width: size * UNIT, height: size * UNIT }}
    >
      {children}
    </div>
  )
}
