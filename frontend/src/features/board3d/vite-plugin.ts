/**
 * Tells the app which models exist: `virtual:assets3d` lists every GLB in public/assets3d with the
 * names of its nodes, read from the file itself, and brings the light of the hall (hall_light.json). So a new or changed model needs no change of code.
 * In `bun run dev` a new file reloads the page.
 */
import { createHash } from 'node:crypto'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import type { Plugin } from 'vite'
import type { Hall, ModelFile } from './model-files'

const ID = 'virtual:assets3d'
const RESOLVED = '\0assets3d.json' // Vite turns JSON into a module

const hashOf = (data: Buffer) => createHash('sha256').update(data).digest('hex').slice(0, 8)

/** The JSON of a GLB is its first chunk: 12 bytes of header, then its length and its type. */
function readGlb(path: string, name: string): ModelFile {
  const data = readFileSync(path)
  if (data.toString('latin1', 0, 4) !== 'glTF') throw new Error(`${path} is not a GLB file`)
  const json = JSON.parse(data.toString('utf8', 20, 20 + data.readUInt32LE(12))) as {
    nodes?: { name?: string }[]
    extensionsUsed?: string[]
  }
  return {
    url: `/assets3d/${name}?v=${hashOf(data)}`,
    bytes: data.length,
    low: name.endsWith('.low.glb'),
    meshopt: json.extensionsUsed?.includes('EXT_meshopt_compression') ?? false,
    nodes: (json.nodes ?? []).flatMap(node => node.name ?? []),
  }
}

/** The light, with the hash of each picture in its name, as for the models. */
function readHall(folder: string): Hall {
  const hall = JSON.parse(readFileSync(join(folder, 'hall_light.json'), 'utf8')) as Hall
  const url = (name: string) => `/assets3d/${name}?v=${hashOf(readFileSync(join(folder, name)))}`
  for (const time of [hall.day, hall.night]) {
    time.environment.file = url(time.environment.file)
    time.room = url(time.room)
  }
  return { ...hall, waves: url('water_normal.webp') }
}

export function assets3d(): Plugin {
  let folder = ''
  return {
    name: 'comarca:assets3d',
    configResolved(config) {
      folder = join(config.publicDir || join(config.root, 'public'), 'assets3d')
    },
    resolveId: id => (id === ID ? RESOLVED : undefined),
    load(id) {
      if (id !== RESOLVED) return
      const names = existsSync(folder) ? readdirSync(folder) : []
      const files = names
        .filter(name => name.endsWith('.glb'))
        .sort()
        .map(name => readGlb(join(folder, name), name))
      return JSON.stringify({ files, hall: readHall(folder) })
    },
    configureServer(server) {
      server.watcher.add(folder)
      server.watcher.on('all', (_event, file) => {
        if (!file.startsWith(folder) || !/\.(glb|json|hdr|webp)$/.test(file)) return
        for (const { moduleGraph } of Object.values(server.environments)) {
          const known = moduleGraph.getModuleById(RESOLVED)
          if (known) moduleGraph.invalidateModule(known)
        }
        server.ws.send({ type: 'full-reload' })
      })
    },
  }
}
