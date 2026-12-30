import { toast } from 'sonner'
import { t } from '@/i18n/es'
import { getConfig } from './config'
import { getAuthToken, clearAuthToken } from './auth'
import { API } from './api-endpoints'

interface ValidationIssue {
  loc: (string | number)[]
  type: string
  msg: string
}

// Backend error body: `{ detail, error_code }`. FastAPI request validation (422)
// sends `detail` as a list of issues instead of a string.
// A refusal that ends by itself sends `{ message, wait_seconds }`.
interface ApiErrorBody {
  detail?: string | ValidationIssue[] | { message?: string; wait_seconds?: number }
  error_code?: string
}

export class ApiError extends Error {
  constructor(
    public status: number,
    /** For developers and logs, in English. Players see getErrorMessage(error) (lib/error-handler.ts). */
    message: string,
    /** The backend's `error_code` (e.g. `duplicate_item`), or a client code such as `network_error`. */
    public code?: string,
    /** The rejected fields and why (Pydantic's error type), for request validation errors (422). */
    public issues?: { field: string; type: string }[],
    /** How long the refusal still lasts, if the server knows (`ranked_wait`). */
    public waitSeconds?: number
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

/** One toast per ended session, also when a failed change reports it (toastApiError). */
export const SESSION_EXPIRED_TOAST = 'session-expired'

/**
 * The login never carries the stored token. Its 401 (wrong password, inactive user) is
 * about the submitted credentials, not the current session, so it must not sign a
 * signed-in user out.
 */
const CREDENTIAL_ENDPOINT: string = API.AUTH.LOGIN

async function readErrorBody(response: Response): Promise<ApiErrorBody | null> {
  try {
    const body: unknown = await response.json()
    return body && typeof body === 'object' ? (body as ApiErrorBody) : null
  } catch {
    return null
  }
}

function toApiError(status: number, body: ApiErrorBody | null): ApiError {
  if (!body) return new ApiError(status, `HTTP ${status}`, 'invalid_error_body')
  const { detail, error_code } = body
  if (Array.isArray(detail)) {
    const issues = detail.map(({ loc, type }) => ({ field: String(loc.at(-1)), type }))
    const message = detail.map(({ loc, msg }) => `${String(loc.at(-1))}: ${msg}`).join('; ')
    return new ApiError(
      status,
      message || 'Validation failed',
      error_code ?? 'validation_error',
      issues
    )
  }
  if (detail && typeof detail === 'object') {
    const { message = `HTTP ${status}`, wait_seconds } = detail
    return new ApiError(status, message, error_code, undefined, wait_seconds)
  }
  return new ApiError(status, detail || `HTTP ${status}`, error_code)
}

/**
 * True when the backend refused the request for lack of a valid session:
 * - 401 for a token it does not accept (expired, revoked, unknown);
 * - 401 "Not authenticated" from FastAPI's HTTPBearer when no token was sent,
 *   e.g. the user signed out in another tab while this one stayed open.
 * Any other 401 without a token (wrong password on /auth/login) is a normal error.
 * The login never sends a token (see CREDENTIAL_ENDPOINT).
 */
function isRejectedSession(status: number, body: ApiErrorBody | null, sentToken: boolean) {
  return status === 401 && (sentToken || body?.detail === 'Not authenticated')
}

class ApiClient {
  private get baseUrl() {
    return getConfig().apiBaseUrl
  }

  // Executes the request with auth and error handling; returns the raw Response.
  private async execute(endpoint: string, options?: RequestInit): Promise<Response> {
    const token = endpoint === CREDENTIAL_ENDPOINT ? null : getAuthToken()
    // Resolve outside the try: baseUrl runs env validation, and a config error
    // must not be re-labeled as a network failure by the catch below.
    const url = `${this.baseUrl}${endpoint}`

    let response: Response
    try {
      response = await fetch(url, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          ...(token && { Authorization: `Bearer ${token}` }),
          ...options?.headers,
        },
      })
    } catch {
      // Network-level failure (DNS, offline, CORS, blocked): fetch rejects with a
      // raw TypeError. Normalize it into the app's ApiError so callers never see
      // an unstructured network error leak through.
      throw new ApiError(0, 'Network request failed', 'network_error')
    }

    if (!response.ok) {
      const body = await readErrorBody(response)
      if (isRejectedSession(response.status, body, token !== null)) {
        // Drop the dead session: AuthProvider clears the cached data, and pages
        // in routes/_authed/ send the user to /login. One code for every cause:
        // the player only needs to know that the session ended.
        // Only if this request's token is still the stored one: a late 401 for a
        // replaced (revoked) session must not sign out the new session.
        if (getAuthToken() === token) {
          clearAuthToken()
          // Here, not in a query's error handler: signing out drops the queries.
          toast.error(t.errors.byCode.session_expired, { id: SESSION_EXPIRED_TOAST })
        }
        throw new ApiError(response.status, 'Session rejected', 'session_expired')
      }
      throw toApiError(response.status, body)
    }

    return response
  }

  private async request<T>(endpoint: string, options?: RequestInit): Promise<T> {
    const response = await this.execute(endpoint, options)
    // 204: the server did it and has nothing to say. Then `T` is `void`.
    return response.status === 204 ? (undefined as T) : response.json()
  }

  get<T>(endpoint: string) {
    return this.request<T>(endpoint)
  }

  post<T>(endpoint: string, data: unknown) {
    return this.request<T>(endpoint, { method: 'POST', body: JSON.stringify(data) })
  }

  put<T>(endpoint: string, data: unknown) {
    return this.request<T>(endpoint, { method: 'PUT', body: JSON.stringify(data) })
  }

  patch<T>(endpoint: string, data: unknown) {
    return this.request<T>(endpoint, { method: 'PATCH', body: JSON.stringify(data) })
  }

  delete<T = void>(endpoint: string, data?: unknown) {
    return this.request<T>(endpoint, { method: 'DELETE', body: JSON.stringify(data) })
  }
}

export const api = new ApiClient()

/**
 * After something that ends all sessions of an account, which may be the one of this browser or
 * not: forgets the stored session if the server no longer knows it, without calling it an error.
 */
export async function forgetEndedSession(): Promise<void> {
  const token = getAuthToken()
  if (token) {
    const response = await fetch(`${getConfig().apiBaseUrl}${API.USERS.ME}`, {
      headers: { Authorization: `Bearer ${token}` },
    }).catch(() => null)
    if (response?.status === 401 && getAuthToken() === token) clearAuthToken()
  }
  // The live connection or another request may have noticed first.
  toast.dismiss(SESSION_EXPIRED_TOAST)
}

/**
 * Best-effort sign-out of a session that is no longer the stored one, e.g. the
 * old session when a new sign-in replaces it. Uses fetch directly: a rejected
 * old session must not clear the new token, as api.* would do on 401.
 */
export async function revokeSession(token: string): Promise<void> {
  try {
    await fetch(`${getConfig().apiBaseUrl}${API.AUTH.LOGOUT}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
      body: '{}',
    })
  } catch {
    // Ignore: the new session is already active; the old one expires anyway.
  }
}
