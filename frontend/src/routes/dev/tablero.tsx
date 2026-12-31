import { Suspense, useMemo, useState } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import { controlClass } from '@/components/ui/control'
import { Label } from '@/components/ui/label'
import { Board } from '@/features/board/Board'
import { offers, placed, type OfferName } from '@/features/board/dev/offers'
import { positions, type PositionName } from '@/features/board/dev/positions'
import { placeName } from '@/features/board/names'
import type { BoardTarget } from '@/features/board/aim'
import { WithExpansion } from '@/features/expansions/WithExpansion'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { SeatView } from '@/lib/engine/contract'

const positionNames = Object.keys(positions) as [PositionName, ...PositionName[]]
const offerNames = Object.keys(offers) as [OfferName, ...OfferName[]]

// For developers and the e2e suite; nothing links here.
export const Route = createFileRoute('/dev/tablero')({
  validateSearch: z.object({
    position: z.enum(positionNames).catch('beginner').default('beginner'),
    offer: z.enum(offerNames).catch('none').default('none'),
    /** Puts the board on a page that scrolls. */
    scroll: z.boolean().optional().catch(undefined),
  }),
  component: BoardPage,
})

function BoardPage() {
  const { position, offer, scroll } = Route.useSearch()
  const navigate = Route.useNavigate()

  return (
    <div className={cn('flex flex-col pt-19', scroll ? 'pb-[60dvh]' : 'h-dvh')}>
      <h1 className="sr-only">{t.board.dev.title}</h1>
      <div className="flex flex-wrap items-center gap-2 px-3 py-2">
        <Label htmlFor="position" className="max-sm:sr-only">
          {t.board.dev.position}
        </Label>
        <select
          id="position"
          className={cn(controlClass, 'h-touch w-auto')}
          value={position}
          onChange={event =>
            navigate({
              search: search => ({ ...search, position: event.target.value as PositionName }),
              replace: true,
            })
          }
        >
          {positionNames.map(name => (
            <option key={name} value={name}>
              {t.board.dev.positions[name]}
            </option>
          ))}
        </select>
        <Label htmlFor="offer" className="max-sm:sr-only">
          {t.board.dev.offer}
        </Label>
        <select
          id="offer"
          className={cn(controlClass, 'h-touch w-auto')}
          value={offer}
          onChange={event =>
            navigate({
              search: search => ({ ...search, offer: event.target.value as OfferName }),
              replace: true,
            })
          }
        >
          {offerNames.map(name => (
            <option key={name} value={name}>
              {t.board.dev.offers[name]}
            </option>
          ))}
        </select>
      </div>
      <Play
        key={`${position} ${offer}`}
        start={positions[position]}
        offer={offer}
        className={scroll ? 'h-[70dvh]' : 'min-h-0 flex-1'}
      />
    </div>
  )
}

interface PlayProps {
  start: SeatView
  offer: OfferName
  className: string
}

/** The smallest use of the board: choose, then place or give up. */
function Play({ start, offer, className }: PlayProps) {
  const [view, setView] = useState(start)
  const [selection, setSelection] = useState<BoardTarget | null>(null)
  const targets = useMemo(() => offers[offer](view), [offer, view])

  return (
    <>
      <div className="flex min-h-15 items-center gap-2 px-3 pb-2">
        <p role="status" className="min-w-0 flex-1 text-sm">
          {selection && t.board.dev.picked(placeName(view.public.board, selection))}
        </p>
        {selection && (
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
        )}
      </div>
      <div className={className}>
        <Suspense fallback={null}>
          <WithExpansion type={view.public.expansion?.type}>
            <Board view={view} targets={targets} selection={selection} onPick={setSelection} />
          </WithExpansion>
        </Suspense>
      </div>
    </>
  )
}
