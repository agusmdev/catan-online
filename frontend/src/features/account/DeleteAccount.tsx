import { useId } from 'react'
import { useNavigate } from '@tanstack/react-router'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { toast } from 'sonner'
import { PasswordField } from '@/components/AuthFormFields'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { Button } from '@/components/ui/button'
import { Form } from '@/components/ui/form'
import { confirmSchema, type ConfirmFormData } from '@/features/account/account-schemas'
import { needsGoogle, showRefusal, useFocusOnRefusal } from '@/features/account/confirmation-errors'
import { ConfirmWithGoogle } from '@/features/account/ConfirmWithGoogle'
import { useDeleteCurrentUser } from '@/hooks/useCurrentUser'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { t } from '@/i18n/es'
import { clearAuthToken } from '@/lib/auth'
import type { User } from '@/types/user'

const texts = t.account.remove

export function DeleteAccount({ user }: { user: User }) {
  const titleId = useId()
  const navigate = useNavigate()
  const remove = useDeleteCurrentUser()
  const form = useForm<ConfirmFormData>({
    resolver: zodResolver(confirmSchema(user.has_password)),
    defaultValues: { password: '' },
  })

  const { run, isRunning } = useOneAtATime(async ({ password }: ConfirmFormData) => {
    try {
      await remove.mutateAsync(user.has_password ? password : undefined)
      // Leave the page first, like logout: a protected page would ask to sign in and come back.
      await navigate({ to: '/login', replace: true })
      clearAuthToken()
      toast.success(texts.done)
    } catch (error) {
      if (!needsGoogle(error)) showRefusal(form, error, texts.failed)
    }
  })
  useFocusOnRefusal(form, isRunning)
  const submit = form.handleSubmit(data => run(data))

  return (
    <section
      aria-labelledby={titleId}
      className="flex flex-wrap items-center justify-between gap-3"
    >
      <div>
        <h2 id={titleId} className="text-2xl">
          {texts.title}
        </h2>
        <p className="mt-1 text-muted-foreground">{texts.text}</p>
      </div>
      <ConfirmDialog
        trigger={<Button variant="destructive">{texts.action}</Button>}
        title={texts.confirmTitle}
        description={user.is_guest ? texts.confirmTextGuest : texts.confirmText}
        confirmLabel={texts.action}
        cancelLabel={texts.keep}
        isPending={isRunning}
        onConfirm={() => void submit()}
      >
        {user.has_password && (
          <Form {...form}>
            <form method="post" action="#" noValidate onSubmit={submit}>
              <PasswordField
                control={form.control}
                name="password"
                label={t.account.password.current}
                autoComplete="current-password"
                disabled={isRunning}
              />
            </form>
          </Form>
        )}
        {needsGoogle(remove.error) && <ConfirmWithGoogle />}
      </ConfirmDialog>
    </section>
  )
}
