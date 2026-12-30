import { createFileRoute, Link, useNavigate } from '@tanstack/react-router'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { toast } from 'sonner'
import { PasswordField } from '@/components/AuthFormFields'
import { Gate } from '@/components/Gate'
import { Button, buttonVariants } from '@/components/ui/button'
import { Form } from '@/components/ui/form'
import { newPasswordSchema, type NewPasswordFormData } from '@/features/auth/auth-schemas'
import { BrokenLink } from '@/features/auth/BrokenLink'
import { DeadLink, isDeadLink } from '@/features/auth/DeadLink'
import { useLinkToken } from '@/features/auth/useLinkToken'
import { useResetPassword } from '@/hooks/useEmails'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { t } from '@/i18n/es'
import { toastApiError } from '@/lib/error-handler'
import { pageHead } from '@/lib/page-head'
import { cn } from '@/lib/utils'

const texts = t.auth.newPassword

export const Route = createFileRoute('/cambiar-contrasena')({
  head: pageHead(texts.title),
  component: NewPassword,
})

/** Where the link of the email to reset the password leads. */
function NewPassword() {
  const token = useLinkToken()
  return (
    <Gate>
      <div className="p-4 py-5 sm:p-6">
        {/* `key`: another link opened in this tab starts again. */}
        {token === null ? <BrokenLink /> : <Fields key={token} token={token} />}
        <Link
          to="/recuperar"
          className={cn(buttonVariants({ variant: 'link' }), 'mt-3 px-0 text-sm')}
        >
          {texts.askAgain}
        </Link>
      </div>
    </Gate>
  )
}

function Fields({ token }: { token: string | undefined }) {
  const navigate = useNavigate()
  const reset = useResetPassword()
  const form = useForm<NewPasswordFormData>({
    resolver: zodResolver(newPasswordSchema),
    defaultValues: { password: '', confirmPassword: '' },
  })
  const { run, isRunning } = useOneAtATime(async ({ password }: NewPasswordFormData) => {
    if (!token) return
    try {
      await reset.mutateAsync({ token, new_password: password })
      toast.success(texts.success)
      // replace: the used link stays out of the history.
      await navigate({ to: '/login', replace: true })
    } catch (error) {
      if (!isDeadLink(error)) toastApiError(error, texts.failed)
    }
  })
  const disabled = isRunning || !token
  if (isDeadLink(reset.error)) return <DeadLink text={t.auth.deadLink.reset} />

  return (
    <>
      <h1 className="text-3xl">{texts.title}</h1>
      <p className="mt-2 text-muted-foreground">{texts.text}</p>
      <Form {...form}>
        <form
          method="post"
          action="#"
          noValidate
          onSubmit={form.handleSubmit(data => run(data))}
          className="mt-4 space-y-4"
        >
          <PasswordField
            control={form.control}
            name="password"
            label={t.account.password.next}
            autoComplete="new-password"
            disabled={disabled}
          />
          <PasswordField
            control={form.control}
            name="confirmPassword"
            label={t.account.password.repeat}
            autoComplete="new-password"
            disabled={disabled}
          />
          <Button type="submit" className="w-full" loading={isRunning} disabled={disabled}>
            {texts.submit}
          </Button>
        </form>
      </Form>
    </>
  )
}
