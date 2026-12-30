import { useAuthSubmit } from '@/hooks/useAuthSubmit'
import { t } from '@/i18n/es'
import { API } from '@/lib/api-endpoints'
import type { Avatar } from '@/types/user'

/** What is missing, the server chooses. */
type GuestPayload = { display_name?: string; avatar?: Avatar }

/** Creates a guest, signs it in and goes on. */
export function useGuestStart(redirectTo?: string) {
  const { submit, isLoading } = useAuthSubmit<GuestPayload>(
    API.AUTH.GUEST,
    { errorMessage: t.home.landing.guestFailed },
    redirectTo
  )
  return { start: submit, isLoading }
}
