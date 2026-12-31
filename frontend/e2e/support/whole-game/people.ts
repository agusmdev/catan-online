/** The people of a whole game: each has a browser and a line of their own, and signs in on the page. */
import { t } from '../../../src/i18n/es'
import {
  BOARD_VIEW_KEY,
  BOARD_VIEW_PATIENT_KEY,
  type BoardView,
} from '../../../src/types/board-view'
import {
  expect as expectSoon,
  PASSWORD,
  uniqueEmail,
  type Browser,
  type BrowserContext,
  type Page,
} from '../../fixtures'
import { playOf, type Choice } from './expansion'
import { PATIENCE, type Hands } from './hands'
import { Line } from './line'
import { Random } from './random'
import type { Site } from './site'
import { Watcher } from './watcher'
import type { RoomSettings } from '../../../src/types/room'

const SCREENS = [
  { name: 'desktop', viewport: { width: 1440, height: 900 }, hasTouch: false },
  { name: 'phone', viewport: { width: 360, height: 740 }, hasTouch: true },
  { name: 'laptop', viewport: { width: 1280, height: 800 }, hasTouch: false },
  { name: 'tablet', viewport: { width: 768, height: 1024 }, hasTouch: false },
]
const NAMES = ['Ana', 'Bruno', 'Carla', 'Diego', 'Elsa', 'Fabio']
export { PATIENCE }
/** Pages open slowly where many share the machine. */
const expect = expectSoon.configure({ timeout: PATIENCE })

export interface Person extends Hands {
  name: string
  screen: string
  seat: number
  /** The 3D table has no pictures of pieces to read. */
  isFlat: boolean
  isGuest: boolean
  /** Of an account. Empty for a guest. */
  email: string
  context: BrowserContext
  line: Line
  /** Of the page that plays. */
  watcher: Watcher
  /** Of every page this person ever had. */
  watchers: Watcher[]
  /** How often the person loaded the page again. */
  reloads: number
  /** Nobody is at the page, or its line is lost: it cannot play, and may show an old table. */
  isAway: boolean
  /** Its line is bad, or was a moment ago: the browser may write that in its console. */
  isTroubled: boolean
}

export interface Meeting {
  board: 'variable' | 'fixed'
  /** 2 only for an expansion that is for two, and 5 or 6 on the large board. */
  players: number
  /** What the host chooses beside the board. */
  expansion?: Choice | null
  /** The devices of the people, by their names in SCREENS. The host is first. */
  screens?: string[]
  /** How many of the seats are bots. */
  bots: number
  /** Everybody by the code of a private room, or strangers by the ranked queue. */
  by: 'code' | 'queue'
  /** Null: no clock. The queue has its own. */
  turnSeconds: number | null
  /** The place in the list of who plays on the 3D table. */
  view3d?: number
}

const button = (page: Page, name: string) => page.getByRole('button', { name, exact: true })
const press = ({ touch }: Person, target: ReturnType<typeof button>) =>
  touch ? target.tap() : target.click()

/** Opens a page of this person and listens to it from its first byte on. */
export async function openPage(person: Person, site: Site): Promise<Page> {
  const page = await person.context.newPage()
  page.setDefaultTimeout(PATIENCE)
  const isLineBad = () => person.isTroubled || site.isDown
  person.page = page
  person.watcher = new Watcher(page, site.backendUrl, isLineBad, person.play)
  person.watchers.push(person.watcher)
  return page
}

async function arrive(browser: Browser, site: Site, index: number, view: BoardView, plan: Meeting) {
  const device = plan.screens?.[index] ?? SCREENS[index].name
  const found = SCREENS.find(({ name }) => name === device)
  if (!found) throw new Error(`no screen ${device}: ${SCREENS.map(({ name }) => name).join()}`)
  const { name: screen, viewport, hasTouch } = found
  const line = await Line.open(site.backendUrl, new Random('line', index).next)
  const values = {
    [BOARD_VIEW_KEY]: view,
    ...(view !== 'flat' && { [BOARD_VIEW_PATIENT_KEY]: 'yes' }),
  }
  const context = await browser.newContext({
    baseURL: site.url,
    viewport,
    hasTouch,
    isMobile: hasTouch,
    // Only what goes to the game server takes this line. The pages come from a good one.
    proxy: { server: line.address, bypass: new URL(site.url).host },
    storageState: {
      cookies: [],
      origins: [
        {
          origin: site.url,
          localStorage: Object.entries(values).map(([name, value]) => ({ name, value })),
        },
      ],
    },
  })
  const person = {
    name: `${NAMES[index]} ${screen}`,
    screen,
    seat: -1,
    names: [],
    isFlat: view === 'flat',
    isGuest: false,
    email: '',
    touch: hasTouch,
    wide: viewport.width >= 1280,
    doubles: false,
    context,
    line,
    watchers: [],
    reloads: 0,
    isAway: false,
    isTroubled: false,
    look: async () => {},
    play: playOf(plan.expansion),
    legal: [],
  } as unknown as Person
  person.sent = () => person.watcher.sent.length
  await openPage(person, site)
  return person
}

/** Makes an account, or goes in without one. */
async function signIn(person: Person, site: Site, isGuest: boolean) {
  const { page, name } = person
  person.isGuest = isGuest
  if (isGuest) {
    await page.goto('/login')
    await page.getByLabel(t.auth.guest.name).fill(name)
    await press(person, button(page, t.auth.guest.submit))
  } else {
    // No page makes an account without Google, which this site does not have.
    const email = uniqueEmail('whole')
    person.email = email
    // Not `page.request`: that one takes the line of the browser.
    const made = await fetch(`${site.backendUrl}/auth/register`, {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ email, raw_password: PASSWORD, display_name: name }),
    })
    expect(made.status).toBe(201)
    await page.goto('/login')
    await page.getByLabel(t.auth.fields.email).fill(email)
    await page.getByLabel(t.auth.fields.password).fill(PASSWORD)
    await press(person, page.getByRole('main').getByRole('button', { name: t.auth.signIn }))
  }
  await expect(page).toHaveURL('/home')
}

/** Puts an expansion that the page does not offer yet into the room of this host, as it begins. */
async function giveExpansion(site: Site, host: Person, { type }: Choice) {
  const { page, email } = host
  const [, , room] = new URL(page.url()).pathname.split('/')
  const ask = async (path: string, method: string, body?: object, token?: string) => {
    const answer = await fetch(`${site.backendUrl}${path}`, {
      method,
      headers: {
        ...(body && { 'content-type': 'application/json' }),
        ...(token && { authorization: `Bearer ${token}` }),
      },
      body: body && JSON.stringify(body),
    })
    expect(answer.ok, `${method} ${path}: ${answer.status}`).toBe(true)
    return (await answer.json()) as Record<string, unknown>
  }
  const session = await ask('/auth/login', 'POST', { email, password: PASSWORD })
  const token = String(session.id)
  const { settings } = (await ask(`/rooms/${room}`, 'GET', undefined, token)) as {
    settings: RoomSettings
  }
  const expansion = playOf({ type } as Choice)!.start
  await ask(`/rooms/${room}/settings`, 'PUT', { ...settings, board: 'variable', expansion }, token)
}

/** The host makes a room, the others come by its link or its code, and it starts. */
async function meetByCode(people: Person[], plan: Meeting, site: Site) {
  const text = t.room
  const { settings } = text
  const [host, ...friends] = people
  const { page } = host
  await button(page, text.start.create.action).click()
  await expect(page.getByRole('heading', { name: text.yourTitle })).toBeVisible()
  const choose = async (name: string) => {
    const radio = page.getByRole('radio', { name, exact: true })
    await page.locator('label').filter({ has: radio }).click()
    await expect(radio).toBeChecked()
  }
  const play = playOf(plan.expansion)
  if (play && plan.expansion) {
    const { name } = t[plan.expansion.type]
    const radio = page.getByRole('radio', { name, exact: true })
    // One that is not offered yet comes to the room through the API. The rest is chosen by hand.
    if ((await radio.count()) === 0) await giveExpansion(site, host, plan.expansion)
    else await choose(name)
    await expect(radio).toBeChecked()
    await play.choose(page, plan.expansion)
  } else await choose(settings.board[plan.board])
  // A choice for so many people and no other says it, and there is nothing to choose.
  if (play?.seats(plan.expansion!)?.length === 1)
    await expect(page.getByText(settings.players.exactly(plan.players))).toBeVisible()
  else await choose(settings.players.count(plan.players))
  const { time } = settings
  const label = plan.turnSeconds === null ? time.none : time.value(plan.turnSeconds)
  await page.getByLabel(time.label).selectOption({ label })
  const spelled = await page
    .getByText(/^Código de la sala: /)
    .first()
    .textContent()
  const code = spelled!.split(': ')[1].replaceAll(' ', '')
  await Promise.all(
    friends.map(async (friend, index) => {
      if (index === 0) await friend.page.goto(`/unirse/${code}`)
      else {
        await friend.page.getByLabel(text.start.join.label).fill(code)
        await press(friend, button(friend.page, text.start.join.action))
      }
      await press(friend, button(friend.page, text.join.action))
      await expect(friend.page).toHaveURL(/\/sala\//)
    })
  )
  for (let count = 0; count < plan.bots; count++) {
    const add = page.getByRole('button', { name: text.seats.addBotAt(people.length + count) })
    if (!(await add.isVisible())) await page.getByText(settings.bots.allow).click()
    await add.click()
    await expect(add).toBeHidden()
  }
  await Promise.all(
    friends.map(async friend => {
      await press(friend, button(friend.page, text.ready.action))
      await expect(button(friend.page, text.ready.undo)).toBeVisible()
    })
  )
  const { begin } = text
  await expect(
    page.getByText(plan.bots > 0 ? begin.readyWithBots(plan.bots) : begin.ready)
  ).toBeVisible()
  await button(page, begin.action).click()
}

async function meetInQueue(people: Person[]) {
  const text = t.matchmaking
  await Promise.all(
    people.map(async person => {
      await press(person, person.page.getByRole('link', { name: text.start.action }))
      await press(person, button(person.page, text.search))
    })
  )
}

/** Everybody signs in, meets and sits at the table. In the order of the list, not of the seats. */
export async function gather(browser: Browser, site: Site, plan: Meeting): Promise<Person[]> {
  const count = plan.players - plan.bots
  const people = await Promise.all(
    Array.from({ length: count }, (_, index) =>
      arrive(browser, site, index, index === plan.view3d ? 'low' : 'flat', plan)
    )
  )
  // Guests have no place in the ranked queue (WS-QUEUE-2).
  await Promise.all(
    people.map((person, index) => signIn(person, site, plan.by === 'code' && index % 2 === 1))
  )
  try {
    await (plan.by === 'code' ? meetByCode(people, plan, site) : meetInQueue(people))
  } catch (error) {
    // What the pages heard and wrote until then says why.
    const heard = people.flatMap(({ name, watcher }) =>
      watcher.takeFaults().map(fault => `${name}: ${fault}`)
    )
    throw new Error([(error as Error).message, ...heard].join('\n'), { cause: error })
  }
  await Promise.all(
    people.map(async ({ page }) => {
      // The queue waits half a minute before it takes three (WS-QUEUE-4).
      await expect(page).toHaveURL(/\/partida\//, { timeout: 60_000 })
    })
  )
  return people
}
