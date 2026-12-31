import { useState } from 'react'
import { Crest } from '@/components/Crest'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { NewsLine } from '@/features/game/news'
import { CardPicker } from '@/features/game/hand/CardPicker'
import { countOf, mapResources, NO_RESOURCES, totalOf } from '@/features/game/hand/resources'
import type { Play } from '@/features/game/screen/table'
import { ResourceSign, tilesFor } from '@/features/game/trade/ResourceTiles'
import { Choice } from '@/features/game/trade/SupplyTrade'
import { t } from '@/i18n/es'
import {
  CARD_KIND_VALUES,
  GOOD_VALUES,
  type CardKind,
  type MurallasAction,
  type MurallasActionCard,
  type MurallasWay,
  type Seat,
} from '@/lib/engine/contract'
import { branchOf, findMoves, GOOD_OF, murallasOf, ownMoves, type OwnMove } from './facts'
import { ActionPicture } from './signs'
import { RULES } from './rules'
import { words } from './texts'

const text = words.hand
const ask = text.dialog

interface Option {
  move: OwnMove
  action: MurallasAction
}
interface ChoiceProps {
  play: Play
  options: Option[]
  onChange: (move: OwnMove | null) => void
}

const kindTile = (kind: CardKind, note?: string) => (
  <>
    <ResourceSign resource={kind} />
    <span className="text-xs tracking-tight">{t.game.resource[kind]}</span>
    {note && <span className="text-xs text-muted-foreground">{note}</span>}
  </>
)

/** Whom, what for, and what in return (R-CARD-8). Each choice leaves only what the rules allow with it. */
function Barter({ play, options, onChange }: ChoiceProps) {
  const all = options.flatMap(({ action, move }) =>
    action.type === 'forced_barter' ? [{ action, move }] : []
  )
  const [seat, setSeat] = useState<Seat | null>(null)
  const [get, setGet] = useState<CardKind | null>(null)
  const [give, setGive] = useState<CardKind | null>(null)
  const seats = [...new Set(all.map(({ action }) => action.seat))]
  const whom = seat ?? (seats.length === 1 ? seats[0] : null)
  const choose = (next: { seat?: Seat; get?: CardKind; give?: CardKind }) => {
    const wanted = { seat: whom, get, give, ...next }
    // The same kind cannot be on both sides: the last choice counts.
    if (next.get && next.get === wanted.give) wanted.give = null
    if (next.give && next.give === wanted.get) wanted.get = null
    setSeat(wanted.seat)
    setGet(wanted.get)
    setGive(wanted.give)
    onChange(
      all.find(
        ({ action }) =>
          action.seat === wanted.seat && action.get === wanted.get && action.give === wanted.give
      )?.move ?? null
    )
  }
  const has = (key: 'get' | 'give', kind: CardKind) =>
    all.some(({ action }) => action[key] === kind)
  const { players } = play.view.public
  return (
    <div className="grid gap-3">
      <Choice
        legend={ask.rival}
        name="barter-seat"
        className="grid-cols-[repeat(auto-fit,minmax(7.5rem,1fr))]"
        value={whom}
        onChange={value => choose({ seat: value })}
        options={seats.map(value => ({
          value,
          label: ask.rivalCards(play.names[value], players[value].resource_cards),
          disabled: false,
          content: (
            <span className="flex min-w-0 items-center gap-2 px-1">
              <Crest seal colour={players[value].colour} className="h-6 shrink-0" />
              <span className="min-w-0 text-left leading-tight">
                <span className="block text-sm font-bold wrap-anywhere">{play.names[value]}</span>
                <span className="block text-xs text-muted-foreground">
                  {t.robber.steal.cards(players[value].resource_cards)}
                </span>
              </span>
            </span>
          ),
        }))}
      />
      <Choice
        legend={ask.want}
        name="barter-get"
        className={tilesFor(CARD_KIND_VALUES)}
        value={get}
        onChange={value => choose({ get: value })}
        options={CARD_KIND_VALUES.map(kind => ({
          value: kind,
          label: t.game.resource[kind],
          disabled: !has('get', kind),
          content: kindTile(kind),
        }))}
      />
      <Choice
        legend={ask.give}
        name="barter-give"
        className={tilesFor(CARD_KIND_VALUES)}
        value={give}
        onChange={value => choose({ give: value })}
        options={CARD_KIND_VALUES.map(kind => {
          const held = t.trade.supply.held(countOf(play.view.own.resources, kind))
          return {
            value: kind,
            label: `${t.game.resource[kind]}. ${held}`,
            disabled: !has('give', kind),
            content: kindTile(kind, held),
          }
        })}
      />
      <p role="status" className="min-h-10 text-sm text-pretty text-muted-foreground">
        {whom !== null && get && give && ask.barter(play.names[whom], get, give)}
      </p>
    </div>
  )
}

/** Two goods, the same or different (R-CARD-9). */
function Feast({ options, onChange }: ChoiceProps) {
  const [cards, setCards] = useState(NO_RESOURCES)
  const pairs = options.flatMap(({ action, move }) =>
    action.type === 'town_feast' ? [{ cards: action.cards, move }] : []
  )
  const most = mapResources(kind =>
    Math.max(0, ...pairs.map(pair => pair.cards.filter(card => card === kind).length))
  )
  return (
    <CardPicker
      label={ask.feast}
      kinds={GOOD_VALUES}
      available={most}
      value={cards}
      total={2}
      hideAvailable
      onChange={next => {
        setCards(next)
        const chosen = GOOD_VALUES.flatMap(good =>
          Array.from({ length: countOf(next, good) }, () => good)
        )
        const pair = pairs.find(other => other.cards.join() === chosen.join())
        onChange((totalOf(next) === 2 && pair?.move) || null)
      }}
    />
  )
}

/** Two days back or forward (R-CARD-14). */
function Scouts({ play, options, onChange }: ChoiceProps) {
  const [way, setWay] = useState<MurallasWay | null>(null)
  const day = murallasOf(play.view.public)?.raid.day ?? 0
  const found = (value: MurallasWay) =>
    options.find(({ action }) => action.type === 'scouts' && action.direction === value)
  return (
    <Choice
      legend={ask.way}
      name="scouts-way"
      className="grid-cols-[repeat(auto-fit,minmax(8.5rem,1fr))]"
      value={way}
      onChange={value => {
        setWay(value)
        onChange(found(value)?.move ?? null)
      }}
      options={(['back', 'forward'] as const).map(value => {
        const reaches = ask.reaches(
          value === 'back'
            ? Math.max(0, day - RULES.scoutDays)
            : Math.min(RULES.attackDay - 1, day + RULES.scoutDays)
        )
        return {
          value,
          label: `${ask[value]}. ${reaches}`,
          disabled: !found(value),
          content: (
            <>
              <span className="text-center leading-tight font-bold">{ask[value]}</span>
              <span className="text-center text-xs text-muted-foreground">{reaches}</span>
            </>
          ),
        }
      })}
    />
  )
}

const CHOICES: Partial<Record<MurallasActionCard, React.ComponentType<ChoiceProps>>> = {
  forced_barter: Barter,
  town_feast: Feast,
  scouts: Scouts,
}

/** The last step before an action card is spent or sold, with what it needs that is no place. */
export function ActionDialog({
  card,
  to,
  play,
  onClose,
}: {
  card: MurallasActionCard
  to: 'play' | 'sell'
  play: Play
  onClose: () => void
}) {
  const moves = ownMoves(play.legal?.expansion)
  const Choices = to === 'play' ? CHOICES[card] : undefined
  const options = findMoves(moves, 'play_action').flatMap(({ own, move }) =>
    own.action.type === card ? [{ action: own.action, move }] : []
  )
  const sale = findMoves(moves, 'sell_action').find(({ own }) => own.card === card)?.move
  const [chosen, setChosen] = useState<OwnMove | null>(null)
  const move = to === 'sell' ? sale : Choices ? chosen : options[0]?.move
  return (
    <Dialog open onOpenChange={open => !open && onClose()}>
      <DialogContent className="grid-cols-[minmax(0,1fr)]">
        <div className="flex flex-wrap items-start gap-4">
          <span className="w-[80px] shrink-0 sm:w-[96px] short:w-[64px]">
            <ActionPicture card={card} />
          </span>
          <DialogHeader className="min-w-0 flex-1 basis-40 pr-[40px]">
            <DialogTitle>{ask[to](card)}</DialogTitle>
            <DialogDescription>
              {to === 'sell' ? ask.sale(GOOD_OF[branchOf(card)]) : words.effect[card]}
            </DialogDescription>
          </DialogHeader>
        </div>
        {Choices && <Choices play={play} options={options} onChange={setChosen} />}
        <DialogFooter className="sticks-low -mb-5 self-end bg-background pt-1 pb-5 [--sticks-at:-1.25rem] sm:-mb-6 sm:pb-6 sm:[--sticks-at:-1.5rem]">
          <NewsLine className="sm:mr-auto sm:self-center" />
          <Button variant="ghost" onClick={onClose}>
            {ask.cancel}
          </Button>
          <Button
            disabled={play.busy || !move}
            onClick={() => {
              if (!move) return
              onClose()
              play.send(move)
            }}
          >
            {to === 'sell' ? text.sellNamed(card) : text.playNamed(card)}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
