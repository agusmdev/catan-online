import { Link } from '@tanstack/react-router'
import { EllipsisIcon } from 'lucide-react'
import { Button, buttonVariants } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import type { Person } from '@/hooks/useModeration'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import { PersonActions } from './PersonActions'

/** In a list of people: a small button that opens what one can do about this one. */
export function PersonDialog({ person, gameId }: { person: Person; gameId?: string }) {
  const { data: user } = useCurrentUser()
  if (!user || user.id === person.id) return null
  return (
    <Dialog>
      <DialogTrigger asChild>
        <Button variant="ghost" size="icon" aria-label={t.moderation.options(person.name)}>
          <EllipsisIcon aria-hidden />
        </Button>
      </DialogTrigger>
      <DialogContent aria-describedby={undefined}>
        <DialogHeader>
          <DialogTitle className="wrap-anywhere">{person.name}</DialogTitle>
        </DialogHeader>
        <Link
          to="/jugador/$userId"
          params={{ userId: person.id }}
          className={cn(buttonVariants({ variant: 'link' }), 'justify-self-start px-0')}
        >
          {t.moderation.history}
        </Link>
        <PersonActions person={person} gameId={gameId} />
      </DialogContent>
    </Dialog>
  )
}
