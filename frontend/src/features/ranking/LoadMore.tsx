import { useEffect, useRef } from 'react'
import { LoadError } from '@/components/LoadError'
import { Button } from '@/components/ui/button'

interface LoadMoreProps {
  /** The list it adds to. Each entry carries `data-entry` and can take the focus. */
  list: React.RefObject<HTMLElement | null>
  count: number
  query: {
    hasNextPage: boolean
    isFetchingNextPage: boolean
    isFetchNextPageError: boolean
    error: Error | null
    fetchNextPage: () => Promise<unknown>
  }
  label: string
  failed: string
}

/** The next page of a list. The focus goes on to its first entry: the button may be gone by then. */
export function LoadMore({ list, count, query, label, failed }: LoadMoreProps) {
  const shown = useRef<number>(null)
  useEffect(() => {
    if (shown.current === null || count <= shown.current) return
    const entries = list.current?.querySelectorAll<HTMLElement>('[data-entry]')
    entries?.[shown.current]?.focus({ preventScroll: true })
    shown.current = null
  }, [count, list])

  const load = () => {
    shown.current = count
    void query.fetchNextPage()
  }
  if (query.isFetchNextPageError && !query.isFetchingNextPage) {
    return <LoadError title={failed} error={query.error} onRetry={load} />
  }
  if (!query.hasNextPage) return null
  return (
    <Button
      variant="secondary"
      className="w-full"
      loading={query.isFetchingNextPage}
      onClick={load}
    >
      {label}
    </Button>
  )
}
