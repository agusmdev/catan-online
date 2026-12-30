import { Tabs } from '@/components/ui/tabs'
import { t } from '@/i18n/es'
import type { Move, SeatView } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import { isPartnerPart } from '../status/partner'
import { OfferForm } from './OfferForm'
import { SupplyTrade } from './SupplyTrade'
import { mainPhase } from './trade-state'

const text = t.trade

interface TradePanelProps {
  view: SeatView
  /** By seat, from `seatNames`. */
  names: string[]
  legal: LegalLookup | null
  busy: boolean
  onMove: (move: Move) => void
  /** An offer or a proposal went out: close the sheet and look at the answers. */
  onSent?: () => void
}

/** Why nobody can trade at this moment, or null. */
function closedReason({ seat, own, public: view }: SeatView, legal: LegalLookup | null) {
  const { phase } = view
  switch (phase.type) {
    case 'first_player':
      return text.closed.first
    case 'setup_settlement':
    case 'setup_road':
      return text.closed.setup
    case 'roll':
      return text.closed.roll
    case 'finished':
      return text.closed.finished
    case 'main':
      if (!legal) return text.closed.noRules
      // The partner has the bank to trade with, and nobody else trades (R-BIG-9, R-BIG-10).
      if (isPartnerPart(view)) return phase.turn.active === seat ? null : text.closed.partner
      if (legal.offerTrade || legal.proposeTrade) return null
      return phase.turn.active !== seat && Object.values(own.resources).every(count => !count)
        ? text.closed.noCards
        : text.closed.pending
    default:
      return text.closed.pending
  }
}

/**
 * Everything I can start: an offer or a proposal, and trades with the supply. For the sheet of
 * "Comerciar" or the `task` place of `HandPanel`. Size: from 17rem wide, as high as it needs.
 */
export function TradePanel({ view, names, legal, busy, onMove, onSent }: TradePanelProps) {
  const phase = mainPhase(view)
  const reason = closedReason(view, legal)
  if (!reason && legal && isPartnerPart(view.public))
    return <SupplyTrade {...{ view, legal, busy, onMove }} />
  if (reason || !phase || !legal) return <p className="pb-2 text-muted-foreground">{reason}</p>

  const players = (
    <OfferForm
      key={phase.turn.number}
      {...{ view, phase, names, legal, busy }}
      onMove={move => {
        onMove(move)
        onSent?.()
      }}
    />
  )
  if (!legal.offerTrade) return players
  return (
    <Tabs
      label={text.title}
      items={[
        { value: 'players', label: text.tabs.players, content: players },
        {
          value: 'supply',
          label: text.tabs.supply,
          content: <SupplyTrade {...{ view, legal, busy, onMove }} />,
        },
      ]}
    />
  )
}
