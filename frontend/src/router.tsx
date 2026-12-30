import { createRouter } from '@tanstack/react-router'
import { createIsomorphicFn, getGlobalStartContext } from '@tanstack/react-start'
import { z } from 'zod'

import { CrashScreen } from '@/components/ErrorBoundary'
import { NotFound } from '@/components/NotFound'
import { t } from '@/i18n/es'
import { routeTree } from './routeTree.gen'

// For a check without its own text: Zod's messages are in English.
z.config({ customError: () => t.errors.invalidField })

/** From src/server.tsx. In the browser the router reads it from the page. */
const getNonce = createIsomorphicFn().server(
  () => (getGlobalStartContext() as { nonce: string } | undefined)?.nonce
)

export const getRouter = () => {
  const router = createRouter({
    routeTree,
    context: {},
    // Every script of the page carries it, or the browser does not run it.
    ssr: { nonce: getNonce() },

    scrollRestoration: true,
    defaultPreloadStaleTime: 0,
    // For an unknown address under a layout such as _authed: the root's own covers only the top level.
    defaultNotFoundComponent: NotFound,
    // The router catches page errors before <ErrorBoundary>; its own screen is in English.
    defaultErrorComponent: ({ error, reset }) => <CrashScreen error={error} onRetry={reset} />,
  })

  return router
}
