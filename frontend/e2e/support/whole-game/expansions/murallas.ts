/**
 * Murallas y Estandartes for the whole games: how each of its moves is made by hand, and what the pages
 * must show of it. Its rules are in murallas-rules.ts.
 */
import { later, t } from '../../../../src/i18n/es'
import type { GameEvent, Move, PublicView, Seat, SeatView } from '../../../../src/types/play'
import { expect, type Locator, type Page } from '../../../fixtures'
import { GOODS, NONE, placeName } from '../board'
import type { Choice, ExpansionPlay, ExpansionScreen, Fact, Who } from '../expansion'
import { inBar, named, openShop, placeAt, press, send, settled, type Hands } from '../hands'
import {
  ATTACK_DAY,
  citiesOf,
  countsOf,
  EDICTS,
  groundOf,
  isHome,
  landmarkOf,
  makePrice,
  murallasRules,
  partOf,
  PRICES,
  quarterPrice,
  QUARTERS,
  quartersOf,
  roundDays,
  siegeOf,
  type Edict,
  type MurallasEvent,
} from './murallas-rules'

/** Not in `t`: only the games of the expansion load them. */
const words = await later.murallas()

type OwnMove = Extract<Extract<Move, { type: 'expansion' }>['move'], { type: 'murallas' }>['move']

const ownMove = (move: Move): OwnMove | null =>
  move.type === 'expansion' && move.move.type === 'murallas' ? move.move.move : null
const ownEvent = (event: GameEvent): MurallasEvent | null =>
  event.type === 'expansion' && event.event.type === 'murallas' ? event.event.event : null

const BUILDS = ['make', 'open_quarter', 'build_landmark', 'build_wall', 'repair']
/** Each edict is a kind of its own: they ask for different things. */
const KINDS = [
  ...BUILDS,
  'recruit',
  'march',
  ...QUARTERS.flatMap(kind => EDICTS[kind].map(card => `proclaim ${card}`)),
]
const kindOf = (move: Move) => {
  const own = ownMove(move)
  return own && (own.type === 'proclaim' ? `proclaim ${own.edict.type}` : own.type)
}

// ------------------------------------------------------------------------- the hands

/** A sheet on a small screen, and a panel over the actions of a wide one. */
async function openPanel(hands: Hands, title: string, button: Locator) {
  const { page } = hands
  const panel = page
    .getByRole('dialog', { name: title, exact: true })
    .or(page.getByRole('region', { name: title, exact: true }))
  // On a wide table one that was open steps aside for the robber, and comes back with the buttons.
  await settled(named(inBar(page), words.cities.button))
  if (!(await panel.isVisible())) await press(hands, button)
  await expect(panel).toBeVisible()
  return panel
}

/** Presses what one of the own cities offers, by its name and its price. */
async function inCity(hands: Hands, corner: number, name: string, price: typeof NONE) {
  const { cities } = words
  const button = named(inBar(hands.page), cities.button)
  const panel = await openPanel(hands, cities.title, button)
  const target = named(panel.locator(`[data-city="${corner}"]`), `${name}. ${cities.cost(price)}`)
  await target.scrollIntoViewIfNeeded()
  await hands.look(`cities-${name.split(' ')[0]}`)
  return send(hands, target)
}

/** Buys a banner or a march in the panel of the costs, and chooses its hexes. */
async function offer(
  hands: Hands,
  piece: 'recruit' | 'march',
  offered: number[][],
  hexes: number[]
) {
  const { confirm, name } = words.piece[piece]
  await openShop(hands)
  const button = named(hands.page, t.hand.buy.offerNamed(confirm, name))
  await button.scrollIntoViewIfNeeded()
  await press(hands, button)
  await placeOn(hands, offered, hexes, confirm, piece)
}
const placeOn = (
  hands: Hands,
  offered: number[][],
  hexes: number[],
  confirm: string,
  what: string
) =>
  placeAt(
    hands,
    offered.map(list => [...new Set(list)].map(hex => `hex-${hex}`)),
    hexes.map(hex => `hex-${hex}`),
    t.placing.here(confirm),
    `placing-${what}`
  )

async function proclaim(hands: Hands, edict: Edict, targets: number[]) {
  const { page } = hands
  const { board, piece } = words
  const sign = page.getByRole('button', { name: new RegExp(`^${board.title}`) })
  const panel = await openPanel(hands, board.title, sign)
  const button = named(panel, board.proclaimNamed(edict.type))
  await button.scrollIntoViewIfNeeded()
  await hands.look('edicts')
  switch (edict.type) {
    case 'good_seam':
    case 'levy':
      await press(hands, button)
      return placeOn(hands, [targets], [edict.hex], piece[edict.type].confirm, edict.type)
    case 'town_feast':
    case 'scouts': {
      await press(hands, button)
      const question = page.getByRole('dialog', { name: board.dialog.title(edict.type) })
      await expect(question).toBeVisible()
      if (edict.type === 'town_feast')
        for (const good of edict.cards)
          await press(hands, question.locator('[data-add]').nth(GOODS.indexOf(good)))
      else {
        const way = board.dialog[edict.way](edict.days)
        await press(hands, question.locator('label').filter({ hasText: way }))
      }
      await hands.look(`proclaiming-${edict.type}`)
      return send(hands, named(question, board.proclaim))
    }
    default:
      return send(hands, button)
  }
}

async function perform(hands: Hands, view: SeatView, all: Move): Promise<void> {
  const move = ownMove(all)!
  const part = partOf(view.public)
  const legal = hands.legal.flatMap(one => ownMove(one) ?? [])
  const { cities } = words
  switch (move.type) {
    case 'make': {
      const price = makePrice(part, move.corner, move.good)
      return inCity(hands, move.corner, cities.make(move.good), price)
    }
    case 'open_quarter': {
      const price = quarterPrice(part, move.corner, move.quarter)
      return inCity(hands, move.corner, cities.open(move.quarter), price)
    }
    case 'build_landmark':
      return inCity(hands, move.corner, cities.landmark(move.quarter), PRICES.landmark)
    case 'build_wall':
      return inCity(hands, move.corner, cities.wall, PRICES.wall)
    case 'repair':
      return inCity(hands, move.corner, cities.repair, PRICES.repair)
    case 'recruit': {
      const hexes = legal.flatMap(one => (one.type === 'recruit' ? [one.hex] : []))
      return offer(hands, 'recruit', [hexes], [move.hex])
    }
    case 'march': {
      const marches = legal.flatMap(one => (one.type === 'march' ? [one] : []))
      const ways = marches.filter(({ origin }) => origin === move.origin)
      const offered = [marches.map(({ origin }) => origin), ways.map(({ to }) => to)]
      return offer(hands, 'march', offered, [move.origin, move.to])
    }
    case 'proclaim': {
      const targets = legal.flatMap(one =>
        one.type === 'proclaim' && one.edict.type === move.edict.type && 'hex' in one.edict
          ? [one.edict.hex]
          : []
      )
      return proclaim(hands, move.edict, targets)
    }
  }
}

// ------------------------------------------------------------------------- the screen

const sentence: ExpansionScreen['sentence'] = (all, who, game) => {
  const say = words.event
  const event = ownEvent(all)!
  switch (event.type) {
    case 'good_made':
      return say.good_made(who(event.seat), event.good)
    case 'quarter_opened':
    case 'landmark_built':
      return say[event.type](who(event.seat), event.quarter)
    case 'banner_recruited':
    case 'banner_rose':
      return say[event.type](who(event.seat), event.rank)
    case 'edict_proclaimed':
      return say.edict_proclaimed(who(event.seat), event.edict.type)
    case 'edict_opened':
      return say.edict_opened(event.card)
    case 'cards_taken':
      return say.cards_taken(who(event.seat), event.cards)
    case 'raid_moved':
      return say.raid_moved(event.origin, event.day)
    case 'raid_attacked':
      return say.raid_attacked(who(event.seat), event.strength, event.defence, event.held)
    case 'campaign_started': {
      const { target } = event
      const owner = target === null ? null : who(game.buildings[target]!.seat)
      return say.campaign_started(event.campaign, owner)
    }
    case 'raid_ended':
      return say.raid_ended(event.points_to_win)
    default:
      return say[event.type](who(event.seat))
  }
}

function facts(game: PublicView, seat: Seat): Fact[] {
  const say = words.seat
  const banners = partOf(game).banners.filter(one => one.seat === seat).length
  const { laurels, thriving } = countsOf([game, partOf(game)], seat)
  return [
    { value: banners, label: say.banners(banners) },
    { value: laurels, label: say.laurels(laurels) },
    { value: thriving, label: say.thriving(thriving) },
  ]
}

/** What the panel and the strip both say of the raid, and the city it goes for. */
function siege({ seat, public: game }: SeatView, names: string[]) {
  const say = words.siege
  const part = partOf(game)
  const { raid } = part
  const { strength, defence, owner, laurel } = siegeOf([game, part])
  const who = (other: Seat): Who => ({ name: names[other], me: other === seat })
  const left = ATTACK_DAY - raid.day
  const both = [
    say.title,
    say.campaign(raid.campaign),
    say.day(raid.day),
    say.next(left, owner !== null, roundDays(game)),
    ...(owner === null || defence === null
      ? [say.nobody]
      : [say.goesFor(who(owner)), say.versus(strength, defence)]),
  ]
  return { both, part, missing: strength - (defence ?? 0), laurel, owner, who }
}

function panel(view: SeatView, names: string[]): string[] {
  const { seat, public: game } = view
  const { both, part, missing, laurel, owner, who } = siege(view, names)
  const { now, siege: say } = words
  const { road_crew, masons, market_day, free_marches } = part.turn
  const isMine = game.phase.type === 'main' && game.phase.turn.active === seat
  const left = [
    ...(road_crew ? [now.road_crew] : []),
    ...(masons ? [now.masons] : []),
    ...(market_day ? [now.market_day] : []),
    ...(free_marches > 0 ? [now.marches(free_marches)] : []),
  ]
  const { target } = part.raid
  // Beside more than four plates there is only room for the numbers.
  const isWhole = target !== null && game.players.length <= 4
  return [
    ...(isHome(part) ? [say.title, say.home, say.homeGoal(part.points_to_win)] : both),
    ...(isWhole
      ? [
          words.ground(groundOf(game, target).map(hex => placeName(game, 'hex', hex))),
          laurel === null ? say.fallsShort(missing) : say.holdsShort(who(laurel)),
        ]
      : []),
    ...(isMine && left.length > 0 ? [`${now.title}: ${left.join('. ')}.`] : []),
    ...(owner === null && !isHome(part) ? [say.nobody] : []),
  ]
}

function strip(view: SeatView, names: string[]): string[] {
  const { both, part, missing, laurel, owner, who } = siege(view, names)
  const { siege: say } = words
  if (isHome(part)) return [say.home, say.goal(part.points_to_win)]
  return [
    ...both,
    say.brief(part.raid.campaign, part.raid.day),
    ...(owner === null ? [] : [laurel === null ? say.sacked(missing) : say.laurel(who(laurel))]),
  ]
}

function described(game: PublicView, colours: string[]): string[] {
  const part = partOf(game)
  const say = words.table
  const sentences = [
    ...citiesOf(game).map(corner =>
      say.city({
        colour: colours[game.buildings[corner]!.seat],
        place: placeName(game, 'corner', corner),
        isRuin: part.ruins.includes(corner),
        hasWall: part.walls.includes(corner),
        quarters: quartersOf(part, corner),
        landmark: landmarkOf(part, corner),
        isNamed: part.raid.target === corner,
      })
    ),
    ...part.banners.map(({ hex, seat, rank }) =>
      say.banner(colours[seat], rank, placeName(game, 'hex', hex))
    ),
  ]
  return sentences.length === 0 ? [] : [say.title, ...sentences.map(one => `${one}.`)]
}

const screen: ExpansionScreen = {
  sentence,
  actorOf(all) {
    const event = ownEvent(all)
    return event && 'seat' in event ? event.seat : null
  },
  // It has no phase of its own (O-MTIME-1).
  prompt() {
    throw new Error('not a phase of Murallas')
  },
  dice: () => null,
  picture: (game, at, id) =>
    at === 'corner' && partOf(game).ruins.includes(id)
      ? `murallas/ruin-${game.players[game.buildings[id]!.seat].colour}`
      : null,
  things(game) {
    const { landmarks, walls } = partOf(game)
    return [
      ...QUARTERS.filter(kind => landmarks[kind] !== null).map(
        kind => `landmark-${kind} murallas/landmark-${kind}`
      ),
      ...walls.map(corner => `wall-${corner} murallas/wall`),
    ]
  },
  marks: {
    names: ['banner', 'quarters', 'named', 'ground'],
    of(game) {
      const part = partOf(game)
      const { target } = part.raid
      return [
        ...part.banners.map(({ hex, seat, rank }) => `banner ${hex}-${seat} ${rank}/1`),
        ...citiesOf(game).map(at => `quarters ${at} /${quartersOf(part, at).length}`),
        ...(target === null
          ? []
          : [`named ${target} /2`, ...groundOf(game, target).map(hex => `ground ${hex} /0`)]),
      ]
    },
  },
  described,
  facts,
  panel,
  strip,
  result: (game, seat) => words.seat.result(countsOf([game, partOf(game)], seat)),
}

// ------------------------------------------------------------------------- what may be told

/** O-MVIEW-1: everything is public but the goods in a hand. */
function leaks(game: PublicView): string[] {
  const found: string[] = []
  const only = (value: object, keys: string, where: string) => {
    for (const key of Object.keys(value))
      if (!keys.split(' ').includes(key)) found.push(`${where} has the unknown key ${key}`)
  }
  const part = partOf(game)
  const all = 'type quarters landmarks walls ruins banners raid laurels board proclaimed turn'
  only(part, `${all} points_to_win`, 'the expansion')
  const raid = 'campaign day attacks target ambushed scouted strength defence'
  only(part.raid, raid, 'the raid')
  only(part.turn, 'worked proclaimed road_crew masons market_day free_marches', 'the turn')
  for (const banner of part.banners) only(banner, 'hex seat rank', 'a banner')
  for (const kinds of [part.quarters, part.landmarks, part.board])
    only(kinds, QUARTERS.join(' '), 'what each kind of quarter has')
  only(part.proclaimed, Object.values(EDICTS).flat().join(' '), 'the proclaimed edicts')
  return found
}

/** The page offers two days only where they are more than one (R-CARD-12). */
function isOffered(move: OwnMove, { raid }: ReturnType<typeof partOf>) {
  if (move.type !== 'proclaim' || move.edict.type !== 'scouts') return true
  const { way, days } = move.edict
  return days <= (way === 'back' ? raid.day : ATTACK_DAY - 1 - raid.day)
}

const CHOICE: Choice = { type: 'murallas' }

export const murallas: ExpansionPlay = {
  start: CHOICE,
  parse(all) {
    if (all.length > 0) throw new Error(`Murallas has nothing to choose: ${all.join(':')}`)
    return CHOICE
  },
  seats: () => null,
  /** It has no options: the room only says what it is. */
  async choose(page: Page) {
    await expect(page.getByText(t.murallas.about).first()).toBeVisible()
  },
  kinds: () => KINDS,
  kindOf,
  wish(view, legal, made) {
    const part = partOf(view.public)
    const open = legal.filter(one => {
      const own = ownMove(one)
      return own && !made.has(kindOf(one)!) && isOffered(own, part)
    })
    // The middle one: the first is often the edge of the board.
    return open[Math.floor(open.length / 2)] ?? null
  },
  perform,
  rules: murallasRules,
  screen,
  leaks,
}
