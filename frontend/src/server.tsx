import { renderToStaticMarkup } from 'react-dom/server'
import handler from '@tanstack/react-start/server-entry'
import { buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { getConfig } from '@/lib/config'
import { INVALID_ADDRESS } from './nitro-plugin'
import { contentSecurityPolicy } from './security-headers'

import appCss from '@/styles/app.css?url'

/**
 * The server's entry. It shows a page in Spanish in the cases the app
 * cannot: a crash while the server renders (TanStack Start answers with raw
 * JSON, and logs the error), an address that is not valid (src/nitro-plugin.ts)
 * and, online, the pages for developers and of the design system.
 * It also says what each page may load (src/security-headers.ts).
 */
export default {
  async fetch(request: Request): Promise<Response> {
    const nonce = crypto.randomUUID()
    const response = await answer(request, nonce)
    // It would stop the scripts of Vite's development server.
    if (import.meta.env.DEV) return response
    const headers = new Headers(response.headers)
    headers.set('Content-Security-Policy', contentSecurityPolicy(nonce))
    const { status, statusText } = response
    return new Response(response.body, { status, statusText, headers })
  },
}

async function answer(request: Request, nonce: string): Promise<Response> {
  const url = new URL(request.url)
  if (url.pathname === INVALID_ADDRESS || isClosed(url.pathname)) {
    const { title, description, backHome } = t.errors.notFound
    return staticPage(404, { title, description, link: { href: '/', text: backHome } })
  }

  const response = await handler.fetch(request, { context: { nonce } })
  // Only a browser that opens a page gets a page; scripts keep the plain error.
  const wantsPage = request.headers.get('Accept')?.includes('text/html')
  const hasPage = response.headers.get('Content-Type')?.includes('text/html')
  if (response.status < 500 || hasPage || !wantsPage) return response

  const { title, description } = t.errors.crash
  // One slash at the start: "//host" would leave the site.
  const href = url.pathname.replace(/^\/+/, '/') + url.search
  return staticPage(500, { title, description, link: { href, text: t.common.retry } })
}

/** Online nobody gets /dev/ and /diseno: they are for us. The router ignores case and escapes too. */
function isClosed(pathname: string) {
  const isOpen = import.meta.env.DEV || ['local', 'test'].includes(process.env.ENVIRONMENT ?? '')
  return !isOpen && /^\/+(dev|diseno)(\/|$)/i.test(decodeURIComponent(pathname))
}

interface StaticPageProps {
  title: string
  description: string
  link: { href: string; text: string }
}

/** Plain HTML with no scripts: the app itself may be what failed. */
function staticPage(status: number, { title, description, link }: StaticPageProps) {
  const page = renderToStaticMarkup(
    <html lang="es">
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <title>{getConfig().appName}</title>
        <link rel="stylesheet" href={appCss} />
      </head>
      <body>
        <main className="flex min-h-screen flex-col items-center justify-center p-4 text-center">
          <h1 className="text-3xl">{title}</h1>
          <p className="mt-4 max-w-lg text-muted-foreground">{description}</p>
          <a href={link.href} className={buttonVariants({ className: 'mt-8' })}>
            {link.text}
          </a>
        </main>
      </body>
    </html>
  )
  return new Response(`<!DOCTYPE html>${page}`, {
    status,
    headers: { 'Content-Type': 'text/html; charset=utf-8', 'Cache-Control': 'no-store' },
  })
}
