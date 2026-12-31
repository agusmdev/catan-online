import { Stat } from '@/features/game/status/Stat'
import { t } from '@/i18n/es'
import type { MurallasView, PublicView, Seat } from '@/lib/engine/contract'
import { bannersOf, BRANCHES, murallasOf } from './facts'
import { Sign, type SignName } from './signs'

const text = t.murallas.seat

interface Fact {
  icon: SignName
  value: number
  words: string
  award?: string | false
}

const actionsIn = ({ held }: MurallasView, seat: Seat) =>
  held[seat].works + held[seat].fair + held[seat].watch

/** What counts from afar: the laurels, what the player adds to the defence, and the action cards. */
function shortFacts(all: MurallasView, seat: Seat): Fact[] {
  const { laurels, raid } = all
  const actions = actionsIn(all, seat)
  return [
    { icon: 'action-card', value: actions, words: text.actions(actions) },
    { icon: 'banner', value: raid.shares[seat], words: text.share(raid.shares[seat]) },
    ...(laurels[seat] > 0
      ? [{ icon: 'laurel', value: laurels[seat], words: text.laurels(laurels[seat]) } as const]
      : []),
  ]
}

function allFacts(view: PublicView, all: MurallasView, seat: Seat): Fact[] {
  const banners = bannersOf(view, seat)
  const ready = banners.filter(banner => banner.ready).length
  return [
    ...BRANCHES.map(branch => {
      const level = all.levels[seat][branch]
      const isHolder = all.landmarks[branch]?.seat === seat
      return {
        icon: branch,
        value: level,
        words: text.branch(branch, level),
        award: isHolder && t.murallas.landmarks[branch],
      }
    }),
    ...shortFacts(all, seat).filter(({ icon }) => icon !== 'banner'),
    { icon: 'banner', value: banners.length, words: text.banners(ready, banners.length) },
  ]
}

const Facts = ({ facts }: { facts: Fact[] }) =>
  facts.map(({ icon, value, words, award }) => (
    <Stat key={icon} icon={<Sign name={icon} />} value={value} label={words} award={award} />
  ))

/** What a player has in this expansion, in the row of their numbers. */
export function SeatNote({ view, seat }: { view: PublicView; seat: Seat }) {
  const all = murallasOf(view)
  return all && <Facts facts={shortFacts(all, seat)} />
}

/** All of it, where there is room. */
export function SeatFacts({ view, seat }: { view: PublicView; seat: Seat }) {
  const all = murallasOf(view)
  return (
    all && (
      <span className="inline-flex flex-wrap items-center gap-x-3 gap-y-0.5">
        <Facts facts={allFacts(view, all, seat)} />
      </span>
    )
  )
}
