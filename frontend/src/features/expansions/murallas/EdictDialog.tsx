import { useState } from 'react'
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
import { Choice } from '@/features/game/trade/SupplyTrade'
import {
  GOOD_VALUES,
  type CardKind,
  type MurallasCard,
  type MurallasEdict,
} from '@/lib/engine/contract'
import { murallasOf, type OwnMove } from './facts'
import { RULES } from './rules'
import { EdictPicture } from './signs'
import { words } from './texts'

const ask = words.board.dialog

interface Option {
  move: OwnMove
  edict: MurallasEdict
}
interface ChoiceProps {
  play: Play
  options: Option[]
  onChange: (move: OwnMove | null) => void
}

/** Two goods, the same or different (R-CARD-7). */
function Feast({ options, onChange }: ChoiceProps) {
  const [cards, setCards] = useState(NO_RESOURCES)
  const pairs = options.flatMap(({ edict, move }) =>
    edict.type === 'town_feast' ? [{ cards: edict.cards, move }] : []
  )
  const inPair = (pair: readonly CardKind[], kind: CardKind) =>
    pair.filter(card => card === kind).length
  // Only what makes a pair with the good that is chosen already: not every pair does something.
  const open = pairs.filter(pair =>
    GOOD_VALUES.every(good => inPair(pair.cards, good) >= countOf(cards, good))
  )
  const most = mapResources(kind => Math.max(0, ...open.map(pair => inPair(pair.cards, kind))))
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

/** One or two days back or forward (R-CARD-12). */
function Scouts({ play, options, onChange }: ChoiceProps) {
  const [chosen, setChosen] = useState<string | null>(null)
  const day = murallasOf(play.view.public)?.raid.day ?? 0
  const ways = options.flatMap(({ edict, move }) => {
    if (edict.type !== 'scouts') return []
    const { way, days } = edict
    const wanted = way === 'back' ? day - days : day + days
    const end = Math.min(Math.max(wanted, 0), RULES.attackDay - 1)
    // Two days with only one left are the same as one: that is offered already.
    return end === wanted ? [{ way, days, end, key: `${way}${days}`, move }] : []
  })
  return (
    <Choice
      legend={ask.way}
      name="scouts-way"
      className="grid-cols-[repeat(auto-fit,minmax(8.5rem,1fr))]"
      value={chosen}
      onChange={key => {
        setChosen(key)
        onChange(ways.find(way => way.key === key)?.move ?? null)
      }}
      options={ways.map(({ key, way, days, end }) => {
        const name = ask[way](days)
        const reaches = ask.reaches(end)
        return {
          value: key,
          label: `${name}. ${reaches}`,
          disabled: false,
          content: (
            <>
              <span className="text-center leading-tight font-bold">{name}</span>
              <span className="text-center text-xs text-muted-foreground">{reaches}</span>
            </>
          ),
        }
      })}
    />
  )
}

const CHOICES: Partial<Record<MurallasCard, React.ComponentType<ChoiceProps>>> = {
  town_feast: Feast,
  scouts: Scouts,
}
/** Whether an edict needs something that is no place of the board. */
export const isAsking = (card: MurallasCard) => card in CHOICES

/** What an edict needs, before it is proclaimed. */
export function EdictDialog({
  card,
  play,
  options,
  onClose,
}: {
  card: MurallasCard
  play: Play
  options: Option[]
  onClose: () => void
}) {
  const [move, setMove] = useState<OwnMove | null>(null)
  const Choices = CHOICES[card]
  return (
    <Dialog open onOpenChange={open => !open && onClose()}>
      <DialogContent className="grid-cols-[minmax(0,1fr)]">
        <div className="flex flex-wrap items-start gap-4">
          <span className="w-[72px] shrink-0 sm:w-[96px] short:w-[56px]">
            <EdictPicture card={card} />
          </span>
          <DialogHeader className="min-w-0 flex-1 basis-40 pr-[40px]">
            <DialogTitle>{ask.title(card)}</DialogTitle>
            <DialogDescription>{words.effect[card]}</DialogDescription>
          </DialogHeader>
        </div>
        {Choices && <Choices play={play} options={options} onChange={setMove} />}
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
            {words.board.proclaim}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
