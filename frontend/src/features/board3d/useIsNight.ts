import { useSyncExternalStore } from 'react'
import { useTheme } from '@/components/theme'

const DARK = '(prefers-color-scheme: dark)'

function subscribe(notify: () => void) {
  const query = window.matchMedia(DARK)
  query.addEventListener('change', notify)
  return () => query.removeEventListener('change', notify)
}

/** Day or night on the table, like the rest of the page. */
export function useIsNight(): boolean {
  const theme = useTheme()
  const isDark = useSyncExternalStore(
    subscribe,
    () => window.matchMedia(DARK).matches,
    () => false
  )
  return theme === 'system' ? isDark : theme === 'night'
}
