import { useCallback, useEffect, useEffectEvent, useState } from 'react'
import { Button } from '@/components/ui/button'
import { FocusKeeper } from '@/features/game/keyboard/FocusKeeper'
import { LocalSteps, LocalStepsContext } from '@/features/game/motion/source'
import type { GameActions } from '@/features/game/screen/GameScreen'
import { Table, type TableGuide } from '@/features/game/screen/GameTable'
import { useGameLayout } from '@/features/game/screen/useLayout'
import { t } from '@/i18n/es'
import { LEARNER, lesson, RIVALS, type StepText } from '@/i18n/es/tutorial-lesson'
import type { Move } from '@/lib/engine/contract'
import { loadLocalEngine } from '@/lib/engine/engine'
import type { LocalEngine } from '@/lib/engine/local-game'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import type { GameStep, LiveGame } from '@/lib/socket/hooks'
import type { Game } from '@/lib/socket/machine'
import type { GamePlayer } from '@/lib/socket/messages'
import { Coach } from './Coach'
import { Ending } from './Ending'
import { nextBeat, play, rehearsal, stepOf, type Scene } from './playback'
import { judge, STEPS, YOU, type Event, type Step, type Verdict } from './script'

const text = lesson(t)
const ID = 'tutorial'
/** A piece of the learner is on its way for this long, as in a real game. */
const SENT = 120
/** Between two moves of the rivals, at least: long enough to see where the piece went. */
const PACE = 650

const person = (seat: number, display_name: string, avatar: string): GamePlayer => ({
  type: 'person',
  seat,
  connected: true,
  control: { type: 'player' },
  player: { user_id: `${ID} ${seat}`, display_name, avatar, is_guest: false },
})
const PLAYERS = [
  person(0, LEARNER, 'stag'),
  person(1, RIVALS[0], 'griffin'),
  person(2, RIVALS[1], 'bear'),
]

interface TutorialProps {
  /** Where to begin, from 0. */
  start: number
  /** Another step is on screen. */
  onStep: (index: number) => void
}

/** The lesson, once the rules engine is here. */
export function Tutorial(props: TutorialProps) {
  const [engine, setEngine] = useState<LocalEngine | 'failed' | null>(null)
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let isGone = false
    void loadLocalEngine().then(loaded => {
      if (!isGone) setEngine('error' in loaded ? 'failed' : loaded)
    })
    return () => {
      isGone = true
    }
  }, [attempt])

  return (
    <div data-whole-window className="surface-table oak fixed inset-0 z-nav overflow-hidden">
      <h1 className="sr-only">{t.tutorial.title}</h1>
      {engine === 'failed' ? (
        <div role="alert" className="grid h-full place-content-center gap-3 p-6 text-center">
          <p className="font-display text-2xl">{t.tutorial.failed}</p>
          <p className="text-muted-foreground">{t.tutorial.failedHint}</p>
          <Button
            className="justify-self-center"
            onClick={() => {
              setEngine(null)
              setAttempt(count => count + 1)
            }}
          >
            {t.common.retry}
          </Button>
        </div>
      ) : engine ? (
        <Lesson {...props} engine={engine} />
      ) : (
        <p role="status" className="grid h-full place-content-center font-display text-2xl">
          {t.tutorial.loading}
        </p>
      )}
    </div>
  )
}

interface Moment {
  index: number
  scene: Scene
  /** What still happens before the next step. */
  coming: Event[]
  /** The learner did what the step asks for. Resolves when what is on the table can be understood. */
  told: Promise<void> | null
  /** The learner's move, on its way to the judge. */
  sent: Move | null
  /** Why the last move of the learner did not count. */
  verdict: Verdict | null
}

/** What the step leaves the player to choose from. */
function limitTo({ answer, places }: Step, legal: LegalLookup): LegalLookup | null {
  const only = <Key extends number, Item>(all: ReadonlyMap<Key, Item>) =>
    places ? new Map([...all].filter(([place]) => places.includes(place))) : all
  const isReading = answer.length === 0
  // The rules already ask for the first settlement: not before the lesson does.
  if (isReading && legal.settlements.size > 0) return null
  return {
    ...legal,
    settlements: only(legal.settlements),
    roads: only(legal.roads),
    robberHexes: only(legal.robberHexes),
    // The one red button is the coach's while there is something to read.
    canRollDice: legal.canRollDice && !isReading,
    canEndTurn: legal.canEndTurn && !isReading,
  }
}

function Lesson({ engine, start, onStep }: TutorialProps & { engine: LocalEngine }) {
  const [sceneAt] = useState(() => rehearsal(engine))
  const at = (index: number): Moment => ({
    index,
    scene: sceneAt(index),
    coming: [],
    told: null,
    sent: null,
    verdict: null,
  })
  const [steps] = useState(() => new LocalSteps())
  const [now, setNow] = useState(() => at(start))
  const { index, scene, coming, told, sent, verdict } = now
  const step = STEPS[index]
  const isWide = useGameLayout() === 'wide'

  useEffect(() => onStep(index), [index, onStep])

  /** Shows the moves as a real game does, or the table at rest when there are none. */
  const show = async (moves: GameStep[], { log, view }: Scene) => {
    const jump: GameStep = { type: 'jump', seq: log.at(-1)?.seq ?? 0, view }
    await Promise.all((moves.length > 0 ? moves : [jump]).map(steps.send))
  }
  const goTo = (index: number) => {
    const next = at(index)
    void show([], next.scene)
    setNow(next)
  }

  // What happens after the learner's move, one thing after another. The next words wait until the
  // last of them can be understood.
  const goOn = useEffectEvent(() => {
    if (coming.length === 0) return setNow({ ...now, index: index + 1, told: null })
    const beat = nextBeat(engine, scene, coming)
    const told = beat.steps.length > 0 ? show(beat.steps, beat.scene) : Promise.resolve()
    setNow({ ...now, scene: beat.scene, coming: beat.left, told })
  })
  useEffect(() => {
    if (!told) return
    let isGone = false
    let timer: ReturnType<typeof setTimeout> | undefined
    const pause = coming.some(({ type }) => type === 'move')
      ? new Promise<void>(done => (timer = setTimeout(done, PACE)))
      : null
    void Promise.all([told, pause]).then(() => {
      if (!isGone) goOn()
    })
    return () => {
      isGone = true
      clearTimeout(timer)
    }
  }, [told, coming])

  const send = (move: Move) => {
    if (!told && !sent) setNow({ ...now, sent: move })
  }
  const judgeIt = useEffectEvent((move: Move) => {
    const said = judge(step, move, scene.view)
    const after = said === 'right' ? play(engine, scene, YOU, move, step.random) : null
    if (!after) {
      setNow({ ...now, sent: null, verdict: said === 'right' ? null : said })
      return
    }
    const seen = show(stepOf(after), after)
    const isDone = !step.lasts?.(after.view)
    setNow({
      index,
      scene: after,
      coming: isDone ? (step.then ?? []) : [],
      told: isDone ? seen : null,
      sent: null,
      verdict: null,
    })
  })
  useEffect(() => {
    if (!sent) return
    const timer = setTimeout(() => judgeIt(sent), SENT)
    return () => clearTimeout(timer)
  }, [sent])

  const words: StepText = text.steps[step.id]
  const isReading = step.answer.length === 0
  const isWatching = told !== null
  const task = typeof words.task === 'string' ? words.task : words.task(isWide)
  const why = isWatching
    ? (words.meanwhile ?? words.why)
    : verdict === null
      ? words.why
      : isReading
        ? text.readFirst
        : verdict === 'other_place' && words.hint
          ? words.hint
          : text.otherMove

  // Between two steps there is nothing to choose from.
  const limit = useCallback(
    (legal: LegalLookup) => (isWatching ? null : limitTo(step, legal)),
    [step, isWatching]
  )
  const guide: TableGuide = {
    moment: `${index} ${isWatching}`,
    task: verdict ? `${why} ${task}` : task,
    limit,
    bar: (
      <Coach
        index={index}
        steps={STEPS.length}
        why={why}
        task={isWatching ? null : task}
        isHint={verdict !== null}
        isReading={isReading}
        // Before the next step is here, back means this step again.
        onBack={() => goTo(isWatching ? index : index - 1)}
        onNext={() => goTo(index + 1)}
      />
    ),
    results: (open, onOpenChange) => (
      <Ending {...text.over} {...{ open, onOpenChange }} onAgain={() => goTo(0)} />
    ),
  }

  const live: LiveGame = {
    connection: 'online',
    following: { status: 'live' },
    game: null,
    pending: sent && {
      message: {
        type: 'move',
        game_id: ID,
        expected_seq: scene.log.at(-1)?.seq ?? 0,
        client_move_id: ID,
        move: sent,
      },
      failures: 0,
      accepted: null,
    },
    failure: null,
    reactions: [],
  }
  const actions: GameActions = {
    sendMove: send,
    resumePlay: () => {},
    react: () => {},
    tryAgain: () => {},
  }
  const game: Game = {
    game_id: ID,
    seq: scene.log.at(-1)?.seq ?? 0,
    ranked: false,
    view: scene.view,
    clocks: { server_time: 0, seats: [] },
    arrivedAt: 0,
    players: PLAYERS,
    log: scene.log,
    outcome: null,
    delay_ms: 0,
  }
  return (
    <LocalStepsContext value={steps}>
      <Table live={live} game={game} actions={actions} guide={guide} />
      <FocusKeeper live={live} game={game} />
    </LocalStepsContext>
  )
}
