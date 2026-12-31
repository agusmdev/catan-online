import { cn } from '@/lib/utils'

/** The sign of a ship in the panels, drawn like the icon sheet: a 24 x 24 grid and a line of 2. */
export const ShipIcon = ({ className }: { className?: string }) => (
  <svg
    aria-hidden
    viewBox="0 0 24 24"
    className={cn('shrink-0 fill-none stroke-current', className)}
    strokeWidth="2"
    strokeLinejoin="round"
  >
    <path d="M4 15.5h16l-2.8 5H6.8Z" />
    <path d="M12 3v10H4.8C7.8 10.6 10.2 7 12 3Zm1.6 2.4c2.4 1.8 4 4.4 4.6 7.6h-4.6Z" />
  </svg>
)
