import { useId } from 'react'
import { Switch } from '@/components/ui/checkbox'
import { useHydrated } from '@/hooks/useHydrated'
import { t } from '@/i18n/es'
import { sounds } from './player'
import { changeSound, useSoundSettings } from './settings'

const text = t.sound

/** What the player hears: the table, the hall, and the call when it is their turn. */
export function SoundSettings() {
  const { effects, effectsVolume, hall, hallVolume, turn } = useSoundSettings()
  const hydrated = useHydrated()
  return (
    <fieldset disabled={!hydrated} className="grid gap-4">
      <legend className="sr-only">{text.title}</legend>
      {hydrated && !sounds.canPlay && <p role="note">{text.unavailable}</p>}
      <div>
        <Switch
          label={text.effects}
          description={text.effectsHint}
          checked={effects}
          onChange={event => changeSound({ effects: event.target.checked })}
        />
        <Volume
          label={text.effectsVolume}
          value={effectsVolume}
          disabled={!effects && !turn}
          onChange={effectsVolume => changeSound({ effectsVolume })}
          // How loud it is now, once the finger lets go.
          onDone={() => sounds.sample('settlement')}
        />
      </div>
      <div className="border-t border-line pt-3">
        <Switch
          label={text.hall}
          description={text.hallHint}
          checked={hall}
          onChange={event => changeSound({ hall: event.target.checked })}
        />
        <Volume
          label={text.hallVolume}
          value={hallVolume}
          disabled={!hall}
          onChange={hallVolume => changeSound({ hallVolume })}
        />
      </div>
      <div className="border-t border-line pt-3">
        <Switch
          label={text.turn}
          description={text.turnHint}
          checked={turn}
          onChange={event => changeSound({ turn: event.target.checked })}
        />
      </div>
    </fieldset>
  )
}

function Volume({
  label,
  value,
  disabled,
  onChange,
  onDone,
}: {
  label: string
  value: number
  disabled: boolean
  onChange: (value: number) => void
  onDone?: () => void
}) {
  const id = useId()
  return (
    <div className="flex flex-wrap items-center gap-x-3">
      <label htmlFor={id} className="sr-only">
        {label}
      </label>
      <input
        id={id}
        type="range"
        min={0}
        max={100}
        step={5}
        value={value}
        disabled={disabled}
        aria-valuetext={text.volume(value)}
        onChange={event => onChange(event.target.valueAsNumber)}
        onPointerUp={onDone}
        onKeyUp={onDone}
        className="focus-ring h-touch min-w-32 flex-1 cursor-pointer touch-pan-y rounded-sm accent-gold disabled:cursor-default disabled:opacity-45"
      />
      <span aria-hidden className="min-w-12 text-right text-sm text-muted-foreground">
        {text.volume(value)}
      </span>
    </div>
  )
}
