/**
 * Writes `/licenses.txt`: the copyright notice of everything by others that a browser gets. Bundling
 * drops the comments that hold them, and most licences ask that the notice stays with the copies.
 * The packages come from the finished bundle, so the list cannot be stale. A package without a
 * licence text stops the build, unless its package.json says MIT and names the author.
 */
import { readdirSync, readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import type { Plugin } from 'vite'

/** Styles are not modules of the bundle: src/styles/app.css imports these. */
const STYLES = ['tailwindcss', 'tw-animate-css']
/** Code that was copied into this project, or that the engine is built with. */
const COPIED = {
  'shadcn/ui': 'src/components/ui/LICENSE',
  Blood: 'src/lib/licenses/blood.txt',
}
const RULE = '\n\n' + '-'.repeat(80) + '\n\n'

interface Manifest {
  name?: string
  version?: string
  license?: string
  author?: string | { name?: string }
  repository?: { url?: string }
}

/** The folder of the package that a module belongs to, if it is not our own code. `.engine` in there is ours. */
const packageOf = (id: string) =>
  /^.*\/node_modules\/(@[^/]+\/)?[^/.][^/]*/.exec(id.replace(/^\0+/, ''))?.[0]

const manifestOf = (folder: string) =>
  JSON.parse(readFileSync(join(folder, 'package.json'), 'utf8')) as Manifest

const textsIn = (folder: string) =>
  readdirSync(folder)
    .filter(file => /^(licen[cs]e|copying|notice)/i.test(file))
    .sort()
    .map(file => readFileSync(join(folder, file), 'utf8').trim())

/** Some packages of Radix come without the licence, which others of the same repository have. */
function textsOfSibling(folder: string): string[] {
  const repository = manifestOf(folder).repository?.url
  const scope = dirname(folder)
  for (const name of repository ? readdirSync(scope).sort() : []) {
    const sibling = join(scope, name)
    if (manifestOf(sibling).repository?.url !== repository) continue
    const texts = textsIn(sibling)
    if (texts.length) return texts
  }
  return []
}

function noticeOf(folder: string): string {
  const { name, version, license, author } = manifestOf(folder)
  const texts = textsIn(folder)
  if (!texts.length && name?.startsWith('@')) texts.push(...textsOfSibling(folder))
  if (!texts.length) {
    const by = typeof author === 'string' ? author : author?.name
    if (license !== 'MIT' || !by) throw new Error(`licenses: ${name} has no licence text`)
    texts.push(own('mit').replace('AUTHOR', by))
  }
  return [`${name} ${version} (${license})`, ...texts].join('\n\n')
}

let root = process.cwd()
const own = (name: string) =>
  readFileSync(join(root, `src/lib/licenses/${name}.txt`), 'utf8').trim()

export function licenses(): Plugin {
  return {
    name: 'comarca:licenses',
    apply: 'build',
    configResolved(config) {
      root = config.root
    },
    generateBundle(_options, bundle) {
      if (this.environment.name !== 'client') return
      const folders = new Set(STYLES.map(name => join(root, 'node_modules', name)))
      for (const file of Object.values(bundle)) {
        for (const id of file.type === 'chunk' ? file.moduleIds : []) {
          const folder = packageOf(id)
          if (folder) folders.add(folder)
        }
      }
      const notices = [
        ...Object.entries(COPIED).map(
          ([name, file]) => `${name}\n\n${readFileSync(join(root, file), 'utf8').trim()}`
        ),
        ...[...folders].map(noticeOf),
      ]
      const source = [
        own('intro'),
        ...new Set(notices.sort((a: string, b: string) => a.localeCompare(b, 'en'))),
      ].join(RULE)
      this.emitFile({ type: 'asset', fileName: 'licenses.txt', source: `\uFEFF${source}\n` })
    },
  }
}
