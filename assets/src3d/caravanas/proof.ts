/**
 * bun assets/src3d/caravanas/proof.ts [--draft] [--low] [--only SCENE,...] [--out FOLDER]: the pieces of the
 * expansion on a real board, with the terrains, roads, houses, numbers and robber of the base game, from the
 * camera of the game. Run it through tools/slot. It needs a build by assets/pack3d.
 */
import { existsSync } from 'node:fs'
import { mkdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

const ROOT = join(import.meta.dir, '../../..')
const COMMON = join(import.meta.dir, '../common')
const has = (name: string) => process.argv.includes(name)
const at = (name: string) => (has(name) ? process.argv[process.argv.indexOf(name) + 1] : undefined)
const out = at('--out') ?? '/tmp/comarca-look/caravanas'
const low = has('--low')
const PUBLIC = join(ROOT, 'frontend/public/assets3d')
const DRAFTS = join(COMMON, '../.build/draft')
const { chromium } = await import(Bun.resolveSync('playwright-core', COMMON)) // the packages of common

const PAGE = `<!doctype html><script type="importmap">{"imports":{"three":"/common/node_modules/three/build/three.module.js","three/addons/":"/common/node_modules/three/examples/jsm/"}}</script><body style="margin:0"><script type="module" src="/proof.page.js"></script>`
const server = Bun.serve({
  port: 0,
  hostname: '127.0.0.1',
  fetch(request) {
    const path = decodeURIComponent(new URL(request.url).pathname)
    if (path === '/') return new Response(PAGE, { headers: { 'content-type': 'text/html' } })
    if (path === '/favicon.ico' || path.includes('..')) return new Response(null, { status: 204 })
    const file = path.startsWith('/common/') ? join(COMMON, path.slice(8))
      : path === '/board.json' ? join(ROOT, 'contracts/board.json')
      : path.startsWith('/outlines') ? join(ROOT, 'frontend/src/features/board3d', path)
      : path.startsWith('/caravanas') && has('--draft') ? join(DRAFTS, path)
      : /\.(glb|hdr|json|webp)$/.test(path) ? join(PUBLIC, path)
      : join(import.meta.dir, path)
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
  page.on('console', (m: { type(): string; text(): string }) => m.type() === 'error' && console.error(m.text()))
  await page.goto(`http://127.0.0.1:${server.port}/`)
  await page.waitForFunction('window.ready')
  await page.evaluate((l: boolean) => (window as any).load(l), low)
  const scenes: string[] = at('--only')?.split(',') ?? (await page.evaluate('window.scenes'))
  for (const scene of scenes) {
    const pictures: Record<string, string> = await page.evaluate((s: string) => (window as any).shots(s), scene)
    for (const [name, url] of Object.entries(pictures)) await writeFile(join(out, `${low ? 'low-' : ''}${scene}-${name}.png`), Buffer.from(url.split(',')[1], 'base64'))
  }
  console.log(`proof: ${out} (${scenes.join(', ')})`)
} finally {
  await browser.close()
  server.stop(true)
}
