import {
  type Page,
  test,
  expect,
  BACKEND_URL,
  authHeaders,
  continueWithGoogle,
  createGuest,
  loginUser,
  profileLink,
  registerUser,
  storedToken,
  uniqueEmail,
} from './fixtures'
import { t } from '../src/i18n/es'
import { startSiteWithoutGoogle } from './support/site'
import { ageSessions } from './support/sessions'

// Google is the OpenID server of the backend suite (backend/tests/e2e/openid_server.py). These
// tests go the whole way in the browser: the button, the provider's own page, and back.

const googleButton = (page: Page) => page.getByRole('button', { name: t.auth.oauth.google })

test('a new person signs in with Google and lands where they wanted to go', async ({
  page,
  api,
}) => {
  const providers = await api.get('/auth/oauth/providers')
  expect(await providers.json()).toEqual({ providers: ['google'] })
  const email = uniqueEmail('google')

  await page.goto('/login?redirect=%2Fperfil')
  const provider = 'google'
  const started = page.waitForRequest(`${BACKEND_URL}${`/auth/oauth/${provider}/start`}`)
  await continueWithGoogle(page, email, 'Lucía Pérez')
  expect((await started).method()).toBe('POST')

  await expect(page).toHaveURL('/perfil')
  await expect(profileLink(page, 'Lucía Pérez')).toBeVisible()
  await expect(page.getByLabel(t.auth.fields.email)).toHaveValue(email)
  // The session is not in the history: "back" does not find the callback.
  await page.goBack()
  await expect(page).not.toHaveURL(/\/oauth\/callback/)
})

test('a guest turns into an account with Google and keeps everything', async ({ api, loginAs }) => {
  const guest = await createGuest(api)
  const before = await (await api.get('/users/me', { headers: authHeaders(guest) })).json()
  const page = await loginAs(guest)
  await page.goto('/perfil')
  await page.getByRole('link', { name: t.account.guest.upgrade }).click()
  const email = uniqueEmail('google-guest')
  await continueWithGoogle(page, email, 'Otro Nombre')

  await expect(page).toHaveURL('/home')
  await expect(profileLink(page, guest.name)).toBeVisible()
  const token = (await storedToken(page))!
  const after = await (await api.get('/users/me', { headers: authHeaders({ token }) })).json()
  expect(after).toMatchObject({ id: before.id, avatar: before.avatar, email, is_guest: false })
})

test('a guest stays a guest when the Google account already has a player', async ({
  page,
  api,
  loginAs,
}) => {
  const email = uniqueEmail('google-taken')
  await page.goto('/register')
  await continueWithGoogle(page, email)
  await expect(page).toHaveURL('/home')

  const guest = await createGuest(api)
  const guestPage = await loginAs(guest)
  await guestPage.goto('/register')
  await expect(guestPage.getByText(t.auth.register.guestText)).toBeVisible()
  await continueWithGoogle(guestPage, email)

  await expect(guestPage).toHaveURL('/oauth/error?error=provider_has_account')
  await expect(guestPage.getByText(t.errors.byCode.provider_has_account)).toBeVisible()
  await guestPage.getByRole('link', { name: t.errors.notFound.backHome }).click()
  await expect(guestPage).toHaveURL('/home')
  await expect(profileLink(guestPage, guest.name)).toBeVisible()
})

test('an account with a password is not opened by its email', async ({ page, api, user }) => {
  await page.goto('/login')
  await continueWithGoogle(page, user.email)

  await expect(page).toHaveURL('/oauth/error?error=email_has_account')
  await expect(page.getByText(t.errors.byCode.email_has_account)).toBeVisible()
  expect(await storedToken(page)).toBeNull()
  expect(await loginUser(api, user.email, user.password)).toMatch(/\S/)
})

test('an OAuth sign-in over another session shows only the new user and ends the old session', async ({
  api,
  user,
  authedPage: page,
}) => {
  await page.goto('/login')
  await expect(profileLink(page, user.name)).toBeVisible()
  await continueWithGoogle(page, uniqueEmail('google-other'), 'Otra Persona')

  await expect(page).toHaveURL('/home')
  await expect(profileLink(page, 'Otra Persona')).toBeVisible()
  await expect(profileLink(page, user.name)).toHaveCount(0)
  // The replaced session is revoked on the server, not only forgotten.
  await expect
    .poll(async () => (await api.get('/users/me', { headers: authHeaders(user) })).status())
    .toBe(401)
})

test('a link with the session of somebody else signs nobody in', async ({ api, loginAs }) => {
  const guest = await createGuest(api)
  const stranger = await registerUser(api)
  const page = await loginAs(guest)
  const link = (ticket: string) => `/oauth/callback#session=${stranger.token}&ticket=${ticket}`

  // Not after a sign-in that they started and cancelled either.
  await page.goto('/login')
  const started = page.waitForRequest(/\/oauth\/google\/start$/)
  await googleButton(page).click()
  const ticket = new URLSearchParams((await started).postData() ?? '').get('ticket') ?? ''
  expect(ticket).toMatch(/^[0-9a-f]{64}$/)
  await page.getByRole('button', { name: 'Cancel' }).click()
  await expect(page).toHaveURL('/oauth/error?error=access_denied')
  for (const wrong of ['', 'made-up', ticket.slice(0, -1)]) {
    await page.goto('/login')
    await page.goto(link(wrong))
    await expect(page).toHaveURL('/oauth/error?error=missing_session')
    expect(await storedToken(page)).toBe(guest.token)
  }
  // The right one, which no stranger knows, counts once.
  await page.goto('/login')
  await page.goto(link(ticket))
  await expect(page).toHaveURL('/home')
  await page.goto('/login')
  await page.goto(`/oauth/callback#session=${guest.token}&ticket=${ticket}`)
  await expect(page).toHaveURL('/oauth/error?error=missing_session')
  expect(await storedToken(page)).toBe(stranger.token)
})

test('an account of Google confirms a change with Google', async ({ page, api }) => {
  const email = uniqueEmail('google-only')
  await page.goto('/login?redirect=%2Fperfil')
  await continueWithGoogle(page, email)
  await expect(page.getByRole('button', { name: t.account.password.change })).toHaveCount(0)
  await expect(page.getByLabel(t.auth.fields.email)).toHaveValue(email)
  ageSessions(email)
  const old = (await storedToken(page))!

  await page.getByRole('button', { name: t.account.remove.action }).click()
  const dialog = page.getByRole('alertdialog')
  await dialog.getByRole('button', { name: t.account.remove.action }).click()
  await expect(dialog.getByText(t.account.confirm.title)).toBeVisible()
  await dialog.getByRole('button', { name: t.account.remove.keep }).click()

  const address = uniqueEmail('google-moved')
  await page.getByLabel(t.auth.fields.email).fill(address)
  await page.getByRole('button', { name: t.account.email.change }).click()
  await expect(page.getByText(t.account.confirm.title)).toBeVisible()
  await continueWithGoogle(page, email)
  await expect(page).toHaveURL('/perfil')
  await expect.poll(() => storedToken(page)).not.toBe(old)
  await page.getByLabel(t.auth.fields.email).fill(address)
  await page.getByRole('button', { name: t.account.email.change }).click()
  await expect(page.getByText(t.account.email.saved)).toBeVisible()

  await page.getByRole('button', { name: t.account.remove.action }).click()
  await dialog.getByRole('button', { name: t.account.remove.action }).click()
  await expect(page).toHaveURL('/login')
  const headers = authHeaders({ token: old })
  expect((await api.get('/users/me', { headers })).status()).toBe(401)
})

test('the callback without a session shows the error page', async ({ page }) => {
  await page.goto('/oauth/callback')

  await expect(page).toHaveURL('/oauth/error?error=missing_session')
  await expect(page.getByText(t.auth.oauth.errors.missing_session)).toBeVisible()
  expect(await storedToken(page)).toBeNull()
})

test('a backend OAuth failure lands on the error page with a way back', async ({ page }) => {
  await page.goto(`${BACKEND_URL}/auth/oauth/unknown-provider/callback?code=anything`)

  await expect(page).toHaveURL('/oauth/error?error=unsupported_provider')
  await expect(page.getByText(t.auth.oauth.failedTitle)).toBeVisible()
  await expect(page.getByText(t.auth.oauth.errors.unsupported_provider)).toBeVisible()
  await page.getByRole('link', { name: t.auth.oauth.backToSignIn }).click()
  await expect(page).toHaveURL('/login')
})

test('a user who declines consent at the provider lands on the error page', async ({ page }) => {
  await page.goto('/login')
  await googleButton(page).click()
  await page.getByRole('button', { name: 'Cancel' }).click()

  await expect(page).toHaveURL('/oauth/error?error=access_denied')
  await expect(page.getByText('Cancelaste el inicio de sesión.')).toBeVisible()
})

test('the error page explains unknown error codes', async ({ page }) => {
  await page.goto('/oauth/error?error=something_new')

  await expect(page.getByText(t.auth.oauth.unknownError)).toBeVisible()
  await expect(page.getByText('something_new')).toBeVisible()
})

test('a new installation has whole sign-in pages, without Google and without emails', async ({
  page,
}) => {
  test.setTimeout(90_000) // it starts a second backend and frontend
  const site = await startSiteWithoutGoogle()
  try {
    for (const path of ['/login', '/register']) {
      const asked = page.waitForResponse(response => response.url().endsWith('/oauth/providers'))
      await page.goto(`${site.url}${path}`)
      expect(await (await asked).json()).toEqual({ providers: [] })
      await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
      await expect(googleButton(page)).toHaveCount(0)
      if (path === '/login') await expect(page.getByLabel(t.auth.fields.email)).toBeEnabled()
      else await expect(page.getByText(t.auth.register.off)).toBeVisible()
    }
    const emails = page.waitForResponse(response => response.url().endsWith('/auth/emails'))
    await page.goto(`${site.url}/recuperar`)
    expect(await (await emails).json()).toEqual({ are_on: false })
    await expect(page.getByRole('heading', { name: t.auth.recover.offTitle })).toBeVisible()
  } finally {
    await site.stop()
  }
})
