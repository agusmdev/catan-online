/**
 * The one way to leave a page that is older than the last deploy. Whoever finds out says why, and
 * the tab reloads by itself at most once for each reason, never twice in a few minutes, and never
 * over something the player is doing. Otherwise the player decides, with a button.
 * A page that could not even load its files has nothing to lose: that is page-files.ts.
 */
import { toast } from 'sonner'
import { t } from '@/i18n/es'

/** This tab's own reloads: when the last one was, and every reason so far. */
const NOTE = 'comarca.reloads'
const PAUSE = 5 * 60_000
/** A page still here this long after its reload was kept, for example by a "leave this page?". */
const KEPT = 3000

const NOT_TEXT = [
  'button',
  'checkbox',
  'file',
  'hidden',
  'image',
  'radio',
  'range',
  'reset',
  'submit',
]

/** The buttons go below the text, as high as every other button (DESIGN.md). */
const LOOK = {
  toast: 'flex-wrap! justify-end!',
  content: 'basis-4/5! grow!',
  actionButton: 'ml-0! h-touch! bg-vermilion! px-4! text-base! text-on-vermilion!',
  cancelButton: 'ml-0! h-touch! bg-transparent! px-4! text-base! text-foreground!',
}

const reasonsToStay = new Set<() => boolean>()
const offered = new Set<string>()

/**
 * For work that the page cannot see in its fields and dialogs, such as a move on its way. While
 * `isBusy` says true, the tab does not reload by itself. Returns the way to take it back.
 */
export function holdReload(isBusy: () => boolean): () => void {
  reasonsToStay.add(isBusy)
  return () => reasonsToStay.delete(isBusy)
}

function wouldLoseWork(): boolean {
  if (document.querySelector('[role=dialog], [role=alertdialog]')) return true
  const fields = document.querySelectorAll<HTMLInputElement | HTMLTextAreaElement>(
    'input, textarea'
  )
  if ([...fields].some(field => field.value !== '' && !NOT_TEXT.includes(field.type))) return true
  return [...reasonsToStay].some(isBusy => isBusy())
}

/** Writes this reload down. False when it may not happen, or when we could not remember it. */
function takeTurn(reason: string): boolean {
  try {
    const note = JSON.parse(sessionStorage.getItem(NOTE) ?? 'null') as {
      at: number
      reasons: string[]
    } | null
    const reasons = note?.reasons ?? []
    if (reasons.includes(reason)) return false
    if (note && Math.abs(Date.now() - note.at) < PAUSE) return false
    sessionStorage.setItem(NOTE, JSON.stringify({ at: Date.now(), reasons: [...reasons, reason] }))
    return true
  } catch {
    return false
  }
}

/**
 * Reloads if this tab may do that by itself now. `reason` names what is newer than this page, such
 * as `rules 2`. False: nothing happens, so give the player a button that calls `reloadNow`.
 */
export function reloadOnce(reason: string): boolean {
  if (wouldLoseWork() || !takeTurn(reason)) return false
  reloadNow()
  return true
}

export function reloadNow() {
  window.location.reload()
}

/** `reloadOnce`, or else a note with the button. For a page that still works meanwhile. */
export function reloadOrOffer(reason: string) {
  if (offered.has(reason)) return
  offered.add(reason) // also when the player closed the note: it does not come back
  if (reloadOnce(reason)) setTimeout(offer, KEPT)
  else offer()
}

function offer() {
  const { title, action } = t.connection.outdated
  const { description, later } = t.connection.outdatedNote
  toast.info(title, {
    id: NOTE, // one note, whatever the number of reasons
    description,
    duration: Infinity,
    classNames: LOOK,
    action: { label: action, onClick: reloadNow },
    cancel: { label: later, onClick: () => {} },
  })
}
