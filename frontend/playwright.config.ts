import { fileURLToPath } from 'node:url'
import { defineConfig, devices } from '@playwright/test'
import {
  BACKEND_PORT,
  BACKEND_URL,
  DB_CONTAINER,
  DB_PORT,
  FRONTEND_PORT,
  FRONTEND_URL,
  GOOGLE,
  MAIL,
  MAIL_FOLDER,
  MAIL_PORT,
  OPENID_PORT,
  OPENID_URL,
  REUSE,
  backendEnv,
  composePostgresImage,
} from './e2e/support/stack'

/**
 * End-to-end tests against the real stack: Postgres in Docker, the FastAPI
 * backend with real migrations, and the production build of the frontend on the
 * server the Dockerfile runs. No mocks.
 *
 * `bun run test:e2e` starts it all (webServer below), runs every .spec.ts
 * file in e2e/ and its subfolders, and stops them again. Specs import
 * { test, expect } from './fixtures'.
 */
const isCI = !!process.env.CI
// Each stack piece watches this PID and stops itself if the runner is killed.
const supervision = { E2E_RUNNER_PID: String(process.pid) }
// This run's frontend build. It is inside node_modules, so tools ignore it.
const E2E_BUILD_DIR = fileURLToPath(new URL(`node_modules/.e2e/${process.pid}`, import.meta.url))
// For the workers, which inherit it: e2e/support/site.ts starts one more site. Each worker reads this
// file again, with a pid of its own, and must keep what the runner said.
process.env.E2E_SITE_DIR ??= `${E2E_BUILD_DIR}/another-site`
process.env.E2E_SITE_RUNNER_PID ??= String(process.pid)
const frontendEnv = {
  ...supervision,
  E2E_BUILD_DIR,
  VITE_API_BASE_URL: BACKEND_URL,
}
const stopGracefully = { signal: 'SIGTERM', timeout: 15_000 } as const

export default defineConfig({
  testDir: './e2e',
  // Only .spec.ts files run: oxlint checks those for mocks (oxlint.config.ts).
  testMatch: '**/*.spec.ts',
  fullyParallel: true,
  forbidOnly: true,
  // A flaky e2e test is a bug to fix, not to retry.
  retries: 0,
  // Agents share one machine, so the default (half the CPUs) is too many: 4
  // workers hit the 30 s test limit under load.
  workers: 2,
  // CI reads the failures of a night from the JUnit file (tools/select-tests --missed).
  reporter: isCI
    ? [['list'], ['html', { open: 'never' }], ['junit', { outputFile: 'test-results/junit.xml' }]]
    : [['list']],
  // A busy machine can take a few seconds.
  expect: { timeout: 10_000 },
  use: {
    baseURL: FRONTEND_URL,
    // Every test records a trace, and a passed one throws it away. The film of the
    // page was a third of the suite's CPU time. The page's state at each step, the
    // network and the picture at the failure stay.
    trace: { mode: 'retain-on-failure', screenshots: false },
    screenshot: 'only-on-failure',
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
  ],

  // Started in order; each one must be ready before the next starts. The build
  // counts as ready at once, so it runs while the database and backend start.
  webServer: [
    {
      name: 'build',
      command: 'bash e2e/support/stack.sh build',
      env: frontendEnv,
      wait: { stdout: /e2e build started/ },
      gracefulShutdown: stopGracefully,
    },
    {
      name: 'db',
      command: 'bash e2e/support/stack.sh db',
      env: {
        ...supervision,
        E2E_REUSE: REUSE ? '1' : '',
        E2E_DB_CONTAINER: DB_CONTAINER,
        E2E_DB_PORT: String(DB_PORT),
        E2E_BACKEND_PORT: String(BACKEND_PORT), // to tell whether a running backend will be reused
        E2E_DB_IMAGE: composePostgresImage(),
      },
      wait: { stdout: /e2e db ready/ },
      stdout: 'pipe',
      timeout: 120_000,
      gracefulShutdown: stopGracefully,
    },
    {
      name: 'openid',
      command: 'bash e2e/support/stack.sh openid',
      url: `${OPENID_URL}/keys`,
      env: {
        ...supervision,
        E2E_OPENID_PORT: String(OPENID_PORT),
        E2E_CLIENT_ID: GOOGLE.GOOGLE_CLIENT_ID,
        E2E_CLIENT_SECRET: GOOGLE.GOOGLE_CLIENT_SECRET,
        E2E_REDIRECT_URI: GOOGLE.GOOGLE_REDIRECT_URI,
      },
      reuseExistingServer: REUSE,
      timeout: 60_000,
      gracefulShutdown: stopGracefully,
    },
    {
      name: 'mail',
      command: 'bash e2e/support/stack.sh mail',
      port: MAIL_PORT,
      env: {
        ...supervision,
        E2E_MAIL_PORT: String(MAIL_PORT),
        E2E_MAIL_FOLDER: MAIL_FOLDER,
      },
      reuseExistingServer: REUSE,
      timeout: 60_000,
      gracefulShutdown: stopGracefully,
    },
    {
      name: 'backend',
      command: 'bash e2e/support/stack.sh backend',
      url: `${BACKEND_URL}/health`,
      env: {
        ...supervision,
        E2E_BACKEND_PORT: String(BACKEND_PORT),
        ...backendEnv(FRONTEND_URL, { ...GOOGLE, ...MAIL }),
      },
      // Without REUSE, a server on the e2e ports is an error: it may belong to
      // another checkout, with other code and another database.
      reuseExistingServer: REUSE,
      timeout: 180_000,
      gracefulShutdown: stopGracefully,
    },
    {
      name: 'frontend',
      command: 'bash e2e/support/stack.sh frontend',
      url: FRONTEND_URL,
      env: { ...frontendEnv, E2E_FRONTEND_PORT: String(FRONTEND_PORT) },
      reuseExistingServer: REUSE,
      timeout: 120_000,
      gracefulShutdown: stopGracefully,
    },
  ],
})
