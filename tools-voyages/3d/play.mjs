// The game screen of view 7 (a voyage) and of a player who may build a wharf, on the 3D table.
import { createRequire } from 'node:module'
import { readFileSync } from 'node:fs'
const root = '/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6'
const { chromium } = createRequire(root + '/frontend/package.json')('@playwright/test')
const read = p => JSON.parse(readFileSync(`${root}/contracts/examples/${p}.json`, 'utf8'))
const [name, example, target, size, scheme, storage] = process.argv.slice(2)
const [width, height] = size.split('x').map(Number)
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const context = await browser.newContext({ viewport: { width, height }, colorScheme: scheme, reducedMotion: 'reduce', storageState: { cookies: [], origins: [{ origin: 'http://localhost:3427', localStorage: JSON.parse(storage) }] } })
const page = await context.newPage()
page.on('pageerror', e => console.log('ERROR', e.message.slice(0, 300)))
const view = read(`engine/View/voyages_${example}`)
Object.assign(view.own.resources, { wood: 1, wool: 1 }); view.public.players[view.seat].resource_cards = Object.values(view.own.resources).reduce((a, b) => a + b)
const snap = read('socket/ServerMessage/seat_snapshot')
const message = { ...snap, view, players: snap.players.slice(0, view.public.players.length), clocks: { ...snap.clocks, seats: [] }, recent: [] }
const script = [{ type: 'token', token: 'one' }, { type: 'follow', target: { type: 'game', game_id: snap.game_id } }, { type: 'opened' }, { type: 'message', message: read('socket/ServerMessage/welcome') }, { type: 'message', message }]
await page.goto('http://localhost:3427/dev/partida', { timeout: 110000 })
await page.getByLabel('Lo que pasa, en orden (JSON)').fill(JSON.stringify(script))
await page.getByRole('button', { name: 'Ver la pantalla' }).click()
await page.locator('canvas').waitFor({ timeout: 300000 })
await page.waitForTimeout(3000)
await page.getByRole('button', { name: 'Construir' }).first().click()
await page.getByRole('button', { name: /^Botar/ }).click()
const shot = async () => (await page.locator('canvas').screenshot({ timeout: 90000 })).toString('base64')
const settle = async (what, before) => {
  const t0 = Date.now(); let last = before
  while (Date.now() - t0 < 90000) { await page.waitForTimeout(1500); const now = await shot(); if (now !== before && now === last) { console.log(what, 'drawn after', Math.round((Date.now() - t0) / 1000), 's'); return now } last = now }
  console.log(what, 'NEVER SETTLED, changed:', last !== before); return last
}
await page.locator('[data-target^="hex-"]').first().waitFor({ state: 'attached', timeout: 60000 })
const one = await settle('marks', '')
await page.waitForTimeout(8000)
await page.screenshot({ path: `/tmp/voy3d/${name}-0.png`, timeout: 90000 })
const before = await shot()
await page.locator(`[data-target="${target}"]`).focus(); await page.keyboard.press('Enter')
await page.getByText('¿Navío aquí?').waitFor({ timeout: 30000 })
await page.waitForTimeout(40000) // the focus ring is HTML and changes at once: only time says that the picture is new
await page.screenshot({ path: `/tmp/voy3d/${name}-1.png`, timeout: 90000 })
console.log(name, 'done', await page.locator('[data-view]').getAttribute('data-view'), (await page.locator('[data-target]').evaluateAll(all => all.map(e => e.dataset.target))).join(' '))
await browser.close()
