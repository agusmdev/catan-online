import * as React from 'react'
import { Icon } from '@/components/Icon'
import { cn } from '@/lib/utils'

type ChoiceProps = Omit<React.ComponentProps<'input'>, 'type'> & {
  label: string
  description?: string
}

/** The whole row is the target, so it is 44 px high even though the box is small. */
function ChoiceRow({
  label,
  description,
  className,
  children,
}: Pick<ChoiceProps, 'label' | 'description' | 'className'> & { children: React.ReactNode }) {
  return (
    <label
      className={cn(
        'flex min-h-touch cursor-pointer items-center gap-3 py-1.5 has-disabled:cursor-not-allowed has-disabled:text-faint',
        className
      )}
    >
      {children}
      <span className="min-w-0">
        <span className="block">{label}</span>
        {description && <span className="block text-sm text-muted-foreground">{description}</span>}
      </span>
    </label>
  )
}

function Checkbox({ label, description, className, ...props }: ChoiceProps) {
  return (
    <ChoiceRow label={label} description={description} className={className}>
      <span className="relative grid size-6 shrink-0 place-items-center">
        <input
          type="checkbox"
          className="focus-ring peer size-6 appearance-none rounded-sm border-2 border-line-strong bg-raised transition-[background-color,border-color] duration-press checked:border-vermilion-deep checked:bg-vermilion hover:border-foreground disabled:border-line disabled:bg-sunken"
          {...props}
        />
        <Icon
          name="ready"
          className="pointer-events-none absolute size-4 text-on-vermilion opacity-0 peer-checked:opacity-100 peer-disabled:text-faint"
        />
      </span>
    </ChoiceRow>
  )
}

function Switch({ label, description, className, ...props }: ChoiceProps) {
  return (
    <ChoiceRow
      label={label}
      description={description}
      className={cn('flex-row-reverse justify-between', className)}
    >
      <span className="relative h-7 w-12 shrink-0">
        <input
          type="checkbox"
          // oxlint-disable-next-line jsx-a11y/role-has-required-aria-props -- a checkbox tells its own state
          role="switch"
          className="focus-ring peer size-full appearance-none rounded-full border-2 border-line-strong bg-sunken transition-[background-color,border-color] duration-press checked:border-vermilion-deep checked:bg-vermilion disabled:border-line"
          {...props}
        />
        <span
          aria-hidden
          className="pointer-events-none absolute top-1 left-1 grid size-5 place-items-center rounded-full bg-line-strong transition-[translate,background-color] duration-quick ease-out peer-checked:translate-x-5 peer-checked:bg-on-vermilion peer-checked:[&_svg]:opacity-100"
        >
          <Icon name="ready" className="size-3.5 text-vermilion opacity-0" />
        </span>
      </span>
    </ChoiceRow>
  )
}

export { Checkbox, Switch }
