import { ChevronRightIcon, XIcon } from 'lucide-react'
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
  /**
   * How the scenario of an expansion stands: a sheet of vellum at the left edge of a wide table, and a
   * strip under the turn on a small screen, which opens the rest.
   */
  status?: {
    title: string
    content: React.ReactNode
    /** `content` is the short form, which is a button. Always so on a small screen. */
    isBrief: boolean
    /** The name of the button for the rest and the rules. */
    open: string
    onOpen: () => void
    /** Buttons for panels of the expansion that everybody may look at: `OwnPanel` of parts.ts. */
    signs?: readonly {
      name: string
      title: string
      isOpen: boolean
      onOpen: () => void
      content: (isBrief: boolean) => React.ReactNode
    }[]
  } | null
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
  status,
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
  const signs =
    status?.signs?.map(({ name, title, isOpen, onOpen, content }) => (
      <button
        key={name}
        type="button"
        data-sign={name}
        aria-expanded={isOpen}
        onClick={onOpen}
        className={cn(
          'focus-ring flex min-h-touch items-center -outline-offset-2 transition-colors duration-press hover:bg-wash',
          isWide
            ? 'w-full border-y border-line px-3.5 py-1.5'
            : cn('shrink-0 px-2', isColumn && 'border-l border-line')
        )}
      >
        <span className="sr-only">{title}. </span>
        {content(!isWide)}
      </button>
    )) ?? null
  const strip = status && (!isWide || status.isBrief) && (
    <div className="flex border-t border-line">
      <button
        type="button"
        data-status="brief"
        onClick={status.onOpen}
        className={cn(
          'focus-ring @container flex min-h-touch w-full min-w-0 flex-1 items-center gap-2 py-1 text-left -outline-offset-2 transition-colors duration-press hover:bg-wash',
          isColumn && signs ? 'pr-1 pl-3' : 'px-3'
        )}
      >
        <span className="sr-only">{status.open}. </span>
        {status.content}
        {/* Beside another button the words need its room. */}
        <ChevronRightIcon
          aria-hidden
          className={cn(
            'size-5 shrink-0 text-muted-foreground',
            isColumn && signs ? '@max-[20rem]:hidden' : '@max-[11rem]:hidden'
          )}
        />
      </button>
      {isColumn && signs}
    </div>
  )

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
            className="surface-table t3-solid @container shadow-float [grid-area:top]"
          >
            <div className="flex items-center gap-1 px-1 py-0.5 md:px-3">
              {exit}
              {turn}
              {talk}
            </div>
            {strip}
          </header>
        ) : (
          <header
            data-lies
            className={cn(
              'surface-table t3-oak t3-solid [grid-area:top]',
              isWide && 'justify-self-start'
            )}
          >
            <div className="flex justify-between">
              {exit}
              {talk}
            </div>
            {!isWide && strip}
          </header>
        )}
        {tools && (
          <div data-lies className="flex items-start gap-3 [grid-area:tools]">
            {tools}
          </div>
        )}
        {isWide && strip && !lesson && (
          <div data-lies data-status="whole" className="[grid-area:status]">
            <div className="surface-table t3-oak t3-solid">{strip}</div>
          </div>
        )}
        {isWide && status && !strip && !lesson && (
          // The place keeps its size, and so does the island: only the sheet on it grows.
          <div data-lies data-status="whole" className="flex flex-col [grid-area:status]">
            <section
              aria-label={status.title}
              className="surface-vellum t3-sheet t3-solid flex min-h-0 flex-col"
            >
              {/* A region that scrolls must be reachable with the keyboard. */}
              {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
              <div tabIndex={0} className="focus-ring min-h-0 overflow-y-auto px-3 pt-2.5 pb-3">
                {status.content}
              </div>
            </section>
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
              className={cn(
                'flex shrink-0',
                isWide
                  ? 'pl-2'
                  : cn(
                      'items-center justify-center gap-1',
                      signs
                        ? '[&_[data-table=dice]]:gap-1! [&_[data-table=dice]]:[--die:25px]!'
                        : 'max-[640px]:hidden'
                    )
              )}
            >
              {/* A low window has no other row for them. */}
              {!isWide && signs && (
                <div className="surface-table t3-oak t3-solid order-1">{signs}</div>
              )}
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
              {isWide && signs && <div className="mt-1.5">{signs}</div>}
              {bar}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
