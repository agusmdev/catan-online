import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { toast } from 'sonner'
import { NameField } from '@/components/AuthFormFields'
import { AvatarPicker } from '@/components/AvatarPicker'
import { Button } from '@/components/ui/button'
import { Form } from '@/components/ui/form'
import { nameSchema, type NameFormData } from '@/features/account/account-schemas'
import { useOneAtATime } from '@/hooks/useOneAtATime'
import { useUpdateCurrentUser } from '@/hooks/useCurrentUser'
import { t } from '@/i18n/es'
import { toastApiError } from '@/lib/error-handler'
import type { User } from '@/types/user'

interface ProfileFormProps {
  user: User
  /** The save button is the main action of its screen. */
  primary?: boolean
  onSaved?: () => void
}

/** How the other players see you: the name and the picture. */
export function ProfileForm({ user, primary = false, onSaved }: ProfileFormProps) {
  const update = useUpdateCurrentUser()
  const [avatar, setAvatar] = useState(user.avatar)
  const form = useForm<NameFormData>({
    resolver: zodResolver(nameSchema),
    defaultValues: { display_name: user.display_name },
  })

  const { run: save, isRunning } = useOneAtATime(async ({ display_name }: NameFormData) => {
    try {
      const saved = await update.mutateAsync({ display_name, avatar })
      form.reset({ display_name: saved.display_name })
      toast.success(t.account.profile.saved)
      onSaved?.()
    } catch (error) {
      toastApiError(error, t.account.saveFailed)
    }
  })

  return (
    <Form {...form}>
      <form
        method="post"
        action="#"
        noValidate
        onSubmit={form.handleSubmit(data => save(data))}
        className="max-w-xl space-y-5"
      >
        <NameField control={form.control} name="display_name" disabled={isRunning} />
        <AvatarPicker value={avatar} onChange={setAvatar} disabled={isRunning} />
        <Button
          type="submit"
          variant={primary ? 'default' : 'secondary'}
          className="max-sm:w-full"
          loading={isRunning}
        >
          {t.account.save}
        </Button>
      </form>
    </Form>
  )
}
