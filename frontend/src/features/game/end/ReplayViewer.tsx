import { Suspense, useMemo, useState } from 'react'
import { Link } from '@tanstack/react-router'
import {
  ArrowLeftIcon,
  ChevronRightIcon,
  CircleQuestionMarkIcon,
  ScrollTextIcon,
} from 'lucide-react'
import { DiceRoll } from '@/components/DiceRoll'
import { Button, buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import { Tabs } from '@/components/ui/tabs'
import { GameBoard } from '@/features/board3d/GameBoard'
import { layoutOf, placeKey, type Place } from '@/features/board/geometry'
import { boardStyle, UNIT } from '@/features/board/Sprite'
import { deckOf, partsOf } from '@/features/expansions/registry'
import { t } from '@/i18n/es'
import type { GameEvent, PublicView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { FinishedGame, ReplayStep } from '@/types/finished-game'
import { kindsOf } from '../hand/kinds'
import { ResourceHand } from '../hand/ResourceHand'
import { SupplyPanel } from '../hand/SupplyPanel'
import { diceOf } from '../screen/table'
import { useGameLayout } from '../screen/useLayout'
import { eventSentence } from '../status/event-sentence'
import { EventLog } from '../status/EventLog'
import { seatNames } from '../status/names'
import { PlayerList } from '../status/PlayerList'
import { RivalPlate } from '../status/RivalPlate'
import { playersOf } from './players'
import { ReplayControls } from './ReplayControls'
import { usePlaybackKeys, type Playback } from './usePlayback'

const text = t.end.replay

const NO_CLOCKS = { clocks: { server_time: 0, seats: [] }, arrivedAt: 0 }
/** The log shows this many moves back: more would slow down a fast replay. */
const LOG_MOVES = 60

interface ReplayViewerProps {
  game: FinishedGame
  steps: ReplayStep[]
  playback: Playback
  /** The rest of the game did not load. */
  onRetry: (() => void) | null
}

/** The board and the panels of the game screen, on any moment of a finished game. */
export function ReplayViewer({ game, steps, playback, onRetry }: ReplayViewerProps) {
  usePlaybackKeys(playback)
  const layout = useGameLayout()
  const [isTalkOpen, setTalkOpen] = useState(false)
  const [isScenarioOpen, setScenarioOpen] = useState(false)
  const { step, turn, isPlaying } = playback
  const { view } = step
  const seats = view.public.players
  const players = useMemo(() => playersOf(game), [game])
  const names = seatNames(players, seats)
  const me = view.type === 'seat' ? view.seat : null
  const dice = diceOf(view)
  const isWide = layout === 'wide'
  const isSide = layout === 'side'

  const nameOfTurn = (number: number) => {
    const { phase } = steps[playback.turnStarts[number]].view.public
    return 'turn' in phase ? names[phase.turn.active] : ''
  }
  const moves = steps
    .slice(Math.max(1, step.seq + 1 - LOG_MOVES), step.seq + 1)
    .map(({ seq, origin, events }) => ({ seq, origin: origin ?? 'player', events }))

  const log = <EventLog moves={moves} view={view.public} names={names} players={players} me={me} />
  const allPlayers = <PlayerList {...{ view, players, names }} clocks={NO_CLOCKS} />
  const parts = view.public.expansion && partsOf(view.public.expansion)
  const { Status, Guide } = parts ?? {}
  const scenario = (more: { brief?: boolean; withSeats?: boolean }) =>
    Status && (
      <Suspense fallback={null}>
        <Status {...{ view: view.public, names, me, moves }} {...more} />
      </Suspense>
    )
  const scenarioButton = parts && Status && !isWide && (
    <button
      type="button"
      onClick={() => setScenarioOpen(true)}
      className="focus-ring @container mx-2 mb-1.5 flex min-h-touch shrink-0 items-center gap-2 rounded-md px-2 text-left hover:bg-wash"
    >
      <span className="sr-only">{t.game.screen.guide(parts.name)}. </span>
      {scenario({ brief: true })}
      <ChevronRightIcon aria-hidden className="size-5 shrink-0 text-muted-foreground" />
    </button>
  )
  const scenarioSheet = parts && (Status || Guide) && (
    <Sheet open={isScenarioOpen} onOpenChange={setScenarioOpen}>
      <SheetContent title={parts.name}>
        <div className="space-y-5">
          {scenario({ withSeats: true })}
          {Guide && <Guide view={view.public} names={names} />}
        </div>
      </SheetContent>
    </Sheet>
  )
  const hand = view.type === 'seat' && (
    <div className="shrink-0 overflow-x-auto overflow-y-clip px-2 pb-1">
      <ResourceHand
        cards={view.own.resources}
        kinds={kindsOf(view.public)}
        className={cn('mx-auto', isSide && 'max-w-76')}
      />
    </div>
  )

  const header = (
    <header className="flex shrink-0 items-center gap-1 px-1 py-1 md:px-3">
      <Link
        to="/partida/$gameId/resumen"
        params={{ gameId: game.id }}
        aria-label={text.back}
        className={buttonVariants({ variant: 'ghost', size: 'icon' })}
      >
        <ArrowLeftIcon aria-hidden />
      </Link>
      <p className="min-w-0 flex-1 text-lg leading-tight font-bold wrap-anywhere">
        {turn === 0 ? text.start : text.turnOf(turn, nameOfTurn(turn))}
      </p>
      {dice && <DiceRoll values={dice} className="shrink-0 [--die:1.75rem]" />}
      {/* On a small screen the state of the scenario is this button, if there is one. */}
      {parts && Guide && (isWide || !Status) && (
        <Button
          variant="ghost"
          size="icon"
          aria-label={t.game.screen.guide(parts.name)}
          onClick={() => setScenarioOpen(true)}
        >
          <CircleQuestionMarkIcon aria-hidden />
        </Button>
      )}
      {!isWide && (
        <Button
          variant="ghost"
          size="icon"
          aria-label={t.game.screen.tableTalk}
          onClick={() => setTalkOpen(true)}
        >
          <ScrollTextIcon aria-hidden />
        </Button>
      )}
    </header>
  )

  const board = (
    <div
      className={cn(
        'relative',
        layout === 'column' ? 'my-2 min-h-[min(60vw,45dvh)] flex-1 md:mx-3' : 'h-full min-h-0',
        isWide && 'overflow-clip rounded-lg'
      )}
    >
      <GameBoard view={view}>
        <Changes view={view.public} events={step.events} />
      </GameBoard>
    </div>
  )

  // It has the same height in every step, or the board would jump. A long one scrolls.
  const now = (
    <div
      role="region"
      aria-label={text.now}
      // While it plays, reading every move aloud would never end.
      aria-live={isPlaying ? 'off' : 'polite'}
      // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
      tabIndex={0}
      className="focus-ring h-[3.25rem] shrink-0 overflow-y-auto rounded-sm px-3 py-1 text-sm"
    >
      {step.events.length === 0
        ? text.beginning
        : step.events.map((event, index) => (
            <p key={index}>
              {eventSentence(event, {
                names,
                me,
                board: view.public.board,
                view: view.public,
                later: () => step.events.slice(index + 1),
              })}
            </p>
          ))}
    </div>
  )

  const controls = (
    <>
      {onRetry && (
        <div role="alert" className="flex flex-wrap items-center gap-x-3 px-3 py-1">
          {text.stalled}
          <Button variant="secondary" size="sm" onClick={onRetry}>
            {t.common.retry}
          </Button>
        </div>
      )}
      <ReplayControls playback={playback} nameOfTurn={nameOfTurn} />
    </>
  )

  if (isWide) {
    return (
      <div className="grid h-full grid-rows-[auto_minmax(0,1fr)_auto]">
        {header}
        <div className="grid min-h-0 grid-cols-[22rem_minmax(0,1fr)] grid-rows-[minmax(0,1fr)] gap-x-4 px-4 pb-3">
          <div className="flex min-h-0 flex-col gap-3 overflow-y-auto">
            {allPlayers}
            {parts && Status && (
              <Card role="region" aria-label={parts.name} className="shrink-0 px-4 pt-3 pb-3">
                {scenario({})}
              </Card>
            )}
            <Card className="flex min-h-48 flex-1 flex-col px-4 pt-2 pb-3">
              <h2 className="pb-1 text-xl">{t.game.screen.log}</h2>
              <div className="min-h-0 flex-1">{log}</div>
            </Card>
            {hand}
          </div>
          {board}
        </div>
        <div>{controls}</div>
        {scenarioSheet}
      </div>
    )
  }

  return (
    <div
      className={cn(
        'h-full',
        isSide &&
          'grid grid-cols-[minmax(0,1fr)_min(50vw,clamp(19rem,42vw,24rem))] grid-rows-[minmax(0,1fr)]'
      )}
    >
      {isSide && board}
      <div className="flex h-full min-h-0 flex-col overflow-y-auto">
        {header}
        {scenarioButton}
        {!isSide && <div className="shrink-0 px-3 max-md:hidden">{allPlayers}</div>}
        <section
          aria-label={t.game.screen.players}
          className={cn(
            'grid min-h-[5.75rem] shrink-0 auto-cols-[minmax(4.9rem,1fr)] grid-flow-col gap-1.5 overflow-x-auto px-2',
            !isSide && 'md:hidden'
          )}
        >
          {players.map(player => (
            <RivalPlate
              key={player.seat}
              view={view.public}
              player={player}
              name={names[player.seat]}
              clocks={NO_CLOCKS}
            />
          ))}
        </section>
        {!isSide && board}
        {now}
        {hand}
        <div className="sticky bottom-0 z-hud mt-auto">{controls}</div>
      </div>
      {scenarioSheet}
      <Sheet open={isTalkOpen} onOpenChange={setTalkOpen}>
        <SheetContent title={t.game.screen.tableTalk}>
          <Tabs
            label={t.game.screen.tableTalk}
            items={[
              {
                value: 'log',
                label: t.game.screen.log,
                content: <div className="h-[45dvh]">{log}</div>,
              },
              { value: 'players', label: t.game.screen.players, content: allPlayers },
              {
                value: 'bank',
                label: t.game.screen.bank,
                content: (
                  <SupplyPanel
                    supply={view.public.supply}
                    deckCards={deckOf(view.public)}
                    kinds={kindsOf(view.public)}
                  />
                ),
              },
            ]}
          />
        </SheetContent>
      </Sheet>
    </div>
  )
}

function placeOf(event: GameEvent, view: PublicView): Place | null {
  switch (event.type) {
    case 'expansion':
      return partsOf(event.event).placeOf?.(event.event, view) ?? null
    case 'road_built':
      return { at: 'edge', id: event.edge }
    case 'settlement_built':
    case 'city_built':
      return { at: 'corner', id: event.corner }
    case 'robber_moved':
      return { at: 'hex', id: event.hex }
    default:
      return null
  }
}

/** A ring around what this move put on the board. */
function Changes({ view, events }: { view: PublicView; events: GameEvent[] }) {
  const { placePoint } = layoutOf(view.board)
  return events.map((event, index) => {
    const place = placeOf(event, view)
    if (!place) return null
    const size = UNIT * (place.at === 'hex' ? 0.8 : 0.5)
    return (
      <div
        // Two events of one move may be about the same place.
        key={`${index}-${place.id}`}
        aria-hidden
        data-change={placeKey(place)}
        className="absolute z-piece -translate-1/2 rounded-full border-6 border-gold outline-3 outline-ink"
        style={{ ...boardStyle(placePoint(place)), width: size, height: size }}
      />
    )
  })
}
