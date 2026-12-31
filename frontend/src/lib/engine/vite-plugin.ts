/**
 * Gives the app the rules engine as `virtual:engine.wasm?url`, for real games, and
 * `virtual:engine-local.wasm?url`, for the tutorial: the URL of a file with a hash in its name. The
 * files are built from engine/ by build.sh each time, so they cannot be stale. In `bun run dev` a
 * change in a .blood file builds them again and reloads the page.
 *
 * ENGINE_WASM names the first file when it is already built, with engine-local.wasm beside it (the
 * Docker image and the e2e suite).
 */
import { execFile } from 'node:child_process'
import { existsSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'
import { promisify } from 'node:util'
import { brotliCompressSync, constants, gzipSync } from 'node:zlib'
import type { Plugin } from 'vite'

/** By the id that the app imports: the name of the file, and the package of engine/ it is made of. */
const MODULES = {
  'virtual:engine.wasm?url': { file: 'engine.wasm', from: 'browser' },
  'virtual:engine-local.wasm?url': { file: 'engine-local.wasm', from: 'local' },
}
type Id = keyof typeof MODULES
const isId = (id: string): id is Id => id in MODULES
/** Vite turns JSON into a module. */
const devId = (id: Id) => `\0${MODULES[id].file}-url.json`

export function engineWasm(): Plugin {
  const prebuilt = process.env.ENGINE_WASM
  let root = process.cwd()
  let dev = false
  // Several environments (browser, server) and imports share one build of each.
  const building = new Map<Id, Promise<string>>()

  async function build(id: Id): Promise<string> {
    const { file: name, from } = MODULES[id]
    if (prebuilt) {
      const file = resolve(dirname(prebuilt), name)
      if (!existsSync(file)) throw new Error(`ENGINE_WASM: ${file} does not exist`)
      return file
    }
    const file = join(root, 'node_modules/.engine', name)
    await promisify(execFile)(join(root, 'src/lib/engine/build.sh'), [file, from])
    return file
  }

  return {
    name: 'comarca:engine-wasm',
    enforce: 'pre',

    configResolved(config) {
      root = config.root
      dev = config.command === 'serve'
    },

    async resolveId(id) {
      if (!isId(id)) return
      if (!building.has(id)) building.set(id, build(id))
      const file = await building.get(id)
      return dev ? devId(id) : `${file}?url`
    },

    // In dev Nitro answers 404 to a fetch() of any file inside the root, except below /@fs/.
    async load(id) {
      for (const [one, file] of building) {
        if (id === devId(one)) return JSON.stringify(`/@fs${await file}`)
      }
    },

    configureServer(server) {
      if (prebuilt) return
      const sources = resolve(root, '../engine')
      server.watcher.add(sources)
      let timer: NodeJS.Timeout | undefined
      server.watcher.on('all', (_event, file) => {
        if (building.size === 0 || !file.startsWith(sources) || !file.endsWith('.blood')) return
        clearTimeout(timer)
        timer = setTimeout(() => {
          const again = [...building.keys()].map(async id => {
            const file = await build(id)
            building.set(id, Promise.resolve(file)) // also when the first build had failed
          })
          Promise.all(again).then(
            () => {
              server.ws.send({ type: 'full-reload' })
            },
            // The page keeps the last engine that compiled.
            error => server.config.logger.error(`engine: ${error.stderr || error.message}`)
          )
        }, 100)
      })
    },

    // Nitro serves name.br or name.gz by itself to a browser that accepts it.
    generateBundle(_options, bundle) {
      if (this.environment.name !== 'client') return
      for (const file of Object.values(bundle)) {
        if (file.type !== 'asset' || !file.fileName.endsWith('.wasm')) continue
        const params = { [constants.BROTLI_PARAM_QUALITY]: constants.BROTLI_MAX_QUALITY }
        const packed = {
          br: brotliCompressSync(file.source, { params }),
          gz: gzipSync(file.source, { level: 9 }),
        }
        for (const [ending, source] of Object.entries(packed)) {
          this.emitFile({ type: 'asset', fileName: `${file.fileName}.${ending}`, source })
        }
      }
    },
  }
}
