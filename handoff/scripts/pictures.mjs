// bun pictures.mjs LEVEL POSITION... : from the kept build, one load for each scenario, then all sizes by day and by night.
import { createRequire } from 'node:module'
import { mkdirSync, readFileSync } from 'node:fs'
import { spawn } from 'node:child_process'
import { createServer } from 'node:net'
const root = '/home/agustin/.t3/worktrees/catan-online/t3-c719129f-36770e8c4152d8fe/frontend/'
const { chromium } = createRequire(root)('@playwright/test')
const [level, ...positions] = process.argv.slice(2)
const OUT = '/tmp/cv/shots3d'
mkdirSync(OUT, { recursive: true })
const SIZES = [[390, 844], [844, 390], [1440, 900]]
const port = await new Promise(ok => { const s = createServer().listen(0, '127.0.0.1', () => { const { port } = s.address(); s.close(() => ok(port)) }) })
const server = spawn('bun', ['run', `${readFileSync('/tmp/cv/kept', 'utf8').trim()}/server/index.mjs`], { cwd: root, env: { ...process.env, NODE_ENV: 'production', HOST: '127.0.0.1', PORT: String(port), ENVIRONMENT: 'test' }, stdio: 'ignore' })
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
try {
  const page = await (await browser.newContext({ reducedMotion: 'reduce' })).newPage()
  await page.addInitScript(() => { try { localStorage.setItem('board-view.patient', '1') } catch {} })
  page.on('pageerror', e => console.log('pageerror', e.message.slice(0, 300)))
  for (const position of positions) {
    const start = Date.now()
    const large = position.endsWith('_large')
    await page.setViewportSize({ width: 390, height: 844 })
    await page.emulateMedia({ colorScheme: 'light', reducedMotion: 'reduce' })
    for (let turn = 0; turn < 20; turn++) {
      try { await page.goto(`http://127.0.0.1:${port}/dev/tablero3d?position=${position}&level=${level}&bare=true`, { timeout: 40000 }); break } catch { await new Promise(ok => setTimeout(ok, 500)) }
    }
    try {
      await page.locator('[data-ready=true]').waitFor({ timeout: 120000 })
      for (const [width, height] of large ? [SIZES[0], SIZES[2]] : SIZES) {
        await page.setViewportSize({ width, height })
        for (const time of ['day', 'night']) {
          await page.emulateMedia({ colorScheme: time === 'day' ? 'light' : 'dark', reducedMotion: 'reduce' })
          let last = ''
          // Two equal pictures in a row: the light, the hall and the size have settled.
          for (let i = 0; i < 12; i++) {
            await page.waitForTimeout(500)
            const now = (await page.screenshot({ path: `${OUT}/${position}-${level}-${width}x${height}-${time}.png`, timeout: 60000 })).toString('base64')
            if (now === last) break
            last = now
          }
        }
      }
      console.log(position, level, 'ok', Math.round((Date.now() - start) / 1000), 's')
    } catch (e) { console.log(position, level, 'FAILED', e.message.split('\n')[0]) }
  }
} finally { await browser.close(); server.kill('SIGKILL') }
