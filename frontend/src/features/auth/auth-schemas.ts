import { z } from 'zod'
import { newPassword } from '@/features/account/account-schemas'
import { t } from '@/i18n/es'

export const loginSchema = z.object({
  email: z.string().email(t.auth.validation.email),
  password: z.string().min(1, t.auth.validation.passwordRequired),
})

const samePassword = (data: { password: string; confirmPassword: string }) =>
  data.password === data.confirmPassword
const mismatch = { message: t.auth.validation.passwordMismatch, path: ['confirmPassword'] }

export const recoverSchema = z.object({ email: z.string().email(t.auth.validation.email) })
export const newPasswordSchema = z
  .object({ password: newPassword, confirmPassword: z.string() })
  .refine(samePassword, mismatch)

export type RecoverFormData = z.infer<typeof recoverSchema>
export type NewPasswordFormData = z.infer<typeof newPasswordSchema>
export type LoginFormData = z.infer<typeof loginSchema>
