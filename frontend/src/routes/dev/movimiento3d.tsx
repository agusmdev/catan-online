import { useEffect, useRef, useState } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { _roots } from '@react-three/fiber'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import { controlClass } from '@/components/ui/control'
import { setBoardView } from '@/features/board3d/level'
import type { Measure } from '@/features/board3d/measure'
import { LocalSteps, LocalStepsContext } from '@/features/game/motion/source'
import { Table } from '@/features/game/screen/GameTable'
import { t } from '@/i18n/es'
import type { PublicView } from '@/lib/engine/contract'
import type { GameStep } from '@/lib/socket/hooks'
import { cn } from '@/lib/utils'
import {
  HAPPENINGS,
  happeningNames,
  startLive,
  withHand,
  type Happening,
  type HappeningName,
} from './-movimiento3d'

const text = t.dev.motion3d
const LEVELS = ['high', 'medium', 'low', 'flat'] as const

// For developers: every movement of the 3D table, played by hand on the real game screen. Nothing
// links here. `bare` hides the buttons, for films; the page then plays what `window.play` is given.
export const Route = createFileRoute('/dev/movimiento3d')({
  ssr: false,
  validateSearch: z.object({
    level: z.enum(LEVELS).catch('high').default('high'),
    bare: z.boolean().optional().catch(undefined),
  }),
  head: () => ({ meta: [{ name: 'robots', content: 'noindex' }] }),
  component: MotionPage,
})

function MotionPage() {
  const { level, bare } = Route.useSearch()
  const navigate = Route.useNavigate()
  const [live, setLive] = useState(() => startLive(performance.now()))
  const now = useRef(live)
  const [steps] = useState(() => new LocalSteps())
  const [cost, setCost] = useState<Measure | null>(null)

  const show = (next: typeof live) => {
    now.current = next
    setLive(next)
  }
  /** As a message of the socket would: first whoever plays it, then the new state. */
  const play = (name: HappeningName) => {
    const { game } = now.current
    if (!game) return
    const happen: (view: PublicView) => Happening = HAPPENINGS[name]
    const { events, origin = 'bot', change } = happen(game.view.public)
    const view = withHand({ ...game.view, public: { ...game.view.public, ...change } }, events)
    const seq = game.seq + 1
    const step: GameStep = { type: 'move', seq, origin, events, view, watched: true }
    void steps.send(step)
    show({ ...now.current, game: { ...game, seq, view } })
  }
  const reset = () => {
    const next = startLive(performance.now())
    void steps.send({ type: 'jump', seq: 0, view: next.game!.view })
    show(next)
  }
  const measureIt = async () => {
    const { measure } = await import('@/features/board3d/measure')
    const state = sceneState()
    if (state) setCost(measure(state))
  }

  useEffect(() => setBoardView(level), [level])
  useEffect(() => {
    Object.assign(window, { play, reset, three: sceneState })
  })

  return (
    <div className="surface-table fixed inset-0 z-nav flex">
      <h1 className="sr-only">{text.title}</h1>
      {!bare && (
        <aside className="surface-vellum flex w-52 shrink-0 flex-col gap-1 overflow-y-auto p-2">
          <select
            aria-label={text.level}
            className={cn(controlClass, 'h-touch px-2')}
            value={level}
            onChange={event =>
              navigate({ search: { level: event.target.value as typeof level }, replace: true })
            }
          >
            {LEVELS.map(option => (
              <option key={option} value={option}>
                {t.board.view.options[option]}
              </option>
            ))}
          </select>
          {happeningNames.map(name => (
            <Button key={name} variant="outline" size="sm" onClick={() => play(name)}>
              {text.scenes[name]}
            </Button>
          ))}
          <Button
            size="sm"
            onClick={() =>
              (['cosecha', 'road', 'settlement', 'city', 'ladron'] as const).forEach(play)
            }
          >
            {text.fast}
          </Button>
          <Button size="sm" onClick={reset}>
            {text.reset}
          </Button>
          <Button size="sm" onClick={() => void measureIt()}>
            {text.cost}
          </Button>
          <output className="text-xs break-all">{cost && JSON.stringify(cost)}</output>
        </aside>
      )}
      <div className="relative min-w-0 flex-1">
        <LocalStepsContext value={steps}>
          {live.game && <Table live={live} game={live.game} actions={ACTIONS} />}
        </LocalStepsContext>
      </div>
    </div>
  )
}

/** What three.js draws with, once the table is there. */
function sceneState() {
  const canvas = document.querySelector('canvas')
  return canvas && _roots.get(canvas)?.store.getState()
}

const nothing = () => undefined
const ACTIONS = { sendMove: nothing, resumePlay: nothing, react: nothing, tryAgain: nothing }
