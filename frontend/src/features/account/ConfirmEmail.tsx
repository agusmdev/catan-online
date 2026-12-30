import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { useSendConfirmation, useSendsEmails } from '@/hooks/useEmails'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { useSignInProviders } from '@/hooks/useSignInProviders'
import { t } from '@/i18n/es'
import { toastApiError } from '@/lib/error-handler'
import { cn } from '@/lib/utils'
import type { User } from '@/types/user'

const texts = t.account.confirmEmail

/** A reminder for an account whose address nobody confirmed. Nothing on a server without emails. */
export function ConfirmEmail({
  user,
  level: Title,
  className,
}: {
  user: User
  level: 'h2' | 'h3'
  className?: string
}) {
  const sendsEmails = useSendsEmails()
  const withGoogle = useSignInProviders().providers.includes('google')
  const send = useSendConfirmation()
  const { run, isRunning } = useOneAtATime(async () => {
    try {
      await send.mutateAsync()
      toast.success(texts.sent, { description: texts.spam })
    } catch (error) {
      toastApiError(error, texts.failed)
    }
  })
  if (!sendsEmails || user.email === null || user.is_email_verified) return null

  return (
    <section className={className}>
      <Title className={cn('font-display', Title === 'h2' ? 'text-2xl' : 'text-xl')}>
        {texts.title}
      </Title>
      <p className="mt-1 break-words text-muted-foreground">
        {texts.text(user.email)} {withGoogle ? texts.whyGoogle : texts.why}
      </p>
      <Button
        variant="secondary"
        className="mt-4 max-sm:w-full"
        loading={isRunning}
        onClick={() => void run()}
      >
        {texts.again}
      </Button>
    </section>
  )
}
