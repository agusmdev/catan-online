import { Stat } from '@/features/game/status/Stat'
import type { PublicView, Seat } from '@/lib/engine/contract'
import { bannersOf, murallasOf, thrivingOf } from './facts'
import { Sign } from './signs'
import { RULES } from './rules'
import { words } from './texts'

const text = words.seat

function factsOf(view: PublicView, seat: Seat) {
  const laurels = murallasOf(view)?.laurels[seat] ?? 0
  const left = RULES.banners - bannersOf(view, seat).length
  const thriving = thrivingOf(view, seat)
  return [
    { icon: 'banner', value: left, words: text.bannersLeft(left) },
    { icon: 'laurel', value: laurels, words: text.laurels(laurels) },
    { icon: 'improve', value: thriving, words: text.thriving(thriving) },
  ] as const
}

const Facts = ({ facts }: { facts: readonly ReturnType<typeof factsOf>[number][] }) =>
  facts.map(({ icon, value, words: label }) => (
    <Stat key={icon} icon={<Sign name={icon} />} value={value} label={label} />
  ))

/** What a player has in this expansion. The awards of the raid are on a small plate once there is one. */
export const SeatNote = ({ view, seat }: { view: PublicView; seat: Seat }) => {
  const facts = factsOf(view, seat)
  return (
    <>
      <span data-note="spare" className="hidden in-[[data-plate]]:contents">
        <Facts facts={facts.filter(({ icon, value }) => icon === 'banner' || value > 0)} />
      </span>
      <span className="inline-flex flex-wrap justify-end gap-x-2.5 in-[[data-plate]]:hidden">
        <Facts facts={facts} />
      </span>
    </>
  )
}

/** All of it, where there is room. */
export const SeatFacts = ({ view, seat }: { view: PublicView; seat: Seat }) => (
  <span className="inline-flex flex-wrap items-center gap-x-3 gap-y-0.5">
    <Facts facts={factsOf(view, seat)} />
  </span>
)
