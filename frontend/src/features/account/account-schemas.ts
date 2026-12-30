import { z } from 'zod'
import { t } from '@/i18n/es'

/** The rules of `normalize_display_name` in backend/app/user/profile.py. */
const NAME = /^[A-Za-z0-9ÁÉÍÓÚÜÑáéíóúüñ _-]*$/
export const NAME_MAX_LENGTH = 20

const clean = (name: string) => name.normalize('NFC').replace(/ +/g, ' ').trim()
const fits = (name: string) => name.length >= 3 && name.length <= NAME_MAX_LENGTH
const allowed = z
  .string()
  .transform(clean)
  .pipe(z.string().regex(NAME, t.errors.byIssue.display_name_characters))

export const displayName = allowed.refine(fits, t.errors.byIssue.display_name_length)

export const nameSchema = z.object({ display_name: displayName })
/** A guest may leave the name empty: the server gives one. */
export const guestNameSchema = z.object({
  display_name: allowed.refine(name => !name || fits(name), t.errors.byIssue.display_name_length),
})

/** The backend asks for the same minimum (PASSWORD_MIN_LENGTH in app/user/schemas.py). */
const PASSWORD_MIN_LENGTH = 8
/** And for the same maximum. */
const PASSWORD_MAX_LENGTH = 128

export const newPassword = z
  .string()
  .min(PASSWORD_MIN_LENGTH, t.auth.validation.passwordTooShort(PASSWORD_MIN_LENGTH))
  .max(PASSWORD_MAX_LENGTH, t.auth.validation.passwordTooLong(PASSWORD_MAX_LENGTH))

/** The password that confirms a change. An account that signs in with Google has none. */
const confirming = (hasPassword: boolean) =>
  hasPassword ? z.string().min(1, t.auth.validation.passwordRequired) : z.string()

export const emailSchema = (hasPassword: boolean) =>
  z.object({ email: z.string().email(t.auth.validation.email), password: confirming(hasPassword) })
export const confirmSchema = (hasPassword: boolean) =>
  z.object({ password: confirming(hasPassword) })
export const passwordSchema = z
  .object({ password: confirming(true), new_password: newPassword, repeated: z.string() })
  .refine(data => data.new_password === data.repeated, {
    message: t.auth.validation.passwordMismatch,
    path: ['repeated'],
  })

export type NameFormData = z.infer<typeof nameSchema>
export type EmailFormData = z.infer<ReturnType<typeof emailSchema>>
export type ConfirmFormData = z.infer<ReturnType<typeof confirmSchema>>
export type PasswordFormData = z.infer<typeof passwordSchema>
