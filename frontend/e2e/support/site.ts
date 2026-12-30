import { spawn, type ChildProcess } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { once } from 'node:events'
import { mkdirSync, readdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs'
import { createServer, type AddressInfo, type Socket } from 'node:net'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { NO_GOOGLE, backendEnv, freePorts } from './stack'

const SCRIPT = fileURLToPath(new URL('stack.sh', import.meta.url))

/**
 * One more backend and frontend of this checkout, on the database of the run, without Google. The
 * frontend has the address of its backend built in, so another backend needs another frontend.
 * Returns its address and how to stop it.
 */
export async function startSiteWithoutGoogle() {
  const [backendPort, frontendPort] = freePorts(2)
  const backendUrl = `http://127.0.0.1:${backendPort}`
  const url = `http://127.0.0.1:${frontendPort}`
  const env = {
    ...process.env,
    ...backendEnv(url, NO_GOOGLE),
    E2E_RUNNER_PID: process.env.E2E_SITE_RUNNER_PID,
    E2E_BUILD_DIR: process.env.E2E_SITE_DIR,
    E2E_BACKEND_PORT: String(backendPort),
    E2E_FRONTEND_PORT: String(frontendPort),
    VITE_API_BASE_URL: backendUrl,
  }
  return startPieces(['build', 'backend', 'frontend'], env, url, `${backendUrl}/health`)
}

/** The pages of the run once more, as a server online shows them. */
export async function startPagesOnline() {
  const [port] = freePorts(1)
  const env = {
    ...process.env,
    ENVIRONMENT: 'production',
    E2E_RUNNER_PID: process.env.E2E_SITE_RUNNER_PID,
    E2E_BUILD_DIR: dirname(process.env.E2E_SITE_DIR!),
    E2E_FRONTEND_PORT: String(port),
  }
  return startPieces(['frontend'], env, `http://127.0.0.1:${port}`)
}

/**
 * The pages of the run once more, with a backend that takes every connection and never says a word:
 * the only place outside their own server where the pages may ask for something.
 */
export async function startSiteWithSilentBackend() {
  const connections: Socket[] = []
  const silent = createServer(socket => connections.push(socket.on('error', () => {})))
  silent.listen(0, '127.0.0.1')
  await once(silent, 'listening')
  const silence = () => {
    connections.forEach(socket => socket.destroy())
    silent.close()
  }
  const backendUrl = `http://127.0.0.1:${(silent.address() as AddressInfo).port}`
  const [port] = freePorts(1)
  const env = {
    ...process.env,
    E2E_RUNNER_PID: process.env.E2E_SITE_RUNNER_PID,
    E2E_BUILD_DIR: `${process.env.E2E_SITE_DIR}-silent`,
    E2E_FRONTEND_PORT: String(port),
    VITE_API_BASE_URL: backendUrl,
  }
  try {
    const site = await startPieces(['build', 'frontend'], env, `http://127.0.0.1:${port}`)
    const stop = async () => {
      silence()
      await site.stop()
    }
    return { url: site.url, backendUrl, stop }
  } catch (error) {
    silence()
    throw error
  }
}

/**
 * One more site, on the database of the run, whose files can really be lost, and whose server can
 * stop and be updated. Nothing stands between it and the browser.
 */
export async function startSiteToBreak() {
  const [backendPort, frontendPort] = freePorts(2)
  const backendUrl = `http://127.0.0.1:${backendPort}`
  const url = `http://127.0.0.1:${frontendPort}`
  const dir = `${process.env.E2E_SITE_DIR}-${randomUUID().slice(0, 8)}`
  const env = {
    ...process.env,
    ...backendEnv(url, NO_GOOGLE),
    E2E_RUNNER_PID: process.env.E2E_SITE_RUNNER_PID,
    E2E_BUILD_DIR: dir,
    E2E_BACKEND_PORT: String(backendPort),
    E2E_FRONTEND_PORT: String(frontendPort),
    VITE_API_BASE_URL: backendUrl,
  }
  const base = await startPieces(['build', 'backend'], env, `${backendUrl}/health`)
  const startPages = () => startPieces(['frontend'], env, url)
  let pages = await startPages().catch(async (error: unknown) => {
    await base.stop()
    throw error
  })
  const assets = join(dir, 'output/public/assets')
  const away = join(dir, 'lost')
  mkdirSync(away, { recursive: true })

  return {
    url,
    backendUrl,
    /** Takes the scripts with these names off the disk of the server. */
    lose(names: RegExp) {
      const files = readdirSync(assets).filter(file => file.endsWith('.js') && names.test(file))
      if (files.length === 0) throw new Error(`no script is called ${names}`)
      for (const file of files) renameSync(join(assets, file), join(away, file))
    },
    giveBack() {
      for (const file of readdirSync(away)) renameSync(join(away, file), join(assets, file))
    },
    stopPages: () => pages.stop(),
    async startPages() {
      pages = await startPages()
    },
    /** A new version: every script has another name, and the old ones are gone. */
    async update() {
      await pages.stop()
      giveNewNames(join(dir, 'output'))
      pages = await startPages()
    },
    async stop() {
      await pages.stop()
      await base.stop()
    },
  }
}

/** Renames every script of a build as another version of its source would, wherever it is named. */
function giveNewNames(output: string) {
  const assets = join(output, 'public/assets')
  const newName = (file: string) => file.replace(/-(.)(.{7})\.js$/, '-$2$1.js')
  const names = new Map(
    readdirSync(assets)
      .filter(file => newName(file) !== file)
      .map(file => [file, newName(file)])
  )
  const known = /[\w.$-]+-[\w-]{8}\.js/g
  const files = readdirSync(output, { recursive: true, encoding: 'utf8' })
  for (const file of files.filter(name => /\.m?js$/.test(name) && !name.includes('node_modules'))) {
    const path = join(output, file)
    const text = readFileSync(path, 'utf8')
    const renamed = text.replace(known, name => names.get(name) ?? name)
    if (renamed !== text) writeFileSync(path, renamed)
  }
  for (const [from, to] of names) renameSync(join(assets, from), join(assets, to))
}

/** Starts pieces of stack.sh, and gives how to stop them once these addresses answer. */
export async function startPieces(
  names: string[],
  env: NodeJS.ProcessEnv,
  url: string,
  ...others: string[]
) {
  const pieces: ChildProcess[] = names.map(piece =>
    // In a process group of its own, so that `stop` reaches the server inside the script too.
    spawn('bash', [SCRIPT, piece], { env, stdio: ['ignore', 'ignore', 'inherit'], detached: true })
  )
  const frontend = pieces.at(-1)
  const stop = async () => {
    const running = pieces.filter(piece => piece.exitCode === null && piece.signalCode === null)
    const ended = running.map(piece => once(piece, 'exit'))
    for (const piece of running) {
      // The frontend's server has nothing to save, and bun can stay after it closed the server.
      process.kill(-piece.pid!, piece === frontend ? 'SIGKILL' : 'SIGTERM')
    }
    await Promise.all(ended)
  }
  try {
    await Promise.all([url, ...others].map(waitFor))
  } catch (error) {
    await stop()
    throw error
  }
  return { url, stop }
}

export async function waitFor(url: string): Promise<void> {
  const deadline = Date.now() + 60_000
  while (Date.now() < deadline) {
    const response = await fetch(url).catch(() => null)
    if (response?.ok) return
    await new Promise(resolve => setTimeout(resolve, 200))
  }
  throw new Error(`${url} did not start`)
}
