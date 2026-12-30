import {
  type Page,
  type Request,
  type TestUser,
  test,
  expect,
  authHeaders,
  continueWithGoogle,
  createRoom,
  errorToast,
  profileLink,
  registerUser,
  storedToken,
  uniqueEmail,
} from './fixtures'
import { t } from '../src/i18n/es'

async function fillLoginForm(page: Page, email: string, password: string) {
  await page.getByLabel(t.auth.fields.email).fill(email)
  await page.getByLabel(t.auth.fields.password).fill(password)
}

async function logout(page: Page) {
  await page.goto('/perfil')
  await page.getByRole('button', { name: t.auth.signOut }).click()
}

const loginLink = (page: Page) =>
  page.getByRole('navigation').getByRole('link', { name: t.auth.signIn })

test('an unknown address shows a page in Spanish with a way back', async ({ page }) => {
  await page.goto('/no-existe')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('No encontramos esta página')
  await page.getByRole('main').getByRole('link', { name: t.errors.notFound.backHome }).click()
  await expect(page).toHaveURL('/')
})

test('an unknown address under a signed-in page shows the same page', async ({
  authedPage: page,
  user,
}) => {
  await page.goto('/home/no-existe')
  await expect(page.getByRole('heading', { name: t.errors.notFound.title })).toBeVisible()
  await expect(profileLink(page, user.name)).toBeVisible()
  await page.getByRole('link', { name: t.errors.notFound.backHome }).click()
  // The landing page is for visitors: a player goes on to the home page.
  await expect(page).toHaveURL('/home')
})

test('an address with a broken escape shows the page in Spanish', async ({ page }) => {
  const response = await page.goto('/%E0%A4%A')
  expect(response?.status()).toBe(404)
  await expect(page.getByRole('heading', { name: t.errors.notFound.title })).toBeVisible()
  await page.getByRole('link', { name: t.errors.notFound.backHome }).click()
  await expect(page).toHaveURL('/')
})

test('a crash on the server shows a page in Spanish, not the raw error', async ({ page }) => {
  // No page crashes on purpose. The server has no functions, so a call to one fails for real. It
  // has to come from a page of the site: TanStack Start refuses the others before anything runs.
  const crash = '/_serverFn/no-existe?x=1'
  await page.goto('/login')
  const answer = page.waitForResponse(response => response.url().endsWith(crash))
  await page.evaluate(path => window.location.assign(path), crash)
  expect((await answer).status()).toBe(500)
  await expect(page.getByRole('heading', { name: t.errors.crash.title })).toBeVisible()
  await expect(page.locator('body')).not.toContainText('unhandled')
  await expect(page.getByRole('link', { name: t.common.retry })).toHaveAttribute('href', crash)
})

test('an account is made with Google, and with no email form', async ({ page }) => {
  await page.goto('/register')
  await expect(page.getByRole('button', { name: t.auth.oauth.google })).toBeEnabled()
  await expect(page.locator('main input:visible')).toHaveCount(0)
  await continueWithGoogle(page, uniqueEmail('register'), 'Ada Prueba')

  await expect(page).toHaveURL('/home')
  await expect(profileLink(page, 'Ada Prueba')).toBeVisible()
})

test.describe('login', () => {
  test('signs in with the right password', async ({ page, user }) => {
    await page.goto('/login')
    await fillLoginForm(page, user.email, user.password)
    await page.getByRole('button', { name: t.auth.signIn }).click()

    await expect(page).toHaveURL('/home')
    await expect(profileLink(page, user.name)).toBeVisible()
  })

  test('signing in as another user over a session shows only the new user', async ({
    api,
    user,
    authedPage: page,
  }) => {
    const other = await registerUser(api)
    await page.goto('/home')
    await expect(profileLink(page, user.name)).toBeVisible()

    await page.goto('/login')
    // The first user's data is in the cache.
    await expect(profileLink(page, user.name)).toBeVisible()
    await fillLoginForm(page, other.email, other.password)
    await page.getByRole('button', { name: t.auth.signIn }).click()
    await expect(page).toHaveURL('/home')

    await expect(profileLink(page, other.name)).toBeVisible()
    await expect(profileLink(page, user.name)).toHaveCount(0)
    expect(await storedToken(page)).not.toBe(user.token)
    // The replaced session is revoked on the server, not only forgotten.
    await expect
      .poll(async () => (await api.get('/users/me', { headers: authHeaders(user) })).status())
      .toBe(401)
  })

  test('accepts the email in any letter case', async ({ page, user }) => {
    // The backend stores and compares emails in lowercase.
    await page.goto('/login')
    await fillLoginForm(page, user.email.toUpperCase(), user.password)
    await page.getByRole('button', { name: t.auth.signIn }).click()

    await expect(page).toHaveURL('/home')
    await expect(profileLink(page, user.name)).toBeVisible()
  })

  test('ignores a redirect target that is not a path in the app', async ({ page, user }) => {
    for (const target of ['https://example.org/', '//example.org/', 'javascript:alert(1)']) {
      await page.goto(`/login?redirect=${encodeURIComponent(target)}`)
      await fillLoginForm(page, user.email, user.password)
      await page.getByRole('button', { name: t.auth.signIn }).click()
      await expect(page).toHaveURL('/home')
      await logout(page)
      await expect(page).toHaveURL('/login')
    }
  })

  test('explains the backend error for a wrong password', async ({ page, user }) => {
    await page.goto('/login')
    await fillLoginForm(page, user.email, 'Wrong-Password-1')
    const responsePromise = page.waitForResponse(r => r.url().endsWith('/auth/login'))
    await page.getByRole('button', { name: t.auth.signIn }).click()

    const response = await responsePromise
    expect(response.status()).toBe(401)
    const { detail } = await response.json()
    await expect(errorToast(page)).toContainText(t.auth.login.failed)
    await expect(errorToast(page)).toContainText(t.errors.byCode.authentication_error)
    await expect(errorToast(page)).not.toContainText(detail)
    await expect(page).toHaveURL('/login')
    await expect(loginLink(page)).toBeVisible()
  })

  test('a wrong password does not sign out a signed-in user', async ({
    authedPage: page,
    user,
  }) => {
    await page.goto('/login')
    const token = await storedToken(page)
    expect(token).not.toBeNull()
    await fillLoginForm(page, user.email, 'Wrong-Password-1')
    const responsePromise = page.waitForResponse(r => r.url().endsWith('/auth/login'))
    await page.getByRole('button', { name: t.auth.signIn }).click()

    const response = await responsePromise
    expect(response.status()).toBe(401)
    expect(response.request().headers()['authorization']).toBeUndefined()
    const { detail } = await response.json()
    await expect(errorToast(page)).toContainText(t.auth.login.failed)
    await expect(errorToast(page)).toContainText(t.errors.byCode.authentication_error)
    await expect(errorToast(page)).not.toContainText(detail)
    await expect(errorToast(page)).not.toContainText(t.errors.byCode.session_expired)
    expect(await storedToken(page)).toBe(token)

    await page.goto('/home')
    await expect(page).toHaveURL('/home')
    await expect(profileLink(page, user.name)).toBeVisible()
  })

  test('requires email and password', async ({ page }) => {
    await page.goto('/login')
    await page.getByRole('button', { name: t.auth.signIn }).click()

    await expect(page.getByText(t.auth.validation.email)).toBeVisible()
    await expect(page.getByText(t.auth.validation.passwordRequired)).toBeVisible()
  })

  test('links to the register page and back', async ({ page }) => {
    await page.goto('/login')
    await page.getByRole('main').getByRole('link', { name: t.auth.signUp }).click()
    await expect(page).toHaveURL('/register')
    await page.getByRole('main').getByRole('link', { name: t.auth.signIn }).click()
    await expect(page).toHaveURL('/login')
  })
})

test.describe('session', () => {
  test('a protected page sends anonymous users to login and back after sign-in', async ({
    page,
    user,
  }) => {
    await page.goto('/home')
    await expect(page).toHaveURL('/login?redirect=%2Fhome')

    await fillLoginForm(page, user.email, user.password)
    await page.getByRole('button', { name: t.auth.signIn }).click()
    await expect(page).toHaveURL('/home')
    await expect(profileLink(page, user.name)).toBeVisible()
  })

  test('survives a page reload', async ({ authedPage: page, user }) => {
    await page.goto('/home')
    await expect(profileLink(page, user.name)).toBeVisible()

    await page.reload()
    await expect(page).toHaveURL('/home')
    await expect(profileLink(page, user.name)).toBeVisible()
  })

  test('logout ends the session on the backend too', async ({ authedPage: page, user, api }) => {
    await logout(page)

    await expect(page).toHaveURL('/login')
    await expect(loginLink(page)).toBeVisible()
    // Signing out on purpose is not an ended session.
    await expect(errorToast(page)).toHaveCount(0)
    expect(await storedToken(page)).toBeNull()
    expect((await api.get('/users/me', { headers: authHeaders(user) })).status()).toBe(401)

    await page.goto('/home')
    await expect(page).toHaveURL('/login?redirect=%2Fhome')
  })

  test('a session revoked on the backend sends the user to login', async ({
    authedPage: page,
    user,
    api,
  }) => {
    const unanswered = new Set<Request>()
    let lastAnswer = 0
    const answered = (request: Request) => {
      if (unanswered.delete(request)) lastAnswer = Date.now()
    }
    page.on('request', request => unanswered.add(request))
    page.on('requestfinished', answered)
    page.on('requestfailed', answered)
    await page.goto('/perfil')
    await expect(page.getByLabel(t.account.fields.name)).toHaveValue(user.name)
    // Any question that is still open would find out alone, and the page would be gone.
    await expect
      .poll(() => unanswered.size === 0 && Date.now() - lastAnswer > 500, { timeout: 15_000 })
      .toBe(true)
    // Revoke the session elsewhere (another device, an admin, expiry).
    expect((await api.post('/auth/logout', { headers: authHeaders(user) })).ok()).toBe(true)

    // Go to another page inside the app: it asks the backend again.
    // A request, because an answer may still belong to a question from before.
    const asked = page.waitForRequest(request => request.url().endsWith('/users/me'))
    await page.getByRole('link', { name: t.common.nav.home }).click()

    // Back to login, and back to this page after signing in again.
    expect((await (await asked).response())?.status()).toBe(401)
    await expect(page).toHaveURL('/login?redirect=%2Fhome')
    await expect(errorToast(page)).toHaveText('Tu sesión terminó. Inicia sesión de nuevo.')
    await expect(loginLink(page)).toBeVisible()
    expect(await storedToken(page)).toBeNull()
  })

  test('another tab follows at once when somebody signs out, and when somebody else signs in', async ({
    authedPage: page,
    api,
    user,
  }) => {
    await createRoom(api, user)
    const otherTab = await page.context().newPage()
    await otherTab.goto('/perfil')
    await otherTab.getByLabel(t.account.fields.name).fill('Sin guardar')

    await logout(page)
    // By itself, without a request that fails: nothing typed there could be saved any more.
    await expect(otherTab).toHaveURL('/login?redirect=%2Fperfil')
    await expect(errorToast(otherTab)).toHaveCount(0)

    // Back in, and then somebody else on top, each time in the first tab only.
    const signIn = async (who: TestUser) => {
      await page.goto('/login')
      await page.getByLabel(t.auth.fields.email).fill(who.email)
      await page.getByLabel(t.auth.fields.password, { exact: true }).fill(who.password)
      await page.getByRole('button', { name: t.auth.signIn }).click()
      await expect(profileLink(page, who.name)).toBeVisible()
    }
    await signIn(user)
    await otherTab.goto('/home')
    const game = otherTab.locator('main a[href^="/sala/"]')
    await expect(game).toBeVisible()
    const somebody = await registerUser(api)
    await signIn(somebody)
    await expect(profileLink(otherTab, somebody.name)).toBeVisible()
    await expect(game).toHaveCount(0)
  })
})
