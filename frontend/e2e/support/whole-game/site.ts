/**
 * The site of the whole games: the production build, and the server as the Dockerfile runs it, two
 * processes behind the supervisor. It has a database of its own in the Postgres of the run, so when
 * its servers end, no other server is alive for its games (WS-CLOCK-4).
 */
import { execFile, spawn, type ChildProcess } from 'node:child_process'
import { randomUUID } from 'node:crypto'
import { once } from 'node:events'
import { createWriteStream, type WriteStream } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { promisify } from 'node:util'
import { sql } from '../game-state'
import { startPieces, waitFor } from '../site'
import { DB_URL, NO_GOOGLE, backendEnv, freePorts } from '../stack'

const run = promisify(execFile)
export const BACKEND = fileURLToPath(new URL('../../../../backend', import.meta.url))
const PYTHON = `${BACKEND}/.venv/bin/python`

/**
 * - `replace`: SIGHUP, as the runbook restarts it. The new servers start before the old ones end.
 * - `stop`: SIGTERM, and a start after some seconds without any server, as for an update.
 * - `kill`: all its processes end at once, as when the machine loses power, and then a start.
 */
export type Restart = 'replace' | 'stop' | 'kill'

export class Site {
  /** Taken down on purpose: a page that finds nobody is right to say so. */
  isDown = false
  private servers!: ChildProcess
  private log: WriteStream | null = null

  private constructor(
    readonly url: string,
    readonly backendUrl: string,
    readonly dbUrl: string,
    private readonly env: NodeJS.ProcessEnv,
    private readonly stopPages: () => Promise<void>
  ) {}

  /** `logFile` gets what the servers write. */
  static async open(logFile?: string): Promise<Site> {
    const name = `whole_${randomUUID().replaceAll('-', '')}`
    sql(`CREATE DATABASE ${name}`)
    const dbUrl = DB_URL.replace(/\/app$/, `/${name}`)
    const [backendPort, frontendPort] = freePorts(2)
    const backendUrl = `http://127.0.0.1:${backendPort}`
    const url = `http://127.0.0.1:${frontendPort}`
    const env = {
      ...process.env,
      ...backendEnv(url, NO_GOOGLE),
      DB_URL: dbUrl,
      // As in production, where a page may be away for this long.
      EMPTY_GAME_SECONDS: '600',
      SERVER_PROCESSES: '2',
      // The settings of the Dockerfile.
      UVICORN_WS_PING_INTERVAL: '10',
      UVICORN_WS_PING_TIMEOUT: '10',
      UVICORN_WS_MAX_SIZE: '65536',
      UVICORN_LOG_LEVEL: 'warning',
      E2E_RUNNER_PID: process.env.E2E_SITE_RUNNER_PID,
      E2E_BUILD_DIR: `${process.env.E2E_SITE_DIR}-${name.slice(-8)}`,
      E2E_BACKEND_PORT: String(backendPort),
      E2E_FRONTEND_PORT: String(frontendPort),
      VITE_API_BASE_URL: backendUrl,
    }
    const pages = startPieces(['build', 'frontend'], env, url)
    try {
      await run(PYTHON, ['-m', 'alembic', 'upgrade', 'head'], { cwd: BACKEND, env })
      const { stop } = await pages
      const site = new Site(url, backendUrl, dbUrl, env, stop)
      if (logFile) site.log = createWriteStream(logFile, { flags: 'a' })
      await site.start()
      return site
    } catch (error) {
      await pages.then(({ stop }) => stop()).catch(() => {})
      throw error
    }
  }

  private async start() {
    const port = this.env.E2E_BACKEND_PORT!
    const servers = spawn(PYTHON, ['-m', 'app.modules.play.supervisor', '--port', port], {
      cwd: BACKEND,
      env: this.env,
      stdio: ['ignore', 'pipe', 'pipe'],
      // A process group of its own: `kill` ends the supervisor and both servers together.
      detached: true,
    })
    this.servers = servers
    for (const output of [servers.stdout, servers.stderr])
      output.on('data', (data: Buffer) => this.log?.write(data))
    // Nothing may stay when the runner was killed hard.
    spawn(
      'bash',
      [
        '-c',
        'while kill -0 "$1" 2>/dev/null && kill -0 "$2" 2>/dev/null; do sleep 1; done; kill -KILL -- "-$2" 2>/dev/null',
        'watch',
        process.env.E2E_SITE_RUNNER_PID!,
        String(servers.pid),
      ],
      { stdio: 'ignore', detached: true }
    ).unref()
    await waitFor(`${this.backendUrl}/health`)
    this.isDown = false
  }

  /**
   * Restarts the servers. Between their end and the new start pass `away` ms, except in `replace`.
   * Gives when the servers last stored that they were alive, before all of them ended: the first and
   * the last of these times. No time counts after the last one, and for a person none after that of
   * their own server (WS-CLOCK-4). Null when there was always a server.
   */
  async restart(how: Restart, away = 3000): Promise<[number, number] | null> {
    const { servers } = this
    this.isDown = true
    if (how === 'replace') {
      const before = await this.processes()
      servers.kill('SIGHUP')
      const end = Date.now() + 90_000
      for (;;) {
        const now = await this.processes()
        if (now.length === 2 && now.every(pid => !before.includes(pid))) break
        if (Date.now() > end) throw new Error('the servers were not replaced')
        await new Promise(done => setTimeout(done, 200))
      }
      this.isDown = false
      return null
    }
    const ended = once(servers, 'exit')
    if (how === 'stop') servers.kill('SIGTERM')
    else process.kill(-servers.pid!, 'SIGKILL')
    await ended
    // Only of servers with somebody at the table: one that ended long ago may still have its row.
    const signs = `SELECT min(ms) || ' ' || max(ms) FROM (SELECT round(extract(epoch FROM last_alive_at) * 1000) AS ms
      FROM server_processes WHERE id IN (SELECT process_id FROM game_seats)
      OR last_alive_at > (SELECT max(last_alive_at) - interval '6 s' FROM server_processes)) AS signs`
    const [first, last] = sql(signs, new URL(this.dbUrl).pathname.slice(1))
      .trim()
      .split(' ')
      .map(Number)
    await new Promise(done => setTimeout(done, away))
    await this.start()
    return [first, last]
  }

  private async processes(): Promise<number[]> {
    const { stdout } = await run('ps', ['-o', 'pid=', '--ppid', String(this.servers.pid)])
    return stdout.trim().split(/\s+/).map(Number)
  }

  async close() {
    const { servers } = this
    if (servers.exitCode === null && servers.signalCode === null) {
      const ended = once(servers, 'exit')
      servers.kill('SIGTERM')
      await ended
    }
    this.log?.end()
    await this.stopPages()
  }
}
