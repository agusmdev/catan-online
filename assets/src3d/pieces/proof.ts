/**
 * bun assets/src3d/pieces/proof.ts [--draft] [--out FOLDER]: every player on every terrain, in three.js.
 * It writes the sheet at the scale of a 360 px phone, as people see it and as people who do not see red
 * or green see it, and close pictures. Run it through tools/slot. It needs a build by assets/pack3d.
 */
import { mkdir, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

const ROOT = join(import.meta.dir, '../../..')
const COMMON = process.env.COMMON ?? join(import.meta.dir, '../common')
const at = (name: string) => (process.argv.includes(name) ? process.argv[process.argv.indexOf(name) + 1] : undefined)
const out = at('--out') ?? '/tmp/art3d/pieces'
const files = at('--files') ?? (process.argv.includes('--draft') ? join(COMMON, '../.build/draft') : join(ROOT, 'frontend/public/assets3d'))
const { chromium } = await import(Bun.resolveSync('playwright-core', COMMON)) // the packages of common
const sharp = (await import(Bun.resolveSync('sharp', COMMON))).default

const PAGE = `<!doctype html><script type="importmap">{"imports":{"three":"/common/node_modules/three/build/three.module.js","three/addons/":"/common/node_modules/three/examples/jsm/"}}</script><body style="margin:0"><script type="module" src="/proof.page.js"></script>`
const server = Bun.serve({
  port: 0,
  hostname: '127.0.0.1',
  fetch(request) {
    const path = decodeURIComponent(new URL(request.url).pathname)
    if (path === '/') return new Response(PAGE, { headers: { 'content-type': 'text/html' } })
    if (path === '/favicon.ico' || path.includes('..')) return new Response(null, { status: 204 })
    if (path.startsWith('/common/')) return new Response(Bun.file(join(COMMON, path.slice(8))))
    if (/\.(glb|hdr|json|webp)$/.test(path)) return new Response(Bun.file(join(path.startsWith('/pieces') ? files : join(ROOT, 'frontend/public/assets3d'), path)))
    return new Response(Bun.file(join(import.meta.dir, path)))
  },
})
const browser = await chromium.launch({
  executablePath: Bun.which('chrome-headless-shell') ?? undefined,
  args: ['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
})

/** Machado, Oliveira and Fernandes 2009, in linear light, for people without the red or the green cones. */
const BLIND = {
  protan: [0.152286, 1.052583, -0.204868, 0.114503, 0.786281, 0.099216, -0.003882, -0.048116, 1.051998],
  deutan: [0.367322, 0.860646, -0.227968, 0.280085, 0.672501, 0.047413, -0.01182, 0.04294, 0.968881],
}
const linear = (v: number) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)
const srgb = (v: number) => (v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055)
async function blind(png: Buffer, m: number[]) {
  const { data, info } = await sharp(png).removeAlpha().raw().toBuffer({ resolveWithObject: true })
  for (let i = 0; i < data.length; i += 3) {
    const c = [0, 1, 2].map(k => linear(data[i + k] / 255))
    for (let k = 0; k < 3; k++) data[i + k] = Math.round(255 * srgb(Math.min(1, Math.max(0, m[k * 3] * c[0] + m[k * 3 + 1] * c[1] + m[k * 3 + 2] * c[2]))))
  }
  return sharp(data, { raw: { width: info.width, height: info.height, channels: 3 } }).png().toBuffer()
}

try {
  await mkdir(out, { recursive: true })
  const page = await browser.newPage()
  page.on('pageerror', (e: Error) => console.error(e.message))
  page.on('console', (m: { type(): string; text(): string }) => m.type() === 'error' && console.error(m.text()))
  const raw = (url: string) => Buffer.from(url.split(',')[1], 'base64')
  for (const low of [false, true]) {
    await page.goto(`http://127.0.0.1:${server.port}/?glow=${at('--glow') ?? ''}`.replace(/\?glow=$/, ''))
    await page.waitForFunction('window.ready')
    await page.evaluate((urls: string[]) => (window as any).load(urls), ['pieces', 'terrain_a', 'terrain_b'].map(f => `/${f}${low ? '.low' : ''}.glb`))
    const tag = low ? 'low-' : ''
    const save = (name: string, data: Buffer) => writeFile(join(out, `${tag}${name}.png`), data)
    const day = raw(await page.evaluate((l: boolean) => (window as any).grid('day', l, 360, 3), low))
    await save('players-360-day', day)
    // The whole at the scale of a laptop and of a phone, the fork, and the chain from near.
    const views = [[1440, 760, 1, 6.4, [0, 0, 0]], [360, 300, 3, 9.8, [0, 0, 0]], [1100, 700, 1, 2.6, [0, 0.03, -0.85], 46], [1200, 560, 1, 4.4, [-0.4, 0.05, 0.75], 52], [700, 700, 1, 1.0, [1.31, 0.27, 0], 55]]
    const names = ['1440', '360', 'fork', 'chain', 'robber']
    for (const time of low ? ['day'] : ['day', 'night']) {
      const pictures: string[] = await page.evaluate(([t, l, v]: unknown[]) => (window as any).roads(t, l, v), [time, low, views])
      for (const [i, picture] of pictures.entries()) await save(`roads-${names[i]}-${time}`, raw(picture))
    }
    if (low) continue
    await save('players-360-day@1x', raw(await page.evaluate((l: boolean) => (window as any).grid('day', l, 360, 1), low)))
    await save('players-360-night', raw(await page.evaluate((l: boolean) => (window as any).grid('night', l, 360, 3), low)))
    for (const [kind, m] of Object.entries(BLIND)) await save(`players-360-${kind}`, await blind(day, m))
    const portraits: string[] = []
    for (const [name, player] of [['road', 'orange'], ['settlement', 'blue'], ['city', 'red'], ['robber', 'blue']])
      portraits.push(...(await page.evaluate(([n, p]: string[]) => (window as any).portrait(n, p, 480), [name, player])))
    const tiles = portraits.map((p, i) => ({ input: raw(p), left: (i >> 1) * 480, top: (i % 2) * 480 }))
    await save('portraits', await sharp({ create: { width: 1920, height: 960, channels: 3, background: '#000' } }).composite(tiles).png().toBuffer())
  }
} finally {
  await browser.close()
  server.stop(true)
}
console.log(`proof: ${out}`)
