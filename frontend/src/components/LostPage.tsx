import { useEffect, useRef, useState } from 'react'
import { PageLoading } from '@/components/PageLoading'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { t } from '@/i18n/es'
import { LOST_PAGE_ID, recoverPage, type PageTrouble, type Recovery } from '@/lib/page-files'

/** No picture: it could not arrive either. */
function Trouble({ trouble, ...button }: { trouble: PageTrouble } & ButtonProps) {
  const { title, description } = t.errors.lostPage[trouble]
  return (
    <div className="surface-table oak flex min-h-dvh items-center justify-center px-3 py-20">
      <Card role="alert" className="w-full max-w-md px-4 py-8 text-center sm:px-6">
        <h1 className="text-3xl">{title}</h1>
        <p className="mt-2 text-muted-foreground">{description}</p>
        <div className="mt-6">
          <Button {...button}>{t.common.retry}</Button>
        </div>
      </Card>
    </div>
  )
}

type ButtonProps = Pick<React.ComponentProps<typeof Button>, 'onClick' | 'loading'>

/** In the place of a page whose files did not arrive. It opens by itself when they can be had. */
export function LostPage() {
  const [trouble, setTrouble] = useState<PageTrouble | null>(null)
  const [isTrying, setTrying] = useState(false)
  const recovery = useRef<Recovery>(null)
  useEffect(() => {
    const started = recoverPage(setTrouble)
    recovery.current = started
    return started.stop
  }, [])

  if (!trouble) return <PageLoading />
  const retry = async () => {
    setTrying(true)
    await recovery.current?.retry()
    setTrying(false)
  }
  return <Trouble trouble={trouble} loading={isTrying} onClick={() => void retry()} />
}

/** The same screens for a page that never starts. `pageFilesScript` shows them. */
export const LostStart = () => (
  <div id={LOST_PAGE_ID}>
    {(['offline', 'broken'] as const).map(trouble => (
      <div
        key={trouble}
        hidden
        data-trouble={trouble}
        className="fixed inset-0 z-nav overflow-y-auto"
        suppressHydrationWarning
      >
        <Trouble trouble={trouble} />
      </div>
    ))}
  </div>
)
