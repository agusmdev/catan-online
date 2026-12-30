import { ArrowLeftIcon, XIcon } from 'lucide-react'
import type { Colour, Resource } from '@/lib/engine/contract'
import { Crest } from '@/components/Crest'
import { Icon } from '@/components/Icon'
import { ResourceChip } from '@/components/ResourceChip'
import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'

type Amounts = Partial<Record<Resource, number>>

interface TradeOfferRowProps {
  from: { name: string; colour: Colour }
  /** What you give and what you receive, from your side. */
  give: Amounts
  receive: Amounts
  /** Resources you do not have enough of: you cannot accept. */
  missing?: Resource[]
  /** 'open': you can answer. The others show the answer. */
  state?: 'open' | 'accepted' | 'rejected'
  busy?: boolean
  onAccept: () => void
  onReject: () => void
  className?: string
}

function Side({
  title,
  amounts,
  missing = [],
}: {
  title: string
  amounts: Amounts
  missing?: Resource[]
}) {
  const entries = Object.entries(amounts) as [Resource, number][]
  return (
    <div className="min-w-0">
      <p className="text-sm font-bold">{title}</p>
      <div className="flex flex-wrap gap-x-1.5">
        {entries.map(([resource, count]) => (
          <ResourceChip
            key={resource}
            resource={resource}
            count={count}
            missing={missing.includes(resource)}
          />
        ))}
      </div>
    </div>
  )
}

/** An offer from another player, read from your side: what you receive, what you give. */
export function TradeOfferRow({
  from,
  give,
  receive,
  missing = [],
  state = 'open',
  busy = false,
  onAccept,
  onReject,
  className,
}: TradeOfferRowProps) {
  const { parts } = t.design
  return (
    <article aria-label={parts.offerFrom(from.name)} className={cn('py-3', className)}>
      <p className="flex items-center gap-2 font-bold">
        <Crest seal colour={from.colour} className="h-6" />
        <span className="min-w-0">{parts.offerFrom(from.name)}</span>
      </p>
      <div className="mt-2 flex flex-wrap items-end gap-x-3 gap-y-1">
        <Side title={parts.youReceive} amounts={receive} />
        <ArrowLeftIcon aria-hidden className="mb-1.5 size-5 shrink-0 text-muted-foreground" />
        <Side title={parts.youGive} amounts={give} missing={missing} />
      </div>
      {state === 'open' ? (
        <div className="mt-2.5 flex flex-wrap gap-2 *:flex-1">
          <Button variant="ghost" onClick={onReject} disabled={busy}>
            <XIcon aria-hidden />
            {parts.reject}
          </Button>
          <Button
            variant="secondary"
            onClick={onAccept}
            loading={busy}
            disabled={missing.length > 0}
          >
            <Icon name="ready" />
            {parts.accept}
          </Button>
        </div>
      ) : (
        <p
          className={cn(
            'mt-2 flex items-center gap-1.5 font-bold [&_svg]:size-5',
            state === 'accepted' ? 'text-success' : 'text-link'
          )}
        >
          {state === 'accepted' ? <Icon name="ready" /> : <XIcon aria-hidden />}
          {state === 'accepted' ? parts.accepted : parts.rejected}
        </p>
      )}
      {state === 'open' && missing.length > 0 && (
        <p className="mt-1.5 text-sm text-link">{parts.notEnough(missing)}</p>
      )}
    </article>
  )
}
