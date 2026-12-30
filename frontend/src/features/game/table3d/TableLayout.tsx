import { XIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import type { Insets } from '@/features/board/camera'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { GameLayout } from '../screen/useLayout'
import './table3d.css'
import { useCovered } from './useCovered'

interface TableLayoutProps {
  layout: GameLayout
  /** How many sit at the other sides of the table. */
  rivals: number
  /** The player reads with large text. */
  large: boolean
  /** What a lesson says, in the place of the way out and of the turn. */
  lesson?: React.ReactNode
  /** Fills the window behind everything. `insets` is the room that the things on it cover. */
  scene: (insets: Insets) => React.ReactNode
  /** The way out, and what lies beside it. */
  exit: React.ReactNode
  /** What to do now, with the clock. */
  turn: React.ReactNode
  /** On a small screen: the button of the log, the players and the bank. */
  talk: React.ReactNode
  /** On a wide one: the scroll of the log and the reactions. */
  tools: React.ReactNode
  /** The `<li>` of everybody, from Places. */
  places: React.ReactNode
  notes: React.ReactNode
  /** The part of the scene with nothing on it. */
  free: React.Ref<HTMLDivElement>
  /** One line about what goes on, or null. */
  news: React.ReactNode
  /** On a wide table: the question about the piece that goes on the board, over the actions. */
  placing: React.ReactNode
  dice: React.ReactNode
  /** On a wide table: where the chat goes while it is open. */
  chat: React.ReactNode
  /** On a wide table: the piles of the bank. */
  bank: React.ReactNode
  /**
   * On a wide table: what is open over the actions, one at a time: the costs, a trade, the discard.
   * `name` when it takes the focus of the keyboard: see keyboard/FocusKeeper.
   */
  panel: {
    name?: string
    title: string
    content: React.ReactNode
    onClose?: () => void
  } | null
  hand: React.ReactNode
  /** The action bar, or null while a lesson has none. */
  bar: React.ReactNode
}

/**
 * Where each thing lies on the table. It decides nothing about the game, and the order in the
 * document is the order in which a screen reader and the Tab key go round the table.
 */
export function TableLayout({
  layout,
  rivals,
  large,
  lesson,
  scene,
  exit,
  turn,
  talk,
  tools,
  places,
  notes,
  free,
  news,
  placing,
  dice,
  chat,
  bank,
  panel,
  hand,
  bar,
}: TableLayoutProps) {
  const { root, insets } = useCovered(layout)
  const isWide = layout === 'wide'
  const isColumn = layout === 'column'

  return (
    <div ref={root} className="absolute inset-0 overflow-clip">
      <div
        data-table="board"
        data-layout={layout}
        className="t3-scene absolute inset-0"
        style={
          {
            '--covered-top': `${insets.top ?? 0}px`,
            '--covered-right': `${insets.right ?? 0}px`,
          } as React.CSSProperties
        }
      >
        {scene(insets)}
      </div>
      <div
        className="t3-table"
        data-layout={layout}
        data-rivals={rivals}
        // More than four people: table3d.css has more places for them.
        data-crowded={rivals + (hand ? 1 : 0) > 4 || undefined}
        data-large={large || undefined}
        // Without a hand somebody only watches: then everybody at the table is one of the plates.
        data-watching={!hand || undefined}
        data-lesson={lesson ? '' : undefined}
      >
        {lesson ? (
          <div
            data-covers={layout === 'side' ? undefined : 'top'}
            className="t3-solid @container flex p-1 [grid-area:top]"
          >
            {lesson}
          </div>
        ) : isColumn ? (
          <header
            data-covers="top"
            className="surface-table t3-solid @container flex items-center gap-1 px-1 py-0.5 shadow-float [grid-area:top] md:px-3"
          >
            {exit}
            {turn}
            {talk}
          </header>
        ) : (
          <header
            data-lies
            className={cn(
              'surface-table t3-oak t3-solid flex justify-between [grid-area:top]',
              isWide && 'justify-self-start'
            )}
          >
            {exit}
            {talk}
          </header>
        )}
        {tools && (
          <div data-lies className="flex items-start gap-3 [grid-area:tools]">
            {tools}
          </div>
        )}
        {places}
        <div ref={free} data-free className="relative h-full [grid-area:scene]">
          {notes}
        </div>

        {!isWide && (
          <div
            // Without a hand, for who only watches, the news keep a place of their own.
            data-covers={isColumn || !hand ? 'bottom' : undefined}
            className={cn(
              'flex justify-center gap-3 px-2 pb-2 [grid-area:line]',
              isColumn ? 'min-h-12 items-center' : 'items-end self-end!',
              !hand && 'min-h-16'
            )}
          >
            {news}
            {isColumn && !news && <div className="ml-32">{dice}</div>}
          </div>
        )}
        {bank && (
          <div data-lies className="t3-solid self-end! [grid-area:bank]">
            {bank}
          </div>
        )}
        {hand && (
          <div data-covers="bottom" className="t3-hand-place min-w-0 self-end! [grid-area:hand]">
            {hand}
          </div>
        )}

        {isColumn ? (
          <div
            data-covers="bottom"
            data-bar
            className="t3-solid @container sticky bottom-0 z-hud [grid-area:act]"
          >
            {bar}
          </div>
        ) : (
          <div
            data-covers="right"
            className={cn(
              't3-column flex flex-col gap-3 [grid-area:act]',
              isWide ? 'pb-4' : 'pb-2.5'
            )}
          >
            {isWide && chat}
            <div
              className={cn('flex shrink-0', isWide ? 'pl-2' : 'justify-center max-[640px]:hidden')}
            >
              {dice}
            </div>
            {isWide && panel && (
              <section
                aria-label={panel.title}
                className="surface-vellum t3-sheet t3-solid t3-exchange flex min-h-0 flex-col"
              >
                <div className="flex min-h-12 items-center justify-between py-1 pr-1 pl-4">
                  <h2 className="text-xl">{panel.title}</h2>
                  {panel.onClose && (
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label={t.common.close}
                      onClick={panel.onClose}
                    >
                      <XIcon aria-hidden />
                    </Button>
                  )}
                </div>
                {/* Here, and not on its title, begins who came with the keyboard. */}
                <div data-task-panel={panel.name} className="min-h-0 overflow-y-auto px-4 pb-3">
                  {panel.content}
                </div>
              </section>
            )}
            {isWide && news}
            {placing}
            <div className="surface-table t3-oak t3-solid @container shrink-0 [&>[role=group]]:rounded-b-md [&>[role=group]]:pb-2">
              {!lesson && <div className={isWide ? 'px-3.5 pt-2.5' : 'px-2 pt-1.5'}>{turn}</div>}
              {bar}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
