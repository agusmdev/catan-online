/**
 * assets/pack3d --look <family>...: the finished files in three.js, as the game shows them, on one sheet.
 * Every family that exists stands on the board; the named ones also get close pictures and a turntable.
 * --views near,360 takes only those pictures, by day and by night, and makes no sheet: for the many looks while you work.
 * For mareas and mareas_sea it is a board of that expansion: --large for the one of 5 and 6 players.
 */
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import { existsSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { chromium } from 'playwright-core'
import contract from './contract.json'

const HERE = import.meta.dir
const ROOT = join(HERE, '../../..')
const FILES = join(ROOT, 'frontend/public/assets3d')
const args = process.argv.slice(2)
const flag = (name: string) => args.includes(name) && !!args.splice(args.indexOf(name), 1)
const option = (name: string) => (args.includes(name) ? args.splice(args.indexOf(name), 2)[1] : undefined)
const low = flag('--low')
const draft = flag('--draft')
const alone = flag('--alone')
const large = flag('--large')
const only = option('--only')?.split(',')
const wanted = option('--views')?.split(',')
const out = option('--out') ?? '/tmp/comarca-look'
const families = [...new Set(args)]
const start = performance.now()

const suffix = low ? '.low.glb' : '.glb'
const DRAFTS = join(HERE, '../.build/draft')
const list = (folder: string) =>
  existsSync(folder) ? readdirSync(folder).filter(f => f.endsWith(suffix) && (low || !f.endsWith('.low.glb'))).map(f => f.slice(0, -suffix.length)) : []
/** The named families come from the drafts with --draft. Their neighbours are always finished files. */
const fromDraft = new Set(draft ? list(DRAFTS).filter(f => families.includes(f)) : [])
const all = [...new Set([...list(FILES), ...fromDraft])]
for (const f of families) if (!all.includes(f)) throw new Error(`there is no ${f}${suffix}: run assets/pack3d ${f}`)
if (!families.length) families.push(...all)
const MAREAS = ['mareas', 'mareas_sea']
const mareas = families.length < all.length && families.some(f => MAREAS.includes(f)) ? (large ? 'large' : 'small') : undefined
/** The things of an expansion do not belong on the island of the rules: they get a table of their own. */
const map = mareas ?? (families.join() === 'voyages' ? 'voyages' : undefined)
const neighbours = map === 'voyages' ? /^(terrain_|pieces$|dice$)/ : /^(?!(sample|voyages|mareas|mareas_sea)$)/
const shown = alone ? families : all.filter(f => neighbours.test(f) || families.includes(f) || (mareas && MAREAS.includes(f)))

const PAGE = `<!doctype html><script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script>
<body style="margin:0"><script type="module" src="/look/page.js"></script>`
const server = Bun.serve({
  port: 0,
  hostname: '127.0.0.1',
  fetch(request) {
    const path = decodeURIComponent(new URL(request.url).pathname)
    if (path === '/') return new Response(PAGE, { headers: { 'content-type': 'text/html' } })
    if (path === '/favicon.ico' || path.includes('..')) return new Response(null, { status: 204 })
    const file = path.startsWith('/drafts/') ? join(DRAFTS, path.slice(8)) : path.startsWith('/assets3d/') ? join(FILES, path.slice(10)) : join(HERE, path)
    return existsSync(file) ? new Response(Bun.file(file)) : new Response(null, { status: 404 })
  },
})
const browser = await chromium.launch({
  executablePath: Bun.which('chrome-headless-shell') ?? undefined,
  args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
})
try {
  const page = await browser.newPage()
  page.on('pageerror', e => console.error(e.message))
  page.on('console', m => m.type() === 'error' && !/404/.test(m.text()) && console.error(m.text()))
  await page.goto(`http://127.0.0.1:${server.port}/`)
  await page.waitForFunction('window.look')
  const board = JSON.parse(await readFile(join(ROOT, 'contracts/board.json'), 'utf8'))
  await page.evaluate(([b, folder]) => (window as any).look.start(b, folder), [board, '/assets3d'] as const)
  const mine: { name: string; triangles: number; size: number[] }[] = []
  for (const family of [...shown].sort()) {
    const found = await page.evaluate(([url, l]) => (window as any).look.load([url], l), [`/${fromDraft.has(family) ? 'drafts' : 'assets3d'}/${family}${suffix}`, low] as const)
    if (families.includes(family)) mine.push(...found.filter((n: any) => (low || !n.name.endsWith('_low') || only) && (!only || only.some(o => n.name.startsWith(o)))))
  }
  const views = [
    { name: '1440', width: 1440, height: 900 },
    { name: '360', width: 360, height: 640, ratio: 2 },
    { name: 'near', width: 700, height: 520, zoom: 3.4, at: mareas ? [-0.6, 0, -0.5] : [0.1, 0, 0.3] },
    ...(mareas ? [{ name: 'sea', width: 700, height: 520, zoom: 3, at: large ? [6, 0, 0.6] : [4.1, 0, 0.6] }, { name: 'front', width: 700, height: 520, zoom: 3, at: [0.3, 0, 3.4] }] : []),
  ].filter(({ name }) => !wanted || wanted.includes(name))
  const [day, night] = [await page.evaluate(v => (window as any).look.board3d('day', ...v), [views, low, map] as const), await page.evaluate(v => (window as any).look.board3d('night', ...v), [views, low, map] as const)]
  await mkdir(out, { recursive: true })
  const title = families.join('-')
  const save = (name: string, url: string) => writeFile(join(out, `${title}-${name}.png`), Buffer.from(url.split(',')[1], 'base64'))
  for (const [time, { pictures }] of [['day', day], ['night', night]] as const) {
    for (const [i, { name }] of views.entries()) await save(`${name}-${time}`, pictures[i])
  }
  if (wanted) {
    console.log(`${out}: ${views.map(v => v.name).join(', ')} (${((performance.now() - start) / 1000).toFixed(1)} s), ${day.triangles} triangles, ${day.calls} draw calls with shadows`)
  } else {
    const turns: string[] = []
    for (const { name, triangles, size } of mine.filter(n => !/^(table|hall)/.test(n.name))) {
      const pictures: string[] = await page.evaluate(n => (window as any).look.turntable(n, 'day', 300), name)
      turns.push(`<section><h2>${name} <small>${triangles} triangles, ${size.map(v => v.toFixed(2)).join(' x ')}</small></h2>${pictures.map(p => `<img src="${p}" width="300">`).join('')}</section>`)
    }
    const row = (cells: string[]) => `<section>${cells.join('')}</section>`
    const img = (url: string, width: number) => `<img src="${url}" width="${width}">`
    await page.setViewportSize({ width: 1480, height: 900 })
    await page.setContent(`<style>body{margin:20px;background:#15100c;color:#e9dcc0;font:14px sans-serif}section{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:16px}h2{width:100%;margin:0;font-size:16px}small{font-weight:400;opacity:.7}</style>
      <h2>${families.join(', ')}${low ? ' (low level)' : ''} <small>whole board: ${day.triangles} triangles, ${day.calls} draw calls with shadows</small></h2><br>
      ${row([img(day.pictures[2], 712), img(night.pictures[2], 712)])}${row([img(day.pictures[0], 712), img(night.pictures[0], 712)])}
      ${row([img(day.pictures[1], 360), img(night.pictures[1], 360)])}${row(day.pictures.slice(3).flatMap((p, i) => [img(p, 712), img(night.pictures[i + 3], 712)]))}${turns.join('')}`)
    const sheet = join(out, `${title}-sheet.png`)
    await page.screenshot({ path: sheet, fullPage: true })
    console.log(`${sheet} (${((performance.now() - start) / 1000).toFixed(1)} s); every picture at its full size is next to it`)
  }
} finally {
  await browser.close()
  server.stop(true)
}
