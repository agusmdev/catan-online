import { toast } from 'sonner'
import { t } from '@/i18n/es'
import type { Failure } from '@/lib/socket/machine'

const text = t.game.screen.failed
const reasons = new Map<string, string>(Object.entries(text.why))

/** Tells the player that something they asked for did not happen, and why. */
export function toastFailure({ move, why }: Failure) {
  const code = why.type === 'rules' ? why.error.code : why.type === 'server' ? why.reason : why.type
  toast.error(move ? text.move : text.resume, { description: reasons.get(code) ?? text.unknown })
}
