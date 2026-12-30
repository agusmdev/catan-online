import { type Page, test, expect, PASSWORD, loginUser, uniqueEmail } from './fixtures'
import { linkTo } from './support/inbox'
import { t } from '../src/i18n/es'

const { confirmEmail, recover, newPassword, brokenLink } = t.auth
const reminder = t.account.confirmEmail

/** The answer to the next request of the page to this endpoint. */
const answer = (page: Page, endpoint: string) =>
  page.waitForResponse(response => response.url().endsWith(endpoint))

const button = (page: Page, name: string) => page.getByRole('main').getByRole('button', { name })

test('the address is confirmed with the link of the email', async ({ user, authedPage: page }) => {
  const first = await linkTo('/confirmar-correo', user.email)
  await page.goto('/home')
  await expect(page.getByRole('heading', { name: reminder.title })).toBeVisible()
  await page.goto('/perfil')
  const sent = answer(page, '/auth/email/verify')
  await button(page, reminder.again).click()
  expect((await sent).ok()).toBe(true)
  await expect(page.getByText(reminder.sent)).toBeVisible()

  await page.goto(await linkTo('/confirmar-correo', user.email, first))
  const confirmed = answer(page, '/auth/email/verify/confirm')
  await button(page, confirmEmail.submit).click()
  expect((await confirmed).ok()).toBe(true)
  await expect(page.getByRole('heading', { name: confirmEmail.doneTitle })).toBeVisible()

  await page.goto('/perfil')
  await expect(page.getByText(reminder.done)).toBeVisible()
  await page.goto('/home')
  await expect(page.getByRole('heading', { name: t.home.settings })).toBeVisible()
  await expect(page.getByRole('heading', { name: reminder.title })).toBeHidden()
})

test('a lost password is replaced with the link of the email', async ({ page, api, user }) => {
  await page.goto('/login')
  await page.getByRole('link', { name: t.auth.login.forgot }).click()
  await expect(page).toHaveURL('/recuperar')
  await expect(page.getByRole('heading', { name: recover.title })).toBeVisible()
  await page.getByLabel(t.auth.fields.email).fill(user.email)
  const asked = answer(page, '/auth/password/reset')
  await button(page, recover.submit).click()
  expect((await asked).ok()).toBe(true)
  await expect(page.getByText(recover.sentText(user.email))).toBeVisible()

  const next = `${PASSWORD}-new`
  await page.goto(await linkTo('/cambiar-contrasena', user.email))
  await page.getByLabel(t.account.password.next, { exact: true }).fill(next)
  await page.getByLabel(t.account.password.repeat).fill(next)
  const changed = answer(page, '/auth/password/confirm')
  await button(page, newPassword.submit).click()
  expect((await changed).ok()).toBe(true)
  await expect(page).toHaveURL('/login')
  await loginUser(api, user.email, next)
})

test('an address without an account gets the same words', async ({ page }) => {
  const nobody = uniqueEmail('nobody')
  await page.goto('/recuperar')
  await page.getByLabel(t.auth.fields.email).fill(nobody)
  await button(page, recover.submit).click()
  await expect(page.getByText(recover.sentText(nobody))).toBeVisible()
})

test('a link that lost its end says so', async ({ page }) => {
  for (const path of ['/confirmar-correo', '/cambiar-contrasena']) {
    await page.goto(path)
    await expect(page.getByRole('heading', { name: brokenLink.title })).toBeVisible()
  }
})
