/** The look that text fields and selects share. */
export const controlClass = [
  'focus-ring w-full min-w-0 rounded-md border border-line-strong bg-raised px-3 shadow-[inset_0_2px_3px_rgb(40_20_5/0.16)] text-base text-foreground',
  'transition-[border-color,background-color] duration-press placeholder:text-faint',
  'hover:border-foreground disabled:cursor-not-allowed disabled:border-line disabled:bg-sunken disabled:text-faint',
  'aria-invalid:border-2 aria-invalid:border-link',
].join(' ')
