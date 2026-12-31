// node shoot.mjs NAME QUERY WIDTHxHEIGHT light|dark [measure] [clip x,y,w,h] [zoom N]
import { createRequire } from 'node:module'
const require = createRequire('/home/agustin/.t3/worktrees/catan-online/t3-40afbeef-393bb15b7146e3c6/frontend/package.json')
const { chromium } = require('@playwright/test')
const jobs = process.argv.slice(2).map(j => j.split('|'))
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] })
const run = async ([name, query, size, scheme, ...more]) => {
  const [width, height] = size.split('x').map(Number)
  const page = await browser.newPage({ viewport: { width, height }, colorScheme: scheme, reducedMotion: 'reduce', deviceScaleFactor: width < 500 ? 2 : 1 })
  page.on('pageerror', e => console.log(name, 'ERROR', e.message.slice(0, 300)))
  page.on('console', m => { if (/error|warn/.test(m.type()) && !/GPU stall|GL Driver|Clock|Solid|KHR_/.test(m.text())) console.log(name, m.type(), m.text().slice(0, 200)) })
  await page.goto('http://localhost:3427/dev/tablero3d?' + query, { timeout: 110000, waitUntil: 'domcontentloaded' })
  const t0 = Date.now()
  await page.waitForFunction(() => document.querySelector('[data-ready=true],[data-failed=true]'), null, { timeout: 400000, polling: 1000 })
  console.log(name, 'ready after', Math.round((Date.now() - t0) / 1000), 's', await page.locator('[data-failed=true]').count() ? 'FAILED TO FLAT' : '')
  await page.waitForTimeout(more.includes('soon') ? 2000 : 9000)
  const zoom = more.find(m => m.startsWith('zoom'))
  if (zoom) { const [, n, x, y] = zoom.split(','); await page.mouse.move(+x, +y); for (let i = 0; i < +n; i++) { await page.mouse.wheel(0, -240); await page.waitForTimeout(350) } await page.waitForTimeout(2500) }
  await page.screenshot({ path: `/tmp/voy3d/${name}.png`, timeout: 90000 })
  if (more.includes('measure')) {
    await page.getByRole('button', { name: 'Medir' }).press('Enter', { timeout: 120000 })
    const out = page.getByRole('status', { name: 'Medidas' })
    await out.filter({ hasText: 'withShadows' }).waitFor({ timeout: 100000 })
    console.log(name, await out.innerText())
  }
  await page.close(); console.log(name, 'done')
}
for (const job of jobs) await run(job).catch(e => console.log(job[0], 'FAILED', e.message.slice(0, 400)))
await browser.close()
