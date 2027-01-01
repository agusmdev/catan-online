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
import { t } from '@/i18n/es'
import { cn } from '@/lib/utils'
import type { LegalMoves, Move, PlayableCard, Resource } from '@/lib/engine/contract'
import { NewsLine } from '../news'
import { CardPicture } from './art'
import { CardPicker } from './CardPicker'
import { inventionMoves, monopolyMoves } from './hand-state'
import { countOf, mapResources, NO_RESOURCES, sameResources, totalOf } from './resources'

interface PlayCardDialogProps {
  card: PlayableCard
  legal: LegalMoves
  roadsLeft: number
  busy: boolean
  onPlay: (move: Move) => void
  onClose: () => void
}

function MonopolyChoice({
  legal,
  value,
  onChange,
}: {
  legal: LegalMoves
  value: Resource | null
  onChange: (resource: Resource) => void
}) {
  return (
    <fieldset>
      <legend className="mb-3">{t.hand.play.monopoly}</legend>
      <div className="grid max-w-104 grid-cols-[repeat(auto-fit,minmax(3.1rem,1fr))] gap-1.5 sm:gap-2">
        {monopolyMoves(legal).map(({ resource }) => (
          <label key={resource} className="block cursor-pointer">
            <input
              type="radio"
              name="monopoly"
              aria-label={t.game.resource[resource]}
              checked={value === resource}
              onChange={() => onChange(resource)}
              className="peer sr-only"
            />
            <span
              className={cn(
                'mx-auto block max-w-[80px] rounded-md outline-3 outline-transparent transition-transform duration-press ease-out',
                'peer-checked:-translate-y-1 peer-checked:outline-gold',
                'peer-focus-visible:outline-ring'
              )}
            >
              <CardPicture card={resource} />
            </span>
            <span aria-hidden className="mt-1 block text-center text-sm tracking-tight">
              {t.game.resource[resource]}
            </span>
          </label>
        ))}
      </div>
    </fieldset>
  )
}

/** The last step before a card is spent, with the choice that Invention and Monopoly need. */
export function PlayCardDialog({
  card,
  legal,
  roadsLeft,
  busy,
  onPlay,
  onClose,
}: PlayCardDialogProps) {
  const text = t.hand.play
  const [cards, setCards] = useState(NO_RESOURCES)
  const [resource, setResource] = useState<Resource | null>(null)

  // The engine lists every set that can be taken: all have the same size.
  const inventions = inventionMoves(legal)
  const needed = inventions[0] ? totalOf(inventions[0].cards) : 0
  const takeable = mapResources(code =>
    Math.max(0, ...inventions.map(({ cards }) => countOf(cards, code)))
  )

  const move = ((): Move | null => {
    switch (card) {
      case 'knight':
        return { type: 'play_knight' }
      case 'road_building':
        return { type: 'play_road_building' }
      case 'year_of_plenty':
        return inventions.find(option => sameResources(option.cards, cards)) ?? null
      case 'monopoly':
        return resource && { type: 'play_monopoly', resource }
    }
  })()

  const inventionNote =
    needed === 0 ? text.invention.empty : needed === 1 ? text.invention.short : null
  const roadNote = roadsLeft === 0 ? text.noRoads : roadsLeft === 1 ? text.oneRoad : null
  const note = {
    knight: null,
    road_building: roadNote,
    year_of_plenty: inventionNote,
    monopoly: null,
  }[card]

  return (
    <Dialog open onOpenChange={open => !open && onClose()}>
      {/* On a phone on its side the choice goes beside the card, so that the button is in view. */}
      <DialogContent className="grid-cols-[minmax(0,1fr)] short:sm:max-w-3xl short:sm:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)] short:sm:grid-rows-[auto_1fr] short:sm:gap-x-6 short:gap-y-3 short:sm:p-4">
        <div className="flex flex-wrap items-start gap-4">
          <span className="w-[80px] shrink-0 sm:w-[96px] short:w-[72px]">
            <CardPicture card={card} />
          </span>
          <DialogHeader className="min-w-0 flex-1 basis-40 pr-[40px]">
            <DialogTitle>{text.title(card)}</DialogTitle>
            <DialogDescription>
              {t.hand.development.effect[card]} {text.spent}
            </DialogDescription>
          </DialogHeader>
        </div>
        <div className="grid gap-3 empty:hidden short:sm:col-start-2 short:sm:row-span-2 short:sm:row-start-1 short:sm:pt-10">
          {note && <p className="text-link">{note}</p>}
          {card === 'year_of_plenty' && needed > 0 && (
            <CardPicker
              label={text.invention.choose(needed)}
              available={takeable}
              value={cards}
              onChange={setCards}
              total={needed}
              hideAvailable
            />
          )}
          {card === 'monopoly' && (
            <MonopolyChoice legal={legal} value={resource} onChange={setResource} />
          )}
        </div>
        <DialogFooter className="sticks-low -mb-5 self-end bg-background pt-1 pb-5 [--sticks-at:-1.25rem] sm:-mb-6 sm:pb-6 sm:[--sticks-at:-1.5rem] short:-mb-4 short:pb-4 short:[--sticks-at:-1rem]">
          <NewsLine className="sm:mr-auto sm:self-center" />
          <Button variant="ghost" onClick={onClose}>
            {text.cancel}
          </Button>
          <Button disabled={busy || !move} onClick={() => move && onPlay(move)}>
            {t.hand.development.playNamed(card)}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
