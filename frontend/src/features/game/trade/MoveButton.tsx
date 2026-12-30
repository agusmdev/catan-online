import { Button, type ButtonProps } from '@/components/ui/button'
import type { Move } from '@/lib/engine/contract'
import { usePressGuard } from '../settle'

interface MoveButtonProps<Type extends Move> extends Omit<ButtonProps, 'onClick'> {
  /** What a press sends, or null: then it is disabled, and a sentence nearby says why. */
  move: Type | null
  busy: boolean
  onMove: (move: Type) => void
}

function Settling<Type extends Move>({ move, busy, onMove, ...props }: MoveButtonProps<Type>) {
  const guard = usePressGuard('')
  return (
    <Button {...props} {...guard} disabled={!move || busy} onClick={() => move && onMove(move)} />
  )
}

/**
 * A button that belongs to one move. When the terms change it becomes another button, so a finger
 * that was down on the old one presses nothing. The new one waits until it was in sight for half a
 * second: a tap already on its way was meant for the old terms.
 */
export function MoveButton<Type extends Move>(props: MoveButtonProps<Type>) {
  return <Settling key={JSON.stringify(props.move)} {...props} />
}
