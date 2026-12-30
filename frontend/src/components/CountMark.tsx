import { cn } from '@/lib/utils'

/**
 * How many things wait, on the corner of a button. The button's own name says it in words.
 * In px: with large text it would hide the icon.
 */
export function CountMark({ children, className }: { children: string; className?: string }) {
  return (
    <span
      aria-hidden
      className={cn(
        'absolute top-0 right-0 grid h-[20px] min-w-[20px] place-items-center rounded-full border border-vermilion-deep bg-vermilion px-[4px] text-[14px] leading-none font-bold text-on-vermilion',
        className
      )}
    >
      {children}
    </span>
  )
}
