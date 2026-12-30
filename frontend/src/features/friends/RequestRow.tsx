import { Button } from '@/components/ui/button'
import { useAnswerRequest } from '@/hooks/useFriends'
import { t } from '@/i18n/es'
import type { Profile } from '@/types/friends'
import { PersonRow } from './PersonRow'

const text = t.friends.requests

/** Somebody who wants to be a friend. */
export function RequestRow({ person, title }: { person: Profile; title?: string }) {
  const { mutate, isPending, variables } = useAnswerRequest()
  const name = person.display_name
  return (
    <PersonRow person={person} title={title}>
      <Button
        variant="secondary"
        aria-label={text.acceptName(name)}
        loading={isPending && variables.answer === 'accept'}
        onClick={() => mutate({ person, answer: 'accept' })}
      >
        {text.accept}
      </Button>
      <Button
        variant="ghost"
        aria-label={text.declineName(name)}
        loading={isPending && variables.answer === 'decline'}
        onClick={() => mutate({ person, answer: 'decline' })}
      >
        {text.decline}
      </Button>
    </PersonRow>
  )
}

/** Somebody who has not answered the player's request. */
export function SentRequestRow({ person }: { person: Profile }) {
  const { mutate, isPending } = useAnswerRequest()
  return (
    <PersonRow person={person}>
      <Button
        variant="ghost"
        aria-label={text.withdrawName(person.display_name)}
        loading={isPending}
        onClick={() => mutate({ person, answer: 'withdraw' })}
      >
        {text.withdraw}
      </Button>
    </PersonRow>
  )
}
