/**
 * Runs one of N parts of the suite with about the same amount of work: Playwright's own `--shard` counts
 * tests, and puts the slow ones, which are neighbours, together.
 *
 *   bun e2e/support/shards.ts 3/32 [specs] [playwright arguments]   runs the third of 32 parts
 *   bun e2e/support/shards.ts check 32                      every test is in exactly one part
 *   … | bun e2e/support/shards.ts learn                     stores the times in the output of a run
 *
 * The times are in durations.json. A test without one counts as an average test, so a new test always
 * runs, and an old time only makes the parts less even.
 */
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

const TIMES = join(import.meta.dirname, 'durations.json')
/** The browser, the page and the account that every test begins with, in seconds. */
const SMALLEST = 1

const readTimes = () => JSON.parse(readFileSync(TIMES, 'utf8')) as Record<string, number>

/** A test without its line and column, which change with every edit above it. */
const nameOf = (line: string) =>
  line
    .replace(/^.*?\[chromium\] › (e2e\/)?/, '')
    .replace(/\.spec\.ts:\d+:\d+/, '.spec.ts')
    .trim()

/** All tests, or those of some specs, as `playwright test --list` writes them, which `--test-list` reads again. */
function listTests(specs: string[] = []): string[] {
  const { stdout, stderr, status } = spawnSync('playwright', ['test', '--list', ...specs], {
    encoding: 'utf8',
    maxBuffer: 1 << 26,
  })
  const tests = stdout.split('\n').filter(line => line.includes('[chromium] › '))
  const total = Number(/^Total: (\d+) tests?/m.exec(stdout)?.[1])
  if (status !== 0 || tests.length !== total) {
    throw new Error(`playwright --list gave ${tests.length} of ${total} tests:\n${stdout}${stderr}`)
  }
  return tests.map(line => line.trim())
}

/** The longest first, each to the part with the least work. The same list always gives the same parts. */
function divide(tests: string[], parts: number): { tests: string[]; seconds: number }[] {
  const times = readTimes()
  const known = Object.values(times)
  const average = known.reduce((sum, time) => sum + time, 0) / Math.max(known.length, 1)
  const secondsOf = (test: string) => Math.max(times[nameOf(test)] ?? average, SMALLEST)
  const shards = Array.from({ length: parts }, () => ({ tests: [] as string[], seconds: 0 }))
  const longestFirst = [...tests].sort(
    (a, b) => secondsOf(b) - secondsOf(a) || (nameOf(a) < nameOf(b) ? -1 : 1)
  )
  for (const test of longestFirst) {
    const least = shards.reduce((least, shard) => (shard.seconds < least.seconds ? shard : least))
    least.tests.push(test)
    least.seconds += secondsOf(test)
  }
  return shards
}

function run(shard: string, given: string[]): number {
  const specs = given.filter(arg => arg.endsWith('.spec.ts'))
  const [part = 0, parts = 0] = shard.split('/').map(Number)
  if (!(part >= 1 && part <= parts)) throw new Error(`Not a part: ${shard}`)
  const mine = divide(listTests(specs), parts)[part - 1]
  if (!mine || mine.tests.length === 0) throw new Error(`Part ${shard} has no tests`)
  console.log(`Part ${shard}: ${mine.tests.length} tests, ${Math.round(mine.seconds)} s of work`)
  const folder = mkdtempSync(join(tmpdir(), 'comarca-shard-'))
  try {
    const list = join(folder, 'tests.txt')
    writeFileSync(list, mine.tests.join('\n') + '\n')
    const done = spawnSync('playwright', ['test', `--test-list=${list}`, ...given], {
      stdio: 'inherit',
    })
    return done.status ?? 1
  } finally {
    rmSync(folder, { recursive: true, force: true })
  }
}

function check(parts: number): void {
  const tests = listTests()
  const shards = divide(tests, parts)
  const divided = shards.flatMap(shard => shard.tests)
  if (divided.length !== tests.length || new Set(divided).size !== new Set(tests).size) {
    throw new Error('A test is in no part, or in two')
  }
  const work = shards.map(({ seconds }) => Math.round(seconds))
  const times = readTimes()
  const unknown = tests.filter(test => !(nameOf(test) in times)).length
  console.log(
    `${tests.length} tests in ${parts} parts of ${Math.min(...work)} to ${Math.max(...work)} s, ${unknown} without a time`
  )
}

/** The longest time of a test counts, because a part must also end on a slow day. */
function learn(output: string): void {
  const learnt: Record<string, number> = {}
  // eslint-disable-next-line no-control-regex
  for (const line of output.replace(/\u001b\[[0-9;]*m/g, '').split('\n')) {
    const [, test, time, unit] =
      /✓ +\d+ (\[chromium\] › .*) \(([\d.]+)(ms|s|m)\)\s*$/.exec(line) ?? []
    if (!test) continue
    const seconds = Number(time) * { ms: 0.001, s: 1, m: 60 }[unit as 'ms' | 's' | 'm']
    const name = nameOf(test)
    learnt[name] = Math.max(learnt[name] ?? 0, Math.round(seconds * 10) / 10)
  }
  const now = new Set(listTests().map(nameOf))
  const all = Object.entries({ ...readTimes(), ...learnt }).filter(([name]) => now.has(name))
  writeFileSync(TIMES, JSON.stringify(Object.fromEntries(all.sort()), null, 2) + '\n')
  console.log(
    `${Object.keys(learnt).length} times learnt, ${all.length} of ${now.size} tests have one`
  )
}

const [command = '', ...rest] = process.argv.slice(2)
if (command === 'check') check(Number(rest[0]))
else if (command === 'learn') learn(readFileSync(0, 'utf8'))
else process.exit(run(command, rest))
