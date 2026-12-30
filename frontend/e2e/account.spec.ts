import {
  type APIRequestContext,
  test,
  expect,
  authHeaders,
  continueWithGoogle,
  createGuest,
  errorToast,
  loginUser,
  profileLink,
  registerUser,
  storedToken,
  uniqueEmail,
} from './fixtures'
import { t } from '../src/i18n/es'

const { profile, fields, email, password, session, remove } = t.account

const sessionStatus = async (api: APIRequestContext, token: string) =>
  (await api.get('/users/me', { headers: authHeaders({ token }) })).status()

test.describe('the way back to where the person wanted to go', () => {
  // Rooms have no page yet. A game's address is shared the same way, and needs a player too.
  const invitation = '/partida/mal-escrita'
  const login = `/login?redirect=${encodeURIComponent(invitation)}`

  test('somebody with an invitation enters as a guest and lands on it', async ({ page, api }) => {
    await page.goto(invitation)
    await expect(page).toHaveURL(login)
    await expect(page.getByRole('heading', { level: 1 })).toHaveText(t.auth.login.continueTitle)
    await page.getByLabel(t.auth.guest.name).fill('Íñigo')
    await page.getByRole('button', { name: t.auth.guest.changeAvatar }).click()
    await page.getByRole('img', { name: t.account.avatars.ship }).click()
    await page.getByRole('button', { name: t.auth.guest.submit }).click()

    await expect(page).toHaveURL(invitation)
    const token = (await storedToken(page))!
    const me = await (await api.get('/users/me', { headers: authHeaders({ token }) })).json()
    expect(me).toMatchObject({ display_name: 'Íñigo', avatar: 'ship', is_guest: true })
  })

  test('the invitation survives the way to the register page', async ({ page }) => {
    await page.goto(login)
    await page.getByRole('main').getByRole('link', { name: t.auth.signUp }).click()
    await expect(page).toHaveURL('/register?redirect=%2Fpartida%2Fmal-escrita')
    await continueWithGoogle(page, uniqueEmail('invited'), 'Lucía')
    await expect(page).toHaveURL(invitation)
  })

  test('signing in goes there too', async ({ page, user }) => {
    await page.goto(login)
    await page.getByLabel(t.auth.fields.email).fill(user.email)
    await page.getByLabel(t.auth.fields.password).fill(user.password)
    await page.getByRole('button', { name: t.auth.signIn }).click()
    await expect(page).toHaveURL(invitation)
  })
})

test.describe('a guest', () => {
  test('is warned before losing the account', async ({ api, loginAs }) => {
    const player = await createGuest(api)
    const page = await loginAs(player)
    await page.goto('/login')
    await expect(page.getByText(t.auth.login.guestWarning(player.name))).toBeVisible()

    await page.goto('/perfil')
    await page.getByRole('button', { name: t.auth.signOut }).click()
    const dialog = page.getByRole('alertdialog', { name: session.leaveTitle })
    await expect(dialog.getByRole('button', { name: session.stay })).toBeFocused()
    await dialog.getByRole('button', { name: session.stay }).click()
    await expect(dialog).toBeHidden()
    expect(await storedToken(page)).toBe(player.token)

    await page.getByRole('button', { name: t.auth.signOut }).click()
    await dialog.getByRole('button', { name: session.leave }).click()
    await expect(page).toHaveURL('/login')
    expect(await storedToken(page)).toBeNull()
  })
})

test.describe('the profile', () => {
  test('changes the name and the avatar', async ({ authedPage: page, api, user }) => {
    await page.goto('/perfil')
    await expect(page).toHaveTitle('Tu perfil · Catan')
    const name = page.getByLabel(fields.name)
    await expect(name).toHaveValue(user.name)
    const save = page.getByRole('button', { name: t.account.save })

    await name.fill('Yo')
    await save.click()
    await expect(page.getByText(t.errors.byIssue.display_name_length)).toBeVisible()
    await name.fill('Ana <3')
    await expect(page.getByText(t.errors.byIssue.display_name_characters)).toBeVisible()

    await name.fill('Ana Lucía')
    await page.getByRole('img', { name: t.account.avatars.wolf }).click()
    await save.click()
    await expect(page.getByText(profile.saved)).toBeVisible()
    await expect(profileLink(page, 'Ana Lucía')).toBeVisible()
    const me = await (await api.get('/users/me', { headers: authHeaders(user) })).json()
    expect(me).toMatchObject({ display_name: 'Ana Lucía', avatar: 'wolf' })
  })

  test('changes the email, and explains one that is taken', async ({
    authedPage: page,
    api,
    user,
  }) => {
    const other = await registerUser(api)
    await page.goto('/perfil')
    const field = page.getByLabel(t.auth.fields.email)
    await expect(field).toHaveValue(user.email)
    const change = page.getByRole('button', { name: email.change })
    const current = page.getByLabel(password.current)
    await expect(current).toBeHidden()
    await field.fill(other.email)
    await current.fill('not-my-password')
    await change.click()
    await expect(page.getByText(t.errors.byCode.wrong_password)).toBeVisible()
    await current.fill(user.password)
    await change.click()
    await expect(errorToast(page)).toContainText(email.taken)

    const elsewhere = await loginUser(api, user.email, user.password)
    const address = uniqueEmail('changed')
    await field.fill(address)
    await change.click()
    await expect(page.getByText(email.saved)).toBeVisible()
    await expect(current).toBeHidden()
    expect(await loginUser(api, address, user.password)).toMatch(/\S/)
    // This browser stays in, and the others do not.
    expect(await storedToken(page)).toBe(user.token)
    expect(await sessionStatus(api, user.token)).toBe(200)
    expect(await sessionStatus(api, elsewhere)).toBe(401)
  })

  test('changes the password', async ({ authedPage: page, api, user }) => {
    const elsewhere = await loginUser(api, user.email, user.password)
    await page.goto('/perfil')
    await page.getByRole('button', { name: password.change }).click()
    const save = page.getByRole('button', { name: password.save })
    await page.getByLabel(password.current).fill('not-my-password')
    await page.getByLabel(password.next, { exact: true }).fill('A-Better-Horse-43')
    await page.getByLabel(password.repeat).fill('A-Better-Horse-44')
    await save.click()
    await expect(page.getByText(t.auth.validation.passwordMismatch)).toBeVisible()
    await page.getByLabel(password.repeat).fill('A-Better-Horse-43')
    await save.click()
    await expect(page.getByText(t.errors.byCode.wrong_password)).toBeVisible()

    await page.getByLabel(password.current).fill(user.password)
    await save.click()
    await expect(page.getByText(password.saved)).toBeVisible()
    await expect(save).toBeHidden()
    expect(await loginUser(api, user.email, 'A-Better-Horse-43')).toMatch(/\S/)
    expect(await sessionStatus(api, user.token)).toBe(200)
    expect(await sessionStatus(api, elsewhere)).toBe(401)
  })

  test('closes the other sessions', async ({ authedPage: page, api, user }) => {
    const elsewhere = await loginUser(api, user.email, user.password)
    await page.goto('/perfil')
    await page.getByRole('button', { name: session.closeOthers }).click()
    await expect(page.getByText(session.othersClosed)).toBeVisible()
    expect(await sessionStatus(api, user.token)).toBe(200)
    expect(await sessionStatus(api, elsewhere)).toBe(401)
  })

  test('deletes the account after a clear question', async ({ authedPage: page, api, user }) => {
    await page.goto('/perfil')
    const button = page.getByRole('main').getByRole('button', { name: remove.action })
    await button.click()
    const dialog = page.getByRole('alertdialog', { name: remove.confirmTitle })
    await expect(dialog).toContainText(remove.confirmText)
    await dialog.getByRole('button', { name: remove.keep }).click()
    await expect(dialog).toBeHidden()
    expect((await api.get('/users/me', { headers: authHeaders(user) })).ok()).toBe(true)

    await button.click()
    const confirm = dialog.getByRole('button', { name: remove.action })
    await confirm.click()
    await expect(dialog.getByText(t.auth.validation.passwordRequired)).toBeVisible()
    await dialog.getByLabel(password.current).fill('not-my-password')
    await confirm.click()
    await expect(dialog.getByText(t.errors.byCode.wrong_password)).toBeVisible()
    await expect(dialog.getByLabel(password.current)).toBeFocused()
    await dialog.getByLabel(password.current).fill(user.password)
    await confirm.click()
    await expect(page).toHaveURL('/login')
    await expect(page.getByText(remove.done)).toBeVisible()
    expect(await storedToken(page)).toBeNull()
    const again = await api.post('/auth/login', {
      data: { email: user.email, password: user.password },
    })
    expect(again.status()).toBe(401)
  })
})

test('the home page has the games, the theme and nothing that leads nowhere', async ({
  authedPage: page,
  api,
  user,
}) => {
  const { empty } = t.home.games
  await page.goto('/home')
  await expect(page.getByRole('heading', { level: 1 })).toHaveText(t.home.greeting(user.name))
  await expect(page.getByText(empty.title)).toBeVisible()
  const games = await api.get('/games', { headers: authHeaders(user) })
  expect((await games.json()).items).toEqual([])

  await page.getByText(t.design.parts.theme.night, { exact: true }).click()
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'night')
  // The saved theme changes <html> before React starts: no hydration error (see fixtures).
  await page.goto('/login')
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'night')

  await page.goto('/home')
  // All at once: the list of public rooms can change meanwhile.
  // Only our own pages: the address of the source is on another site.
  const links = page.getByRole('main').locator('a[href^="/"]')
  await expect(links.first()).toBeVisible()
  for (const target of await links.evaluateAll(all => all.map(a => a.getAttribute('href')!))) {
    expect((await page.request.get(target)).ok()).toBe(true)
  }
})
