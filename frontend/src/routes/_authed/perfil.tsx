import { createFileRoute, Link } from '@tanstack/react-router'
import { toast } from 'sonner'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { LoadError } from '@/components/LoadError'
import { Page } from '@/components/Page'
import { Badge } from '@/components/ui/badge'
import { Button, buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useAuth } from '@/contexts/AuthContext'
import { ConfirmEmail } from '@/features/account/ConfirmEmail'
import { DeleteAccount } from '@/features/account/DeleteAccount'
import { EmailForm } from '@/features/account/EmailForm'
import { PasswordForm } from '@/features/account/PasswordForm'
import { ProfileForm } from '@/features/account/ProfileForm'
import { BlockedPeople } from '@/features/moderation/BlockedPeople'
import { useCurrentUser, useLogoutOthers } from '@/hooks/useCurrentUser'
import { useSendsEmails } from '@/hooks/useEmails'
import { t } from '@/i18n/es'
import { toastApiError } from '@/lib/error-handler'
import { pageHead } from '@/lib/page-head'
import type { User } from '@/types/user'

export const Route = createFileRoute('/_authed/perfil')({
  head: pageHead(t.account.profile.title),
  component: Profile,
})

function Profile() {
  const { data: user, error, retry } = useCurrentUser()

  return (
    <Page
      scene="shields"
      width="read"
      title={t.account.profile.title}
      mark={user?.is_guest && <Badge className="order-last">{t.account.guest.badge}</Badge>}
    >
      <Card className="divide-y divide-line *:p-4 *:sm:p-6" aria-busy={!user && !error}>
        {user ? (
          <Sections user={user} />
        ) : error ? (
          <LoadError title={t.account.loadFailed} error={error} onRetry={() => void retry()} />
        ) : (
          <div>
            <p className="sr-only">{t.account.loading}</p>
            <Skeleton className="h-touch" />
            <Skeleton className="mt-6 h-64 sm:h-44" />
            <Skeleton className="mt-6 h-touch w-28" />
          </div>
        )}
      </Card>
    </Page>
  )
}

/** `key`: with the data of another account (a sign-in in this tab), the forms start again. */
function Sections({ user }: { user: User }) {
  return (
    <>
      <section>
        <ProfileForm key={user.id} user={user} primary={!user.is_guest} />
      </section>
      {user.email === null ? (
        <section>
          <h2 className="text-2xl">{t.account.guest.title}</h2>
          <p className="mt-1 mb-4 text-muted-foreground">{t.account.guest.text}</p>
          <Link to="/register" className={buttonVariants({ className: 'max-sm:w-full' })}>
            {t.account.guest.upgrade}
          </Link>
        </section>
      ) : (
        <section>
          <h2 className="text-2xl">{t.account.email.title}</h2>
          <p className="mt-1 mb-4 text-muted-foreground">
            {user.has_password ? t.account.email.text : t.account.email.textGoogle}
          </p>
          <EmailForm key={user.id} email={user.email} hasPassword={user.has_password} />
          <EmailStatus user={user} />
        </section>
      )}
      {user.email !== null && user.has_password && (
        <section>
          <h2 className="text-2xl">{t.account.password.title}</h2>
          <p className="mt-1 mb-4 text-muted-foreground">{t.account.password.text}</p>
          <PasswordForm key={user.id} email={user.email} />
        </section>
      )}
      {!user.is_guest && <BlockedPeople />}
      <SignOut isGuest={user.is_guest} />
      <DeleteAccount key={user.id} user={user} />
    </>
  )
}

function EmailStatus({ user }: { user: User }) {
  const sendsEmails = useSendsEmails()
  if (user.is_email_verified) {
    return <p className="mt-4 text-success">{t.account.confirmEmail.done}</p>
  }
  if (sendsEmails === false) {
    return <p className="mt-4 text-muted-foreground">{t.account.confirmEmail.off}</p>
  }
  return <ConfirmEmail user={user} level="h3" className="mt-6" />
}

function SignOut({ isGuest }: { isGuest: boolean }) {
  const { logout } = useAuth()
  const others = useLogoutOthers()
  const texts = t.account.session

  const closeOthers = async () => {
    try {
      await others.mutateAsync()
      toast.success(texts.othersClosed)
    } catch (error) {
      toastApiError(error, texts.closeOthersFailed)
    }
  }

  return (
    <section className="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h2 className="text-2xl">{texts.title}</h2>
        <p className="mt-1 text-muted-foreground">{isGuest ? texts.guestText : texts.text}</p>
      </div>
      {isGuest ? (
        <ConfirmDialog
          trigger={<Button variant="secondary">{t.auth.signOut}</Button>}
          title={texts.leaveTitle}
          description={texts.leaveText}
          confirmLabel={texts.leave}
          cancelLabel={texts.stay}
          onConfirm={() => void logout()}
        />
      ) : (
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={() => void logout()}>
            {t.auth.signOut}
          </Button>
          <Button variant="secondary" loading={others.isPending} onClick={() => void closeOthers()}>
            {texts.closeOthers}
          </Button>
        </div>
      )}
    </section>
  )
}
