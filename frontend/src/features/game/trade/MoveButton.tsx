import { Button, type ButtonProps } from '@/components/ui/button'
import type { Move } from '@/lib/engine/contract'
import { usePressGuard } from '../settle'

interface MoveButtonProps<Type extends Move> extends Omit<ButtonProps, 'onClick'> {
  /** What a press sends, or null: then it is disabled, and a sentence nearby says why. */
  move: Type | null
  /** What else a press means and the move does not say: its price, or how many are left. */
  terms?: string | number
  busy: boolean
  onMove: (move: Type) => void
}

function Settling<Type extends Move>({
  move,
  terms = '',
  busy,
  onMove,
  ...props
}: MoveButtonProps<Type>) {
  const guard = usePressGuard(`${terms}`)
  return (
    <Button {...props} {...guard} disabled={!move || busy} onClick={() => move && onMove(move)} />
  )
}

/**
 * A button that belongs to one move. When the terms change it becomes another button, so a finger
 * that was down on the old one presses nothing. The new one waits until it was in sight for half a
 * second: a tap already on its way was meant for the old terms. With other `terms` it is the same
 * button, which keeps the focus, and it waits just as long.
 */
export function MoveButton<Type extends Move>(props: MoveButtonProps<Type>) {
  return <Settling key={JSON.stringify(props.move)} {...props} />
}
