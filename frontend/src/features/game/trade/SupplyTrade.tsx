import { Button } from '@/components/ui/button'
import { t } from '@/i18n/es'
import type { CardKind, Move, SeatView } from '@/lib/engine/contract'
import type { LegalLookup } from '@/lib/engine/legal-lookup'
import { cn } from '@/lib/utils'
import { useDraft } from '../drafts'
import { cardPartsOf, kindsOf } from '../hand/kinds'
import { bestRate, countOf, levelOf, ratesOf } from '../hand/resources'
import { tilesFor, ResourceSign, tileClass } from './ResourceTiles'

const text = t.trade.supply

interface ChoiceProps<Value extends string | number> {
  legend: string
  name: string
  options: {
    value: Value
    label: string
    disabled: boolean
    content: React.ReactNode
  }[]
  value: Value | null
  onChange: (value: Value) => void
  className?: string
  /** Where the whole group goes. */
  place?: string
}

/** One of a few, as tiles. Real radio buttons: the arrows move, a screen reader counts them. */
export function Choice<Value extends string | number>({
  legend,
  name,
  options,
  value,
  onChange,
  className,
  place,
}: ChoiceProps<Value>) {
  return (
    <fieldset className={cn('min-w-0', place)}>
      <legend className="mb-1 font-bold">{legend}</legend>
      <div className={cn('grid gap-1.5', className)}>
        {options.map(option => (
          <label
            key={option.value}
            className={cn('relative', !option.disabled && 'cursor-pointer')}
          >
            <input
              type="radio"
              name={name}
              aria-label={option.label}
              checked={option.value === value}
              disabled={option.disabled}
              onChange={() => onChange(option.value)}
              className="peer sr-only"
            />
            <span
              className={cn(
                tileClass,
                'h-full peer-checked:border-gold peer-checked:outline-2 peer-checked:-outline-offset-2 peer-checked:outline-gold peer-checked:outline-solid peer-focus-visible:outline-3 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-ring',
                option.disabled
                  ? 'border-line bg-transparent text-muted-foreground'
                  : 'hover:border-foreground'
              )}
            >
              {option.content}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}

interface SupplyTradeProps {
  view: SeatView
  legal: LegalLookup
  busy: boolean
  onMove: (move: Move) => void
}

/**
 * Cards for the supply's (R-TRADE-8 to R-TRADE-12). The best rate is chosen beforehand and any
 * other the player is entitled to stays open (O-MOVE-6). It stays after a trade: more is another one.
 */
export function SupplyTrade({ view, legal, busy, onMove }: SupplyTradeProps) {
  const [wantedGive, setGive] = useDraft<CardKind | null>('supply-give', () => null)
  const [wantedGet, setGet] = useDraft<CardKind | null>('supply-get', () => null)
  const [wantedRate, setRate] = useDraft<number | null>('supply-rate', () => null)
  const hand = view.own.resources
  const { supply, players } = view.public
  const rates = players[view.seat].rates
  const trades = legal.supplyTrades
  const kinds = kindsOf(view.public)
  const { rateNote, tradeGives } = cardPartsOf(view.public)

  const givable = kinds.filter(resource => trades.some(({ give }) => give === resource))
  const give = givable.find(one => one === wantedGive) ?? (givable.length === 1 ? givable[0] : null)
  const possible = trades.filter(trade => trade.give === give)
  const payable = [...new Set(possible.map(({ rate }) => rate))].sort((a, b) => a - b)
  const rate = payable.find(one => one === wantedRate) ?? payable[0] ?? null
  const atRate = possible.filter(trade => trade.rate === rate)
  const move = atRate.find(({ get }) => get === wantedGet) ?? null

  if (givable.length === 0) {
    // A 2:1 port counts for its own resource only (R-TRADE-10).
    const anyRate = Math.max(...kinds.map(kind => bestRate(rates, kind)))
    const special = kinds
      .map(kind => ({ kind, rate: bestRate(rates, kind) }))
      .filter(({ rate: best }) => best < anyRate)
    return <p className="text-muted-foreground">{text.nothing(anyRate, special)}</p>
  }
  return (
    <div className="grid gap-4 [@media(max-height:500px)]:sm:grid-cols-2 [@media(max-height:500px)]:sm:items-start [@media(max-height:500px)]:sm:gap-x-6">
      <Choice
        legend={text.give}
        name="supply-give"
        className={tilesFor(kinds)}
        value={give}
        onChange={resource => {
          setGive(resource)
          setRate(null)
        }}
        options={kinds.map(resource => {
          const best = bestRate(rates, resource)
          const disabled = !givable.includes(resource)
          return {
            value: resource,
            label: text.giveOption(resource, countOf(hand, resource), best),
            disabled,
            content: (
              <>
                <ResourceSign resource={resource} className={cn(disabled && 'opacity-45')} />
                <span className="text-xs tracking-tight">{t.game.resource[resource]}</span>
                <span className="text-xs text-muted-foreground">
                  {text.held(countOf(hand, resource))}
                </span>
                <span className={cn('text-sm', best < 4 && 'font-bold text-success')}>
                  {text.ratio(best)}
                </span>
              </>
            ),
          }
        })}
      />
      <Choice
        legend={text.receive}
        name="supply-get"
        place="[@media(max-height:500px)]:sm:col-start-2 [@media(max-height:500px)]:sm:row-start-1"
        className={tilesFor(kinds)}
        value={move ? wantedGet : null}
        onChange={setGet}
        options={kinds.map(resource => {
          const level = levelOf(supply, resource)
          const disabled = give
            ? !atRate.some(({ get }) => get === resource)
            : !trades.some(({ get }) => get === resource)
          return {
            value: resource,
            label: text.getOption(resource, level),
            disabled,
            content: (
              <>
                <ResourceSign resource={resource} className={cn(disabled && 'opacity-45')} />
                <span className="text-xs tracking-tight">{t.game.resource[resource]}</span>
                {level !== 'two_or_more' && (
                  <span className="text-xs font-bold text-link">{text.left[level]}</span>
                )}
              </>
            ),
          }
        })}
      />
      {/* With one rate there is nothing to choose, and the tile above says it. */}
      {give && ratesOf(rates, give).length > 1 && (
        <Choice
          legend={text.rate}
          name="supply-rate"
          className="grid-cols-[repeat(auto-fit,minmax(5.5rem,1fr))]"
          value={rate}
          onChange={setRate}
          options={ratesOf(rates, give).map(option => {
            const canPay = payable.some(one => one === option)
            const why = rateNote?.(view.public, view.seat, give, option) ?? text.why(option, give)
            return {
              value: option,
              label: text.option(option, why, canPay),
              disabled: !canPay,
              content: (
                <>
                  <span className="font-bold">{text.ratio(option)}</span>
                  <span className="text-center text-xs text-muted-foreground">{why}</span>
                </>
              ),
            }
          })}
        />
      )}
      <div className="sticks-low -mb-4 [@media(max-height:500px)]:sm:col-span-2 bg-background pt-1 pb-4">
        <Button
          className="h-auto min-h-touch w-full py-2 whitespace-normal"
          disabled={!move}
          loading={busy}
          onClick={() => move && onMove(move)}
        >
          {move
            ? text.swapFor(
                { [move.give]: move.rate },
                { [move.get]: tradeGives?.(view.public, move.get) ?? 1 }
              )
            : text.choose}
        </Button>
      </div>
    </div>
  )
}
