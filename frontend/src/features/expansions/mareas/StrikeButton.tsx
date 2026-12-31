import { GameIcon } from '@/components/GameIcon'
import { Button } from '@/components/ui/button'
import type { Play } from '@/features/game/screen/table'
import { t } from '@/i18n/es'

const text = t.mareas.strike

/** Strikes the lair (R-MAR-74). It is there only while that is possible: once in a turn, beside it. */
export function StrikeButton({ play, className }: { play: Play; className?: string }) {
  const strike = play.moves?.moves.find(
    move =>
      move.type === 'expansion' &&
      move.move.type === 'mareas' &&
      move.move.move.type === 'strike'
  )
  if (!strike) return null
  return (
    <Button
      variant="secondary"
      className={className}
      disabled={play.busy}
      aria-label={text.name}
      onClick={() => play.send(strike)}
    >
      <GameIcon name="flag" className="size-6" />
      {text.action}
    </Button>
  )
}
