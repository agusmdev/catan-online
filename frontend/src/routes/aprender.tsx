import { useCallback } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import { STEPS } from '@/features/tutorial/script'
import { Tutorial } from '@/features/tutorial/Tutorial'
import { t } from '@/i18n/es'
import { pageHead } from '@/lib/page-head'

/** The tutorial, for everybody: no account and no server game. */
export const Route = createFileRoute('/aprender')({
  /** ?paso=7: a reload goes on where it was. */
  validateSearch: (search: Record<string, unknown>): { paso?: number } => {
    const step = Number(search['paso'])
    return Number.isInteger(step) && step > 1 ? { paso: step } : {}
  },
  head: pageHead(t.tutorial.title),
  component: TutorialPage,
})

function TutorialPage() {
  const { paso = 1 } = Route.useSearch()
  const navigate = Route.useNavigate()
  const onStep = useCallback(
    (index: number) =>
      void navigate({
        search: index > 0 ? { paso: index + 1 } : {},
        replace: true,
        resetScroll: false,
      }),
    [navigate]
  )
  return <Tutorial start={Math.min(paso, STEPS.length) - 1} onStep={onStep} />
}
