import { Link, useLocation } from '@tanstack/react-router'
import { buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'

/** For a guest, where an account can do more: what it gives, and the way there and back. */
export function GuestUpgrade({ text, className }: { text: string; className?: string }) {
  const { href } = useLocation()
  return (
    <div className={cn('flex flex-wrap items-center gap-x-4 gap-y-2', className)}>
      <p className="min-w-0 flex-1 basis-52 text-sm text-muted-foreground">{text}</p>
      <Link
        to="/register"
        search={{ redirect: href }}
        className={buttonVariants({ variant: 'secondary' })}
      >
        {t.account.guest.upgrade}
      </Link>
    </div>
  )
}
