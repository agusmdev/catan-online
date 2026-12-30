import { useState } from 'react'
import { Link } from '@tanstack/react-router'
import { Crest } from '@/components/Crest'
import { buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { Colour } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { GameStatistics, PointsAt } from '@/types/finished-game'
import type { EndPlayer } from './players'
import { SeatTable } from './SeatTable'

const text = t.end.progress

/** In px, except the width: the drawing takes the width that there is. */
const HEIGHT = 224
const GOAL = 10
/** Lines with the same points run side by side instead of one over the other. */
const LANE = 5
const CREST = 20

const PAINT: Record<Colour, string> = {
  blue: 'stroke-player-blue',
  red: 'stroke-player-red',
  orange: 'stroke-player-orange',
  white: 'stroke-player-white',
  green: 'stroke-player-green',
  brown: 'stroke-player-brown',
}
/** The marks of the roads on the board: bars, line, dashes and dots. */
const MARK: Record<Colour, { className: string; width: number; dashes?: string; round?: true }> = {
  blue: { className: 'stroke-on-player-blue', width: 3, dashes: '2 8' },
  red: { className: 'stroke-on-player-red', width: 1 },
  orange: { className: 'stroke-on-player-orange', width: 1.5, dashes: '7 5' },
  white: { className: 'stroke-on-player-white', width: 2.5, dashes: '0.1 7', round: true },
  green: { className: 'stroke-on-player-green', width: 2.5, dashes: '3 5' },
  brown: { className: 'stroke-on-player-brown', width: 1.5, dashes: '1.5 4' },
}

const turnText = (turn: number) => (turn === 0 ? text.start : text.turn(turn))

/** One entry for each turn in which somebody's points changed: the last one of that turn. */
const byTurn = (entries: PointsAt[]) =>
  entries.filter((entry, index) => entries[index + 1]?.turn !== entry.turn)

/**
 * The points of everybody, turn by turn. The mouse, a finger or the arrow keys choose a turn; its
 * points are over the drawing.
 */
export function PointsChart({
  statistics: { game, points_over_time: entries, turns },
  players,
}: {
  statistics: GameStatistics
  players: EndPlayer[]
}) {
  const [turn, setTurn] = useState(turns)
  const changes = byTurn(entries)
  const at = (wanted: number) => changes.filter(entry => entry.turn <= wanted).at(-1)?.points ?? []
  const now = at(turn)
  const last = at(turns)

  const top = Math.max(GOAL, ...last) + 0.8
  const y = (points: number) => HEIGHT - (points / top) * HEIGHT
  const lane = (index: number) => (index - (players.length - 1) / 2) * LANE
  const left = `${(turn / Math.max(1, turns)) * 100}%`

  /** Flat until the turn of a change, then straight up. */
  const path = (index: number) => {
    const level = (points: number[]) => y(points[index]) + lane(index)
    const [first, ...rest] = changes
    return `M0 ${level(first.points)}${rest
      .map(({ turn, points }) => `H${turn}V${level(points)}`)
      .join('')}H${turns}`
  }
  // Players who ended with the same points have their crests side by side.
  const ends = [...new Set(last)].map(points => ({
    points,
    tied: players.filter((_, index) => last[index] === points),
  }))
  const mostTied = Math.max(...ends.map(({ tied }) => tied.length))

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <p className="font-display text-xl">{turnText(turn)}</p>
        <Link
          to="/partida/$gameId/repeticion"
          params={{ gameId: game.id }}
          search={{ turno: turn }}
          aria-label={text.replayFromTurn(turnText(turn))}
          className={buttonVariants({ variant: 'secondary', size: 'sm' })}
        >
          {text.replayFrom}
        </Link>
      </div>
      <ul className="mt-2 grid grid-cols-[repeat(auto-fit,minmax(8rem,1fr))] gap-x-3 gap-y-1 text-sm">
        {players.map(({ seat, colour, name }, index) => (
          <li key={seat} className="flex items-center gap-1.5">
            <Crest colour={colour} seal className="h-5" />
            <span className="min-w-0 truncate">{name}</span>
            <span className="font-bold">{now[index]}</span>
          </li>
        ))}
      </ul>

      <div className="relative mt-3 ml-6" style={{ height: HEIGHT, marginRight: mostTied * CREST }}>
        {[0, 5, GOAL].map(points => (
          <div
            key={points}
            aria-hidden
            className={cn(
              'absolute inset-x-0 border-t',
              points === GOAL ? 'border-dashed border-gold-ink' : 'border-line'
            )}
            style={{ top: y(points) }}
          >
            <span className="absolute top-0 -left-6 w-5 -translate-y-1/2 text-right text-xs text-muted-foreground">
              {points}
            </span>
          </div>
        ))}
        <svg
          aria-hidden
          viewBox={`0 0 ${Math.max(1, turns)} ${HEIGHT}`}
          preserveAspectRatio="none"
          fill="none"
          strokeLinejoin="round"
          className="absolute inset-0 size-full overflow-visible"
        >
          {players.map(({ seat, colour }, index) => {
            const mark = MARK[colour]
            const line = { d: path(index), vectorEffect: 'non-scaling-stroke' } as const
            return (
              <g key={seat} className="art">
                <path {...line} strokeWidth="6" className="stroke-quill" />
                <path {...line} strokeWidth="4" className={PAINT[colour]} />
                <path
                  {...line}
                  strokeWidth={mark.width}
                  strokeDasharray={mark.dashes}
                  strokeLinecap={mark.round && 'round'}
                  className={mark.className}
                />
              </g>
            )
          })}
        </svg>
        {ends.map(({ points, tied }) => (
          <div
            key={points}
            aria-hidden
            className="absolute left-full flex w-max -translate-y-1/2 pl-1"
            style={{ top: y(points) }}
          >
            {tied.map(({ seat, colour }) => (
              <Crest key={seat} colour={colour} seal className="h-[18px]" />
            ))}
          </div>
        ))}
        <input
          type="range"
          min={0}
          max={turns}
          value={turn}
          aria-label={text.slider}
          aria-valuetext={text.at(
            turnText(turn),
            players.map(({ name }, index) => ({ name, points: now[index] }))
          )}
          onChange={event => setTurn(event.target.valueAsNumber)}
          onPointerMove={event => {
            if (event.pointerType !== 'mouse') return
            const box = event.currentTarget.getBoundingClientRect()
            const part = (event.clientX - box.left - THUMB / 2) / (box.width - THUMB)
            setTurn(Math.round(Math.min(1, Math.max(0, part)) * turns))
          }}
          // Its thumb goes from edge to edge of the drawing, which the line below shows.
          className="peer absolute inset-y-0 -inset-x-2 z-piece m-0 h-full w-[calc(100%+1rem)] cursor-ew-resize touch-pan-y opacity-0"
        />
        <div
          aria-hidden
          className="pointer-events-none absolute inset-y-0 w-0.5 -translate-x-1/2 rounded-xs bg-foreground outline-offset-2 peer-focus-visible:outline-3 peer-focus-visible:outline-ring"
          style={{ left }}
        />
      </div>
      <p className="mt-3 text-sm text-muted-foreground">{text.hint}</p>
      <details className="mt-1">
        <summary className="focus-ring min-h-touch content-center rounded-sm text-link underline underline-offset-4">
          {text.table}
        </summary>
        <SeatTable
          caption={text.title}
          head={text.turnColumn}
          players={players}
          rows={changes.map(entry => ({
            key: entry.turn,
            label: turnText(entry.turn),
            values: entry.points,
          }))}
        />
      </details>
    </>
  )
}

/** About the width that browsers give the thumb of a range. */
const THUMB = 16
