import { Link } from '@tanstack/react-router'
import { ArrowLeftIcon, FlagIcon } from 'lucide-react'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { Button, buttonVariants } from '@/components/ui/button'
import { useLeaveGame } from '@/hooks/useGames'
import type { Person } from '@/hooks/useModeration'
import { t } from '@/i18n/es'

const text = t.matchmaking.leaveGame

/** What the arrow means: `leaves` gives up the seat, `keeps` comes back to it, `free` has none. */
export type Exit = 'leaves' | 'keeps' | 'free'

/** The way home. Where going costs a loss it asks first, and then really leaves the game. */
export function ExitButton({ exit, onLeave }: { exit: Exit; onLeave: () => void }) {
  if (exit === 'leaves') {
    return (
      <Button
        variant="ghost"
        size="icon"
        aria-label={t.game.screen.leave}
        data-leave
        onClick={onLeave}
      >
        <ArrowLeftIcon aria-hidden />
      </Button>
    )
  }
  const label = exit === 'keeps' ? t.game.screen.leaveKeepingSeat : t.game.screen.leave
  return (
    <Link
      to="/home"
      aria-label={label}
      title={label}
      className={buttonVariants({ variant: 'ghost', size: 'icon' })}
    >
      <ArrowLeftIcon aria-hidden />
    </Link>
  )
}

/** Gives up the seat of a private game, whose arrow does not. */
export function LeaveButton({ onLeave, className }: { onLeave: () => void; className?: string }) {
  return (
    <Button variant="ghost" className={className} data-leave onClick={onLeave}>
      <FlagIcon aria-hidden />
      {text.action}
    </Button>
  )
}

interface LeaveQuestionProps {
  gameId: string
  ranked: boolean
  /** The other people with a seat, also those who left. */
  people: Person[]
  /** Nobody else is left but bots. */
  alone: boolean
  open: boolean
  onOpenChange: (open: boolean) => void
}

/** Without leaving, the others would wait for a person who is not coming back. */
export function LeaveQuestion({
  gameId,
  ranked,
  people,
  alone,
  open,
  onOpenChange,
}: LeaveQuestionProps) {
  const leave = useLeaveGame(gameId, people)
  return (
    <ConfirmDialog
      open={open}
      onOpenChange={onOpenChange}
      // Another layout has other buttons, so the one that opened it may be gone.
      onClosed={() => document.querySelector<HTMLElement>('[data-leave]')?.focus()}
      title={text.title}
      description={ranked ? text.text : alone ? text.privateAloneText : text.privateText}
      confirmLabel={text.confirm}
      cancelLabel={text.cancel}
      isPending={leave.isPending}
      onConfirm={() => leave.mutate()}
    />
  )
}
