import { type Control, type FieldPath, type FieldValues } from 'react-hook-form'
import {
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form'
import { Input } from '@/components/ui/input'
import { NAME_MAX_LENGTH } from '@/features/account/account-schemas'
import { t } from '@/i18n/es'

interface AuthFieldProps<T extends FieldValues> {
  control: Control<T>
  name: FieldPath<T>
  disabled: boolean
}

export function EmailField<T extends FieldValues>({ control, name, disabled }: AuthFieldProps<T>) {
  return (
    <FormField
      control={control}
      name={name}
      render={({ field }) => (
        <FormItem>
          <FormLabel>{t.auth.fields.email}</FormLabel>
          <FormControl>
            <Input
              type="email"
              autoComplete="email"
              placeholder={t.auth.fields.emailExample}
              {...field}
              disabled={disabled}
            />
          </FormControl>
          <FormMessage />
        </FormItem>
      )}
    />
  )
}

interface PasswordFieldProps<T extends FieldValues> extends AuthFieldProps<T> {
  label?: string
  /** For password managers. */
  autoComplete: 'current-password' | 'new-password'
}

export function PasswordField<T extends FieldValues>({
  control,
  name,
  disabled,
  label = t.auth.fields.password,
  autoComplete,
}: PasswordFieldProps<T>) {
  return (
    <FormField
      control={control}
      name={name}
      render={({ field }) => (
        <FormItem>
          <FormLabel>{label}</FormLabel>
          <FormControl>
            <Input type="password" autoComplete={autoComplete} {...field} disabled={disabled} />
          </FormControl>
          <FormMessage />
        </FormItem>
      )}
    />
  )
}

interface NameFieldProps<T extends FieldValues> extends AuthFieldProps<T> {
  label?: string
  hint?: string
}

/** The name the other players see. */
export function NameField<T extends FieldValues>({
  control,
  name,
  disabled,
  label = t.account.fields.name,
  hint = t.account.fields.nameHint,
}: NameFieldProps<T>) {
  return (
    <FormField
      control={control}
      name={name}
      render={({ field }) => (
        <FormItem>
          <FormLabel>{label}</FormLabel>
          <FormControl>
            <Input
              autoComplete="nickname"
              maxLength={NAME_MAX_LENGTH}
              {...field}
              disabled={disabled}
            />
          </FormControl>
          <FormDescription>{hint}</FormDescription>
          <FormMessage />
        </FormItem>
      )}
    />
  )
}
