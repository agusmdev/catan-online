// bun shoot3d.mjs OUT "name|position|level|w|h|scheme|zoomsteps|extra search" ...   pictures of the dev page
import { createRequire } from 'node:module'
import { mkdirSync } from 'node:fs'
const root = '/home/agustin/.t3/worktrees/catan-online/t3-c719129f-36770e8c4152d8fe/frontend/'
const { chromium } = createRequire(root)('@playwright/test')
const [out, ...shots] = process.argv.slice(2)
mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
// One page for all: its cache keeps the modules and the models.
const page = await (await browser.newContext({ reducedMotion: 'reduce' })).newPage()
let name = ''
await page.addInitScript(() => { try { localStorage.setItem('board-view.patient', '1') } catch {} })
page.on('pageerror', e => console.log(name, 'pageerror', e.message.slice(0, 300)))
page.on('console', m => m.type() === 'error' && !/Failed to load/.test(m.text()) && console.log(name, m.text().slice(0, 250)))
for (const shot of shots) {
  const [own, position, level, w, h, scheme, zoom = '0', extra = ''] = shot.split('|')
  name = own
  for (let turn = 0; turn < 2; turn++) {
    const start = Date.now()
    try {
      await page.setViewportSize({ width: +w, height: +h })
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: 'reduce' })
      await page.goto(`http://127.0.0.1:3917/dev/tablero3d?position=${position}&level=${level}&bare=true${extra}`, { timeout: 40000 })
      await page.locator('[data-ready=true]').waitFor({ timeout: 90000 })
      if (+zoom) {
        await page.locator('section[data-view]').hover()
        for (let i = 0; i < +zoom; i++) await page.keyboard.press('+')
      }
      await page.waitForTimeout(level === 'low' ? 1200 : 3000)
      await page.screenshot({ path: `${out}/${name}.png`, timeout: 60000 })
      console.log(name, 'ok', Date.now() - start, 'ms')
      break
    } catch (e) { console.log(name, 'FAILED', Date.now() - start, 'ms', e.message.split('\n')[0]) }
  }
}
await browser.close()
