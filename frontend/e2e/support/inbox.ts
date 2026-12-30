import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'
import { expect } from '../fixtures'
import { MAIL_FOLDER } from './stack'

/**
 * Waits for the newest email to this address that has a link to `page`, and returns the link. A new
 * link ends the older ones, so after asking for another one, give the last that you know as `after`.
 */
export async function linkTo(page: string, address: string, after?: string): Promise<string> {
  let link: string | undefined
  await expect(() => {
    const files = readdirSync(MAIL_FOLDER)
      .filter(file => !file.startsWith('.') && file.endsWith(`-${address}.eml`))
      .sort()
    const links = files.map(file => {
      // Quoted-printable: a line that goes on ends in "=", and "=3D" is "=".
      const text = readFileSync(join(MAIL_FOLDER, file), 'utf8')
        .replace(/=\r?\n/g, '')
        .replace(/=3D/g, '=')
      return /https?:\/\/\S+#token=[\w-]+/.exec(text)?.[0]
    })
    link = links.filter(found => found?.includes(`${page}#`)).at(-1)
    expect(link, `an email to ${address} with a link to ${page}`).toBeTruthy()
    expect(link, 'a newer link').not.toBe(after)
  }).toPass({ timeout: 20_000 })
  return link!
}
