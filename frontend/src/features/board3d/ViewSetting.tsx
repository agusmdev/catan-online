import { useState } from 'react'
import { BoxIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import { useHydrated } from '@/hooks/useHydrated'
import { t } from '@/i18n/es'
import { BOARD_VIEWS } from '@/types/board-view'
import { setBoardView, useBoardView } from './level'

/** How the board is drawn: the 3D levels, the flat board, or what suits this device. */
export function ViewSetting() {
  const { choice, drawn } = useBoardView()
  const hydrated = useHydrated()
  const texts = t.board.view
  return (
    <fieldset disabled={!hydrated} className="grid gap-1.5">
      <legend className="sr-only">{texts.label}</legend>
      {BOARD_VIEWS.map(view => (
        <label
          key={view}
          className="grid min-h-touch cursor-pointer grid-cols-[auto_1fr] items-center gap-x-3 rounded-md border border-line-strong px-3 py-2 transition-colors duration-press hover:bg-wash has-checked:border-2 has-checked:border-foreground has-checked:bg-raised has-focus-visible:outline-3 has-focus-visible:outline-ring"
        >
          <input
            type="radio"
            name="board-view"
            value={view}
            checked={hydrated && choice === view}
            onChange={() => setBoardView(view)}
            className="size-4.5 accent-vermilion"
          />
          <span className="font-bold">
            {texts.options[view]}
            {view === 'auto' && choice === 'auto' && hydrated && `: ${texts.options[drawn]}`}
          </span>
          <span className="col-start-2 text-sm text-muted-foreground">{texts.hints[view]}</span>
        </label>
      ))}
    </fieldset>
  )
}

/** The way to the setting from the board itself, for whoever finds in a game that it is slow. */
export function ViewButton() {
  const [open, setOpen] = useState(false)
  return (
    <>
      <Button
        type="button"
        size="icon"
        variant="secondary"
        aria-label={t.board.view.open}
        data-board-tools="view"
        className="absolute top-3 right-3 z-hud"
        onClick={() => setOpen(true)}
      >
        <BoxIcon aria-hidden />
      </Button>
      <Sheet open={open} onOpenChange={setOpen}>
        <SheetContent title={t.board.view.label}>
          <ViewSetting />
        </SheetContent>
      </Sheet>
    </>
  )
}
