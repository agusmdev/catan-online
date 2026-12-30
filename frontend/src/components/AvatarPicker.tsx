import { useId } from 'react'
import { t } from '@/i18n/es'
import { PaintedAvatar } from '@/components/PaintedPicture'
import { cn } from '@/lib/utils'
import { AVATARS, type Avatar } from '@/types/user'

interface AvatarPickerProps {
  value: Avatar | null
  onChange: (avatar: Avatar) => void
  disabled?: boolean
  className?: string
}

/** The twenty portraits a player can choose. Arrow keys move between them. */
export function AvatarPicker({ value, onChange, disabled, className }: AvatarPickerProps) {
  const name = useId()
  return (
    <fieldset disabled={disabled} className={className}>
      <legend className="flex w-full items-baseline gap-2 text-sm font-bold">
        {t.account.fields.avatar}
        {value && (
          <span aria-hidden className="font-normal text-muted-foreground">
            {t.account.avatars[value]}
          </span>
        )}
      </legend>
      <div className="mt-2 grid grid-cols-[repeat(auto-fill,minmax(64px,1fr))] gap-2">
        {AVATARS.map(avatar => (
          <label
            key={avatar}
            className={cn(
              'relative aspect-square cursor-pointer overflow-clip rounded-md border-2 border-quill transition-[border-color,box-shadow,transform] duration-press ease-out',
              'hover:border-gold has-checked:border-gold has-checked:ring-3 has-checked:ring-vermilion',
              'has-focus-visible:outline-3 has-focus-visible:outline-offset-4 has-focus-visible:outline-ring motion-safe:active:scale-[0.97]',
              'has-disabled:cursor-not-allowed has-disabled:opacity-60'
            )}
          >
            <input
              type="radio"
              name={name}
              value={avatar}
              checked={value === avatar}
              onChange={() => onChange(avatar)}
              className="sr-only"
            />
            <PaintedAvatar
              large
              name={avatar}
              label={t.account.avatars[avatar]}
              className="size-full"
            />
          </label>
        ))}
      </div>
    </fieldset>
  )
}
