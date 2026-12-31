import { useEffect, useMemo, useState } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { toast } from 'sonner'
import { z } from 'zod'
import { CardFan } from '@/components/GameCard'
import { Button } from '@/components/ui/button'
import { controlClass } from '@/components/ui/control'
import { GameBoard } from '@/features/board3d/GameBoard'
import {
  gameAt,
  MOMENTS,
  movesOf,
  mustAct,
  play,
  playOne,
  randomFrom,
  seatView,
  YOU,
} from '@/features/game/placing/dev-game'
import { PlacingBar } from '@/features/game/placing/PlacingBar'
import type { BuildPiece } from '@/features/game/placing/pieces'
import { usePlacing } from '@/features/game/placing/usePlacing'
import { t } from '@/i18n/es'
import { RESOURCE_VALUES, type Move, type State } from '@/lib/engine/contract'
import { loadLocalEngine } from '@/lib/engine/engine'
import type { LocalEngine } from '@/lib/engine/local-game'
import { useLegalMoves } from '@/lib/engine/useLegalMoves'
import { cn } from '@/lib/utils'

const text = t.placing.dev
const ANSWERS = ['yes', 'slow', 'no', 'late'] as const
const WAIT = { yes: 120, slow: 2500, no: 600, late: 600 }
const PIECES: BuildPiece[] = ['road', 'settlement', 'city']

// For developers and the e2e suite: placing pieces in real games that the rules engine plays in
// this page. Nothing links here.
export const Route = createFileRoute('/dev/construir')({
  ssr: false,
  validateSearch: z.object({
    moment: z.enum(MOMENTS).catch('setup').default('setup'),
    seed: z.number().int().catch(1).default(1),
    /** What the pretended server says to each move. */
    answer: z.enum(ANSWERS).catch('yes').default('yes'),
  }),
  component: PlacingPage,
})

function PlacingPage() {
  const { moment, seed, answer } = Route.useSearch()
  const navigate = Route.useNavigate()
  const [engine, setEngine] = useState<LocalEngine | null>(null)
  useEffect(() => {
    void loadLocalEngine().then(loaded => {
      if (!('error' in loaded)) setEngine(loaded)
    })
  }, [])
  const start = useMemo(() => engine && gameAt(engine, moment, seed), [engine, moment, seed])
  const selectClass = cn(controlClass, 'h-touch w-auto min-w-0 flex-1 px-2')

  return (
    <div className="surface-table oak fixed inset-0 z-nav flex flex-col overflow-hidden">
      <h1 className="sr-only">{text.title}</h1>
      <div className="flex gap-2 p-2">
        <select
          aria-label={text.moment}
          className={selectClass}
          value={moment}
          onChange={event =>
            navigate({
              search: old => ({ ...old, moment: event.target.value as typeof moment }),
              replace: true,
            })
          }
        >
          {MOMENTS.map(name => (
            <option key={name} value={name}>
              {text.moments[name]}
            </option>
          ))}
        </select>
        <select
          aria-label={text.answer}
          className={selectClass}
          value={answer}
          onChange={event =>
            navigate({
              search: old => ({ ...old, answer: event.target.value as typeof answer }),
              replace: true,
            })
          }
        >
          {ANSWERS.map(name => (
            <option key={name} value={name}>
              {text.answers[name]}
            </option>
          ))}
        </select>
      </div>
      {engine && start ? (
        <Table
          key={`${moment} ${seed}`}
          engine={engine}
          start={start}
          seed={seed}
          answer={answer}
        />
      ) : (
        <p role="status" className="p-4">
          {text.loading}
        </p>
      )}
    </div>
  )
}

interface TableProps {
  engine: LocalEngine
  start: State
  seed: number
  answer: (typeof ANSWERS)[number]
}

function Table({ engine, start, seed, answer }: TableProps) {
  const [random] = useState(() => randomFrom(seed))
  const [state, setState] = useState(start)
  const [pending, setPending] = useState<Move | null>(null)
  const [sent, setSent] = useState(0)
  const view = useMemo(() => seatView(engine, state), [engine, state])
  const moves = useLegalMoves(view)
  const { phase, must_act } = view.public
  const isYours = must_act.includes(YOU)

  // The others play on their own.
  useEffect(() => {
    if (isYours && phase.type !== 'roll') return
    const timer = setTimeout(() => {
      const [seat] = mustAct(engine, state)
      if (seat !== undefined) setState(playOne(engine, state, seat, random))
    }, 150)
    return () => clearTimeout(timer)
  }, [engine, state, isYours, phase.type, random])

  // The pretended server.
  useEffect(() => {
    if (!pending) return
    const timer = setTimeout(() => {
      setPending(null)
      if (answer === 'no') {
        toast.error(text.refused, { description: text.illegal })
        return
      }
      if (answer === 'late') toast.error(text.refused, { description: text.outOfDate })
      const move = answer === 'late' ? movesOf(engine, state, YOU).default : pending
      const next = move && play(engine, state, YOU, move, random)
      if (next && typeof next !== 'string') setState(next)
      else toast.error(text.refused, { description: next })
    }, WAIT[answer])
    return () => clearTimeout(timer)
  }, [engine, state, pending, answer, random])

  const send = (move: Move) => {
    setPending(move)
    setSent(count => count + 1)
  }
  const placing = usePlacing(
    { view, legal: moves.legal ?? moves.previous, busy: pending !== null, send },
    pending
  )
  const expire = () => {
    const move = movesOf(engine, state, YOU).default
    const next = move && play(engine, state, YOU, move, random)
    if (next && typeof next !== 'string') setState(next)
  }

  return (
    <>
      <div className="relative min-h-0 flex-1">
        <GameBoard view={view} {...placing.board} />
        <PlacingBar view={view} placing={placing} />
      </div>
      <div className="flex justify-center max-md:hidden">
        <CardFan
          onPick={() => undefined}
          label={t.placing.cost}
          cards={RESOURCE_VALUES.map(kind => ({
            kind,
            name: t.game.resource[kind],
            count: view.own.resources[kind],
            label: t.game.resources({ [kind]: view.own.resources[kind] }),
          }))}
        />
      </div>
      <div className="flex flex-wrap gap-2 p-2">
        {moves.legal?.canPlay.road_building && (
          <Button variant="secondary" onClick={() => send({ type: 'play_road_building' })}>
            {t.game.card.road_building}
          </Button>
        )}
        {PIECES.map(piece => (
          <Button
            key={piece}
            variant="secondary"
            className="px-3"
            disabled={phase.type !== 'main' || !isYours}
            onClick={() => placing.start(piece)}
          >
            {t.game.piece[piece]}
          </Button>
        ))}
        <Button
          variant="secondary"
          disabled={phase.type !== 'main' || !isYours || pending !== null}
          onClick={() => send({ type: 'end_turn' })}
        >
          {text.endTurn}
        </Button>
        <Button variant="secondary" disabled={!isYours} onClick={expire}>
          {text.expire}
        </Button>
        <output className="self-center text-sm">{text.sent(sent)}</output>
      </div>
    </>
  )
}
