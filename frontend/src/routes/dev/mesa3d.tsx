import { useEffect, useState } from 'react'
import { createFileRoute, Link } from '@tanstack/react-router'
import { GameScreen, type GameActions } from '@/features/game/screen/GameScreen'
import { t } from '@/i18n/es'
import type { Move } from '@/lib/engine/contract'
import { liveOf, MOMENTS, type Moment } from './-mesa3d'

const text = t.dev.table3d

interface Search {
  momento?: Moment
}

// For developers: the game screen as a 3D table, in every important moment. Nothing links here.
export const Route = createFileRoute('/dev/mesa3d')({
  ssr: false,
  validateSearch: (search: Record<string, unknown>): Search => ({
    momento: MOMENTS.find(moment => moment === search['momento']),
  }),
  head: () => ({ meta: [{ name: 'robots', content: 'noindex' }] }),
  component: TablePage,
})

function TablePage() {
  const { momento } = Route.useSearch()
  if (momento) return <Sample key={momento} moment={momento} />
  return (
    <div className="mx-auto max-w-2xl px-4 pt-28 pb-12">
      <h1 className="text-3xl">{text.title}</h1>
      <p className="text-muted-foreground">{text.intro}</p>
      <ul className="mt-4 divide-y divide-line">
        {MOMENTS.map(moment => (
          <li key={moment} className="flex flex-wrap items-center gap-x-4 py-1">
            <Link
              to="/dev/mesa3d"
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

function Sample({ moment }: { moment: Moment }) {
  const [live] = useState(() => liveOf(moment, performance.now()))
  const [sent, setSent] = useState<Move[]>([])
  const [actions] = useState<GameActions>(() => ({
    sendMove: move => setSent(before => [...before, move]),
    resumePlay: () => {},
    react: () => {},
    tryAgain: () => {},
  }))
  useOpening(moment)
  return (
    <>
      <GameScreen live={live} actions={actions} />
      <pre hidden data-testid="sent">
        {JSON.stringify(sent)}
      </pre>
    </>
  )
}

/** Goes on to the moment as a player would, by the buttons on screen. */
function useOpening(moment: Moment) {
  useEffect(() => {
    const names =
      moment === 'construir'
        ? [t.game.screen.actions.build, t.hand.buy.actionNamed('road')]
        : moment === 'trato'
          ? [t.trade.offer.see]
          : []
    if (names.length === 0) return
    const last = names[names.length - 1]
    const timer = setInterval(() => {
      const buttons = [...document.querySelectorAll('button')].filter(button => !button.disabled)
      const find = (name: string) =>
        buttons.find(
          button => button.getAttribute('aria-label') === name || button.textContent === name
        )
      const done = find(last)
      if (done) clearInterval(timer)
      ;(done ?? find(names[0]))?.click()
    }, 700)
    return () => clearInterval(timer)
  }, [moment])
}
