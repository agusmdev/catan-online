/**
 * Shared fixtures and helpers for every e2e spec.
 *
 *   import { test, expect } from './fixtures'
 *
 * Everything here drives the real stack that playwright.config.ts starts:
 * Postgres in Docker, the FastAPI backend (real migrations) and the frontend
 * dev server. Seed data through the backend's public HTTP API (helpers below).
 * Never mock: oxlint rejects page.route() & co. and mock libraries in e2e/.
 *
 * Adding a feature:
 *   1. Write e2e/<feature>.spec.ts that imports from './fixtures'.
 *   2. Put API helpers for the new resource here, next to registerUser().
 *   3. Visit every new page from a spec, and use every new endpoint in
 *      src/lib/api-endpoints.ts from a spec or a helper here. e2e/guards.spec.ts
 *      fails for a route or an endpoint that no test uses.
 *   4. Never skip a test, and never stub the network: oxlint fails on both.
 *
 * Running: `bun run test:e2e` starts the whole stack and stops it after. To keep
 * a stack you started yourself, set E2E_REUSE=1 (see playwright.config.ts).
 *
 * Fixtures:
 *   api         APIRequestContext with baseURL = the real backend (no auth header).
 *   user        A new user registered through POST /auth/register, with its session token.
 *   authedPage  A page in its own browser context, already signed in as `user`.
 *   loginAs     (user) => a new signed-in page for any other user.
 *   boardView   How the board is drawn, as the player's own setting. It is 'flat' unless a spec
 *               says `test.use({ boardView: 'low' })`: these browsers draw 3D without a graphics
 *               card, which is very slow. The 3D table has specs of its own.
 */
import { execFile } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'
import {
  test as base,
  expect,
  type APIRequestContext,
  type APIResponse,
  type BrowserContext,
  type Locator,
  type Page,
} from '@playwright/test'
import { t } from '../src/i18n/es'
import { AUTH_TOKEN_KEY } from '../src/lib/auth'
import { BOARD_VIEW_KEY, BOARD_VIEW_PATIENT_KEY, type BoardView } from '../src/types/board-view'
import type { Room, RoomSettings } from '../src/types/room'
import type { AuthSessionResponse } from '../src/types/auth'
import { BACKEND_URL, DB_URL, FRONTEND_URL } from './support/stack'

export { expect }
export type {
  APIRequestContext,
  Browser,
  BrowserContext,
  Locator,
  Page,
  Request,
} from '@playwright/test'
export { BACKEND_URL, FRONTEND_URL }

export interface TestUser {
  email: string
  /** The display name, different for every user. */
  name: string
  password: string
  /** Real session id from the backend. The app sends it as `Authorization: Bearer <token>`. */
  token: string
}

/** Meets the register form rules (8+ characters). */
export const PASSWORD = 'Correct-Horse-42'

/** A new address for every call, so tests never share users. Uses a real TLD: the backend rejects reserved ones. */
export function uniqueEmail(label = 'user'): string {
  return `e2e-${label}-${randomUUID()}@example.com`
}

/** Only consonants: the server reads "4" as "a" and "0" as "o", and one in 200 hex names was a bad word. */
function uniqueName(): string {
  const letter = (digit: string) => 'bcdfghjklmnpqrst'[parseInt(digit, 16)]
  return `E2E ${randomUUID().slice(0, 8).replace(/./g, letter)}`
}

async function expectOk(response: APIResponse, what: string): Promise<void> {
  if (!response.ok()) {
    throw new Error(`${what} failed: HTTP ${response.status()} ${await response.text()}`)
  }
}

export function authHeaders(user: Pick<TestUser, 'token'>): Record<string, string> {
  return { Authorization: `Bearer ${user.token}` }
}

// ---------------------------------------------------------------------------
// Real backend API helpers (seeding and checking state). Add new resources here.
// ---------------------------------------------------------------------------

export async function registerUser(
  api: APIRequestContext,
  email = uniqueEmail(),
  password = PASSWORD
): Promise<TestUser> {
  const name = uniqueName()
  const data = { email, raw_password: password, display_name: name }
  const response = await api.post('/auth/register', { data })
  await expectOk(response, `POST /auth/register (${email})`)
  const session = (await response.json()) as AuthSessionResponse
  return { email, name, password, token: session.id }
}

/** A guest, as "Jugar sin cuenta" makes one. It has no email and no password. */
export async function createGuest(api: APIRequestContext, name = uniqueName()): Promise<TestUser> {
  const response = await api.post('/auth/guest', { data: { display_name: name, avatar: 'oak' } })
  await expectOk(response, 'POST /auth/guest')
  const session = (await response.json()) as AuthSessionResponse
  return { email: '', name, password: '', token: session.id }
}

/** Signs in through POST /auth/login and returns the new session token. */
export async function loginUser(
  api: APIRequestContext,
  email: string,
  password: string
): Promise<string> {
  const response = await api.post('/auth/login', { data: { email, password } })
  await expectOk(response, `POST /auth/login (${email})`)
  return ((await response.json()) as AuthSessionResponse).id
}

/** A private room of `host`, for 4 on the variable board unless `settings` says otherwise. */
export async function createRoom(
  api: APIRequestContext,
  host: TestUser,
  settings: Partial<RoomSettings> = {}
): Promise<Room> {
  const response = await api.post('/rooms', {
    headers: authHeaders(host),
    data: { board: 'variable', players: 4, turn_seconds: 90, bots: 'medium', ...settings },
  })
  await expectOk(response, 'POST /rooms')
  return (await response.json()) as Room
}

export async function joinRoom(
  api: APIRequestContext,
  user: TestUser,
  code: string
): Promise<Room> {
  const response = await api.post('/rooms/join', { headers: authHeaders(user), data: { code } })
  await expectOk(response, 'POST /rooms/join')
  return (await response.json()) as Room
}

/** The id of a user, as others see it. */
export async function userId(api: APIRequestContext, user: TestUser): Promise<string> {
  const response = await api.get('/users/me', { headers: authHeaders(user) })
  await expectOk(response, 'GET /users/me')
  return ((await response.json()) as { id: string }).id
}

export async function friendCode(api: APIRequestContext, user: TestUser): Promise<string> {
  const response = await api.get('/friends/code', { headers: authHeaders(user) })
  await expectOk(response, 'GET /friends/code')
  return ((await response.json()) as { code: string }).code
}

export async function askFriend(api: APIRequestContext, from: TestUser, to: TestUser) {
  const data = { code: await friendCode(api, to) }
  const response = await api.post('/friends/requests', { headers: authHeaders(from), data })
  await expectOk(response, 'POST /friends/requests')
}

export async function befriend(api: APIRequestContext, one: TestUser, other: TestUser) {
  await askFriend(api, one, other)
  const path = `/friends/requests/${await userId(api, one)}/accept`
  await expectOk(await api.post(path, { headers: authHeaders(other) }), 'POST accept')
}

/** Invites a friend to the waiting room where `from` is. */
export async function inviteFriend(
  api: APIRequestContext,
  from: TestUser,
  to: TestUser,
  room: Room
) {
  const data = { room_id: room.room_id, user_id: await userId(api, to) }
  const response = await api.post('/friends/invitations', { headers: authHeaders(from), data })
  await expectOk(response, 'POST /friends/invitations')
}

// ---------------------------------------------------------------------------
// UI helpers
// ---------------------------------------------------------------------------

/** Error toasts (sonner). Assert with toContainText(title) and the text of the error code (t.errors.byCode). */
export function errorToast(page: Page) {
  return page.locator('[data-sonner-toast][data-type="error"]')
}

/** The link in the header to the player's own profile: on screen, it says who is signed in. */
export function profileLink(page: Page, name: string) {
  return page
    .getByRole('navigation')
    .getByRole('link', { name: t.account.profile.open(name), exact: true })
}

/** The value the app keeps in localStorage for the session, or null when signed out. */
export function storedToken(page: Page): Promise<string | null> {
  return page.evaluate(key => window.localStorage.getItem(key), AUTH_TOKEN_KEY)
}

// ---------------------------------------------------------------------------
// Games
// ---------------------------------------------------------------------------

/** Starts a game between these users, who sit in this order, and returns its id. No turn timer. */
export async function startGame(
  api: APIRequestContext,
  users: TestUser[],
  board: 'fixed' | 'variable' = 'fixed',
  more: Partial<RoomSettings> = {}
): Promise<string> {
  const [host, ...guests] = users
  const settings = {
    board,
    players: users.length as RoomSettings['players'],
    turn_seconds: null,
    bots: null,
    ...more,
  }
  const { room_id, code } = await createRoom(api, host, settings)
  for (const guest of guests) {
    await joinRoom(api, guest, code)
    const headers = authHeaders(guest)
    await expectOk(
      await api.put(`/rooms/${room_id}/ready`, { headers, data: { ready: true } }),
      'PUT /rooms/{id}/ready'
    )
  }
  const started = await api.post(`/rooms/${room_id}/start`, { headers: authHeaders(host) })
  await expectOk(started, 'POST /rooms/{id}/start')
  const { game_id } = (await started.json()) as Room
  if (!game_id) throw new Error('the room started without a game')
  return game_id
}

const run = promisify(execFile)
const BACKEND = fileURLToPath(new URL('../../backend', import.meta.url))
const PAST_GAME = fileURLToPath(new URL('support/past-game.py', import.meta.url))

/**
 * A finished game of these people, from seat 0, and a bot for each null. The real engine plays it,
 * always the same one, and it goes straight into the database: through the API it would take
 * minutes. `rulesVersion` says that it was played with other rules, so it has no replay.
 * `recorded` is a file of contracts/games, to store that game. `expansion` is played by the bots.
 */
export async function storeFinishedGame(
  api: APIRequestContext,
  users: (TestUser | null)[],
  {
    rulesVersion,
    recorded,
    expansion,
  }: {
    rulesVersion?: number
    recorded?: string
    expansion?: NonNullable<RoomSettings['expansion']>
  } = {}
): Promise<string> {
  const ids = await Promise.all(
    users.map(async user => {
      if (!user) return '-'
      const response = await api.get('/users/me', { headers: authHeaders(user) })
      await expectOk(response, 'GET /users/me')
      return ((await response.json()) as { id: string }).id
    })
  )
  const { stdout } = await run(
    'uv',
    ['run', '--frozen', 'python', PAST_GAME, DB_URL, recorded ?? '5', ...ids],
    {
      cwd: BACKEND,
      env: {
        ...process.env,
        ...(rulesVersion && { RULES_VERSION: String(rulesVersion) }),
        ...(expansion && { EXPANSION: JSON.stringify(expansion) }),
      },
    }
  )
  return stdout.trim()
}

/** The parts of the game page that specs use, by what a player reads. */
export const gamePage = (page: Page) => ({
  board: page.getByRole('region', { name: t.board.label }),
  hand: page.getByRole('list', { name: t.hand.title }),
  /** Where a piece may go now. */
  places: page.getByRole('group', { name: /^Lugares/ }).getByRole('button'),
  /** Confirms the piece on trial. There is none before a place is chosen. */
  placePiece: page.getByRole('button', {
    name: new RegExp(`^(${Object.values(t.placing.confirmHere).join('|')})$`),
  }),
  /** All that the bar for placing says. What is said aloud can have the same words. */
  asks: (words: string) =>
    page.locator('p[role=status]').and(page.getByText(words, { exact: true })),
  roll: page.getByRole('button', { name: t.status.turn.roll, exact: true }),
  end: page.getByRole('button', { name: t.status.turn.end, exact: true }),
  discard: page.getByRole('button', { name: /^Descartar \d/ }),
  steal: page.getByRole('button', { name: /^Robar a/ }),
  /** The note over the board while the line is lost. The voice of the screen reader is not in it. */
  lost: page
    .getByText(t.connection.note.reconnecting)
    .and(page.locator(':not([data-testid="aloud"] *)')),
  /** Which turn it is. There is none before the first. */
  turn: page.getByText(/^Turno \d+$/),
})

/**
 * Does the one thing that the rules ask of this player now, as a person would: roll, place, discard,
 * steal, or end the turn. Returns what it did, or null when the game waits for someone else.
 */
export async function playStep(
  page: Page,
  isDone: () => Promise<boolean> = async () => false
): Promise<'roll' | 'place' | 'discard' | 'steal' | 'end' | null> {
  const game = gamePage(page)
  if (await game.discard.isVisible()) {
    while (!(await isReady(game.discard))) {
      await page.locator('[data-add]:not([aria-disabled="true"])').first().click()
    }
    await game.discard.click()
    await expect(game.discard).toBeHidden()
    return 'discard'
  }
  if (await game.steal.first().isVisible()) {
    await clickIfReady(game.steal.first())
    await expect(game.steal).toHaveCount(0)
    return 'steal'
  }
  if (await game.places.first().isVisible()) {
    await game.places.first().press('Enter')
    await game.placePiece.click()
    return 'place'
  }
  // These two may be what the caller waits for, and may have become ready since it last looked.
  for (const [button, step] of [
    [game.roll, 'roll'],
    [game.end, 'end'],
  ] as const) {
    if (!(await isReady(button))) continue
    if (await isDone()) return null
    if (await clickIfReady(button)) return step
  }
  return null
}

/**
 * Presses a button of the action bar until it did what it does: until `leadsTo` is there, or the
 * button itself is gone. For the first press on a page: the bar gets its buttons in two steps, and one
 * that has just changed lets no press through for half a second (lib/settle.ts). A person presses again.
 */
export const pressUntil = (target: Locator, leadsTo?: Locator) =>
  expect(async () => {
    const isDone = leadsTo ? await leadsTo.isVisible() : !(await target.isVisible())
    if (!isDone) await target.click({ timeout: 2000 })
    if (leadsTo) await expect(leadsTo).toBeVisible({ timeout: 2000 })
    else await expect(target).toHaveCount(0, { timeout: 2000 })
  }).toPass({ timeout: 20_000 })

/** Visible and enabled at this moment. `isEnabled()` would wait for a button that is not there. */
export const isReady = (button: Locator) =>
  button.and(button.page().locator(':enabled')).first().isVisible()

/** An update may take the button away between the look and the click: then nothing was done. */
async function clickIfReady(button: Locator): Promise<boolean> {
  if (!(await isReady(button))) return false
  // On a busy machine the page can take the click and answer Playwright too late. So the button itself
  // says whether it was clicked: one that is covered, disabled or gone never does.
  const element = await button.elementHandle({ timeout: 1000 }).catch(() => null)
  if (!element) return false
  const clicked = await element.evaluateHandle(shown => {
    const seen = { click: false }
    shown.addEventListener('click', () => (seen.click = true), { capture: true, once: true })
    return seen
  })
  return button.click({ timeout: 1000 }).then(
    () => true,
    () => clicked.evaluate(seen => seen.click)
  )
}

// ---------------------------------------------------------------------------
// Fixtures
// ---------------------------------------------------------------------------

/**
 * Watches every page of a browser context during one test. An uncaught exception in the app (React
 * hydration errors included) and something that its security headers refuse fail the test. Call the
 * returned function after the test to check.
 *
 * When Docker on the same machine starts containers, Chromium can abort requests with
 * net::ERR_NETWORK_CHANGED, even to 127.0.0.1. A page that loses its files that way loads again by
 * itself (src/lib/page-files.ts), as it does for a player: nothing here helps it.
 */
function watchContext(context: BrowserContext): () => void {
  const errors: string[] = []
  context.on('weberror', webError => {
    const error = webError.error()
    const url = webError.page()?.url() ?? ''
    errors.push(`${url}\n${error.stack || `${error.name}: ${error.message}`}`)
  })
  context.on('console', message => {
    // src/security-headers.ts does not allow something that the app does.
    if (message.text().includes('Content Security Policy')) errors.push(message.text())
  })

  return () => {
    if (errors.length > 0) throw new Error(`Uncaught errors in the app:\n\n${errors.join('\n\n')}`)
  }
}

/** What this browser keeps for the site before the first page. */
const siteStorage = (values: Record<string, string>) => ({
  origin: FRONTEND_URL,
  localStorage: Object.entries(values).map(([name, value]) => ({ name, value })),
})

/** With a 3D view the page also has to be patient: it would leave a level that draws this slowly. */
const viewStorage = (view: BoardView): Record<string, string> => ({
  [BOARD_VIEW_KEY]: view,
  ...(view !== 'flat' && { [BOARD_VIEW_PATIENT_KEY]: 'yes' }),
})

interface Fixtures {
  boardView: BoardView
  api: APIRequestContext
  user: TestUser
  loginAs: (user: TestUser) => Promise<Page>
  authedPage: Page
}

export const test = base.extend<Fixtures>({
  boardView: ['flat', { option: true }],

  storageState: async ({ boardView }, use) => {
    await use({ cookies: [], origins: [siteStorage(viewStorage(boardView))] })
  },

  context: async ({ context }, use) => {
    const assertNoPageErrors = watchContext(context)
    await use(context)
    assertNoPageErrors()
  },

  api: async ({ playwright }, use) => {
    const api = await playwright.request.newContext({ baseURL: BACKEND_URL })
    await use(api)
    await api.dispose()
  },

  user: async ({ api }, use) => {
    await use(await registerUser(api))
  },

  loginAs: async ({ browser, boardView }, use) => {
    const opened: { context: BrowserContext; assertNoPageErrors: () => void }[] = []
    await use(async user => {
      // The same thing a real sign-in leaves behind: the session token in localStorage.
      const context = await browser.newContext({
        storageState: {
          cookies: [],
          origins: [siteStorage({ [AUTH_TOKEN_KEY]: user.token, ...viewStorage(boardView) })],
        },
      })
      opened.push({ context, assertNoPageErrors: watchContext(context) })
      return context.newPage()
    })
    for (const { context } of opened) await context.close()
    for (const { assertNoPageErrors } of opened) assertNoPageErrors()
  },

  authedPage: async ({ loginAs, user }, use) => {
    await use(await loginAs(user))
  },
})

/** Presses "Continuar con Google" and chooses an account on the provider's page. */
export async function continueWithGoogle(page: Page, email: string, name = '') {
  await page.getByRole('button', { name: t.auth.oauth.google }).click()
  await page.getByLabel('Email').fill(email)
  await page.getByLabel('Name').fill(name)
  await page.getByRole('button', { name: 'Continue' }).click()
}
