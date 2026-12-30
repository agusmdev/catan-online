import { useState } from 'react'
import { EyeIcon } from 'lucide-react'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent } from '@/components/ui/sheet'
import { useAllowSpectators, useRemoveSpectator, useSpectators } from '@/hooks/useSpectators'
import { t } from '@/i18n/es'
import { number } from '@/i18n/format'
import type { Uuid } from '@/lib/socket/messages'
import type { Spectators } from '@/types/spectator'
import { cn } from '@/lib/utils'

const text = t.spectator.watchers
const chip =
  'surface-vellum flex min-h-9 items-center gap-1.5 rounded-md border border-line-strong px-2.5 text-sm font-bold shadow-float [&_svg]:size-4'

/** For the players: how many people watch. Nothing where they are not allowed. The host taps it. */
export function Watchers({ gameId }: { gameId: Uuid }) {
  const { data } = useSpectators(gameId)
  const [isOpen, setOpen] = useState(false)
  if (!data?.allowed) return null
  const label = text.count(data.watching, Math.round(data.delay_ms / 1000))
  const content = (
    <>
      <EyeIcon aria-hidden />
      <span aria-hidden>{number(data.watching)}</span>
    </>
  )
  if (!data.people) {
    return (
      <p className={chip} title={label}>
        {content}
        <span className="sr-only">{label}</span>
      </p>
    )
  }
  return (
    <>
      <button
        type="button"
        aria-label={label}
        title={label}
        className={cn(chip, 'min-h-touch min-w-touch cursor-pointer justify-center')}
        onClick={() => setOpen(true)}
      >
        {content}
      </button>
      <Sheet open={isOpen} onOpenChange={setOpen}>
        <People gameId={gameId} spectators={data} people={data.people} />
      </Sheet>
    </>
  )
}

function People({
  gameId,
  spectators,
  people,
}: {
  gameId: Uuid
  spectators: Spectators
  people: NonNullable<Spectators['people']>
}) {
  const remove = useRemoveSpectator(gameId)
  const allow = useAllowSpectators(gameId)
  return (
    <SheetContent
      title={text.title}
      description={text.text(Math.round(spectators.delay_ms / 1000))}
      footer={
        <ConfirmDialog
          trigger={<Button variant="secondary">{text.stop}</Button>}
          title={text.stopTitle}
          description={text.stopText}
          confirmLabel={text.stopConfirm}
          cancelLabel={text.stopCancel}
          isPending={allow.isPending}
          onConfirm={() => allow.mutate(false)}
        />
      }
    >
      {people.length === 0 && <p className="py-3 text-muted-foreground">{text.nobody}</p>}
      <ul className="divide-y divide-line">
        {people.map(person => (
          <li key={person.id} className="flex flex-wrap items-center gap-3 py-3">
            <PlayerAvatar
              name={person.display_name}
              avatar={person.avatar}
              className="size-[40px]"
            />
            <p className="min-w-0 flex-1 basis-32 break-words">{person.display_name}</p>
            <Button
              variant="outline"
              size="sm"
              aria-label={text.removeName(person.display_name)}
              loading={remove.isPending && remove.variables === person.id}
              onClick={() => remove.mutate(person.id)}
            >
              {text.remove}
            </Button>
          </li>
        ))}
      </ul>
    </SheetContent>
  )
}
