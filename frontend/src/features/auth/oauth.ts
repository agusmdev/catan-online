/**
 * The sign-in with a provider leaves the app and comes back to /oauth/callback with a session in
 * the address. Anybody can send such an address, and it would sign the player in to a stranger's
 * account and end a guest's own session. So each sign-in takes a ticket along, a random value that
 * only this browser and the server know, and the page accepts only a ticket of its own, once.
 *
 * In localStorage and not sessionStorage: an installed app may come back in another window. Each
 * ticket has its own key, so two tabs do not disturb each other.
 */
const TICKET_PREFIX = 'oauth_ticket:'
/** As long as the backend waits (SIGN_IN_LIFETIME). */
const LIFETIME_MS = 10 * 60 * 1000

const isAlive = (key: string) => Date.now() - Number(localStorage.getItem(key)) < LIFETIME_MS

/** Makes the ticket of a sign-in that starts now. */
export function newSignInTicket(): string {
  Object.keys(localStorage)
    .filter(key => key.startsWith(TICKET_PREFIX) && !isAlive(key))
    .forEach(key => localStorage.removeItem(key))
  // Not randomUUID: browsers have that only on https and localhost.
  const bytes = crypto.getRandomValues(new Uint8Array(32))
  const ticket = Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join('')
  localStorage.setItem(TICKET_PREFIX + ticket, String(Date.now()))
  return ticket
}

/** Whether this is the ticket of a sign-in that this browser started. It counts once. */
export function takeSignInTicket(ticket: string | null): boolean {
  const key = TICKET_PREFIX + (ticket ?? '')
  const isMine = isAlive(key)
  localStorage.removeItem(key)
  return isMine
}
