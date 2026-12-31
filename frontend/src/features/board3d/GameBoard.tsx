import { Component, lazy, Suspense, useEffect, useState, type ReactNode } from 'react'
import { toast } from 'sonner'
import { Board, type BoardProps } from '@/features/board/Board'
import { partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import { giveUp, takeFrozenNote, useBoardView } from './level'
import { useStandIn } from './standIn'
import { ViewButton } from './ViewSetting'

/** Everything of three.js is behind this line: no other page downloads it. */
const Board3D = lazy(() => import('./Board3D'))

/**
 * The board of the game: the 3D table, or the flat board for a device that cannot draw it, when it
 * breaks, and for who prefers it. It also stands in while the table is slow to come and the player has
 * to act. What the player is doing lives around it, so nothing is lost when one takes the place of the
 * other.
 */
export function GameBoard(props: BoardProps) {
  const { drawn: chosen } = useBoardView()
  const { expansion } = props.view.public
  // An expansion whose pieces are not in 3D yet is played on the flat board, whatever was chosen.
  const { flat, Layer3D } = (expansion && partsOf(expansion)) ?? {}
  const isOnlyFlat = !!flat && !Layer3D
  const drawn = isOnlyFlat ? 'flat' : chosen
  const [isLaid, setLaid] = useState(false)
  const { stands, watch } = useStandIn(isLaid, props)
  const [reported, setReported] = useState(false)
  const fail = (why?: 'missing') => {
    const { failed, failedHint, missingHint } = t.board.view
    if (!reported) toast.info(failed, { description: why ? missingHint : failedHint })
    setReported(true)
    giveUp()
  }
  useEffect(() => {
    if (!takeFrozenNote()) return
    toast.info(t.board.view.lighter, { description: t.board.view.frozenHint })
  }, [])
  return (
    <div className={cn('relative size-full', props.className)}>
      {drawn === 'flat' ? (
        <Board {...props} className={undefined} />
      ) : (
        <Fallback onFail={fail}>
          <div className={cn('size-full', stands && 'invisible')} inert={stands}>
            <Suspense fallback={<Laying />}>
              <Board3D
                {...props}
                // Everything of the turn is on the flat board, once. Who plays there needs no opening.
                {...(stands && { opensBefore: null })}
                {...(stands && { ref: undefined, targets: undefined, quiet: undefined })}
                {...(stands && { selection: null, pending: null, children: undefined })}
                className={undefined}
                level={drawn}
                onLaid={setLaid}
                onFail={fail}
              />
            </Suspense>
          </div>
          {stands && (
            <div ref={watch} className="absolute inset-0">
              <Board {...props} className={undefined} />
            </div>
          )}
        </Fallback>
      )}
      {!isOnlyFlat && <ViewButton />}
    </div>
  )
}

const Laying = () => (
  <div role="status" className="grid size-full place-content-center text-muted-foreground">
    {t.board.view.loading}
  </div>
)

/** Any error of the 3D table, also a part that did not download, ends in the flat board. */
class Fallback extends Component<{ children: ReactNode; onFail: () => void }, { broken: boolean }> {
  state = { broken: false }
  static getDerivedStateFromError = () => ({ broken: true })
  componentDidCatch(error: unknown) {
    console.warn('board3d: the flat board goes on', error)
    this.props.onFail()
  }
  render() {
    return this.state.broken ? null : this.props.children
  }
}
