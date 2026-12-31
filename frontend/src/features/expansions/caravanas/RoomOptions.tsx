import { useId } from 'react'
import { Switch } from '@/components/ui/checkbox'
import { Select } from '@/components/ui/select'
import { t } from '@/i18n/es'
import {
  CARAVANAS_SCENARIO_VALUES,
  type CaravanasChoice,
  type CaravanasScenario,
  type CaravanasVariants,
} from '@/lib/engine/contract'

const text = t.caravanas

/** CF-CFG-1 and CF-CFG-3. */
const POINTS: Record<CaravanasScenario, number> = {
  open_road: 10,
  duel: 10,
  fair: 12,
  river_mills: 11,
  lanterns: 12,
  coast_fires: 12,
  workshops: 14,
}
export const pointsToWin = ({ scenario, variants }: CaravanasChoice) =>
  POINTS[scenario] + (variants.harbour_guild ? 1 : 0)

const VARIANTS = Object.keys(text.variants) as (keyof CaravanasVariants)[]
const hasVariant = (variants: CaravanasVariants) => VARIANTS.some(name => variants[name])

/** The scenario with what it is about, and the small variants that go with any of them (CF-CFG-1). */
export function RoomOptions({
  choice,
  people,
  onChange,
}: {
  choice: CaravanasChoice
  people: number
  onChange: (choice: CaravanasChoice) => void
}) {
  const id = useId()
  const { scenario, variants } = choice
  const { about } = text.scenarios[scenario]
  return (
    <div className="space-y-4">
      <div>
        <label htmlFor={id} className="text-sm font-bold">
          {text.scenario}
        </label>
        <Select
          id={id}
          className="mt-1"
          aria-describedby={`${id}-note`}
          value={scenario}
          onChange={event => {
            const next = event.currentTarget.value as CaravanasScenario
            // The open road is nothing without a variant (CF-CFG-2).
            const needs = next === 'open_road' && !hasVariant(variants)
            onChange({
              ...choice,
              scenario: next,
              variants: needs ? { ...variants, chronicles: true } : variants,
            })
          }}
        >
          {CARAVANAS_SCENARIO_VALUES.map(name => (
            <option key={name} value={name} disabled={name === 'duel' && people > 2}>
              {text.scenarios[name].name}
            </option>
          ))}
        </Select>
        <p id={`${id}-note`} className="mt-1 text-sm text-muted-foreground">
          {about} {text.goal(pointsToWin(choice))}
        </p>
      </div>
      <fieldset>
        <legend className="text-sm font-bold">{text.variant}</legend>
        {VARIANTS.map(name => {
          const next = { ...variants, [name]: !variants[name] }
          const isLast = scenario === 'open_road' && !hasVariant(next)
          return (
            <Switch
              key={name}
              label={text.variants[name].name}
              description={isLast ? text.needsVariant : text.variants[name].about}
              checked={variants[name]}
              disabled={isLast}
              onChange={() => onChange({ ...choice, variants: next })}
            />
          )
        })}
      </fieldset>
    </div>
  )
}
