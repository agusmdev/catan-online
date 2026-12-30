import { useEffect, useRef } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { z } from 'zod'
import { Button } from '@/components/ui/button'
import type { Stage } from '@/features/board3d/dice/dev/stage'
import type { DieValue } from '@/features/board3d/dice/roll'
import { t } from '@/i18n/es'

const value = z.number().int().min(1).max(6).catch(3).default(3)
const flag = z.boolean().catch(false).default(false)

// For developers and the e2e suite; nothing links here.
export const Route = createFileRoute('/dev/dados')({
  ssr: false,
  validateSearch: z.object({
    a: value,
    b: value,
    /** Where the player sits who rolls, in quarters of a turn from the near side. */
    from: z.number().catch(0).default(0),
    night: flag,
    quick: flag,
    low: flag,
    all: flag,
    close: flag,
    still: z.number().optional().catch(undefined),
    seed: z.number().optional().catch(undefined),
    side: z.number().optional().catch(undefined),
  }),
  component: DicePage,
})

function DicePage() {
  const search = Route.useSearch()
  const canvas = useRef<HTMLCanvasElement>(null)
  const stage = useRef<Stage | null>(null)

  useEffect(() => {
    let gone = false
    const { a, b, from, ...rest } = search
    const options = {
      ...rest,
      values: [a, b] as [DieValue, DieValue],
      from: (from * Math.PI) / 2,
      quick: rest.quick || matchMedia('(prefers-reduced-motion: reduce)').matches,
    }
    void import('@/features/board3d/dice/dev/stage').then(async ({ openStage }) => {
      if (gone || !canvas.current) return
      const opened = await openStage(canvas.current, options)
      if (gone) opened.dispose()
      else stage.current = opened
    })
    return () => {
      gone = true
      stage.current?.dispose()
      stage.current = null
    }
  }, [search])

  const throwAgain = () => {
    const any = () => (Math.floor(Math.random() * 6) + 1) as DieValue
    stage.current?.roll({
      values: [any(), any()],
      from: Math.floor(Math.random() * 4) * (Math.PI / 2),
      quick: search.quick,
    })
  }

  return (
    <div className="flex h-dvh flex-col pt-19">
      <h1 className="sr-only">{t.dev.dice.title}</h1>
      <div className="flex gap-2 px-3 py-2">
        <Button onClick={throwAgain}>{t.dev.dice.roll}</Button>
        <Button variant="outline" onClick={() => stage.current?.finish()}>
          {t.dev.dice.next}
        </Button>
      </div>
      <canvas ref={canvas} className="min-h-0 w-full flex-1" aria-hidden data-testid="dice" />
    </div>
  )
}
