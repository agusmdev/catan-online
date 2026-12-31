/** What the raid and the edicts of others did, for who may have missed it. */
import type { GameEvent, MurallasEvent, PublicView, Seat } from '@/lib/engine/contract'
import type { Who } from '@/i18n/es/status'
import { RULES } from './rules'
import { words } from './texts'

const say = words.news

export interface LastAttack {
  seq: number
  /** The owner of the city. */
  seat: Seat
  strength: number
  defence: number
  held: boolean
  laurel: Seat | null
}

const findOf = <Type extends MurallasEvent['type']>(events: readonly MurallasEvent[], type: Type) =>
  events.find((event): event is Extract<MurallasEvent, { type: Type }> => event.type === type)

/** The last attack of these moves, or null. */
export function lastAttack(
  moves: readonly { seq: number; events: readonly GameEvent[] }[]
): LastAttack | null {
  for (const { seq, events } of [...moves].reverse()) {
    const own = events.flatMap(event =>
      event.type === 'expansion' && event.event.type === 'murallas' ? event.event.event : []
    )
    const attack = findOf(own, 'raid_attacked')
    if (attack) {
      const { seat, strength, defence, held } = attack
      return { seq, seat, strength, defence, held, laurel: findOf(own, 'laurel_won')?.seat ?? null }
    }
  }
  return null
}

/** What the raid did in this move, and whom it goes for next when it is this reader. */
function raidNews(
  events: readonly MurallasEvent[],
  me: Seat,
  who: (seat: Seat) => Who,
  view?: PublicView
) {
  const attack = findOf(events, 'raid_attacked')
  const next = findOf(events, 'campaign_started')
  const target = next?.target ?? null
  const end = findOf(events, 'raid_ended')
  const isLost = events.some(event => event.type === 'banner_lost' && event.seat === me)
  const laurel = findOf(events, 'laurel_won')
  const isNext = target !== null && view?.buildings[target]?.seat === me
  // There is room for two lines, and what the reader still can do something about comes first.
  if (isNext && attack) {
    const { seat, held, strength, defence } = attack
    return [say.named, `${words.siege.result(who(seat), held, strength, defence)}.`]
  }
  return [
    ...(attack
      ? [
          say.attack({
            ...attack,
            owner: who(attack.seat),
            laurel: laurel ? who(laurel.seat) : null,
          }),
        ]
      : []),
    ...(isLost ? [say.bannerHome] : []),
    ...(isNext ? [say.named] : []),
    ...(end ? [say.ended(end.points_to_win)] : []),
  ]
}

/** What an edict of somebody else changed for everybody, or gave to this reader. */
function edictNews(events: readonly MurallasEvent[], me: Seat, who: (seat: Seat) => Who) {
  const proclaimed = findOf(events, 'edict_proclaimed')
  if (!proclaimed || proclaimed.seat === me) return []
  const moved = findOf(events, 'raid_moved')
  const gift = events.find(event => event.type === 'cards_taken' && event.seat === me)
  const card = proclaimed.edict.type
  return [
    ...(moved ? [say.scouts(who(proclaimed.seat), moved.day)] : []),
    ...(card === 'ambush' ? [say.ambush(who(proclaimed.seat), RULES.ambush)] : []),
    ...(gift?.type === 'cards_taken' ? [say.gift(who(proclaimed.seat), card, gift.cards)] : []),
  ]
}

export const newsOf = (
  events: readonly MurallasEvent[],
  me: Seat,
  who: (seat: Seat) => Who,
  view: PublicView | undefined
): string | null =>
  [...raidNews(events, me, who, view), ...edictNews(events, me, who)].join(' ') || null
