import { constants, createGzip } from 'node:zlib'
import { Readable } from 'node:stream'

/**
 * Compresses a page on its way out: Nitro does that only for the files of the build. Each piece
 * that React streams is flushed at once, so the browser shows it as early as without compression.
 */
export function compressHtml(request: Request, response: Response): Response {
  const isPage = response.headers.get('Content-Type')?.startsWith('text/html')
  if (!isPage || !response.body || response.headers.has('Content-Encoding')) return response

  const headers = new Headers(response.headers)
  headers.append('Vary', 'Accept-Encoding')
  const { status, statusText } = response
  if (!acceptsGzip(request.headers.get('Accept-Encoding') ?? '')) {
    return new Response(response.body, { status, statusText, headers })
  }

  headers.set('Content-Encoding', 'gzip')
  headers.delete('Content-Length')
  const gzip = createGzip({ flush: constants.Z_SYNC_FLUSH })
  const page = Readable.fromWeb(response.body as Parameters<typeof Readable.fromWeb>[0])
  page.on('error', error => gzip.destroy(error))
  // The browser left: stop rendering for it.
  gzip.on('close', () => page.destroy())
  const body = Readable.toWeb(page.pipe(gzip)) as ReadableStream<Uint8Array>
  return new Response(body, { status, statusText, headers })
}

/** "gzip, br" yes; "gzip;q=0" no. */
const acceptsGzip = (accepted: string) =>
  accepted.split(',').some(entry => /^\s*gzip\s*(;\s*q=(?!0(\.0*)?\s*$)|$)/i.test(entry))
