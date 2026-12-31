/**
 * tools/slot --light bun assets/src3d/murallas/proof.ts [--draft] [--low] [--only NAME,...] [--time day] [--out FOLDER]
 * Pictures of the expansion in three.js, with the outlines of the game and at its true scales. It needs a
 * build by assets/pack3d. Names: phone, laptop, near, dice, track.
 */
import { mkdir, writeFile } from 'node:fs/promises'
import { existsSync } from 'node:fs'
import { join } from 'node:path'

const HERE = import.meta.dir
const ROOT = join(HERE, '../../..')
const COMMON = join(HERE, '../common')
const at = (name: string) => (process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : undefined)
const [low, draft] = ['--low', '--draft'].map(name => process.argv.includes(name))
const out = at('--out') ?? '/tmp/murallas-proof/3d'
const only = at('--only')?.split(',')
const FILES = join(ROOT, 'frontend/public/assets3d')
const { chromium } = await import(Bun.resolveSync('playwright-core', COMMON)) // the packages of common
const start = performance.now()

const PAGE = `<!doctype html><script type="importmap">{"imports":{"three":"/common/node_modules/three/build/three.module.js","three/addons/":"/common/node_modules/three/examples/jsm/"}}</script><body style="margin:0"><script type="module" src="/murallas/proof.page.js"></script>`
const server = Bun.serve({
  port: 0,
  hostname: '127.0.0.1',
  fetch(request) {
    const path = decodeURIComponent(new URL(request.url).pathname)
    if (path === '/') return new Response(PAGE, { headers: { 'content-type': 'text/html' } })
    if (path.includes('..')) return new Response(null, { status: 204 })
    const drafts = join(HERE, '../.build/draft', path)
    const file = /^\/outlines.*json$/.test(path)
      ? join(ROOT, 'frontend/src/features/board3d', path)
      : /\.(glb|hdr|webp)$|hall_light/.test(path)
        ? draft && existsSync(drafts) ? drafts : join(FILES, path)
        : join(HERE, '..', path)
    return existsSync(file) ? new Response(Bun.file(file)) : new Response(null, { status: 404 })
  },
})
const browser = await chromium.launch({
  executablePath: Bun.which('chrome-headless-shell') ?? undefined,
  args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
})
try {
  await mkdir(out, { recursive: true })
  const page = await browser.newPage()
  page.on('pageerror', (e: Error) => console.error(e.message))
  page.on('console', (m: { type(): string; text(): string }) => m.type() === 'error' && !/404/.test(m.text()) && console.error(m.text()))
  await page.goto(`http://127.0.0.1:${server.port}/?glow=0.7`) // by night: README.md
  await page.waitForFunction('window.ready && window.ready2')
  const wants = (name: string) => !only || only.includes(name)
  const families = ['pieces', 'murallas', ...(wants('dice') ? ['dice'] : []), ...(wants('track') ? ['sea', 'terrain_a', 'terrain_b'] : [])]
  await page.evaluate((urls: string[]) => (window as any).load(urls), families.map(f => `/${f}${low ? '.low' : ''}.glb`))
  await page.evaluate((l: boolean) => (window as any).setup(l), low)
  const save = async (name: string, call: string) => {
    const url: string = await page.evaluate(call)
    await writeFile(join(out, `${low ? 'low-' : ''}${name}.png`), Buffer.from(url.split(',')[1], 'base64'))
    console.log(`${name} ${((performance.now() - start) / 1000).toFixed(1)} s`)
  }
  for (const time of (at('--time') ?? (low ? 'day' : 'day,night')).split(',')) {
    if (wants('phone')) await save(`phone-${time}`, `table({time:'${time}'})`)
    if (wants('laptop')) await save(`laptop-${time}`, `table({time:'${time}',unit:66,ratio:1.5,tilt:46,players:['blue','orange']})`)
    if (wants('near')) {
      await save(`near-banners-${time}`, `near('${time}',[['blue',[2,3,4]],['blue',[5,6,7]]])`)
      await save(`near-cities-${time}`, `near('${time}',[['red',[1,9,10]],['white',[11,12,8]],['orange',[13,14,15]]])`)
      await save(`near-raid-${time}`, `raidNear('${time}')`)
    }
    if (wants('dice')) await save(`dice-${time}`, `dice('${time}')`), await save(`dice-26px-${time}`, `dice('${time}',87,3)`)
    if (wants('track')) {
      await save(`track-${time}`, `track('${time}',2,{unit:150})`)
      await save(`track-phone-${time}`, `track('${time}',4,{unit:29.5,ratio:3,tilt:26,wide:11.4,at:[0,0,0]})`)
    }
  }
} finally {
  await browser.close()
  server.stop(true)
}
