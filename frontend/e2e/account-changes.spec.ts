/**
 * What a person changes in their account, seen from two devices, and the links of the emails:
 * one that works, and one that was used, is too old, was replaced or was never real.
 * account.spec.ts and emails.spec.ts have the short way through the same forms.
 */
import {
  type APIRequestContext,
  type Page,
  type TestUser,
  test,
  expect,
  PASSWORD,
  authHeaders,
  createGuest,
  errorToast,
  loginUser,
  profileLink,
  storedToken,
  uniqueEmail,
} from './fixtures'
import { sql } from './support/game-state'
import { linkTo } from './support/inbox'
import { t } from '../src/i18n/es'

const { email, password, session } = t.account
const { brokenLink, confirmEmail, deadLink, newPassword } = t.auth
const NEXT = 'A-Better-Horse-43'

/** The status of the next answer of the page to a change at this endpoint. */
const change = async (page: Page, method: string, endpoint: string) => {
  const response = await page.waitForResponse(
    answer => answer.url().endsWith(endpoint) && answer.request().method() === method
  )
  return response.status()
}
const button = (page: Page, name: string) =>
  page.getByRole('main').getByRole('button', { name, exact: true })
const heading = (page: Page, name: string) => page.getByRole('heading', { name, exact: true })

const me = (api: APIRequestContext, token: string) =>
  api.get('/users/me', { headers: authHeaders({ token }) })
const login = async (api: APIRequestContext, address: string, secret: string) =>
  (await api.post('/auth/login', { data: { email: address, password: secret } })).status()
const askReset = async (api: APIRequestContext, address: string) => {
  const asked = await api.post('/auth/password/reset', { data: { email: address } })
  expect(asked.ok()).toBe(true)
}

/** The same person on one more device. */
const elsewhere = async (api: APIRequestContext, user: TestUser): Promise<TestUser> => ({
  ...user,
  token: await loginUser(api, user.email, user.password),
})

/** The next page that needs an account sends this device to the sign-in. */
async function expectSignedOut(page: Page) {
  await page.goto('/perfil')
  await expect(page).toHaveURL('/login?redirect=%2Fperfil')
  expect(await storedToken(page)).toBeNull()
}

async function chooseNext(page: Page, secret = NEXT) {
  await page.getByLabel(password.next, { exact: true }).fill(secret)
  await page.getByLabel(password.repeat).fill(secret)
  const status = change(page, 'POST', '/auth/password/confirm')
  await button(page, newPassword.submit).click()
  return status
}

async function confirm(page: Page) {
  const status = change(page, 'POST', '/auth/email/verify/confirm')
  await button(page, confirmEmail.submit).click()
  return status
}

/** The page says for good that the link does not work, and has nothing left to press in vain. */
async function expectDead(page: Page, submit: string) {
  await expect(page.getByRole('alert').filter({ hasText: deadLink.title })).toBeVisible()
  await expect(button(page, submit)).toHaveCount(0)
}

test('a new password: a wrong one changes nothing, the right one signs the other device out', async ({
  authedPage: page,
  loginAs,
  api,
  user,
}) => {
  const second = await elsewhere(api, user)
  const other = await loginAs(second)
  await other.goto('/home')
  await expect(profileLink(other, user.name)).toBeVisible()

  await page.goto('/perfil')
  await button(page, password.change).click()
  await page.getByLabel(password.current).fill('not-my-password')
  await page.getByLabel(password.next, { exact: true }).fill(NEXT)
  await page.getByLabel(password.repeat).fill(NEXT)
  let status = change(page, 'PUT', '/users/me/password')
  await button(page, password.save).click()
  expect(await status).toBe(403)
  await expect(page.getByText(t.errors.byCode.wrong_password)).toBeVisible()
  await expect(page.getByLabel(password.current)).toBeFocused()
  expect((await me(api, second.token)).status()).toBe(200)
  expect(await login(api, user.email, NEXT)).toBe(401)

  await page.getByLabel(password.current).fill(user.password)
  status = change(page, 'PUT', '/users/me/password')
  await button(page, password.save).click()
  expect(await status).toBe(204)
  await expect(page.getByText(password.saved)).toBeVisible()
  await expectSignedOut(other)
  expect((await me(api, second.token)).status()).toBe(401)
  expect((await me(api, user.token)).status()).toBe(200)
  expect(await login(api, user.email, user.password)).toBe(401)
  expect(await login(api, user.email, NEXT)).toBe(200)
})

test('a new email: the old address loses its links, and the new one is confirmed', async ({
  authedPage: page,
  loginAs,
  api,
  user,
}) => {
  const second = await elsewhere(api, user)
  const other = await loginAs(second)
  const oldConfirm = await linkTo('/confirmar-correo', user.email)
  await askReset(api, user.email)
  const oldReset = await linkTo('/cambiar-contrasena', user.email)

  await page.goto('/perfil')
  const address = uniqueEmail('moved')
  await page.getByLabel(t.auth.fields.email).fill(address)
  await page.getByLabel(password.current).fill('not-my-password')
  let status = change(page, 'PUT', '/users/me/email')
  await button(page, email.change).click()
  expect(await status).toBe(403)
  await expect(page.getByText(t.errors.byCode.wrong_password)).toBeVisible()
  await expect(page.getByLabel(password.current)).toBeFocused()
  expect(await (await me(api, user.token)).json()).toMatchObject({ email: user.email })

  await page.getByLabel(password.current).fill(user.password)
  status = change(page, 'PUT', '/users/me/email')
  await button(page, email.change).click()
  expect(await status).toBe(200)
  await expect(page.getByText(email.saved)).toBeVisible()
  await expect(page.getByText(t.account.confirmEmail.text(address))).toBeVisible()
  await expectSignedOut(other)
  expect(await login(api, user.email, user.password)).toBe(401)

  // What the old inbox still holds opens nothing.
  await page.goto(oldConfirm)
  expect(await confirm(page)).toBe(400)
  await expectDead(page, confirmEmail.submit)
  await other.goto(oldReset)
  expect(await chooseNext(other)).toBe(400)
  await expectDead(other, newPassword.submit)
  expect(await (await me(api, user.token)).json()).toMatchObject({
    email: address,
    is_email_verified: false,
  })

  await page.goto(await linkTo('/confirmar-correo', address))
  expect(await confirm(page)).toBe(200)
  await expect(heading(page, confirmEmail.doneTitle)).toBeVisible()
  expect(await (await me(api, user.token)).json()).toMatchObject({ is_email_verified: true })
  expect(await login(api, address, user.password)).toBe(200)
})

test('all other devices are signed out, and this one stays', async ({
  authedPage: page,
  loginAs,
  api,
  user,
}) => {
  const others = [await elsewhere(api, user), await elsewhere(api, user)]
  const other = await loginAs(others[0])
  await other.goto('/home')
  await expect(profileLink(other, user.name)).toBeVisible()

  await page.goto('/perfil')
  const status = change(page, 'POST', '/auth/logout/others')
  await button(page, session.closeOthers).click()
  expect(await status).toBe(200)
  await expect(page.getByText(session.othersClosed)).toBeVisible()
  await expectSignedOut(other)
  for (const { token } of others) expect((await me(api, token)).status()).toBe(401)

  await page.reload()
  await expect(heading(page, session.title)).toBeVisible()
  expect((await me(api, user.token)).status()).toBe(200)
})

test('the link to reset a password works once, and ends every session without an error', async ({
  authedPage: page,
  api,
  user,
}) => {
  const second = await elsewhere(api, user)
  await askReset(api, user.email)
  const link = await linkTo('/cambiar-contrasena', user.email)
  // Still signed in here: the reset ends this session too, and that is no failure.
  await page.goto('/home')
  await expect(profileLink(page, user.name)).toBeVisible()
  await page.goto(link)
  expect(await chooseNext(page)).toBe(200)
  await expect(page).toHaveURL('/login')
  await expect(page.getByText(newPassword.success)).toBeVisible()
  await expect(errorToast(page)).toHaveCount(0)
  expect(await storedToken(page)).toBeNull()
  for (const { token } of [user, second]) expect((await me(api, token)).status()).toBe(401)
  expect(await login(api, user.email, user.password)).toBe(401)
  expect(await login(api, user.email, NEXT)).toBe(200)

  await page.goto(link)
  expect(await chooseNext(page, 'A-Third-Horse-44')).toBe(400)
  await expectDead(page, newPassword.submit)
  expect(await login(api, user.email, NEXT)).toBe(200)
  await page.getByRole('link', { name: newPassword.askAgain }).click()
  await expect(page).toHaveURL('/recuperar')
})

test('a reset leaves somebody else who plays in this browser signed in', async ({
  loginAs,
  api,
  user,
}) => {
  const guest = await createGuest(api)
  const page = await loginAs(guest)
  await askReset(api, user.email)
  await page.goto(await linkTo('/cambiar-contrasena', user.email))
  expect(await chooseNext(page)).toBe(200)
  await expect(page).toHaveURL('/login')
  await expect(page.getByText(newPassword.success)).toBeVisible()
  expect(await storedToken(page)).toBe(guest.token)
})

test('a reset link that is old, replaced or made up changes nothing', async ({
  page,
  api,
  user,
}) => {
  await page.goto('/cambiar-contrasena#token=made-up')
  expect(await chooseNext(page)).toBe(400)
  await expectDead(page, newPassword.submit)

  await askReset(api, user.email)
  const first = await linkTo('/cambiar-contrasena', user.email)
  await askReset(api, user.email)
  const latest = await linkTo('/cambiar-contrasena', user.email, first)
  // Only the part after "#" changes, so the browser does not load the page again.
  await page.goto(first)
  expect(await chooseNext(page)).toBe(400)
  await expectDead(page, newPassword.submit)

  sql(`UPDATE password_reset_token SET expires_at = now() - interval '1 second'
       WHERE user_id = (SELECT id FROM "user" WHERE email = '${user.email}')`)
  await page.goto(latest)
  expect(await chooseNext(page)).toBe(400)
  await expectDead(page, newPassword.submit)
  expect(await login(api, user.email, PASSWORD)).toBe(200)
})

test('a link to confirm that is made up, old or used says where to get another', async ({
  authedPage: page,
  api,
  user,
}) => {
  await page.goto('/confirmar-correo#token=made-up')
  expect(await confirm(page)).toBe(400)
  await expectDead(page, confirmEmail.submit)

  const first = await linkTo('/confirmar-correo', user.email)
  sql(`UPDATE email_verification_token SET expires_at = now() - interval '1 second'
       WHERE user_id = (SELECT id FROM "user" WHERE email = '${user.email}')`)
  await page.goto(first)
  expect(await confirm(page)).toBe(400)
  await expectDead(page, confirmEmail.submit)
  expect(await (await me(api, user.token)).json()).toMatchObject({ is_email_verified: false })

  await page.getByRole('link', { name: deadLink.profile }).click()
  await expect(page).toHaveURL('/perfil')
  await button(page, t.account.confirmEmail.again).click()
  await expect(page.getByText(t.account.confirmEmail.sent)).toBeVisible()
  const latest = await linkTo('/confirmar-correo', user.email, first)
  await page.goto(latest)
  expect(await confirm(page)).toBe(200)
  await expect(heading(page, confirmEmail.doneTitle)).toBeVisible()
  expect(await (await me(api, user.token)).json()).toMatchObject({ is_email_verified: true })

  await page.reload()
  expect(await confirm(page)).toBe(400)
  await expectDead(page, confirmEmail.submit)
  expect(await (await me(api, user.token)).json()).toMatchObject({ is_email_verified: true })
})

for (const [width, height] of [
  [360, 740],
  [1440, 900],
]) {
  test(`the pages of the links and of the design system fit at ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height })
    const look = async (name: string) => {
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - window.innerWidth
      )
      expect(overflow, name).toBeLessThanOrEqual(0)
      await page.screenshot({ path: test.info().outputPath(`${name}.png`) })
    }
    for (const path of ['/cambiar-contrasena', '/confirmar-correo']) {
      await page.goto(path)
      await expect(heading(page, brokenLink.title)).toBeInViewport({ ratio: 1 })
      await look(`${path.slice(1)}-broken`)
    }
    await page.goto('/cambiar-contrasena#token=made-up')
    await expect(button(page, newPassword.submit)).toBeInViewport({ ratio: 1 })
    await look('reset')
    await chooseNext(page)
    await expectDead(page, newPassword.submit)
    await look('reset-dead')
    await page.goto('/confirmar-correo#token=made-up')
    await expect(button(page, confirmEmail.submit)).toBeInViewport({ ratio: 1 })
    await look('confirm')
    await confirm(page)
    await expectDead(page, confirmEmail.submit)
    await expect(page.getByRole('link', { name: deadLink.profile })).toBeInViewport({ ratio: 1 })
    await look('confirm-dead')

    // With the slash at the end too, as somebody may type it.
    await page.goto('/diseno/')
    await expect(heading(page, t.design.page.title)).toBeVisible()
    await look('design')
  })
}
