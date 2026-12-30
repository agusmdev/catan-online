import { useNavigate } from '@tanstack/react-router'
import { Button } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { useCreateRoom } from '@/hooks/useRooms'
import { t } from '@/i18n/es'
import { OpenGameLink } from '../game/OpenGameLink'
import { CodeForm } from './CodeForm'

const text = t.room.start

/** The main actions of the home page: make a room, or type the code of another. */
export function StartRoom({ primary }: { primary: boolean }) {
  const navigate = useNavigate()
  const create = useCreateRoom()
  const { run: open, isRunning } = useOneAtATime(async () => {
    const { room_id } = await create.mutateAsync()
    await navigate({ to: '/sala/$roomId', params: { roomId: room_id } })
  })

  return (
    <Card className="grid divide-line max-md:divide-y md:grid-cols-2 md:divide-x">
      <section className="p-4 sm:p-6">
        <h2 className="text-2xl">{text.create.title}</h2>
        <p className="mt-1 text-muted-foreground">{text.create.text}</p>
        <Button
          size="lg"
          variant={primary ? 'default' : 'secondary'}
          className="mt-4 w-full"
          loading={isRunning}
          onClick={() => void open()}
        >
          {text.create.action}
        </Button>
        {create.isPlaying && (
          <div role="alert" className="mt-4 space-y-3">
            <p>{t.errors.byCode.already_playing}</p>
            <OpenGameLink />
          </div>
        )}
      </section>
      <section className="p-4 sm:p-6">
        <h2 className="text-2xl">{text.join.title}</h2>
        <CodeForm />
      </section>
    </Card>
  )
}
