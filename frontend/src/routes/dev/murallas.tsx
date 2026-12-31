import { useRef, useState } from 'react'
import { createFileRoute, Link } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'
import { goneOn, liveOf, stepsFor } from '@/features/expansions/murallas/dev/cases'
import { MOMENTS, type Moment } from '@/features/expansions/murallas/dev/moments'
import { RoomGuide } from '@/features/expansions/murallas/Guide'
import { RULES } from '@/features/expansions/murallas/rules'
import { LocalSteps, LocalStepsContext } from '@/features/game/motion/source'
import { GameScreen, type GameActions } from '@/features/game/screen/GameScreen'
import { t } from '@/i18n/es'
import type { Move } from '@/lib/engine/contract'

const text = t.dev.walls

interface Search {
  momento?: Moment
  /** Hides the button for the next event, for pictures. */
  solo?: boolean
}

// For developers: the game screen with Murallas y Estandartes, in every important moment. Nothing
// links here.
export const Route = createFileRoute('/dev/murallas')({
  ssr: false,
  validateSearch: (search: Record<string, unknown>): Search => ({
    momento: MOMENTS.find(moment => moment === search['momento']),
    solo: search['solo'] === true || undefined,
  }),
  head: () => ({ meta: [{ name: 'robots', content: 'noindex' }] }),
  component: MurallasPage,
})

function MurallasPage() {
  const { momento, solo } = Route.useSearch()
  if (momento) return <Sample key={momento} moment={momento} bare={solo} />
  return (
    <div className="mx-auto max-w-2xl px-4 pt-28 pb-12">
      <h1 className="text-3xl">{t.murallas.name}</h1>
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
      {/* As the room shows it. */}
      <div className="surface-vellum mt-6 rounded-md p-4">
        <RoomGuide />
      </div>
      {/* For the spec that compares them with the engine. */}
      <pre hidden data-testid="rules">
        {JSON.stringify(RULES)}
      </pre>
    </div>
  )
}

function Sample({ moment, bare }: { moment: Moment; bare?: boolean }) {
  const [live, setLive] = useState(() => liveOf(moment, performance.now()))
  const [sent, setSent] = useState<Move[]>([])
  const [steps] = useState(() => new LocalSteps())
  const shown = useRef(0)
  const [actions] = useState<GameActions>(() => ({
    sendMove: move => setSent(before => [...before, move]),
    resumePlay: () => {},
    react: () => {},
    tryAgain: () => {},
  }))
  const next = () => {
    const { game } = live
    if (!game) return
    const all = stepsFor(game.view.public)
    const events = all[shown.current++ % all.length]
    const step = { seq: game.seq + 1, origin: 'player' as const, events }
    const view = goneOn(game.view, events)
    void steps.send({ ...step, type: 'move', view, watched: true })
    setLive({ ...live, game: { ...game, view, seq: step.seq, log: [...game.log, step] } })
  }
  return (
    <LocalStepsContext value={steps}>
      <GameScreen
        live={live}
        actions={actions}
        corner={
          !bare && (
            <Button size="sm" variant="secondary" onClick={next}>
              {text.next}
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
