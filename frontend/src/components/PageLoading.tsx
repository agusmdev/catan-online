import { Page } from '@/components/Page'
import { Skeleton } from '@/components/ui/skeleton'
import { t } from '@/i18n/es'
import type { SceneName } from '@/lib/scenes'

/** The shape of a signed-in page while its code or its account loads. */
export function PageLoading({ scene = 'door' }: { scene?: SceneName }) {
  return (
    <Page aria-busy scene={scene} title={<span className="sr-only">{t.account.loading}</span>}>
      <Skeleton className="h-56" />
    </Page>
  )
}
