import { useId } from 'react'
import { BanIcon } from 'lucide-react'
import { Crest } from '@/components/Crest'
import { t } from '@/i18n/es'
import type { Colour } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import type { ColourChoice } from './seats'

const text = t.room.colour
/** The seat of a player without a colour leads here. */
export const COLOUR_PICKER = 'tu-color'

interface ColourPickerProps {
  value: Colour | null
  choices: ColourChoice[]
  onChange: (colour: Colour) => void
}

/** The shields of this game. One that cannot be chosen says why in words, under the row. */
export function ColourPicker({ value, choices, onChange }: ColourPickerProps) {
  const name = useId()
  const taken = choices.flatMap(({ colour, owner }) =>
    owner ? [text.takenItem(owner.name, text.names[colour])] : []
  )
  const notes = [
    ...(value ? [] : [text.none]),
    ...(taken.length ? [text.taken(taken)] : []),
    ...(choices.some(({ unused }) => unused) ? [text.noWhite] : []),
  ]
  return (
    <fieldset id={COLOUR_PICKER} aria-describedby={`${name}-notes`}>
      <legend className="text-sm font-bold">
        {text.title}
        {value && <span className="font-normal text-muted-foreground"> {text.names[value]}</span>}
      </legend>
      <div className="mt-2 flex flex-wrap gap-2">
        {choices.map(({ colour, owner, unused }) => (
          <label
            key={colour}
            className={cn(
              'relative grid size-[52px] cursor-pointer place-items-center rounded-md border border-line-strong bg-raised transition-[background-color,border-color,transform] duration-press ease-out',
              'hover:border-foreground has-checked:border-2 has-checked:border-foreground has-checked:bg-sunken motion-safe:active:scale-[0.97]',
              'has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring',
              'has-disabled:cursor-not-allowed has-disabled:border-dashed has-disabled:border-line has-disabled:bg-transparent'
            )}
          >
            <input
              type="radio"
              name={name}
              value={colour}
              checked={value === colour}
              disabled={owner !== null || unused}
              onChange={() => onChange(colour)}
              aria-label={owner ? text.takenBy(text.names[colour], owner.name) : text.names[colour]}
              className="sr-only"
            />
            <Crest colour={colour} className={cn('h-[32px]', (owner || unused) && 'opacity-40')} />
            {(owner || unused) && (
              <BanIcon
                aria-hidden
                className="absolute -top-1 -right-1 size-5 rounded-full bg-background text-muted-foreground"
              />
            )}
          </label>
        ))}
      </div>
      <div id={`${name}-notes`} className="mt-2 text-sm text-muted-foreground">
        {notes.map(note => (
          <p key={note}>{note}</p>
        ))}
      </div>
    </fieldset>
  )
}
