import { useMemo, useState } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { GameScreen, type GameActions } from '@/features/game/screen/GameScreen'
import { t } from '@/i18n/es'
import type { Move } from '@/lib/engine/contract'
import { CASE_IDS, CASES, liveAt, type CaseId } from './-tratos'

interface Search {
  caso: CaseId
}

// For developers: trades and sevens on the real screen, one update at a time. Nothing links here.
export const Route = createFileRoute('/dev/tratos')({
  ssr: false,
  validateSearch: (search: Record<string, unknown>): Search => ({
    caso: CASE_IDS.find(id => id === search['caso']) ?? 'asked',
  }),
  head: () => ({ meta: [{ name: 'robots', content: 'noindex' }] }),
  component: TradesPage,
})

function TradesPage() {
  const { caso } = Route.useSearch()
  return <Case key={caso} id={caso} />
}

function Case({ id }: { id: CaseId }) {
  const [step, setStep] = useState(0)
  const [arrivedAt] = useState(() => performance.now())
  const [sent, setSent] = useState<Move[]>([])
  const live = useMemo(() => liveAt(id, step, arrivedAt), [id, step, arrivedAt])
  const [actions] = useState<GameActions>(() => ({
    sendMove: move => setSent(before => [...before, move]),
    resumePlay: () => {},
    react: () => {},
    tryAgain: () => {},
  }))
  return (
    <>
      <GameScreen live={live} actions={actions} />
      {/* Reached with the keyboard, so that it is in no screenshot and a finger can stay down. */}
      <button
        type="button"
        className="sr-only"
        data-testid="next"
        disabled={step + 1 >= CASES[id].length}
        onClick={() => setStep(step + 1)}
      >
        {t.trade.dev.next}
      </button>
      <pre hidden data-testid="sent">
        {JSON.stringify(sent)}
      </pre>
    </>
  )
}
