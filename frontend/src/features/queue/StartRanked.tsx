import { Link } from '@tanstack/react-router'
import { Scene } from '@/components/Scene'
import { buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { t } from '@/i18n/es'

const text = t.matchmaking.start

/** On the home page: the way to a ranked game, by the fire where players wait for it. */
export function StartRanked() {
  return (
    <Card>
      <div aria-hidden className="surface-hall relative h-28 overflow-clip lg:h-36">
        <Scene name="hearth" sizes="(min-width: 64rem) 20rem, 100vw" className="object-[70%_62%]" />
      </div>
      <div className="p-4 sm:p-5">
        <h2 className="text-2xl">{text.title}</h2>
        <p className="mt-1 text-muted-foreground">{text.text}</p>
        <Link
          to="/clasificatoria"
          className={buttonVariants({ variant: 'secondary', size: 'lg', className: 'mt-4 w-full' })}
        >
          {text.action}
        </Link>
      </div>
    </Card>
  )
}
