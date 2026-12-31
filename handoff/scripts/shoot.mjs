import { createRequire } from 'node:module'
const require = createRequire('/home/agustin/.t3/worktrees/catan-online/t3-668f529a-029e92c7194efd53/frontend/package.json')
const { chromium } = require('@playwright/test')
import { readFileSync } from 'node:fs'
const [, , file, out = '/tmp/murallas-proof/work', only] = process.argv
const shots = JSON.parse(readFileSync(file, 'utf8')).filter(s => !only || s.name.includes(only))
const SIZE = { p: [360, 740], t: [768, 1024], d: [1440, 900], s: [740, 360] }
const browser = await chromium.launch()
const quiet = p => p.catch(e => console.log('SHOT', String(e).slice(0, 120)))
const one = async s => {
  const [width, height] = SIZE[s.size]
  const ctx = await browser.newContext({ viewport: { width, height }, colorScheme: s.night ? 'dark' : 'light', reducedMotion: s.move ? 'no-preference' : 'reduce', hasTouch: s.size === 'p' })
  const page = await ctx.newPage()
  const errors = []
  page.on('console', m => m.type() === 'error' && errors.push(m.text().slice(0, 300)))
  page.on('pageerror', e => errors.push('PAGE ' + String(e).slice(0, 400)))
  try {
    await page.goto('http://localhost:3977' + s.url, { timeout: 60000 })
    if (s.url.includes('momento')) { await page.locator('[data-sprite^="tiles/"]').first().waitFor({ timeout: 45000, state: 'attached' }); if (/turno|ruina/.test(s.url)) await page.getByRole('button', { name: 'Terminar turno' }).first().waitFor({ timeout: 30000 }).catch(() => errors.push('NO LEGAL')) }
    await page.waitForTimeout(1500)
    for (const step of s.do ?? []) {
      const [kind, value, extra] = step
      if (kind === 'click') await page.getByRole(extra ?? 'button', { name: value, exact: true }).first().click({ timeout: 8000 })
      if (kind === 'has') await page.getByRole(extra ?? 'button', { name: value }).first().click({ timeout: 8000 })
      if (kind === 'css') await page.locator(value).nth(extra ?? 0).click({ timeout: 8000, force: true })
      if (kind === 'key') await page.locator(value).nth(extra ?? 0).press('Enter')
      if (kind === 'wait') await page.waitForTimeout(value)
      if (kind === 'scroll') await page.locator(value).first().evaluate((e, y) => e.scrollTo(0, y), extra)
      if (kind === 'check') await page.locator('label').filter({ hasText: value }).nth(extra ?? 0).click({ timeout: 8000 })
      await page.waitForTimeout(450)
    }
  } catch (e) { errors.push('STEP ' + String(e).split('\n').slice(0, 3).join(' ')) }
  await quiet(page.screenshot({ path: `${out}/${s.name}.png`, timeout: 90000, animations: 'disabled' }))
  const wide = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth)
  console.log(s.name, wide ? 'SCROLLS SIDEWAYS' : 'ok', [...new Set(errors)].join(' | '))
  await ctx.close()
}
const queue = [...shots]
await Promise.all(Array.from({ length: 3 }, async () => { while (queue.length) await one(queue.shift()) }))
await browser.close()
