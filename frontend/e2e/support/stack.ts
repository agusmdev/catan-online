/**
 * Where the e2e stack runs. playwright.config.ts starts it, fixtures.ts talks to it.
 *
 * Each run picks free ports, so it never touches a running dev environment or
 * another checkout's run. Set E2E_DB_PORT, E2E_BACKEND_PORT or
 * E2E_FRONTEND_PORT to choose them. With E2E_REUSE=1 the ports are fixed
 * (see PORTS), so a second run finds the stack the first one left.
 * The e2e frontend does not start the TanStack devtools event bus (fixed port
 * 42069, see vite.config.ts), so no other port is shared.
 */
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const PORTS = {
  E2E_DB_PORT: 55432,
  E2E_BACKEND_PORT: 59095,
  E2E_FRONTEND_PORT: 53000,
  E2E_OPENID_PORT: 59096,
  E2E_MAIL_PORT: 59097,
}
type PortName = keyof typeof PORTS

/** Binds `count` ports at once (so they differ), then frees them. Synchronous: the config cannot await. */
export function freePorts(count: number): number[] {
  const script = `
    const net = require('node:net')
    const servers = Array.from({ length: ${count} }, () => net.createServer())
    Promise.all(servers.map((s) => new Promise((ok) => s.listen(0, '127.0.0.1', ok)))).then(() => {
      process.stdout.write(servers.map((s) => s.address().port).join(','))
      servers.forEach((s) => s.close())
    })`
  return execFileSync(process.execPath, ['-e', script], { encoding: 'utf8' }).split(',').map(Number)
}

/** Reuse a stack that is already running (E2E_REUSE=1, never in CI). playwright.config.ts reads this too. */
export const REUSE = !process.env.CI && !!process.env.E2E_REUSE

// The runner loads this file first and writes the chosen ports to process.env.
// Its worker processes inherit that env, so every process sees the same ports.
// A runner that stays alive between runs (the VS Code extension) keeps them.
const unset = (Object.keys(PORTS) as PortName[]).filter(name => !process.env[name])
const picked =
  REUSE || unset.length === 0 ? unset.map(name => PORTS[name]) : freePorts(unset.length)
unset.forEach((name, i) => (process.env[name] = String(picked[i])))

function portFromEnv(name: PortName): number {
  const value = Number(process.env[name])
  if (!Number.isInteger(value) || value <= 0) throw new Error(`${name} must be a port number`)
  return value
}

export const DB_PORT = portFromEnv('E2E_DB_PORT')
export const BACKEND_PORT = portFromEnv('E2E_BACKEND_PORT')
export const FRONTEND_PORT = portFromEnv('E2E_FRONTEND_PORT')
export const OPENID_PORT = portFromEnv('E2E_OPENID_PORT')
export const MAIL_PORT = portFromEnv('E2E_MAIL_PORT')

// 127.0.0.1 everywhere: "localhost" can resolve to ::1 first, and the browser
// origin must match the backend's CORS setting (FRONTEND_URL) exactly.
export const BACKEND_URL = `http://127.0.0.1:${BACKEND_PORT}`
export const FRONTEND_URL = `http://127.0.0.1:${FRONTEND_PORT}`

/** The OpenID server that stands where Google does: backend/tests/e2e/openid_server.py. */
export const OPENID_URL = `http://127.0.0.1:${OPENID_PORT}`

/** Where the catch-all mail server (backend/tests/e2e/mail_server.py) puts every email. */
export const MAIL_FOLDER = join(tmpdir(), `comarca-e2e-mail-${MAIL_PORT}`)

export const DB_CONTAINER = `e2e-postgres-${DB_PORT}`
export const DB_URL = `postgresql://app:app@127.0.0.1:${DB_PORT}/app`

/** Same Postgres image as the `db` service in ../docker-compose.yml, so e2e runs on the real version. */
export function composePostgresImage(): string {
  if (process.env.E2E_DB_IMAGE) return process.env.E2E_DB_IMAGE
  const composeFile = fileURLToPath(new URL('../../../docker-compose.yml', import.meta.url))
  const compose = readFileSync(composeFile, 'utf8')
  const image = /^ {2}db:\s*\n(?: {4}.*\n)*? {4}image:\s*(\S+)/m.exec(compose)?.[1]
  if (!image) {
    throw new Error(`No image for the "db" service in ${composeFile}. Set E2E_DB_IMAGE.`)
  }
  return image
}

/** The settings of an e2e backend. Explicit, so a developer's backend/.env cannot leak into the run. */
export function backendEnv(frontendUrl: string, more: Record<string, string>) {
  return {
    DB_URL,
    DB_POOL_PRE_PING: 'true',
    FRONTEND_URL: frontendUrl,
    ENVIRONMENT: 'test',
    PASSWORD_HASH_COST: 'minimal', // hashing is most of the CPU time of a registration
    LOG_LEVEL: 'ERROR', // 5xx and crashes only; 4xx are expected in these tests
    SENTRY_DSN: '',
    // A private game that nobody opens ends this soon: the way to an ended game.
    EMPTY_GAME_SECONDS: '20',
    // The people of every test come from this one address.
    GUEST_LIMIT_PER_HOUR: '1000',
    REGISTRATION_LIMIT_PER_HOUR: '1000',
    EMAIL_SIGN_UP: 'true', // `registerUser`. No page offers it
    // Each part of an expansion is tested before all of it is there.
    UNFINISHED_EXPANSIONS: 'true',
    // Short, so that a spec can wait for what a spectator sees.
    SPECTATOR_DELAY_SECONDS: '2',
    // A full machine makes a server late, and then it refuses what is new. The tests about that
    // are backend/tests/e2e/test_busy.py.
    BUSY_LAG_MS: '1000000',
    EMAIL_LIMIT_PER_HOUR: '1000',
    EMAIL_SEARCH_SECONDS: '0.2',
    // No emails, unless `more` has MAIL.
    SMTP_HOST: '',
    SMTP_USER: '',
    SMTP_PASSWORD: '',
    MAIL_FROM: '',
    ...more,
  }
}

/** Google is set up, and is our own OpenID server. */
export const GOOGLE = {
  GOOGLE_CLIENT_ID: 'e2e-client-id',
  GOOGLE_CLIENT_SECRET: 'e2e-client-secret',
  GOOGLE_REDIRECT_URI: `${BACKEND_URL}/auth/oauth/google/callback`,
  GOOGLE_TEST_SERVER: OPENID_URL,
}

/** A new installation: nobody gave it credentials. */
export const NO_GOOGLE = { GOOGLE_CLIENT_ID: '', GOOGLE_CLIENT_SECRET: '', GOOGLE_TEST_SERVER: '' }

/** Emails work, and all of them go to our own mail server. */
export const MAIL = {
  SMTP_HOST: '127.0.0.1',
  SMTP_PORT: String(MAIL_PORT),
  SMTP_TLS: 'none',
  MAIL_FROM: 'game@example.com',
}
