import { t } from '@/i18n/es'
import type { PublicView, Seat } from '@/lib/engine/contract'
import { caravanasOf, portsOf } from './rules'
import type { SignName } from './signs'
import { thingsOf } from './things'

/** One number that belongs to a player and that everybody may see. */
export interface Fact {
  icon: SignName
  value: number
  /** "3 monedas" */
  text: string
  /** It holds an award. */
  isAward?: boolean
}

const text = t.caravanas.panel

export function factsOf(view: PublicView, seat: Seat): Fact[] {
  const expansion = caravanasOf(view)
  if (!expansion) return []
  const { table, variants } = expansion
  const things = thingsOf(view)
  const own = (all: { seat: Seat }[]) => all.filter(thing => thing.seat === seat).length
  const facts = ((): Fact[] => {
    switch (table.type) {
      case 'open_road':
        return []
      case 'duel': {
        const value = table.favours[seat]
        return [{ icon: 'favour', value, text: text.favours(value) }]
      }
      case 'fair': {
        const [coins, charters] = [table.coins[seat], table.charters[seat]]
        return [
          { icon: 'coin', value: coins, text: text.coins(coins) },
          { icon: 'charter', value: charters, text: text.charters(charters) },
        ]
      }
      case 'river_mills': {
        const [bridges, mills] = [own(things.bridges), own(things.mills)]
        const isAward = table.keeper === seat
        return [
          { icon: 'bridge', value: bridges, text: text.bridges(bridges), isAward },
          { icon: 'mill', value: mills, text: text.mills(mills) },
        ]
      }
      case 'lanterns': {
        const value = table.lanterns[seat]
        return [{ icon: 'lantern', value, text: text.lanterns(value) }]
      }
      case 'coast_fires': {
        const [beacons, riders] = [own(things.beacons), own(things.riders)]
        return [
          { icon: 'beacon', value: beacons, text: text.beacons(beacons) },
          { icon: 'rider', value: riders, text: text.riders(riders) },
        ]
      }
      case 'workshops': {
        const { joined, level } = table.wagons[seat]
        return [
          { icon: 'coin', value: table.coins[seat], text: text.coins(table.coins[seat]) },
          { icon: 'seal-link', value: joined.length, text: text.joined(joined.length) },
          { icon: 'wagon', value: level, text: text.wagon(level) },
        ]
      }
    }
  })()
  if (!variants.harbour_guild) return facts
  const ports = portsOf(view, seat)
  return [...facts, { icon: 'harbour-guild', value: ports, text: text.ports(ports) }]
}
