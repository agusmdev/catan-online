/**
 * What the pages allow the browser to do: src/security-headers.ts. A browser reports each thing
 * that they do not allow, and fixtures.ts then fails the test, in every spec.
 */
import {
  test,
  expect,
  createGuest,
  FRONTEND_URL,
  gamePage,
  PASSWORD,
  playStep,
  startGame,
} from './fixtures'
import { t } from '../src/i18n/es'
import { startPagesOnline } from './support/site'

test('every answer has the security headers, and each page a nonce of its own', async ({
  request,
}) => {
  const policies = new Set<string>()
  for (const path of ['/', '/', '/login', '/no-existe', '/%E0%A4%A']) {
    const page = await request.get(path)
    const { 'content-security-policy': policy, ...headers } = page.headers()
    expect(policy, path).toContain("default-src 'none'")
    expect(policy).toContain("frame-ancestors 'none'")
    expect(policy).not.toMatch(/script-src[^;]*('unsafe-inline'|'unsafe-eval'|https?:)/)
    expect(headers).toMatchObject({
      'x-content-type-options': 'nosniff',
      'referrer-policy': 'strict-origin-when-cross-origin',
    })
    expect(headers['permissions-policy']).toContain('camera=()')
    expect(headers).not.toHaveProperty('strict-transport-security')
    policies.add(policy)
  }
  expect(policies.size).toBe(5)

  const file = await request.get('/favicon.svg')
  expect(file.headers()['x-content-type-options']).toBe('nosniff')

  // What a proxy that speaks https with the player says.
  const secure = await request.get('/', { headers: { 'X-Forwarded-Proto': 'https' } })
  expect(secure.headers()['strict-transport-security']).toBe('max-age=31536000')
})

test('a script that is not ours does not run, and no other page can frame ours', async ({
  browser,
}) => {
  // Not the fixture's page: there, what the browser reports here would fail the test.
  const context = await browser.newContext()
  const page = await context.newPage()
  await page.goto(`${FRONTEND_URL}/login`)
  const ran = await page.evaluate(() => {
    const script = document.createElement('script')
    script.textContent = 'window.injected = true'
    document.body.append(script)
    return 'injected' in window
  })
  expect(ran).toBe(false)

  await page.goto(`data:text/html,<iframe src="${FRONTEND_URL}/login"></iframe>`)
  await expect(async () => {
    expect(page.frames()[1].url()).toMatch(/^chrome-error:/)
  }).toPass()
  await context.close()
})

test('the pages for developers are closed online', async ({ page, request }) => {
  await page.goto('/dev/motor')
  await expect(page.getByRole('heading', { name: t.errors.notFound.title })).toBeHidden()
  const online = await startPagesOnline()
  try {
    for (const path of [
      '/dev',
      '/dev/motor',
      '/DEV/partida',
      '/%64ev/tablero?x=1',
      '/diseno',
      '/diseno/partida',
    ]) {
      expect((await request.get(online.url + path)).status(), path).toBe(404)
    }
    await page.goto(`${online.url}/dev/motor`)
    await expect(page.getByRole('heading', { name: t.errors.notFound.title })).toBeVisible()
    expect((await request.get(online.url)).status()).toBe(200)
  } finally {
    await online.stop()
  }
})

test('people play a few moves, and the browser reports nothing', async ({ api, loginAs }) => {
  const users = await Promise.all([createGuest(api), createGuest(api), createGuest(api)])
  const gameId = await startGame(api, users)
  const pages = await Promise.all(users.map(loginAs))
  await Promise.all(
    pages.map(async page => {
      await page.goto(`/partida/${gameId}`)
      await expect(gamePage(page).board).toBeVisible()
    })
  )

  const moves = new Set<string>()
  await expect(async () => {
    for (const page of pages) {
      const move = await playStep(page)
      if (move) moves.add(move)
    }
    expect([...moves]).toEqual(expect.arrayContaining(['roll', 'end']))
  }).toPass()
})

// A dialog of Radix and a toast of sonner add styles of their own.
test('a dialog and a toast show, and the browser reports nothing', async ({ authedPage: page }) => {
  await page.goto('/perfil')
  await page.getByRole('button', { name: t.account.remove.action }).click()
  const dialog = page.getByRole('alertdialog')
  await dialog.getByLabel(t.account.password.current).fill(PASSWORD)
  await dialog.getByRole('button', { name: t.account.remove.action }).click()
  await expect(page.getByText(t.account.remove.done)).toBeVisible()
})
