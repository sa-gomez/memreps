import createClient, { type Middleware } from 'openapi-fetch'
import type { components, paths } from './schema'

export type User = components['schemas']['UserOut']
export type Item = components['schemas']['ItemOut']
export type QueueEntry = components['schemas']['QueueEntry']
export type Queue = components['schemas']['QueueOut']
export type Stats = components['schemas']['StatsOut']
export type Rating = 1 | 2 | 3 | 4

const TOKEN_KEY = 'memreps.token'
export const UNAUTHORIZED_EVENT = 'memreps:unauthorized'

// Storage can be unavailable (private mode, blocked site data), so every access is guarded.
export function getToken(): string | null {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function setToken(token: string | null): void {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    // Ignore: the session just won't survive a reload.
  }
}

const auth: Middleware = {
  onRequest({ request }) {
    const token = getToken()
    if (token) request.headers.set('Authorization', `Bearer ${token}`)
    return request
  },
  onResponse({ response }) {
    // An expired or revoked token: drop it and let the app send the user to Login.
    if (response.status === 401 && getToken()) {
      setToken(null)
      window.dispatchEvent(new Event(UNAUTHORIZED_EVENT))
    }
    return response
  },
}

export const api = createClient<paths>({
  baseUrl: import.meta.env.VITE_API_URL ?? 'http://localhost:8000',
})
api.use(auth)

export class ApiError extends Error {
  readonly status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

function errorMessage(error: unknown): string {
  const detail = (error as { detail?: unknown } | undefined)?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d: { msg?: string }) => d.msg ?? 'Invalid input').join('; ')
  }
  return 'Something went wrong'
}

/** Returns `data` from an openapi-fetch result, or throws an ApiError with the API's message. */
export function unwrap<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (result.error !== undefined || !result.response.ok) {
    throw new ApiError(result.response.status, errorMessage(result.error))
  }
  return result.data as T
}
