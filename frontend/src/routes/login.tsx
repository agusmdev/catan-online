import { createFileRoute, Link } from '@tanstack/react-router'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Button, buttonVariants } from '@/components/ui/button'
import { Form } from '@/components/ui/form'
import { Gate } from '@/components/Gate'
import { EmailField, PasswordField } from '@/components/AuthFormFields'
import { GoogleSignIn } from '@/features/auth/GoogleSignIn'
import { GuestForm } from '@/features/auth/GuestForm'
import { redirectSearch } from '@/features/auth/redirect'
import { loginSchema, type LoginFormData } from '@/features/auth/auth-schemas'
import { useAuthSubmit } from '@/hooks/useAuthSubmit'
import { useCurrentUser } from '@/hooks/useCurrentUser'
import { useHydrated } from '@/hooks/useHydrated'
import { t } from '@/i18n/es'
import { API } from '@/lib/api-endpoints'
import { pageHead } from '@/lib/page-head'
import { cn } from '@/lib/utils'

export const Route = createFileRoute('/login')({
  validateSearch: redirectSearch,
  head: pageHead(t.auth.signIn),
  component: Login,
})

/** Pages of somebody who already has an account. Any other one can be a guest's first. */
const OWN_PAGES = new Set(['/home', '/perfil'])

function Login() {
  const { redirect } = Route.useSearch()
  // Most people with an invitation have no account: for them, playing as a guest comes first.
  const invited = redirect !== undefined && !OWN_PAGES.has(redirect)

  const signIn = (
    <section key="sign-in" className="p-4 py-5 sm:p-6 short:py-3">
      <SignIn redirect={redirect} invited={invited} />
    </section>
  )
  const asGuest = (
    <section key="guest" className="p-4 py-5 sm:p-6 short:py-3">
      <h2 className={cn('mb-4 short:mb-2 short:text-xl', invited ? 'text-2xl' : 'text-3xl')}>
        {t.auth.guest.title}
      </h2>
      <GuestForm redirectTo={redirect} primary={invited} />
    </section>
  )

  return (
    <Gate wide>
      {invited && (
        <h1 className="px-4 pt-5 text-3xl sm:px-6 sm:pt-6 short:pt-3 short:text-2xl">
          {t.auth.login.continueTitle}
        </h1>
      )}
      <div className="grid grid-cols-[minmax(0,1fr)] divide-y divide-line @2xl:grid-cols-2 @2xl:divide-x @2xl:divide-y-0">
        {invited ? [asGuest, signIn] : [signIn, asGuest]}
      </div>
    </Gate>
  )
}

function SignIn({ redirect, invited }: { redirect?: string; invited: boolean }) {
  const hydrated = useHydrated()
  const { data: user } = useCurrentUser()
  const { submit, isLoading } = useAuthSubmit<LoginFormData>(
    API.AUTH.LOGIN,
    { errorMessage: t.auth.login.failed },
    redirect
  )
  const form = useForm<LoginFormData>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  })
  // Inert until hydrated, and while the request runs.
  const disabled = isLoading || !hydrated
  const Title = invited ? 'h2' : 'h1'

  return (
    <>
      <Title className={cn('short:text-xl', invited ? 'text-2xl' : 'text-3xl')}>
        {t.auth.login.title}
      </Title>
      {user?.is_guest && (
        <p className="mt-2 text-link">{t.auth.login.guestWarning(user.display_name)}</p>
      )}
      <Form {...form}>
        {/* noValidate: the zod schema validates, so its messages show instead of the browser's. */}
        <form
          method="post"
          action="#"
          noValidate
          onSubmit={form.handleSubmit(submit)}
          className="mt-4 space-y-4"
        >
          <EmailField control={form.control} name="email" disabled={disabled} />
          <PasswordField
            control={form.control}
            name="password"
            autoComplete="current-password"
            disabled={disabled}
          />
          <Button
            type="submit"
            variant={invited ? 'secondary' : 'default'}
            className="w-full"
            loading={isLoading}
            disabled={disabled}
          >
            {t.auth.signIn}
          </Button>
        </form>
      </Form>
      <GoogleSignIn redirect={redirect} />
      <Link
        to="/recuperar"
        className={cn(buttonVariants({ variant: 'link' }), 'mt-2 px-0 text-sm')}
      >
        {t.auth.login.forgot}
      </Link>
      <p className="flex flex-wrap items-center gap-x-1 text-sm">
        {t.auth.login.noAccount}
        <Link
          to="/register"
          search={{ redirect }}
          className={cn(buttonVariants({ variant: 'link' }), 'px-1 text-sm')}
        >
          {t.auth.signUp}
        </Link>
      </p>
    </>
  )
}
