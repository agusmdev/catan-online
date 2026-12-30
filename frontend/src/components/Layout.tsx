import { useLayoutEffect, useRef } from 'react'
import { Outlet, ScriptOnce, useRouterState } from '@tanstack/react-router'
import { FriendNews } from '@/features/friends/FriendNews'
import { useHydrated } from '@/hooks/useHydrated'
import { pageFilesScript } from '@/lib/page-files'
import { LostStart } from './LostPage'
import { Navigation } from './Navigation'
import { themeScript } from './theme'

export function Layout() {
  const main = useRef<HTMLElement>(null)
  usePageFade(main)
  const hydrated = useHydrated()
  return (
    <div className="group/page min-h-dvh flex flex-col">
      <ScriptOnce>{themeScript}</ScriptOnce>
      {!hydrated && <LostStart />}
      <ScriptOnce>{pageFilesScript}</ScriptOnce>
      <Navigation />
      <main ref={main} className="flex-1">
        <Outlet />
      </main>
      <FriendNews />
    </div>
  )
}

/**
 * A new page fades in. Nothing moves, so it is the same with reduced motion. Not a view
 * transition: that one freezes the page while a slow one loads, and throws when it gives up.
 */
function usePageFade(main: React.RefObject<HTMLElement | null>) {
  const path = useRouterState({ select: state => state.resolvedLocation?.pathname })
  const shown = useRef(path)
  useLayoutEffect(() => {
    const first = shown.current === undefined
    if (shown.current === path) return
    shown.current = path
    // The first page is already on screen, from the server.
    if (!first) main.current?.animate([{ opacity: 0 }, { opacity: 1 }], 160)
  }, [path, main])
}
