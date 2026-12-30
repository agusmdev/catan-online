import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { toast } from 'sonner'
import { PasswordField } from '@/components/AuthFormFields'
import { Button } from '@/components/ui/button'
import { Form } from '@/components/ui/form'
import { passwordSchema, type PasswordFormData } from '@/features/account/account-schemas'
import { showRefusal, useFocusOnRefusal } from '@/features/account/confirmation-errors'
import { useChangePassword } from '@/hooks/useCurrentUser'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { t } from '@/i18n/es'

const texts = t.account.password

/** A button, and the three fields after it is pressed. `email` is for password managers. */
export function PasswordForm({ email }: { email: string }) {
  const [isOpen, setIsOpen] = useState(false)
  if (!isOpen) {
    return (
      <Button variant="secondary" className="max-sm:w-full" onClick={() => setIsOpen(true)}>
        {texts.change}
      </Button>
    )
  }
  return <Fields email={email} onDone={() => setIsOpen(false)} />
}

function Fields({ email, onDone }: { email: string; onDone: () => void }) {
  const change = useChangePassword()
  const form = useForm<PasswordFormData>({
    resolver: zodResolver(passwordSchema),
    defaultValues: { password: '', new_password: '', repeated: '' },
  })

  const { run: save, isRunning } = useOneAtATime(async (data: PasswordFormData) => {
    const { password, new_password } = data
    try {
      await change.mutateAsync({ password, new_password })
      toast.success(texts.saved)
      onDone()
    } catch (error) {
      showRefusal(form, error, texts.failed)
    }
  })

  useFocusOnRefusal(form, isRunning)

  const field = { control: form.control, disabled: isRunning }
  return (
    <Form {...form}>
      <form
        method="post"
        action="#"
        noValidate
        onSubmit={form.handleSubmit(data => save(data))}
        className="max-w-xl space-y-4"
      >
        <input type="text" autoComplete="username" value={email} readOnly hidden />
        <PasswordField
          {...field}
          name="password"
          label={texts.current}
          autoComplete="current-password"
        />
        <PasswordField
          {...field}
          name="new_password"
          label={texts.next}
          autoComplete="new-password"
        />
        <PasswordField
          {...field}
          name="repeated"
          label={texts.repeat}
          autoComplete="new-password"
        />
        <div className="flex flex-col gap-2 sm:flex-row">
          <Button type="submit" variant="secondary" loading={isRunning}>
            {texts.save}
          </Button>
          <Button type="button" variant="ghost" disabled={isRunning} onClick={onDone}>
            {texts.cancel}
          </Button>
        </div>
      </form>
    </Form>
  )
}
