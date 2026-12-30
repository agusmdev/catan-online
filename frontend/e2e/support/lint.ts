/** Runs the lint rules of this app (oxlint.config.ts) on pieces of code, for the specs that test the rules. */
import { spawnSync } from 'node:child_process'
import { cpSync, mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const frontend = fileURLToPath(new URL('../..', import.meta.url))

export type Sample = { code: string; file: string }
export type Report = { code: string; message: string; severity: 'error' | 'warning' }
type Diagnostic = Report & { filename: string }

/** What lint reports in each sample. One run for all of them: a start takes longer than the samples. */
export function lint(samples: Sample[]): Report[][] {
  const folder = mkdtempSync(join(tmpdir(), 'comarca-lint-'))
  try {
    cpSync(join(frontend, 'oxlint.config.ts'), join(folder, 'oxlint.config.ts'))
    cpSync(join(frontend, 'lint'), join(folder, 'lint'), { recursive: true })
    symlinkSync(join(frontend, 'node_modules'), join(folder, 'node_modules'))
    const files = samples.map(({ code, file }, index) => {
      const path = file.replace(/(\.\w+)$/, `-${index}$1`)
      mkdirSync(join(folder, dirname(path)), { recursive: true })
      writeFileSync(join(folder, path), code)
      return path
    })
    const { stdout, stderr } = spawnSync('node_modules/.bin/oxlint', ['--format=json', ...files], {
      cwd: folder,
      encoding: 'utf8',
      maxBuffer: 1 << 26,
    })
    if (!stdout.startsWith('{')) throw new Error(`oxlint did not run:\n${stdout}${stderr}`)
    const result = JSON.parse(stdout) as { diagnostics: Diagnostic[]; number_of_files: number }
    if (result.number_of_files !== files.length) {
      throw new Error(`oxlint read ${result.number_of_files} of ${files.length} samples`)
    }
    // Every rule has a code: a report without one says that the sample is no TypeScript.
    const broken = result.diagnostics.find(({ code }) => !code)
    if (broken) throw new Error(`${broken.message} in ${broken.filename}`)
    return files.map(path => result.diagnostics.filter(({ filename }) => filename === path))
  } finally {
    rmSync(folder, { recursive: true, force: true })
  }
}
