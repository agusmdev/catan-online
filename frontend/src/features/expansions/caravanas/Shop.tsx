import { ActionRow } from '@/features/game/hand/ActionRow'
import type { Play } from '@/features/game/screen/table'
import { MoveButton } from '@/features/game/trade/MoveButton'
import { ResourceSign } from '@/features/game/trade/ResourceTiles'
import { t } from '@/i18n/es'
import { RESOURCE_VALUES, type MoveExpansion, type Resource } from '@/lib/engine/contract'
import { find } from './moves'
import { caravanasOf, CHARTER_COINS, PRICE } from './rules'
import { Sign, type SignName } from './signs'

const { act, panel } = t.caravanas

interface RowProps {
  play: Play
  icon: SignName
  title: string
  about: string
  /** The button, and its whole name for screen readers. */
  action: string
  name: string
  move: MoveExpansion | undefined
  /** What the same move costs or gives now: see MoveButton. */
  terms: number
  /** Why it is not possible, when neither the price nor the moment says it. */
  reason?: string | false
}

const Row = ({ play, icon, title, about, action, name, move, terms, reason }: RowProps) => (
  <ActionRow
    picture={<Sign name={icon} className="size-7" />}
    title={title}
    action={
      <MoveButton
        variant="secondary"
        className="px-3"
        aria-label={name}
        move={move ?? null}
        terms={terms}
        busy={play.busy}
        onMove={play.send}
      >
        {action}
      </MoveButton>
    }
  >
    <p className="text-sm text-muted-foreground">{about}</p>
    {!move && reason && <p className="text-sm">{reason}</p>}
  </ActionRow>
)

/** One card of my choice from the supply, for coins or for favours. */
function CardRow({
  play,
  icon,
  title,
  price,
  have,
  found,
  name,
  reason,
}: {
  play: Play
  icon: SignName
  title: string
  price: number
  have: number
  found: { own: { resource: Resource }; move: MoveExpansion }[]
  name: (resource: Resource) => string
  reason: string
}) {
  return (
    <li className="py-2.5">
      <p className="flex items-center gap-3 font-bold">
        <Sign name={icon} className="size-7" />
        {title}
      </p>
      {/* Without enough for it the row says so, and there is nothing to press. */}
      {have < price ? (
        <p className="pl-10 text-sm font-normal">{reason}</p>
      ) : (
        <div className="mt-2 grid grid-cols-[repeat(auto-fit,minmax(2.9rem,1fr))] gap-2">
          {RESOURCE_VALUES.map(resource => (
            <MoveButton
              key={resource}
              variant="secondary"
              size="icon"
              className="h-auto min-h-touch w-full py-1"
              aria-label={name(resource)}
              move={found.find(({ own }) => own.resource === resource)?.move ?? null}
              terms={have}
              busy={play.busy}
              onMove={play.send}
            >
              <ResourceSign resource={resource} />
            </MoveButton>
          ))}
        </div>
      )}
    </li>
  )
}

/** What is bought without a place on the board. */
export function Shop({ play }: { play: Play }) {
  const { view, moves } = play
  const { seat } = view
  const table = caravanasOf(view.public)?.table
  const { phase } = view.public
  const waits = !(phase.type === 'main' && phase.turn.active === seat) && act.notNow
  switch (table?.type) {
    case 'fair': {
      const price = CHARTER_COINS[table.charters[seat]]
      return (
        <ul className="divide-y divide-line">
          {price === undefined ? (
            <li className="py-2.5 text-sm text-muted-foreground">{panel.noMoreCharters}.</li>
          ) : (
            <Row
              play={play}
              icon="charter"
              title={act.charterName}
              about={act.charterAbout(price, table.coins[seat])}
              action={act.charterShort}
              name={act.charter(price)}
              move={find(moves, 'buy_charter')[0]?.move}
              terms={price}
              reason={
                table.coins[seat] < price ? act.missingCoins(price - table.coins[seat]) : waits
              }
            />
          )}
        </ul>
      )
    }
    case 'workshops': {
      const coins = table.coins[seat]
      return (
        <ul className="divide-y divide-line">
          <CardRow
            play={play}
            icon="coin"
            title={act.cards(coins)}
            price={PRICE.cardCoins}
            have={coins}
            found={find(moves, 'buy_with_coins')}
            name={act.buyWithCoins}
            reason={act.missingCoins(PRICE.cardCoins - coins)}
          />
        </ul>
      )
    }
    case 'duel': {
      const favours = table.favours[seat]
      return (
        <ul className="divide-y divide-line">
          <Row
            play={play}
            icon="favour"
            title={act.settlers}
            about={act.settlersAbout}
            action={act.settlersShort}
            name={act.settlers}
            move={find(moves, 'call_settlers')[0]?.move}
            terms={favours}
            reason={
              favours < PRICE.settlersFavours
                ? act.missingFavours(PRICE.settlersFavours)
                : waits || act.settlersStuck
            }
          />
          <CardRow
            play={play}
            icon="gift"
            title={act.favourCards(favours)}
            price={PRICE.cardFavours}
            have={favours}
            found={find(moves, 'ask_favour')}
            name={act.askFavour}
            reason={act.missingFavours(PRICE.cardFavours - favours)}
          />
        </ul>
      )
    }
    default:
      return null
  }
}
