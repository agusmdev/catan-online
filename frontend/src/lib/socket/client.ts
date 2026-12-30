/**
 * Runs the state machine of machine.ts in this tab: one WebSocket, one timer, the stored token and
 * the page's own events. The only place that holds what the server said over the socket.
 */
import type { QueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { t } from '@/i18n/es'
import { SESSION_EXPIRED_TOAST } from '@/lib/api-client'
import { API } from '@/lib/api-endpoints'
import { clearAuthToken, getAuthToken, subscribeToAuthChanges } from '@/lib/auth'
import { getConfig } from '@/lib/config'
import { holdReload, reloadNow, reloadOnce } from '@/lib/reload'
import { initialState, PROTOCOL, step, type Effect, type Input } from './machine'
import type { ServerMessage } from './messages'

/** A sign-out ends the session first and forgets the token a moment later, with no word of an error. */
const SIGN_OUT = 1000
/** A timer this late means that the tab slept. Messages may be waiting behind it. */
const SLEPT = 1000

const inBrowser = typeof window !== 'undefined'

let state = initialState
let started = false
let socket: WebSocket | null = null
let timer: ReturnType<typeof setTimeout> | undefined
let mutations: QueryClient | null = null

const listeners = new Set<() => void>()
const inputs: Input[] = []
let running = false

export const getSocketState = () => state

/** Called after every single change, so nobody misses a state between two others. */
export function subscribeToSocket(listener: () => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

/** Handles inputs one at a time, also those that an effect or a listener causes. */
export function dispatch(input: Input) {
  if (!inBrowser) return
  if (!started) start()
  inputs.push(input)
  if (running) return
  running = true
  try {
    for (let next = inputs.shift(); next; next = inputs.shift()) {
      const result = step(state, next, { now: performance.now(), random: Math.random() })
      state = result.state
      result.effects.forEach(run)
      listeners.forEach(listener => listener())
    }
  } finally {
    running = false
    arm()
  }
}

function run(effect: Effect) {
  switch (effect.do) {
    case 'open':
      return open()
    case 'close':
      return close()
    case 'send':
      if (socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify(effect.message))
      return
    case 'await_sign_in':
      setTimeout(() => {
        void signInSettled().then(() => dispatch({ type: 'sign_in_settled' }))
      }, SIGN_OUT)
      return
    case 'forget_token':
      if (getAuthToken() !== effect.token) return // Another tab was faster.
      clearAuthToken()
      toast.error(t.errors.byCode.session_expired, { id: SESSION_EXPIRED_TOAST })
      return
    case 'reload':
      // When it may not reload by itself, the screen of `outdated` already has the button.
      if (effect.asked) reloadNow()
      else reloadOnce(`protocol ${PROTOCOL}`)
  }
}

function open() {
  const url = new URL(API.SOCKET, getConfig().apiBaseUrl)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  const opened = new WebSocket(url)
  socket = opened
  // A socket that was replaced has nothing more to say.
  const current = (input: Input) => {
    if (socket === opened) dispatch(input)
  }
  opened.onopen = () => current({ type: 'opened' })
  opened.onclose = ({ code }) => current({ type: 'closed', code })
  opened.onmessage = (event: MessageEvent<unknown>) => {
    const message = read(event.data)
    if (message) current({ type: 'message', message })
  }
}

function close() {
  const closed = socket
  socket = null
  closed?.close()
}

function read(data: unknown): ServerMessage | null {
  try {
    const value: unknown = typeof data === 'string' ? JSON.parse(data) : null
    return value && typeof value === 'object' && 'type' in value ? (value as ServerMessage) : null
  } catch {
    return null
  }
}

function arm() {
  clearTimeout(timer)
  const times = Object.values(state.due)
  if (times.length === 0) return
  const due = Math.min(...times)
  timer = setTimeout(
    () => {
      const tick = () => dispatch({ type: 'tick' })
      if (performance.now() - due > SLEPT) timer = setTimeout(tick, 100)
      else tick()
    },
    Math.max(1, due - performance.now())
  )
}

/**
 * WS-AUTH-4: resolves when no register or login is in flight. Every one of them is a mutation, and
 * it stores its token before it ends. Waiting for some other mutation as well does no harm.
 */
function signInSettled(): Promise<void> {
  const cache = mutations?.getMutationCache()
  if (!cache || !mutations?.isMutating()) return Promise.resolve()
  return new Promise(resolve => {
    const stop = cache.subscribe(() => {
      if (mutations?.isMutating()) return
      stop()
      resolve()
    })
  })
}

/** Tells the client where to look for a sign-in in flight. */
export function watchMutationsOf(client: QueryClient) {
  mutations = client
}

function start() {
  started = true
  const readToken = () => dispatch({ type: 'token', token: getAuthToken() })
  const wake = () => dispatch({ type: 'wake' })

  readToken()
  subscribeToAuthChanges(readToken)
  // Another part of the page may find that it is old: not while a move is on its way.
  holdReload(() => state.pending !== null)
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') wake()
  })
  window.addEventListener('pageshow', event => {
    if (event.persisted) wake()
  })
  window.addEventListener('online', () => {
    wake()
    dispatch({ type: 'connect_now' })
  })
  window.addEventListener('offline', wake)
}
