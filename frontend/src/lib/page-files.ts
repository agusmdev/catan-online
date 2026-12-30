/**
 * A page whose own files did not arrive: the line broke for a moment, or the server has a newer
 * version and the old files are gone. The browser remembers a module that failed, so only a reload
 * brings the page. It happens by itself as soon as the server answers, a few times at most.
 */

/** `offline`: the server does not answer, and we go on asking. `broken`: reloads did not help. */
export type PageTrouble = 'offline' | 'broken'

export interface Recovery {
  /** The player's own try. It never leaves this page for the browser's error page. */
  retry: () => Promise<void>
  stop: () => void
}

/**
 * Reloads the page when the server answers, and says when that takes longer. The page carries this
 * function as text too (`pageFilesScript`), so it may use nothing from outside itself.
 */
export function recoverPage(show: (trouble: PageTrouble) => void): Recovery {
  const NOTE = 'comarca.page-files'
  /** The wait before each reload of our own. After the last one the player decides. */
  const WAITS = [0, 1000, 3000]
  const FORGET = 5 * 60_000
  const ASK_AGAIN = 1500
  let isOver = false
  let isAsking = false
  let timer: ReturnType<typeof setTimeout> | undefined

  /** Asks for this very page: if it arrives now, the reload brings it too. */
  const answers = () =>
    fetch(window.location.href, { cache: 'no-store', signal: AbortSignal.timeout(8000) }).then(
      response => response.status < 500,
      () => false
    )
  /** Writes the next reload down and gives its wait, or null when there were enough. */
  const takeTurn = () => {
    try {
      const all = JSON.parse(sessionStorage.getItem(NOTE) ?? '[]') as number[]
      const recent = all.filter(at => Math.abs(Date.now() - at) < FORGET)
      const wait = WAITS[recent.length]
      if (wait === undefined) return null
      sessionStorage.setItem(NOTE, JSON.stringify([...recent, Date.now()]))
      return wait
    } catch {
      return null // What we cannot count could go on for ever.
    }
  }
  const ask = async (isAsked: boolean) => {
    if (isAsking || isOver) return
    isAsking = true
    clearTimeout(timer)
    const isThere = await answers()
    isAsking = false
    if (isOver) return
    if (!isThere) {
      show('offline')
      timer = setTimeout(() => void ask(false), ASK_AGAIN)
      return
    }
    const wait = isAsked ? 0 : takeTurn()
    if (wait === null) {
      stop()
      show('broken')
    } else timer = setTimeout(() => window.location.reload(), wait)
  }
  const onOnline = () => void ask(false)
  const stop = () => {
    isOver = true
    clearTimeout(timer)
    window.removeEventListener('online', onOnline)
  }
  window.addEventListener('online', onOnline)
  void ask(false)
  return {
    retry: () => {
      isOver = false
      return ask(true)
    },
    stop,
  }
}

/** Where the page keeps the screens for a start that failed: components/LostPage.tsx. */
export const LOST_PAGE_ID = 'lost-page'

/** Without its first files there is no React, and the page looks ready but does nothing. */
function watchStart(recover: typeof recoverPage, id: string) {
  let hasBegun = false
  const begin = () => {
    const screens = document.getElementById(id)
    if (hasBegun || !screens) return // React has started, and takes the screens away.
    hasBegun = true
    const { retry } = recover(trouble => {
      for (const screen of screens.querySelectorAll<HTMLElement>('[data-trouble]')) {
        const isWanted = screen.dataset.trouble === trouble
        if (isWanted !== screen.hidden) continue
        screen.hidden = !isWanted
        if (isWanted) screen.querySelector('button')?.focus()
      }
    })
    screens.addEventListener('click', event => {
      if ((event.target as Element).closest('button')) void retry()
    })
  }
  window.addEventListener(
    'error',
    ({ target }) => {
      const isStart = target instanceof HTMLScriptElement && target.type === 'module'
      const isStyle = target instanceof HTMLLinkElement && target.rel === 'stylesheet'
      if (isStart || isStyle) begin()
    },
    true // Errors of files do not bubble.
  )
  const styles = document.querySelectorAll<HTMLLinkElement>('link[rel=stylesheet]')
  if ([...styles].some(({ sheet }) => !sheet)) begin()
}

/** Runs in the page before its files, right after the screens. */
export const pageFilesScript = `(${watchStart})(${recoverPage},'${LOST_PAGE_ID}')`

const lost = new WeakSet<Error>()

/** A part of the app that the browser could not download, and not a fault in it. */
export const isLostFile = (error: unknown) => error instanceof Error && lost.has(error)

if (typeof window !== 'undefined') {
  window.addEventListener('vite:preloadError', ({ payload }) => {
    lost.add(payload)
    // The router knows these errors by how they begin, and reloads at once, also without a
    // connection: the player would end on the browser's error page.
    payload.message = `lost: ${payload.message}`
  })
}
