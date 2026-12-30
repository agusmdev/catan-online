/** localStorage key of the session token. The e2e fixtures use it to sign users in. */
export const AUTH_TOKEN_KEY = 'auth_token'

// Subscribers are notified whenever the auth token changes — allows api-client
// to trigger AuthContext re-renders when it clears the token on 401.
type AuthChangeListener = () => void
const authChangeListeners = new Set<AuthChangeListener>()

export function subscribeToAuthChanges(listener: AuthChangeListener): () => void {
  if (authChangeListeners.size === 0) window.addEventListener('storage', onStorage)
  authChangeListeners.add(listener)
  return () => {
    authChangeListeners.delete(listener)
    if (authChangeListeners.size === 0) window.removeEventListener('storage', onStorage)
  }
}

/** Another tab signed in or out. The browser tells only the other tabs. */
function onStorage({ key }: StorageEvent) {
  if (key === AUTH_TOKEN_KEY || key === null) notifyAuthChange()
}

function notifyAuthChange() {
  authChangeListeners.forEach(listener => listener())
}

export function getAuthToken(): string | null {
  if (typeof localStorage === 'undefined') {
    return null
  }
  return localStorage.getItem(AUTH_TOKEN_KEY)
}

export function setAuthToken(token: string): void {
  if (typeof localStorage === 'undefined') {
    return
  }
  localStorage.setItem(AUTH_TOKEN_KEY, token)
  notifyAuthChange()
}

export function clearAuthToken(): void {
  if (typeof localStorage === 'undefined') {
    return
  }
  localStorage.removeItem(AUTH_TOKEN_KEY)
  notifyAuthChange()
}
