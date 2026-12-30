import { useSyncExternalStore } from 'react'
import { MaximizeIcon, MinusIcon, PlusIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { Camera, Insets } from './camera'

const STEP = 1.6

interface ZoomControlsProps {
  camera: Pick<Camera, 'subscribe' | 'getStatus' | 'zoomBy' | 'showAll'>
  insets: Insets
}

export function ZoomControls({ camera, insets }: ZoomControlsProps) {
  const { fitted, closest } = useSyncExternalStore(
    camera.subscribe,
    camera.getStatus,
    camera.getStatus
  )
  const controls = [
    { label: t.board.zoom.in, Icon: PlusIcon, off: closest, act: () => camera.zoomBy(STEP) },
    {
      label: t.board.zoom.out,
      Icon: MinusIcon,
      off: fitted,
      act: () => camera.zoomBy(1 / STEP),
      fine: true,
    },
    { label: t.board.zoom.all, Icon: MaximizeIcon, off: fitted, act: () => camera.showAll() },
  ]
  return (
    <div
      role="group"
      aria-label={t.board.zoom.label}
      data-board-tools="zoom"
      // Under a finger every pixel of the board counts: only what helps now is there, and the first
      // button keeps its place when another comes. Two fingers, or the whole board, do for "out".
      className="absolute z-hud flex flex-col gap-2 pointer-coarse:flex-col-reverse"
      style={{ right: (insets.right ?? 0) + 12, bottom: (insets.bottom ?? 0) + 12 }}
    >
      {controls.map(({ label, Icon, off, act, fine }) => (
        // Not `disabled`: a button that turns itself off would lose the keyboard focus.
        <Button
          key={label}
          type="button"
          size="icon"
          variant="secondary"
          aria-label={label}
          aria-disabled={off}
          onClick={off ? undefined : act}
          className={cn(
            'aria-disabled:cursor-default pointer-coarse:aria-disabled:hidden aria-disabled:text-faint aria-disabled:hover:border-line-strong aria-disabled:hover:bg-raised',
            fine && 'pointer-coarse:hidden'
          )}
        >
          <Icon aria-hidden />
        </Button>
      ))}
    </div>
  )
}
