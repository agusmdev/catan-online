import { useRef, useState } from 'react'
import { createFileRoute, Link } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'
import { LocalSteps, LocalStepsContext } from '@/features/game/motion/source'
import { GameScreen, type GameActions } from '@/features/game/screen/GameScreen'
import { words } from '@/features/expansions/murallas/texts'
import { t } from '@/i18n/es'
import {
  MURALLAS_ACTION_CARD_VALUES,
  type Move,
  type MurallasActionCard,
} from '@/lib/engine/contract'
import { loadEngine } from '@/lib/engine/engine'
import type { LoadRules } from '@/lib/engine/useLegalMoves'
import { liveOf, rollStep } from './-murallas/cases'
import { MOMENTS, type Moment } from './-murallas/moments'
import { exampleMoves } from './-murallas/moves'

const text = t.dev.murallas

interface Search {
  momento?: Moment
  /** Action cards in hand, up to four. */
  edictos?: MurallasActionCard[]
  /** Hides the button that rolls, for pictures. */
  solo?: boolean
}
const CARDS: MurallasActionCard[] = ['masons', 'new_route', 'forced_barter', 'scouts']

// For developers: the game screen with Murallas y Estandartes, in every important moment. Nothing
// links here. The views and the events are those of contracts/examples.
export const Route = createFileRoute('/dev/murallas')({
  ssr: false,
  validateSearch: (search: Record<string, unknown>): Search => {
    const cards = Array.isArray(search['edictos']) ? search['edictos'] : null
    return {
      momento: MOMENTS.find(moment => moment === search['momento']),
      edictos: cards
        ? MURALLAS_ACTION_CARD_VALUES.filter(card => cards.includes(card)).slice(0, 4)
        : undefined,
      solo: search['solo'] === true || undefined,
    }
  },
  head: () => ({ meta: [{ name: 'robots', content: 'noindex' }] }),
  component: MurallasPage,
})

function MurallasPage() {
  const { momento, edictos = CARDS, solo } = Route.useSearch()
  if (momento)
    return (
      <Sample key={`${momento} ${edictos.join()}`} moment={momento} cards={edictos} bare={solo} />
    )
  return (
    <div className="mx-auto max-w-2xl px-4 pt-28 pb-12">
      <h1 className="text-3xl">{words.name}</h1>
      <p className="text-muted-foreground">{text.intro}</p>
      <ul className="mt-4 divide-y divide-line">
        {MOMENTS.map(moment => (
          <li key={moment} className="py-1">
            <Link
              to="/dev/murallas"
              search={{ momento: moment }}
              className="focus-ring flex min-h-touch items-center font-bold text-link"
            >
              {text.moments[moment]}
            </Link>
          </li>
        ))}
      </ul>
    </div>
  )
}

/** The moves of the engine for the base game, and those of the examples. */
const loadRules: LoadRules = async () => {
  const engine = await loadEngine()
  if ('error' in engine) return engine
  return {
    legal(view) {
      const answer = engine.legal(view)
      if (answer.type !== 'ok') return answer
      const moves = [...answer.legal.moves, ...exampleMoves(view)]
      return { ...answer, legal: { ...answer.legal, moves } }
    },
  }
}

function Sample({
  moment,
  cards,
  bare,
}: {
  moment: Moment
  cards: MurallasActionCard[]
  bare?: boolean
}) {
  const [live, setLive] = useState(() => liveOf(moment, cards, performance.now()))
  const [sent, setSent] = useState<Move[]>([])
  const [steps] = useState(() => new LocalSteps())
  const rolls = useRef(0)
  const [actions] = useState<GameActions>(() => ({
    sendMove: move => setSent(before => [...before, move]),
    resumePlay: () => {},
    react: () => {},
    tryAgain: () => {},
  }))
  const roll = () => {
    const { game } = live
    if (!game) return
    const { view, log } = game
    const events = rollStep(rolls.current++, view.public)
    const step = { seq: game.seq + 1, origin: 'player' as const, events }
    void steps.send({ ...step, type: 'move', view, watched: true })
    setLive({ ...live, game: { ...game, seq: step.seq, log: [...log, step] } })
  }
  return (
    <LocalStepsContext value={steps}>
      <GameScreen
        live={live}
        actions={actions}
        loadRules={loadRules}
        corner={
          !bare && (
            <Button size="sm" variant="secondary" onClick={roll}>
              {text.roll}
            </Button>
          )
        }
      />
      <pre hidden data-testid="sent">
        {JSON.stringify(sent)}
      </pre>
    </LocalStepsContext>
  )
}
