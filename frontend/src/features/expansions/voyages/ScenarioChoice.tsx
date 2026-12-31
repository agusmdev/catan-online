import { useId } from 'react'
import { Select } from '@/components/ui/select'
import { t } from '@/i18n/es'
import {
  VOYAGES_SCENARIO_VALUES,
  type VoyagesChoice,
  type VoyagesScenario,
} from '@/lib/engine/contract'
import { SCENARIOS } from './rules'

const text = t.voyages

/** The scenario of the room, with its story, its missions and its goal. */
export function ScenarioChoice({
  choice,
  onChange,
}: {
  choice: VoyagesChoice
  onChange: (choice: VoyagesChoice) => void
}) {
  const id = useId()
  const { missions, points } = SCENARIOS[choice.scenario]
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
          onChange({ ...choice, scenario: event.currentTarget.value as VoyagesScenario })
        }
      >
        {VOYAGES_SCENARIO_VALUES.map(scenario => (
          <option key={scenario} value={scenario}>
            {text.scenarios[scenario].name}
          </option>
        ))}
      </Select>
      <p id={`${id}-note`} className="mt-1 text-sm text-muted-foreground">
        {text.scenarios[choice.scenario].about} {text.missionsOf(missions)} {text.goal(points)}
      </p>
    </div>
  )
}
