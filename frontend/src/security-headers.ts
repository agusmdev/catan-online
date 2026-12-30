import { getConfig } from '@/lib/config'

// The one <style> that sonner (the toasts) adds by itself: first empty, and then with its
// text. If that changes with a new version, the browser names the new hash and
// e2e/security.spec.ts fails.
const SONNER_STYLE =
  "'sha256-47DEQpj8HBSa+/TImW+5JCeuQeRkm5NMpJWZG3hSuFU=' 'sha256-CIxDM5jnsGiKqXs2v7NKCY5MzdR9gu6TtiMJrDw29AY='"

/** On every answer: pages, files and errors. */
export function secureHeaders(request: Request, response: Response): Response {
  const headers = new Headers(response.headers)
  headers.set('X-Content-Type-Options', 'nosniff')
  // Not stricter: without an Origin, the server refuses the form that starts a Google sign-in.
  headers.set('Referrer-Policy', 'strict-origin-when-cross-origin')
  headers.set(
    'Permissions-Policy',
    'camera=(), display-capture=(), geolocation=(), microphone=(), payment=(), usb=()'
  )
  if (isHttps(request)) headers.set('Strict-Transport-Security', 'max-age=31536000')
  const { status, statusText } = response
  return new Response(response.body, { status, statusText, headers })
}

/** The proxy in front speaks https with the player, and http with this server. */
function isHttps(request: Request) {
  const forwarded = request.headers.get('X-Forwarded-Proto')
  return (forwarded ?? new URL(request.url).protocol).startsWith('https')
}

/** What a page may load, and where it may connect. Only scripts with the nonce of this answer run. */
export function contentSecurityPolicy(nonce: string): string {
  const api = new URL(getConfig().apiBaseUrl)
  const socket = api.origin.replace(/^http/, 'ws')
  // The browser also checks where the form of the Google sign-in is sent on to. On this
  // machine that can be the test server.
  const signIn = api.hostname === '127.0.0.1' ? 'http://127.0.0.1:*' : 'https://accounts.google.com'
  const policy = {
    'default-src': "'none'",
    // 'wasm-unsafe-eval' is for the rules engine. It does not allow eval().
    'script-src': `'self' 'nonce-${nonce}' 'wasm-unsafe-eval'`,
    // React writes style="…" in the page. A <style> needs the nonce or the hash.
    'style-src': "'self' 'unsafe-inline'",
    'style-src-elem': `'self' 'nonce-${nonce}' ${SONNER_STYLE}`,
    // three.js reads the pictures inside a model file through blob: addresses, and starts the
    // workers of its decoders from them. Only a script that already runs can make one.
    'img-src': "'self' data: blob:",
    'worker-src': "'self' blob:",
    'font-src': "'self'",
    'manifest-src': "'self'",
    'connect-src': `'self' blob: ${api.origin} ${socket}`,
    'form-action': `'self' ${api.origin} ${signIn}`,
    'base-uri': "'none'",
    'frame-ancestors': "'none'",
  }
  return Object.entries(policy)
    .map(([name, value]) => `${name} ${value}`)
    .join('; ')
}
