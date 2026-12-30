import { Link } from '@tanstack/react-router'
import { buttonVariants } from '@/components/ui/button'
import { t } from '@/i18n/es'

const text = t.ranking.guest

/** A guest has no rating. This says why, and how to get one. */
export function GuestInvitation({ redirect }: { redirect: string }) {
  return (
    <>
      <h2 className="text-2xl text-balance">{text.title}</h2>
      <p className="mt-1 text-muted-foreground">{text.text}</p>
      <Link
        to="/register"
        search={{ redirect }}
        className={buttonVariants({ className: 'mt-4 w-full' })}
      >
        {text.action}
      </Link>
    </>
  )
}
