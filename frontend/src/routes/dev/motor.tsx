import { useMemo, useState } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { t } from '@/i18n/es'
import type { LegalMoves, SeatView, View } from '@/lib/engine/contract'
import { engineLoader, loadEngine, loadLocalEngine, type Engine } from '@/lib/engine/engine'
import { lookUp } from '@/lib/engine/legal-lookup'
import { applyMove, newGame, viewOf, type LocalEngine } from '@/lib/engine/local-game'
import { useLegalMoves } from '@/lib/engine/useLegalMoves'

// For developers: what useLegalMoves returns for a pasted view, such as those in
// contracts/examples/engine/View. Nothing links here.
export const Route = createFileRoute('/dev/motor')({
  ssr: false,
  component: EnginePage,
})

function EnginePage() {
  const [text, setText] = useState('')
  const [file, setFile] = useState('')
  const [log, setLog] = useState<unknown>(null)
  const load = useMemo(() => (file ? engineLoader(file) : loadEngine), [file])
  const input = useMemo(() => parse(text), [text])
  const view = input && 'public' in input ? input : null
  const state = useLegalMoves(view, load)
  const answer = input && 'moves' in input ? { legal: lookUp(input) } : state

  const run = async (work: (engine: Engine) => unknown) => {
    const engine = await load()
    setLog('error' in engine ? engine : work(engine))
  }

  return (
    <div className="mx-auto grid max-w-5xl gap-6 px-4 pt-32 pb-8">
      <h1 className="font-display text-3xl">{t.dev.engine.title}</h1>
      <div className="grid gap-2">
        <Label htmlFor="input">{t.dev.engine.input}</Label>
        <Textarea id="input" rows={8} value={text} onChange={e => setText(e.target.value)} />
        {text && !input && <p role="alert">{t.dev.engine.invalid}</p>}
      </div>
      <div className="grid gap-2">
        <Label htmlFor="file">{t.dev.engine.file}</Label>
        <Input
          id="file"
          aria-describedby="file-hint"
          value={file}
          onChange={e => setFile(e.target.value)}
        />
        <p id="file-hint" className="text-sm text-muted-foreground">
          {t.dev.engine.fileHint}
        </p>
      </div>
      <Json label={t.dev.engine.answer} value={answer} />
      <div role="group" aria-label={t.dev.engine.actions} className="flex flex-wrap gap-2">
        <Button variant="outline" onClick={() => run(engine => engine.crash())}>
          {t.dev.engine.crash}
        </Button>
        <Button
          variant="outline"
          disabled={view?.type !== 'seat'}
          onClick={() => run(engine => measure(engine, view as SeatView))}
        >
          {t.dev.engine.measure}
        </Button>
        <Button
          variant="outline"
          onClick={async () => {
            const engine = await loadLocalEngine()
            if ('error' in engine) return setLog(engine)
            const game = localGame(engine)
            if (game.type === 'ok') setText(JSON.stringify(game.view, null, 1))
            setLog(game.type)
          }}
        >
          {t.dev.engine.localGame}
        </Button>
      </div>
      <Json label={t.dev.engine.log} value={log} />
    </div>
  )
}

function Json({ label, value }: { label: string; value: unknown }) {
  const text = JSON.stringify(
    value,
    (_key, item: unknown) => {
      if (item instanceof Map) return Object.fromEntries(item)
      return typeof item === 'bigint' ? Number(item) : item
    },
    1
  )
  return (
    <section aria-label={label} className="grid gap-2">
      <h2 className="font-display text-xl">{label}</h2>
      <pre className="max-h-96 overflow-auto bg-sunken p-3 text-sm">{text}</pre>
    </section>
  )
}

function parse(text: string): View | LegalMoves | null {
  try {
    const value: unknown = JSON.parse(text)
    return value && typeof value === 'object' ? (value as View | LegalMoves) : null
  } catch {
    return null
  }
}

/** Milliseconds of one update of the board: the question, the answer and the lookups. */
function measure(engine: Engine, view: SeatView) {
  const times = Array.from({ length: 200 }, () => {
    const start = performance.now()
    const result = engine.legal(view)
    if (result.type === 'ok') lookUp(result.legal)
    return performance.now() - start
  })
  const [first] = times
  const mean = times.reduce((sum, time) => sum + time) / times.length
  times.sort((a, b) => a - b)
  return { first, mean, median: times[100], p99: times[197], max: times[199] }
}

/** Starts a game of three on the beginner board and lets everyone roll for the first turn. */
function localGame(engine: LocalEngine) {
  const game = newGame(engine, { mode: 'fixed', colours: ['blue', 'red', 'orange'] })
  if (game.type === 'error') return game
  let { state } = game
  for (const seat of [0, 1, 2]) {
    const next = applyMove(engine, state, seat, { type: 'roll_first' })
    if (next.type === 'error') return next
    state = next.state
  }
  return viewOf(engine, state, { type: 'seat', seat: 0 })
}
