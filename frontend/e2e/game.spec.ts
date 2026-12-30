/** The game page on its real connection to the real server. */
import { randomUUID } from 'node:crypto'
import { t } from '../src/i18n/es'
import { test, expect } from './fixtures'

test('the game page opens one socket, with no token in its address (WS-AUTH-1)', async ({
  authedPage: page,
  user,
}) => {
  const socket = page.waitForEvent('websocket', opened =>
    new URL(opened.url()).pathname.endsWith('/ws')
  )
  await page.goto(`/partida/${randomUUID()}`)
  expect((await socket).url()).not.toContain(user.token)
})

test('an address that cannot be a game says so', async ({ authedPage: page }) => {
  await page.goto('/partida/mal-escrita')
  await expect(page.getByText(t.connection.gameNotFound.title)).toBeVisible()
  await page.getByRole('link', { name: t.errors.notFound.backHome }).click()
  await expect(page).toHaveURL('/home')
})

test('sends anonymous visitors to the login and back', async ({ page }) => {
  await page.goto('/partida/mal-escrita')
  await expect(page).toHaveURL('/login?redirect=%2Fpartida%2Fmal-escrita')
})
