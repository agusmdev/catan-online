import { lazy, Suspense, useMemo, useRef, useState } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import type { RootState } from '@react-three/fiber'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import { controlClass } from '@/components/ui/control'
import type { BoardTarget } from '@/features/board/aim'
import { offers, placed, type OfferName } from '@/features/board/dev/offers'
import { positions as usual } from '@/features/board/dev/positions'
import { placeName } from '@/features/board/names'
import { scenarios, scenarioNames, withoutThings } from '@/features/expansions/caravanas/dev'
import { tableNames, tables, withoutWalls } from '@/features/expansions/murallas/dev/tables'
import * as mareas from '@/features/expansions/mareas/dev'
import { WithExpansion } from '@/features/expansions/WithExpansion'
import type { Measure } from '@/features/board3d/measure'
import { PLAYER } from '@/features/board3d/palette'
import { t } from '@/i18n/es'
import type { SeatView } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'

const Board3D = lazy(() => import('@/features/board3d/Board3D'))

const without = (view: SeatView) => {
  switch (view.public.expansion?.type) {
    case 'mareas':
      return mareas.withCorsairAway(view)
    case 'murallas':
      return withoutWalls(view)
    default:
      return withoutThings(view)
  }
}

const LEVELS = ['high', 'medium', 'low'] as const
// Only the component may use these: what `validateSearch` needs goes to every page.
const positions: Record<string, SeatView> = {
  ...usual,
  ...scenarios,
  ...mareas.scenarios,
  ...tables,
}
const positionNames = Object.keys(positions)
const offerNames = Object.keys(offers) as [OfferName, ...OfferName[]]

// For developers, the artists of docs/ART3D.md and the e2e suite: the 3D table in any position and
// level, with its cost. Nothing links here. `bare` leaves only the table, for pictures.
export const Route = createFileRoute('/dev/tablero3d')({
  ssr: false,
  validateSearch: z.object({
    position: z.string().catch('beginner').default('beginner'),
    offer: z.enum(offerNames).catch('none').default('none'),
    level: z.enum(LEVELS).catch('high').default('high'),
    bare: z.boolean().optional().catch(undefined),
    /** Without what an expansion puts on the table, or with its corsair far away: to compare the pictures. */
    plain: z.boolean().optional().catch(undefined),
    opening: z.boolean().optional().catch(undefined),
  }),
  component: Board3DPage,
})

function Board3DPage() {
  const search = Route.useSearch()
  const { position, offer, level, bare, plain, opening } = search
  const navigate = Route.useNavigate()
  const start = positions[position] ?? positions.beginner
  const selects = [
    {
      name: 'position',
      label: t.board.dev.position,
      names: positionNames,
      texts: {
        ...t.board.dev.positions,
        ...scenarioNames,
        ...mareas.scenarioNames,
        ...tableNames,
      },
    },
    { name: 'offer', label: t.board.dev.offer, names: offerNames, texts: t.board.dev.offers },
    { name: 'level', label: t.board.view.label, names: LEVELS, texts: t.board.view.options },
  ] as const

  return (
    <div className="surface-table fixed inset-0 z-nav flex flex-col">
      <h1 className="sr-only">{t.board.dev.title3d}</h1>
      {!bare && (
        <div className="flex flex-wrap gap-2 p-2">
          {selects.map(({ name, label, names, texts }) => (
            <select
              key={name}
              aria-label={label}
              className={cn(controlClass, 'h-touch w-auto min-w-0 flex-1 px-2')}
              value={search[name]}
              onChange={event =>
                navigate({ search: { ...search, [name]: event.target.value }, replace: true })
              }
            >
              {names.map(option => (
                <option key={option} value={option}>
                  {(texts as Record<string, string>)[option]}
                </option>
              ))}
            </select>
          ))}
        </div>
      )}
      <Play
        key={`${position} ${offer} ${plain}`}
        start={plain ? without(start) : start}
        {...{ offer, level, bare, opening }}
      />
    </div>
  )
}

interface PlayProps {
  start: SeatView
  offer: OfferName
  level: (typeof LEVELS)[number]
  bare?: boolean
  /** With the opening shot of a game. */
  opening?: boolean
}

function Play({ start, offer, level, bare, opening }: PlayProps) {
  const [view, setView] = useState(start)
  const [selection, setSelection] = useState<BoardTarget | null>(null)
  const targets = useMemo(() => offers[offer](view), [offer, view])
  const state = useRef<RootState | null>(null)
  const [cost, setCost] = useState<Measure | null>(null)
  const [isReady, setReady] = useState(false)
  const [hasFailed, setFailed] = useState(false)

  // The picture has no elements: this says to the spec whose colour has to be where.
  const buildings = view.public.buildings.flatMap((building, corner) => {
    const colour = building && view.public.players.at(building.seat)?.colour
    if (!colour) return [] // Also a house of the free settlers, who are nobody.
    return [{ corner, piece: building.piece, colour, paint: PLAYER[colour] }]
  })

  const takeCost = async () => {
    if (!state.current) return
    const { measure } = await import('@/features/board3d/measure')
    // Few frames: here somebody waits, or a processor that draws.
    setCost(measure(state.current, 3))
  }

  return (
    <>
      {!bare && (
        <div className="flex min-h-13 flex-wrap items-center gap-2 px-2 pb-2 text-sm">
          <p role="status" className="min-w-0 flex-1">
            {selection && t.board.dev.picked(placeName(view.public.board, selection))}
          </p>
          <output aria-label={t.board.dev.measured}>{cost && JSON.stringify(cost)}</output>
          {selection ? (
            <>
              <Button variant="outline" onClick={() => setSelection(null)}>
                {t.board.dev.cancel}
              </Button>
              <Button
                onClick={() => {
                  setView(placed(view, selection))
                  setSelection(null)
                }}
              >
                {t.board.dev.place}
              </Button>
            </>
          ) : (
            <>
              <Button variant="outline" disabled={!isReady} onClick={() => void takeCost()}>
                {t.board.dev.measure}
              </Button>
              <Button
                variant="outline"
                disabled={!isReady}
                onClick={() => state.current?.gl.forceContextLoss()}
              >
                {t.board.dev.lose}
              </Button>
            </>
          )}
        </div>
      )}
      <div
        className="min-h-0 flex-1"
        data-ready={isReady}
        data-failed={hasFailed}
        data-buildings={JSON.stringify(buildings)}
      >
        <Suspense fallback={<p role="status">{t.board.view.loading}</p>}>
          <WithExpansion type={view.public.expansion?.type}>
            <Board3D
              view={view}
              targets={targets}
              selection={selection}
              onPick={setSelection}
              level={level}
              opensBefore={opening ? Infinity : null}
              isPinned
              onFail={() => setFailed(true)}
              onReady={ready => {
                state.current = ready
                setReady(true)
              }}
            />
          </WithExpansion>
        </Suspense>
      </div>
    </>
  )
}
