import { useId } from 'react'
import { Select } from '@/components/ui/select'
import { t } from '@/i18n/es'
import {
  MAREAS_SCENARIO_VALUES,
  type MareasChoice,
  type MareasScenario,
} from '@/lib/engine/contract'

const text = t.mareas

/** The scenario of the room, with what it is about. */
export function ScenarioChoice({
  choice,
  onChange,
}: {
  choice: MareasChoice
  onChange: (choice: MareasChoice) => void
}) {
  const id = useId()
  return (
    <div>
      <label htmlFor={id} className="text-sm font-bold">
        {text.scenario}
      </label>
      <Select
        id={id}
        className="mt-1"
        aria-describedby={`${id}-note`}
        value={choice.scenario}
        onChange={event =>
          onChange({ ...choice, scenario: event.currentTarget.value as MareasScenario })
        }
      >
        {MAREAS_SCENARIO_VALUES.map(scenario => (
          <option key={scenario} value={scenario}>
            {text.scenarios[scenario].name}
          </option>
        ))}
      </Select>
      <p id={`${id}-note`} className="mt-1 text-sm text-muted-foreground">
        {text.scenarios[choice.scenario].about}
      </p>
    </div>
  )
}
