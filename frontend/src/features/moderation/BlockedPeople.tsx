import { LoadError } from '@/components/LoadError'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import { useBlocks, useUnblock } from '@/hooks/useModeration'
import { t } from '@/i18n/es'
import type { Block } from '@/types/moderation'

const text = t.moderation.list

/** In the profile of an account: whom they blocked, and the way back. */
export function BlockedPeople() {
  const { data: blocks, error, refetch } = useBlocks()
  return (
    <section>
      <h2 className="text-2xl">{text.title}</h2>
      {blocks ? (
        blocks.length === 0 ? (
          <p className="mt-1 text-muted-foreground">{text.empty}</p>
        ) : (
          <>
            <p className="mt-1 text-muted-foreground">{text.text}</p>
            <ul>
              {blocks.map(({ player }) => (
                <BlockedPerson key={player.id} player={player} />
              ))}
            </ul>
          </>
        )
      ) : error ? (
        <LoadError title={text.loadFailed} error={error} onRetry={() => void refetch()} />
      ) : (
        <div aria-busy className="mt-3">
          <p className="sr-only">{text.loading}</p>
          <Skeleton className="h-touch" />
        </div>
      )}
    </section>
  )
}

function BlockedPerson({ player }: Pick<Block, 'player'>) {
  const unblock = useUnblock({ id: player.id, name: player.display_name })
  return (
    <li className="flex flex-wrap items-center gap-3 pt-3">
      <PlayerAvatar name={player.display_name} avatar={player.avatar} className="size-10" />
      <p className="min-w-0 flex-1 basis-32 font-bold wrap-anywhere">{player.display_name}</p>
      <Button
        variant="secondary"
        size="sm"
        aria-label={t.moderation.unblock.name(player.display_name)}
        loading={unblock.isPending}
        onClick={() => unblock.mutate()}
      >
        {t.moderation.unblock.action}
      </Button>
    </li>
  )
}
