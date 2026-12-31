import { t } from '@/i18n/es'
import {
  CHRONICLE_EVENT_VALUES,
  type CaravanasChoice,
  type CaravanasVariants,
  type PublicView,
} from '@/lib/engine/contract'
import { pointsToWin, caravanasOf } from './rules'
import { ChronicleCard, Emblem } from './signs'

const { panel, scenarios, variants: words, chronicle, goal } = t.caravanas
const VARIANTS = Object.keys(words) as (keyof CaravanasVariants)[]

/** What a scenario changes, and the variants that go with it. */
export function RoomGuide({
  choice: { scenario, variants },
}: {
  choice: Pick<CaravanasChoice, 'scenario' | 'variants'>
}) {
  const { name, about, help } = scenarios[scenario]
  const chosen = VARIANTS.filter(variant => variants[variant])
  return (
    <div className="space-y-4">
      <section>
        <div className="flex items-center gap-3">
          <Emblem scenario={scenario} className="size-16" />
          <div className="min-w-0">
            <h3 className="text-lg font-bold">{name}</h3>
            <p className="font-bold text-gold-ink">{goal(pointsToWin(scenario, variants))}</p>
          </div>
        </div>
        <p className="mt-2">{about}</p>
        <ul className="mt-2 list-disc space-y-1.5 pl-5">
          {help.map(rule => (
            <li key={rule}>{rule}</li>
          ))}
        </ul>
      </section>
      {chosen.length > 0 && (
        <section>
          <h3 className="text-lg font-bold">{panel.variantsOn}</h3>
          <dl className="mt-1 space-y-1.5">
            {chosen.map(variant => (
              <div key={variant}>
                <dt className="font-bold">{words[variant].name}</dt>
                <dd>{words[variant].about}</dd>
              </div>
            ))}
          </dl>
        </section>
      )}
      {variants.chronicles && (
        <section>
          <h3 className="text-lg font-bold">{panel.wheel}</h3>
          <ol className="mt-2 grid gap-x-4 gap-y-3 sm:grid-cols-2">
            {CHRONICLE_EVENT_VALUES.map(event => (
              <li key={event} className="flex gap-3">
                <ChronicleCard event={event} className="w-12" />
                <p className="min-w-0 flex-1">
                  <span className="block font-bold">{chronicle[event].name}</span>
                  <span className="text-sm">{chronicle[event].about}</span>
                </p>
              </li>
            ))}
          </ol>
        </section>
      )}
    </div>
  )
}

/** The same for a game that is being played, or is over. */
export function Guide({ view }: { view: PublicView; names: string[] }) {
  const expansion = caravanasOf(view)
  if (!expansion) return null
  const { table, variants } = expansion
  return <RoomGuide choice={{ scenario: table.type, variants }} />
}
