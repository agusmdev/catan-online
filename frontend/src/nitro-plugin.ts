import { definePlugin } from 'nitro'
import { compressHtml } from './html-compression'
import { secureHeaders } from './security-headers'

/** The address src/server.tsx answers with the "not found" page, whatever the browser asked for. */
export const INVALID_ADDRESS = '/invalid-address'

/**
 * An address with a broken escape, such as /%E0%A4%A, makes Nitro fail before
 * any code of the app runs, and the player gets a blank page. So this changes
 * the address first. It also compresses the pages and adds the security headers.
 * Registered in vite.config.ts.
 */
export default definePlugin(app => {
  const { fetch } = app
  app.fetch = async request => {
    const url = new URL(request.url)
    const valid = isValid(url.pathname)
      ? request
      : new Request(new URL(INVALID_ADDRESS, url), { headers: request.headers })
    return compressHtml(request, secureHeaders(request, await fetch(valid)))
  }
})

function isValid(pathname: string) {
  try {
    decodeURIComponent(pathname)
    return true
  } catch {
    return false
  }
}
