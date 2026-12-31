// bun look.ts SIZE[,SIZE] THEME [scenario,...] [ACTION] : pictures of the script page, from the views of the contract.
import { readFileSync, mkdirSync } from 'node:fs'
import { chromium } from '/home/agustin/.t3/worktrees/catan-online/t3-eb6806a8-1a5e611ba2500845/frontend/node_modules/@playwright/test/index.mjs'
const ROOT = '/home/agustin/.t3/worktrees/catan-online/t3-eb6806a8-1a5e611ba2500845'
const URL_ = process.env.LOOK_URL ?? 'http://127.0.0.1:4631'
const [sizes, theme, names = '', action = ''] = process.argv.slice(2)
const scenarios = names && names !== 'all' ? names.split(',') : ['open_road','duel','fair','river_mills','lanterns','coast_fires','workshops']
const read = (p: string) => JSON.parse(readFileSync(`${ROOT}/contracts/examples/${p}.json`, 'utf8'))
const message = (n: string, c = {}) => ({ type: 'message', message: { ...read(`socket/ServerMessage/${n}`), ...c } })
const NO_TRADE = { offer: null, proposals: [] }
function rich(scenario: string) {
  if (process.env.SIX) { const all = JSON.parse(readFileSync(`/tmp/cv/six-${scenario}.json`, 'utf8')); return all[action || 'main'] ?? all.main }
  const file = scenario === 'lanterns' && action === 'bid' ? 'lanterns_bid' : scenario === 'lanterns' && action === 'march' ? 'lanterns_march' : scenario === 'duel' && action === 'settlers' ? 'duel_settlers' : `${scenario}_gift`
  const view = read(`engine/View/caravanas_${file}.owner`)
  const p = view.public, t = p.expansion.table, me = view.seat
  if (file.endsWith('_gift') && action !== 'gift') {
    const turn = { ...p.phase.turn, active: me }
    p.phase = { type: 'main', turn, dice: [4, 4], trade: NO_TRADE }; p.must_act = [me]
    view.own.resources = { wood: 3, brick: 2, wool: 2, wheat: 1, ore: 2 }; p.players[me].resource_cards = 10
  }
  if (scenario === 'river_mills') {
    [20, 45, 41, 59].forEach((e, i) => { if (p.roads[e] === null) p.roads[e] = i % p.players.length })
    t.mills = p.buildings.flatMap((b: any, c: number) => b && [13,18,24,30,36,41,45,49,33,28,34,29,23].includes(c) ? [c] : []).slice(0, 3); t.keeper = 1
  }
  if (scenario === 'coast_fires') {
    t.raiders[0] = 2; t.raiders[2] = 1; t.raiders[11] = 1; t.beacons[7] = 0; t.beacons[16] = 1; t.beacons[15] = 2
    t.raiders[7] = t.raiders[16] = t.raiders[15] = 0
    t.riders = [{ edge: 5, seat: 0, rode: false }, { edge: 22, seat: 1, rode: true }, { edge: 40, seat: 2, rode: false }, { edge: 60, seat: 3, rode: false }]
  }
  if (scenario === 'workshops') { t.paved = p.roads.flatMap((s: any, e: number) => s === null ? [] : [e]).slice(0, 5); t.coins[me] = 9; t.wagons[me].strength = 6 }
  if (scenario === 'fair') { t.coins[me] = 19; t.prices = { wood: 2, brick: 4, wool: 3, wheat: 1, ore: 5 } }
  if (scenario === 'duel') t.favours[me] = 3
  return view
}
const snap = message('seat_snapshot').message as any
const game_id = snap.game_id
const NAMES = ['Ana', 'Bruno', 'Invitado 4821', 'Carolina', 'Maximiliano', 'Eva']
const players = NAMES.map((display_name, seat) => ({ ...snap.players[seat % 4], seat, player: { ...snap.players[seat % 4].player, display_name } }))
mkdirSync('/tmp/cv/shots', { recursive: true })
const browser = await chromium.launch()
await Promise.all(sizes.split(',').map(async size => {
  const [width, height] = size.split('x').map(Number)
  const context = await browser.newContext({ viewport: { width, height }, colorScheme: theme === 'night' ? 'dark' : 'light', reducedMotion: 'reduce', hasTouch: width < 1000, deviceScaleFactor: width < 1000 ? 2 : 1 })
  const page = await context.newPage()
  page.on('pageerror', e => console.log(size, 'ERROR', e.message.slice(0, 300)))
  page.on('console', m => { if (m.type() === 'error' && !/Failed to load|ERR_CONN/.test(m.text())) console.log(size, 'console', m.text().slice(0, 200)) })
  if (process.env.BIG) await page.addInitScript(() => addEventListener('DOMContentLoaded', () => (document.documentElement.style.fontSize = '200%')))
  for (const scenario of scenarios) {
    const view = rich(scenario)
    const bids = { type: 'expansion', event: { type: 'caravanas', event: { type: 'bids_opened', counts: [0, 3, 1, 2], guide: 1, paid: { wood: 2, brick: 0, wool: 1, wheat: 0, ore: 0 } } } }
    const recent = scenario === 'lanterns' ? [{ seq: 41, origin: 'player', events: [bids] }] : []
    const script = [{ type: 'token', token: 'one' }, { type: 'follow', target: { type: 'game', game_id } }, { type: 'opened' }, message('welcome'), message('seat_snapshot', { view, players: players.slice(0, view.public.players.length), recent })]
    await page.goto(`${URL_}/dev/partida`)
    await page.locator('#script').fill(JSON.stringify(script))
    await page.getByRole('button', { name: 'Mostrar' }).or(page.locator('button.w-fit')).first().click()
    await page.getByRole('region', { name: 'Tablero', includeHidden: true }).waitFor({ timeout: 20000 })
    await page.waitForLoadState('networkidle').catch(() => {}); await page.waitForTimeout(300)
    for (const step of (process.env.CLICK ?? '').split('|').filter(Boolean)) {
      await page.getByRole('button', { name: new RegExp(step) }).first().click({ timeout: 5000 }).catch(e => console.log(size, scenario, 'no button', step))
      await page.waitForTimeout(450)
    }
    if (process.env.END) { await page.evaluate(() => { for (const e of document.querySelectorAll('.t3-table, [role=dialog] .overflow-y-auto, .t3-exchange .overflow-y-auto, [data-status] .overflow-y-auto')) e.scrollTop = 1e6 }); await page.waitForTimeout(250) }
    const cut = await page.evaluate(() => [...document.querySelectorAll<HTMLElement>('button, p, span, li, h2, h3, dt, dd')].filter(e => {
      if (!e.checkVisibility() || e.closest('.sr-only') || e.closest('[data-hand]') || ![...e.childNodes].some(n => n.nodeType === 3 && n.textContent!.trim())) return false
      const r = document.createRange(); r.selectNodeContents(e); const t = r.getBoundingClientRect(); if (t.width < 2) return false
      for (let a: HTMLElement | null = e; a; a = a.parentElement) { const o = getComputedStyle(a); if (/hidden|clip/.test(o.overflowX)) { const b = a.getBoundingClientRect(); if (t.right > b.right + 1.5 || t.left < b.left - 1.5) return true } }
      return t.right > innerWidth + 1 || t.left < -1
    }).map(e => e.textContent!.trim().slice(0, 40)))
    if (cut.length) console.log(size, scenario, action, 'CUT', JSON.stringify([...new Set(cut)].slice(0, 8)))
    if (process.env.RULES) {
      const cdp = await context.newCDPSession(page); await cdp.send('DOM.enable'); await cdp.send('CSS.enable')
      const { root } = await cdp.send('DOM.getDocument', { depth: 0 })
      const { nodeIds } = await cdp.send('DOM.querySelectorAll', { nodeId: root.nodeId, selector: '.t3-stats svg' })
      for (const nodeId of [nodeIds[0], nodeIds[4]]) {
        const got = await cdp.send('CSS.getMatchedStylesForNode', { nodeId })
        console.log(size, 'RULES', JSON.stringify(got.matchedCSSRules!.filter(m => m.rule.style.cssProperties.some(q => /^(width|zoom|scale)$/.test(q.name))).map(m => [m.rule.selectorList.text, m.rule.style.cssProperties.find(q => /^(width|zoom)$/.test(q.name))?.value, m.rule.media?.map(x => x.text), (m.rule as any).containerQueries?.map((x: any) => x.text)])))
      }
      console.log('HTML', (await page.locator('.t3-stats').first().evaluate(e => e.outerHTML)).slice(0, 900))
    }
    if (process.env.PROBE) console.log(size, scenario, 'PROBE', JSON.stringify(await page.evaluate(() => [...document.querySelectorAll('.t3-stats')].slice(0, 1).flatMap(r => [...r.querySelectorAll('svg')].map(e => [e.querySelector('use')?.getAttribute('href')?.slice(-28), Math.round(e.getBoundingClientRect().width), getComputedStyle(e).width, getComputedStyle(e.parentElement!.parentElement!).fontSize, e.getAttribute('class')])))))
    const tag = [process.env.SIX && 'six', scenario, size, theme, action, process.env.TAG].filter(Boolean).join('-')
    await page.screenshot({ path: `/tmp/cv/shots/${tag}.png` })
  }
}))
await browser.close(); console.log('done')
