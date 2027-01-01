import { Stat } from '@/features/game/status/Stat'
import type { PublicView, Seat } from '@/lib/engine/contract'
import { cn } from '@/lib/utils'
import { bannersOf, citiesOf, murallasOf, thrivingOf } from './facts'
import { Sign } from './signs'
import { words } from './texts'

const text = words.seat

function factsOf(view: PublicView, seat: Seat) {
  const laurels = murallasOf(view)?.laurels[seat] ?? 0
  const banners = bannersOf(view, seat).length
  const thriving = thrivingOf(view, seat)
  return [
    { icon: 'banner', value: banners, words: text.banners(banners) },
    { icon: 'laurel', value: laurels, words: text.laurels(laurels) },
    { icon: 'grow', value: thriving, words: text.thriving(thriving) },
  ] as const
}

const Facts = ({ facts }: { facts: readonly ReturnType<typeof factsOf>[number][] }) =>
  facts.map(({ icon, value, words: label }) => (
    <Stat key={icon} icon={<Sign name={icon} />} value={value} label={label} />
  ))

/** What a player has in this expansion. On a small plate only what there is. */
export const SeatNote = ({ view, seat }: { view: PublicView; seat: Seat }) => {
  const facts = factsOf(view, seat)
  const held = facts.filter(({ value }) => value > 0)
  return (
    <>
      {/* One group: what has no room beside the numbers of the base game goes on together. Also an
          empty one is there: table3d.css looks for it. */}
      <span
        data-note="spare"
        className={cn('hidden gap-x-2', held.length > 0 && 'in-[[data-plate]]:inline-flex')}
      >
        <Facts facts={held} />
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

export function resultOf(view: PublicView, seat: Seat): string | null {
  const cities = citiesOf(view, seat)
  const standing = cities.filter(({ isRuin }) => !isRuin)
  return (
    text.result({
      laurels: murallasOf(view)?.laurels[seat] ?? 0,
      landmarks: standing.filter(({ landmark }) => landmark).length,
      thriving: standing.filter(({ isThriving }) => isThriving).length,
      ruins: cities.length - standing.length,
    }) || null
  )
}
