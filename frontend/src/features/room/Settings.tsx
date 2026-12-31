import { Suspense, useId } from 'react'
import { buttonVariants } from '@/components/ui/button'
import { Card } from '@/components/ui/card'
import { Switch } from '@/components/ui/checkbox'
import { Select } from '@/components/ui/select'
import { Sheet, SheetContent, SheetTrigger } from '@/components/ui/sheet'
import { loadExpansion, OFFERED, partsOf, startOf } from '@/features/expansions/registry'
import { WithExpansion } from '@/features/expansions/WithExpansion'
import type { ExpansionType } from '@/features/expansions/parts'
import { DEFAULT_BOT_LEVEL, type RoomControls } from '@/hooks/useRooms'
import { t } from '@/i18n/es'
import type { ExpansionChoice } from '@/lib/engine/contract'
import {
  BOT_LEVEL_VALUES,
  type BotLevel,
  type Room,
  type RoomSettings,
} from '@/lib/socket/messages'
import { cn } from '@/lib/utils'
import { RoomAccess } from './RoomAccess'
import { peopleOf } from './seats'

const text = t.room.settings
const PLAYERS: readonly RoomSettings['players'][] = [3, 4, 5, 6]
/** The numbers of players that a game can have with this expansion, or without one. */
const playersOf = (expansion: RoomSettings['expansion']) =>
  (expansion && partsOf(expansion).players?.(expansion)) ?? PLAYERS

/** The number of players that a room keeps with another choice, or the nearest that it takes. */
function fitting({ players }: RoomSettings, expansion: RoomSettings['expansion']) {
  const allowed = playersOf(expansion)
  if (allowed.includes(players)) return {}
  return { players: allowed.find(value => value > players) ?? allowed[allowed.length - 1] }
}
const TIMES = [30, 60, 90, 120, 180, 300, 600]

interface SettingsProps {
  room: Room
  isHost: boolean
  controls: RoomControls
}

/** The settings. The host changes them here, and everybody reads the same words. */
export function Settings({ room, isHost, controls }: SettingsProps) {
  // The choice shows at once, and a second one builds on it.
  const settings = controls.pending?.do === 'settings' ? controls.pending.settings : room.settings
  return (
    <Card className="p-4 sm:p-5">
      <h2 className="text-2xl">{text.title}</h2>
      <p className="mt-1 text-sm text-muted-foreground">{isHost ? text.resets : text.hostOnly}</p>
      <div className="mt-4 space-y-5">
        {/* The parts of a new choice are here before the host sends it. The others wait for them. */}
        <Suspense fallback={<div className="min-h-80" />}>
          <WithExpansion type={settings.expansion?.type}>
            {isHost ? (
              <Fields
                settings={settings}
                people={peopleOf(room).length}
                onChange={part =>
                  controls.change({ do: 'settings', settings: { ...settings, ...part } })
                }
              />
            ) : (
              <Summary settings={settings} />
            )}
          </WithExpansion>
        </Suspense>
        <RoomAccess room={room} isHost={isHost} />
      </div>
    </Card>
  )
}

/** The help of the expansion that this room plays, for the host and for the others. */
function GuideButton({ choice }: { choice: ExpansionChoice }) {
  const { name, RoomGuide } = partsOf(choice)
  return (
    RoomGuide && (
      <Sheet>
        <SheetTrigger className={buttonVariants({ variant: 'secondary', size: 'sm' })}>
          {text.expansion.guide}
        </SheetTrigger>
        <SheetContent title={name}>
          <RoomGuide choice={choice} />
        </SheetContent>
      </Sheet>
    )
  )
}

function Fields({
  settings,
  people,
  onChange,
}: {
  settings: RoomSettings
  people: number
  onChange: (part: Partial<RoomSettings>) => void
}) {
  const id = useId()
  const times =
    settings.turn_seconds === null || TIMES.includes(settings.turn_seconds)
      ? TIMES
      : [...TIMES, settings.turn_seconds].sort((a, b) => a - b)
  const { expansion } = settings
  // Also the one that a room has, though it is not offered.
  const expansions = expansion ? [...new Set([...OFFERED, expansion.type])] : OFFERED
  const Options = expansion && partsOf(expansion).RoomOptions
  const allowed = playersOf(expansion)
  return (
    <>
      {expansions.length > 0 && (
        <Choice<ExpansionType | 'none'>
          label={text.expansion.label}
          note={expansion ? t[expansion.type].about : text.expansion.noneText}
          value={expansion?.type ?? 'none'}
          options={[
            { value: 'none', label: text.expansion.none },
            ...expansions.map(type => ({ value: type, label: t[type].name })),
          ]}
          // An expansion has a board of its own.
          onChange={async type => {
            if (type === 'none') return onChange({ expansion: null, ...fitting(settings, null) })
            await loadExpansion(type)
            const start = startOf(type)
            onChange({ expansion: start, board: 'variable', ...fitting(settings, start) })
          }}
        />
      )}
      {Options && (
        <Options
          choice={expansion}
          people={people}
          onChange={choice => onChange({ expansion: choice, ...fitting(settings, choice) })}
        />
      )}
      {expansion && <GuideButton choice={expansion} />}
      <Choice
        label={text.board.label}
        note={
          settings.players > 4
            ? text.board.largeText
            : settings.board === 'fixed'
              ? text.board.fixedText
              : text.board.variableText
        }
        value={settings.board}
        options={[
          { value: 'variable', label: text.board.variable },
          {
            value: 'fixed',
            label: text.board.fixed,
            disabled: settings.players > 4 || !!expansion,
          },
        ]}
        onChange={board => onChange({ board })}
      />
      <Choice
        label={text.players.label}
        note={
          allowed.length === 1
            ? text.players.exactly(allowed[0])
            : people > 3
              ? text.players.tooMany(people)
              : settings.players > 4
                ? text.players.large
                : text.players.text
        }
        value={settings.players}
        options={allowed.map(value => ({
          value,
          label: text.players.count(value),
          disabled: people > value,
        }))}
        // The large board is only laid at random (R-BIG-5).
        onChange={players => onChange(players > 4 ? { players, board: 'variable' } : { players })}
      />
      <div>
        <label htmlFor={`${id}-time`} className="text-sm font-bold">
          {text.time.label}
        </label>
        <Select
          id={`${id}-time`}
          className="mt-1"
          aria-describedby={`${id}-time-note`}
          value={settings.turn_seconds ?? ''}
          onChange={event => {
            const { value } = event.currentTarget
            onChange({ turn_seconds: value ? Number(value) : null })
          }}
        >
          {times.map(time => (
            <option key={time} value={time}>
              {text.time.value(time)}
            </option>
          ))}
          <option value="">{text.time.none}</option>
        </Select>
        <p id={`${id}-time-note`} className="mt-1 text-sm text-muted-foreground">
          {settings.turn_seconds === null ? text.time.noneText : text.time.text}
        </p>
      </div>
      <div>
        <Switch
          label={text.bots.allow}
          description={settings.bots ? text.bots.text : text.bots.off}
          checked={settings.bots !== null}
          onChange={event =>
            onChange({ bots: event.currentTarget.checked ? DEFAULT_BOT_LEVEL : null })
          }
        />
        {settings.bots && (
          <Select
            aria-label={text.bots.level}
            className="mt-1"
            value={settings.bots}
            onChange={event => onChange({ bots: event.currentTarget.value as BotLevel })}
          >
            {BOT_LEVEL_VALUES.map(level => (
              <option key={level} value={level}>
                {text.bots.levelOptions[level]}
              </option>
            ))}
          </Select>
        )}
      </div>
    </>
  )
}

interface ChoiceProps<Value extends string | number> {
  label: string
  /** About the chosen one, or why another cannot be chosen. */
  note: string
  value: Value
  options: { value: Value; label: string; disabled?: boolean }[]
  onChange: (value: Value) => void
}

/** Choices side by side, all always readable. */
function Choice<Value extends string | number>({
  label,
  note,
  value,
  options,
  onChange,
}: ChoiceProps<Value>) {
  const name = useId()
  return (
    <fieldset aria-describedby={`${name}-note`}>
      <legend className="text-sm font-bold">{label}</legend>
      <div className="mt-1 flex flex-wrap gap-2">
        {options.map(option => (
          <label
            key={option.value}
            className={cn(
              'flex min-h-touch min-w-0 flex-1 basis-28 cursor-pointer items-center justify-center rounded-md border border-line-strong bg-raised px-2 text-center leading-tight transition-[background-color,border-color] duration-press',
              'hover:border-foreground has-checked:border-foreground has-checked:bg-foreground has-checked:font-bold has-checked:text-background',
              'has-focus-visible:outline-3 has-focus-visible:outline-offset-2 has-focus-visible:outline-ring',
              'has-disabled:cursor-not-allowed has-disabled:border-line has-disabled:bg-sunken has-disabled:text-faint'
            )}
          >
            <input
              type="radio"
              name={name}
              checked={option.value === value}
              disabled={option.disabled}
              onChange={() => onChange(option.value)}
              className="sr-only"
            />
            {option.label}
          </label>
        ))}
      </div>
      <p id={`${name}-note`} className="mt-1 text-sm text-muted-foreground">
        {note}
      </p>
    </fieldset>
  )
}

function Summary({ settings }: { settings: RoomSettings }) {
  const { board, expansion, players, turn_seconds, bots } = settings
  const rows = [
    ...(expansion
      ? [
          {
            label: text.expansion.label,
            value: `${partsOf(expansion).name}: ${partsOf(expansion).summary(expansion)}`,
            note: partsOf(expansion).about,
          },
        ]
      : []),
    {
      label: text.board.label,
      value: text.board[board],
      note:
        players > 4
          ? text.board.largeText
          : board === 'fixed'
            ? text.board.fixedText
            : text.board.variableText,
    },
    { label: text.players.label, value: text.players.count(players) },
    {
      label: text.time.label,
      value: turn_seconds === null ? text.time.none : text.time.value(turn_seconds),
      note: turn_seconds === null ? text.time.noneText : text.time.text,
    },
    {
      label: text.bots.label,
      value: bots ? text.bots.summary(text.bots.levels[bots]) : text.bots.none,
      note: bots ? text.bots.text : text.bots.off,
    },
  ]
  return (
    <>
      <dl className="divide-y divide-line">
        {rows.map(({ label, value, note }) => (
          <div key={label} className="flex flex-wrap justify-between gap-x-3 py-2.5 first:pt-0">
            <dt className="text-muted-foreground">{label}</dt>
            <dd className="font-bold">{value}</dd>
            {note && <dd className="basis-full text-sm text-muted-foreground">{note}</dd>}
          </div>
        ))}
      </dl>
      {expansion && <GuideButton choice={expansion} />}
    </>
  )
}
