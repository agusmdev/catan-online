/**
 * Gives the app the rules engine as `virtual:engine.wasm?url`: the URL of a file with a hash in its
 * name. The file is built from engine/ by build.sh each time, so it cannot be stale. In
 * `bun run dev` a change in a .blood file builds it again and reloads the page.
 *
 * ENGINE_WASM names a file that is already built (the Docker image and the e2e suite).
 */
import { execFile } from 'node:child_process'
import { existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { promisify } from 'node:util'
import { brotliCompressSync, constants, gzipSync } from 'node:zlib'
import type { Plugin } from 'vite'

const ID = 'virtual:engine.wasm?url'
const DEV_ID = '\0engine-wasm-url.json' // Vite turns JSON into a module

export function engineWasm(): Plugin {
  const prebuilt = process.env.ENGINE_WASM
  let root = process.cwd()
  let dev = false
  let building: Promise<string> | undefined

  async function build(): Promise<string> {
    if (prebuilt) {
      if (!existsSync(prebuilt)) throw new Error(`ENGINE_WASM: ${prebuilt} does not exist`)
      return resolve(prebuilt)
    }
    const file = join(root, 'node_modules/.engine/engine.wasm')
    await promisify(execFile)(join(root, 'src/lib/engine/build.sh'), [file])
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
      if (id !== ID) return
      // Several environments (browser, server) and imports share one build.
      const file = await (building ??= build())
      return dev ? DEV_ID : `${file}?url`
    },

    // In dev Nitro answers 404 to a fetch() of any file inside the root, except below /@fs/.
    async load(id) {
      if (id === DEV_ID) return JSON.stringify(`/@fs${await building}`)
    },

    configureServer(server) {
      if (prebuilt) return
      const sources = resolve(root, '../engine')
      server.watcher.add(sources)
      let timer: NodeJS.Timeout | undefined
      server.watcher.on('all', (_event, file) => {
        if (!building || !file.startsWith(sources) || !file.endsWith('.blood')) return
        clearTimeout(timer)
        timer = setTimeout(() => {
          build().then(
            file => {
              building = Promise.resolve(file) // also when the first build had failed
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
