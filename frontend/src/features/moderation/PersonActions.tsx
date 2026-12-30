import { useState } from 'react'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { Button } from '@/components/ui/button'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useBlock, useBlocks, useUnblock, type Person } from '@/hooks/useModeration'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import { ReportDialog } from './ReportDialog'

const text = t.moderation

interface PersonActionsProps {
  person: Person
  /** The game where they met, if the user has a seat in it. */
  gameId?: string
  className?: string
}

/** Block, unblock and report. Nothing for the user themselves, or for who is signed out. */
export function PersonActions({ person, gameId, className }: PersonActionsProps) {
  const { data: user } = useCurrentUser()
  const [isReporting, setIsReporting] = useState(false)
  if (!user || user.id === person.id) return null
  return (
    <div className={cn('space-y-2', className)}>
      <div className="flex flex-wrap gap-2">
        {!user.is_guest && <BlockButton person={person} />}
        <Button variant="secondary" onClick={() => setIsReporting(true)}>
          {text.report.action}
        </Button>
      </div>
      {user.is_guest && <p className="text-sm text-muted-foreground">{text.block.guest}</p>}
      <ReportDialog
        person={person}
        gameId={gameId}
        open={isReporting}
        onOpenChange={setIsReporting}
      />
    </div>
  )
}

function BlockButton({ person }: { person: Person }) {
  const blocks = useBlocks()
  const block = useBlock(person)
  const unblock = useUnblock(person)
  const [isAsking, setIsAsking] = useState(false)

  if (blocks.data?.some(({ player }) => player.id === person.id)) {
    return (
      <>
        <p className="basis-full text-sm text-muted-foreground">{text.blocked}</p>
        <Button variant="secondary" loading={unblock.isPending} onClick={() => unblock.mutate()}>
          {text.unblock.action}
        </Button>
      </>
    )
  }
  return (
    <ConfirmDialog
      trigger={
        // If the list did not come, blocking again does no harm.
        <Button variant="secondary" disabled={blocks.isPending}>
          {text.block.action}
        </Button>
      }
      open={isAsking}
      onOpenChange={setIsAsking}
      title={text.block.title(person.name)}
      description={text.block.text}
      confirmLabel={text.block.action}
      cancelLabel={text.block.cancel}
      isPending={block.isPending}
      onConfirm={() => block.mutate(undefined, { onSettled: () => setIsAsking(false) })}
    />
  )
}
