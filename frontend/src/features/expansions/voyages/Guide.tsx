import { SheetIcon } from '@/features/game/hand/art'
import { t } from '@/i18n/es'
import type { PublicView, VoyagesChoice, VoyagesScenario } from '@/lib/engine/contract'
import { hasCrews, hasMission, MILESTONES, SCENARIOS } from './rules'

const text = t.voyages.guide

/** What the scenario is about, what wins it, and how its missions give points. */
function About({ scenario }: { scenario: VoyagesScenario }) {
  const { missions, points } = SCENARIOS[scenario]
  const { name, about } = t.voyages.scenarios[scenario]
  return (
    <section>
      <h3 className="text-lg font-bold">{name}</h3>
      <p className="mt-1">{about}</p>
      <p className="mt-2 font-bold text-gold-ink">{t.voyages.goal(points)}</p>
      <ul className="mt-2 space-y-2">
        {missions.map(mission => (
          <li key={mission} className="flex gap-3">
            <SheetIcon name={`voyages/mission-${mission}`} className="mt-0.5 size-6 shrink-0" />
            <span className="min-w-0 flex-1">
              <b>{t.voyages.missions[mission].name}.</b> {t.voyages.missions[mission].about}{' '}
              {(mission === 'charts' || mission === 'cures') &&
                text.milestones(MILESTONES[mission])}
            </span>
          </li>
        ))}
      </ul>
    </section>
  )
}

/** The rules of this scenario: what it does not have is not told. */
const Rules = ({ scenario }: { scenario: VoyagesScenario }) => (
  <section>
    <h3 className="text-lg font-bold">{text.rules}</h3>
    <ul className="mt-1 list-disc space-y-1.5 pl-5">
      {text
        .list({
          hasRaiders: SCENARIOS[scenario].raiders,
          hasFevers: hasMission(scenario, 'cures'),
          hasCrews: hasCrews(scenario),
        })
        .map(rule => (
          <li key={rule}>{rule}</li>
        ))}
    </ul>
  </section>
)

/** The help for who has no game yet. */
export const RoomGuide = ({ choice: { scenario } }: { choice: VoyagesChoice }) => (
  <div className="space-y-4">
    <About scenario={scenario} />
    <Rules scenario={scenario} />
  </div>
)

export function Guide({ view }: { view: PublicView; names: string[] }) {
  if (view.expansion?.type !== 'voyages') return null
  const { scenario } = view.expansion.game
  return (
    <div className="space-y-4">
      <About scenario={scenario} />
      <Rules scenario={scenario} />
    </div>
  )
}
