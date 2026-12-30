import React, { useEffect, useState } from 'react'
import { HeadContent, Scripts, createRootRoute, useRouter } from '@tanstack/react-router'
import { createIsomorphicFn } from '@tanstack/react-start'
import { getRequestUrl } from '@tanstack/react-start/server'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { setNonce } from 'get-nonce'

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function lazyDev<P = any>(factory: () => Promise<React.ComponentType<P>>): React.ComponentType<P> {
  return import.meta.env.DEV
    ? React.lazy(() => factory().then(c => ({ default: c })))
    : ((() => null) as React.ComponentType<P>)
}

const ReactQueryDevtools = lazyDev(() =>
  import('@tanstack/react-query-devtools').then(m => m.ReactQueryDevtools)
)
const TanStackDevtools = lazyDev(() =>
  import('@tanstack/react-devtools').then(m => m.TanStackDevtools)
)
const TanStackRouterDevtoolsPanel = lazyDev(() =>
  import('@tanstack/react-router-devtools').then(m => m.TanStackRouterDevtoolsPanel)
)

import { Layout } from '@/components/Layout'
import { NotFound } from '@/components/NotFound'
import { ErrorBoundary } from '@/components/ErrorBoundary'
import { Toaster } from '@/components/ui/sonner'
import { AuthProvider } from '@/contexts/AuthContext'
import { t } from '@/i18n/es'
import { getConfig } from '@/lib/config'
import { initWebVitals } from '@/lib/web-vitals'

import appCss from '@/styles/app.css?url'

/** Shared links need full addresses. The server knows its own from the request. */
const getOrigin = createIsomorphicFn()
  .server(() => getRequestUrl({ xForwardedHost: true, xForwardedProto: true }).origin)
  .client(() => window.location.origin)

export const Route = createRootRoute({
  head: () => {
    const { appName } = getConfig()
    const description = t.home.landing.description(appName)
    return {
      meta: [
        { charSet: 'utf-8' },
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { title: appName },
        { name: 'description', content: description },
        // --background of the table, by day (styles/tokens.css): the header's colour.
        { name: 'theme-color', content: '#2a1c15' },
        { property: 'og:type', content: 'website' },
        { property: 'og:site_name', content: appName },
        { property: 'og:title', content: appName },
        { property: 'og:description', content: description },
        { property: 'og:image', content: `${getOrigin()}/share.png` },
        { property: 'og:image:width', content: '1200' },
        { property: 'og:image:height', content: '630' },
        { name: 'twitter:card', content: 'summary_large_image' },
      ],
      links: [
        {
          rel: 'preload',
          href: '/fonts/alegreya-sans-400.woff2',
          as: 'font',
          type: 'font/woff2',
          crossOrigin: 'anonymous',
        },
        { rel: 'stylesheet', href: appCss },
        { rel: 'icon', href: '/favicon.ico', sizes: '32x32' },
        { rel: 'apple-touch-icon', href: '/apple-touch-icon.png' },
        { rel: 'manifest', href: '/manifest.webmanifest' },
      ],
    }
  },

  shellComponent: RootDocument,
  notFoundComponent: NotFound,
})

function RootDocument() {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        defaultOptions: {
          queries: {
            staleTime: 60 * 1000, // 1 minute
            gcTime: 5 * 60 * 1000, // 5 minutes (formerly cacheTime)
            retry: 1,
            refetchOnWindowFocus: false,
            // Without a connection, fail and say so. The default waits in silence.
            networkMode: 'always',
          },
          mutations: { networkMode: 'always' },
        },
      })
  )

  const nonce = useRouter().options.ssr?.nonce
  useEffect(() => {
    // Radix adds a <style> while a dialog is open: src/security-headers.ts allows it by this.
    if (nonce) setNonce(nonce)
  }, [nonce])

  useEffect(() => {
    initWebVitals()
  }, [])

  return (
    <html
      lang="es"
      // The script of a saved theme sets data-theme before React starts.
      suppressHydrationWarning
    >
      <head>
        <HeadContent />
      </head>
      <body>
        <QueryClientProvider client={queryClient}>
          <AuthProvider queryClient={queryClient}>
            <ErrorBoundary>
              <Layout />
            </ErrorBoundary>
            <Toaster />
            <React.Suspense>
              <ReactQueryDevtools initialIsOpen={false} />
              <TanStackDevtools
                config={{
                  position: 'bottom-right',
                }}
                plugins={[
                  {
                    name: 'tanstack-router',
                    render: <TanStackRouterDevtoolsPanel />,
                  },
                ]}
              />
            </React.Suspense>
          </AuthProvider>
        </QueryClientProvider>
        <Scripts />
      </body>
    </html>
  )
}
