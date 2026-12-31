import { memo, useId, useLayoutEffect, useRef } from 'react'
import { t } from '@/i18n/es'
import type { Board, PublicView } from '@/lib/engine/contract'
import { sameTarget, type BoardTarget } from '@/features/board/aim'
import { inReadingOrder, useTabStop } from '@/features/board/arrows'
import { layoutOf, placeKey } from '@/features/board/geometry'
import { targetName, placesLabel } from '@/features/board/names'
import type { TableCamera } from './camera'
import { placeHeight, worldOf } from './world'

const KINDS = ['settlement', 'city', 'road', 'robber'] as const
/** Size of the control in widths of a hexagon, as on the flat board. */
const CONTROL = { corner: 0.5, edge: 0.44, hex: 0.8 }

interface ButtonsProps {
  board: Board
  targets: readonly BoardTarget[]
  selection: BoardTarget | null
  camera: TableCamera
  /** Only in a game with an expansion, which names its own pieces. */
  expanded: PublicView | null
}

/**
 * The offered places as real buttons over the picture, with the names, the groups and the order of
 * the flat board: from the far side to the near one, left to right. Keys: features/board/arrows.ts.
 */
export const Buttons = memo(function Buttons({
  board,
  targets,
  selection,
  camera,
  expanded,
}: ButtonsProps) {
  const layer = useRef<HTMLDivElement>(null)
  const hint = useId()
  const { stopOf, handlers } = useTabStop(selection)
  useLayoutEffect(() => {
    const { placeSpot } = worldOf(board)
    const places = new Map(targets.map(target => [placeKey(target), target]))
    const buttons = [...(layer.current?.querySelectorAll<HTMLElement>('[data-target]') ?? [])]
    const follow = () => {
      for (const button of buttons) {
        const target = places.get(button.dataset.target ?? '')
        if (!target) continue
        const { x, y, w } = camera.toScreen(placeSpot(target), placeHeight(target))
        const size = CONTROL[target.at] * w
        button.style.width = button.style.height = `${size}px`
        button.style.transform = `translate(${x - size / 2}px, ${y - size / 2}px)`
      }
    }
    follow()
    return camera.onMove(follow)
  }, [board, camera, targets])

  return (
    <div ref={layer}>
      {[...new Set([...KINDS, ...targets.map(({ as }) => as)])].map(kind => {
        const offered = inReadingOrder(
          layoutOf(board),
          targets.filter(target => target.as === kind)
        )
        if (offered.length === 0) return null
        const stop = stopOf(offered)
        return (
          <div
            key={kind}
            role="group"
            aria-label={placesLabel(expanded, kind)}
            aria-describedby={hint}
            {...handlers}
          >
            {offered.map(target => (
              <button
                key={placeKey(target)}
                type="button"
                data-target={placeKey(target)}
                aria-label={targetName(board, target)}
                aria-pressed={sameTarget(target, selection)}
                tabIndex={target === stop ? 0 : -1}
                className="absolute top-0 left-0 cursor-pointer rounded-full outline-none focus-visible:shadow-[0_0_0_2px_var(--color-ink),0_0_0_5px_var(--color-gold),0_0_0_7px_var(--color-ink)]"
              />
            ))}
          </div>
        )
      })}
      <p id={hint} hidden>
        {t.board.placesHint}
      </p>
    </div>
  )
})
