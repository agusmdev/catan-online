import { useId } from 'react'
import { Select } from '@/components/ui/select'
import { t } from '@/i18n/es'
import {
  BOARD,
  MAREAS_SCENARIO_VALUES,
  type MareasChoice,
  type MareasScenario,
} from '@/lib/engine/contract'

const text = t.mareas
/** R-MAR-1. The view of a game brings its own; a room has none yet. */
const MAREAS_POINTS = BOARD.mareas.points_to_win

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
        {text.scenarios[choice.scenario].about} {text.scenarios[choice.scenario].goal}{' '}
        {text.toWin(MAREAS_POINTS[choice.scenario])}
      </p>
    </div>
  )
}
