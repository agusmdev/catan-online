import { useLocation } from '@tanstack/react-router'
import { Card } from '@/components/ui/card'
import type { Person } from '@/hooks/useModeration'
import { t } from '@/i18n/es'
import { PersonDialog } from './PersonDialog'

/** A game that the player just left for good, and the other people in it. */
export interface LeftBehind {
  gameId: string
  people: Person[]
}

declare module '@tanstack/react-router' {
  interface HistoryState {
    /** On the way home from a game that goes on without the player. A reload keeps it. */
    leftBehind?: LeftBehind
  }
}

/**
 * Who left a game sees no more of it, and it is in none of their lists until it ends. Without this
 * they could not report anybody in it before then.
 */
export function JustLeft() {
  const left = useLocation({ select: ({ state }) => state.leftBehind })
  if (!left?.people.length) return null
  return (
    <Card className="p-4 sm:p-6">
      <h2 className="text-2xl">{t.moderation.justLeft.title}</h2>
      <p className="mt-1 text-muted-foreground">{t.moderation.justLeft.text}</p>
      <ul className="mt-2 divide-y divide-line">
        {left.people.map(person => (
          <li key={person.id} className="flex items-center gap-3 py-1">
            <p className="min-w-0 flex-1 font-bold wrap-anywhere">{person.name}</p>
            <PersonDialog person={person} gameId={left.gameId} />
          </li>
        ))}
      </ul>
    </Card>
  )
}
