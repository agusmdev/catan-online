import { createFileRoute, Link } from '@tanstack/react-router'
import { Gate } from '@/components/Gate'
import { Button, buttonVariants } from '@/components/ui/button'
import { BrokenLink } from '@/features/auth/BrokenLink'
import { DeadLink, isDeadLink } from '@/features/auth/DeadLink'
import { useLinkToken } from '@/features/auth/useLinkToken'
import { useConfirmEmail } from '@/hooks/useEmails'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { t } from '@/i18n/es'
import { getConfig } from '@/lib/config'
import { toastApiError } from '@/lib/error-handler'
import { pageHead } from '@/lib/page-head'

const texts = t.auth.confirmEmail

export const Route = createFileRoute('/confirmar-correo')({
  head: pageHead(texts.title),
  component: ConfirmEmailPage,
})

/**
 * Where the link of the email to confirm an address leads. It takes a button, and not only the
 * visit: mail programs open links by themselves, and somebody whose address a stranger used must
 * not confirm that stranger's account by looking.
 */
function ConfirmEmailPage() {
  const token = useLinkToken()
  return (
    <Gate>
      <div className="p-4 py-5 sm:p-6">
        {token === null ? (
          <>
            <BrokenLink />
            <ToProfile />
          </>
        ) : (
          // `key`: another link opened in this tab starts again.
          <Confirm key={token} token={token} />
        )}
      </div>
    </Gate>
  )
}

/** The profile offers another link, and asks who is not signed in to sign in first. */
const ToProfile = () => (
  <Link to="/perfil" className={buttonVariants({ className: 'mt-5 max-sm:w-full' })}>
    {t.auth.deadLink.profile}
  </Link>
)

function Confirm({ token }: { token: string | undefined }) {
  const confirm = useConfirmEmail()
  const { run, isRunning } = useOneAtATime(async () => {
    if (!token) return
    try {
      await confirm.mutateAsync(token)
    } catch (error) {
      if (!isDeadLink(error)) toastApiError(error, texts.failed)
    }
  })

  if (confirm.isSuccess) {
    return (
      <div role="status">
        <h1 className="text-3xl">{texts.doneTitle}</h1>
        <p className="mt-2">{texts.doneText}</p>
        <Link to="/home" className={buttonVariants({ className: 'mt-5 max-sm:w-full' })}>
          {texts.play}
        </Link>
      </div>
    )
  }
  if (isDeadLink(confirm.error)) {
    return (
      <>
        <DeadLink text={t.auth.deadLink.confirm} />
        <ToProfile />
      </>
    )
  }
  return (
    <>
      <h1 className="text-3xl">{texts.title}</h1>
      <p className="mt-2">{texts.text(getConfig().appName)}</p>
      <Button
        className="mt-5 w-full"
        loading={isRunning}
        disabled={!token}
        onClick={() => void run()}
      >
        {texts.submit}
      </Button>
    </>
  )
}
