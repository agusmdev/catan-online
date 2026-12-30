import { useSyncExternalStore } from 'react'

const subscribe = (onChange: () => void) => {
  window.addEventListener('hashchange', onChange)
  return () => window.removeEventListener('hashchange', onChange)
}
const read = () => new URLSearchParams(window.location.hash.slice(1)).get('token')

/**
 * The token of a link in an email: /page#token=<token>. It is after the "#" because browsers send
 * that part to no server. Null: there is none. Undefined: not known yet, before hydration.
 */
export const useLinkToken = (): string | null | undefined =>
  useSyncExternalStore(subscribe, read, () => undefined)
