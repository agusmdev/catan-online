import { useMemo, useState } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import { GameScreen, type GameActions } from '@/features/game/screen/GameScreen'
import { t } from '@/i18n/es'
import { connectionOf, type LiveGame } from '@/lib/socket/hooks'
import { replay, type ScriptLine } from '@/lib/socket/replay'

const text = t.connection.dev

// For developers: what the connection does and shows after a script of messages, such as those in
// contracts/examples/socket. Nothing links here.
export const Route = createFileRoute('/dev/partida')({
  ssr: false,
  component: GamePage,
})

function GamePage() {
  const [script, setScript] = useState('[]')
  const [shown, setShown] = useState<ScriptLine[] | null>(null)
  const result = useMemo(() => {
    const lines = parse(script)
    return lines && replay(lines)
  }, [script])

  if (shown) return <Screen script={shown} />
  return (
    <div className="mx-auto grid max-w-5xl gap-6 px-4 pt-32 pb-8">
      <h1 className="font-display text-3xl">{text.title}</h1>
      <div className="grid gap-2">
        <Label htmlFor="script">{text.script}</Label>
        <Textarea id="script" rows={8} value={script} onChange={e => setScript(e.target.value)} />
        {!result && <p role="alert">{text.invalid}</p>}
      </div>
      <Button className="w-fit" disabled={!result} onClick={() => setShown(parse(script))}>
        {text.show}
      </Button>
      {result && (
        <>
          <Json label={text.trace} value={result.trace} />
          <Json label={text.state} value={result.state} />
        </>
      )}
    </div>
  )
}

/** The game screen after the script. What the person does here goes on with the script. */
function Screen({ script }: { script: ScriptLine[] }) {
  const [lines, setLines] = useState(script)
  const [loadedAt] = useState(() => performance.now())
  const live = useMemo((): LiveGame => {
    const { state, now } = replay(lines)
    const { following, pending, failure, reactions } = state
    // The script has its own clock, which starts at 0. The countdown on screen is real.
    const here = (at: number) => at - now + loadedAt
    const game = state.game && { ...state.game, arrivedAt: here(state.game.arrivedAt) }
    return {
      connection: connectionOf(state),
      following,
      game,
      pending,
      failure,
      reactions: reactions.map(said => ({ ...said, at: here(said.at) })),
    }
  }, [lines, loadedAt])
  const add = (line: ScriptLine) => setLines(before => [...before, line])
  const actions: GameActions = {
    sendMove: move => add({ type: 'move', move, client_move_id: crypto.randomUUID() }),
    resumePlay: () => add({ type: 'resume_play' }),
    react: reaction => add({ type: 'react', reaction }),
    tryAgain: () => add({ type: 'try_again' }),
  }
  const sent = replay(lines).trace.flatMap(({ effect }) =>
    effect.do === 'send' ? effect.message : []
  )
  return (
    <>
      <GameScreen live={live} actions={actions} />
      <pre hidden data-testid="sent">
        {JSON.stringify(sent)}
      </pre>
    </>
  )
}

function Json({ label, value }: { label: string; value: unknown }) {
  return (
    <section aria-label={label} className="grid min-w-0 gap-2">
      <h2 className="font-display text-xl">{label}</h2>
      <pre className="max-h-96 overflow-auto bg-sunken p-3 text-sm">
        {JSON.stringify(value, null, 1)}
      </pre>
    </section>
  )
}

function parse(script: string): ScriptLine[] | null {
  try {
    const value: unknown = JSON.parse(script)
    return Array.isArray(value) ? (value as ScriptLine[]) : null
  } catch {
    return null
  }
}
