import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { NameField } from '@/components/AuthFormFields'
import { AvatarPicker } from '@/components/AvatarPicker'
import { PlayerAvatar } from '@/components/PlayerAvatar'
import { Button } from '@/components/ui/button'
import { Form } from '@/components/ui/form'
import { guestNameSchema, type NameFormData } from '@/features/account/account-schemas'
import { useGuestStart } from '@/features/auth/useGuestStart'
import { useHydrated } from '@/hooks/useHydrated'
import { t } from '@/i18n/es'
import { AVATARS } from '@/types/user'

/** Name, avatar, in. The avatar is already chosen, so one click is enough. */
export function GuestForm({ redirectTo, primary }: { redirectTo?: string; primary: boolean }) {
  const hydrated = useHydrated()
  const { start, isLoading } = useGuestStart(redirectTo)
  const [avatar, setAvatar] = useState(() => AVATARS[Math.floor(Math.random() * AVATARS.length)]!)
  const [choosing, setChoosing] = useState(false)
  const form = useForm<NameFormData>({
    resolver: zodResolver(guestNameSchema),
    defaultValues: { display_name: '' },
  })
  const disabled = isLoading || !hydrated
  // The server would choose another one: show it only in the browser.
  const shown = hydrated ? avatar : null

  return (
    <Form {...form}>
      <form
        method="post"
        action="#"
        noValidate
        onSubmit={form.handleSubmit(({ display_name }) =>
          start({ avatar, ...(display_name && { display_name }) })
        )}
        className="space-y-4 short:space-y-2"
      >
        <NameField
          control={form.control}
          name="display_name"
          disabled={disabled}
          label={t.auth.guest.name}
          hint={t.auth.guest.nameHint}
        />
        {choosing ? (
          <AvatarPicker value={shown} onChange={setAvatar} disabled={disabled} />
        ) : (
          <div className="flex flex-wrap items-center gap-3">
            <PlayerAvatar name=" " avatar={shown ?? undefined} className="size-14 short:size-11" />
            <Button
              type="button"
              variant="outline"
              disabled={disabled}
              onClick={() => setChoosing(true)}
            >
              {t.auth.guest.changeAvatar}
            </Button>
          </div>
        )}
        <Button
          type="submit"
          variant={primary ? 'default' : 'secondary'}
          className="w-full"
          loading={isLoading}
          disabled={disabled}
        >
          {t.auth.guest.submit}
        </Button>
        <p className="text-sm text-muted-foreground">{t.auth.guest.text}</p>
      </form>
    </Form>
  )
}
