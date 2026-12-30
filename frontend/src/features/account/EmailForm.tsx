import { useForm, useWatch } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { toast } from 'sonner'
import { EmailField, PasswordField } from '@/components/AuthFormFields'
import { Button } from '@/components/ui/button'
import { Form } from '@/components/ui/form'
import { emailSchema, type EmailFormData } from '@/features/account/account-schemas'
import { needsGoogle, showRefusal, useFocusOnRefusal } from '@/features/account/confirmation-errors'
import { ConfirmWithGoogle } from '@/features/account/ConfirmWithGoogle'
import { useChangeEmail } from '@/hooks/useCurrentUser'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { t } from '@/i18n/es'

/** The email, and the password once there is a new email to save. */
export function EmailForm({ email, hasPassword }: { email: string; hasPassword: boolean }) {
  const change = useChangeEmail()
  const form = useForm<EmailFormData>({
    resolver: zodResolver(emailSchema(hasPassword)),
    defaultValues: { email, password: '' },
  })
  const typed = useWatch({ control: form.control, name: 'email' })
  const isNew = typed !== form.formState.defaultValues?.email

  const { run: save, isRunning } = useOneAtATime(async (data: EmailFormData) => {
    try {
      const saved = await change.mutateAsync(hasPassword ? data : { email: data.email })
      form.reset({ email: saved.email ?? '', password: '' })
      toast.success(t.account.email.saved)
    } catch (error) {
      if (needsGoogle(error)) return
      showRefusal(form, error, t.account.saveFailed, { duplicate_item: t.account.email.taken })
    }
  })

  useFocusOnRefusal(form, isRunning)

  return (
    <div className="max-w-xl space-y-4">
      <Form {...form}>
        <form
          method="post"
          action="#"
          noValidate
          onSubmit={form.handleSubmit(data => save(data))}
          className="space-y-4"
        >
          <EmailField control={form.control} name="email" disabled={isRunning} />
          {hasPassword && isNew && (
            <PasswordField
              control={form.control}
              name="password"
              label={t.account.password.current}
              autoComplete="current-password"
              disabled={isRunning}
            />
          )}
          <Button
            type="submit"
            variant="secondary"
            className="max-sm:w-full"
            loading={isRunning}
            disabled={!isNew}
          >
            {t.account.email.change}
          </Button>
        </form>
      </Form>
      {needsGoogle(change.error) && <ConfirmWithGoogle />}
    </div>
  )
}
