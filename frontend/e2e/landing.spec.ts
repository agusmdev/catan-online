import {
  type Locator,
  type Page,
  test,
  expect,
  profileLink,
  storedToken,
  authHeaders,
  errorToast,
} from './fixtures'
import { t } from '../src/i18n/es'

const { landing, welcome } = t.home
const playAsGuest = (page: Page) => page.getByRole('button', { name: landing.playAsGuest })

test('the landing page says what the game is and offers every way in', async ({ page }) => {
  await page.goto('/')
  await expect(page).toHaveTitle('Catan')
  await expect(page.locator('html')).toHaveAttribute('lang', 'es')
  const main = page.getByRole('main')
  await expect(main.getByRole('heading', { level: 1 })).toHaveText(
    /^La isla es pequeña\. Tus amigos también la quieren\.\s*$/
  )
  await expect(main.getByText(landing.lead('Catan'))).toBeVisible()
  await expect(main.getByRole('img', { name: landing.board })).toBeInViewport()
  await expect(playAsGuest(page)).toBeInViewport()
  await expect(main.getByRole('link', { name: t.tutorial.enter })).toBeInViewport({ ratio: 1 })

  const nav = page.getByRole('navigation')
  await expect(nav.getByRole('link', { name: t.common.nav.home })).toHaveCount(0)
  await nav.getByRole('link', { name: t.auth.signIn }).click()
  await expect(page).toHaveURL('/login')
  await expect(page).toHaveTitle('Iniciar sesión · Catan')
  // A fresh load, not goBack(): a click during the router's back navigation can be lost.
  await page.goto('/')
  await nav.getByRole('link', { name: t.auth.signUp }).click()
  await expect(page).toHaveURL('/register')
})

test('the source and the notices of others are one click away', async ({ page, request }) => {
  await page.goto('/')
  const footer = page.locator('footer')
  await expect(footer.getByRole('link', { name: t.common.footer.source })).toHaveAttribute(
    'href',
    /^https:\/\//
  )
  const link = footer.getByRole('link', { name: t.common.footer.licenses })
  const file = await request.get((await link.getAttribute('href')) ?? '')
  expect(file.headers()['content-type']).toContain('text/plain')
  const text = await file.text()
  for (const owner of ['three.js authors', 'Lucide Contributors', 'Meta Platforms', 'shadcn'])
    expect(text).toContain(owner)
  await link.click()
  await expect(page).toHaveURL('/licenses.txt')
})

test('on a phone, the first screen has the board, the game and the way in', async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 740 })
  await page.goto('/')
  await expect(page.getByRole('img', { name: landing.board })).toBeInViewport({ ratio: 1 })
  await expect(page.getByRole('heading', { level: 1 })).toBeInViewport({ ratio: 1 })
  await expect(playAsGuest(page)).toBeInViewport({ ratio: 1 })
  await expect(page.getByRole('link', { name: t.tutorial.enter })).toBeInViewport({ ratio: 1 })
  await page.getByRole('main').getByRole('link', { name: t.auth.signUp }).click()
  await expect(page).toHaveURL('/register')
})

test('one click makes a guest, who then chooses a name and an avatar', async ({ page, api }) => {
  await page.goto('/')
  await playAsGuest(page).click()

  await expect(page).toHaveURL('/home?nuevo=true')
  await expect(page.getByRole('heading', { name: /^Hola, Invitado \d{4}$/ })).toBeVisible()
  await expect(page.getByRole('heading', { name: welcome.title })).toBeVisible()
  await page.getByLabel(t.account.fields.name).fill('  Begoña   Ruiz ')
  await page.getByRole('img', { name: t.account.avatars.dragon }).click()
  await page.getByRole('button', { name: t.account.save }).click()

  await expect(page).toHaveURL('/home')
  await expect(profileLink(page, 'Begoña Ruiz')).toBeVisible()
  await expect(page.getByRole('heading', { name: welcome.title })).toHaveCount(0)
  const token = (await storedToken(page))!
  const me = await (await api.get('/users/me', { headers: authHeaders({ token }) })).json()
  expect(me).toMatchObject({ display_name: 'Begoña Ruiz', avatar: 'dragon', is_guest: true })

  // The landing page is for visitors only.
  await page.goto('/')
  await expect(page).toHaveURL('/home')
})

/** Somebody who goes on tapping until the button is gone, faster than the page can answer. */
const tapOnAndOn = (button: Locator) =>
  button.evaluate((element: HTMLElement) => {
    element.click()
    element.click()
    const timer = setInterval(() => {
      if (element.isConnected) element.click()
      else clearInterval(timer)
    }, 10)
  })

test('tapping again and again makes one guest and one room', async ({ page }) => {
  const sent: string[] = []
  page.on('request', request => {
    if (request.method() === 'POST') sent.push(new URL(request.url()).pathname)
  })
  await page.goto('/')
  await expect(playAsGuest(page)).toBeEnabled()
  await tapOnAndOn(playAsGuest(page))
  await expect(page).toHaveURL('/home?nuevo=true')
  await page.goto('/home')
  const create = page.getByRole('button', { name: t.room.start.create.action })
  await expect(create).toBeEnabled()
  await tapOnAndOn(create)
  await expect(page).toHaveURL(/\/sala\//)
  await expect(create).toHaveCount(0)
  expect(sent).toEqual(['/auth/guest', '/rooms'])
})

test('without a connection, the guest button explains it and works again', async ({
  page,
  context,
}) => {
  await page.goto('/')
  await expect(playAsGuest(page)).toBeEnabled()
  await context.setOffline(true)
  await playAsGuest(page).click()
  await expect(errorToast(page)).toContainText(landing.guestFailed)
  await expect(errorToast(page)).toContainText(t.errors.byCode.network_error)
  await context.setOffline(false)
  await playAsGuest(page).click()
  await expect(page).toHaveURL('/home?nuevo=true')
})

test('shared links and installed apps get the name, a text and pictures', async ({
  page,
  request,
}) => {
  await page.goto('/')
  const meta = (property: string) => page.locator(`meta[property="${property}"]`)
  await expect(meta('og:title')).toHaveAttribute('content', 'Catan')
  await expect(meta('og:description')).toHaveAttribute('content', landing.description('Catan'))
  const picture = (await meta('og:image').getAttribute('content'))!
  expect(new URL(picture).origin).toBe(new URL(page.url()).origin)
  expect((await request.get(picture)).headers()['content-type']).toBe('image/png')

  await expect(page.locator('link[rel="manifest"]')).toHaveAttribute(
    'href',
    '/manifest.webmanifest'
  )
  const response = await page.goto('/manifest.webmanifest')
  const manifest = await response!.json()
  expect(manifest).toMatchObject({ name: 'Catan', lang: 'es', start_url: '/' })
  for (const { src } of manifest.icons) expect((await request.get(src)).ok()).toBe(true)
})
