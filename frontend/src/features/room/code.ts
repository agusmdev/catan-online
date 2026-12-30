import { getConfig } from '@/lib/config'
import { t } from '@/i18n/es'

const CODE_LENGTH = 8

/** The stored form of a code that a person typed, as `normalize_invite_code` in the backend. */
export const normalizeCode = (typed: string) => typed.replace(/[^\p{L}\p{N}]/gu, '').toUpperCase()

const LINK = /\/unirse\/([^\s/?#]+)/i
/** The characters of `invite_code.py` in the backend. No vowels, so no word looks like a code. */
const IN_A_MESSAGE =
  /(?<![\p{L}\p{N}])[CDFGHJKMNPQRTWXY34679]{4}[^\p{L}\p{N}]{0,3}[CDFGHJKMNPQRTWXY34679]{4}(?![\p{L}\p{N}])/iu

/** The code in what somebody typed or pasted: the code, the link, or a message with one of them. */
export function findCode(text: string): string | null {
  const linked = LINK.exec(text)?.[1]
  if (linked && isWholeCode(linked)) return normalizeCode(linked)
  if (isWholeCode(text)) return normalizeCode(text)
  const written = IN_A_MESSAGE.exec(text)?.[0]
  return written ? normalizeCode(written) : null
}

export const isWholeCode = (code: string) => normalizeCode(code).length === CODE_LENGTH

/** Two groups of four: easier to read aloud and to compare. */
export const showCode = (code: string) => `${code.slice(0, 4)} ${code.slice(4)}`

export const invitePath = (code: string) => `/unirse/${code}`

/** What the phone's own share sheet sends. */
export const inviteMessage = (url: string): ShareData => ({
  text: t.room.invite.message(getConfig().appName),
  url,
})
