import { createFileRoute } from '@tanstack/react-router'
import { z } from 'zod'
import { PAGE_SAMPLES, PageSamples } from '@/features/design/PageSamples'

// For developers: /dev/paginas?page=sala shows a page with sample data. Nothing links here.
export const Route = createFileRoute('/dev/paginas')({
  validateSearch: z.object({ page: z.enum(PAGE_SAMPLES).catch('inicio').default('inicio') }),
  // Like the pages of a signed-in player.
  ssr: false,
  component: Samples,
})

function Samples() {
  const { page } = Route.useSearch()
  return <PageSamples key={page} page={page} />
}
